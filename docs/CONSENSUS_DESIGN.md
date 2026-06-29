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
