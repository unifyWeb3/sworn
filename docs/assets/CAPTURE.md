# Screenshots — provenance and re-capture

All images in this directory are **real captures of the live deployment**
(https://swornic.vercel.app), taken headlessly at a 1440px-wide viewport against the
pinned contract `0x74Cd8e753E970D2D70Bfca46068e10CEEb6d9B99` on Bradbury 4221. Each
image height is trimmed to its content. No placeholders, no mockups, no composites.

| File | View | What it shows |
|---|---|---|
| `01-landing.png` | `/` | Landing hero, tagline, pinned contract + chain |
| `02-overview.png` | `/console` → Overview | Bonds custodied · assertions · finalization · protocol fees, lifecycle, recent settlements |
| `03-assertion-detail.png` | Assertions → Settled → `0x4032…3021` | **The money shot.** Consensus timeline + economic settlement: distinct winner `0x3d59…2a5d` (+0.076050 GEN) and slashed loser `0x3211…88d3` (−0.039000 GEN), slashed 0.039000, protocol fee 0.001950 |
| `04-swear.png` | Console → Swear statement | Live preview + "Your bond is at risk" notice, `ONCHAIN_METRIC` spec filled |
| `06-read-truth.png` | Console → `read_truth()` | A real query returning the settled `TRUE` label plus the `consumer_escrow.py` gate resolving to RELEASED |
| `07-onchain-metric.png` | Assertions → Settled → `0xfe7d…5a3c` | `ONCHAIN_METRIC` resolved against real USDC mainnet supply — comparator output, no LLM |

## Why `03` uses that assertion

It is the only settled dispute with a **genuinely distinct asserter and challenger** where
one side won and the other was slashed. Several other settled assertions are
self-challenged (same address on both sides), which would render a settlement panel
showing the same address as winner *and* loser — technically correct, but it reads as
self-dealing in the one screenshot that has to prove the economics are real.

`07-onchain-metric.png` covers the reverse tradeoff: a more credible statement and the
no-LLM path, but self-challenged. The two together carry the claim without either one
having to overreach.

## Re-capturing

Requires Chromium system libraries (`libnss3`, `libnspr4`, and the usual GTK/X stack) and
Playwright's browser binaries in `~/.cache/ms-playwright/`.

```bash
npm install --no-save playwright@1.49.1
node capture.mjs        # see the script in git history, or rebuild from the notes below
```

Points that matter if you rebuild the script:

- **Resize before you shoot, then wait for data.** The console refetches on viewport
  change; screenshotting immediately after `setViewportSize()` captures zeroed tiles and an
  empty settlements list. Poll for expected strings before capturing.
- **The console is state-driven, not URL-routed.** Navigate by clicking nav buttons; there
  is no distinct URL per view. Nav buttons carry count badges, so match on the *first line*
  of `innerText`, not the whole string.
- **`read_truth()` appears twice** — the sidebar nav item and the submit button beside the
  input. Sort candidates by `getBoundingClientRect().left` and take the rightmost to
  submit.
- **The Assertions route opens on "Open disputes"**, which is empty. Click **Settled**
  first.
- **The proxy read tier is CORS-blocked from the browser** (see below), so the console
  falls back to direct `gen_call`. Reads take several seconds — be generous with waits.
- Capture against the live Vercel deployment. The landing CTA's `/console` clean path only
  resolves via the `vercel.json` rewrite in production.

## Known issue observed during capture

`https://sworn.onrender.com/state/summary` returns **no `Access-Control-Allow-Origin`
header**, so every browser request from `https://swornic.vercel.app` is blocked by CORS
and the client falls back to direct `gen_call`. The fallback works — the console renders
correct live data — but the shared-read-cache tier is not actually serving the deployed
frontend right now, which is the load-shedding benefit it exists to provide. The proxy
answers fine server-side (`curl` returns full JSON). This is a proxy CORS-header fix, not
a frontend change; it does not affect any protocol claim, since the cache is explicitly
non-authoritative.

## There is no `05-truth-receipt.png`

The Truth Receipt is **specified but not implemented**. It is recommendation **N4** in
[`docs/SUBMISSION_SPEC.md`](../SUBMISSION_SPEC.md) §7, targeting
`frontend/SWORN Console.dc.html` and `frontend/sworn-client.js`. Verified absent: the
string `receipt` does not occur in the console page at all, and `sworn-client.js` has no
`buildReceipt()` — its only `receipt` references are Ethereum transaction receipts in the
write path.

Do not fabricate this screenshot. The README describes the Truth Receipt as a specified
artifact under roadmap, not as a shipped feature. If N4 is implemented later, capture the
receipt card on a resolved assertion as `05-truth-receipt.png` and move that README
paragraph out of the roadmap section.
