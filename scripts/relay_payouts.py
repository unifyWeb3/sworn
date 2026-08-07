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
from _gl import (WILL_NOT_EXECUTE, execution_outcome, gen_tx_status,  # noqa: E402
                 get_client, poll, raw_read)

ROOT = Path(__file__).resolve().parent.parent
DEP = ROOT / "deploy" / "sworn.deployment.json"
STATE = ROOT / "scripts" / ".relay_state.json"
RESOLVED_STATUSES = ("RESOLVED_TRUE", "RESOLVED_FALSE", "RESOLVED_UNRESOLVABLE")
CHAIN_ID = 4221

# Maps role to the assertion field holding the payout amount and the recipient address.
PAYOUT_FIELD = {
    "asserter": "payout_asserter",
    "challenger": "payout_challenger",
    "protocol": "protocol_fee",
}
RECIPIENT_FIELD = {
    "asserter": "asserter",
    "challenger": "challenger",
    "protocol": None,  # protocol fee goes to params().admin
}
PENDING_FIELD = {
    "asserter": "asserter_pending",
    "challenger": "challenger_pending",
    "protocol": "protocol_fee_pending",
}
CLAIMED_FIELD = {
    "asserter": "asserter_claimed",
    "challenger": "challenger_claimed",
    "protocol": "protocol_fee_claimed",
}


def final_read(client, account, contract, fn, args):
    """Read only finalized contract state before any payout or success promotion."""
    return raw_read(client, account, contract, fn, args, "latest-final")


def addr() -> str:
    if not DEP.exists():
        raise SystemExit("deploy first: python deploy/deploy.py sworn")
    return json.loads(DEP.read_text())["address"]


def load_state() -> dict:
    if STATE.exists():
        return json.loads(STATE.read_text())
    return {}


def save_state(state: dict) -> None:
    tmp = STATE.with_name(STATE.name + ".tmp")
    tmp.write_text(json.dumps(state, indent=2))
    os.replace(tmp, STATE)


def ledger_key(contract: str, aid: str, role: str, chain_id: int = CHAIN_ID) -> str:
    """Namespace every ledger record by chain + contract + assertion + role.

    The old key was f"{aid}:{role}", which silently assumed assertion ids are unique
    across all time. They are not: they are derived per-deployment, so a redeploy can
    mint the same id again. A bare key lets a delivery receipt from a RETIRED contract
    be produced as evidence for a fresh assertion that merely shares its id -- the
    contract would then mark a payout delivered against money that went somewhere else
    entirely. Binding the key to chain + address makes cross-deployment reuse
    impossible by construction rather than by vigilance.
    """
    return f"{chain_id}:{contract.lower()}:{aid.lower()}:{role}"


class DeliveryUnverified(Exception):
    """A cached delivery could not be proven against chain. Never attest past this."""


def confirm_retry_blocked(status: str) -> bool:
    """Whether a prior confirm_delivery still blocks another attestation attempt.

    The caller invokes this only after durable state was freshly proven pending and
    unclaimed. Under that condition FINALIZED means no effect; UNDETERMINED and every
    unknown/in-flight status remain blocking.
    """
    return status != "FINALIZED" and execution_outcome(status) != WILL_NOT_EXECUTE


def confirm_submission_ids(record: dict) -> list:
    """All actual GenLayer confirm ids recorded for a payout, in submission order."""
    ids = list(record.get("confirm_submissions", []))
    for key in ("confirm_tx", "confirm_tx_unverified"):
        tx = record.get(key)
        if tx and str(tx).startswith("0x") and tx not in ids:
            ids.append(tx)
    return ids


def finalized_confirm_submission(client, record: dict):
    finalized = []
    for tx in confirm_submission_ids(record):
        status, _ = gen_tx_status(client, tx)
        if status == "FINALIZED":
            finalized.append(tx)
    return finalized[-1] if finalized else None


def verify_cached_delivery(client, account, relayer_client, contract, aid, role,
                           tx_hash, expected_to, expected_amount, relayer_address,
                           expected_state="pending"):
    """Re-derive EVERY fact about a cached delivery from chain before attesting it.

    send_native() is rigorous, but its rigor only ever applied to the fresh-send path.
    The crash-recovery path -- a ledger record carrying a tx hash but no `confirmed`
    flag -- previously went straight to confirm_delivery() with the cached hash and no
    chain lookup at all. That is exactly the state a killed run leaves behind, and the
    hash it left may name a transaction that was never mined, was mined to a different
    recipient, or belongs to an entirely different deployment.

    A hash in a local JSON file is a note-to-self, not proof. This function is what
    turns it back into proof, or refuses.
    """
    def fail(msg):
        raise DeliveryUnverified(f"{aid} {role}: {msg}")

    if role not in PAYOUT_FIELD:
        fail(f"unknown payout role {role!r}")
    if expected_state not in ("pending", "claimed"):
        fail(f"unknown expected assertion state {expected_state!r}")

    # -- assertion side: is this payout a real obligation on this deployment? ------
    live_ids = final_read(client, account, contract, "list_assertions", [""])
    if not any(str(i).lower() == aid.lower() for i in live_ids):
        fail(f"assertion is absent from deployment {contract} -- cached record belongs "
             "to a different (likely retired) contract")
    try:
        a = final_read(client, account, contract, "get_assertion", [aid])
    except Exception as exc:
        fail(f"get_assertion failed on the current deployment: {exc}")
    if a["status"] not in RESOLVED_STATUSES:
        fail(f"assertion is {a['status']}, not resolved")
    pending_field = PENDING_FIELD[role]
    claimed_field = CLAIMED_FIELD[role]
    pending = bool(a.get(pending_field))
    claimed = bool(a.get(claimed_field))
    if expected_state == "pending":
        if not pending:
            fail(f"{pending_field} is False -- nothing is awaiting delivery")
        if claimed:
            fail(f"{claimed_field} is already True -- attesting again would double-count")
    else:
        if pending:
            fail(f"{pending_field} is still True after attestation")
        if not claimed:
            fail(f"{claimed_field} is still False after attestation")
        delivery_ref = str(a.get("delivery_ref") or "")
        if delivery_ref.lower() != str(tx_hash).lower():
            fail(f"delivery_ref is {delivery_ref!r}, expected {tx_hash}")
    live_amount = int(a[PAYOUT_FIELD[role]])
    if expected_amount is not None and live_amount != int(expected_amount):
        fail(f"payout changed: ledger says {expected_amount}, chain says {live_amount}")
    recipient_field = RECIPIENT_FIELD[role]
    if recipient_field is None:
        live_to = str(final_read(client, account, contract, "params", [])["admin"])
    else:
        live_to = str(a[recipient_field])
    if expected_to is not None and live_to.lower() != str(expected_to).lower():
        fail(f"recipient changed: ledger says {expected_to}, chain says {live_to}")

    # -- transaction side: did the money actually move, exactly as recorded? -------
    w3 = relayer_client.w3
    try:
        tx = w3.eth.get_transaction(tx_hash)
    except Exception:
        tx = None
    if tx is None:
        fail(f"cached delivery {tx_hash} is not on chain -- refusing to attest a "
             "transaction the node has never seen")
    try:
        receipt = w3.eth.get_transaction_receipt(tx_hash)
    except Exception:
        receipt = None
    if receipt is None:
        fail(f"cached delivery {tx_hash} has no receipt -- still pending or dropped")
    if receipt.blockNumber is None:
        fail(f"cached delivery {tx_hash} is not mined")
    if receipt.status != 1:
        fail(f"cached delivery {tx_hash} reverted (status {receipt.status})")
    try:
        node_chain = int(w3.eth.chain_id)
    except Exception as exc:
        fail(f"could not re-derive connected chain id: {exc}")
    if node_chain != CHAIN_ID:
        fail(f"connected node is chain {node_chain}, expected {CHAIN_ID}")
    if str(tx["from"]).lower() != str(relayer_address).lower():
        fail(f"cached delivery {tx_hash} was sent by {tx['from']}, not the configured "
             f"relayer {relayer_address}")
    if not tx.to or str(tx.to).lower() != live_to.lower():
        fail(f"cached delivery {tx_hash} paid {tx.to}, expected {live_to}")
    if int(tx.value) != live_amount:
        fail(f"cached delivery {tx_hash} moved {tx.value} wei, expected {live_amount}")
    tx_chain = tx.get("chainId") if hasattr(tx, "get") else None
    if tx_chain is None:
        fail(f"cached delivery {tx_hash} has no chainId in its signed transaction")
    cid = int(tx_chain, 16) if isinstance(tx_chain, str) else int(tx_chain)
    if cid != CHAIN_ID:
        fail(f"cached delivery {tx_hash} is on chain {cid}, expected {CHAIN_ID}")
    return receipt


def send_native(relayer_client, relayer_account, to: str, amount: int,
                on_broadcast=None) -> str:
    """Plain signed L1 transfer -- the only way to get GEN into a wallet here.

    Returns only once the transfer is CONFIRMED on chain with status 1. This is
    load-bearing, not defensive: `send_raw_transaction` returning a hash does NOT mean
    the transaction landed. A live settlement run produced a hash for a transfer that
    was never mined (`not found` on receipt lookup, recipient balance unchanged) --
    most likely a nonce collision with GenVM consensus transactions already in flight
    from the same account. If we attested that hash on-chain, the contract would mark
    the payout delivered against a transaction that does not exist, which is precisely
    the "settled but never paid" failure this whole design exists to prevent.

    So: pending nonce, wait for the receipt, verify status, and raise otherwise. Never
    attest an unconfirmed delivery.
    """
    w3 = relayer_client.w3
    nonce = w3.eth.get_transaction_count(relayer_account.address, "pending")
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
    h = tx_hash.hex() if hasattr(tx_hash, "hex") else str(tx_hash)
    if not h.startswith("0x"):
        h = "0x" + h
    # The transfer may mine even if this process dies during the receipt wait. Give the
    # caller the hash synchronously so it can durably record the broadcast first.
    if on_broadcast is not None:
        on_broadcast(h)
    receipt = w3.eth.wait_for_transaction_receipt(h, timeout=180)
    if receipt.status != 1:
        raise RuntimeError(f"delivery tx {h} reverted (status {receipt.status}) -- not attesting")
    return h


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

    ids = final_read(client, account, A, "list_assertions", [""])
    paid = 0
    for aid in ids:
        a = final_read(client, account, A, "get_assertion", [aid])
        if a["status"] not in RESOLVED_STATUSES:
            continue

        # Only *_pending payouts are ours. A payout that settled on-chain is already
        # *_claimed and must never be delivered a second time here.
        for role in ("asserter", "challenger", "protocol"):
            pending_field = PENDING_FIELD[role]
            claimed_field = CLAIMED_FIELD[role]
            amt = int(a[PAYOUT_FIELD[role]])
            if amt <= 0:
                continue

            key = ledger_key(A, aid, role)
            record = state.get(key, {})
            pending = bool(a.get(pending_field))
            claimed = bool(a.get(claimed_field))

            # Recover a crash after durable contract success but before the local ledger
            # was marked confirmed. Contract state wins over the cache.
            if claimed and not pending:
                tx_hash = record.get("tx")
                if tx_hash and str(a.get("delivery_ref") or "").lower() == tx_hash.lower():
                    finalized_confirm = finalized_confirm_submission(relayer_client, record)
                    if not finalized_confirm:
                        print(f"  SKIPPED: finalized claim flags are visible but no recorded "
                              f"confirm_delivery id is FINALIZED for {key}")
                        continue
                    record["confirmed"] = True
                    record["confirm_tx"] = finalized_confirm
                    record.pop("confirm_tx_unverified", None)
                    state[key] = record
                    save_state(state)
                continue
            if not pending:
                continue

            recipient_field = RECIPIENT_FIELD[role]
            to = a[recipient_field] if recipient_field else params_admin(client, account, A)
            print(f"{'[DRY] ' if dry_run else ''}{aid} {role} -> {to}: {amt/1e18:.6f} GEN")
            if dry_run:
                continue

            # 1. deliver the real GEN, unless a previous run already did and only the
            #    on-chain attestation is missing.
            tx_hash = record.get("tx")
            if not tx_hash:
                def persist_broadcast(h):
                    state[key] = {"delivered": False, "tx": h, "amount": amt, "to": to}
                    save_state(state)

                tx_hash = send_native(relayer_client, relayer_account, to, amt,
                                      on_broadcast=persist_broadcast)
                state[key]["delivered"] = True
                save_state(state)
                print(f"  delivered, tx {tx_hash}")

            # Fresh and recovered deliveries use the same gate. No transaction reaches
            # confirm_delivery() on the strength of send_native() or local JSON alone.
            try:
                verify_cached_delivery(client, account, relayer_client, A, aid, role,
                                       tx_hash, to, amt, relayer_account.address)
                print(f"  delivery {tx_hash} verified from chain")
            except DeliveryUnverified as e:
                print(f"  SKIPPED: {e}")
                continue

            prior_ids = confirm_submission_ids(state[key])
            prior_attest = prior_ids[-1] if prior_ids else None
            if prior_attest:
                status, _ = gen_tx_status(relayer_client, prior_attest)
                # The assertion was freshly read above as pending=True/claimed=False.
                # Therefore a FINALIZED prior confirm had no durable effect and may be
                # retried. UNDETERMINED/unknown/in-flight remain blocking.
                if status == "FINALIZED":
                    print(f"  prior confirm_delivery {prior_attest} finalized with no "
                          "durable effect; permitting one retry")
                elif confirm_retry_blocked(status):
                    print(f"  SKIPPED: prior confirm_delivery {prior_attest} is {status}; "
                          "refusing a duplicate attestation")
                    continue

            # 2. attest it on-chain so the contract marks the claim complete.
            ctx = relayer_client.write_contract(
                address=A, function_name="confirm_delivery", args=[aid, role, tx_hash])
            state[key]["confirm_tx_unverified"] = str(ctx)
            submissions = state[key].setdefault("confirm_submissions", [])
            if str(ctx) not in submissions:
                submissions.append(str(ctx))
            save_state(state)
            print(f"  confirm_delivery tx {ctx}")

            # 3. poll and re-read durable state before recording success. Consensus
            # status alone is not attestation success.
            result = poll(relayer_client, ctx, finalized_only=True)
            print(f"  -> {result}")
            if result != "FINALIZED":
                continue

            a_fresh = final_read(client, account, A, "get_assertion", [aid])
            claimed = a_fresh.get(claimed_field)
            pending = a_fresh.get(pending_field)
            # str() not .get(default): the field can come back as None, and an
            # AttributeError here would abort the run *after* the money moved.
            delivery_ref = str(a_fresh.get("delivery_ref") or "")

            if not claimed or pending or delivery_ref.lower() != tx_hash.lower():
                print(f"  confirm_delivery landed but durable state is incomplete:")
                print(f"    {claimed_field}={claimed}, {pending_field}={pending}, "
                      f"delivery_ref={delivery_ref[:18]}...")
                continue

            state[key]["confirmed"] = True
            state[key]["confirm_tx"] = str(ctx)
            state[key].pop("confirm_tx_unverified", None)
            save_state(state)
            paid += 1

    if not dry_run:
        print(f"\ndelivered + attested {paid} payout(s)")
    return 0


def params_admin(client, account, A) -> str:
    return str(final_read(client, account, A, "params", [])["admin"])


if __name__ == "__main__":
    raise SystemExit(main())
