#!/usr/bin/env python
"""Off-chain payout relayer for SWORN -- the WALLET half of capability-based routing.

SWORN releases custodied GEN on-chain wherever the runner permits it. It cannot
do that for a wallet: on this pinned Bradbury runner a native transfer to an
address with no code does not revert and does not pay (full probe matrix and tx
ids in docs/GENLAYER-FEEDBACK.md, "Phase 6"). Contract-to-contract transfers DO
work, and those settle inside the claim transaction without this script.

So claim_asserter()/claim_challenger()/claim_protocol_fee() route by verified
recipient capability:

  ONCHAIN  recipient proved it is a contract -> paid natively, marked *_claimed
           in the same transaction. This relayer never sees it.
  RELAYER  everyone else (wallets) -> marked *_pending, NOT claimed. The money
           stays in custody and this script delivers it.

This script therefore does two things per pending payout: send the real GEN by
plain signed L1 transaction (which bypasses GenVM entirely -- GenLayerClient
subclasses web3.py's Eth and Bradbury is EVM-compatible underneath), then call
confirm_delivery() so the contract records the payout as actually delivered.
Until that attestation lands, the contract does NOT report the payout as
claimed -- a claim is never marked complete ahead of the money.

Idempotency is doubled up on purpose: the contract refuses to confirm a payout
that is not pending, and this script keeps its own local delivery ledger
(scripts/.relay_state.json, gitignored) so a crash between sending and
attesting cannot double-pay on the next run.

Relayer wallet: RELAYER_PRIVATE_KEY in .env (falls back to ACCOUNT_PRIVATE_KEY).
It must be the address registered via set_relayer(), or confirm_delivery() will
be rejected with [EXPECTED] settlement relayer only.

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
    """Plain signed L1 transfer -- the only way to get GEN into a wallet here."""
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
        if a["status"] not in RESOLVED_STATUSES:
            continue

        # Only *_pending payouts are ours. A payout that settled on-chain is already
        # *_claimed and must never be delivered a second time here.
        for role, addr_field, amt_field, pending_field in (
            ("asserter", "asserter", "payout_asserter", "asserter_pending"),
            ("challenger", "challenger", "payout_challenger", "challenger_pending"),
            ("protocol", "admin", "protocol_fee", "protocol_fee_pending"),
        ):
            if not a.get(pending_field):
                continue
            amt = int(a[amt_field])
            if amt <= 0:
                continue
            key = f"{aid}:{role}"
            if state.get(key, {}).get("confirmed"):
                continue

            to = a[addr_field] if addr_field in a else params_admin(client, account, A)
            print(f"{'[DRY] ' if dry_run else ''}{aid} {role} -> {to}: {amt/1e18:.6f} GEN")
            if dry_run:
                continue

            # 1. deliver the real GEN, unless a previous run already did and only the
            #    on-chain attestation is missing.
            record = state.get(key, {})
            tx_hash = record.get("tx")
            if not tx_hash:
                tx_hash = send_native(relayer_client, relayer_account, to, amt)
                state[key] = {"delivered": True, "tx": tx_hash, "amount": amt, "to": to}
                save_state(state)
                print(f"  delivered, tx {tx_hash}")

            # 2. attest it on-chain so the contract marks the claim complete.
            ctx = relayer_client.write_contract(
                address=A, function_name="confirm_delivery", args=[aid, role, tx_hash])
            print(f"  confirm_delivery tx {ctx}")
            state[key]["confirmed"] = True
            state[key]["confirm_tx"] = str(ctx)
            save_state(state)
            paid += 1

    if not dry_run:
        print(f"\ndelivered + attested {paid} payout(s)")
    return 0


def params_admin(client, account, A) -> str:
    return str(raw_read(client, account, A, "params", [])["admin"])


if __name__ == "__main__":
    raise SystemExit(main())
