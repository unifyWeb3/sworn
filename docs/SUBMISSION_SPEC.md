# SWORN — v1 Submission Engineering Specification

> ## ⚠️ FROZEN v1 ARTIFACT — superseded, do not read as current specification
>
> This document describes the **v1 submission** and is preserved unedited as a record of
> it. The settlement model it specifies **no longer matches the contracts**, following
> the reviewer-requested rework.
>
> Specifically, everything in here about payouts is superseded:
>
> | this document says | actually true now |
> |---|---|
> | "Payouts are **settlement intents**: `claim_bond()` flips `payout_claimed`" | Claims are **per-recipient and idempotent** — `claim_asserter` / `claim_challenger` / `claim_protocol_fee`, each with its own flags. `claim_bond()` is a compatibility router. `payout_claimed` survives only as a derived field. |
> | "GEN delivery is performed by the off-chain relayer … because GenVM `emit_transfer` is a confirmed no-op" | That finding was **retracted**. `emit_transfer` works. Delivery is **routed by verified recipient capability**: contract recipients are paid out of custody inside the claim transaction; wallets go to the relayer, which must confirm a delivery receipt before attesting. |
> | ABI samples listing `payout_claimed` as the claim field (§ near the end) | `get_assertion()` now returns `asserter_claimed` / `challenger_claimed` / `protocol_fee_claimed`, the matching `*_pending` flags, `*_route`, `protocol_fee` and `delivery_ref`. |
>
> For the current model read, in order:
> [`CONSENSUS_DESIGN.md`](CONSENSUS_DESIGN.md) (settlement + routing + the stranded-custody
> consequence), [`BUILD.md`](BUILD.md) (how a consumer should integrate),
> [`GENLAYER-FEEDBACK.md`](GENLAYER-FEEDBACK.md) (the runtime evidence), and
> [`LIVE-PROOF.md`](LIVE-PROOF.md) (on-chain verification).
>
> The non-settlement content — trust boundaries, diagrams, documentation structure — is
> still broadly accurate, but **verify against the contracts before relying on any of it.**

### Documentation, diagrams, trust-boundary explanation, and the Truth Receipt UI
### Status: implementation brief · does not change the protocol

This document is the source of truth for the v1 submission polish pass. It was
produced after a full repository audit (Phase 0, below) and every architectural
statement in it is verified against the current implementation. It specifies
**documentation and presentation work only** — the deployed contracts, consensus
mechanism, challenge flow, bond mechanics, settlement logic, and `read_truth()`
are the submission target exactly as they exist today.

How to use this document: implement the items labeled **NOW (Submission)** in the
order given in §10. Items labeled **ROADMAP (SWORN v2)** are to be *documented*
(in `docs/ROADMAP.md`) but **not built**. Before editing any file, re-verify the
audit facts in §1 still hold; if the repository has diverged, preserve the intent
and update paths/names — do not touch protocol code under any circumstance.

---

## 0. Submission Scope

**Included in this submission**

- ✓ README architecture revision (executive overview → consumer contracts)
- ✓ `docs/ARCHITECTURE.md` (new): full layered architecture + trust boundaries
- ✓ `docs/ROADMAP.md` (new): SWORN v2 direction, explicitly future work
- ✓ ASCII protocol diagrams (layered, end-to-end, trust boundary, receipt lifecycle, v1 vs v2)
- ✓ Truth Receipt UI (presentation-layer artifact in the existing console)

**Not included — explicitly out of scope**

- ✗ protocol contract changes (`contracts/sworn.py`, `contracts/consumer_escrow.py`)
- ✗ consensus mechanism changes (the agreement band, `resolve()`, prompts)
- ✗ optimistic challenge flow or window changes
- ✗ bond mechanics or settlement math changes
- ✗ `read_truth()` changes
- ✗ proxy behavior changes (`proxy/app.py`)
- ✗ any SWORN v2 item (documented only)

---

## 1. Phase 0 — Repository Audit (completed; facts verified against code)

Every statement below was verified by reading the current implementation, not
prior documentation. Line references are to the files at the audited revision.

**Protocol core (`contracts/sworn.py`) — verified:**

- Two assertion kinds exist: `WEB_EVENT` and `ONCHAIN_METRIC` (`_KINDS`).
- Status machine: `PENDING → CHALLENGED → RESOLVING → RESOLVED_TRUE |
  RESOLVED_FALSE | RESOLVED_UNRESOLVABLE`, plus the unchallenged path
  `PENDING → RESOLVED_TRUE` via `finalize_unchallenged()`.
- **Fully deterministic entry points** (no LLM, no network, no nondet block):
  `swear()` (payable; bond = tx value; dedup, forbidden-token and min-bond
  guards), `challenge()` (payable; window check), `finalize_unchallenged()`
  (window-elapsed check), `claim_bond()` (records a settlement intent), and all
  views (`params`, `list_assertions`, `get_assertion`, `dispute_summary`,
  `read_truth`, `read_truth_by_ref`).
- **The only consensus entry point is `resolve()`**, callable only for a
  `CHALLENGED`/`RESOLVING` assertion — i.e. only after someone has bonded a
  disagreement. Unchallenged assertions never invoke consensus.
- Inside `resolve()`, both kinds share one agreement mechanism
  (`_run_label_consensus`: hand-rolled `gl.vm.run_nondet` leader/validator with
  identical-label agreement and static error classes `[EXPECTED]` /
  `[EXTERNAL]` / `[LLM_ERROR]` so failures also finalize):
  - `WEB_EVENT`: leader gathers evidence (asserter sources + independent search
    via the proxy, per-round cached) and calls `gl.nondet.exec_prompt` — **this
    is the only LLM call in the protocol**.
  - `ONCHAIN_METRIC`: leader runs `_settle_onchain` — a mechanical, pinned-block
    `eth_call` through the proxy plus integer comparator math. **No LLM.** It
    still passes through the same validator-agreement machinery.
- Settlement math after the label is pure integer arithmetic executed
  deterministically in `resolve()`: TRUE → asserter takes challenger bond minus
  `challenge_fee_bps`; FALSE → symmetric; UNRESOLVABLE → both sides penalized
  (`asserter_penalty_bps` + challenge fee), so neither frivolous assertions nor
  frivolous challenges are free. Griefing strikes escalate a loser's future
  effective minimum bond.
- Deterministic time source is `gl.message_raw["datetime"]` (no `gl.block`).
- Payouts are **settlement intents**: `claim_bond()` flips `payout_claimed`;
  GEN delivery is performed by the off-chain relayer
  (`scripts/relay_payouts.py`) because GenVM `emit_transfer` is a confirmed
  no-op on the pinned Bradbury runner (see `docs/GENLAYER-FEEDBACK.md`).
  Delivery was proven live by two-party balance-delta.
- `read_truth(assertion_id)` returns exactly
  `{found, status, label, resolved, true}`; `read_truth_by_ref(ref_hash)` maps
  an external reference hash to the same shape.

**Consumer proof (`contracts/consumer_escrow.py`) — verified:** deposits GEN
tied to `(assertion_id, beneficiary)`; `release()` calls SWORN's `read_truth()`
via `@gl.contract_interface` and settles `RELEASED` only on
`resolved && true`, otherwise `REFUNDED`. Proven live both ways.

**Evidence transport (`proxy/app.py`) — verified, three distinct roles in one
Flask service (deployed on Render):**

1. `POST /` — deterministic independent-search proxy: byte-identical response
   per `(query, round)` (disk cache + per-key FileLock), so all validators in a
   round see identical search evidence.
2. `POST /rpc` — ONCHAIN_METRIC `eth_call` proxy: pins one Ethereum block per
   round (FileLock race-safe), rewrites `latest`, caches per
   `(payload, round)` — all validators read identical chain state.
3. `GET /state/summary`, `GET /state/assertion/<id>` — the console's cached
   read tier ("Read Architecture v2" in repo docs — note this predates and is
   unrelated to "SWORN v2" in this spec; keep the terms distinct). Single
   upstream reader, stale-while-revalidate, ETag. Non-authoritative by
   construction: browsers fall back to direct `gen_call`, and the console has a
   "verify on chain" action that bypasses it.

**Frontend (`frontend/`) — verified:** static, zero-dependency dc-runtime pages.
`sworn-client.js` is the only integration surface (raw `gen_call` reads;
EIP-1193 writes wrapped in the consensus contract's `addTransaction`; polling;
`verifyOnChain()`). The console (`SWORN Console.dc.html`) has 11 state-driven
routes including an assertion detail page and a `read_truth()` explorer. Four
headless smokes (`smoke_syntax/encode/render/read.mjs`) gate CI.

**Divergences from this task's assumed file names (use the real ones):**

| Assumed in task prompt | Actual in repository |
|---|---|
| `SWORN_Console_dc.html` | `frontend/SWORN Console.dc.html` (space, dot) |
| `docs/ARCHITECTURE.md` | does not exist yet — **created by this spec (NOW)** |
| `docs/ROADMAP.md` | does not exist yet — **created by this spec (NOW)** |
| `docs/protocol/*`, `src/components/*`, `src/app/*` | no such trees; docs live flat in `docs/`, UI lives in `frontend/` |

---

## 2. Repository Navigation  *(NOW — this section also lands verbatim in README)*

| Path | What it is |
|---|---|
| `README.md` | Protocol overview + architecture at a glance |
| `contracts/sworn.py` | Core protocol: bonds, window, consensus, settlement, `read_truth()` |
| `contracts/consumer_escrow.py` | Example consumer — gates escrow release on `read_truth()` |
| `contracts/gatezero.py` | Runner-capability probe (run before `resolve()` was enabled) |
| `proxy/app.py` | Evidence transport: per-round search + `eth_call` determinism, console read cache |
| `frontend/SWORN Console.dc.html` | Protocol console + Truth Receipt UI |
| `frontend/SWORN Landing.dc.html` | Landing page |
| `frontend/sworn-client.js` | The only browser↔chain integration surface |
| `docs/ARCHITECTURE.md` | Layered architecture, trust boundaries, data flow *(new)* |
| `docs/ROADMAP.md` | SWORN v2 — future work, explicitly not in this submission *(new)* |
| `docs/CONSENSUS_DESIGN.md` | The agreement band, labels, determinism sandwich, economics |
| `docs/BUILD.md` | Build-on-SWORN guide: `read_truth()` interface + escrow pattern |
| `docs/GENLAYER-FEEDBACK.md` | Runner quirks + workarounds, honestly logged |
| `docs/FINALIZATION_RATE.md` | Measured live finalization curve |
| `docs/FRONTEND.md` | Frontend integration decisions record |
| `scripts/sworn_smoke.py` | Live on-chain smoke: swear/challenge/resolve/claim/payout_proof |
| `scripts/relay_payouts.py` | Off-chain payout relayer (see GENLAYER-FEEDBACK.md for why) |
| `tests/direct/` | Band test + deterministic-core acceptance tests |

---

## 3. Recommendation index

| ID | Recommendation | Category | Implementation target |
|---|---|---|---|
| N1 | README architecture revision (incl. "SWORN in one minute") | NOW (Submission) | `README.md` |
| N2 | `docs/ARCHITECTURE.md` — full layered architecture + trust boundaries + diagrams | NOW (Submission) | `docs/ARCHITECTURE.md` (new) |
| N3 | `docs/ROADMAP.md` — SWORN v2 documented, not built | NOW (Submission) | `docs/ROADMAP.md` (new) |
| N4 | Truth Receipt UI | NOW (Submission) | `frontend/SWORN Console.dc.html`, `frontend/sworn-client.js` (helper only, no transport changes) |
| R1 | Mechanical Evidence Preparation Layer | ROADMAP (SWORN v2) | documented in `docs/ROADMAP.md` only |
| R2 | Receipt indexing service | ROADMAP (SWORN v2) | documented in `docs/ROADMAP.md` only |
| R3 | Protocol events; native payout delivery; `effective_min_bond` view | ROADMAP (SWORN v2) | documented in `docs/ROADMAP.md` only |

No recommendation mixes categories. N4 is presentation-layer only (see §7
invariants) — it introduces no protocol state and is never consumed by
contracts or consensus.

---

## 4. N1 — README architecture revision  *(NOW · target: `README.md`)*

Keep the existing honest content (economics proof, finalization curve, status
table, quickstart, repo map). Insert the following sections **near the top**,
directly after the opening paragraph and tagline, and move protocol detail
below them. Draft content follows — use it verbatim or tighten, never
embellish.

### 4.1 "SWORN in one minute" (new, first section after the tagline)

```
1. Create an assertion — swear a statement.
                 ↓
2. Stake a bond — real GEN, custodied by the contract.
                 ↓
3. Anyone may challenge — by staking their own bond.
                 ↓
4. Only challenged assertions invoke AI consensus — exactly one round.
                 ↓
5. Deterministic settlement — loser slashed, integer math, no discretion.
                 ↓
6. Consumer contracts read read_truth() — and gate their own value on it.
```

One line under it: *Unchallenged assertions settle for free after the window —
zero LLM calls. Consensus is invoked only when someone has money on a
disagreement.*

### 4.2 "Architecture at a glance" (new; condensed layered diagram)

```
┌─────────────────────────────────────────────────────────────────┐
│ CONSUMERS        consumer_escrow.py, any Intelligent Contract   │
│                  reads read_truth() — never reads evidence      │
├─────────────────────────────────────────────────────────────────┤
│ VIEWS            read_truth · dispute_summary · get_assertion   │
│                  pure reads of settled state                    │
├─────────────────────────────────────────────────────────────────┤
│ DETERMINISTIC    swear · challenge · finalize_unchallenged ·    │
│ PROTOCOL CORE    claim_bond — state machine + integer math,     │
│                  no LLM, no network, no consensus               │
├─────────────────────────────────────────────────────────────────┤
│ CONDITIONAL      resolve() — only for CHALLENGED assertions:    │
│ CONSENSUS        one leader/validator round over pinned         │
│                  evidence; LLM only for WEB_EVENT; mechanical   │
│                  eth_call comparator for ONCHAIN_METRIC         │
├─────────────────────────────────────────────────────────────────┤
│ EVIDENCE         proxy/app.py — per-round determinism cache     │
│ TRANSPORT        (search + pinned-block eth_call); availability │
│                  layer, never assigns truth                     │
└─────────────────────────────────────────────────────────────────┘
```

With a two-sentence key: *Everything above the consensus layer is deterministic
and runs on every assertion. The consensus layer runs only when a bonded
challenge exists — the LLM never touches an uncontested claim, and settlement
math after the label is deterministic integer arithmetic.*

### 4.3 "Why consensus is conditional" (new, short)

Three bullets, drawn from verified behavior:

- **Economics**: an unchallenged claim costs zero LLM calls; a challenged one
  costs exactly one consensus round, paid for by the loser's bond.
- **Determinism**: everything that *can* be deterministic *is* — guards, bonds,
  windows, dedup, settlement math, views. AI cannot replace these because they
  must be bit-identical across validators and replayable; the LLM is confined
  to one judgment (`TRUE | FALSE | UNRESOLVABLE` on evidence) inside one
  agreement band.
- **Authority**: consensus is the *sole* authority for semantic judgment; no
  off-chain component (proxy, relayer, console) can assign or alter a label.

### 4.4 "Trust boundaries" (new, condensed; full version in ARCHITECTURE.md)

State plainly, because it is verifiable in code:

- **Trustless**: verdicts, bond custody, settlement math, owed amounts,
  `read_truth()` — all on-chain, all deterministic or consensus-settled.
- **Trusted for availability, not truth**: the evidence proxy. It guarantees
  every validator in a round sees identical evidence bytes; it cannot assign a
  label. For WEB_EVENT it *is* in the evidence supply chain (a compromised
  proxy could feed misleading search snippets to the judging LLM — the same
  trust class as any oracle's data source); mitigations: asserter-supplied
  sources are fetched independently, evidence is capped/sanitized, and the
  band degrades to UNRESOLVABLE on thin evidence. For ONCHAIN_METRIC the proxy
  only relays pinned-block `eth_call` bytes.
- **Trusted for delivery, not verdicts**: the payout relayer. Who is owed what
  is recorded trustlessly on-chain; only the cash movement is relayer-executed
  (runner limitation, documented in GENLAYER-FEEDBACK.md). A stalled relayer
  can delay payment, never change it.
- **Untrusted**: the console and its read cache — conveniences over public
  state with a "verify on chain" bypass built in.

### 4.5 Repository Navigation

Insert the table from §2 of this spec (trim the rows marked *(new)* until those
files exist).

### 4.6 Ordering note

Resulting README top-to-bottom order: title/tagline → SWORN in one minute →
Architecture at a glance → Why consensus is conditional → Trust boundaries →
(existing) How it settles → Not Intelligent Oracle → economics → reads at scale
→ finalization curve → status → quickstart → repository navigation (replaces
the bare repo map) → deploy target.

---

## 5. N2 — `docs/ARCHITECTURE.md`  *(NOW · new file)*

Full-depth version of §4 for reviewers who want the complete picture. Required
sections and content (draft the prose from the verified facts in §1; do not
introduce any claim not listed there):

1. **Executive overview** — SWORN is a bonded optimistic dispute layer:
   assertions stand as true by default under bond; only bonded disagreement
   triggers one AI consensus round; settlement is deterministic; other
   contracts compose on `read_truth()`.
2. **Design principles** — determinism by default; consensus only when
   economically necessary; static error classes so even failures finalize;
   evidence pinned per round; economics are the product (slashing both
   frivolous assertions and frivolous challenges); honest accounting of runner
   limitations rather than silent workarounds.
3. **Layered architecture diagram** — the diagram from §4.2, expanded with the
   off-chain column (proxy, relayer, console) and explicit trust labels per
   layer.
4. **Protocol walkthrough** — one lifecycle narrative, PENDING through both
   exits (unchallenged finalize; challenged resolve), including exact status
   strings and fee math (bps values from `params()`).
5. **Why consensus is conditional** — §4.3 at depth, including the
   ONCHAIN_METRIC nuance: it uses the same agreement machinery but a mechanical
   evaluator, so *AI* consensus is a strict subset of *validator* consensus.
6. **Trust boundaries** — §4.4 at depth, plus the trust-boundary diagram:

```
            TRUSTLESS (on-chain, deterministic or consensus-settled)
  ┌────────────────────────────────────────────────────────────────┐
  │  bonds & custody   status machine   challenge window           │
  │  settlement math   payout amounts   read_truth()               │
  │  consensus verdicts (label agreement across validators)        │
  └────────────────────────────────────────────────────────────────┘
        ▲ evidence bytes                      │ intents (who is owed)
        │ (identical per round)               ▼
  ┌───────────────────────────┐    ┌────────────────────────────┐
  │ EVIDENCE TRANSPORT        │    │ PAYOUT RELAYER             │
  │ proxy/app.py              │    │ scripts/relay_payouts.py   │
  │ trusted for availability  │    │ trusted for delivery only; │
  │ + consistency, NOT truth; │    │ cannot change amounts or   │
  │ cannot assign labels      │    │ verdicts                   │
  └───────────────────────────┘    └────────────────────────────┘
        ▲
  ┌───────────────────────────┐
  │ CONSOLE + READ CACHE      │   untrusted convenience; every read
  │ frontend/, /state/*       │   has a direct-RPC bypass +
  └───────────────────────────┘   "verify on chain"
```

7. **Component responsibilities** — one table: contract, proxy (three roles),
   relayer, console, client library, smokes/CI.
8. **Data flow** — end-to-end diagram:

```
 asserter                    challenger                 anyone
    │ swear(stmt,kind,…)+bond    │ challenge(id)+bond      │ resolve(id)
    ▼                            ▼                          ▼
 ┌──────────────────────────────────────────────────────────────────┐
 │ SWORN (contracts/sworn.py)                                       │
 │  PENDING ──window elapses──────────────► finalize_unchallenged   │
 │     │                                         │                  │
 │     └──bonded challenge──► CHALLENGED ──► resolve():             │
 │                              RESOLVING    ┌────────────────────┐ │
 │                                           │ leader/validators  │ │
 │   WEB_EVENT: evidence ◄─────────────────► │ one nondet round,  │ │
 │     sources + search (proxy, per-round)   │ identical-label    │ │
 │   ONCHAIN_METRIC: eth_call ◄────────────► │ agreement band     │ │
 │     (proxy, pinned block)                 └────────┬───────────┘ │
 │                                                    ▼             │
 │                    RESOLVED_TRUE / _FALSE / _UNRESOLVABLE        │
 │                    deterministic slash + fee math                │
 │                    payout intents; claim_bond()                  │
 └──────────────┬───────────────────────────────────┬───────────────┘
                │ read_truth(id)                     │ payout intent
                ▼                                    ▼
      consumer contracts                    relayer → signed L1 transfer
      (escrow release/refund)               (balance-delta proven)
```

9. **Contract interfaces** — the exact view shapes (`read_truth`,
   `dispute_summary`, `get_assertion`, `params`) and write signatures with
   error strings, copied from code.
10. **Consumer contracts** — `consumer_escrow.py` walkthrough + the
    `@gl.contract_interface` pattern from `docs/BUILD.md` (link, don't
    duplicate).

---

## 6. N3 — `docs/ROADMAP.md`  *(NOW · new file · content = SWORN v2, all future)*

Open with a scope banner: *Everything in this file is future work. None of it
is part of the v1 submission; the deployed v1 behavior is specified by
ARCHITECTURE.md. Items here must not be built against the v1 submission
branch.*

### 6.1 R1 — Mechanical Evidence Preparation Layer *(the centerpiece)*

**What it is.** A formalized, optional pre-processing stage between raw
evidence sources and the consensus round. In v1, mechanical evidence work
(HTML→text rendering, trimming to `<main>`, control-character stripping,
length caps, per-round caching) happens inline — partly inside the contract's
nondet leader function, partly in the proxy. v2 extracts this into an
explicitly *mechanical* layer with a published contract:

may: **normalize** (markup→text, whitespace, encodings) · **deduplicate**
(identical documents/snippets) · **order** (stable canonical sort) · **hash**
(per-document and per-bundle digests) · **chunk** (to evidence caps) ·
**package** (one canonical evidence bundle per `(assertion_id, round)`)

must never: **assign truth** · **assign confidence** · **replace consensus** ·
**become an oracle** · **make semantic judgments** (no summarization, no
relevance ranking beyond stable mechanical ordering, no filtering by meaning)

**The invariant (normative):** *Removing the preparation layer must never
change a protocol verdict.* It may only affect latency, bandwidth,
organization, and developer ergonomics — never trust, consensus outcome,
settlement, or correctness. Concretely testable: for any assertion, resolving
against the prepared bundle and resolving against raw fetched evidence must
yield the same label (the finalization-rate corpus becomes the regression
suite for this).

**Why this improves efficiency without changing trust assumptions.** The
judging step (LLM for WEB_EVENT, comparator for ONCHAIN_METRIC) stays the sole
authority; validators still agree on labels, not on the preparation. What
changes: smaller nondet payloads (evidence caps spent on content, not markup),
no duplicate fetching across validators, and — new — *auditability*: bundle
digests let anyone verify after the fact that preparation was byte-mechanical.
The trust position of the layer is identical to v1's proxy: availability and
consistency, never truth.

**Why excluded from v1:** it moves code across the contract/proxy boundary,
which is protocol-adjacent surface; the submission freezes that surface. v1
already achieves the *determinism* half (per-round pinned evidence); v2 adds
the *formalized mechanical contract* and digests.

### 6.2 R2 — Receipt indexing *(future)*

Truth Receipts (§7) are deterministic derivations of finalized state, so any
indexer can pre-generate them keyed by assertion id and serve them without
touching trust (same argument as the read cache: reconstructable and
verifiable from chain). Explicitly future: v1 ships receipts generated
client-side on demand; no new service for the submission.

### 6.3 R3 — Protocol-surface conveniences *(future; all would touch frozen surface)*

- **Events** for swear/challenge/resolve/claim — removes the console's derived
  activity feed. Excluded: contract change.
- **`effective_min_bond(addr)` view** — removes the client-side buffer
  heuristic. Excluded: contract change.
- **Native payout delivery** — retire the relayer if/when the runner's
  `emit_transfer` is fixed upstream; the settlement-intent design was chosen
  so this swap changes delivery, not accounting. Excluded: runner-dependent.
- **Historical validator-vote reachability** — needs an indexer or events.

### 6.4 v1 vs v2 diagram

```
            SWORN v1 (this submission)          SWORN v2 (roadmap)
            ──────────────────────────          ─────────────────────────────
evidence    fetch+render+trim inline in         Mechanical Evidence Preparation
            leader fn; proxy caches per         Layer: normalize/dedupe/order/
            round (determinism achieved,        hash/chunk/package; digest-
            mechanics implicit)                 audited; REMOVABLE BY INVARIANT
                    │                                   │
consensus   one nondet round, identical-        UNCHANGED — still the sole
            label band; LLM only for            semantic authority; judges the
            WEB_EVENT                           same content, prepared or raw
                    │                                   │
settlement  deterministic integer math;         accounting UNCHANGED; delivery
            intents + off-chain relayer         native when runner allows
                    │                                   │
receipts    client-derived on demand            optionally pre-indexed (R2)
```

---

## 7. N4 — Truth Receipt  *(NOW · targets: `frontend/SWORN Console.dc.html`, `frontend/sworn-client.js`)*

**Definition (normative).** The Truth Receipt is a presentation-layer artifact
derived deterministically from finalized on-chain state. It is generated only
after settlement (`status` starts with `RESOLVED_`). It introduces no new
protocol state, no new trust assumptions, and is never consumed by contracts
or consensus. Contracts consume `read_truth()`; the receipt *carries the exact
call that reproduces itself*.

### 7.1 Purpose

Make a finalized assertion referenceable, shareable, verifiable, and
consumable: one canonical card/JSON object answering "what was claimed, what
was decided, what moved, and how do I check it myself."

### 7.2 Data fields (all derivable today — no new reads needed)

From `get_assertion(id)`: `id`, `statement`, `kind`, `status`, `label`,
`reason` (the on-chain resolution reason string), `created_ts`, `resolved_ts`,
`asserter`, `challenger`, `bond`, `challenger_bond`, `payout_claimed`.
From `dispute_summary(id)`: `winner`, `loser`, `slashed_amount`,
`protocol_fee`. From `read_truth(id)`: the exact consumer-facing shape,
embedded verbatim. From config: `contract` (pinned address), `chain_id`
(4221), `explorer` URL. Receipt envelope: `schema: "sworn-receipt/1"`,
`fetched_at`, `source` (`"proxy"` | `"direct"`), and `verify` — the
reproduction instructions:

```json
{
  "schema": "sworn-receipt/1",
  "contract": "0x74Cd8e753E970D2D70Bfca46068e10CEEb6d9B99",
  "chain_id": 4221,
  "assertion": { "id": "0x…", "statement": "…", "kind": "WEB_EVENT",
                 "status": "RESOLVED_TRUE", "label": "TRUE", "reason": "…",
                 "created_ts": 0, "resolved_ts": 0 },
  "economics": { "asserter": "0x…", "challenger": "0x…", "bond": "wei",
                 "challenger_bond": "wei", "winner": "0x…", "loser": "0x…",
                 "slashed_amount": "wei", "protocol_fee": "wei",
                 "payout_claimed": false },
  "read_truth": { "found": true, "status": "RESOLVED_TRUE", "label": "TRUE",
                  "resolved": true, "true": true },
  "verify": { "method": "read_truth", "args": ["0x…"],
              "transport": "gen_call to https://rpc-bradbury.genlayer.com" },
  "fetched_at": 0, "source": "direct"
}
```

Implementation: a pure function `buildReceipt(assertion, summary, truth,
config)` in `sworn-client.js` (data assembly only — no transport changes), so
the smokes can assert its shape headlessly.

### 7.3 Information architecture & component hierarchy

```
ReceiptCard
├── Header      SWORN mark · "Truth Receipt" · TruthStatus chip (label)
├── Statement   serif, quoted — the claim as sworn
├── Verdict     status + resolved date + reason (single line, ellipsized)
├── Economics   winner / loser / slashed / protocol fee (mono rows)
├── Identity    assertion id · contract · chain — mono, truncated middle
├── VerifyBlock the exact read_truth() call (existing ReadTruthBlock component)
└── Actions     [Copy JSON] [Copy Markdown] [Copy link] [Verify on chain] [Explorer]
```

Reuse existing DS components (`TruthStatus`, `ReadTruthBlock`, `Button`,
`EconomicSettlement` styling idioms). No new design language.

### 7.4 UI placement & user flow

- **Assertion detail page**: for settled assertions only, a "Truth Receipt"
  section renders below the settlement panel (desktop rail order) and — per
  the existing responsive ordering rule — directly after the mobile-leading
  settlement block ≤1024px. Unsettled assertions show nothing (receipts exist
  only post-settlement; enforced by the same `detail.settled` binding already
  gating the settlement panel).
- **read_truth() explorer**: when a queried assertion is resolved, an "Open
  receipt" affordance jumps to the detail receipt.
- **User flow**: settle → open assertion → receipt is present → copy/share/
  verify. **Developer flow**: copy JSON → embed in app/test fixtures; copy the
  `verify` block → reproduce against the RPC; contracts ignore receipts and
  call `read_truth()` (the receipt shows exactly how).

### 7.5 Shareability & clipboard

- **Copy JSON** — the §7.2 object, pretty-printed.
- **Copy Markdown** — compact human block (statement, label, ids, explorer
  link) for issues/chats.
- **Copy link** — permalink `<console>/#receipt=<assertion_id>`: on boot, the
  console parses the hash and deep-links to the detail route for that id
  (presentation-only routing; falls back to the assertions list if the id is
  unknown or unsettled).
- Copy actions use the existing toast for confirmation; buttons meet the 44px
  mobile target rule.

### 7.6 Explorer integration

"Explorer" action links to the pinned contract on
`explorer-bradbury.genlayer.com` (existing `explorerContract()` helper). No
per-assertion explorer page exists on Bradbury; do not fabricate one — link
the contract and carry the assertion id in the receipt.

### 7.7 Mobile behavior

Full-width card; actions wrap into a 2-column grid ≤480px; identity strings
middle-truncated; the card obeys the existing stacked ordering (after
settlement, before timeline).

### 7.8 Verification path

"Verify on chain" reuses the existing `verifyOnChain(id)` (direct `gen_call`,
bypasses every cache) and stamps the receipt UI "matches chain ✓" / diff —
same affordance semantics as the detail page today.

### 7.9 Truth Receipt lifecycle

```
 PENDING/CHALLENGED/RESOLVING ── no receipt exists (by definition)
            │ settlement (finalize_unchallenged or resolve)
            ▼
 RESOLVED_* on chain ──► console reads {get_assertion, dispute_summary,
            │            read_truth} ──► buildReceipt() ──► ReceiptCard
            │                               │
            │                               ├─ Copy JSON / Markdown / link
            │                               ├─ Verify on chain (direct RPC)
            │                               └─ downstream apps embed JSON
            ▼
 contracts keep calling read_truth() directly — receipts are never
 an input to any contract or to consensus
```

### 7.10 Future indexing note *(document in ROADMAP only — R2)*

The schema is versioned (`sworn-receipt/1`) precisely so a future indexer can
serve pre-built receipts that are byte-comparable with client-built ones.

---

## 8. Architectural invariants (all recommendations preserve these)

1. Deterministic protocol behavior remains deterministic — N1–N4 touch no
   contract path.
2. AI consensus is invoked only when economically necessary — unchanged;
   documentation now states it prominently.
3. Consensus remains the sole authority for semantic judgment — the receipt
   reports verdicts, never produces them; the v2 preparation layer is
   documentation-only and constrained by the removability invariant.
4. Mechanical transformations never influence protocol correctness — v1: the
   proxy cannot assign labels; v2 (documented): normative invariant in §6.1.
5. Implemented (v1) vs future (v2) are never mixed — separate files
   (`ARCHITECTURE.md` vs `ROADMAP.md`), separate categories in this spec, and
   ROADMAP.md opens with a scope banner.

## 9. Reviewer success criteria (self-test for the finished docs)

A reviewer reading README → ARCHITECTURE.md for five minutes must be able to
answer: what problem SWORN solves (§4.1); when consensus is invoked (§4.1
step 4, §4.3); what remains deterministic (§4.2 layers 2–3); why AI can't
replace deterministic logic (§4.3); what `read_truth()` returns (§5.9 /
§7.2); what a Truth Receipt is (§7 definition); what's planned for v2 (§6);
which parts exist today (§0 + §1 + the v1/v2 diagram).

## 10. Implementation plan (ordered; for the separate implementation pass)

1. **Re-verify audit** — confirm §1 facts still match code (grep the view
   shapes, status strings, `_KINDS`; confirm file names).
2. **N2** `docs/ARCHITECTURE.md` — write it first; it is the source the README
   condenses. Gate: every claim traceable to §1.
3. **N1** `README.md` revision per §4.6 ordering. Gate: reads top-to-bottom in
   under five minutes; no protocol claims beyond §1.
4. **N3** `docs/ROADMAP.md` per §6. Gate: scope banner present; no v1 claims.
5. **N4** Truth Receipt — `buildReceipt()` in `sworn-client.js`; ReceiptCard +
   bindings + `#receipt=` deep link in `SWORN Console.dc.html`. Gate: all four
   smokes green; a new headless check asserts `buildReceipt()` output matches
   the §7.2 schema for a live settled assertion; renderVals for the detail
   route stays clean on empty + live state.
6. **Cross-link + commit** — README ↔ ARCHITECTURE ↔ ROADMAP links; update
   `docs/FRONTEND.md` with a one-paragraph receipt record; run
   `node frontend/smoke_syntax.mjs && node frontend/smoke_encode.mjs &&
   node frontend/smoke_render.mjs && node frontend/smoke_read.mjs`.

## 11. File-level change list

| File | Action | Contents |
|---|---|---|
| `README.md` | modify | §4 sections inserted; repo map → Repository Navigation |
| `docs/ARCHITECTURE.md` | create | §5 (full architecture, 3 diagrams) |
| `docs/ROADMAP.md` | create | §6 (v2: preparation layer, indexing, conveniences; v1/v2 diagram) |
| `frontend/sworn-client.js` | modify | `buildReceipt()` pure helper only |
| `frontend/SWORN Console.dc.html` | modify | ReceiptCard section (detail route, settled-gated), explorer-route affordance, copy actions, `#receipt=` boot handling |
| `docs/FRONTEND.md` | modify | one-paragraph Truth Receipt record |
| `contracts/*`, `proxy/app.py`, `scripts/*`, `tests/*` | **untouched** | frozen for submission |
