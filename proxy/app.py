#!/usr/bin/env python
"""Deterministic independent-search proxy (Phase 2, see proxy/search_proxy.md).

The contract calls POST / with {"query": statement, "round": assertion_id}. Every
validator resolving the same assertion sends the same (query, round) pair, so the
proxy must answer byte-identically every time for that pair -- a live search engine
hit varies between calls, which would make the round never finalize. We collapse that
variance server-side: the first call for a (query, round) performs the upstream
search and caches the exact response on disk; every later call for the same pair
(including from other validators, other workers, or after a restart) replays the
cached bytes verbatim. A per-key file lock serializes concurrent first calls so two
validators racing in can't trigger two different upstream searches for one round.

Search backend: DuckDuckGo HTML (https://html.duckduckgo.com/html/) by default --
keyless, no upstream API key, so there is nothing secret for the contract to ever
see. DDG is known to rate-limit/block requests from cloud-datacenter egress IPs that
look bot-like; set SEARCH_BACKEND=tavily + TAVILY_API_KEY (a free-tier key, held only
as a server env var) to switch backends without touching the contract.

NOTE ON CACHING + DEBUGGING: a failed/empty upstream search is cached just like a
successful one (see get_or_create) -- this is intentional, not a bug: every validator
resolving the same (query, round) must see the same evidence, including "evidence was
unreachable". It does mean that re-querying a (query, round) you already hit while
something was broken will keep replaying the broken result; use a fresh `round` value
when testing a fix.
"""
import hashlib
import json
import os
import tempfile
import time
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

import requests
from bs4 import BeautifulSoup
from filelock import FileLock
from flask import Flask, jsonify, request

CACHE_DIR = os.environ.get("CACHE_DIR", "/data/cache")
TOP_K = 5
SNIPPET_CAP = 600
UPSTREAM_TIMEOUT = 15

SEARCH_BACKEND = os.environ.get("SEARCH_BACKEND", "duckduckgo").strip().lower()
TAVILY_API_KEY = os.environ.get("TAVILY_API_KEY", "").strip()

DDG_UPSTREAM = "https://html.duckduckgo.com/html/"
# A bot-looking UA (e.g. "SwornSearchProxy/1.0") gets silently zero-result'd by DDG
# from datacenter IP ranges. A real desktop-browser header set avoids that.
DDG_HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
    "Referer": "https://duckduckgo.com/",
    "Content-Type": "application/x-www-form-urlencoded",
}

TAVILY_UPSTREAM = "https://api.tavily.com/search"

# Phase 3 Task 5: ONCHAIN_METRIC eth_call proxy. Validators can't reliably hit public
# Ethereum RPC endpoints directly (same datacenter IP-blocking issue as DDG for search).
# The contract calls POST /rpc with {"payload": <json-rpc dict>, "round": str, "chain": str};
# this proxy caches by (canonical_payload, round) and forwards to a keyed endpoint held
# server-side. Cache semantics are identical to the search route -- same (payload, round)
# always returns byte-identical JSON, so all validators in one round see the same state.
ETH_RPC_URL = os.environ.get("ETH_RPC_URL", "").strip()

os.makedirs(CACHE_DIR, exist_ok=True)
app = Flask(__name__)


def _strip_control_chars(s: str) -> str:
    return "".join(c for c in s if c == "\n" or c == "\t" or 32 <= ord(c) < 127).strip()


def _canonical_url(url: str) -> str:
    """Lowercase scheme/host, drop fragment, sort query params -- a stable sort key."""
    parts = urlsplit(url.strip())
    scheme = parts.scheme.lower() or "https"
    netloc = parts.netloc.lower()
    path = parts.path.rstrip("/") or "/"
    query = urlencode(sorted(parse_qsl(parts.query)))
    return urlunsplit((scheme, netloc, path, query, ""))


def _cache_key(query: str, round_key: str) -> str:
    h = hashlib.sha256((query + "\x00" + round_key).encode("utf-8")).hexdigest()
    return h


def _cache_paths(key: str):
    return os.path.join(CACHE_DIR, key + ".json"), os.path.join(CACHE_DIR, key + ".lock")


def _search_duckduckgo(query: str) -> list[dict]:
    resp = requests.post(DDG_UPSTREAM, data={"q": query}, headers=DDG_HEADERS,
                          timeout=UPSTREAM_TIMEOUT)
    print(f"[ddg] status={resp.status_code} bytes={len(resp.text)} query={query!r}",
          flush=True)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    hits = []
    for result in soup.select(".result__body"):
        a = result.select_one(".result__a")
        if a is None or not a.get("href"):
            continue
        snippet_el = result.select_one(".result__snippet")
        snippet = snippet_el.get_text(" ", strip=True) if snippet_el else ""
        hits.append({"url": a["href"], "text": snippet})
    if not hits:
        print(f"[ddg] zero hits parsed; body_head={resp.text[:300]!r}", flush=True)
    return hits


def _search_tavily(query: str) -> list[dict]:
    resp = requests.post(
        TAVILY_UPSTREAM,
        json={"query": query, "max_results": TOP_K},
        headers={"Authorization": f"Bearer {TAVILY_API_KEY}",
                 "Content-Type": "application/json"},
        timeout=UPSTREAM_TIMEOUT,
    )
    print(f"[tavily] status={resp.status_code} query={query!r}", flush=True)
    resp.raise_for_status()
    obj = resp.json()
    hits = [{"url": r.get("url", ""), "text": r.get("content", "")}
            for r in obj.get("results") or []]
    if not hits:
        print(f"[tavily] zero hits; body_head={resp.text[:300]!r}", flush=True)
    return hits


def _search_upstream(query: str) -> list[dict]:
    try:
        if SEARCH_BACKEND == "tavily" and TAVILY_API_KEY:
            return _search_tavily(query)
        return _search_duckduckgo(query)
    except Exception as e:
        print(f"[search] backend={SEARCH_BACKEND} error={e!r}", flush=True)
        return []


def _build_response(query: str) -> dict:
    raw_hits = _search_upstream(query)

    by_canonical: dict[str, dict] = {}
    for hit in raw_hits:
        canon = _canonical_url(hit["url"])
        if canon in by_canonical:
            continue
        text = _strip_control_chars(hit.get("text", ""))[:SNIPPET_CAP]
        by_canonical[canon] = {"url": canon, "text": text}

    ordered = [by_canonical[k] for k in sorted(by_canonical.keys())][:TOP_K]
    return {"k": len(ordered), "results": ordered}


def _atomic_write_json(path: str, obj: dict) -> None:
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(obj, f, separators=(",", ":"), sort_keys=True)
        os.replace(tmp, path)
    except Exception:
        os.unlink(tmp)
        raise


def get_or_create(query: str, round_key: str) -> dict:
    key = _cache_key(query, round_key)
    path, lock_path = _cache_paths(key)
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    with FileLock(lock_path, timeout=UPSTREAM_TIMEOUT + 10):
        if os.path.exists(path):  # lost the race; winner already cached it
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        obj = _build_response(query)
        _atomic_write_json(path, obj)
        return obj


RPC_TIMEOUT = 8      # hard limit for every Alchemy call -- fast-fail, not 400s hang
BLK_LOCK_TIMEOUT = 20  # wait at most 20s for another validator to write the block file

def _get_or_pin_block(round_key: str) -> str:
    """Pin ONE block height per round, behind a per-round FileLock.

    The first of N simultaneous validators calls eth_blockNumber once and caches
    the concrete hex height; all others read the same height once the lock releases.
    This is separate from the per-(payload,round) eth_call cache so that multiple
    different call types in the same round (e.g. decimals + totalSupply) all use
    an identical block without triggering additional eth_blockNumber calls.

    Why a separate file, not the JSON cache: we need the block height BEFORE we
    build the canonical payload key (the payload contains the pinned block tag).
    """
    blk_hash = hashlib.sha256(("blk\x00" + round_key).encode("utf-8")).hexdigest()
    blk_path = os.path.join(CACHE_DIR, blk_hash + ".blk")
    blk_lock = os.path.join(CACHE_DIR, blk_hash + ".blk.lock")

    if os.path.exists(blk_path):
        return open(blk_path).read().strip()

    with FileLock(blk_lock, timeout=BLK_LOCK_TIMEOUT):
        if os.path.exists(blk_path):      # winner already wrote it while we waited
            return open(blk_path).read().strip()

        resp = requests.post(
            ETH_RPC_URL,
            json={"jsonrpc": "2.0", "id": 0, "method": "eth_blockNumber", "params": []},
            timeout=RPC_TIMEOUT,
        )
        resp.raise_for_status()
        current = int(resp.json()["result"], 16)
        pinned = hex(max(current - 5, 0))   # 5-block confirmation margin
        print(f"[rpc] round={round_key[:24]}... pinned block={pinned}", flush=True)

        fd, tmp = tempfile.mkstemp(dir=CACHE_DIR, suffix=".tmp")
        try:
            with os.fdopen(fd, "w") as f:
                f.write(pinned)
            os.replace(tmp, blk_path)
        except Exception:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise
        return pinned


def _rpc_forward(payload: dict, pinned_block: str) -> dict:
    """Forward a JSON-RPC call to Alchemy, substituting the pinned block for 'latest'."""
    if not ETH_RPC_URL:
        raise RuntimeError("ETH_RPC_URL not configured")
    method = payload.get("method", "")
    params = list(payload.get("params", []))
    if method in ("eth_call", "eth_getBalance", "eth_getCode") and params:
        if str(params[-1]).lower() == "latest":
            params[-1] = pinned_block
            payload = {**payload, "params": params}
    resp = requests.post(ETH_RPC_URL, json=payload, timeout=RPC_TIMEOUT)
    tail = str(params[-1]) if params else ""
    print(f"[rpc] status={resp.status_code} method={method!r} block={tail!r}", flush=True)
    resp.raise_for_status()
    return resp.json()


def rpc_get_or_create(payload: dict, round_key: str) -> dict:
    """Pin block for this round (once), then cache the eth_call result.

    Order matters:
    1. Pin block via _get_or_pin_block -- one eth_blockNumber call shared by all
       validators in this round, regardless of how many hit simultaneously.
    2. Rewrite 'latest' in the canonical payload to the concrete pinned block
       so the eth_call cache key is block-stable (not 'latest'-literal).
    3. Cache the eth_call result behind a per-payload FileLock.
    """
    pinned = _get_or_pin_block(round_key)

    # Rewrite the canonical payload to use the pinned block before hashing
    params = list(payload.get("params", []))
    pinned_payload = payload
    if params and str(params[-1]).lower() == "latest":
        params[-1] = pinned
        pinned_payload = {**payload, "params": params}

    canonical = json.dumps(pinned_payload, separators=(",", ":"), sort_keys=True)
    key = _cache_key(canonical, round_key)
    path, lock_path = _cache_paths(key)

    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    with FileLock(lock_path, timeout=BLK_LOCK_TIMEOUT):
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        obj = _rpc_forward(pinned_payload, pinned_block=pinned)
        _atomic_write_json(path, obj)
        return obj


@app.post("/rpc")
def rpc_proxy():
    body = request.get_json(silent=True) or {}
    payload = body.get("payload")
    round_key = str(body.get("round", "")).strip()
    if not isinstance(payload, dict) or not round_key:
        return jsonify({"error": "payload and round required"}), 400
    try:
        obj = rpc_get_or_create(payload, round_key)
    except Exception as e:
        print(f"[rpc] error: {e!r}", flush=True)
        return jsonify({"error": str(e)}), 502
    return app.response_class(
        json.dumps(obj, separators=(",", ":"), sort_keys=True),
        mimetype="application/json",
    )


@app.get("/health")
def health():
    return jsonify({"ok": True})


@app.post("/")
def search():
    body = request.get_json(silent=True) or {}
    query = str(body.get("query", "")).strip()
    round_key = str(body.get("round", "")).strip()
    if not query or not round_key:
        return jsonify({"k": 0, "results": []}), 400
    obj = get_or_create(query, round_key)
    return app.response_class(
        json.dumps(obj, separators=(",", ":"), sort_keys=True),
        mimetype="application/json",
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8080)))
