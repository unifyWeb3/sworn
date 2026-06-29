#!/usr/bin/env python
"""Finalization-rate measurement (Phase 2, Task 4).

Runs the full live swear -> challenge -> resolve cycle against the deployed `sworn`
contract for every item in tests/direct/conftest.py::GRADED_CORPUS, then reports, per
difficulty tier: the finalization rate (resolved to ANY label vs stuck/errored) and
the agreement-with-expected rate (resolved label matches the corpus's expected_label).

Writes docs/FINALIZATION_RATE.md. Costs real (test) GEN: one swear bond + one challenge
bond per item, mostly returned net of the protocol fee cut on settlement.

ROOT CAUSE OF TWO PRIOR BROKEN RUNS (do not reintroduce): this script used to fetch the
just-created assertion id via `list_assertions("")[-1]`. Every prior live test in this
session self-challenged (the same account as both asserter and challenger), and every
TRUE resolution bumps the *challenger's* grief-strike count (`_bump_strike`), which
raises `_effective_min_bond` for that address on its *next* swear (`min_bond * (1 +
strikes)`). Once accumulated strikes pushed the effective minimum above this script's
fixed bond, every swear() call reverted with ERR_LOW_BOND -- silently, because
`list_assertions("")[-1]` then kept returning the same last pre-existing (already
resolved) assertion forever, and challenge()/resolve() on that already-settled id also
reverted (ERR_WRONG_STATUS / ERR_ALREADY_SETTLED) but still polled to "Accepted", so the
script just kept re-reading that one old, unrelated assertion's true historical
label and reporting it as if it were a fresh result for the current statement. Fixed by
(a) using a bond comfortably above any plausible accumulated-strike multiplier, and (b)
computing the new assertion's id deterministically from the contract's own keccak
preimage scheme plus a *verified* nonce (via params().count before/after, not a cached
list read) instead of trusting list_assertions()[-1] at all.
"""
import json
import sys
import time
from pathlib import Path

import eth_utils

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _gl import get_client, poll, raw_read, GOOD  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests" / "direct"))
from conftest import GRADED_CORPUS  # noqa: E402

DEP = ROOT / "deploy" / "sworn.deployment.json"
OUT = ROOT / "docs" / "FINALIZATION_RATE.md"
BOND = 300_000_000_000_000_000     # 0.3 GEN -- clears accumulated-strike multipliers with margin,
                                    # smaller than the first attempt since claim_bond() can't
                                    # currently reclaim locked bonds (see GENLAYER-FEEDBACK.md)
WINDOW_SECS = 86400                # generous: outrun Bradbury latency spikes and turn gaps
PACING_SECS = 10                   # light pacing; the real prior failure was bond, not load
KIND = "WEB_EVENT"
TIERS = ("decisive", "medium", "ambiguous")


def addr() -> str:
    if not DEP.exists():
        raise SystemExit("deploy first: python deploy/deploy.py sworn")
    return json.loads(DEP.read_text())["address"]


def canonical(s: str) -> str:
    return " ".join(s.strip().lower().split())


def compute_id(asserter_hex: str, statement: str, nonce: int) -> str:
    """Mirror contracts/sworn.py::_new_id exactly."""
    pre = KIND + "|" + asserter_hex + "|" + canonical(statement) + "|" + str(nonce)
    return "0x" + eth_utils.keccak(text=pre).hex()


def retry_read(fn, *args, retries=4, delay=5, **kwargs):
    last = None
    for _ in range(retries):
        try:
            return fn(*args, **kwargs)
        except Exception as e:
            last = e
            time.sleep(delay)
    raise last


def get_count(client, account, A) -> int:
    return int(retry_read(raw_read, client, account, A, "params", [])["count"])


def run_item(client, account, A, asserter_hex: str, statement: str, source_url: str) -> dict:
    """swear -> challenge -> resolve one corpus item; never raises. The assertion id is
    computed deterministically and only trusted if params().count actually grew by 1 --
    this is what catches a silent revert that a bare poll()=='Accepted' would miss."""
    r = {"aid": None, "label": None, "status_after": None, "finalized": False, "error": None}
    try:
        n_before = get_count(client, account, A)

        tx = client.write_contract(address=A, function_name="swear",
                                    args=[statement, KIND, [source_url], "", ""],
                                    value=BOND)
        st = poll(client, tx)
        time.sleep(PACING_SECS)
        n_after = get_count(client, account, A)
        if st not in GOOD.values() or n_after != n_before + 1:
            r["error"] = f"swear:{st} (count {n_before}->{n_after}, expected +1)"
            return r
        aid = compute_id(asserter_hex, statement, n_before)
        r["aid"] = aid

        tx = client.write_contract(address=A, function_name="challenge",
                                    args=[aid], value=BOND)
        st = poll(client, tx)
        time.sleep(PACING_SECS)
        if st not in GOOD.values():
            r["error"] = f"challenge:{st}"
            return r
        truth = retry_read(raw_read, client, account, A, "read_truth", [aid])
        if truth.get("status") != "CHALLENGED":
            r["error"] = f"challenge did not apply: status={truth.get('status')}"
            return r

        tx = client.write_contract(address=A, function_name="resolve", args=[aid])
        st = poll(client, tx)
        time.sleep(PACING_SECS)
        if st not in GOOD.values():
            r["error"] = f"resolve:{st}"
            return r

        truth = retry_read(raw_read, client, account, A, "read_truth", [aid])
        r["status_after"] = truth.get("status")
        r["label"] = truth.get("label")
        r["finalized"] = bool(truth.get("resolved"))
    except Exception as e:
        r["error"] = str(e)
    return r


def render_table(results: list[dict]) -> str:
    by_tier: dict[str, list[dict]] = {t: [] for t in TIERS}
    for r in results:
        by_tier.setdefault(r["difficulty"], []).append(r)

    lines = [
        "# FINALIZATION_RATE",
        "",
        "Measured live against a deployed `sworn` on Bradbury (Phase 2, Task 4).",
        "Finalization rate = fraction that resolved to any label (vs stuck/errored).",
        "Agreement = fraction (of finalized items) whose label matched `expected_label`.",
        "Each assertion id is computed deterministically and cross-checked against",
        "`params().count` actually incrementing -- see the module docstring for why a",
        "bare `ACCEPTED` tx status was not trustworthy on its own in earlier attempts.",
        "",
        "| tier | n | finalization rate | agreement with expected |",
        "|---|---|---|---|",
    ]
    for tier in TIERS:
        items = by_tier.get(tier, [])
        if not items:
            continue
        n = len(items)
        fin = sum(1 for r in items if r["finalized"])
        agree_n = sum(1 for r in items if r["finalized"] and r["label"] == r["expected"])
        fin_rate = fin / n if n else 0.0
        agree_rate = agree_n / fin if fin else 0.0
        lines.append(f"| {tier} | {n} | {fin_rate:.2f} | {agree_rate:.2f} |")

    lines += ["", "## Raw results", ""]
    for r in results:
        lines.append(
            f"- [{r['difficulty']}] `{r['statement'][:80]}` -> "
            f"label={r['label']} expected={r['expected']} "
            f"finalized={r['finalized']} status={r['status_after']} "
            f"aid={r['aid']} error={r['error']}"
        )
    return "\n".join(lines) + "\n"


def main() -> int:
    client, account = get_client()
    A = addr()
    asserter_hex = account.address

    # self-check the id-reconstruction scheme against the two known Gate-3 ids before
    # trusting it for the whole run.
    known = {
        ("The Eiffel Tower is located in Paris, France.", 0):
            "0x514b721259854eeeedb267ff20c213e6bff237e505d6d40900c05cf89614950e",
        ("The Eiffel Tower stands in Paris, France.", 1):
            "0x228c7935229f3b62f64158da0d57ba3c58b586d428e0494653b992d330cae7ae",
    }
    for (stmt, n), expected in known.items():
        got = compute_id(asserter_hex, stmt, n)
        if got != expected:
            raise SystemExit(f"id reconstruction self-check FAILED for nonce {n}: "
                              f"got {got}, expected {expected} -- aborting before spending GEN")
    print("id reconstruction self-check: OK")

    # generous window so swear->challenge latency can never close it mid-run; keep the
    # BASE min_bond small (it's the multiplier base for _effective_min_bond) so BOND's
    # large safety margin against accumulated grief-strikes isn't eaten by this call.
    BASE_MIN_BOND = 10_000_000_000_000_000  # 0.01 GEN
    tx = client.write_contract(address=A, function_name="set_params",
                                args=[WINDOW_SECS, BASE_MIN_BOND, 500, 1000])
    poll(client, tx)
    time.sleep(PACING_SECS)

    # optional: python scripts/finrate.py <start_index>          -- resume from index N
    #           python scripts/finrate.py <i,j,k,...>            -- retry only these indices
    arg = sys.argv[1] if len(sys.argv) > 1 else "0"
    if "," in arg:
        idxs = [int(x) for x in arg.split(",")]
        corpus = [GRADED_CORPUS[i] for i in idxs]
        out_suffix = "retry"
        print(f"running {len(corpus)} item(s) at indices {idxs}")
    else:
        start = int(arg)
        corpus = GRADED_CORPUS[start:]
        out_suffix = f"from{start}"
        print(f"running {len(corpus)} item(s) starting at corpus index {start}")

    results = []
    for statement, source_url, expected, difficulty in corpus:
        print(f"--- [{difficulty}] {statement[:70]}")
        r = run_item(client, account, A, asserter_hex, statement, source_url)
        r.update({"statement": statement, "expected": expected, "difficulty": difficulty})
        print("   ", {k: r[k] for k in ("aid", "label", "finalized", "status_after", "error")})
        results.append(r)

    table = render_table(results)
    print()
    print(table)
    out = OUT if out_suffix == "from0" else OUT.with_suffix(f".{out_suffix}.md")
    out.write_text(table)
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
