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
reads `read_truth()` and settles to the beneficiary only if the claim resolved `TRUE`;
otherwise the deposit returns to the depositor. ~90 lines, same idioms as SWORN itself
(`get_or_insert_default`, hex addresses, static error strings).

**One caveat that applies to *any* contract built this way, not just SWORN**:
`emit_transfer` (the GenVM primitive for a contract to push native GEN to an address)
is confirmed broken/no-op on the current Bradbury runner — see
`docs/GENLAYER-FEEDBACK.md`. So `release()` records a settlement intent
(`settled` + `outcome`) rather than attempting a direct transfer; delivery is the same
non-custodial relayer pattern SWORN's own `claim_bond()` uses (a separately funded
off-chain wallet sends a plain signed L1 transaction once it sees the intent). If you
build on SWORN today, design your own payout path the same way until GenVM's transfer
primitive works.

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
