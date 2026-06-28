# Gate-Zero Runbook

Run this **before** building/enabling `resolve()`. ~1–1.5 hr. It confirms the two things the SDK source couldn't prove on its own.

## Setup (once)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# edit .env: ACCOUNT_PRIVATE_KEY=0x...   (a Bradbury key funded from the faucet)
```

## Steps

```bash
# 1. Deploy the probe
python deploy/deploy.py gatezero
#    -> prints address + explorer link; pins deploy/gatezero.deployment.json

# 2. G0-LIVE — trivial run_nondet_default round must finalize
python scripts/gatezero_run.py const
python scripts/gatezero_run.py read     # expect nondet_rounds=1, last_label=TRUE

# 3. G0-TIME — datetime read in a deterministic write, twice, ~3 min apart
python scripts/gatezero_run.py dt
#    ...wait ~3 minutes...
python scripts/gatezero_run.py dt
python scripts/gatezero_run.py read     # expect prev_dt < last_dt, both writes finalized

# 4. G0-FEES — note the fee object the writes used (from the deploy/run output / explorer)
```

## Results — fill in and keep

```
G0-LIVE  probe_const finalized?            [ ] yes  [ ] no   txId: ______
         get_state nondet_rounds == 1?     [ ] yes  [ ] no   last_label: ______
G0-TIME  both probe_dt writes finalized?   [ ] yes  [ ] no
         last_dt advanced vs prev_dt?      [ ] yes  [ ] no   prev: ______  last: ______
         datetime network-set (not spoof)? [ ] yes  [ ] unsure
G0-FEES  nondet write fee shape:           ____________________________________________
```

## Interpreting it

- **G0-LIVE no** → consensus wiring / runner / fees problem. Fix before any further build. Check `python -c "import genlayer_py"` works, the key is funded, and the runner hash matches.
- **G0-TIME finalizes + advances** → PATCH-1 timing is sound. Proceed: deploy `sworn`, run the deterministic-core checklist, then `enable_resolve(True)` only after the finalization-rate test.
- **G0-TIME does NOT finalize** → `message_raw["datetime"]` is per-validator, not shared. Do **not** build `resolve()` on it. Pivot timing to a bonded keeper (bond slashable for dishonest advancement) or an EVM-block anchor via the ghost contract, then revisit PATCH-1.

Log anything surprising in `docs/GENLAYER-FEEDBACK.md`.
