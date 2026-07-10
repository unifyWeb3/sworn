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
import threading
import time
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

import requests
from bs4 import BeautifulSoup
from filelock import FileLock, Timeout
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


# ====================================================================== #
#  Read Architecture v2 -- shared-RPC-friendly cached state tier          #
#  (see docs/FRONTEND.md and README "trust framing") -- Phase: post-launch #
# ====================================================================== #
# GenLayer founder feedback after the RPC-flakiness reports: rate limits were
# raised, but the real fix is architectural -- the public Bradbury RPC is a
# shared resource across every dev on the testnet, and a frontend where every
# visitor's browser is an independent chain reader does not scale with
# traffic. This proxy becomes the SINGLE upstream reader for SWORN's console;
# any number of browsers read this cache instead. It is a performance layer
# over public chain state, not a truth layer -- writes never touch it, and
# the browser keeps its direct-gen_call fallback (sworn-client.js) so nobody
# has to trust this cache to read SWORN's verdicts; "verify on chain" bypasses
# it entirely.
GL_RPC_URL = os.environ.get("GL_RPC_URL", "https://rpc-bradbury.genlayer.com").strip()
SWORN_ADDRESS = os.environ.get("SWORN_ADDRESS", "").strip()
STATE_TTL = int(os.environ.get("STATE_TTL", "12"))
DETAIL_TTL = int(os.environ.get("DETAIL_TTL", "5"))
GL_READ_TIMEOUT = 10
GL_READ_RETRIES = 2
GL_READ_BACKOFF = [0.3, 0.9]
ZERO_ADDR = "0x0000000000000000000000000000000000000000"
# rpc-bradbury.genlayer.com sits behind Cloudflare, which bot-challenges the
# default python-requests UA (403 "Just a moment..." HTML, not JSON) -- same
# class of issue as DDG_HEADERS above. A real-browser UA passes cleanly.
GL_RPC_HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"),
    "Accept": "application/json",
    "Content-Type": "application/json",
}
if not SWORN_ADDRESS:
    print("[state] WARNING: SWORN_ADDRESS not set -- /state/* will 503", flush=True)

# -- GenLayer calldata codec, ported byte-for-byte from frontend/sworn-client.js
# (itself checked against genlayer_py by frontend/smoke_encode.mjs), so a read
# built here decodes identically to the browser's own direct-RPC fallback path.
_T_PINT, _T_NINT, _T_BYTES, _T_STR, _T_ARR, _T_MAP = 1, 2, 3, 4, 5, 6
_S_NULL, _S_FALSE, _S_TRUE, _S_ADDR = 0, 1 << 3, 2 << 3, (3 << 3) | 0


def _uleb128(n: int, out: bytearray) -> None:
    if n == 0:
        out.append(0)
        return
    while n > 0:
        cur = n & 0x7F
        n >>= 7
        if n > 0:
            cur |= 0x80
        out.append(cur)


def _calldata_encode_impl(b, mem: bytearray) -> None:
    if b is None:
        mem.append(_S_NULL)
    elif b is True:
        mem.append(_S_TRUE)
    elif b is False:
        mem.append(_S_FALSE)
    elif isinstance(b, int):
        if b >= 0:
            _uleb128((b << 3) | _T_PINT, mem)
        else:
            _uleb128(((-b - 1) << 3) | _T_NINT, mem)
    elif isinstance(b, (bytes, bytearray)):
        _uleb128((len(b) << 3) | _T_BYTES, mem)
        mem.extend(b)
    elif isinstance(b, str):
        bts = b.encode("utf-8")
        _uleb128((len(bts) << 3) | _T_STR, mem)
        mem.extend(bts)
    elif isinstance(b, list):
        _uleb128((len(b) << 3) | _T_ARR, mem)
        for item in b:
            _calldata_encode_impl(item, mem)
    elif isinstance(b, dict):
        keys = sorted(b.keys())
        _uleb128((len(keys) << 3) | _T_MAP, mem)
        for k in keys:
            kb = k.encode("utf-8")
            _uleb128(len(kb), mem)
            mem.extend(kb)
            _calldata_encode_impl(b[k], mem)
    else:
        raise TypeError(f"calldata: invalid type {type(b)}")


def calldata_encode(x) -> bytes:
    mem = bytearray()
    _calldata_encode_impl(x, mem)
    return bytes(mem)


def calldata_decode(mem: bytes):
    pos = [0]

    def read_uleb() -> int:
        ret, off = 0, 0
        while True:
            m = mem[pos[0]]
            pos[0] += 1
            ret |= (m & 0x7F) << off
            off += 7
            if (m & 0x80) == 0:
                return ret

    def impl():
        code = read_uleb()
        typ = code & 7
        if typ == 0:
            if code == _S_NULL:
                return None
            if code == _S_FALSE:
                return False
            if code == _S_TRUE:
                return True
            if code == _S_ADDR:
                addr = mem[pos[0]:pos[0] + 20]
                pos[0] += 20
                return "0x" + addr.hex()
            raise ValueError(f"calldata: unknown special {code}")
        val = code >> 3
        if typ == _T_PINT:
            return val
        if typ == _T_NINT:
            return -val - 1
        if typ == _T_BYTES:
            out = bytes(mem[pos[0]:pos[0] + val]); pos[0] += val; return out
        if typ == _T_STR:
            out = mem[pos[0]:pos[0] + val].decode("utf-8"); pos[0] += val; return out
        if typ == _T_ARR:
            return [impl() for _ in range(val)]
        if typ == _T_MAP:
            out = {}
            for _ in range(val):
                le = read_uleb()
                key = mem[pos[0]:pos[0] + le].decode("utf-8"); pos[0] += le
                out[key] = impl()
            return out
        raise ValueError(f"calldata: invalid type {typ}")

    res = impl()
    if pos[0] != len(mem):
        raise ValueError(f"calldata: unparsed tail at {pos[0]}/{len(mem)}")
    return res


def _rlp_encode(item) -> bytes:
    def len_prefix(length: int, offset: int) -> bytes:
        if length < 56:
            return bytes([offset + length])
        parts = []
        l = length
        while l > 0:
            parts.insert(0, l & 0xFF)
            l >>= 8
        return bytes([offset + 55 + len(parts)] + parts)

    if isinstance(item, (bytes, bytearray)):
        if len(item) == 1 and item[0] < 0x80:
            return bytes(item)
        return len_prefix(len(item), 0x80) + bytes(item)
    if isinstance(item, list):
        parts = [_rlp_encode(i) for i in item]
        total = sum(len(p) for p in parts)
        return len_prefix(total, 0xC0) + b"".join(parts)
    raise TypeError("rlp: unsupported type")


class ChainUnreachable(Exception):
    pass


def gen_call_read(fn: str, args: list, *, retries: int = GL_READ_RETRIES):
    """Raw gen_call read against SWORN -- mirrors scripts/_gl.py::raw_read and
    frontend/sworn-client.js::genCallRead exactly. Retries transient transport
    failures only; a decoded JSON-RPC error is a real (non-retryable) failure."""
    if not SWORN_ADDRESS:
        raise RuntimeError("SWORN_ADDRESS not configured")
    calldata_obj = {"method": fn, "args": args} if args else {"method": fn}
    calldata = calldata_encode(calldata_obj)
    data_hex = "0x" + _rlp_encode([calldata, b"\x00"]).hex()
    body = {
        "jsonrpc": "2.0", "id": 1, "method": "gen_call",
        "params": [{
            "type": "read", "to": SWORN_ADDRESS, "from": ZERO_ADDR,
            "data": data_hex, "transaction_hash_variant": "latest-nonfinal",
        }],
    }
    last_err = None
    for attempt in range(retries + 1):
        try:
            resp = requests.post(GL_RPC_URL, json=body, headers=GL_RPC_HEADERS,
                                  timeout=GL_READ_TIMEOUT)
            resp.raise_for_status()
            obj = resp.json()
            if obj.get("error"):
                raise RuntimeError(f"gen_call error: {obj['error']}")
            result = obj.get("result")
            payload = result.get("data") if isinstance(result, dict) else result
            payload = str(payload)
            if not payload.startswith("0x"):
                payload = "0x" + payload
            return calldata_decode(bytes.fromhex(payload[2:]))
        except RuntimeError:
            raise  # deterministic application error -- don't retry
        except Exception as e:
            last_err = e
            if attempt < retries:
                time.sleep(GL_READ_BACKOFF[min(attempt, len(GL_READ_BACKOFF) - 1)])
    raise ChainUnreachable(str(last_err))


def _batch_get_assertions(ids: list, concurrency: int = 3, spacing: float = 0.1) -> list:
    """Fetch N get_assertion calls politely: capped concurrency + spaced dispatch,
    so the proxy itself stays a well-behaved RPC citizen (spec sec 3.2) even
    while it is doing the work of every visitor's browser combined."""
    results = [None] * len(ids)
    errors = [None] * len(ids)
    sem = threading.Semaphore(concurrency)

    def worker(i: int, aid: str) -> None:
        with sem:
            try:
                results[i] = gen_call_read("get_assertion", [aid])
            except Exception as e:
                errors[i] = e

    threads = []
    for i, aid in enumerate(ids):
        t = threading.Thread(target=worker, args=(i, aid))
        t.start()
        threads.append(t)
        time.sleep(spacing)
    for t in threads:
        t.join()
    for e in errors:
        if e is not None:
            raise e
    return results


def _fetch_summary_upstream() -> dict:
    params = gen_call_read("params", [])
    ids = gen_call_read("list_assertions", [""])
    assertions = _batch_get_assertions(ids)
    print(f"[state] summary upstream refresh: {len(assertions)} assertions", flush=True)
    return {"params": params, "assertions": assertions, "fetched_at": time.time()}


def _fetch_detail_upstream(aid: str) -> dict:
    assertion = gen_call_read("get_assertion", [aid])
    dispute = gen_call_read("dispute_summary", [aid])
    truth = gen_call_read("read_truth", [aid])
    print(f"[state] detail upstream refresh id={aid}", flush=True)
    return {"assertion": assertion, "dispute_summary": dispute, "read_truth": truth,
            "fetched_at": time.time()}


def _read_json(path: str):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return None


def _refresh_cache(path: str, lock_path: str, ttl: int, fetch_fn, cold_timeout: int):
    """Single-flight, stale-while-revalidate cache read.

    A snapshot already on disk is ALWAYS served immediately, even if stale --
    one caller becomes the (non-blocking) background refresher via a per-key
    FileLock; every other concurrent caller just gets the last snapshot back,
    so a slow upstream never queues a stampede. Only a cold cache (no snapshot
    has ever been written -- first hit ever, or lost the persisted file) blocks,
    and only the single FileLock winner hits upstream; everyone else racing in
    during that window waits on the same lock and then reads what it wrote.
    Returns (snapshot_or_error_dict, http_status).
    """
    snap = _read_json(path)
    now = time.time()
    if snap is not None:
        if now - snap.get("fetched_at", 0) < ttl:
            return snap, 200
        lock = FileLock(lock_path, timeout=0)
        try:
            lock.acquire()
        except Timeout:
            return snap, 200  # someone else is already refreshing -- don't pile on

        def _bg():
            try:
                fresh = fetch_fn()
                _atomic_write_json(path, fresh)
            except Exception as e:
                print(f"[state] background refresh failed: {e!r}", flush=True)
            finally:
                lock.release()

        threading.Thread(target=_bg, daemon=True).start()
        return snap, 200

    # cold cache -- block for the single winner; everyone else queues on the lock
    lock = FileLock(lock_path, timeout=cold_timeout)
    try:
        with lock:
            snap = _read_json(path)  # re-check: someone may have won while we waited
            if snap is not None:
                return snap, 200
            fresh = fetch_fn()
            _atomic_write_json(path, fresh)
            return fresh, 200
    except Timeout:
        return {"error": "chain_unreachable"}, 503
    except Exception as e:
        print(f"[state] cold fetch failed: {e!r}", flush=True)
        return {"error": "chain_unreachable"}, 503


SUMMARY_PATH = os.path.join(CACHE_DIR, "state_summary.json")
SUMMARY_LOCK = SUMMARY_PATH + ".lock"


def _detail_paths(aid: str):
    h = hashlib.sha256(("detail\x00" + aid).encode("utf-8")).hexdigest()
    p = os.path.join(CACHE_DIR, f"state_detail_{h}.json")
    return p, p + ".lock"


def _etag_for(body: bytes) -> str:
    return '"' + hashlib.sha256(body).hexdigest()[:32] + '"'


def _state_response(snap: dict, status: int):
    if status != 200:
        return jsonify(snap), status
    body = json.dumps(snap, separators=(",", ":"), sort_keys=True)
    etag = _etag_for(body.encode("utf-8"))
    if request.headers.get("If-None-Match") == etag:
        resp = app.response_class(status=304)
    else:
        resp = app.response_class(body, mimetype="application/json")
    resp.headers["ETag"] = etag
    resp.headers["Cache-Control"] = "public, max-age=5, stale-while-revalidate=30"
    return resp


@app.get("/state/summary")
def state_summary():
    snap, status = _refresh_cache(
        SUMMARY_PATH, SUMMARY_LOCK, STATE_TTL, _fetch_summary_upstream,
        cold_timeout=STATE_TTL + 25)
    return _state_response(snap, status)


@app.get("/state/assertion/<aid>")
def state_assertion(aid):
    path, lock_path = _detail_paths(aid)
    snap, status = _refresh_cache(
        path, lock_path, DETAIL_TTL, lambda: _fetch_detail_upstream(aid),
        cold_timeout=DETAIL_TTL + 20)
    return _state_response(snap, status)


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
