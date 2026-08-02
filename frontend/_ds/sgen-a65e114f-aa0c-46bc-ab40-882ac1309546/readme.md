# SWORN — Design System

> A sworn statement is true until consensus says otherwise.

SWORN is **the bondedmeasurements. dispute layer for GenLayer** — protocol infrastructure that lets Intelligent Contracts settle contested real-world claims with economic skin in the game. This design system exists to make that protocol *perceptible*: every token, component, and screen should read as calm, precise, deterministic, and institutionally trustworthy.

This is a design system authored for the design-system compiler in this workspace. Link [`styles.css`](./styles.css) to inherit all tokens and fonts.

---

## 1. Product context

SWORN is a smart-contract protocol (an "Intelligent Contract") deployed on **GenLayer** (Bradbury testnet, chain 4221). The lifecycle it encodes is the spine of the whole visual language:

```
swear (bond) → optimistic window → bonded challenge → consensus on a label → slash the loser → read_truth()
```

- **swear** — any contract posts a statement under a custodied **bond** of native GEN.
- **optimistic window** — the statement stands as `TRUE` for free (zero LLM cost) unless challenged within a time window.
- **bonded challenge** — a challenger puts their *own* money at risk to dispute it.
- **consensus** — only *then* do validators run one round and converge on a **label**: `TRUE` · `FALSE` · `UNRESOLVABLE`.
- **slash** — the loser's bond is slashed; the protocol keeps a fee; the winner is paid.
- **read_truth()** — other contracts read the settled fact to gate escrow, mints, payouts.

What makes SWORN distinct (and what the design must honor):

- **Adjudication, not resolution.** It is *not* an oracle answering questions you write; it adjudicates stake-backed *disagreements*. Consensus only runs when money is at risk.
- **The economics are the product.** Who is slashed, what the protocol keeps, who is paid — these are first-class, not footnotes. Numbers are load-bearing; show them with authority.
- **Deterministic & measured.** Claims of finalization/agreement are *measured live*, not asserted. The tone is evidence-first and honestly caveated.

### Source material

The system was derived entirely from **`uploads/sworn.txt`** (the SWORN protocol README). No brand codebase, Figma file, or font binaries were provided. Key referenced-but-not-supplied artifacts (stored here in case the reader has access):

- Protocol contracts: `contracts/sworn.py`, `contracts/consumer_escrow.py`, `contracts/gatezero.py`
- Docs: `docs/CONSENSUS_DESIGN.md`, `docs/FINALIZATION_RATE.md`, `docs/BUILD.md`, `docs/GENLAYER-FEEDBACK.md`
- Pinned SWORN contract: `0x74Cd8e753E970D2D70Bfca46068e10CEEb6d9B99` (explorer-bradbury.genlayer.com)
- Runner: `py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6`

> ⚠️ **Fonts are substitutions.** No brand fonts were supplied. See §5 and `tokens/fonts.css`. Replace with licensed binaries when available.

---

## 2. Content fundamentals — how SWORN writes

The source copy is **declarative, technically precise, and quietly confident.** It never oversells; it states facts and immediately backs them with mechanism or infrastructure—closermeasurement.

**Voice & tone**

- **Authoritative but honest.** Claims are hedged with real caveats: results are *"measured, not asserted, and honestly framed."* The famous 100% figure is immediately qualified as *"the eventual, independently-verified outcome, not a clean one-shot."* Never launder a claim — earn it.
- **Mechanism-first.** Sentences explain *how* a thing settles, not how it feels. Prefer verbs of the protocol: *swear, bond, challenge, converge, slash, settle, read.*
- **Economically literal.** Real numbers, with units, to full precision: *"winner +0.039000 GEN, loser −0.039003 GEN (the 3-wei difference is the relay tx's own gas)."* Precision *is* the credibility.

**Casing & mechanics**

- **Protocol identifiers stay in `mono` and keep their code casing:** `read_truth()`, `swear`, `claim_bond()`, `dispute_summary(assertion_id)`, `UNRESOLVABLE`.
- **Truth labels are UPPERCASE**: `TRUE`, `FALSE`, `UNRESOLVABLE`, `RELEASED`, `REFUNDED`.
- Sentence case for everything else — headings included. No Title Case marketing headers.
- The em-dash is the house punctuation for the confident aside — *"—an off-chain server doing this is the captured-oracle problem SWORN exists to kill."*

**Person & address**

- Writes about the **protocol and its actors** in the third person (the contract, the challenger, validators, the loser). Not "you"-heavy marketing. When addressing a builder in docs, a direct imperative is fine ("run first", "fill in the results").

**The signature line**

- SWORN has a maxim, set in the editorial serif, often italic: *"A sworn statement is true until consensus says otherwise."* Use it as the brand's pull-quote.

**Vibe**

- Institutional infrastructure with a cryptographer's rigor. Think a legal instrument crossed with a measurement report. **No emoji.** No exclamation marks. No hype adjectives ("blazing", "revolutionary"). Confidence comes from precision and restraint.

**Examples to emulate**

- ✅ "Nothing settles on the asserter's word alone."
- ✅ "An unchallenged claim costs zero LLM calls; a challenged one costs exactly one consensus round, paid for by the loser's bond."
- ✅ "Proven by balance-delta, not just an `ACCEPTED` poll."
- ❌ "SWORN revolutionizes on-chain truth! 🚀"
- ❌ "The Best Way To Resolve Disputes On-Chain."

---

## 3. Visual foundations

The look is **warm, restrained, editorial infrastructure** — closer to a well-set technical document or a measurement dashboard than a crypto app. Reference points: Zama, Linear, Anthropic, Stripe, Vercel — but original to SWORN.

**Color** — A single warm neutral spine (espresso `#3C332E` → bone `#E0DBCF`) carries almost everything: warm off-white canvas (`--surface-base #F6F3EC`), near-white cards, espresso text. Color is *rationed* and *semantic*: the protocol truth-states own the accent palette — **pine** = `TRUE`/settled/won, **brick** = `FALSE`/slashed/lost, **ochre** = challenge-window/at-risk, **slate** = pending/informational, **bronze** = bonds/economics. The brand accent is a muted **clay** (`#A5623F`) used sparingly for links and emphasis. Nothing is neon; every hue is desaturated toward warmth. See `tokens/colors.css`.

**Typography** — Three families, each with a job (§5). Serif (**Newsreader**) for display and the editorial maxim; grotesque sans (**Hanken Grotesk**) for all UI and body; **IBM Plex Mono** for every protocol value, hash, ID, label, and truth-state. Mono is not decoration — it signals "this is a real on-chain value." Uppercase mono/sans with wide tracking (`--tracking-label`) for eyebrows and labels.

**Spacing & layout** — Strict 8-point rhythm with 2/4px half-steps for dense readouts. Generous whitespace; editorial, asymmetric composition over dense grids. Content maxes out around 1280px marketing / 1024px app. Vertical rhythm between sections is large (`--gap-section 64px`).

**Backgrounds** — Flat warm surfaces. **No photographic hero images, no mesh gradients, no glassmorphism.** Depth comes from a two-surface stack (canvas → card) plus a hairline border, not from blur. The one permitted texture is a faint hairline **grid/rule** motif (like graph paper or a ledger) used *very* sparingly behind protocol diagrams. Dark sections use warm espresso (`--surface-inverse`), never true black.

**Borders, cards & elevation** — Cards are the workhorse: `--surface-card`, a **1px warm border** (`--border-default`), radius `--radius-md`/`--radius-lg`, and a *soft, low, warm-tinted* shadow (`--shadow-sm`/`--shadow-md`) — shadow color is translucent espresso, never black. Many cards use **border only, no shadow** (Linear/Stripe-flat). A crisp look pairs a hairline ring with a small shadow (`--ring-hairline`). Sunken protocol readouts use `--shadow-inset`.

**Corner radii** — Small and consistent: 5px inputs/tags, 8px buttons/cards, 12px panels/dialogs. Pills (`--radius-full`) only for status badges, switches, avatars. Nothing is heavily rounded.

**Motion** — Short, precise, deterministic. Durations 140–360ms; standard ease `cubic-bezier(0.2,0,0,1)`. Allowed: fade, subtle blur-in, small scale (0.98→1), short translate (≤8px), progressive reveal. **No spring, no bounce, no parallax, no infinite decorative loops.** Motion clarifies state change (a claim settling, a bond slashing); it never performs. Everything respects `prefers-reduced-motion`.

**Hover / press states** — Hover: a step darker on fills (`--action-*-hover`), or a warm tint fill (`--surface-hover`) on ghost/rows; links darken. Press/active: one further step darker (`--action-*-active`); an optional 1px settle or `scale(0.99)` — never a big squish. Focus: a 2px `--focus-ring` (slate) with a 2px offset, always visible for keyboard users.

**Transparency & blur** — Reserved for overlays: modal scrims (espresso at low alpha) and the sticky nav backdrop (`--backdrop`, `saturate + blur(16px)`). Not used as decoration on content.

**Imagery vibe** — If imagery appears at all it is diagrammatic: warm monochrome protocol topologies, node/edge validator networks, ledger-like tables. Warm, low-contrast, no cool blue crypto glows, no 3D chrome.

---

## 4. Iconography

**System:** **[Lucide](https://lucide.dev)** — loaded from CDN (no brand icon set was supplied; this is a flagged substitution). Lucide's even **1.5px stroke**, rounded-square 24px grid, and architectural, geometric line style match SWORN's precision. Set stroke via `--icon-stroke`.

**Rules**

- Line icons only — outline, never filled, never duotone. Stroke `1.5`, `stroke-linecap:round`.
- Size on the `--icon-*` ramp (14/16/**20**/24/32); 20px is the default UI size. Align to the pixel grid; don't scale to arbitrary sizes.
- Icons are functional wayfinding, not decoration. One icon per action; never stack them for flair.
- **No emoji, ever.** No unicode-symbol icons. Truth-state cues use *color + label*, optionally a small Lucide glyph (`check`, `x`, `minus`, `clock`, `gavel`, `shield`), never an emoji.
- Suggested protocol glyphs: `gavel`/`scale` (adjudication), `shield-check` (bond), `clock` (challenge window), `check`/`x`/`minus` (TRUE/FALSE/UNRESOLVABLE), `git-branch` (lifecycle), `coins` (settlement), `file-check` (evidence), `network` (validators).

CDN: `<script src="https://unpkg.com/lucide@latest"></script>` then `lucide.createIcons()`, or use `<i data-lucide="gavel"></i>`.

**Logo / brand mark:** The SWORN mark (`assets/sworn-mark.png` bone for dark surfaces, `assets/sworn-mark-ink.png` espresso for light surfaces, `assets/sworn-mark-clay.png` accent) fuses the **scales of justice** (adjudication), a central **S**, and a **hexagonal protocol topology** — encoding exactly what SWORN is. Pair it with the **SWORN** wordmark set in the serif (editorial) or sans (UI). Give the mark generous clear space and never recolor it outside the three provided variants.

---

## 5. Typography detail

| Role | Family | Token | Weight | Notes |
| --- | --- | --- | --- | --- |
| Display | Newsreader (serif) | `--text-display` 72px | 400 | Hero statements; the maxim (often italic) |
| H1 | Newsreader (serif) | `--text-h1` 48px | 400 | Editorial page titles |
| H2–H4 | Hanken Grotesk | 36/28/22px | 600 | Section & component headings |
| H5–H6 | Hanken Grotesk | 18/16px | 600 | Card titles, dense headings |
| Body Lg / Body / Sm | Hanken Grotesk | 18/16/14px | 400 | Prose & UI text |
| Caption | Hanken Grotesk | 13px | 400 | Secondary metadata |
| Label / eyebrow | Hanken Grotesk | 12px | 600 | UPPERCASE, `--tracking-label` |
| Mono | IBM Plex Mono | 14/13/11px | 400–500 | Hashes, IDs, values, truth labels, code |

Line-height, tracking, and responsive steps are tokenized in `tokens/typography.css` (ready-made `.t-*` role classes included).

---

## 6. Accessibility

- Color pairings meet WCAG AA: `--text-primary`/`--surface-base` ≈ 10:1; secondary/muted stay ≥ 4.5:1 on their intended surfaces. Truth-state meaning is **never color-only** — always a label (`TRUE`) and/or glyph accompanies the hue.
- Focus is always visible (`--focus-shadow`), 2px ring + 2px offset, on every interactive element.
- Full keyboard operability is assumed in components (roving focus in tabs/menus, `Esc` to close dialogs, etc.).
- `prefers-reduced-motion` is honored globally in `tokens/effects.css`.
- Type scales down responsively (`tokens/typography.css`) without dropping below 12px in UI.

---

## 7. Index / manifest

**Root**

- [`styles.css`](./styles.css) — global entry (import manifest only)
- [`readme.md`](./readme.md) — this guide
- [`SKILL.md`](./SKILL.md) — portable Agent-Skill wrapper
- `assets/` — logo placeholder, brand imagery

**Tokens** (`tokens/`)

- `fonts.css` · `colors.css` · `typography.css` · `spacing.css` · `effects.css` · `base.css`

**Foundation specimen cards** (`guidelines/`) — Colors, Type, Spacing, Effects, Brand groups.

**Components** (`components/`) — reusable primitives (buttons, forms, data display, feedback, navigation).

Full component index (namespace `window.SGen_a65e11`):

- **Buttons** (`components/buttons/`): `Button`, `IconButton`
- **Forms** (`components/forms/`): `Input`, `Textarea`, `Select`, `Checkbox`, `Radio`, `RadioGroup`, `Switch`, `Slider`
- **Data display** (`components/data-display/`): `Card`, `Badge`, `Tag`, `Stat`, `Table`, `Tooltip`, `Avatar`, `AvatarGroup`, `EmptyState`, `Accordion`
- **Feedback** (`components/feedback/`): `Alert`, `Toast`, `Toaster`, `ProgressBar`, `Spinner`, `Skeleton`, `Dialog`
- **Navigation** (`components/navigation/`): `Tabs`, `Breadcrumbs`, `Navbar`, `Sidebar`
- **Protocol** (`components/protocol/`): `TruthStatus`, `ResolutionBadge`, `AssertionCard`, `ConsensusTimeline`, `BondStatus`, `ChallengeWindow`, `ValidatorActivity`, `EconomicSettlement`, `EvidenceViewer`, `ReadTruthBlock`

**Protocol components** (`components/protocol/`) — signature SWORN pieces: Assertion Card, Consensus Timeline, Truth Status, Bond Status, Challenge Window, Resolution Badge, Validator Activity, Economic Settlement Summary, `read_truth()` block, and more.

**UI kit** (`ui_kits/console/`) — the SWORN Protocol Console: a working click-through of the adjudication dashboard.

**Slides** (`slides/`) — sample deck using the SWORN visual language.

*Namespace for `@dsCard` HTML: `window.SGen_a65e11`.*
