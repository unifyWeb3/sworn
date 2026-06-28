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


def get_client():
    key = (os.environ.get("ACCOUNT_PRIVATE_KEY") or "").strip()
    if not key or set(key.lower().removeprefix("0x")) <= {"0"}:
        raise SystemExit("ERROR: set a real ACCOUNT_PRIVATE_KEY in .env (cp .env.example .env)")
    account = create_account(key)
    client = create_client(chain=testnet_bradbury, account=account)
    return client, account


def poll(client, tx, secs=900):
    t0, last = time.time(), None
    while time.time() - t0 < secs:
        res = client.provider.make_request(
            method="gen_getTransactionStatus", params=[{"txId": tx}]).get("result") or {}
        c = res.get("statusCode")
        if c != last:
            print(f"  [{int(time.time()-t0)}s] {res.get('status')} ({c})")
            last = c
        if c in GOOD or c in BAD:
            return GOOD.get(c) or BAD.get(c)
        time.sleep(5)
    return f"TIMEOUT(last={last})"


def raw_read(client, account, addr, fn, args):
    """Read a @gl.public.view via raw gen_call (SDK read_contract is broken on Bradbury v0.18)."""
    data = [A.calldata.encode(A.make_calldata_object(method=fn, args=args, kwargs=None)), b"\x00"]
    resp = client.provider.make_request(method="gen_call", params=[{
        "type": "read", "to": str(addr), "from": account.address,
        "data": A.serialize(data), "transaction_hash_variant": "latest-nonfinal"}])
    res = resp["result"]
    payload = res.get("data") if isinstance(res, dict) else res
    hexstr = payload if str(payload).startswith("0x") else "0x" + str(payload)
    return A.calldata.decode(eth_utils.hexadecimal.decode_hex(hexstr))
