# Outbound value transfer: silent no-ops on `on='finalized'` and on EOA targets, and no catchable way to detect either

**Runner:** `py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6`
**Network:** Bradbury (chain 4221)

Three related problems, all of which cause a contract to believe it paid someone when it
did not. Each was measured with throwaway contracts, reading balances before and after
every call rather than trusting transaction status.

## 1. `emit_transfer(on='finalized')` — the SDK default — discards the transfer silently

`ContractProxy.emit_transfer(*, value, on='finalized')` defaults to applying the
transfer at *finalization*. On Bradbury we have never observed statusCode 7
(`FINALIZED`) — not once across a full measurement session, including on transactions
whose state durably persisted. So the default path queues value against an event that
does not arrive.

It does not revert. It reports success. Nothing moves.

| target | `on` | sender Δ | recipient Δ |
|---|---|---|---|
| contract | `accepted` | −0.005 GEN | **+0.005 GEN**, `__receive__` fired |
| contract | `finalized` | 0 | 0 |

Identical call, identical contracts, one parameter apart.

This is an expensive default. It cost us an entire development phase and led us to
record — confidently and wrongly — that `emit_transfer` was simply broken. Suggested
fixes, in order of preference: make an unreachable delivery stage observable (revert, or
surface a receipt-level warning); reconsider `'finalized'` as the default on a network
where finalization is not routinely reached; or document the interaction prominently in
the `emit_transfer` docstring.

## 2. Contract → EOA transfers do not pay, with no error either way

With `on='accepted'`, contract→contract works. Contract→EOA does not, by any mechanism
we could find:

| mechanism | target | `on` | result |
|---|---|---|---|
| `emit_transfer` | EOA | `accepted` | no-op |
| `emit_transfer` | EOA | `finalized` | no-op |
| `emit_transfer` to `gl.message.sender_address` (pull shape) | EOA | `accepted` | no-op |
| `emit(value=…).method()` | contract | `accepted` | pays |

The EOA case was measured against a wallet that was *not* the transaction sender, so gas
cannot confound it: `2.0041238737641955 GEN` before, `2.0041238737641955 GEN` after.

Is this intended? SDK v0.3's `genlayer.chain.Account` is documented as usable "to emit
transfer messages to any address, even if there is no contract deployed at it", which
reads like this gap being closed — but Bradbury does not serve that runner (deploying
against the current `py-genlayer` id returns `ACCEPTED`, then `contract not found at
address` on read). If EOA payout is supported on a newer runner, knowing which runner id
Bradbury will accept would resolve this for us entirely.

Consequence today: bonds custodied by a contract cannot be returned to the wallets that
posted them from within the contract. Any protocol that takes user deposits and pays
users back needs an off-chain delivery step.

## 3. Capability cannot be checked, because the natural probe is an uncatchable trap

Given (2), a contract that pays out wants to branch: native transfer where it works,
something else otherwise. That requires distinguishing "address has code" from "address
is a wallet". There is no `extcodesize` equivalent, and:

| signal | contract target | EOA target |
|---|---|---|
| cross-contract `view()` call | OK, returns data | **traps — reverts the entire transaction** |
| `.balance` | OK | OK — discriminates nothing |
| `view()."#get-schema"` | reverts | — |

The cross-contract call failure is not catchable. `try/except` around it does not help;
the transaction is gone. We found this the hard way: our first probe put three signals in
one method and returned an empty log for *both* target types, because the trap rolled
back the entries the earlier signals had already written.

So the only options are to abort, or to maintain a registry. We ended up proving
capability by call origin — accepting a self-registration only when
`sender_address != origin_address`, since a wallet cannot originate an internal call —
which works but is a workaround for a missing primitive.

**Request:** either an `extcodesize`-equivalent, or make a call to a code-less address
raise a catchable `UserError` rather than trapping. Either one lets contracts route
payouts safely instead of guessing.

## Why these matter together

Individually each is a rough edge. Together they make it easy to ship a contract that
marks a payout settled while the money never left custody — with no revert, no error
string, and a clean `ACCEPTED` status. That is a failure mode a developer will only catch
by diffing balances, which is not the first thing anyone does.

Related: `ACCEPTED` (statusCode 5) also proved insufficient as evidence of persistence
here — a deploy against an unserved runner id reported `ACCEPTED` and then `contract not
found at address`.
