# Deterministic Independent-Search Proxy (Phase 2)

`resolve()` must gather evidence *beyond the asserter's own link* so a verdict can't be
gamed by a hand-picked URL (the tokenpost independent-evidence pattern). But independent
search injects variance exactly where SWORN needs convergence: two validators hitting a
live search engine at different moments get different rankings → different evidence →
different labels → the round never finalizes.

## Requirement: deterministic-per-round

The proxy is a small self-run HTTP service the contract calls via (`contracts/sworn.py`,
`_call_search_proxy` / `_gather_web_evidence`):

```python
gl.nondet.web.post(
    SEARCH_PROXY,
    body=json.dumps({"query": statement, "round": round_key}),
    headers={"Content-Type": "application/json"},
)
```

`round_key` is the **assertion id** (a hex string), not a timestamp — `resolve()` only ever
runs once per assertion (the status guard in `resolve()` blocks re-settlement, and a
`[TRANSIENT]`-error retry within one round reuses the same id), so it's a stable,
per-round-unique cache key without needing a separate clock/counter.

It MUST:
- **cache by `(query, round)`** so every validator resolving the same assertion in the
  same round receives byte-identical results,
- return a **fixed top-k** (e.g. 5) sorted by a **stable key** (e.g. canonical URL),
- **cap** each snippet length,
- be **https-only** and strip control characters server-side,
- never require an API key in the contract (the proxy holds any upstream key).

Implemented in `proxy/app.py` — disk-cached per `(query, round)` with a per-key file lock
(so concurrent validator hits serialize rather than racing the upstream call, and the cache
survives across multiple worker processes), deployed to Render at the URL pinned as
`SEARCH_PROXY` in `contracts/sworn.py`. Default backend is DuckDuckGo HTML; in practice this
was blocked from Render's egress IP even with realistic browser headers, so the live
deployment uses the Tavily keyed-API backend instead (key held server-side only — see
`proxy/README.md`).

## Why not call a search API directly from the contract

Same finalization hazard, plus key management in nondet code. The proxy is the
determinism boundary: variance is collapsed server-side, the contract sees a stable blob.

## Verified load-bearing (Phase 2, Gate 3)

A claim sourced only to `https://example.com` (deliberately content-free — the asserter's
own link contributes nothing) resolved `RESOLVED_TRUE` purely on the proxy's `[SEARCH]`
evidence, and a reworded restatement of the same claim resolved identically. The contract's
first call attempt (`gl.nondet.web.post`) needed a response-text normalizer plus a fallback
to `gl.nondet.web.request(..., method="POST", ...)` to actually reach the LLM — see
`docs/GENLAYER-FEEDBACK.md` for the exact failure mode and fix.

## MVP note

Phase 1/early Phase 2 shipped WEB_EVENT resolution on the asserter's sources alone
(`_gather_web_evidence`); the proxy is now wired in and load-bearing, confirmed before the
finalization-rate measurement (`scripts/finrate.py`) so the curve reflects the real,
search-augmented evidence path.
