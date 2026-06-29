#!/usr/bin/env python
"""Generate a fresh Bradbury keypair (pure local crypto, no network call).

Used for the second ("challenger") account in scripts/sworn_smoke.py's
payout_proof command. Fund the printed address from the Bradbury faucet, then
put the printed private key in .env as CHALLENGER_PRIVATE_KEY.

Usage:
  python scripts/gen_key.py
"""
from genlayer_py.accounts.account import create_account


def main() -> int:
    acct = create_account()
    print("address:", acct.address)
    print("private_key:", acct.key.hex())
    print("\nFund the address above from the Bradbury faucet, then set "
          "CHALLENGER_PRIVATE_KEY in .env to the private key.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
