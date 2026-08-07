#!/usr/bin/env python
"""Shared GenLayer Bradbury client helpers.

Mirrors the proven NOEMACHRON harness. Notably: the SDK read_contract path is broken on
Bradbury (v0.18) — we read via raw gen_call. See docs/GENLAYER-FEEDBACK.md.

Env: ACCOUNT_PRIVATE_KEY in .env (never printed).
"""
import os
import time
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

from genlayer_py import create_account, create_client, testnet_bradbury
from genlayer_py.contracts import actions as A
import eth_utils

EXPLORER = "https://explorer-bradbury.genlayer.com"
GOOD = {5: "ACCEPTED", 7: "FINALIZED"}
BAD = {6: "UNDETERMINED", 8: "CANCELED", 12: "VALIDATORS_TIMEOUT", 13: "LEADER_TIMEOUT"}

# Outcome of a submitted GenLayer transaction, for the ONE question a retry turns on:
# can this submission still execute and create state?
#
# GOOD/BAD above are polling stop buckets, not execution-finality classes. Conflating
# them with retry safety allowed three unrecorded `swear` submissions during the 2026-08-05
# validator stall. FINALIZED is in GOOD, yet one of those finalized with no GenVM
# execution at all; UNDETERMINED is in BAD but remains unresolved and may be
# appealed/re-evaluated, so it must never license a duplicate submission.
# Neither status, on its own, licenses a resubmit.
MAY_STILL_EXECUTE = "MAY_STILL_EXECUTE"  # not terminal; an assertion may yet appear
WILL_NOT_EXECUTE = "WILL_NOT_EXECUTE"    # terminal AND cannot create state
UNKNOWN_OUTCOME = "UNKNOWN_OUTCOME"      # unrecognised/unreachable -- treat as dangerous

# Terminal and incapable of producing state. UNDETERMINED is deliberately excluded:
# official GenLayer semantics allow appeal/re-evaluation, so it remains unresolved.
_TERMINAL_NO_EXEC = {"CANCELED", "VALIDATORS_TIMEOUT", "LEADER_TIMEOUT"}

# Explicitly in-flight. Listed for documentation; anything unrecognised lands in
# UNKNOWN_OUTCOME anyway, which is treated with the same caution.
_IN_FLIGHT = {"PENDING", "PROPOSING", "COMMITTING", "REVEALING", "ACTIVATED",
              "READYTOFINALIZE", "READY_TO_FINALIZE", "ACCEPTED", "UNDETERMINED"}


def gen_tx_status(client, tx):
    """Raw status of a GenLayer transaction id. Returns (status_string, status_code).

    Returns ("UNREACHABLE", None) if the node cannot be queried -- deliberately NOT an
    exception, so callers fail closed on a network blip instead of crashing into a
    retry path.
    """
    try:
        res = client.provider.make_request(
            method="gen_getTransactionStatus", params=[{"txId": tx}]).get("result") or {}
    except Exception:
        return "UNREACHABLE", None
    if not res:
        return "UNREACHABLE", None
    return str(res.get("status") or "UNKNOWN").upper(), res.get("statusCode")


def execution_outcome(status: str) -> str:
    """Classify a GenLayer status for retry-safety. Fail CLOSED on anything unfamiliar.

    FINALIZED/ACCEPTED are deliberately NOT WILL_NOT_EXECUTE: a finalized transaction may
    have executed and created an assertion, so the caller must go look rather than assume.
    Only a positive on-chain reconciliation may downgrade those.
    """
    s = (status or "").upper().replace(" ", "")
    if s in _TERMINAL_NO_EXEC:
        return WILL_NOT_EXECUTE
    if s in _IN_FLIGHT or s in ("FINALIZED",):
        return MAY_STILL_EXECUTE
    return UNKNOWN_OUTCOME


def get_client():
    key = (os.environ.get("ACCOUNT_PRIVATE_KEY") or "").strip()
    if not key or set(key.lower().removeprefix("0x")) <= {"0"}:
        raise SystemExit("ERROR: set a real ACCOUNT_PRIVATE_KEY in .env (cp .env.example .env)")
    account = create_account(key)
    client = create_client(chain=testnet_bradbury, account=account)
    return client, account


def poll(client, tx, secs=900, finalized_only=False):
    """Poll a GenLayer transaction.

    `finalized_only=True` deliberately ignores ACCEPTED. Callers that promote durable
    stage success or trigger irreversible off-chain effects must use that mode.
    """
    t0, last = time.time(), None
    while time.time() - t0 < secs:
        res = client.provider.make_request(
            method="gen_getTransactionStatus", params=[{"txId": tx}]).get("result") or {}
        c = res.get("statusCode")
        if c != last:
            print(f"  [{int(time.time()-t0)}s] {res.get('status')} ({c})")
            last = c
        if c == 7 or (c == 5 and not finalized_only) or c in BAD:
            return GOOD.get(c) or BAD.get(c)
        time.sleep(5)
    return f"TIMEOUT(last={last})"


def raw_read(client, account, addr, fn, args,
             transaction_hash_variant="latest-nonfinal"):
    """Read a @gl.public.view via raw gen_call (SDK read_contract is broken on Bradbury v0.18)."""
    data = [A.calldata.encode(A.make_calldata_object(method=fn, args=args, kwargs=None)), b"\x00"]
    resp = client.provider.make_request(method="gen_call", params=[{
        "type": "read", "to": str(addr), "from": account.address,
        "data": A.serialize(data),
        "transaction_hash_variant": transaction_hash_variant}])
    res = resp["result"]
    payload = res.get("data") if isinstance(res, dict) else res
    hexstr = payload if str(payload).startswith("0x") else "0x" + str(payload)
    return A.calldata.decode(eth_utils.hexadecimal.decode_hex(hexstr))
