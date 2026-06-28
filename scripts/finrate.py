#!/usr/bin/env python
"""Finalization-rate measurement (Phase 2, Task 4).

Runs the full live swear -> challenge -> resolve cycle against the deployed `sworn`
contract for every item in tests/direct/conftest.py::GRADED_CORPUS, then reports, per
difficulty tier: the finalization rate (resolved to ANY label vs stuck/errored) and
the agreement-with-expected rate (resolved label matches the corpus's expected_label).

Writes docs/FINALIZATION_RATE.md. Costs real (test) GEN: one swear bond + one challenge
bond per item, mostly returned net of the protocol fee cut on settlement.

Usage (project root, venv active):
  python scripts/finrate.py
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _gl import get_client, poll, raw_read, GOOD  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests" / "direct"))
from conftest import GRADED_CORPUS  # noqa: E402

DEP = ROOT / "deploy" / "sworn.deployment.json"
OUT = ROOT / "docs" / "FINALIZATION_RATE.md"
BOND = 20_000_000_000_000_000      # 0.02 GEN
WINDOW_SECS = 1800                 # generous: outrun any Bradbury latency spike
TIERS = ("decisive", "medium", "ambiguous")


def addr() -> str:
    if not DEP.exists():
        raise SystemExit("deploy first: python deploy/deploy.py sworn")
    return json.loads(DEP.read_text())["address"]


def run_item(client, account, A, statement: str, source_url: str) -> dict:
    """swear -> challenge -> resolve one corpus item; never raises."""
    r = {"label": None, "status_after": None, "finalized": False, "error": None}
    try:
        tx = client.write_contract(address=A, function_name="swear",
                                    args=[statement, "WEB_EVENT", [source_url], "", ""],
                                    value=BOND)
        st = poll(client, tx)
        if st not in GOOD.values():
            r["error"] = f"swear:{st}"
            return r
        aid = raw_read(client, account, A, "list_assertions", [""])[-1]

        tx = client.write_contract(address=A, function_name="challenge",
                                    args=[aid], value=BOND)
        st = poll(client, tx)
        if st not in GOOD.values():
            r["error"] = f"challenge:{st}"
            return r

        tx = client.write_contract(address=A, function_name="resolve", args=[aid])
        st = poll(client, tx)
        if st not in GOOD.values():
            r["error"] = f"resolve:{st}"
            return r

        truth = raw_read(client, account, A, "read_truth", [aid])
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
            f"finalized={r['finalized']} status={r['status_after']} error={r['error']}"
        )
    return "\n".join(lines) + "\n"


def main() -> int:
    client, account = get_client()
    A = addr()

    # generous window so swear->challenge latency can never close it mid-run
    tx = client.write_contract(address=A, function_name="set_params",
                                args=[WINDOW_SECS, BOND // 2, 500, 1000])
    poll(client, tx)

    results = []
    for statement, source_url, expected, difficulty in GRADED_CORPUS:
        print(f"--- [{difficulty}] {statement[:70]}")
        r = run_item(client, account, A, statement, source_url)
        r.update({"statement": statement, "expected": expected, "difficulty": difficulty})
        print("   ", {k: r[k] for k in ("label", "finalized", "status_after", "error")})
        results.append(r)
        time.sleep(1)

    table = render_table(results)
    print()
    print(table)
    OUT.write_text(table)
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
