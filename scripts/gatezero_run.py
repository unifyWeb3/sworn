#!/usr/bin/env python
"""Gate-zero runner — executes the live probes and prints the fill-in results.

Prereq: deploy the probe first ->  python deploy/deploy.py gatezero

Usage (from project root):
  python scripts/gatezero_run.py const     # G0-LIVE: trivial run_nondet_default round
  python scripts/gatezero_run.py dt         # G0-TIME: one probe_dt write
  python scripts/gatezero_run.py read       # read get_state
  python scripts/gatezero_run.py all        # const, then dt, then read (run dt again later for the delta)
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _gl import get_client, poll, raw_read  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DEP = ROOT / "deploy" / "gatezero.deployment.json"


def addr() -> str:
    if not DEP.exists():
        raise SystemExit("deploy first: python deploy/deploy.py gatezero")
    return json.loads(DEP.read_text())["address"]


def main() -> int:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    client, account = get_client()
    A = addr()

    def do_const():
        print("G0-LIVE  probe_const (trivial run_nondet_default round)...")
        tx = client.write_contract(address=A, function_name="probe_const", args=[])
        print(f"  tx {tx}")
        print(f"  final: {poll(client, tx)}")

    def do_dt():
        print("G0-TIME  probe_dt (deterministic datetime read)...")
        tx = client.write_contract(address=A, function_name="probe_dt", args=[])
        print(f"  tx {tx}")
        print(f"  final: {poll(client, tx)}")

    def do_read():
        print("read get_state:")
        print("  ->", raw_read(client, account, A, "get_state", []))

    if cmd in ("const", "all"):
        do_const()
    if cmd in ("dt", "all"):
        do_dt()
    if cmd in ("read", "all"):
        do_read()

    if cmd == "all":
        print("\nNow wait ~3 min and run:  python scripts/gatezero_run.py dt")
        print("then:                      python scripts/gatezero_run.py read")
        print("Confirm: both writes FINALIZED/ACCEPTED, last_dt advanced past prev_dt.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
