# Live proof — reworked settlement on Bradbury

> ### ⚠️ Validation artifact — not production state
>
> **Assertion `0xe52443c032dd908fc1cceda41a7a677654ca4e241d23c3aa4dac8a2d90ecbedf`**
> on SWORN `0x5609fE382AD859bb48eef92c4634253B384A09a8` carries
> `asserter_claimed = True` with
> `delivery_ref = 0x56e343f9850f79eb2c9d8456987833c63c7388a6595f680b4e4a00d3bbbe6e4d`
> — **a transaction that does not exist on chain.**
>
> This record is **deliberately preserved**. It was produced by the pre-fix live-proof
> driver, which attested a delivery without first confirming the transfer had landed.
> It is the evidence for the defect described in §"The bug this run found" below, and
> the reason `scripts/relay_payouts.py` now verifies a receipt before attesting.
>
> Do not read it as production state, and do not treat it as a settled payout:
>
> - it lives on a **throwaway proof deployment**, not on the submission contract;
> - the deployment it belongs to (`0x5609fE38…`) exists only to produce this document;
> - no funds were delivered against it, and the corresponding `0.005 GEN` is still in
>   the contract's custody;
> - it is **not** reachable from any user-facing surface — the console reads the
>   submission deployment, not this one.
>
> If this repository is ever re-run end to end, this artifact should be reproduced or
> removed deliberately, never silently inherited.

Everything below was run against a fresh deployment of the reworked contracts on
Bradbury (chain 4221), reading balances from chain. Nothing here is inferred from an
`ACCEPTED` status.

| contract | address |
|---|---|
| SWORN | [`0x5609fE382AD859bb48eef92c4634253B384A09a8`](https://explorer-bradbury.genlayer.com/address/0x5609fE382AD859bb48eef92c4634253B384A09a8) |
| PayeeVault (test contract recipient) | `0xac639b4e90D79D096155228B6b82c2F0aC065409` |
| ConsumerEscrow | [`0x7DDFac5ec576270F2d9ff1685B4e5d4999E4Bf57`](https://explorer-bradbury.genlayer.com/address/0x7DDFac5ec576270F2d9ff1685B4e5d4999E4Bf57) |

Parameters for the run: `window_secs=150`, `min_bond=0.002 GEN`, bond `0.005 GEN`,
escrow deposit `0.004 GEN`.

---

## 1. Custody is real

`swear()` called by the vault contract, `0.005 GEN` attached:

```
CUSTODY : sworn 0.000000 -> 0.005000 GEN
asserter: 0xac639b4e90D79D096155228B6b82c2F0aC065409  (the vault)
route   : ONCHAIN
```

tx [`0x13f82ef2…f20b532f`](https://explorer-bradbury.genlayer.com/tx/0x13f82ef2ed0674e6f8daa3cd44cfb6bb5411ef87987f86fc7e0dd6d1f20b532f)

The `ONCHAIN` route was earned, not configured: the vault called
`register_onchain_recipient()` from its own code
(tx [`0xe7e61733…0291eff6`](https://explorer-bradbury.genlayer.com/tx/0xe7e6173364abfc3c517ed75f3f0c890071d88999198e1b93ab5408300291eff6)),
which arrives with `sender_address != origin_address` — the proof a wallet cannot forge.

## 2. The ONCHAIN route releases custody, inside the claim transaction

After `finalize_unchallenged()` settled it `RESOLVED_TRUE` with
`payout_asserter = 0.005000`, the vault called `claim_asserter()`
(tx [`0x8ac18f76…b13b4d11`](https://explorer-bradbury.genlayer.com/tx/0x8ac18f762d25c4434d217cf094bb8767c340597cf3be6af638fb415fb13b4d11)):

```
*** ON-CHAIN PAYOUT ***
vault  : 0.005000 -> 0.010000 GEN  (+0.005000)
sworn  : 0.005000 -> 0.000000 GEN  (-0.005000)
claimed=True pending=False
```

The vault's own log records `recv=5000000000000000` — its `__receive__` fired. **Real
custodied GEN left the contract and arrived at the recipient, in the claim transaction.**
This is the thing the review asked for.

## 3. Claims are idempotent

Same claim again
(tx [`0x8b7c4021…3fc459bd`](https://explorer-bradbury.genlayer.com/tx/0x8b7c40212ea5d39d048b8350dfb85ff4a0ae21237d07683b2bee717a3fc459bd)):

```
vault delta: +0.000000 GEN   sworn delta: +0.000000 GEN
```

Not one wei moved. (The vault's log shows two `claim->` lines because the vault records
its own *request*; the emitted sub-call reverted on SWORN's side, which is what the zero
deltas show.)

## 4. The RELAYER route does not report itself paid

A **wallet** asserter (`0xF7f8eD86…5Eb80009`) swore, settled `RESOLVED_TRUE`, and called
`claim_asserter()`
(tx [`0xfd9ef47b…576bddcb`](https://explorer-bradbury.genlayer.com/tx/0xfd9ef47b580cd4a435c403d5c30cd425e030de3b34ece4bd118dbb43576bddcb)):

```
*** RELAYER ROUTE ***
wallet : 1.997303 -> 1.995465 GEN (-0.001838, gas only)
sworn  : 0.005000 -> 0.005000 GEN (+0.000000, custody HELD)
claimed=False  pending=True
```

Exactly the intended behaviour: the wallet is **not** paid natively, the claim is **not**
marked settled, and custody stays in the contract.

## 5. Escrow refuses to settle unresolved truth

Escrow `0xceca1244…bc844337`, deposit `0.004 GEN`, against an assertion still `PENDING`.
`release()` called
(tx [`0x3942e0eb…d8d57b33`](https://explorer-bradbury.genlayer.com/tx/0x3942e0eba92989643c108e13752c08655232aa575835cd1f16145bcbd8d57b33)):

```
truth          : {'status': 'PENDING', 'resolved': False, 'true': False}
escrow before  : settled=False pending=False outcome='' recipient='' route=''
escrow after   : settled=False pending=False outcome='' recipient='' route=''
STATE UNCHANGED: True
escrow custody : 0.008000 -> 0.008000 GEN  (+0.000000)
beneficiary    : 1.995465 -> 1.995465 GEN  (+0.000000)
```

**The reported defect is fixed on-chain**: pending truth triggers no refund, no release,
and no state change whatsoever.

## 6. …and the escrow still works afterwards

Same escrow, after the assertion settled `RESOLVED_TRUE`
(tx [`0xa3d77f93…044c54fd`](https://explorer-bradbury.genlayer.com/tx/0xa3d77f93064230c17a0265cac9fb08ad87fc6eab33f80a12e772b43d044c54fd)):

```
settled=False  pending=True  outcome='RELEASED'  route='RELAYER'
recipient=0xF7f8eD86C8b528859d1923046e3c4efC5Eb80009
escrow custody: 0.008000 -> 0.008000 GEN
```

The earlier refusal left nothing poisoned: it decided correctly (`RELEASED` to the
beneficiary), and — the beneficiary being a wallet — held custody as `pending` rather
than claiming to have paid.

---

## What this run did NOT prove, and one bug it found

### The off-chain delivery leg could not be exercised

The `RELAYER` route's second half — actually sending the GEN by plain L1 transaction —
**could not be demonstrated during this run, because plain L1 transfers were not being
mined on Bradbury at the time.** Three separate attempts produced a transaction hash and
then nothing: `not found` on receipt lookup, recipient balance unchanged.

This is not our code. Verified from a *quiet* account with no in-flight GenVM
transactions (`nonce latest == pending == 10`), a `0.001 GEN` transfer still had no
receipt after 150 s. The whole session ran against a congested network — constant
`pipeline backpressure (l1_sender_commit)`, `BlockPubdataLimitReached`, and consensus
transactions taking 60–95 s to reach `ACCEPTED`.

Note this contradicts the v1 finding that a plain signed L1 transfer "settles instantly".
It did then; it does not right now. The mechanism is unchanged — the network conditions
are not.

### The bug this run found

The first driver sent the delivery and **immediately attested it** via
`confirm_delivery()`, without checking that the transfer had landed. It had not. So the
contract now carries, on assertion `0xe52443c0…`, `asserter_claimed=True` with
`delivery_ref = 0x56e343f9…bbbe6e4d` — **a transaction that does not exist on chain.**

That is the reported defect class ("marked settled, never paid") reappearing at the
relayer's trust boundary, and it is worth stating plainly: *the on-chain guarantee stops
where the relayer's honesty begins.* The contract cannot verify an L1 hash from inside.

`scripts/relay_payouts.py` now closes the gap it can close: it takes the pending nonce,
waits for the receipt, checks `status == 1`, and **refuses to attest** otherwise. That
record above is left on-chain deliberately as the evidence.

### Also discovered: a contract source-size limit

The reworked `sworn.py` at 55.6 KB could not be deployed — 19 consecutive
`BlockPubdataLimitReached` rejections over ~10 minutes, while a 1.8 KB contract deployed
fine. The whole source is the transaction payload. Compressing the added prose to
51.5 KB deployed on the first attempt. Worth knowing before a contract grows: the
documentation you put *in* the contract competes with your ability to deploy it.

---

## Ledger reconciliation

Final state, all reads:

```
sworn   0x5609fE38…4A09a8   balance 0.010000 GEN   count=3   custodied_balance=0.010000
vault   0xac639b4e…C065409  balance 0.010000 GEN
escrow  0x7DDFac5e…9E4Bf57  balance 0.008000 GEN
```

- vault: funded `0.010`, bonded `0.005`, paid back `0.005` → `0.010` ✓
- sworn: three assertions; the vault's `0.005` was released on-chain, the wallet's
  `0.005` and the escrow-test assertion's `0.005` remain in custody → `0.010` ✓
- escrow: two deposits of `0.004` → `0.008`, both undelivered (wallet beneficiary) ✓

---

# Addendum — 2026-08-03: the relayer delivery leg, on the published deployment

> **Different contract from everything above.** Every address and hash in the sections
> preceding this line belongs to the throwaway proof deployment SWORN
> `0x5609fE382AD859bb48eef92c4634253B384A09a8`. Everything in this addendum belongs to
> the **published submission deployment** SWORN
> [`0x74Cd8e753E970D2D70Bfca46068e10CEEb6d9B99`](https://explorer-bradbury.genlayer.com/address/0x74Cd8e753E970D2D70Bfca46068e10CEEb6d9B99)
> — the address the README badge, `deploy/sworn.deployment.json` and the console all
> point at. Do not read the two runs as one continuous ledger.

The main run above could not exercise the `RELAYER` route's delivery leg: plain L1
transfers were not being mined on Bradbury at the time. That left it, in the words of
`docs/RESUBMISSION-AUDIT.md` N4, *"the one path in the settlement story with no live
evidence behind it."*

It was re-run on **2026-08-03** once the network settled. It worked.

| | |
|---|---|
| contract | SWORN `0x74Cd8e753E970D2D70Bfca46068e10CEEb6d9B99` (published) |
| assertion | `0x11e1fa7902646a2f729359975f24322c9d0cfcb10c59c4badf894a67ce92f9fa` |
| status | `RESOLVED_TRUE`, bond `0.020000 GEN` per side |
| delivery tx (L1) | [`0xcb58cda1…d0e6a271`](https://explorer-bradbury.genlayer.com/tx/0xcb58cda188b9d47eb7dd6bd572a4535bce358e6b855522ffa32e3f82d0e6a271) — mined, `status 0x1`, value **0.039000 GEN** |
| attestation tx | [`0xae0d7ff3…992a5691`](https://explorer-bradbury.genlayer.com/tx/0xae0d7ff3791a05eed44b0e58399e6dddba9c23256115d32c0322d877992a5691) — **Finalized** (statusCode 7) |

Read back from the published contract, not inferred from transaction status:

```
asserter_claimed   = True
asserter_pending   = False
delivery_ref       = 0xcb58cda188b9d47eb7dd6bd572a4535bce358e6b855522ffa32e3f82d0e6a271
```

`0.039` is the arithmetic the contract intends: two `0.020` bonds, minus the 2.5%
protocol fee.

## What this does and does not prove

**It proves the attestation is now backed by a real transaction.** `delivery_ref` resolves
to a transaction that exists, was mined, and succeeded. Set that against the artifact at
the top of this document — assertion `0xe52443c0…` on the *old* deployment, whose
`delivery_ref = 0x56e343f9…` points at nothing at all. Same field, same code path, and
the difference between them is the receipt check that `scripts/relay_payouts.py::send_native`
now performs before it will attest: pending nonce, `wait_for_transaction_receipt`, require
`status == 1`, raise otherwise. That check is what closed the gap.

**It proves plain L1 transfers mine again on Bradbury.** The condition that blocked the
main run was transient network congestion, not a defect in this code and not a permanent
property of the chain.

**It is not an independent-recipient payout, and no balance delta evidences it.** On this
assertion the asserter, the challenger and the relayer are all the same account,
`0x3211d1419709682b81c53CC51cb63622E25488d3`. The delivery transaction's `from` and `to`
are therefore identical — the account paid itself, and its net position moved by gas
alone. This run exercises the **mechanism** end to end (resolve → route to `RELAYER` →
send → confirm receipt → attest → contract reads delivered); it does **not** demonstrate
value crossing between two parties. A two-party run needs a fresh assertion with a
distinct challenger, and has not been performed on this deployment.

**Provenance.** The hashes above come from the relayer's local `scripts/.relay_state.json`,
which is gitignored and therefore not part of this repository — which is exactly why every
one of them is verified here by reading the chain and the contract back, rather than by
trusting that file. The same rule the relayer must follow applies to its own bookkeeping.

---

# Addendum — 2026-08-07: independent-recipient relayer payout

This run closes the limitation of the 2026-08-03 self-transfer. It uses the same
published SWORN deployment, but the asserter/relayer and challenger/recipient are two
distinct accounts. The complete staged runner (`status → swear → challenge → resolve →
claim → deliver → attest → verify`) finished successfully.

| | |
|---|---|
| network | Bradbury, chain id `4221` |
| contract | SWORN `0x74Cd8e753E970D2D70Bfca46068e10CEEb6d9B99` (published) |
| asserter / relayer | `0x3211d1419709682b81c53CC51cb63622E25488d3` |
| challenger / recipient | `0xF7f8eD86C8b528859d1923046e3c4efC5Eb80009` |
| statement | `The Eiffel Tower is located in London, United Kingdom.` |
| source | `https://en.wikipedia.org/wiki/Eiffel_Tower` |
| bond | `0.020000 GEN` per side |
| assertion | `0x7fda067ae030b7f5cc4e3a8a8393a77822bc86f05730c8c68bb971f71e6dc313` |
| swear tx | `0x0196ed51e9814a80d265ab07fe1acd557bd32ef5dac75a11f71b6043630d50fb` |
| challenge tx | `0xa284d49b5839271a2ecacd1af15207ff67b1ee22ec5656e0e6d3babdd641a77a` |
| resolve tx | `0x1a3b0eb543f489cbdcefa5dda0b6d699f5c35ea16c7a72c227c7fb131281f3d4` |
| claim tx | `0x5bab8be76084c0731ab776814cd62a1d1acaaee961814ff66aba01cbec5e9f8e` |
| L1 delivery tx | `0xfd9c026023791d3ee77a9a78819c04dc7e34fffecff9dce0a52676a094102a3d` |
| attestation tx | `0xa5f9fffb3c69a2ba77bb8142275e326fd08c24346edf2e9940251cb7b37c3c8c` |

Finalized contract state, read back by the verifier:

```text
status              = RESOLVED_FALSE
label               = FALSE
payout_challenger   = 39000000000000000  (0.039000 GEN)
challenger_claimed  = True
challenger_pending  = False
delivery_ref        = 0xfd9c026023791d3ee77a9a78819c04dc7e34fffecff9dce0a52676a094102a3d
```

The delivery transaction succeeded (`status = 1`) in block `16887273`, from the
asserter/relayer to the independent challenger, for exactly
`39000000000000000 wei` (**0.039000 GEN**). Balance evidence corroborates the receipt:

```text
challenger before = 1.983688 GEN
challenger after  = 2.022688 GEN
challenger delta  = +0.039000 GEN

relayer before    = 1.117186 GEN
relayer after     = 1.078183 GEN
relayer delta     = -0.039004 GEN  (delivery plus gas)
```

The verifier independently revalidated assertion identity and semantics, the distinct
participants, finalized claim and attestation transaction ids, `delivery_ref`, the L1
receipt's sender/recipient/value, and the exact challenger balance delta. Every check
passed, ending with:

```text
PROOF COMPLETE: relayer delivery mechanism verified with two distinct parties
```

This is the missing independent-recipient evidence: value crossed from the relayer to a
different wallet, the recipient received the exact on-chain payout, and the published
contract durably records the same successful delivery transaction.
