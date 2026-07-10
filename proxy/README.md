# SWORN search proxy

Deterministic independent-search proxy for `resolve()` (see [search_proxy.md](search_proxy.md)
for the design rationale and [docs/CONSENSUS_DESIGN.md](../docs/CONSENSUS_DESIGN.md) for how it
fits the band). Bradbury validators are remote nodes — this must be a public HTTPS endpoint,
**not** `localhost`. Since Read Architecture v2 (see below), this same service is also the
console's single cached-read tier — one process, one persistent disk, two jobs.

## API

- `POST /` — body `{"query": str, "round": str}` → `{"k": int, "results": [{"url": str, "text": str}]}`.
  Same `(query, round)` always returns byte-identical JSON (cached on disk, keyed by a hash of
  the pair, with a per-key file lock so concurrent validator hits don't race the upstream call).
- `POST /rpc` — ONCHAIN_METRIC's per-round `eth_call` proxy (Alchemy key held server-side).
- `GET /state/summary` → `{params, assertions: [...], fetched_at}` — cached, joined read of
  every SWORN assertion for the console's dashboard/explorer. See "Read Architecture v2" below.
- `GET /state/assertion/<id>` → `{assertion, dispute_summary, read_truth, fetched_at}` — cached
  per-assertion detail read.
- `GET /health` → `{"ok": true}`.

## Read Architecture v2 — shared-RPC-friendly cached reads

GenLayer founder feedback after early RPC-flakiness reports: the public Bradbury RPC is a shared
resource across every developer on the testnet, and a frontend where every visitor's browser is
an independent chain reader doesn't scale with traffic. `/state/summary` and
`/state/assertion/<id>` make this proxy the **single upstream reader** for SWORN's console —
any number of browsers read this cache instead, so upstream load stays O(1) (roughly
`(N assertions + 2) / STATE_TTL` requests/sec, flat regardless of visitor count) instead of
`O(visitors x assertions)`.

**Trust framing:** this cache is a performance layer over public chain state, **not** a truth
layer. Writes never touch it. `frontend/sworn-client.js` keeps its direct-`gen_call` read path as
(a) an automatic fallback when this proxy is cold or down, and (b) a one-click "verify on chain"
affordance on the assertion detail page that bypasses the cache entirely. Nobody has to trust
this proxy to read SWORN's verdicts.

**Mechanics** (see `proxy/app.py`, same FileLock/atomic-write primitives as the search cache
above): single-flight, stale-while-revalidate. A snapshot already on disk is always served
immediately, even past its TTL — one caller becomes the non-blocking background refresher (via a
per-key `FileLock(timeout=0)`), everyone else concurrent just gets the last snapshot, so a slow
upstream never queues a stampede. Only a genuinely cold cache (no snapshot has ever been written)
blocks, and only the single `FileLock` winner hits upstream. `ETag` + `Cache-Control:
public, max-age=5, stale-while-revalidate=30` let the browser (and any CDN) skip repeat
round-trips entirely via `If-None-Match` / 304. If upstream is down and no snapshot exists at
all: `503 {"error": "chain_unreachable"}` — the frontend then falls back to direct RPC.

**Env vars** (Render dashboard, not committed — `SWORN_ADDRESS` below is public and shown here
only so the CI consistency check has a documented value to compare against
`deploy/sworn.deployment.json`):

| Var | Default | Meaning |
|---|---|---|
| `SWORN_ADDRESS` | *(required)* | Pinned SWORN contract address — `0x8666000Ef799ab17B8d7330D3fAdA060b94dF3Cd` as of the last deploy; re-set after every redeploy (the address rotates). |
| `GL_RPC_URL` | `https://rpc-bradbury.genlayer.com` | Upstream GenLayer RPC. |
| `STATE_TTL` | `12` | Seconds a `/state/summary` snapshot is served fresh before a background refresh triggers. |
| `DETAIL_TTL` | `5` | Same, for `/state/assertion/<id>` (detail pages poll faster). |

`rpc-bradbury.genlayer.com` sits behind Cloudflare, which bot-challenges the default
`python-requests` User-Agent (a 403 "Just a moment…" HTML page, not JSON) — the same class of
issue as the DDG-blocking note above. The proxy sends a real-browser UA on every upstream
GenLayer read for this reason (`GL_RPC_HEADERS` in `app.py`).

Search backend: **DuckDuckGo HTML** (`https://html.duckduckgo.com/html/`) by default — keyless,
so there is no API key for the contract (or anyone) to ever see. Results are de-duplicated and
sorted by a canonicalized URL (stable key), then capped to the top 5; each snippet is capped to
600 chars and control-character-stripped.

DDG is known to silently zero-result requests from cloud-datacenter egress IPs that look
bot-like, and in practice stayed blocked even with a realistic desktop-browser header set when
tested live from Render. **Tavily is the recommended backend for cloud-hosted deploys**: sign up
at [tavily.com](https://tavily.com) for a free-tier key (`tvly-...`), then on Render set env vars
`SEARCH_BACKEND=tavily` and `TAVILY_API_KEY=tvly-...` and redeploy/restart the service — the key
lives only in the proxy's environment (sent as an `Authorization: Bearer` header to
`api.tavily.com`) and the contract/cache format is unchanged either way. `app.py` logs
`[ddg]`/`[tavily] status=...` (and the response head on a zero-hit parse) to stdout on every
search if you want to check a host's logs (e.g. Render → Logs tab).

**Note:** a failed/empty search is cached just like a successful one (intentional — every
validator in a round must see identical evidence, including "evidence was unreachable"), so when
testing a fix, use a `round` value you haven't sent before; replaying an old `round` replays
whatever was cached for it the first time, good or bad.

## Deploy (Render)

1. Push this repo to GitHub (or a repo Render can read).
2. Render dashboard → **New** → **Web Service** → connect the repo → set **Root Directory** to
   `proxy/` → Render auto-detects the `Dockerfile`.
3. Add a **persistent disk** (Render → Disks tab) mounted at `/data`, size 1GB — without this the
   cache is lost on every cold start / redeploy, which is fine for correctness *within* a round
   (a round resolves in well under a minute) but means a validator retry across a restart would
   re-hit upstream. A persistent disk makes the cache durable across restarts too, and (since Read
   Architecture v2) turns a cold start into a staleness event instead of a blank console.
4. Set env vars: `SWORN_ADDRESS` (see table above — required for `/state/*`), optionally
   `STATE_TTL` / `DETAIL_TTL` to override the defaults.
5. Deploy. Render gives you `https://<service>.onrender.com`.
6. `curl https://<service>.onrender.com/health` → `{"ok":true}`.
7. `curl https://<service>.onrender.com/state/summary` → a joined `{params, assertions, fetched_at}`
   snapshot. An external keep-alive ping (UptimeRobot on `/health`, every 5 min) removes Render
   free-tier cold starts entirely — cheap and worth it for demos.

Fly.io and Railway both also build directly from this `Dockerfile` if you'd rather use those —
same persistent-volume caveat applies (Fly: `fly volumes create`; Railway: a mounted volume).

## Verify determinism (Gate 2)

```bash
curl -s -X POST https://<proxy>/ -H 'content-type: application/json' \
  -d '{"query":"ethereum merge proof of stake","round":"t1"}' | tee /tmp/r1.json
curl -s -X POST https://<proxy>/ -H 'content-type: application/json' \
  -d '{"query":"ethereum merge proof of stake","round":"t1"}' | tee /tmp/r2.json
diff /tmp/r1.json /tmp/r2.json && echo "IDENTICAL"
```

Both calls must produce byte-identical JSON with 5 results carrying readable `text` snippets.
A different `round` value (e.g. `"t2"`) for the same query is expected to search again and may
return a different result set — only the *same* `(query, round)` pair is guaranteed stable.

## Verify the cached read tier (Read Architecture v2 gates)

```bash
curl -sD - https://<proxy>/state/summary -o /tmp/s1.json    # G1: note the ETag + timing
curl -sD - https://<proxy>/state/summary -o /tmp/s2.json    # repeat within STATE_TTL
diff /tmp/s1.json /tmp/s2.json && echo "IDENTICAL -- second hit was cache-served"
curl -s https://<proxy>/state/summary -H "If-None-Match: <etag from above>" -o /dev/null -w '%{http_code}\n'  # -> 304
```

Killing the upstream RPC (e.g. bad `GL_RPC_URL`) with a snapshot already on disk still serves that
snapshot immediately with its honest `fetched_at` — only a genuinely cold cache (no snapshot has
ever been written) returns `503 {"error":"chain_unreachable"}`.

## Local smoke test

```bash
cd proxy
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
CACHE_DIR=/tmp/search_proxy_cache python app.py
# in another shell:
curl -s -X POST http://localhost:8080/ -H 'content-type: application/json' \
  -d '{"query":"ethereum merge proof of stake","round":"local1"}'
# state tier (needs SWORN_ADDRESS set before starting app.py):
curl -s http://localhost:8080/state/summary
```
