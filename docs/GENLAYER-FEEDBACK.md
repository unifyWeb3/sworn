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

## Phase 3 (real GEN payouts)

- **The Phase-1 native-GEN transfer guess was simply wrong**: `genlayer.chain.Account(addr)
  .emit_transfer(value, on='finalized')` uses a `genlayer.chain` module that doesn't appear
  anywhere in the actual SDK source, and an `on=` kwarg the real transfer payload
  (`TransactionDataKwArgs`, value-only) doesn't accept. This is why every `claim_bond()` call
  all through Phase 2 polled `ACCEPTED` but `payout_claimed` never flipped: the call inside
  `_pay()` raised (bad import / unexpected kwarg) and the whole transaction reverted atomically,
  rolling back `payout_claimed = True` right along with it — no error visible to the caller,
  only a payout that silently never happened.
- **The real `ContractProxy.emit_transfer` API** (confirmed by fetching actual SDK source —
  `genlayer` isn't pip-installable for local introspection; `pip install genlayer` resolves to
  an unrelated 1.3 KB placeholder package on PyPI, had to pull
  `_modules/genlayer/py/eth/generate.html` from `sdk.genlayer.com` directly): `emit_transfer`
  lives on `ContractProxy` itself, independent of whatever `View`/`Write` methods the interface
  declares, and takes only `value` (no `on=`). Fixing the call shape made `claim_bond()` stop
  reverting (`payout_claimed` now flips to `True` cleanly) — **but it still does not move any
  GEN.** Verified two ways: (1) the two-party `payout_proof` balance-delta test showed the
  winner's wallet unchanged besides gas, even after watching the underlying tx for 15 minutes
  in case of an async/finalization-gated settlement; (2) a throwaway pair of contracts (a
  "sender" with a `send_to(target, amount)` method calling `emit_transfer`, and a "receiver"
  with a payable `__receive__`) showed the sender's balance, the receiver's balance, AND the
  receiver's `__receive__`-driven counter **all** unchanged after the call. So this isn't an
  EOA-vs-contract distinction — `emit_transfer(value=...)` appears to be a genuine no-op on
  this pinned Bradbury runner regardless of target type, full stop.
- **What actually works: a plain signed L1 transaction, no GenVM call at all.**
  `GenLayerClient` (the off-chain `genlayer_py` client) subclasses `web3.py`'s `Eth` directly,
  and Bradbury's underlying chain is a normal EVM-compatible chain underneath the GenVM
  consensus layer. Building, signing (via `eth_account.LocalAccount.sign_transaction`), and
  sending a standard native-value transfer (`to`, `value`, `gas=21000`, `chainId=4221`) via
  `client.send_raw_transaction(...)` settles **instantly** (`status: '0x1'` in the same call,
  no polling needed) and moves the exact GEN amount. This is a real, fundamental difference
  from GenVM's contract-mediated `emit_transfer` — it bypasses GenVM/consensus entirely and
  hits the L1 directly.
  - **Amended 2026-08-02 — "instantly" is not guaranteed; do not build on it.** Under network
    congestion this same call returned a hash for a transfer that was **never mined**
    (`not found` on receipt lookup, recipient balance unchanged), reproduced from a quiet
    account with a clean nonce. A returned hash is not delivery. `send_raw_transaction` must
    always be followed by `wait_for_transaction_receipt` and a `status == 1` check — see
    `scripts/relay_payouts.py::send_native`, and `docs/LIVE-PROOF.md` for the on-chain record
    of what happens when it is not.
  - **Re-confirmed 2026-08-03.** Once congestion cleared, plain L1 transfers mine normally
    again (`0.039 GEN`, `status 0x1`, tx `0xcb58cda1…d0e6a271`). The mechanism was never
    broken; its latency is simply not a constant, so the receipt check stays mandatory.
- **Consequence for the contract design**: `_pay()`/`claim_bond()` cannot deliver GEN *from the
  contract's own custodied balance* — there is currently no working transfer-out primitive at
  the GenVM layer, so bonds collected via `swear`/`challenge` (confirmed real and correctly
  custodied — the contract's on-chain balance does grow by exactly the bonds paid in) are
  presently **stranded once inside the contract**, with no code-level way to extract them. The
  practical fix is a non-custodial settlement-intent pattern: `claim_bond()` only records *who
  is owed what* (unchanged contract logic otherwise), and `scripts/relay_payouts.py` — an
  off-chain relayer with its own independently funded wallet — reads claimed-but-undelivered
  payouts and sends the real GEN via the plain-L1-transaction method above. The relayer
  maintains its own local delivery ledger (`scripts/.relay_state.json`, gitignored) as its
  idempotency guard, since `payout_claimed=True` only means "the winner asked," not "it was
  paid." Confirmed end-to-end: `scripts/sworn_smoke.py payout_proof` produced an exact
  balance-delta match (winner +0.039000 GEN, loser −0.039003 GEN, the 0.000003 difference being
  the relay tx's own gas).
- **Confirming a transfer succeeded needs a two-party balance-delta proof**, not just a clean
  `ACCEPTED` poll — that was the exact trap that hid the original bug for an entire phase, and
  also caught a `LEADER_TIMEOUT` on `claim_bond()` itself mid-proof (transient, fixed by
  retrying the call — the relay step now refuses to run unless `claim_bond` durably succeeded
  first, to avoid ever relaying against an unrecorded claim).

## Phase 5 (frontend) — Read Architecture v2

- **Founder guidance, taken seriously:** after early RPC-flakiness reports from the browser
  console, GenLayer raised the public Bradbury RPC's rate limit — but the accompanying feedback
  was architectural, not just "call less": *"you need to think about a different architecture —
  the RPC is a shared resource and we need to make sure all developers can access it reliably."*
  The frontend's original design made every visitor's browser an independent chain reader
  (`O(visitors x assertions)` upstream load) — that fails the shared-resource test by
  construction, no matter how generous the rate limit. Fix: `proxy/app.py` (already deployed for
  the ONCHAIN_METRIC `eth_call` proxy) grew a cached `/state/summary` + `/state/assertion/<id>`
  tier that is the *single* upstream reader for the whole console; every browser reads that cache
  instead. Upstream load is now O(1) — flat regardless of visitor count. See
  [`proxy/README.md`](../proxy/README.md#read-architecture-v2--shared-rpc-friendly-cached-reads).
- **`rpc-bradbury.genlayer.com` sits behind Cloudflare, which bot-challenges the default
  `python-requests` User-Agent.** Server-side reads from the proxy got a `403` with a "Just a
  moment…" HTML challenge page instead of JSON — not a rate limit, a UA fingerprint block. Same
  class of issue as the DDG-blocking-datacenter-egress-IPs note in Phase 2, different vendor. A
  real-browser `User-Agent` header on the proxy's upstream `gen_call` requests fixed it
  immediately (browsers hitting the RPC directly were never affected — a real browser's own UA
  already passes). Confirmed live: local proxy instance served genuine chain data end-to-end
  through `frontend/sworn-client.js`'s proxy-read path before this was ever deployed to Render.

## Phase 6 (settlement re-probe) — the Phase-3 "universal no-op" conclusion was WRONG

Re-probed from scratch before touching claim logic, because the reviewer asked for real
on-chain custody release and the Phase-3 note above said that was impossible. It is not
impossible — the earlier diagnosis conflated two different failures.

**Method.** Two throwaway contracts pinned to the *same* runner SWORN uses
(`py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6`): a sender funded
with 0.06 GEN via a payable method, and a receiver with a payable `__receive__` that
counts hits and value. Every attempt was wrapped in `try/except` that writes the
outcome *into contract storage*, because this runner gives no legible error in the
receipt. Balances were read before and after every single call — never trusting an
`ACCEPTED` status, per the trap documented above.

- sender   `0x85D177CFaF1AC20ab61EBAe3b5883b3B0615F616`
- receiver `0xb66394c72f48764106BdCB0eE8dCE2E46c481A7E`

**Results** (0.005 GEN per attempt):

| # | mechanism | target | `on` | tx | recipient Δ (SETTLED) | verdict |
|---|---|---|---|---|---|---|
| A1 | `emit_transfer` | contract | `accepted` | `0x1bf78eda…c62a04d` | **+0.005000** | **pays, promptly** |
| A2 | `emit_transfer` | contract | `finalized` | `0xcaa3e462…44d8bdb7` | **+0.005000** | **pays, but only at finalization** |
| D1 | `emit(value=…).fund()` | contract | `accepted` | `0x2c4e648c…95583ae1` | **+0.005000** | **pays** |
| B1 | `emit_transfer` | EOA | `accepted` | `0xbc81a7c0…7e0504d0` | 0 | never pays |
| B2 | `emit_transfer` | EOA | `finalized` | `0x7f81d870…943858b9` | 0 | never pays |
| C1 | pull → `gl.message.sender_address` | EOA | `accepted` | `0x71ac010a…bb9eae4f` | 0 | never pays |
| E1 | `emit_transfer` | third-party EOA | `accepted` | (hash not captured — client crashed) | **0** | never pays |

**CORRECTION, and a lesson about this runner.** An earlier version of this table marked
A2 and D1 as no-ops. That was wrong, and wrong for the reason documented above: those
verdicts came from balance snapshots taken ~8s after `ACCEPTED`, which is not settled
state. Re-reading once every transaction had reached statusCode 7 (`Finalized`)
reconciles exactly: sender funded 0.06 GEN, 0.025 GEN out, five deliveries, receiver
balance 0.025 GEN, `__receive__` counter 4 — and only THREE `emit_transfer` calls used
`on='accepted'`, so the fourth `__receive__` is A2 arriving late. **Do not conclude
"no-op" from a short post-ACCEPTED read.** We made that mistake twice in this project.

A1 is unambiguous: sender `0.060000 → 0.055000`, receiver `0.000000 → 0.005000`, and the
receiver's `__receive__` counter went `0 → 1`. Value moved and the recipient executed.

E1 targeted the *challenger* wallet rather than the transaction sender, so gas cannot
confound the reading: that address sat at `2.0041238737641955 GEN` before the call and
at `2.0041238737641955 GEN` after it. Not a rounding question — byte-identical.

**Two separate findings, previously collapsed into one wrong one.**

1. **`on` defaults to `'finalized'`, which defers delivery invisibly.** The SDK
   signature is `emit_transfer(*, value, on='finalized')` — note `on` *does* exist and
   *is* accepted (the Phase-3 note above claims it does not; that is incorrect, and was
   checked against the wrong SDK generation). `'finalized'` applies the transfer only
   when the transaction finalizes. It **does** eventually deliver — A2 above proves it —
   but until then the call reports success, the recipient's balance is unchanged, and
   nothing distinguishes "queued" from "failed". **This, not a broken primitive, is what
   produced every "emit_transfer is a no-op" observation in Phase 3**: the observation
   window was always shorter than finalization. With `on='accepted'` the same call pays
   inside the transaction, which is what a settlement claim needs — it must either pay
   now or not report itself paid.

   (Note also: statusCode 7 *is* reachable. `docs/FINALIZATION_RATE.md` records never
   observing it in one session; every probe transaction here reached it given enough
   time. Slow, not absent.)
2. **Contract → EOA does not pay, by any mechanism tested, and waiting does not help.**
   `emit_transfer` to a wallet, with either `on` value, and the pull shape (transferring
   to `gl.message.sender_address` when a wallet calls in) all report success and move
   nothing. Every one of those transactions reached statusCode 7 with the recipient
   balance still unchanged, so unlike A2 this is a hard failure and not a deferral. The
   third-party EOA read `2004123873764195400` wei before and after, hours later.
   Contract → contract works. There is no working path from a GenVM contract's custodied
   balance back to an ordinary wallet on this runner.

**Was a newer runner the answer?** v0.3 of the SDK adds `genlayer.chain.Account`, whose
docstring says explicitly it can "emit transfer messages to any address, even if there
is no contract deployed at it" — which reads exactly like the EOA gap being closed.
Bradbury does not serve it: deploying a v0.3-style contract pinned to the current
`py-genlayer` runner id (`1zr6nqk5…lqvfvwh`, computed from `runners/support/versions/
current.nix`) returned `ACCEPTED` and then `contract not found at address` on read — the
`ACCEPTED`-is-not-persistence trap again, this time hiding an unresolvable runner id.

**Consequence for SWORN.** Bonds are custodied for real and can now genuinely be
released on-chain — promptly, with `on='accepted'` — but only to a contract recipient. Because asserters and challengers
are wallets, an on-chain-only `claim_*` would flip a claimed-flag while delivering
nothing to the winner, which is precisely the defect under review. The two facts worth
reporting upstream: (a) `on='finalized'` deferring delivery with no observable pending
state is a sharp default given how long finalization takes here, and (b) contract→EOA
value transfer appears unsupported on this runner with no error surfaced either way.
Both are written up in `docs/UPSTREAM-ISSUE.md`.

## Phase 6b — can a contract *verify* a recipient's delivery capability? (No)

Given Phase 6, settlement has to route: pay natively where that works, hand off to a
relayer where it does not. That needs the contract to tell "there is code at this
address" from "this is a wallet". There is no `extcodesize` in this SDK, so the
candidate signals were probed directly with a throwaway contract
(`0x034fec2ff76D39F72E69f2854B50a073de9b717D`), one signal per transaction.

The first attempt put all three signals in one method and came back with an **empty
log for both target types** — which was itself the finding: at least one signal raised
something uncatchable, reverting the transaction and rolling back the log entries the
earlier signals had already written. Hence one-signal-per-transaction, plus a `ctrl()`
control that only appends, to distinguish "reverted" from "contract is broken".

| signal | contract target | EOA target |
|---|---|---|
| `ctrl()` control | persists | persists |
| `view().stats()` cross-call | **OK** — returned the real struct | **no log entry: transaction REVERTED** |
| `view()."#get-schema"` | reverted | — |
| `.balance` read | OK | OK (`2004123873764195400`) |

**Conclusions.**

1. A cross-contract call to an address with no code does not raise catchably — it traps
   and reverts the entire transaction. `try/except` around it does not help. So it can
   be used to *abort* a settlement but never to *route* one.
2. `.balance` works for wallets and contracts alike and discriminates nothing.
3. The `#get-schema` special method is not reachable through the proxy's `view()` path
   from inside a contract.

So capability cannot be established by inspection. SWORN instead establishes it by
**call origin**: `register_onchain_recipient()` accepts a caller only when
`gl.message.sender_address != gl.message.origin_address`. `origin_address` is the EOA
that signed the transaction, so the two differ only for an internal call — something a
wallet cannot originate. Any address that reaches that line has demonstrably executed
code, which is exactly the property that makes a native transfer to it land. A wallet
calling it directly is refused, so it cannot route its own payout into a silent no-op.

**Worth raising upstream:** a cheap, catchable capability check (an `extcodesize`
equivalent, or making a call to a code-less address a catchable `UserError` rather than
a trap) would remove the need for a registry entirely. As it stands, any contract that
pays out has to either restrict itself to pre-registered recipients or risk marking a
payout settled that silently never happened.
