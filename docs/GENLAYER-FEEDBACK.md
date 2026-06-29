# GENLAYER-FEEDBACK

Running log of GenVM / SDK / testnet quirks hit while building SWORN, and the workarounds. (The audit flags this kind of documentation as a featuring signal.)

## Confirmed before building (from SDK source + cohort)

- **`gl.block` does not exist.** No block height/timestamp primitive in the Python SDK (`genlayerlabs/genvm` → `runners/genlayer-py-std/src/genlayer`). The only deterministic time source is `gl.message_raw["datetime"]` (an ISO string in `MessageRawType`, part of the consensus message). SWORN's timing is built on it.
- **`run_nondet_unsafe` is not in the current SDK.** Use `gl.vm.run_nondet_default(leader_fn, validator_fn, *, compare_user_errors=…, compare_vm_errors=…)` (recommended; sandboxes the validator, finalizes matching errors) or `gl.vm.run_nondet(...)`. Several older repos used `run_nondet_unsafe`.
- **`read_contract` is broken on Bradbury (≈v0.18).** Reads must go through raw `gen_call`:
  ```python
  data = [A.calldata.encode(A.make_calldata_object(method=fn, args=args, kwargs=None)), b"\x00"]
  client.provider.make_request(method="gen_call", params=[{
      "type": "read", "to": addr, "from": account.address,
      "data": A.serialize(data), "transaction_hash_variant": "latest-nonfinal"}])
  ```
  Implemented in `scripts/_gl.py::raw_read`.
- **Keccak import path:** `from genlayer.py.keccak import Keccak256`.
- **Storage typing:** `int` is forbidden in persistent fields; use `u256`/`bigint`. TreeMap/DynArray must be fully specialized. Calldata mappings use **str keys**.

## To resolve during gate-zero / build  ([VERIFY-ON-DOCS])

- [ ] **G0-TIME:** does a deterministic write reading `gl.message_raw["datetime"]` finalize across validators? (expected yes — it's in the shared message)
- [ ] native-GEN transfer API for `claim_bond` payout — confirm `chain.Account(addr).emit_transfer(value, on='finalized')` works on Bradbury, vs emitting a settlement intent for a relayer.
- [ ] `--fees` shape required for a nondet write on Bradbury (record from gate-zero tx).
- [ ] Phase 3: whether native `gl.evm` view-calls work, or eth_call must go over `gl.nondet.web.post` JSON-RPC (tokenpost found the native path broken).

## Hit during build (append as you go)

- (date) — symptom — workaround — whether reported upstream.

## Phase 2 (evidence legibility + independent search)

- **`genlayer` (the contract-side GenVM SDK) isn't pip-installable** — only `genlayer_py`
  (the off-chain client) lives in `.venv`. So `gl.nondet.web`'s exact surface can't be
  introspected locally (`python -c "import genlayer; help(genlayer)"` fails — the module
  only exists inside the GenVM sandbox at execution time). Web search of the hosted docs
  (`sdk.genlayer.com`, `genlayer-docs.netlify.app`) suggested `gl.nondet.web.render(url,
  mode="text")` replaced an older `gl.get_webpage(url)` as of SDK v0.1.3, but we couldn't
  confirm that version matches the pinned runner
  (`py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6`). **Workaround:**
  `_read_source_text()` tries `gl.nondet.web.render(url, mode="text")` first and falls back
  to `gl.nondet.web.get(url)` + a hand-rolled HTML→text reducer on any exception — Gate 1
  passed end-to-end, but we have no contract-side logging to confirm which branch actually
  fired. Treat both as live code paths, not "the fallback never runs."
- **Naive tag-stripping of `get(url)`'s HTML keeps a page's nav/TOC/language-list chrome**,
  which on a content-heavy page (tested against `en.wikipedia.org/wiki/Ethereum`) consumed
  the entire 1500-char `_PER_SOURCE_CAP` before reaching any substantive sentence — the
  decisive "15 September 2022... proof-of-stake" sentence sat at character ~13,900 of the
  naively-stripped text. **Fix:** trim the HTML to start from the first `<main` tag (a
  generic HTML5 semantic landmark, not Wikipedia-specific) before stripping tags — this
  alone moved the decisive sentence to character ~2,800. Combined with raising the cap to
  3000/8000 (`_PER_SOURCE_CAP`/`_EVIDENCE_CAP`), Gate 1 flipped from `UNRESOLVABLE` to
  `RESOLVED_TRUE` on the identical claim+source. Diagnosed entirely offline by fetching the
  real page and running the candidate stripping logic locally before spending any on-chain
  tx — worth doing before redeploying when evidence legibility is in question.
- **`gl.nondet.web.post(url, body=..., headers=...)` did not visibly work** as specified:
  the first live Gate 3 attempt (a claim with a deliberately content-free source,
  `https://example.com`, resolvable only via independent search) came back `UNRESOLVABLE`
  with "the provided evidence does not mention..." — meaning the `[SEARCH]` block never
  reached the prompt, even though the proxy itself, queried directly with the exact same
  `(query, round)`, returned five good results. The surrounding `except Exception: pass`
  swallowed whatever went wrong, so there's no direct error message — only the absence of
  effect. **Fix (empirically, not certainly, correct):** added `_proxy_response_text()` to
  handle either a plain string or a response-like object exposing `.body` (str or bytes),
  and `_call_search_proxy()` now tries `gl.nondet.web.post(...)` then falls back to
  `gl.nondet.web.request(url, method="POST", body=..., headers=...)` (the form shown in
  `genlayer-docs.netlify.app`'s web-access page) on any exception. After this change, the
  identical claim+source resolved `RESOLVED_TRUE` with the reason citing "multiple sources,"
  and a reworded variant of the same claim resolved the same way — so the proxy call is now
  reaching the LLM, but which of the two call shapes (or whether it was the response-text
  fix) actually fixed it is unconfirmed. Worth a future probe with contract-side `print`-style
  introspection if GenVM ever exposes one, since right now debugging `gl.nondet.web` failures
  from outside the sandbox is reason-string archaeology, not direct observation.
- **DuckDuckGo HTML (`html.duckduckgo.com/html/`) silently zero-results requests from at
  least one cloud host's egress IP** (Render), even after switching from an obviously
  bot-like User-Agent to a realistic desktop-Chrome header set (UA + Accept + Accept-Language
  + Referer) — still `{"k":0,"results":[]}` on a fresh, never-cached `round` key. Didn't dig
  further into *why* (could be IP-range reputation rather than header-based bot detection,
  which headers alone can't fix). **Workaround:** the proxy supports a `SEARCH_BACKEND=tavily`
  env var to switch to Tavily's keyed API (`Authorization: Bearer tvly-...`, never seen by the
  contract) — confirmed live: 5 readable results, byte-identical across repeated calls with
  the same `(query, round)`. If hosting the proxy on a cloud platform, budget for needing a
  keyed backend; don't assume a keyless scrape will work from a datacenter IP just because it
  worked from a residential one in local testing.
- **Bradbury tx latency is highly variable session-to-session** — `swear`/`challenge`/`resolve`
  ranged from ~6s to ~400s to reach `ACCEPTED` across different attempts with no code change.
  This burned a short (60s, then 3600s) challenge window more than once: the tx itself
  succeeded, but `challenge()` reverted with `[EXPECTED] challenge window still open`... no —
  `challenge window closed` (`ERR_WINDOW_CLOSED`), and the round still finalizes as `ACCEPTED`
  (validators agree on the *error*), leaving the assertion silently stuck at `PENDING` with no
  exception surfaced to the caller. **Workaround:** use a generous window (we settled on
  86400s/24h) for any test/measurement run where wall-clock time between your own tool calls
  isn't tightly controlled — a "few minutes apart" assumption is not safe on this network.
- **`ACCEPTED` (statusCode 5) is not durable proof of persistence under load.** The first
  `scripts/finrate.py` run fired 45 transactions back-to-back (no pacing beyond the poll loop
  itself) against one deployment. Several items completed with a completely clean log — every
  poll step reached `Accepted`, and `read_truth()` read back `RESOLVED_TRUE` immediately after
  `resolve()` — yet a later, independent check (reconstructing the assertion's deterministic id
  via the contract's own keccak preimage scheme — `kind + "|" + asserter + "|" + canonical
  statement + "|" + nonce` — and verified correct against two known ids first) found that exact
  assertion **absent from chain state** (`[EXPECTED] assertion not found`), and `params().count`
  reported far fewer total assertions than the number of apparently-successful runs. We never
  observed statusCode 7 (`FINALIZED`) at all this session, on any transaction, including ones
  that *did* durably persist (verified by re-reading them much later) — so `ACCEPTED` alone,
  read via `"latest-nonfinal"`, does not reliably mean "this state will still be here later"
  once you're issuing many transactions from one account in quick succession; it held up fine
  for low-rate, spaced-out usage (every other live test this session). **Workaround:** added
  `PACING_SECS` (30s) after every transaction plus a second, much-later "verification pass" that
  re-reads every result from scratch before trusting it for `scripts/finrate.py`'s published
  table — never trust an immediate post-resolve read as the final word when transaction volume
  is high. Root cause unconfirmed (validator/leader contention under load vs. an actual
  `"latest-nonfinal"` rollback semantic) — worth a direct question to GenLayer about what
  `ACCEPTED` actually guarantees and how to wait for true finality if measuring throughput.
