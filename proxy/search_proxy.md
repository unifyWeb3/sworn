# Deterministic Independent-Search Proxy (Phase 2)

`resolve()` must gather evidence *beyond the asserter's own link* so a verdict can't be
gamed by a hand-picked URL (the tokenpost independent-evidence pattern). But independent
search injects variance exactly where SWORN needs convergence: two validators hitting a
live search engine at different moments get different rankings → different evidence →
different labels → the round never finalizes.

## Requirement: deterministic-per-round

The proxy is a small self-run, keyless HTTP service the contract calls via:

```python
gl.nondet.web.post(
    SEARCH_PROXY,
    body=json.dumps({"query": statement, "round": int(challenge_epoch_or_ts)}),
    headers={"Content-Type": "application/json"},
)
```

It MUST:
- **cache by `(query, round)`** so every validator resolving the same assertion in the
  same round receives byte-identical results,
- return a **fixed top-k** (e.g. 5) sorted by a **stable key** (e.g. canonical URL),
- **cap** each snippet length,
- be **https-only** and strip control characters server-side,
- never require an API key in the contract (the proxy holds any upstream key).

## Why not call a search API directly from the contract

Same finalization hazard, plus key management in nondet code. The proxy is the
determinism boundary: variance is collapsed server-side, the contract sees a stable blob.

## MVP note

Phase 1/early Phase 2 can ship WEB_EVENT resolution on the asserter's sources alone
(already implemented in `_gather_web_evidence`); wire the proxy in before the
finalization-rate measurement so the curve reflects the real evidence path.
