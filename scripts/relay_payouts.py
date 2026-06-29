#!/usr/bin/env python
"""Off-chain payout relayer for SWORN (Phase 3 Task 1).

contracts/sworn.py's claim_bond() records who is owed what (payout_asserter /
payout_challenger / payout_claimed) but cannot deliver native GEN itself:
ContractProxy.emit_transfer(value=...) is confirmed broken/no-op on this pinned
Bradbury runner for BOTH EOA and contract targets (verified live with a
throwaway sender/receiver contract pair -- see docs/GENLAYER-FEEDBACK.md).

What DOES work: a plain signed L1 transaction (no GenVM contract call at all),
since GenLayerClient subclasses web3.py's Eth and Bradbury's underlying chain
is a normal EVM-compatible chain underneath the GenVM consensus layer. This
relayer reads claimed-but-undelivered payouts and sends real GEN that way,
from a separately funded relayer wallet (RELAYER_PRIVATE_KEY in .env, falls
back to ACCOUNT_PRIVATE_KEY if unset).

claim_bond()'s payout_claimed=True means "the winner asked for it", not "it
was paid" -- this script's local delivery ledger (scripts/.relay_state.json,
gitignored) is its OWN idempotency guard so re-running it never double-pays.

Usage:
  python scripts/relay_payouts.py             # scan + deliver pending payouts
  python scripts/relay_payouts.py --dry-run   # scan + print what WOULD be paid
"""
import json
import os
import sys
from pathlib import Path

from genlayer_py import create_account, create_client, testnet_bradbury

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _gl import get_client, raw_read  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DEP = ROOT / "deploy" / "sworn.deployment.json"
STATE = ROOT / "scripts" / ".relay_state.json"
RESOLVED_STATUSES = ("RESOLVED_TRUE", "RESOLVED_FALSE", "RESOLVED_UNRESOLVABLE")
CHAIN_ID = 4221


def addr() -> str:
    if not DEP.exists():
        raise SystemExit("deploy first: python deploy/deploy.py sworn")
    return json.loads(DEP.read_text())["address"]


def load_state() -> dict:
    if STATE.exists():
        return json.loads(STATE.read_text())
    return {}


def save_state(state: dict) -> None:
    STATE.write_text(json.dumps(state, indent=2))


def send_native(relayer_client, relayer_account, to: str, amount: int) -> str:
    """Plain signed L1 transfer -- bypasses the broken GenVM emit_transfer entirely."""
    nonce = relayer_client.get_transaction_count(relayer_account.address)
    tx = {
        "from": relayer_account.address,
        "to": to,
        "value": amount,
        "nonce": nonce,
        "gas": 21000,
        "gasPrice": relayer_client.gas_price,
        "chainId": CHAIN_ID,
    }
    signed = relayer_account.sign_transaction(tx)
    raw = getattr(signed, "raw_transaction", None) or getattr(signed, "rawTransaction", None)
    tx_hash = relayer_client.send_raw_transaction(raw)
    return tx_hash.hex()


def main() -> int:
    dry_run = "--dry-run" in sys.argv
    client, account = get_client()  # reads only

    rkey = (os.environ.get("RELAYER_PRIVATE_KEY") or os.environ.get("ACCOUNT_PRIVATE_KEY") or "").strip()
    if not rkey or set(rkey.lower().removeprefix("0x")) <= {"0"}:
        raise SystemExit("ERROR: set a real, funded RELAYER_PRIVATE_KEY (or ACCOUNT_PRIVATE_KEY) in .env")
    relayer_account = create_account(rkey)
    relayer_client = create_client(chain=testnet_bradbury, account=relayer_account)

    A = addr()
    state = load_state()

    ids = raw_read(client, account, A, "list_assertions", [""])
    paid = 0
    for aid in ids:
        a = raw_read(client, account, A, "get_assertion", [aid])
        if a["status"] not in RESOLVED_STATUSES or not a["payout_claimed"]:
            continue

        for role, addr_field, amt_field in (
            ("asserter", "asserter", "payout_asserter"),
            ("challenger", "challenger", "payout_challenger"),
        ):
            amt = int(a[amt_field])
            if amt <= 0:
                continue
            key = f"{aid}:{role}"
            if state.get(key, {}).get("delivered"):
                continue

            to = a[addr_field]
            print(f"{'[DRY] ' if dry_run else ''}{aid} {role} -> {to}: {amt/1e18:.6f} GEN")
            if dry_run:
                continue

            tx_hash = send_native(relayer_client, relayer_account, to, amt)
            print(f"  delivered, tx {tx_hash}")
            state[key] = {"delivered": True, "tx": tx_hash, "amount": amt, "to": to}
            save_state(state)
            paid += 1

    if not dry_run:
        print(f"\ndelivered {paid} payout(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
