#!/usr/bin/env python
"""Finalize a GenLayer tx once its appeal window passes. Usage: python scripts/finalize.py <txId>"""
import os, sys, time
from pathlib import Path
from dotenv import load_dotenv
ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")
from genlayer_py import create_account, create_client, testnet_bradbury

acct = create_account(os.environ["ACCOUNT_PRIVATE_KEY"])
client = create_client(chain=testnet_bradbury, account=acct)
w3 = client.w3
tx = sys.argv[1]; txb = bytes.fromhex(tx[2:])

def status():
    return client.provider.make_request(method="gen_getTransactionStatus", params=[{"txId": tx}]).get("result") or {}

st = status(); print("status:", st)
if st.get("statusCode") == 7:
    print("already finalized"); sys.exit(0)

cd = client.chain.consensus_data_contract
cm = client.chain.consensus_main_contract
dc = w3.eth.contract(address=w3.to_checksum_address(cd["address"]), abi=cd["abi"])
mc = w3.eth.contract(address=w3.to_checksum_address(cm["address"]), abi=cm["abi"])

for _ in range(60):
    can = dc.functions.canFinalize(txb, int(time.time())).call()
    if can[0]:
        break
    wait = (int(can[2]) - int(time.time())) if len(can) > 2 else 10
    wait = min(max(wait, 5), 30)
    print(f"not finalizable yet; retrying in {wait}s ...")
    time.sleep(wait)
else:
    print("still not finalizable after waiting; rerun this script later"); sys.exit(1)

txn = mc.functions.finalizeTransaction(txb).build_transaction({
    "from": acct.address, "nonce": w3.eth.get_transaction_count(acct.address),
    "gas": 3_000_000, "gasPrice": w3.eth.gas_price})
signed = acct.sign_transaction(txn)
h = w3.eth.send_raw_transaction(signed.raw_transaction)
print("finalize evm tx:", h.hex())
print("evm status:", w3.eth.wait_for_transaction_receipt(h).status)
print("gen status:", status())
