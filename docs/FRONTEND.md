# FRONTEND — integration decisions & Phase 0 record

Phase 5 wires the Claude Design frontend (Landing + Console) to the live SWORN
contract per the integration spec. This file records the load-bearing decisions
and their verification, in the same spirit as `GENLAYER-FEEDBACK.md`.

## Read Architecture v2: proxy-cached reads, direct RPC as fallback (DECIDED, verified live)

GenLayer founder feedback after the RPC-flakiness reports: the public Bradbury RPC is a shared
resource across every developer on the testnet, and the original design (every browser doing its
own N+1 direct reads) doesn't scale with traffic. `proxy/app.py` (already deployed for the
ONCHAIN_METRIC `eth_call` proxy) now also serves `GET /state/summary` and
`GET /state/assertion/<id>` — a cached, single-upstream-reader tier (single-flight,
stale-while-revalidate, `ETag`/304, disk-persisted so cold starts degrade to staleness not a
blank page). `sworn-client.js`'s `getStateSummary()`/`getStateAssertion(id)` try this first and
fall back to the direct `gen_call` path (below) automatically on any failure — same return shape
either way, so `hydrate()`/`refreshDetail()` don't branch on which path served the read. This
collapses the browser's own N+1 (`hydrate()` no longer calls `getParams`/`listAssertions`/
`getAssertionsBatch` separately) into one request when the proxy is warm. Full design + mechanics
+ acceptance-gate verification: [`proxy/README.md`](../proxy/README.md#read-architecture-v2--shared-rpc-friendly-cached-reads)
and [`GENLAYER-FEEDBACK.md`](GENLAYER-FEEDBACK.md#phase-5-frontend--read-architecture-v2).

**Trust framing:** the proxy cache is a performance layer, never a truth layer — writes never
touch it, and the assertion detail page has a "verify on chain" action
(`sworn-client.js::verifyOnChain(id)`) that re-reads straight from the chain, bypassing the cache
entirely, so nobody has to trust the proxy to read SWORN's verdicts.

**Polling etiquette** (`createPoller` in `sworn-client.js`, used for all route polling): jittered
base interval (±20%, so many open tabs don't poll in lockstep), exponential backoff on failure
(2s → 4s → 8s, capped 60s, reset to base on the next success), and in-flight-request coalescing
per cache key so a slow proxy response can't trigger a pile of duplicate requests.

## Read transport (direct-RPC fallback path): hand-rolled raw `gen_call` — zero dependencies (DECIDED, verified live)

The browser read path does **not** use genlayer-js. `frontend/sworn-client.js`
replicates the proven Python `scripts/_gl.py::raw_read` wire format directly:

1. calldata object `{method, args}` → the GenLayer calldata codec
   (ULEB128-tagged: 3-bit type tags for null/bool/int/bytes/str/arr/map —
   mirrored from `genlayer_py/abi/calldata/{encoder,decoder,consts}.py`),
2. `RLP([calldata_bytes, 0x00])` → hex,
3. JSON-RPC `gen_call` `{type:"read", to, from, data, transaction_hash_variant}`,
4. response hex → calldata-decode → plain JS object.

**Verified live** (Node 18, `frontend/smoke_read.mjs`): `params()`,
`list_assertions("")`, `get_assertion(id)` and `read_truth(id)` all round-trip
against `0x74Cd…9B99` and return the exact object shapes the Python harness
gets. Integers arrive as JS numbers when ≤ MAX_SAFE_INTEGER, `u256` money
fields arrive as strings from the contract views (display-converted by
`fmtGen`, 6 dp).

Why not genlayer-js for reads: the Python SDK's `read_contract` is broken on
Bradbury v0.18 (see GENLAYER-FEEDBACK.md) so the raw path was already the
proven one; hand-rolling it removes the entire dependency/bundler surface —
the console stays a static page with `<script type="module">`.

**CORS: verified open.** `rpc-bradbury.genlayer.com` answers preflight with
`access-control-allow-origin: *`, `allow-methods: HEAD,POST`,
`allow-headers: Content-Type`. Browser reads work from any origin. Reads use
`from: 0x000…000` — no wallet needed (the trustless-reads story).

**Read resilience.** `rpc()` retries transient transport failures (network drop,
429, 5xx) 3× with backoff `[200, 600, 1400]ms`; deterministic JSON-RPC
application errors are not retried. This matters because a full `hydrate()` fires
`1 + 1 + N` reads (params, list, batched get_assertion) — before the retry, a
single flaky request would blank the whole Assertions page with the "Couldn't
reach the indexer" banner while `sworn_smoke.py list` (one request) succeeded at
the same moment. Batch concurrency is capped at 3. On a final failure the console
keeps the last successful list and shows a "may be stale" strip instead of
erroring; the hard-error state only appears when there is no cached read at all.

## Write transport: injected EIP-1193 wallet / MetaMask (DECIDED, verified live)

Writes go through `window.ethereum`: `ensureWallet()` requests accounts and
adds/switches to Bradbury as a custom chain (id 4221 / `0x107d`, RPC above,
GEN 18 dp). Privy was considered and rejected: extra dependency + app id for
no additional capability at this stage.

**Critical correction (a GenLayer write does NOT go to the IC directly).**
The first cut sent `eth_sendTransaction` straight to the SWORN address with the
RLP calldata in `data`. That is wrong and silently no-ops at the GenVM layer —
MetaMask reports an EVM tx, but no assertion is ever created (the symptom: swears
"land" in the wallet yet never appear in `list_assertions`). Mirroring
`genlayer_py.write_contract`, a write must be **wrapped in the consensus
contract's `addTransaction` and sent there**:

1. inner GenVM calldata = the calldata codec of `{method, args}`;
2. `RLP([calldata, leaderOnly])` where `leaderOnly = false` RLP-encodes to the
   **empty byte string `0x80`** (not `0x00` — this was a second, latent bug);
3. ABI-encode `addTransaction(address sender, address recipient, uint256
   numValidators, uint256 maxRotations, bytes calldata, uint256 validUntil)`
   (selector `0xe71d5196`), recipient = the SWORN address, numValidators = 5,
   maxRotations = 3, validUntil = 0;
4. `eth_sendTransaction` to the **consensus main contract**
   `0x0112Bf6e83497965A5fdD6Dad1E447a6E004271D`, with the bond as tx `value`.

The pollable GenLayer tx id is **not** the L1 hash — it is emitted as
`NewTransaction`/`CreatedTransaction` (topic0 `0xdab9…d5a5` / `0x8620…3f9b`) in
the L1 receipt's logs; `walletWrite` reads it back from the receipt before
returning so `gen_getTransactionStatus` polling works. `frontend/smoke_encode.mjs`
asserts the JS `addTransaction` bytes match `genlayer_py`'s output **byte-for-byte**
for a sample swear (offline CI gate), so this can't silently regress.

## Runtime config: generated, never hardcoded

`scripts/gen_frontend_config.py` writes `frontend/sworn-config.js` from
`deploy/sworn.deployment.json`. Re-run after every redeploy (the address
rotates). Components import `SWORN_CONFIG` and pass it to
`configure()` — no address literals anywhere in the UI.

## Files

```
frontend/
  SWORN Landing.dc.html   marketing page (CTA → console; filename kept exactly
                          as the landing references it, so the link just works)
  SWORN Console.dc.html   the console (dc-runtime React; DCLogic component)
  support.js              dc-runtime (renders the x-dc documents)
  sworn-client.js         THE integration surface: reads/writes/polling/errors
  sworn-config.js         GENERATED — contract address + endpoints
  smoke_read.mjs          CI smoke: live read-only round-trip (node >= 18)
  smoke_encode.mjs        offline: write encoding == genlayer_py byte-for-byte
  smoke_syntax.mjs        offline: compiles the DCLogic script (catches JS errors)
  smoke_render.mjs        CI smoke: runs renderVals() for every route on empty +
                          live state with a stubbed DCLogic base (catches binding
                          bugs headlessly — it already caught a missing state field)
  package.json            {"type":"module"} so Node can run the smokes
  _ds/                    design system (tokens + component bundle)
  assets/                 sworn-mark PNGs (bone mark used as stand-in for the
                          ink variant — replace assets/sworn-mark-ink.png when
                          the real espresso-on-light export exists)
```

## Local dev

```bash
cd frontend && python3 -m http.server 8090
# open http://localhost:8090/SWORN%20Landing.dc.html
# console directly: http://localhost:8090/SWORN%20Console.dc.html
# NOTE: the landing CTA links to /console — that clean path only resolves via the
# vercel.json rewrite in production. Under a plain static server, open the console
# by its file URL above.
node smoke_syntax.mjs   # offline: DCLogic script compiles
node smoke_render.mjs   # live: every route's bindings run clean on empty + live state
node smoke_read.mjs     # live: read-path round-trip against the deployed contract
```

## What's wired (Phases 1–5)

The console's `DCLogic` component was converted from a hardcoded `DATA()` mock to
live hydration through `sworn-client.js`:

- **Reads** (`hydrate`, `refreshDetail`, `runRt`, `refreshBalance`): `params`,
  `list_assertions` + batched `get_assertion`, `dispute_summary`, `read_truth`,
  `eth_getBalance`. Per-route polling (lists 20s, detail 5s until settled, wallet
  30s), paused when the tab is hidden; detail polling stops once the assertion is
  `RESOLVED_*`.
- **Writes** (`submitSwear`, `doChallenge`, `doResolve`, `doFinalize`, `claimBond`)
  through the injected wallet, each followed by verify-by-read; `resolve` warms the
  proxy first and streams consensus phase names; `claim` shows route-appropriate copy
  (on-chain release vs pending relayer delivery).
- **Honest scope**: dashboard finalization/agreement stats are labeled doc-sourced;
  the validators page shows the static consensus-set facts plus votes only for
  resolves initiated in the current session (no fabricated global feed); activity is
  the local tx journal + recent on-chain settlements; the read_truth "consumer
  effect" panel is labeled an example. Wallet figures are computed from live records
  for the connected address; a claim either releases custody on-chain (contract
  recipients) or is marked pending until the relayer delivers and attests (wallets).

## Responsive refinement (mobile/tablet spec v1.0 — layout only, identity unchanged)

The desktop experience (≥1025px) is the approved baseline and is untouched: every
responsive change is gated behind `max-width` media queries, and the fluid type
(`clamp(floor, vw, desktop)`) resolves to the exact prior pixel values well below
1025px. Breakpoints are 480 / 768 / 1024 (documented constants — CSS custom
properties can't appear in `@media` conditions). Because the dc-runtime renders
styles inline, sub-desktop overrides use `!important`, one per inline declaration.

What changed, by phase of the spec:

- **Phase 0 (root cause).** Viewport meta was already present in both documents.
  The real faults: an orphaned `.hidenar` class (the top-bar search never hid),
  no drawer/FAB, landing grids that never collapsed, and the landing architecture
  SVG (`min-width:760px`) clipped by an `overflow:hidden` panel — the reported
  "cut off diagram".
- **Console shell.** ≤1024px the fixed sidebar becomes a state-driven off-canvas
  drawer (scrim, ESC dismiss, focus moved in on open / back to the trigger on
  close, closed on every navigation; the old horizontal `.mobilebar` was removed).
  ≤768px the top bar keeps logo + bell + account chip; the search box hides and
  the "Swear statement" CTA relocates to a fixed bottom-right FAB (same dark-fill
  treatment, `feather` icon) with bottom screen padding for clearance. ≤640px the
  network pill hides. ≤480px toasts become full-width banners above the FAB and
  modals present as bottom sheets (`max-height:88vh`, scrollable).
- **Console routes.** Wallet "Open bonds" grid rows re-stack as cards ≤768px
  (id+statement full-width, meta pairs below); the tx-history Table wrapper
  scrolls internally (`.tblwrap`). The swear preview column collapses to an
  accordion ≤768px (`previewOpen` state, toggle only rendered there). A settled
  assertion's EconomicSettlement renders above the timeline ≤1024px (the story is
  over — lead with the ending) and the in-column copy hides; open assertions keep
  actions at the top as before. Activity meta is single-line ellipsized. All
  route h1s are fluid (`clamp(28px, 5.5vw, 38px)` etc.).
- **Landing.** All section grids collapse ≤900px (hero, 6-step lifecycle → 2 → 1,
  economics band, 3-col cards, read_truth, developers, footer 4 → 2 → 1); section
  padding steps down ≤768px; hero/CTA display type is fluid (66 → 38px floor).
  The architecture SVG scrolls inside its panel (`.diagram-scroll`) with a
  right-edge fade affordance instead of being clipped. Nav links collapse to a
  44px menu button + slide-down panel ≤900px (state-driven, ESC-dismissable,
  closes on anchor tap).
- **A11y/perf.** Interactive targets ≥44px at mobile widths (`.iconbtn`,
  drawer rows, menu button); drawer/sheet/menu animations collapse under
  `prefers-reduced-motion`; `pagehide` listener stops polling (mobile Safari
  doesn't reliably fire `visibilitychange`); lucide loads with `defer`; fonts
  already used `display=swap`. `startRoutePolling` now guards `!this.C` so a
  failed client-module load can't throw at boot.

Verified headlessly: console syntax/encode/render smokes green, plus targeted
binding checks (drawer open/close/nav-closes-it, preview accordion toggle,
landing menu toggle). Real-device pass (iOS Safari / Android Chrome, one-handed
demo loop) is the remaining user-driven gate.

## Known constraints carried into Phases 1–5, updated for Read Architecture v2

- The proxy's `/state/*` tier requires `SWORN_ADDRESS` set in its environment and redeployed
  after every contract redeploy (address rotates) — the CI offline gate checks
  `proxy/README.md`'s documented value against `deploy/sworn.deployment.json`, but the actual
  Render env var is set by hand and isn't CI-checkable.
- Until the proxy is redeployed with the new endpoints, `/state/*` 404s and every read silently
  and correctly falls back to the direct path — zero regression, just no upstream-load reduction
  yet.

- `list_assertions` returns ids only → N+1 `get_assertion`, batched (cap 5),
  fine at testnet scale.
- No `effective_min_bond(addr)` view → preflight uses `params().min_bond`
  + 25% buffer; `ERR_LOW_BOND` surfaced with guidance.
- No events → activity is derived (recent settled + localStorage tx journal).
- Resolve tx hash isn't stored on-chain → validator votes only for
  session-initiated resolves.
- Never trust a bare ACCEPTED: every write is followed by a verify-by-read
  before the UI declares success (the documented Bradbury trap).
- Claims are per-recipient (`claim_asserter` / `claim_challenger` /
  `claim_protocol_fee`; `claim_bond` is a compatibility router) and delivery is
  routed by verified recipient capability: a contract recipient is paid out of
  custody inside the claim transaction, a wallet is marked `*_pending` until the
  relayer delivers and attests. Every claim surface says which of the two applies.
