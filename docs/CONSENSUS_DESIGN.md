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
- **Payouts are a separate, proven mechanism from settlement** — `resolve()` decides
  the label and the ledger entries deterministically and atomically; *delivering* the
  GEN is a distinct step (`claim_bond()` records the intent, an off-chain relayer
  delivers it — see `docs/GENLAYER-FEEDBACK.md` for why `emit_transfer` couldn't do
  this directly). Confirmed end-to-end with a live balance-delta, not just a clean
  `ACCEPTED` poll: winner `+0.039000 GEN`, loser `-0.039003 GEN`.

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
