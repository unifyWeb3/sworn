# Build on SWORN

SWORN is the **bonded dispute layer** for GenLayer: a statement stands as true through
an optimistic challenge window for zero LLM cost; if someone bonds a challenge,
validators converge on a label and the loser is slashed. Any contract can gate its own
release/mint/payout on the settled result — that's the whole point. The pattern:

> Don't trust an off-chain oracle. Gate on a sworn, dispute-tested fact.

## The interface

You only need `read_truth(assertion_id) -> dict`, returning
`{found, status, label, resolved, true}`. Declare it with `@gl.contract_interface` and
call it as a view — no write, no gas, no LLM cost on your side:

```python
@gl.contract_interface
class Sworn:
    class View:
        def read_truth(self, assertion_id: str) -> dict: ...

    class Write:
        pass


class YourContract(gl.Contract):
    sworn_addr: Address

    def __init__(self, sworn_addr: str) -> None:
        self.sworn_addr = Address(sworn_addr)

    @gl.public.write
    def your_gated_action(self, assertion_id: str) -> None:
        truth = Sworn(self.sworn_addr).view().read_truth(assertion_id)
        if truth["resolved"] and truth["true"]:
            ...  # release, mint, payout -- whatever your contract does
        else:
            ...  # refuse, refund, or wait (it may not be resolved yet)
```

`resolved` is `True` once the assertion has settled (`RESOLVED_TRUE` / `RESOLVED_FALSE` /
`RESOLVED_UNRESOLVABLE`); `true` is only `True` for `RESOLVED_TRUE`. Checking both means
you never accidentally treat an unresolved or disputed-but-unsettled claim as confirmed.

## Worked example: `contracts/consumer_escrow.py`

A depositor locks GEN tied to a SWORN `assertion_id` and a beneficiary. `release()`
reads `read_truth()` and transfers the custodied deposit on-chain. ~130 lines, same
idioms as SWORN itself (`get_or_insert_default`, hex addresses, static error strings).

### `release()` has three outcomes, not two

This is the part worth copying, and the part that is easy to get wrong. A consumer
that treats `read_truth()` as a two-way switch — release if `resolved && true`,
otherwise refund — will hand out a **permanent refund while the dispute is still
running**. A `PENDING` or `CHALLENGED` assertion is not false; it is *not yet decided*,
and an asserter who goes on to win has already lost the escrow by then.

| `read_truth()` result | `release()` behaviour |
|---|---|
| `found: false` | raise `[EXPECTED] no such sworn assertion` — nothing to settle against |
| `resolved: false` (`PENDING` / `CHALLENGED` / `RESOLVING`) | raise `[EXPECTED] sworn truth not yet resolved` — **wait**. No refund, no release, no state change |
| `RESOLVED_TRUE` | transfer the deposit to the beneficiary, `outcome = RELEASED` |
| `RESOLVED_FALSE` | refund the depositor, `outcome = REFUNDED` |
| `RESOLVED_UNRESOLVABLE` | refund the depositor, `outcome = REFUNDED` |

The wait case has its own error string, distinct from "not found", precisely so a
polling caller can tell **"wait"** apart from **"denied"** and retry rather than give
up. Because the wait path raises before any mutation, the whole transaction reverts and
the escrow is left byte-for-byte as it was — it stays callable, and the same escrow id
settles normally once SWORN resolves. `tests/direct/test_escrow_states.py` covers each
row above plus the recovery case.

**Why `RESOLVED_UNRESOLVABLE` refunds the depositor.** The escrow's condition was never
affirmatively established. Paying a beneficiary whose claim was never proven would make
"we couldn't tell" behave identically to "yes", which is the wrong default when the
money isn't yours. Refunding restores the status quo instead. This is a policy choice,
not a protocol requirement — if your use case wants the opposite (or a split), that
branch is a single `elif` in `release()`.

**Delivery stage and recipient type both matter.** Both SWORN and this escrow emit
payouts with `on='accepted'`. Two runner facts, established by direct probe (matrix and
tx ids in `docs/GENLAYER-FEEDBACK.md`, "Phase 6"), will bite you if you build here:

1. The SDK default `on='finalized'` defers the transfer until the transaction
   finalizes. It does eventually deliver, but slowly and with no observable signal in
   between: the call reports success while the recipient's balance stays unchanged, and
   nothing distinguishes "queued" from "failed". Unusable for a settlement that must
   report itself paid. Always pass `on='accepted'` explicitly.
2. Even with `on='accepted'`, a transfer to an **EOA** does not pay. Contract-to-contract
   transfers work; contract-to-wallet does not. If your beneficiary is a wallet, you
   cannot complete the payout from inside the contract on this runner, and you will
   need an off-chain delivery step. Design for that now rather than discovering it at
   settlement time.

### Copy this: route delivery, and don't mark settled before it lands

Both SWORN and this escrow route each payout by the recipient's *verified* capability,
and keep "decided" separate from "delivered":

- a recipient that proved it is a contract is paid natively, and the escrow is marked
  `settled` in the same transaction;
- anyone else is marked `pending` — the verdict and recipient are recorded, custody is
  untouched, and `settled` only becomes true when the relayer attests the delivering L1
  transaction hash through `confirm_delivery()`.

Capability is proved by call origin: `register_onchain_recipient()` requires
`sender_address != origin_address`, which only an internal call satisfies, so a wallet
cannot talk itself onto a route that would silently swallow its own payout. You cannot
substitute a probe here — a cross-contract call to a code-less address is an uncatchable
trap that reverts your whole transaction, and a balance read succeeds for both kinds of
address.

If you take one thing from this example, take that split: **a state flag that means
"paid" must never be set by a code path that only *attempted* to pay.**

## Live verification (`scripts/consumer_smoke.py`)

```bash
python scripts/consumer_smoke.py deploy <sworn_address>
python scripts/consumer_smoke.py deposit <assertion_id> <beneficiary_hex> <amount_wei>
python scripts/consumer_smoke.py release <escrow_id>
python scripts/consumer_smoke.py get <escrow_id>
```

Confirmed live on Bradbury: depositing against a `RESOLVED_TRUE` assertion and calling
`release()` settles `outcome=RELEASED`; depositing against a `RESOLVED_FALSE` or
`RESOLVED_UNRESOLVABLE` assertion settles `outcome=REFUNDED` — the gate genuinely
refuses to release on anything but a confirmed `TRUE`.
