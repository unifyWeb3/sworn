# FINALIZATION_RATE

Measured live against a deployed `sworn` on Bradbury (Phase 2, Task 4), across all 15
items in `tests/direct/conftest.py::GRADED_CORPUS`. Every assertion id below was computed
deterministically from the contract's own keccak preimage scheme and cross-checked
against `params().count` actually incrementing before being trusted — see
`scripts/finrate.py`'s module docstring and `docs/GENLAYER-FEEDBACK.md` for why a bare
`ACCEPTED` tx status is not sufficient proof of persistence on this testnet.

## Eventual outcome (every item resolved and independently verified)

| tier | n | finalization rate | agreement with expected |
|---|---|---|---|
| decisive | 8 | 1.00 | 1.00 |
| medium | 3 | 1.00 | 1.00 |
| ambiguous | 4 | 1.00 | 1.00 |

**Every one of the 15 items finalized to the correct label** — TRUE and FALSE decisive
claims were correctly distinguished (not just "always TRUE"), medium claims requiring a
read past the lead paragraph resolved correctly, and every subjective/predictive
ambiguous claim ("Python is the best programming language.", "The Eiffel Tower is
beautiful.", "Bitcoin is a good investment.", "Ethereum will eventually replace
traditional banking.") correctly landed on `UNRESOLVABLE` rather than being forced to a
side. This is the headline correctness signal: the bright-line rule plus the Phase 2
evidence pipeline (legible text-rendered/stripped sources + the independent search
proxy) hold up against a real graded-difficulty corpus, not just the two or three
items used for the live gates.

## First-pass reliability (the honest caveat)

That 100% is the *eventual*, verified outcome — it required several retries. Getting
there surfaced (and fixed) two real bugs and confirmed several Bradbury-testnet
reliability quirks, all logged in detail in `docs/GENLAYER-FEEDBACK.md`:

- **Grief-strike bond growth**: every prior live test self-challenged (same account as
  asserter and challenger), so each `TRUE`/`FALSE`/`UNRESOLVABLE` resolution bumped a
  strike count that raises `_effective_min_bond`. Two early measurement runs used a
  fixed bond that fell below this rising minimum partway through, causing every
  subsequent `swear()` to silently revert.
- **`ACCEPTED` is not proof of persistence under load**: a rapid-fire, unpaced run
  showed several items "succeed" (clean polls, a `RESOLVED_TRUE` read immediately
  after) for assertions that were later provably absent on-chain. Fixed by computing
  each assertion's id deterministically and verifying `params().count` actually grew,
  rather than trusting a `list_assertions()[-1]` read or a bare `ACCEPTED` status.
  Once that verification was in place, every remaining "success" was a real, durable
  on-chain result.
- **Transient infra**: a handful of individual transactions hit `LEADER_TIMEOUT`,
  SSL connection drops, or DNS resolution failures (client-side network flakiness, not
  contract behavior) and needed one retry each. A few of those retries landed on an
  asserter address that had *already* swept past `swear()` before the connection
  dropped, leaving an orphaned `PENDING` assertion blocking the dedup guard on
  re-swearing the same statement — recovered by challenging/resolving the existing
  orphan directly instead of re-swearing.
- **`claim_bond()` did not return locked GEN during this measurement.** The diagnosis
  recorded here originally — that `_pay()`'s `chain.Account(...).emit_transfer(...)`
  reverted — was **wrong on both counts**, and is retracted. `chain.Account` does not
  exist in the SDK generation this runner pins, and `emit_transfer` is not broken. The
  real causes were established later and are documented in
  [`GENLAYER-FEEDBACK.md`](GENLAYER-FEEDBACK.md) "Phase 6": the SDK default
  `on='finalized'` defers delivery until finalization, and contract→EOA transfers do not
  pay at all on this runner. Settlement has since been reworked around that
  (per-recipient claims, capability-routed delivery); see
  [`CONSENSUS_DESIGN.md`](CONSENSUS_DESIGN.md) and [`LIVE-PROOF.md`](LIVE-PROOF.md).
  Bonds spent during *this* measurement run remain unreclaimed — it predates the rework.

None of these were evidence-pipeline or prompt-correctness issues — once a transaction
durably landed, the label was always right. The lesson for any future bulk live-network
script against this testnet: pace transactions, use a bond well above any plausible
strike multiplier, and never trust a single `ACCEPTED` read as the final word.

## Raw results

- [decisive] `Ethereum's transition to proof-of-stake, known as the Merge, completed on 15 September 2022.` -> label=TRUE expected=TRUE aid=0x31bc771431ae895c1c9f8ac3046fb6fd6ed820626e3ada0fe5e820443a54a27f
- [decisive] `The Eiffel Tower is located in Paris, France.` -> label=TRUE expected=TRUE aid=0x7d7cb47f6027efd2c5480519722552061e23a5d71b811cb62bebd037168050d0
- [decisive] `Mount Everest is located in the Himalayas on the border of Nepal and China.` -> label=TRUE expected=TRUE aid=0x19b6f5856fbee6db281474bb2b2bd3ad621a8ad5d59a557dc14493a638bbe1ad
- [decisive] `Python the programming language is named after the comedy group Monty Python.` -> label=TRUE expected=TRUE aid=0xd21909b70270f0c773d79b0df164fa7bd3c7132a74002c3d4d08a9aeae394b65
- [decisive] `The 2030 FIFA World Cup final has already been played as of mid-2026.` -> label=FALSE expected=FALSE aid=0xa8f4b446f168a729eb547fa1e6545786e572cff4439612ff70bdf9324a76553f
- [decisive] `The Eiffel Tower is located in London, United Kingdom.` -> label=FALSE expected=FALSE aid=0xb382110f1b7ad2115c1300d1c09cc373102e80b5ad810cfe1a6405d41872fb28
- [decisive] `Mount Everest is the tallest mountain in Africa.` -> label=FALSE expected=FALSE aid=0x872a62b243470d41b10eef99f7954fc0d56d24b75cac5dca687c51f9625a12a8
- [decisive] `Bitcoin was created after Ethereum launched.` -> label=FALSE expected=FALSE aid=0xb2a5fee61622b9532cec74eba79ec3070f01de25f7e69afe072b90996433f15d
- [medium] `Ethereum has experienced at least one major security incident in its history.` -> label=TRUE expected=TRUE aid=0xa3ca46d30726c74840a74ad77ac755e5425cc291136795769638867678f7f5e1
- [medium] `The Great Wall of China is visible from space with the naked eye.` -> label=FALSE expected=FALSE aid=0xce61d8a09f31aac32a9d26822da4b02bba97f34d8748c4cd5a8015a42c917b17
- [medium] `The Eiffel Tower was the tallest man-made structure in the world when it was completed.` -> label=TRUE expected=TRUE aid=0x22ee687a5a858591c1d2ff503e673f6937dd4ac8390d926c7213c76558d01e0c
- [ambiguous] `Python is the best programming language.` -> label=UNRESOLVABLE expected=UNRESOLVABLE aid=0xb8560ce3abcec8ef2e8a9a9b08c11430f33a27cc9657f5a949a44c8bd85810ec
- [ambiguous] `The Eiffel Tower is beautiful.` -> label=UNRESOLVABLE expected=UNRESOLVABLE aid=0xe9c2731cc4547494e1b150d4492be7aff841d203cf7bb3ba381b93d68befc650
- [ambiguous] `Ethereum will eventually replace traditional banking.` -> label=UNRESOLVABLE expected=UNRESOLVABLE aid=0x7fcf9d0c2614acc6d5c4959862b40166e2ed4b2bccd4abd9d49324706d6782fa
- [ambiguous] `Bitcoin is a good investment.` -> label=UNRESOLVABLE expected=UNRESOLVABLE aid=0x25b0d42c4339d8a7c0fd0af45fb969e3299a6347893094342093d8427d8b1823
