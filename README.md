# SWORN

**SWORN is the bonded dispute layer for GenLayer.** It settles contested claims with
skin in the game, and any contract can call it. Post a statement under bond; it stands
as true through an optimistic challenge window for zero LLM cost. If someone bonds a
challenge, validators converge on a label and the loser is slashed. Other contracts
read the settled fact via `read_truth()` to gate their own escrow, mint, or payout —
see [`docs/BUILD.md`](docs/BUILD.md).

> A sworn statement is true until consensus says otherwise.

**No consensus, no settlement.** The thing gated is economic finality with **no
trusted resolver** — an off-chain server doing this is the captured-oracle problem
SWORN exists to kill.

## How it settles

```
swear (bond)  →  optimistic window  →  bonded challenge  →  consensus on a label  →  slash the loser  →  read_truth()
```

Nothing settles on the asserter's word alone, and nothing settles on the LLM's word
alone — the label only matters once a bonded challenger has put their own money where
their disagreement is. An unchallenged claim costs zero LLM calls; a challenged one
costs exactly one consensus round, paid for by the loser's bond.

## Not Intelligent Oracle — adjudication, not resolution

GenLayer's own Intelligent Oracle **resolves markets you define** — you write the
question, IO answers it. SWORN **adjudicates stake-backed disagreements** — it only
ever runs consensus when someone has bonded a challenge, and the economics (whose
money is at risk, who gets slashed, what the protocol keeps) are the product, not a
detail. If nobody disputes a sworn statement, it settles for free; IO has no
equivalent of "free unless contested." That's the distinction this repo is built
around, not an afterthought.

## The economics are real, and proven live

- Bonds are **really custodied** — `swear`/`challenge` collect native GEN into the
  contract; confirmed by reading the contract's own on-chain balance.
- Bonds are **really paid out** — not just an `ACCEPTED` poll, a measured
  balance-delta: winner `+0.039000 GEN`, loser `-0.039003 GEN` (the difference is the
  delivery tx's own gas). See [`docs/GENLAYER-FEEDBACK.md`](docs/GENLAYER-FEEDBACK.md)
  for why this needed an off-chain relayer (`scripts/relay_payouts.py`) rather than a
  direct on-chain transfer — GenVM's `emit_transfer` is confirmed broken on this
  runner for both EOA and contract targets, a structural limitation that applies to
  *any* contract built here, not just SWORN.
- `dispute_summary(assertion_id)` reads the whole economic story in one call: winner,
  loser, slashed amount, protocol fee.
- A real consumer contract (`contracts/consumer_escrow.py`) gates its own release on
  `read_truth()` and correctly refuses to release on anything but a confirmed `TRUE` —
  proven live both ways (`RELEASED` for a TRUE claim, `REFUNDED` for a FALSE one).

## The finalization curve — measured, not asserted, and honestly framed

`scripts/finrate.py` runs a 15-item graded-difficulty corpus (decisive / medium /
ambiguous) live against a deployed contract. Result: **100% finalization and 100%
agreement across all three tiers** — decisive `TRUE` and `FALSE` claims correctly
distinguished, subjective claims correctly landed `UNRESOLVABLE`. That 100% is the
*eventual*, independently-verified outcome, not a clean one-shot — getting there
required retrying past real Bradbury-testnet infra issues (none of them evidence- or
prompt-correctness bugs). Full methodology and the honest caveat:
[`docs/FINALIZATION_RATE.md`](docs/FINALIZATION_RATE.md).

## Status

| Phase | State |
|---|---|
| **Gate-zero** | probe ready (`contracts/gatezero.py`) — run first, see `GATEZERO_RUNBOOK.md` |
| **Phase 1 — deterministic core** | LIVE: `swear / challenge / finalize_unchallenged / claim_bond / read_truth` + guards + slash math + greybox |
| **Phase 2 — `resolve()` (WEB_EVENT)** | LIVE — legible text-rendered evidence + a deterministic independent-search proxy (`proxy/`), both verified load-bearing |
| **Phase 3 — real economics** | LIVE — GEN payouts via off-chain relayer (balance-delta proven), `dispute_summary` view, `consumer_escrow` composability proven both ways |
| **Phase 3 — `ONCHAIN_METRIC`** | stubbed (`_settle_onchain`) — pinned-block eth_call sandwich |
| **Phase 4 — tests** | band test passing; deterministic-core + finalization-rate measured live |
| **Phase 5 — frontend** | scaffold note in `frontend/` |

## Quickstart

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # put a funded Bradbury key in ACCOUNT_PRIVATE_KEY

# GATE-ZERO (do this before building resolve()):
python deploy/deploy.py gatezero
python scripts/gatezero_run.py all
#   ...wait ~3 min...
python scripts/gatezero_run.py dt
python scripts/gatezero_run.py read
# fill in GATEZERO_RUNBOOK.md results; if green, proceed.

# Main contract:
python deploy/deploy.py sworn
```

## Repo map

```
contracts/
  gatezero.py        gate-zero probe (run first)
  sworn.py           the SWORN Intelligent Contract (Phase 1 + 2 + 3 live)
  consumer_escrow.py composability proof -- gates its own release on read_truth()
deploy/
  deploy.py          deploy gatezero|sworn to Bradbury, pin address
scripts/
  _gl.py             shared client + raw gen_call read helper
  gatezero_run.py    execute G0-LIVE / G0-TIME probes
  sworn_smoke.py     on-chain smoke: swear/challenge/resolve/claim/payout_proof/dispute
  consumer_smoke.py  on-chain smoke: deploy/deposit/release/get for consumer_escrow
  relay_payouts.py   off-chain payout relayer (plain L1 transfer; see GENLAYER-FEEDBACK.md)
  finrate.py         finalization-rate measurement (live, writes docs/FINALIZATION_RATE.md)
tests/direct/
  test_validator_band.py       THE band test (passing, pure-python)
  test_deterministic_core.py   Phase-1 acceptance checklist (wire to Studio)
  conftest.py                  GRADED_CORPUS -- graded-difficulty statements + real sources
docs/
  CONSENSUS_DESIGN.md   the band, labels, determinism sandwich, timing, evidence, economics
  GENLAYER-FEEDBACK.md  runner quirks + workarounds (a featuring signal)
  FINALIZATION_RATE.md  measured live finalization curve, honestly framed
  BUILD.md              build-on-SWORN: the read_truth() interface + escrow pattern
proxy/
  app.py            deterministic independent-search proxy (Flask, deployed to Render)
  search_proxy.md   design spec -- why determinism-per-round matters
  README.md         deploy + verify steps
frontend/README.md             Phase-5 routes
GATEZERO_RUNBOOK.md             exact run steps + results template
```

Deploy target: **Bradbury (chain 4221)**. Runner: `py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6`.
Pinned SWORN address: `0x9e5Fa968e89642Ae2e10866f1110d878a6dB9510` (see
`deploy/sworn.deployment.json` for the current deployment; this address rotates on
redeploy).
