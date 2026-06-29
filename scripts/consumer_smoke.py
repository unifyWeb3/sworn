#!/usr/bin/env python
"""On-chain smoke for consumer_escrow.py (Phase 3 Task 3): proves any contract can
gate its own value on SWORN's read_truth().

Usage (project root, venv active):
  python scripts/consumer_smoke.py deploy <sworn_address>
  python scripts/consumer_smoke.py deposit <assertion_id> <beneficiary_hex> <amount_wei>
  python scripts/consumer_smoke.py release <escrow_id>
  python scripts/consumer_smoke.py get <escrow_id>
"""
import json
import sys
from pathlib import Path

from genlayer_py.types import TransactionStatus

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _gl import get_client, poll, raw_read  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DEP = ROOT / "deploy" / "consumer_escrow.deployment.json"


def addr() -> str:
    if not DEP.exists():
        raise SystemExit("deploy first: python scripts/consumer_smoke.py deploy <sworn_address>")
    return json.loads(DEP.read_text())["address"]


def main() -> int:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "get"
    client, account = get_client()

    if cmd == "deploy":
        sworn_addr = sys.argv[2]
        code = (ROOT / "contracts" / "consumer_escrow.py").read_text()
        tx = client.deploy_contract(code=code, args=[sworn_addr])
        print("tx", tx, "->", poll(client, tx))
        r = client.wait_for_transaction_receipt(
            transaction_hash=tx, status=TransactionStatus.ACCEPTED, interval=3000, retries=5)
        a = (r.get("recipient") or r.get("contract_address")) if isinstance(r, dict) else None
        DEP.write_text(json.dumps({"address": a, "sworn_addr": sworn_addr}, indent=2))
        print("deployed:", a)

    elif cmd == "deposit":
        assertion_id, beneficiary, amount = sys.argv[2], sys.argv[3], int(sys.argv[4])
        A = addr()
        tx = client.write_contract(address=A, function_name="deposit",
                                   args=[assertion_id, beneficiary], value=amount)
        print("tx", tx, "->", poll(client, tx))
        print("note: escrow_id = keccak(assertion_id + '|' + depositor_hex + '|' + nonce); "
              "for the first deposit on a fresh deployment, nonce=0.")

    elif cmd == "release":
        A = addr()
        tx = client.write_contract(address=A, function_name="release", args=[sys.argv[2]])
        print("tx", tx, "->", poll(client, tx))
        print(raw_read(client, account, A, "get_escrow", [sys.argv[2]]))

    elif cmd == "get":
        A = addr()
        print(raw_read(client, account, A, "get_escrow", [sys.argv[2]]))

    else:
        print("unknown cmd; see header for usage")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
