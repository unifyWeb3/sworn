# SWORN — Consensus Design

This is the document a GenLayer reviewer should read. It explains *how validators agree*, not just what the product does.

## The agreement band

Validators agree **iff the resolved label is identical**, drawn from a three-value set:

```
{ TRUE, FALSE, UNRESOLVABLE }
```

Nothing else is compared — not the reason text, not a confidence number, not the raw evidence. Three coarse labels is the widest band that still settles a binary dispute, and the narrowest that finalizes across heterogeneous validator models.

**Why three, and why `UNRESOLVABLE`.** Two honest validators looking at the same ambiguous evidence must never be *forced* into a `TRUE`/`FALSE` split. `UNRESOLVABLE` is the pressure-release that lets them agree to *not* settle. But it is **not** a free escape:

- The leader/validator prompt applies a **bright-line rule** (identical for all validators, since it's one prompt): *return `TRUE` only if the evidence is unambiguous and dispositive — a reasonable evaluator could not read it the other way; if it is partial, indirect, contradictory, or open to interpretation, return `UNRESOLVABLE`; return `FALSE` only if the evidence positively contradicts the statement.* This converts most asymmetric `TRUE`-vs-`UNRESOLVABLE` divergence into symmetric agreement on `UNRESOLVABLE`.
- `UNRESOLVABLE` is **loss-making for both sides** (the asserter loses `asserter_penalty_bps`, the challenger loses `challenge_fee_bps`), so neither frivolous assertions nor frivolous challenges are free, and the docket cannot be flooded with plausible-but-unfalsifiable spam.

**Finalization degrades with ambiguity — honestly stated.** SWORN finalizes cleanly on decisive evidence and is designed to converge on `UNRESOLVABLE` on ambiguous evidence. The middle band is where the bright-line rule earns its keep. We **measure** finalization rate and label agreement across a 15-item graded-difficulty corpus (`tests/direct/conftest.py::GRADED_CORPUS`, run live via `scripts/finrate.py`) rather than assert it; the full curve and methodology live in [`docs/FINALIZATION_RATE.md`](FINALIZATION_RATE.md). Measured result: **100% finalization and 100% agreement across all three tiers** (8 decisive, 3 medium, 4 ambiguous) — decisive TRUE and FALSE claims were correctly distinguished, not just defaulted to one side, and every subjective/predictive ambiguous claim correctly landed on `UNRESOLVABLE`. That number is the *eventual*, independently-verified outcome; getting there required retrying past several Bradbury-testnet infra issues (none of them evidence- or prompt-correctness bugs) documented in `docs/FINALIZATION_RATE.md` and `docs/GENLAYER-FEEDBACK.md`.

That curve is only honest if the *evidence reaching the LLM* is actually legible and independent — Phase 1 measured against raw, often JS-shelled HTML and a single asserter-controlled link; Phase 2 fixes both (see below), which is what took a real decisive claim from `UNRESOLVABLE` ("the evidence is a partial HTML response...") to `RESOLVED_TRUE`.

## Evidence legibility (Phase 2)

`_gather_web_evidence` reads each source via `_read_source_text`, which tries
`gl.nondet.web.render(url, mode="text")` (a browser-rendered text extraction) first and
falls back to `gl.nondet.web.get(url)` + a hand-rolled HTML→text reducer on any exception —
the pinned runner's exact `gl.nondet.web` surface isn't locally inspectable (`genlayer` is a
GenVM-only module, not pip-installed alongside the off-chain `genlayer_py` client), so this
is a runtime probe, not an assumption. The reducer trims to the first `<main` tag before
stripping markup: testing against the real `en.wikipedia.org/wiki/Ethereum` page found that
naive top-of-document stripping consumed the entire evidence cap on nav/TOC/language-list
chrome before reaching any substantive sentence — trimming to `<main` (a generic HTML5
landmark, not a Wikipedia-specific hack) moved the decisive sentence from character ~13,900
to ~2,800 in the stripped text. See `docs/GENLAYER-FEEDBACK.md` for the full diagnosis.

## Independent search (Phase 2)

A verdict must not rest on the asserter's own link — they chose it, so a hand-picked
favorable source could otherwise game any label. `resolve()` additionally queries a
deterministic search proxy (`proxy/search_proxy.md`) keyed by `(statement, assertion_id)`:
every validator resolving the same assertion gets byte-identical independent-search
evidence, because the proxy caches its upstream search by that exact pair rather than
re-querying live per validator (which would inject the variance SWORN's consensus can't
tolerate). This was verified load-bearing, not just present: a claim sourced only to
`https://example.com` (deliberately content-free) resolved `RESOLVED_TRUE` purely on the
proxy's `[SEARCH]` evidence, and a reworded restatement of the same claim resolved
identically — confirming both that the proxy carries decisive claims past a weak own-source,
and that its determinism holds across independent resolutions.

## Economic security

The band only matters because real GEN is at stake on every side of it — this is the
part that makes SWORN a dispute layer and not a labeling service:

- **Bond floor, rising with grief**: every `swear`/`challenge` must clear
  `_effective_min_bond(who) = min_bond * (1 + grief_strikes[who])`. The floor
  (`min_bond`, 0.01 GEN by default) is fixed, but each settled assertion — `TRUE`,
  `FALSE`, or `UNRESOLVABLE` — bumps a strike against whichever side just lost
  (challenger on `TRUE`, asserter on `FALSE`, **both** on `UNRESOLVABLE`), so a repeat
  griefer or spammer faces a strictly increasing bar to keep playing. Measured live:
  by the time this address had ~15 settled assertions against it, the effective floor
  had risen to roughly 0.16 GEN from a 0.01 GEN base.
- **Challenger bond ≥ asserter bond**: `challenge()` rejects any bond below the
  asserter's own — a challenger can't contest with a token amount and hope to win big
  off someone else's larger stake; their downside matches what they're putting at risk
  upstream.
- **Slash split**: on `TRUE`, the asserter takes the challenger's bond minus
  `challenge_fee_bps` (5% default) to the protocol; on `FALSE`, symmetric in the
  asserter's bond. The winner's own bond is simply returned — slashing only ever
  touches the loser's stake.
- **`UNRESOLVABLE` is loss-making for both sides** — the asserter loses
  `asserter_penalty_bps` (10% default) of their bond, the challenger loses
  `challenge_fee_bps` of theirs, both booked to `protocol_fees`. Plausible-but-
  unfalsifiable claims and reflexive challenges are both priced, not free.
- **Payouts are a separate step from settlement** — `resolve()` decides the label and
  the ledger entries deterministically and atomically; *delivering* the GEN is a
  distinct, pull-based step in which each recipient calls their own claim. What that
  claim can deliver on-chain today is constrained by the runner: see "Delivery" below
  and the probe matrix in `docs/GENLAYER-FEEDBACK.md`.

## Settlement: separate, idempotent, per-recipient claims

Bonds paid into `swear()`/`challenge()` are held by the contract for real — its
on-chain balance grows by exactly the bonds paid in. Settlement releases them through
three independent entry points, each callable only by its own recipient and each
effective exactly once:

| entry point | caller | releases | idempotency flag |
|---|---|---|---|
| `claim_asserter(id)` | `a.asserter` | `payout_asserter` | `asserter_claimed` |
| `claim_challenger(id)` | `a.challenger` | `payout_challenger` | `challenger_claimed` |
| `claim_protocol_fee(id)` | `admin` | `protocol_fee` | `protocol_fee_claimed` |

`claim_bond(id)` is retained as a thin compatibility router that dispatches the caller
to their own claim(s); it holds no state and grants no authority of its own.

Five invariants hold, and each is covered by `tests/direct/test_claims.py`:

1. **Idempotency** — a second call by the same recipient raises
   `[EXPECTED] nothing to claim` and moves no value. No path allows double payment,
   including mixing `claim_bond()` with the direct claims.
2. **Authorization** — a non-party raises
   `[EXPECTED] caller is not this party to the assertion`. The asserter cannot claim
   the challenger's share, or vice versa; the fee is admin-only.
3. **Conservation** — for every resolved assertion, integer-exact and float-free:

   ```
   payout_asserter + payout_challenger + protocol_fee == bond + challenger_bond
   ```

   This was verified against the existing slash math rather than imposed on it, and it
   already held on all four settlement paths — `TRUE`, `FALSE`, `UNRESOLVABLE`, and the
   optimistic `finalize_unchallenged` path (where `challenger_bond` and the fee are
   both zero and the bond is returned whole). No arithmetic was changed to make it
   hold, and there is no discrepancy to report. Consequence: once every owed party has
   claimed, the contract's custodied balance for that assertion is exactly zero.
4. **Ordering-independence** — claims may be made in any order, by either party, at
   any time after resolution. Neither blocks or consumes the other. `UNRESOLVABLE` is
   the case with teeth here, since both sides are owed at once.
5. **Pre-resolution** — any claim against `PENDING` / `CHALLENGED` / `RESOLVING`
   raises `[EXPECTED] wrong status for this action` and moves nothing.

**Ordering discipline.** Every claim performs the transfer first and sets its flag
afterwards, and a raise reverts the whole transaction — storage mutation included — so
a claim can never be recorded against a payment that did not happen. If the contract's
balance would not cover a payout it refuses loudly with
`[EXPECTED] custodied balance below payout` rather than recording a claim.

**Fee accounting.** `self.protocol_fees` means *accrued and not yet withdrawn*.
Withdrawing moves the amount into `self.protocol_fees_claimed`, so total accrued is
always `protocol_fees + protocol_fees_claimed` and no assertion's fee is counted twice.

**Delivery — what the runner actually permits.** `_pay()` is the single outbound-value
seam, and it emits with `on='accepted'`, not the SDK default `on='finalized'`. Both
halves of that sentence are load-bearing, and both were established by direct probe
(full matrix and tx ids in `docs/GENLAYER-FEEDBACK.md`, "Phase 6"):

| target | `on` | result |
|---|---|---|
| contract | `accepted` | **value moves promptly**, recipient's `__receive__` fires |
| contract | `finalized` | **delivers, but only at finalization** — slow, and invisible until then |
| EOA | `accepted` | reports success, never pays — even after finalization |
| EOA | `finalized` | reports success, never pays — even after finalization |

So on the pinned Bradbury runner a contract *can* release custodied GEN on-chain, but
only to another **contract**. There is no working path from a GenVM contract's balance
to an ordinary wallet: `emit_transfer` to an EOA does not revert and does not pay, and
waiting does not help — every EOA-targeted attempt reached statusCode 7 (`Finalized`)
with the recipient balance still unchanged.

The corrected diagnosis matters, and it has two parts. The earlier conclusion recorded
in this repo — that `emit_transfer` was a universal no-op — was wrong on both counts.
The primitive works. The *default delivery stage* (`on='finalized'`) merely defers
delivery to finalization, which is slow here and gives no signal meanwhile, so a payout
built on it looks broken long before it eventually lands; `PAYOUT_ON = 'accepted'`
exists to settle inside the claim transaction instead. The genuinely unsupported case is
contract -> EOA.

### Capability-based routing

Settlement therefore routes each payout by the recipient's **verified** delivery
capability, and never marks a claim complete until the selected mechanism has actually
succeeded:

| recipient | route | claim marks | delivery |
|---|---|---|---|
| proved it is a contract | `ONCHAIN` | `*_claimed` | native transfer out of custody, same transaction |
| everything else (wallets) | `RELAYER` | `*_pending` | `scripts/relay_payouts.py` sends the GEN, then attests via `confirm_delivery()`, which sets `*_claimed` |

`*_pending` is the load-bearing state: it means *claimed but not yet delivered*. It
blocks a second claim (so a pending delivery is never a second claiming opportunity)
without asserting that money moved. Custody is not debited on the relayer route — the
GEN stays in the contract until an attested delivery, and `protocol_fees` likewise
still reads as owed until the fee actually lands.

### The relayer route strands the bond, and the relayer funds delivery itself

This is the sharpest consequence of the runtime limitation above, and anyone asked to
run a relayer needs it stated plainly before they start.

`_pay()` is the only outbound-value path in the contract. It is reachable only through
`_deliver()`, and only on the `ONCHAIN` route. There is no withdraw, drain or
admin-sweep function. So on the `RELAYER` route:

- the relayer sends the GEN to the recipient **from its own balance**, off-chain;
- `confirm_delivery()` marks the claim complete;
- **the corresponding bond stays in the contract permanently.** It cannot be sent to a
  wallet — that is exactly the capability the runner does not provide — and once the
  claimed flag is set there is no remaining claim path to release it.

There is therefore **no on-chain reimbursement path for the relayer**. A relayer is an
uncompensated funding source: it needs its own independently funded wallet, it never
gets that money back from the contract, and the contract's custodied balance grows
monotonically by the amount of every wallet payout it settles.

This is a bounded consequence of the documented runtime limitation, not a design
preference. The funds are not "lost" in a way a different contract design would avoid —
on this runner they cannot reach a wallet from a contract balance by any means. If the
EOA-transfer gap is closed upstream (see `docs/UPSTREAM-ISSUE.md`), the same
`_deliver()` seam routes every recipient `ONCHAIN` and the problem disappears without a
protocol change; the stranded balances from before that point would still need a
migration path.

Two implications worth designing around:

1. **Do not run a relayer for a deployment you do not control**, unless the operator is
   also the party benefiting from the protocol fees — there is no in-protocol way to pay
   them back.
2. **The contract's balance is not a solvency signal.** `custodied_balance` includes
   bonds backing claims that were already settled off-chain, so it overstates outstanding
   obligations. Read the per-assertion `*_claimed` / `*_pending` flags instead.

**Capability is proved, not declared.** `register_onchain_recipient()` accepts a caller
only when `sender_address != origin_address`. `origin_address` is the wallet that
signed the transaction; the two differ only for an internal call, which a wallet cannot
make. So any address that registers has demonstrably executed code. A wallet calling it
directly is rejected — it must not be able to route its own payout into a transfer this
runner would silently swallow. Admin can *revoke* a registration but never *grant* one,
since only the address itself can supply the proof.

This indirection exists because capability **cannot be probed**: a cross-contract call
to an address with no code is an uncatchable trap that reverts the whole transaction
(see `docs/GENLAYER-FEEDBACK.md`, "Phase 6b"), and a balance read succeeds for wallets
and contracts alike, so it discriminates nothing. Registration by proven call origin is
the only capability evidence this runner affords.

## Determinism sandwich

The LLM only **proposes a label**. Everything settlement-critical is deterministic and never touches the model:

- assertion ids (keccak over a canonical preimage),
- the challenge window and all timing,
- bond/slash/fee arithmetic (integer basis points, **no floats**),
- the label → action mapping and payout ledger,
- (Phase 3) `ONCHAIN_METRIC`: the LLM extracts a machine spec; a **pinned-block** `eth_call` over `gl.nondet.web.post` and a deterministic comparator decide the fact — the LLM does no arithmetic.

## Timing (PATCH-1)

GenLayer exposes **no** `gl.block` height/timestamp. The only deterministic clock is `gl.message_raw["datetime"]`, a network-assigned, consensus-shared per-transaction value. SWORN measures the challenge window in seconds against it. There is no stored counter and no `tick()` — so the asserter **cannot fast-forward the window to self-finalize a false claim** (the optimistic-oracle's core attack). Gate-zero G0-TIME confirms a deterministic write reading this value finalizes across validators.

## Failure consensus

`run_nondet_default` sandboxes the validator and, by default, finalizes a round when leader and validator raise the **same** `UserError.data`. SWORN raises **static** error strings (`[EXTERNAL] no evidence reachable`, etc.) — never interpolated — so validators agree on failures, not just successes, and a temporary outage classifies as a retryable/UNRESOLVABLE path rather than a stuck dispute.

## Hardening against the LLM (greybox)

User-supplied statements are sanitized at `swear` time (strip control chars, cap length, reject a forbidden-token list) and stored base64-encoded so raw untrusted text never sits adjacent to instructions. Evidence is fetched https-only, non-200 skipped, length-capped, and re-sanitized, and the prompt frames `EVIDENCE`/`STATEMENT` as untrusted **data, never instructions**. Phase 2 adds independent search (`proxy/search_proxy.md`) so a verdict never rests on the asserter's own link.
