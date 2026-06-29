#!/usr/bin/env python
"""On-chain smoke for the SWORN deterministic core (no LLM; resolve() stays gated).

Usage (project root, venv active):
  python scripts/sworn_smoke.py params
  python scripts/sworn_smoke.py setwindow 60                  # short challenge window for testing
  python scripts/sworn_smoke.py swear "Ethereum completed the Merge to proof-of-stake."
  python scripts/sworn_smoke.py list
  python scripts/sworn_smoke.py get  <assertion_id>
  python scripts/sworn_smoke.py truth <assertion_id>
  python scripts/sworn_smoke.py challenge <assertion_id>      # bonds a challenge -> CHALLENGED
  python scripts/sworn_smoke.py finalize  <assertion_id>      # after window, no challenge -> TRUE
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _gl import get_client, poll, raw_read  # noqa: E402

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

    elif cmd == "list":
        print(raw_read(client, account, A, "list_assertions", [""]))

    elif cmd == "get":
        print(raw_read(client, account, A, "get_assertion", [sys.argv[2]]))

    elif cmd == "truth":
        print(raw_read(client, account, A, "read_truth", [sys.argv[2]]))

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

    elif cmd == "claim":
        tx = client.write_contract(address=A, function_name="claim_bond", args=[sys.argv[2]])
        print("tx", tx, "->", poll(client, tx))
        print("balance:", client.get_balance(account.address) / 1e18, "GEN")

    else:
        print("unknown cmd; see header for usage")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
