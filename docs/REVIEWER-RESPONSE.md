# Response to review — settlement completion

> "Please make bond settlement release the actual custodied funds on-chain with separate,
> idempotent claims for each recipient. Also update the example escrow so pending or
> challenged truth cannot trigger a permanent refund, then add focused tests for both flows."

Both flows are fixed and tested. One part of the first request — releasing to a
**wallet** on-chain — turned out not to be possible on this runner, and rather than
paper over that with a flag that flips while nothing moves (which is the defect you
reported), settlement now routes by *verified* recipient capability and never marks a
claim complete before the money has actually moved. The evidence for every claim below
is reproducible and recorded in [`GENLAYER-FEEDBACK.md`](GENLAYER-FEEDBACK.md).

---

## 1. What we found before changing any settlement code

We re-probed the transfer primitive from scratch, because this repo's previous
conclusion — that `emit_transfer` was a universal no-op — was load-bearing for the old
design. **That conclusion was wrong**, and the correction is the reason on-chain release
is now possible at all.

Two throwaway contracts pinned to the *same* runner SWORN uses. All figures below are
**fully-settled** values, re-read after every transaction reached statusCode 7
(`Finalized`) — never trusting an `ACCEPTED` status. That distinction matters: our own
first pass read balances ~8s after `ACCEPTED` and drew two wrong conclusions from it,
which we then had to correct.

| # | mechanism | target | `on` | recipient Δ (settled) | verdict |
|---|---|---|---|---|---|
| A1 | `emit_transfer` | contract | `accepted` | **+0.005000** | **pays, promptly** |
| A2 | `emit_transfer` | contract | `finalized` | **+0.005000** | **pays, only at finalization** |
| D1 | `emit(value=…).fund()` | contract | `accepted` | **+0.005000** | **pays** |
| B1 | `emit_transfer` | EOA | `accepted` | 0 | never pays |
| B2 | `emit_transfer` | EOA | `finalized` | 0 | never pays |
| C1 | pull → `gl.message.sender_address` | EOA | `accepted` | 0 | never pays |
| E1 | `emit_transfer` | third-party EOA | `accepted` | **0** | never pays |

The ledger reconciles exactly: sender funded 0.06 GEN, 0.025 GEN out, five deliveries,
receiver balance 0.025 GEN, `__receive__` counter 4. E1 targeted a wallet that was *not*
the transaction sender, so gas cannot confound it: that address read
`2.0041238737641955 GEN` before the call and the same figure hours after.

**Finding 1 — the previous no-op diagnosis was a wrong reading of a real symptom.** The
SDK signature is `emit_transfer(*, value, on='finalized')`. `on` exists and is accepted.
The default `'finalized'` defers the transfer until the transaction finalizes. It *does*
deliver — A2 above proves it — but slowly, and with no observable pending state: the
call reports success while the recipient's balance stays unchanged, and nothing
distinguishes "queued" from "failed". Every prior observation window was shorter than
finalization. With `on='accepted'` the same call pays inside the transaction, which is
what a settlement claim requires: pay now, or don't report yourself paid.

**Finding 2 — contract→EOA does not pay, by any mechanism we could find, and waiting
does not help.** Both `on` values, plus the pull shape where the recipient calls in and
value is returned to `gl.message.sender_address`. All of those transactions reached
statusCode 7 with the recipient balance unchanged — a hard failure, not a deferral.
Contract→contract works.

We checked whether a newer runner closes this: SDK v0.3 adds `genlayer.chain.Account`,
documented as able to "emit transfer messages to any address, even if there is no
contract deployed at it". **Bradbury does not serve it** — deploying against the current
`py-genlayer` runner id returned `ACCEPTED` and then `contract not found at address`.

**Finding 3 — capability cannot be probed in-contract.** A *failing* cross-contract
call is an uncatchable trap that reverts the whole transaction, not a catchable error;
`try/except` around it does not help. This is broader than code-less addresses: calling
a method that does not exist on a *real* contract reverts identically, so the two are
indistinguishable from inside the contract. `.balance` succeeds for wallets and
contracts alike and discriminates nothing. A contract therefore cannot ask "can I pay
this address natively?" and branch on the answer.

---

## 2. What settlement does now

### Separate, idempotent, per-recipient claims

`claim_asserter()`, `claim_challenger()`, `claim_protocol_fee()` — independently
callable, in any order, each effective exactly once, each authorized to its own
recipient. `claim_bond()` is retained only as a thin compatibility router with no state
and no additional authority.

The single shared `payout_claimed` flag is gone, replaced by per-recipient state. Five
invariants are enforced and tested:

1. **Idempotency** — a second claim raises `ERR_NOTHING_TO_CLAIM` and moves no value,
   including when mixing `claim_bond()` with the direct claims.
2. **Authorization** — a non-party raises; neither party can take the other's share; the
   fee is admin-only.
3. **Conservation** — `payout_asserter + payout_challenger + protocol_fee == bond +
   challenger_bond`, integer-exact. We verified this against the existing slash math
   rather than imposing it: it already held on all four settlement paths (`TRUE`,
   `FALSE`, `UNRESOLVABLE`, and the optimistic unchallenged path). **No arithmetic was
   changed and there is no discrepancy to report.**
4. **Ordering-independence** — either party may claim first; neither blocks the other.
5. **Pre-resolution** — claims against `PENDING` / `CHALLENGED` / `RESOLVING` raise and
   move nothing.

### Capability-based delivery routing

Because a native transfer to a wallet silently no-ops, delivery is routed by *verified*
capability, and **a claim is never marked complete until its route has actually
delivered**:

| recipient | route | claim marks | delivery |
|---|---|---|---|
| proved it is a contract | `ONCHAIN` | `*_claimed` | native transfer out of custody, same transaction |
| everything else (wallets) | `RELAYER` | `*_pending` | relayer sends the GEN, then attests via `confirm_delivery()`, which sets `*_claimed` |

`*_pending` means *claimed but not yet delivered*. It blocks a second claim without
asserting that money moved; custody is not debited, and the protocol fee still reads as
owed, until an attested delivery lands. `confirm_delivery()` is relayer-only, records
the delivering L1 transaction hash so the attestation is auditable, and refuses to
attest a payout that is not pending — so the two routes cannot double-count one payout.

**Capability is proved, not declared.** `register_onchain_recipient()` accepts a caller
only when `sender_address != origin_address` — true only for an internal call, which a
wallet cannot originate. So a wallet cannot route its own payout into a transfer that
would swallow it, and admin can revoke a registration but never grant one.

This is the honest maximum on this runner: **every payout that *can* settle on-chain
does, inside the claim transaction; every payout that cannot is never reported as
settled until it is delivered and attested.**

---

## 3. The example escrow

`release()` previously treated `read_truth()` as a two-way switch — release on
`resolved && true`, refund otherwise — so a `PENDING` or `CHALLENGED` assertion produced
a permanent refund mid-dispute. It now has a wait state:

| `read_truth()` | behaviour |
|---|---|
| `found: false` | raise `ERR_TRUTH_NOT_FOUND` |
| `resolved: false` (`PENDING`/`CHALLENGED`/`RESOLVING`) | raise `ERR_NOT_YET_RESOLVED` — **wait**, no state change |
| `RESOLVED_TRUE` | release to beneficiary |
| `RESOLVED_FALSE` | refund depositor |
| `RESOLVED_UNRESOLVABLE` | refund depositor (choice documented in [`BUILD.md`](BUILD.md)) |

The wait case has a distinct error so a polling caller can tell "wait" from "denied",
and it raises before any mutation, so the escrow is left byte-for-byte unchanged and the
same escrow id settles normally once SWORN resolves. The escrow carries the same
delivery routing, since its beneficiary may equally be a wallet.

---

## 4. Tests

`tests/direct/test_claims.py` (35) and `tests/direct/test_escrow_states.py` (16), plus
the pre-existing suite: **60 passing**, `py_compile` clean on every touched file.

These drive the **real contract source**, not a mirror of it. `genlayer` is a GenVM-only
module, so previously these tests could only re-implement the logic they were checking
(see `test_validator_band.py`'s `band_agree`). `tests/direct/glstub.py` is a small
in-process stand-in — storage containers, message context, value custody, the transfer
seam, and transaction atomicity — that lets `contracts/sworn.py` and
`contracts/consumer_escrow.py` be imported and executed as written. It deliberately does
not model consensus; that remains covered by `test_validator_band.py` and live runs, and
the file says so.

Value movement is real inside the harness, which is what makes "moves no value"
checkable rather than decorative. Every claim of coverage below was **mutation-tested** —
we broke the contract and confirmed the suite fails:

| mutation | result |
|---|---|
| restore the single shared claim flag | 2 claim tests fail |
| restore the old two-way escrow refund logic | 6 escrow tests fail |
| assume every recipient can receive natively | 6 tests fail |
| mark claimed regardless of whether delivery happened | 5 tests fail |
| let a wallet self-register as on-chain capable | 1 test fails |
| escrow assumes every recipient can receive natively | 4 tests fail |

One honest note: the "flag set only after the transfer" ordering cannot be distinguished
by test, because transaction atomicity makes both orderings equivalent — a raise reverts
storage either way. The source is written transfer-first regardless, and the test says
plainly that it does not prove ordering.

---

## 5. Two things worth fixing upstream

1. **`on='finalized'` fails silently rather than reverting.** Combined with Bradbury's
   finalization behaviour, the SDK's *default* value quietly discards transfers. This
   cost this project an entire phase and produced a confidently wrong conclusion in our
   own notes.
2. **Contract→EOA value transfer appears unsupported, with no error either way**, and
   there is no catchable way to detect it in advance — the natural probe is an
   uncatchable trap. An `extcodesize` equivalent, or making a call to a code-less
   address a catchable `UserError`, would let contracts route payouts safely instead of
   maintaining a registry.
