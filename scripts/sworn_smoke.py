#!/usr/bin/env python
"""On-chain smoke for the SWORN deterministic core (no LLM; resolve() stays gated).

Usage (project root, venv active):
  python scripts/sworn_smoke.py params
  python scripts/sworn_smoke.py setwindow 60                  # short challenge window for testing
  python scripts/sworn_smoke.py swear "Ethereum completed the Merge to proof-of-stake."
  python scripts/sworn_smoke.py swear_onchain "<statement>" '<spec_json>'  # Phase 3 Task 5
  python scripts/sworn_smoke.py list
  python scripts/sworn_smoke.py get  <assertion_id>
  python scripts/sworn_smoke.py truth <assertion_id>
  python scripts/sworn_smoke.py dispute <assertion_id>        # Phase 3 Task 2: economic summary
  python scripts/sworn_smoke.py challenge <assertion_id>      # bonds a challenge -> CHALLENGED
  python scripts/sworn_smoke.py finalize  <assertion_id>      # after window, no challenge -> TRUE
  python scripts/sworn_smoke.py payout_proof                  # Phase 3 Task 1: balance-delta proof
"""
import json
import os
import sys
from pathlib import Path

from genlayer_py import create_account, create_client, testnet_bradbury

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _gl import get_client, poll, raw_read, GOOD  # noqa: E402 (also loads .env)

ROOT = Path(__file__).resolve().parent.parent
DEP = ROOT / "deploy" / "sworn.deployment.json"
BOND = 20_000_000_000_000_000  # 0.02 GEN (above the 0.01 default min_bond)


def addr() -> str:
    if not DEP.exists():
        raise SystemExit("deploy first: python deploy/deploy.py sworn")
    return json.loads(DEP.read_text())["address"]


def main() -> int:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "params"
    client, account = get_client()
    A = addr()

    if cmd == "params":
        print(raw_read(client, account, A, "params", []))

    elif cmd == "setwindow":
        secs = int(sys.argv[2])
        # set_params(window_secs, min_bond, challenge_fee_bps, asserter_penalty_bps)
        tx = client.write_contract(address=A, function_name="set_params",
                                   args=[secs, BOND // 2, 500, 1000])
        print("tx", tx, "->", poll(client, tx))
        print(raw_read(client, account, A, "params", []))

    elif cmd == "swear":
        statement = sys.argv[2]
        sources = sys.argv[3:]
        tx = client.write_contract(address=A, function_name="swear",
                                   args=[statement, "WEB_EVENT", sources, "", ""],
                                   value=BOND)
        print("tx", tx, "->", poll(client, tx))
        ids = raw_read(client, account, A, "list_assertions", [""])
        print("assertion ids:", ids)
        if ids:
            newest = ids[-1]
            print("newest:", newest)
            print(raw_read(client, account, A, "get_assertion", [newest]))

    elif cmd == "swear_onchain":
        # Phase 3 Task 5: python sworn_smoke.py swear_onchain "<statement>" '<spec_json>'
        statement = sys.argv[2]
        spec_json = sys.argv[3]
        tx = client.write_contract(address=A, function_name="swear",
                                   args=[statement, "ONCHAIN_METRIC", [], spec_json, ""],
                                   value=BOND)
        print("tx", tx, "->", poll(client, tx))
        ids = raw_read(client, account, A, "list_assertions", [""])
        print("assertion ids:", ids)
        if ids:
            newest = ids[-1]
            print("newest:", newest)
            print(raw_read(client, account, A, "get_assertion", [newest]))

    elif cmd == "list":
        print(raw_read(client, account, A, "list_assertions", [""]))

    elif cmd == "get":
        print(raw_read(client, account, A, "get_assertion", [sys.argv[2]]))

    elif cmd == "truth":
        print(raw_read(client, account, A, "read_truth", [sys.argv[2]]))

    elif cmd == "dispute":
        print(raw_read(client, account, A, "dispute_summary", [sys.argv[2]]))

    elif cmd == "challenge":
        tx = client.write_contract(address=A, function_name="challenge",
                                   args=[sys.argv[2]], value=BOND)
        print("tx", tx, "->", poll(client, tx))
        print(raw_read(client, account, A, "read_truth", [sys.argv[2]]))

    elif cmd == "finalize":
        tx = client.write_contract(address=A, function_name="finalize_unchallenged",
                                   args=[sys.argv[2]])
        print("tx", tx, "->", poll(client, tx))
        print(raw_read(client, account, A, "read_truth", [sys.argv[2]]))

    elif cmd == "enable":
        on = (sys.argv[2].lower() == "true") if len(sys.argv) > 2 else True
        tx = client.write_contract(address=A, function_name="enable_resolve", args=[on])
        print("tx", tx, "->", poll(client, tx))
        print(raw_read(client, account, A, "params", []))

    elif cmd == "resolve":
        # LOAD-BEARING: live web.get over sources + exec_prompt + run_nondet band consensus.
        tx = client.write_contract(address=A, function_name="resolve", args=[sys.argv[2]])
        print("tx", tx, "->", poll(client, tx))
        print(raw_read(client, account, A, "read_truth", [sys.argv[2]]))
        print(raw_read(client, account, A, "get_assertion", [sys.argv[2]]))

    elif cmd in ("claim", "claim_asserter", "claim_challenger", "claim_fee"):
        fn = {"claim": "claim_bond", "claim_asserter": "claim_asserter",
              "claim_challenger": "claim_challenger", "claim_fee": "claim_protocol_fee"}[cmd]
        before = client.get_balance(account.address)
        tx = client.write_contract(address=A, function_name=fn, args=[sys.argv[2]])
        print("tx", tx, "->", poll(client, tx))
        a = raw_read(client, account, A, "get_assertion", [sys.argv[2]])
        after = client.get_balance(account.address)
        print(f"balance: {before/1e18:.6f} -> {after/1e18:.6f} GEN ({(after-before)/1e18:+.6f})")
        print("asserter  claimed/pending:", a["asserter_claimed"], a["asserter_pending"],
              "route", a["asserter_route"])
        print("challenger claimed/pending:", a["challenger_claimed"], a["challenger_pending"],
              "route", a["challenger_route"])
        if a["asserter_pending"] or a["challenger_pending"]:
            print("NOTE: pending = claimed but NOT yet delivered. This recipient is a "
                  "wallet, and a native transfer to a wallet is a no-op on this runner "
                  "(docs/GENLAYER-FEEDBACK.md). Run scripts/relay_payouts.py to deliver "
                  "and attest it; only then does the contract mark it claimed.")

    elif cmd == "payout_proof":
        # Phase 3 Task 1: prove claim_bond() actually moves GEN, with two distinct
        # funded addresses (asserter loses, challenger wins) so it isn't just one
        # wallet's balance moving for unrelated reasons (gas, other txs).
        ckey = (os.environ.get("CHALLENGER_PRIVATE_KEY") or "").strip()
        if not ckey or set(ckey.lower().removeprefix("0x")) <= {"0"}:
            raise SystemExit("ERROR: set a real, faucet-funded CHALLENGER_PRIVATE_KEY in "
                              ".env (generate with scripts/gen_key.py)")
        challenger_account = create_account(ckey)
        challenger_client = create_client(chain=testnet_bradbury, account=challenger_account)

        statement = "The Eiffel Tower is located in London, United Kingdom."  # decisive FALSE
        source = "https://en.wikipedia.org/wiki/Eiffel_Tower"
        print("asserter :", account.address)
        print("challenger:", challenger_account.address)

        tx = client.write_contract(address=A, function_name="swear",
                                   args=[statement, "WEB_EVENT", [source], "", ""], value=BOND)
        print("swear tx", tx, "->", poll(client, tx))
        aid = raw_read(client, account, A, "list_assertions", [""])[-1]
        print("aid:", aid)

        tx = challenger_client.write_contract(address=A, function_name="challenge",
                                              args=[aid], value=BOND)
        print("challenge tx", tx, "->", poll(challenger_client, tx))

        tx = client.write_contract(address=A, function_name="resolve", args=[aid])
        print("resolve tx", tx, "->", poll(client, tx))
        a = raw_read(client, account, A, "get_assertion", [aid])
        print("resolved assertion:", a)

        label = a["label"]
        if label == "FALSE":
            winner_client, winner_account, winner_role = challenger_client, challenger_account, "challenger"
            loser_client, loser_account, loser_role = client, account, "asserter"
        elif label == "TRUE":
            winner_client, winner_account, winner_role = client, account, "asserter"
            loser_client, loser_account, loser_role = challenger_client, challenger_account, "challenger"
        else:
            print(f"UNRESOLVABLE -- no single winner to prove a payout against (statement "
                  f"is decisive FALSE so this is unexpected); re-run. reason={a['reason']!r}")
            return 0

        tx = winner_client.write_contract(address=A, function_name="claim_bond", args=[aid])
        claim_status = poll(winner_client, tx)
        print(f"{winner_role} claim_bond tx", tx, "->", claim_status)
        a2 = raw_read(client, account, A, "get_assertion", [aid])
        owed = int(a2["payout_asserter"]) if winner_role == "asserter" else int(a2["payout_challenger"])
        wf = "asserter" if winner_role == "asserter" else "challenger"
        recorded = a2[f"{wf}_claimed"] or a2[f"{wf}_pending"]
        print(f"{wf}: claimed={a2[f'{wf}_claimed']} pending={a2[f'{wf}_pending']} "
              f"route={a2[f'{wf}_route']}  owed: {owed/1e18:.6f} GEN")
        if claim_status not in GOOD.values() or not recorded:
            raise SystemExit("claim_bond did not durably succeed -- not relaying a payout "
                              "the contract hasn't recorded as claimed. Retry claim_bond first.")

        # The relayer half. The winner here is a WALLET, and a native transfer to a
        # wallet is a silent no-op on this runner (probe matrix in
        # docs/GENLAYER-FEEDBACK.md), so claim_* routed this payout to RELAYER and
        # marked it *_pending rather than claimed. scripts/relay_payouts.py delivers
        # and attests for real; here we do the same plain-L1 delivery inline, using
        # the loser's wallet as the relayer, so the proof is one self-contained
        # command. A CONTRACT recipient would have been paid natively out of custody
        # inside claim_* and would never reach this branch.
        winner_before = winner_client.get_balance(winner_account.address)
        loser_before = loser_client.get_balance(loser_account.address)

        nonce = loser_client.get_transaction_count(loser_account.address)
        relay_tx = {
            "from": loser_account.address,
            "to": winner_account.address,
            "value": owed,
            "nonce": nonce,
            "gas": 21000,
            "gasPrice": loser_client.gas_price,
            "chainId": 4221,
        }
        signed = loser_account.sign_transaction(relay_tx)
        raw = getattr(signed, "raw_transaction", None) or getattr(signed, "rawTransaction", None)
        relay_hash = loser_client.send_raw_transaction(raw)
        print("relay (plain L1 transfer) tx:", relay_hash.hex())

        winner_after = winner_client.get_balance(winner_account.address)
        loser_after = loser_client.get_balance(loser_account.address)
        params = raw_read(client, account, A, "params", [])

        print()
        print(f"label: {label}")
        print(f"winner ({winner_role}) balance before/after: "
              f"{winner_before/1e18:.6f} -> {winner_after/1e18:.6f} GEN "
              f"({(winner_after-winner_before)/1e18:+.6f})")
        print(f"loser  ({loser_role}) balance before/after:  "
              f"{loser_before/1e18:.6f} -> {loser_after/1e18:.6f} GEN "
              f"({(loser_after-loser_before)/1e18:+.6f})")
        print(f"protocol_fees (cumulative): {int(params['protocol_fees'])/1e18:.6f} GEN")

    else:
        print("unknown cmd; see header for usage")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
