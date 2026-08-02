# SWORN Frontend (Phase 5)

`genlayer-js` reads via named `@gl.public.view` methods (no wallet); writes via Privy or
wagmi/RainbowKit. Surface the consensus process as first-class UX.

## Routes

| Route | Reads | Writes |
|---|---|---|
| `/` explore feed | `list_assertions`, `read_truth` | — |
| `/swear` | `params` | `swear` (payable) |
| `/a/[id]` detail | `get_assertion`, `read_truth` | `challenge`, `finalize_unchallenged`, `resolve`, `claim_asserter` / `claim_challenger` (via the `claim_bond` router) |
| `/build` consumer docs | — | — (`@gl.contract_interface` snippet for `read_truth`) |

## Consensus UX (the part reviewers look for)

- `PENDING` → live challenge-window countdown (from `challenge_deadline_ts`).
- `CHALLENGED` / `RESOLVING` → "pending consensus — validators are reading the web".
- resolved → label + one-sentence reason + bond outcome.

Reads use raw `gen_call` if `genlayer-js` read path is also affected on Bradbury (mirror
`scripts/_gl.py::raw_read`). Build after gate-zero + Phase 1–4.
