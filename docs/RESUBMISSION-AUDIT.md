# Resubmission audit — go/no-go

Audited fresh against the working tree on branch `settlement-completion`, reading the
contracts and docs as a Builder Program reviewer would, ignoring prior summaries.

## Verdict: **NO-GO as it stands** — the code is ready, the repository is not

> **Current status — 2026-08-07: GO.** This verdict records the state at the time of
> the original audit. Publishing/consistency blockers B1–B5 were closed in commit
> `dd027e3`, and N4 is now fully closed by a finalized independent-recipient payout on
> the published deployment. See [Status of this audit](#6-status-of-this-audit--2026-08-05)
> and the 2026-08-07 addendum in [`LIVE-PROOF.md`](LIVE-PROOF.md#addendum--2026-08-07-independent-recipient-relayer-payout).

The four requested changes are all genuinely implemented, tested, and (where the network
allowed) proven on chain. **Every blocking item below is a publishing/consistency
problem, not a protocol problem.** None requires touching contract logic. Estimated
work: repoint the deployment and fix five documents.

The single worst outcome available today is that a reviewer clicks the contract badge in
the README, lands on the **old** contract, and concludes nothing was fixed.

---

## 1. The four reviewer requests

| # | request | status | evidence |
|---|---|---|---|
| 1 | Separate, idempotent, per-recipient claims | **IMPLEMENTED** | `claim_asserter` / `claim_challenger` / `claim_protocol_fee`, per-recipient flags, `claim_bond` demoted to a router. 35 tests; mutation-checked; live idempotency `+0.000000 / +0.000000` |
| 2 | Release actual custodied funds on-chain | **IMPLEMENTED, correctly scoped** | Live: vault `+0.005000`, sworn `−0.005000`, `__receive__` fired, inside the claim tx. Not possible to a wallet on this runner; routed rather than faked |
| 3 | Escrow cannot refund pending/challenged truth | **IMPLEMENTED** | Live: `release()` vs PENDING left state byte-identical, custody and beneficiary both `+0.000000` |
| 4 | Focused tests for both flows | **IMPLEMENTED** | `test_claims.py` (35) + `test_escrow_states.py` (16); 60 pass; each coverage claim mutation-verified |

Request 1, 3 and 4 are unambiguously satisfied. Request 2 is satisfied to the limit of
what the runner permits, and — importantly — the shortfall is disclosed rather than
papered over.

---

## 2. Blocking findings

### B1 — The published contract is the OLD one (hard blocker)

Every user-facing pointer still targets `0x8666000Ef799ab17B8d7330D3fAdA060b94dF3Cd`,
which runs the **pre-fix** contract: single `payout_claimed` flag, no capability
routing, no escrow wait state.

- `README.md` contract badge (line 13), links (line 18), footer (line 406)
- `deploy/sworn.deployment.json`
- `frontend/sworn-config.js` → `contractAddress`
- `frontend/SWORN Console.dc.html` "Pinned SWORN contract", `SWORN Landing.dc.html`
- the live app at swornic.vercel.app

A reviewer verifying the fix on chain will see the unfixed contract.

**Also inconsistent:** `deploy/consumer_escrow.deployment.json` records
`sworn_addr = 0x9e5Fa968…`, which matches neither the badge address nor the proof
deployment — three different SWORN addresses are referenced across the repo.

**Fix:** redeploy both contracts, repoint the deployment JSONs, frontend config and
README, and redeploy the console. Or, if the reviewer is meant to look at the proof
deployment, say so explicitly and prominently.

### B2 — Frontend expects fields the pinned contract does not return

`frontend/SWORN Console.dc.html::callerSettled()` reads `r.asserter_claimed`,
`r.asserter_pending`, `r.challenger_claimed`, `r.challenger_pending`. The pinned
deployment (`0x8666…`) returns none of them. It fails soft rather than crashing — both
sides read `undefined` → `false` → the UI offers "claim" unconditionally — but the
console as committed is version-skewed against the contract it points at. Resolved by
fixing B1.

### B3 — `README.md` still asserts the *old* escrow behaviour, contradicting the fix

Line 250–253:

> "**Composability proven both ways.** A real consumer contract … **correctly refuses to
> release on anything but a confirmed `TRUE`** — live on Bradbury, `RELEASED` for a
> `TRUE` claim and `REFUNDED` for a `FALSE` one."

This is the exact two-outcome framing that produced the reported defect. It states the
old behaviour as a feature, never mentions the wait state, and a reviewer checking
whether request 3 was addressed could reasonably read this as "unchanged".

Line 245–247:

> "**Delivery is proven by balance-delta** … winner **+0.039000 GEN**, loser
> **−0.039003 GEN** …"

These are the superseded v1 relayer numbers, presented as the current proof of delivery.
The current proof is `docs/LIVE-PROOF.md`, with different numbers and a different model.

Line 326:

> "**Phase 3 — real economics** | **LIVE** — GEN payouts via **settlement-intent +
> off-chain relayer**"

Stale model.

### B4 — `docs/SUBMISSION_SPEC.md` describes the superseded model throughout

At least lines 56, 79–81, 147, 209, 256–258, 311–314, 349–353, 427–428, 473, 492. Sample:

> "Payouts are **settlement intents**: `claim_bond()` flips `payout_claimed`; GEN
> delivery is performed by the off-chain relayer … because GenVM `emit_transfer` is a
> confirmed no-op on the pinned Bradbury runner."

Both halves are now false: claims are per-recipient with routing, and the "confirmed
no-op" finding was itself retracted. Its ABI sample (line 473, 492) still lists
`payout_claimed` as the claim field.

This file is arguably a frozen v1 artifact. If so it needs a header saying so; as it
stands it reads as current specification.

### B5 — `docs/FRONTEND.md` and `docs/FINALIZATION_RATE.md` state retracted findings

`FRONTEND.md` line 166, 238–239:

> "claim records an intent, GEN arrives via the relayer"
> "`claim_bond()` records a settlement intent; GEN arrives via the off-chain relayer —
> every claim surface says so."

`FINALIZATION_RATE.md` line 54–57:

> "**`claim_bond()` does not currently return locked GEN** … `payout_claimed` never
> flips … most likely because `_pay()`'s `chain.Account(...).emit_transfer(...)` call
> reverts"

This cites an API (`chain.Account`) that the repo has since established does not exist
on this runner, and a conclusion that has been retracted in `GENLAYER-FEEDBACK.md`.
Two documents in the same repo now disagree about a load-bearing fact.

---

## 3. Non-blocking findings (disclose, don't necessarily fix)

### N1 — Relayer-route custody is permanently stranded, and this is undocumented

`_pay()` is the only outbound-value path; it is reached only via `_deliver()` on the
`ONCHAIN` route; there is no withdraw, drain or admin-sweep function. So for every
wallet payout: the relayer sends GEN **from its own wallet**, `confirm_delivery()` marks
the claim complete, and **the corresponding bond stays in the contract forever** — it
cannot be sent to a wallet, and no claim path remains once the flag is set.

The live proof shows this concretely: SWORN `0x5609fE38…` holds `0.010000 GEN`, of which
`0.005000` backs an assertion already marked claimed.

This is defensible (the funds are unmovable to wallets regardless) but it is a real
economic property — the relayer is an uncompensated, unreimbursed funding source — and
no document states it. It should be stated before a third party is asked to run a
relayer.

### N2 — Two README claims are stronger than the implementation

- "Settlement is per-recipient, idempotent, and **releases real custody**" — true only
  for contract recipients. The next bullet clarifies, but the headline alone overclaims.
- "**A claim is never marked complete before the money moves.**" — true of the contract's
  own behaviour on the `ONCHAIN` route. On the `RELAYER` route the guarantee ends at the
  relayer's honesty, and this repository contains a live example of a **false
  attestation** (see `docs/LIVE-PROOF.md`). The sentence should be scoped.

### N3 — `escrow.release()` reports `ERR_ALREADY_SETTLED` for a *pending* escrow

`if e.settled or e.pending: raise ERR_ALREADY_SETTLED`. A pending escrow is decided but
**not** settled; the message misdescribes the state a caller is in, and the escrow
deliberately distinguishes those two states everywhere else.

### N4 — The relayer delivery leg was initially unproven live — **CLOSED**

Not a code defect: plain L1 transfers were not being mined during the proof run,
confirmed against a quiet account with a clean nonce. Disclosed in `docs/LIVE-PROOF.md`.
Worth re-running once the network settles, because it is the one path in the settlement
story with no live evidence behind it.

> **Resolved in part, 2026-08-03.** Re-run on the published deployment
> `0x74Cd8e75…`: the delivery transaction mined (`status 0x1`, `0.039 GEN`) and the
> attestation Finalized, with `delivery_ref` reading back as a transaction that
> actually exists. The mechanism now has live evidence behind it. **Still open:** that
> run was a self-transfer — asserter, challenger and relayer were one account — so
> value crossing between two independent parties remains undemonstrated. See the
> addendum in `docs/LIVE-PROOF.md`.

> **Fully resolved, 2026-08-07.** A fresh assertion used distinct accounts for the
> asserter/relayer (`0x3211d141…`) and challenger/recipient (`0xF7f8eD86…`). The false
> assertion resolved for the challenger, the **0.039000 GEN** claim Finalized, L1
> delivery transaction `0xfd9c0260…` succeeded in block `16887273`, the challenger
> balance increased by exactly **0.039000 GEN**, attestation transaction
> `0xa5f9fffb…` Finalized, and the contract reads that L1 hash back as `delivery_ref`.
> The runner's final verification reports `PROOF COMPLETE`. Full transaction lineage
> and balance evidence: the 2026-08-07 addendum in `docs/LIVE-PROOF.md`.

### N5 — Minor

- `frontend/README.md` line 12 lists only `claim_bond` for the detail route; the
  per-recipient claims are not mentioned.
- `README.md` line 374–375 lists "native payout delivery retiring the relayer" as future
  work; it is now partially delivered (contract recipients).

---

## 4. Term sweep

Occurrences scanned across `*.md`, `*.py`, `*.html`, `*.js` (excluding `.venv`, `.git`,
`glstub.py`): `settlement` 129, `payout` 184, `relayer` 116, `emit_transfer` 50,
`claim_bond` 39, `claim_asserter` 32, `claim_challenger` 17, `finalized` 74,
`accepted` 83.

Stale occurrences cluster in exactly five files:

| file | verdict |
|---|---|
| `README.md` | 3 stale passages (B3) + 2 overclaims (N2) |
| `docs/SUBMISSION_SPEC.md` | ~10 stale passages — whole-document model mismatch (B4) |
| `docs/FRONTEND.md` | 3 stale passages (B5) |
| `docs/FINALIZATION_RATE.md` | 1 stale passage citing a retracted finding (B5) |
| `frontend/README.md` | 1 minor omission (N5) |

**Clean and accurate:** `contracts/sworn.py`, `contracts/consumer_escrow.py`,
`docs/CONSENSUS_DESIGN.md`, `docs/BUILD.md`, `docs/GENLAYER-FEEDBACK.md`,
`docs/LIVE-PROOF.md`, `docs/REVIEWER-RESPONSE.md`, `scripts/relay_payouts.py`,
`scripts/sworn_smoke.py`, `tests/direct/*`. The four documents the brief named as needing
to describe the new model — README, `CONSENSUS_DESIGN.md`, `BUILD.md`,
`GENLAYER-FEEDBACK.md` — are correct on capability-based routing, on-chain for contract
recipients, relayer for EOAs, and attestation-after-receipt, **except** for the three
README passages in B3.

---

## 5. Recommendation

**Do not re-tag yet.** In order:

1. Redeploy SWORN + escrow, repoint `deploy/*.json`, `frontend/sworn-config.js`, README
   badge/links/footer, and the console (B1, B2).
2. Fix the three stale README passages (B3).
3. Either mark `docs/SUBMISSION_SPEC.md` as a frozen v1 artifact or update it (B4).
4. Correct `docs/FRONTEND.md` and `docs/FINALIZATION_RATE.md` (B5).
5. Add one paragraph on stranded relayer-route custody (N1) and scope the two README
   claims (N2).
6. Re-run the relayer delivery leg with an independent recipient once the network settles (N4).

After 1–5 this is a **GO**. The protocol work itself needs nothing further.

---

## 6. Status of this audit — 2026-08-05

Items 1–5 were completed in commit `dd027e3` and tagged `submission-v1.1`. Item 6 was
first run as a self-transfer on 2026-08-03, then completed with an independent recipient
on 2026-08-07 (see N4 and `docs/LIVE-PROOF.md`). The final audit status is **GO**. The
only deferred item below is non-blocking and does not affect settlement correctness:

| item | state |
|---|---|
| N3 — `ERR_ALREADY_SETTLED` misdescribes a *pending* escrow | **open, deferred to v2.** It is a wrong error string, not wrong behaviour; fixing it means a contract edit, a redeploy, repointing every surface again, and invalidating the live proof that currently reads back against `0x74Cd8e75…`. Not worth reopening the B1 cycle for. |
| N4 — two-party relayer delivery | **closed 2026-08-07.** Distinct-party `0.039000 GEN` transfer, finalized attestation, contract readback and exact recipient balance delta all verified. |
