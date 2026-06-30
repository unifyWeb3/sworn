#!/bin/bash
set -e
cd /home/unify/sworn
source .venv/bin/activate

echo "=== warm proxy ==="
curl -s https://sworn.onrender.com/health

echo "=== swear TRUE (1-call spec: raw units, no decimals()) ==="
# USDC 6 decimals: 1M USDC = 1_000_000 * 10^6 = 1_000_000_000_000 raw units
# token_denominated=false so _settle_onchain makes exactly ONE proxy call
python scripts/sworn_smoke.py swear_onchain \
  "USDC circulating supply on Ethereum mainnet is at least one million tokens." \
  '{"chain":"ethereum-mainnet","contract":"0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48","function_sig":"totalSupply()","comparator":">=","threshold":"1000000000000","token_denominated":false}'
