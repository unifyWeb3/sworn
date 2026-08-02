# Intelligent Contract source size has an undocumented ~50 KiB deploy ceiling, surfaced as an opaque `BlockPubdataLimitReached`

**Summary:** A Python Intelligent Contract larger than roughly 50 KiB of source cannot be deployed to Bradbury. The failure is deterministic, and the error a developer sees — `eth_estimateGas failed: invalid transaction: BlockPubdataLimitReached` — gives no indication that contract size is the cause. Because Intelligent Contracts are deployed as **source**, this is a first-class constraint on the platform's primary authoring path, and it is not documented anywhere.

**Network:** Bradbury (chain 4221)
**Client:** `genlayer-py` 0.18.0
**Runner:** `py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6`

## Reproduction

Three deploys of a trivial contract padded with a comment block to an exact size — so
content, imports and storage layout are constant and only the payload length varies:

| source size | result |
|---|---|
| 48 KiB (49 152 B) | **deploys** — tx [`0x010a4d4e…20f98f18`](https://explorer-bradbury.genlayer.com/tx/0x010a4d4e47604ee064ea3bcbc5e20e759edc400dce1b2f87675af58c20f98f18) |
| 56 KiB (57 344 B) | `BlockPubdataLimitReached` — **5 attempts, 5 failures** |
| 64 KiB (65 536 B) | `BlockPubdataLimitReached` — **5 attempts, 5 failures** |

The two failure modes are clearly distinguishable, which is what rules out congestion as
the explanation: the 48 KiB deploy hit transient
`pipeline backpressure (l1_sender_commit)` on its first four attempts and then
succeeded, whereas 56 KiB and 64 KiB returned `BlockPubdataLimitReached` on **every**
attempt and never succeeded.

We first hit this with a real contract, not a synthetic one: a working contract grew
from 38 KiB to 55.6 KiB during a feature change and became undeployable — 19 consecutive
rejections over about ten minutes. Compressing comments and docstrings to 51.5 KiB, with
no behavioural change whatsoever, deployed on the first attempt.

## Expected

One of:

- the deploy is rejected with an error that names the cause (something like
  "contract source exceeds maximum deployable size"), or
- the effective maximum source size is documented alongside the runner/deploy docs, or
- the source is compressed on the way to the L1 so the ceiling is far from
  human-authored contract sizes.

## Actual

`eth_estimateGas` fails with `invalid transaction: BlockPubdataLimitReached`. The error
names a *block-level* pubdata budget, which reads like a transient network condition —
the natural response is to retry, which never succeeds. Nothing points at the contract
source, and nothing in the GenLayer docs mentions a size ceiling. We searched the
published docs for any statement of a maximum contract/source size and found none.

## Why this is worth fixing even though the limit is inherited

`BlockPubdataLimitReached` does not appear anywhere in the GenVM executor source — it
comes from the underlying L1 sequencer, so the *limit itself* is environmental rather
than something GenVM chose. The developer-experience gap is GenLayer's, though, and it
is sharper here than on a typical EVM chain for a specific reason: **Intelligent
Contracts are deployed as Python source, not compiled bytecode.** A 50 KiB ceiling is
roomy for EVM bytecode and genuinely tight for readable, well-commented Python — a
single substantial contract with docstrings gets there easily, and the natural
"documentation lives next to the code" style actively works against deployability.

The practical consequence is unpleasant to discover late: a contract that deployed fine
yesterday stops deploying after a feature addition, with an error that suggests waiting
rather than shrinking.

## Suggested fixes, in order of preference

1. **Name the cause.** Reject oversized deploys with an explicit error at the client or
   node boundary rather than passing the L1's block-budget error through.
2. **Document the ceiling** in the runners/deploy docs, with the measured value.
3. **Compress the source payload** on deploy, which would push the ceiling far enough
   away that authors never meet it.

A note in the docs alone would have saved us the debugging, so (2) is cheap and most of
the value.
