# SWORN

**A bonded optimistic oracle on GenLayer.** Post a statement about the real world under bond; it stands as true through a challenge window for zero LLM cost. If challenged, validators read the live web and converge on a label, slashing the loser. Other contracts read the settled truth via `read_truth()` to gate their own escrow, mint, or payout.

> A sworn statement is true until consensus says otherwise.

It is composable infrastructure the ecosystem builds on, and a one-line demonstration of GenLayer's thesis: **no consensus, no settlement.** The value gated is the economic finality of a bonded dispute with **no trusted resolver** — an off-chain server doing this is the captured-oracle problem SWORN exists to kill.

## Status

| Phase | State |
|---|---|
| **Gate-zero** | probe ready (`contracts/gatezero.py`) — run first, see `GATEZERO_RUNBOOK.md` |
| **Phase 1 — deterministic core** | LIVE in `contracts/sworn.py`: `swear / challenge / finalize_unchallenged / claim_bond / read_truth` + guards + slash math + greybox |
| **Phase 2 — `resolve()` (WEB_EVENT)** | **LIVE** — legible text-rendered evidence + a deterministic independent-search proxy (`proxy/`), both verified load-bearing on Bradbury; see `docs/CONSENSUS_DESIGN.md` and the measured curve in `docs/FINALIZATION_RATE.md` |
| **Phase 3 — `ONCHAIN_METRIC`** | stubbed (`_settle_onchain`) — pinned-block eth_call sandwich |
| **Phase 4 — tests** | band test passing; deterministic-core + finalization-rate measured live (Phase 2) |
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
  gatezero.py   gate-zero probe (run first)
  sworn.py      the SWORN Intelligent Contract (Phase 1 + 2 live)
deploy/
  deploy.py     deploy gatezero|sworn to Bradbury, pin address
scripts/
  _gl.py        shared client + raw gen_call read helper
  gatezero_run.py  execute G0-LIVE / G0-TIME probes
  sworn_smoke.py   on-chain smoke: swear/challenge/finalize/resolve
  finrate.py       Phase 2 finalization-rate measurement (live, writes docs/FINALIZATION_RATE.md)
tests/direct/
  test_validator_band.py       THE band test (passing, pure-python)
  test_deterministic_core.py   Phase-1 acceptance checklist (wire to Studio)
  conftest.py                  GRADED_CORPUS — graded-difficulty statements + real sources
docs/
  CONSENSUS_DESIGN.md          the band, labels, determinism sandwich, timing, evidence + search design
  GENLAYER-FEEDBACK.md         runner quirks + workarounds (a featuring signal)
  FINALIZATION_RATE.md         measured live finalization curve (Phase 2, Task 4)
proxy/
  app.py            deterministic independent-search proxy (Flask, deployed to Render)
  search_proxy.md   design spec — why determinism-per-round matters
  README.md         deploy + verify steps
frontend/README.md             Phase-5 routes
GATEZERO_RUNBOOK.md            exact run steps + results template
```

Deploy target: **Bradbury (chain 4221)**. Runner: `py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6`.
