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

Search backend: DuckDuckGo HTML (https://html.duckduckgo.com/html/) -- keyless, no
upstream API key, so there is nothing secret for the contract to ever see.
"""
import hashlib
import json
import os
import re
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
UPSTREAM = "https://html.duckduckgo.com/html/"
UPSTREAM_TIMEOUT = 15
UPSTREAM_UA = "Mozilla/5.0 (compatible; SwornSearchProxy/1.0)"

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


def _search_upstream(query: str) -> list[dict]:
    resp = requests.post(
        UPSTREAM,
        data={"q": query},
        headers={"User-Agent": UPSTREAM_UA},
        timeout=UPSTREAM_TIMEOUT,
    )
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
    return hits


def _build_response(query: str) -> dict:
    try:
        raw_hits = _search_upstream(query)
    except Exception:
        raw_hits = []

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
