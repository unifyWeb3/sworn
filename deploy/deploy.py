#!/usr/bin/env python
"""Deploy a SWORN contract to GenLayer Bradbury (chain 4221).

Usage (from project root):
  python deploy/deploy.py gatezero      # deploy contracts/gatezero.py
  python deploy/deploy.py sworn         # deploy contracts/sworn.py

Writes deploy/<name>.deployment.json with the pinned address. Never prints the key.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from _gl import get_client, poll, GOOD, EXPLORER  # noqa: E402

from genlayer_py.types import TransactionStatus  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CONTRACTS = {"gatezero": ROOT / "contracts" / "gatezero.py",
             "sworn": ROOT / "contracts" / "sworn.py"}


def main() -> int:
    if len(sys.argv) < 2 or sys.argv[1] not in CONTRACTS:
        print("usage: python deploy/deploy.py [gatezero|sworn]", file=sys.stderr)
        return 1
    name = sys.argv[1]
    contract = CONTRACTS[name]

    client, account = get_client()
    a = account.address
    print(f"Deployer: {a[:6]}…{a[-4:]}")
    try:
        print(f"Balance : {client.get_balance(a)/1e18:.4f} GEN")
    except Exception:
        pass

    print(f"Deploying {name} ({contract.name})...")
    tx = client.deploy_contract(code=contract.read_text(), args=[])
    print(f"tx: {tx}")

    status = poll(client, tx)
    print(f"final: {status}")
    if status not in GOOD.values():
        print("Deploy did not finalize cleanly.", file=sys.stderr)
        return 2

    r = client.wait_for_transaction_receipt(
        transaction_hash=tx, status=TransactionStatus.ACCEPTED, interval=3000, retries=5)
    addr = (r.get("recipient") or r.get("contract_address")) if isinstance(r, dict) else None
    if not addr:
        print("No contract address in receipt.", file=sys.stderr)
        return 2

    out = ROOT / "deploy" / f"{name}.deployment.json"
    out.write_text(json.dumps({"tx": str(tx), "address": str(addr), "status": status}, indent=2))
    print("\n=== DEPLOYED ===")
    print(f"address : {addr}")
    print(f"explorer: {EXPLORER}/contract/{addr}")
    print(f"pinned  : {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
