# SWORN search proxy

Deterministic independent-search proxy for `resolve()` (see [search_proxy.md](search_proxy.md)
for the design rationale and [docs/CONSENSUS_DESIGN.md](../docs/CONSENSUS_DESIGN.md) for how it
fits the band). Bradbury validators are remote nodes — this must be a public HTTPS endpoint,
**not** `localhost`.

## API

- `POST /` — body `{"query": str, "round": str}` → `{"k": int, "results": [{"url": str, "text": str}]}`.
  Same `(query, round)` always returns byte-identical JSON (cached on disk, keyed by a hash of
  the pair, with a per-key file lock so concurrent validator hits don't race the upstream call).
- `GET /health` → `{"ok": true}`.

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
   re-hit upstream. A persistent disk makes the cache durable across restarts too.
4. Deploy. Render gives you `https://<service>.onrender.com`.
5. `curl https://<service>.onrender.com/health` → `{"ok":true}`.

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

## Local smoke test

```bash
cd proxy
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
CACHE_DIR=/tmp/search_proxy_cache python app.py
# in another shell:
curl -s -X POST http://localhost:8080/ -H 'content-type: application/json' \
  -d '{"query":"ethereum merge proof of stake","round":"local1"}'
```
