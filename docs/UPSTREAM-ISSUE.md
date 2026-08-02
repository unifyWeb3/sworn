# Outbound value transfer: EOA transfers fail silently, `on='finalized'` delivers invisibly, and neither is detectable from inside a contract

**Summary:** A contract can pay an EOA, get no revert and a `Finalized` status, and the money never arrives — and because a failing cross-contract call is an uncatchable trap rather than a catchable error, the contract cannot detect this in advance or afterwards, so it will mark the payout settled while the funds are still sitting in custody.

**Runner:** `py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6`
**Network:** Bradbury (chain 4221)
**Contract-side SDK generation:** pre-v0.3 layout (`genlayer.gl` / `genlayer.py` namespaces; `Keccak256` at `genlayer.py.keccak`; `emit_transfer` keyword-only). Pinned by the runner id above.
**Client:** `genlayer-py` 0.18.0, `web3` 7.16.0, `eth-account` 0.13.7
**Python:** 3.12.3 (CPython)

Three related findings. They are filed together because the severity is in the
combination, not in any one of them: each alone is a rough edge, but together they make
"marked paid, never paid" the *default* outcome for a contract paying a wallet.

Method throughout: throwaway contracts, balances read before and after each call, and —
after an early misreading of our own — **re-read again once every transaction reached
statusCode 7 (`Finalized`)**, because short post-`ACCEPTED` reads on this network are
not settled state. All balance figures below are the fully-settled values.

Probe addresses:

- sender contract `0x85D177CFaF1AC20ab61EBAe3b5883b3B0615F616`
- receiver contract `0xb66394c72f48764106BdCB0eE8dCE2E46c481A7E` (payable `__receive__` plus a `fund()` method, both counting)
- third-party EOA `0xF7f8eD86C8b528859d1923046e3c4efC5Eb80009`

---

## Finding 1 — `on='finalized'` (the SDK default) delivers only at finalization, with no way to observe the pending transfer

`ContractProxy.emit_transfer(*, value, on='finalized')` defaults to applying the
transfer when the transaction *finalizes*, not when it is accepted. That is presumably
by design. The problem is that the wait is long and completely opaque: the emitting call
returns success immediately, the recipient's balance stays unchanged for as long as
finalization takes, and nothing in the receipt or in any queryable state distinguishes
"queued, pending finalization" from "failed".

The same transfer, to the same contract, both ways:

| target | `on` | tx | outcome (settled) |
|---|---|---|---|
| contract | `accepted` | [`0x1bf78eda…c62a04d`](https://explorer-bradbury.genlayer.com/tx/0x1bf78eda9e581e5e9cf6f06b49e28a6f52bd1947f59e34ad484f9c992c62a04d) | sender −0.005 GEN, recipient **+0.005 GEN**, `__receive__` fired — promptly |
| contract | `finalized` | [`0xcaa3e462…44d8bdb7`](https://explorer-bradbury.genlayer.com/tx/0xcaa3e462c0a5dd834f86bf3bba3429fc7ef9b0e2f4fccacc73c7187044d8bdb7) | same amounts, but **only after finalization** |

The `finalized` transfer showed a zero delta ~8 seconds after `ACCEPTED`, and was still
absent at a later mid-run checkpoint. It had landed by the time we reconciled after the
transaction reached statusCode 7. We confirmed that arithmetically rather than by
inference: across the session the receiver's `__receive__` counter reached **4**, while
only **3** `emit_transfer` calls used `on='accepted'` — the fourth is this one. Custody
out (0.025 GEN) and receiver balance (0.025 GEN) reconcile exactly across five
deliveries.

**Expected:** either the pending transfer is observable — a receipt entry, a queryable
pending-emission state, or a documented warning at the call site — or the default is the
stage that applies promptly.

**Actual:** the call reports success, the value does not move for the entire
finalization interval, and nothing anywhere indicates a transfer is outstanding. A
payout path built on the default looks broken for an extended, unpredictable period, and
looks identical to one that has genuinely failed.

This default led us to incorrectly conclude that `emit_transfer` was non-functional,
until we isolated the interaction with `on='finalized'`.

**Suggested fix:** surface pending emissions in the receipt, or document the
finalization dependency prominently in the `emit_transfer` docstring. Given how long
finalization can take here, `'finalized'` as the default is a sharp edge for anything
interactive.

---

## Finding 2 — contract → EOA transfers never pay, even after finalization, with no error

With `on='accepted'`, contract→contract works. Contract→EOA does not, by any mechanism
we could find, and — unlike Finding 1 — waiting does not fix it. Every transaction below
reached statusCode 7 (`Finalized`), and the EOA balances are still unchanged.

| # | mechanism | target | `on` | tx | recipient Δ (settled) |
|---|---|---|---|---|---|
| A1 | `emit_transfer` | contract | `accepted` | [`0x1bf78eda…c62a04d`](https://explorer-bradbury.genlayer.com/tx/0x1bf78eda9e581e5e9cf6f06b49e28a6f52bd1947f59e34ad484f9c992c62a04d) | **+0.005 GEN** |
| A2 | `emit_transfer` | contract | `finalized` | [`0xcaa3e462…44d8bdb7`](https://explorer-bradbury.genlayer.com/tx/0xcaa3e462c0a5dd834f86bf3bba3429fc7ef9b0e2f4fccacc73c7187044d8bdb7) | **+0.005 GEN** (delayed — Finding 1) |
| D1 | `emit(value=…).fund()` | contract | `accepted` | [`0x2c4e648c…95583ae1`](https://explorer-bradbury.genlayer.com/tx/0x2c4e648cc366084eeab0a1a5ae0e508e66b08316cf160f4c279b427795583ae1) | **+0.005 GEN** |
| B1 | `emit_transfer` | EOA | `accepted` | [`0xbc81a7c0…7e0504d0`](https://explorer-bradbury.genlayer.com/tx/0xbc81a7c0f831e3504be4702116603a7c996bfda2c20f182807f57dbd7e0504d0) | **0** |
| B2 | `emit_transfer` | EOA | `finalized` | [`0x7f81d870…943858b9`](https://explorer-bradbury.genlayer.com/tx/0x7f81d870c0d11948681aa142d3840c146927786e52cd8528675840c7943858b9) | **0** |
| C1 | `emit_transfer` to `gl.message.sender_address` (pull shape) | EOA | `accepted` | [`0x71ac010a…bb9eae4f`](https://explorer-bradbury.genlayer.com/tx/0x71ac010a20bfec8017c95a33d67866b2cc38f00efb52fc49566a40f5bb9eae4f) | **0** |
| E1 | `emit_transfer` | third-party EOA | `accepted` | tx hash not captured — the client crashed on a DNS failure mid-run. The call is recorded in the sender contract's own on-chain log, and the target balance was verified over a multi-hour window | **0** |

E1 deliberately targeted a wallet that was **not** the transaction sender, so gas cannot
confound the reading. That address read `2004123873764195400` wei before the call and
`2004123873764195400` wei after — identical, hours later.

The sender contract's custody reconciles with the contract-target deliveries alone:
funded 0.06 GEN, 0.025 GEN out, five deliveries, all five to the receiver contract. None
of the four EOA-targeted attempts moved anything.

**It does not revert. It reports success. Nothing moves.**

**Expected:** either the transfer lands, or the call fails loudly — a revert, or an
error string in the receipt.

**Actual:** silence in both directions. The emitting contract's balance is unchanged,
the recipient's balance is unchanged, no error is raised at the call site, and the
transaction finalizes cleanly.

**Is this intended?** SDK v0.3's `genlayer.chain.Account` is documented as usable "to
emit transfer messages to any address, even if there is no contract deployed at it",
which reads like this gap being closed. But Bradbury does not serve that runner:
deploying a v0.3-style contract against the current `py-genlayer` id returned `ACCEPTED`
and then `contract not found at address` on read. **If EOA payout works on a newer
runner, telling us which runner id Bradbury accepts would resolve this for us
entirely.**

Consequence today: bonds custodied by a contract cannot be returned to the wallets that
posted them from inside the contract. Any protocol that takes user deposits and pays
users back needs an off-chain delivery step.

---

## Finding 3 — a failing cross-contract call is an uncatchable trap, so capability cannot be probed

Given Finding 2, a contract that pays out wants to branch: transfer natively where that
works, hand off to a relayer otherwise. That requires distinguishing "there is code at
this address" from "this is a wallet". There is no `extcodesize` equivalent and
`.balance` succeeds for both, so the natural probe is a cross-contract call.

Call form under test, identical in all three cases:

```python
gl.get_contract_at(Address(target)).view().stats()
```

wrapped in `try/except Exception`, with a log append **before** the call and **after**
it, so an empty log distinguishes "the transaction reverted" from "the except branch
ran". Probe contract `0x6b78F486b9285ddeF27c919198912c69b02f4f2A`, one target per
transaction.

| case | target | tx | log after the call |
|---|---|---|---|
| control (append only) | — | [`0x023c9708…55cbc09f`](https://explorer-bradbury.genlayer.com/tx/0x023c9708591cb8bce2108be6f4d827907df3c76b231cd63a012ce0a355cbc09f) | `mark:control` — writes persist |
| (a) contract that **has** `stats()` | `0xb66394c7…6c481A7E` | [`0x69d9f4ab…ad4f683b`](https://explorer-bradbury.genlayer.com/tx/0x69d9f4abe6e607a642a7395a1cb5174effbb292ae924cf101934ef30ad4f683b) | `BEFORE`, `OK:{…}`, `AFTER` — call succeeds, tx survives |
| (b) contract that **lacks** `stats()` | `0x034fec2f…de9b717D` | [`0x3fb1b8ec…472e3dd4`](https://explorer-bradbury.genlayer.com/tx/0x3fb1b8ec48147ac5792b72a5de3682c4d3019a5f8c881b4d8b9262cb472e3dd4) | **nothing — transaction reverted** |
| (c) address with **no code** (EOA) | `0xF7f8eD86…5Eb80009` | [`0x9d742070…53d2e0a3`](https://explorer-bradbury.genlayer.com/tx/0x9d742070d61424bf9cd58d4f08fe3c75eb80c99458df412e0ff3263553d2e0a3) | **nothing — transaction reverted** |

All four transactions polled `ACCEPTED`. The probe contract's log was then re-read
twelve times over roughly nine minutes and stayed at four entries — cases (b) and (c)
never appeared. So this is a genuine rollback, not the read lag that caught us in
Finding 1.

Note case (b): a **method-not-found on a real contract** reverts exactly like a call to
a code-less address. The trap is therefore not specific to EOAs — any failing
cross-contract call is uncatchable — and (b) and (c) are indistinguishable from inside
the contract, which also rules out using the failure *mode* as a signal.

This is also how we found it: an earlier probe put three candidate signals in one
method and returned an empty log for *both* target types, because the trap rolled back
the entries the earlier signals had already written.

**Expected:** a failing cross-contract call raises a catchable `UserError`, so the
calling contract can recover and choose another path.

**Actual:** it traps and reverts the entire transaction. `try/except Exception` around
the call does not help — the `except` branch is never reached, evidenced by the
`BEFORE` append being rolled back along with everything else.

**Scope of this claim:** we tested one call form (the `.view()` proxy path) against
three target classes. We did not test the `emit()` path or `gl.evm` calls, so this is
"a failing `.view()` cross-contract call is uncatchable", not a claim about every call
surface.

**Request:** either an `extcodesize`-equivalent, or make a failing cross-contract call
raise a catchable `UserError` rather than trapping. Either one lets contracts route
payouts safely instead of guessing.

---

## Why these matter together

Individually each is a rough edge. Together they make it easy to ship a contract that
marks a payout settled while the money never left custody — with no revert, no error
string, and a clean `ACCEPTED` status. That is a failure mode a developer will only
catch by diffing balances, which is not the first thing anyone does.

Related: `ACCEPTED` (statusCode 5) also proved insufficient as evidence of persistence
here — a deploy against an unserved runner id reported `ACCEPTED` and then `contract not
found at address`.
