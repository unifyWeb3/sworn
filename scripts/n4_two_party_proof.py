#!/usr/bin/env python
"""Staged two-party proof runner for RESUBMISSION-AUDIT N4.

Proves the relayer delivery mechanism moves GEN between DISTINCT parties: the
relayer pays the challenger from its own wallet after a decisive FALSE resolution.

This is a MANUAL, STAGED runner — each stage independently re-reads and validates
its prerequisites from chain, never inferring assertion state from list_assertions()
position or trusting cached data without re-verification.

Persists only public recovery information: contract address, assertion id, stage
transaction hashes, expected recipient/amount, and pre-delivery balances. Never
persists or prints key material.

Constants target the PUBLISHED deployment on Bradbury (chain 4221):
  contract    : 0x74Cd8e753E970D2D70Bfca46068e10CEEb6d9B99
  asserter    : 0x3211d1419709682b81c53CC51cb63622E25488d3  (relayer)
  challenger  : 0xF7f8eD86C8b528859d1923046e3c4efC5Eb80009  (distinct recipient)
  statement   : "The Eiffel Tower is located in London, United Kingdom." (FALSE)
  bond        : 0.02 GEN

Usage (project root, venv):
  .venv/bin/python scripts/n4_two_party_proof.py status
  .venv/bin/python scripts/n4_two_party_proof.py swear
  .venv/bin/python scripts/n4_two_party_proof.py adopt <assertion_id>  # recovery only
  .venv/bin/python scripts/n4_two_party_proof.py challenge
  .venv/bin/python scripts/n4_two_party_proof.py resolve
  .venv/bin/python scripts/n4_two_party_proof.py claim
  .venv/bin/python scripts/n4_two_party_proof.py deliver
  .venv/bin/python scripts/n4_two_party_proof.py attest
  .venv/bin/python scripts/n4_two_party_proof.py verify
"""
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _gl import (get_client, raw_read, poll, GOOD, gen_tx_status, execution_outcome,  # noqa: E402
                 MAY_STILL_EXECUTE, WILL_NOT_EXECUTE, UNKNOWN_OUTCOME)
# The relayer's verification gate, reused rather than reimplemented: attest here and
# attest in the relayer must refuse on exactly the same grounds, or the proof would be
# demonstrating a code path the production relayer does not actually take.
from relay_payouts import verify_cached_delivery, DeliveryUnverified  # noqa: E402

from genlayer_py import create_account, create_client, testnet_bradbury  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "scripts" / ".n4_proof_state.json"

CONTRACT = "0x74Cd8e753E970D2D70Bfca46068e10CEEb6d9B99"
ASSERTER = "0x3211d1419709682b81c53CC51cb63622E25488d3"
CHALLENGER = "0xF7f8eD86C8b528859d1923046e3c4efC5Eb80009"
STATEMENT = "The Eiffel Tower is located in London, United Kingdom."
SOURCE = "https://en.wikipedia.org/wiki/Eiffel_Tower"
BOND = 20_000_000_000_000_000  # 0.02 GEN
CHAIN_ID = 4221

# `swear` submissions for STATEMENT against CONTRACT that were mined on the EVM during the
# 2026-08-05 Bradbury validator stall but never completed by GenLayer consensus, and so
# were never written to the state file (the runner saved only after poll() decided).
#
# Hard-coded rather than read from state ON PURPOSE: the state file does not exist, which
# is exactly the condition under which a preflight that trusts state would wave a fourth
# swear through. The account's latest and pending nonces are equal, so there is no pending
# EVM transaction to warn anyone -- absence of a pending nonce is not absence of an
# obligation. 0.06 GEN total is bonded across these three.
KNOWN_SUBMITTED_SWEARS = [
    {"gen_tx": "0xea0f0769fe0fdae4333b32512da736b9369fdd3245cef00cd0363e14f597feac",
     "evm_tx": "0xf9813fb60b4c5dc94479341f425b53aef6c6ac2a28585809af099a9b132ff153",
     "observed": "Finalized, no GenVM execution, no assertion created, 0.02 GEN refunded"},
    {"gen_tx": "0x2e47f580a1170e68ca6b213baa48c1d09c457157cedbafeaa799771509e84d56",
     "evm_tx": "0x88c48252576a645f9d76777160c444739fe30e4230ee5838fc9a77aa30df38e8",
     "observed": "Undetermined, no assertion created, 0.02 GEN still held by consensus"},
    {"gen_tx": "0x568f3c0c539ceb55b7d43e69ff5f429cce7f30f4b591f0d02d7cd10b7b6ba89d",
     "evm_tx": "0x167a633137d011ffce951fa740ec024026bd56e76f9bd2661a968516e7c38ac6",
     "observed": "ReadyToFinalize, no assertion created yet, 0.02 GEN still held"},
]

# Assertions already present on CONTRACT before this proof began. An assertion appearing
# that is NOT in this set is a candidate product of the stalled submissions above.
BASELINE_ASSERTION_PREFIXES = ("0x468f654c", "0x11e1fa790")


def gen(v):
    """wei -> GEN."""
    return f"{int(v) / 1e18:.6f} GEN"


def load_state() -> dict:
    if STATE.exists():
        return json.loads(STATE.read_text())
    return {}


def save_state(state: dict) -> None:
    tmp = STATE.with_name(STATE.name + ".tmp")
    tmp.write_text(json.dumps(state, indent=2, sort_keys=True))
    os.replace(tmp, STATE)


def record_submission(state: dict, stage: str, tx) -> None:
    """Persist a GenLayer tx id the instant write_contract() returns, BEFORE poll().

    Every stage here moves value or contract state at submission time, not at consensus
    time. The window between the two is where the 2026-08-05 stall lived: poll() spun for
    900s on a status it had no vocabulary for, and when the operator killed it the id was
    gone. Three bonds are still outstanding because of that window.

    Written unconditionally and never cleared. This is an append-only record of "we asked
    the chain to do this", which is a different and more durable claim than "this
    succeeded" -- reconciliation needs the former.
    """
    tx = str(tx)
    stage_txs = state.setdefault("submissions", {}).setdefault(stage, [])
    if tx not in stage_txs:
        stage_txs.append(tx)
    if stage == "swear":
        submitted = state.setdefault("submitted_swears", [])
        if tx not in submitted:
            submitted.append(tx)
    save_state(state)


def all_known_submissions(state: dict) -> list:
    """Every `swear` GenLayer id we have any reason to believe was submitted.

    Union of the hard-coded stall submissions and anything this runner recorded, so the
    preflight is correct whether or not the state file survived.
    """
    seen, out = set(), []
    for rec in KNOWN_SUBMITTED_SWEARS:
        seen.add(rec["gen_tx"].lower())
        out.append(dict(rec))
    for tx in state.get("submitted_swears", []):
        if str(tx).lower() not in seen:
            seen.add(str(tx).lower())
            out.append({"gen_tx": str(tx), "evm_tx": None, "observed": "recorded by this runner"})
    for tx in state.get("submissions", {}).get("swear", []):
        if str(tx).lower() not in seen:
            seen.add(str(tx).lower())
            out.append({"gen_tx": str(tx), "evm_tx": None,
                        "observed": "persisted before polling by this runner"})
    return out


def matching_assertions(client, account) -> list:
    """Find this proof's assertion by durable contract identity, never list position."""
    matches = []
    try:
        ids = raw_read(client, account, CONTRACT, "list_assertions", [""])
    except Exception as exc:
        raise AdoptionIndeterminate(f"list_assertions() failed during adoption scan: {exc}") from exc
    for aid in ids:
        try:
            a = raw_read(client, account, CONTRACT, "get_assertion", [aid])
        except Exception as exc:
            raise AdoptionIndeterminate(
                f"get_assertion({aid}) failed during adoption scan: {exc}") from exc
        if (str(a.get("statement", "")).strip() == STATEMENT
                and str(a.get("asserter", "")).lower() == ASSERTER.lower()
                and not any(str(aid).lower().startswith(p.lower())
                            for p in BASELINE_ASSERTION_PREFIXES)):
            matches.append((aid, a))
    return matches


class AdoptionRefused(Exception):
    """The chain is readable but adoption would be ambiguous or unsafe."""


class AdoptionIndeterminate(Exception):
    """A required adoption read failed; never treat that as no assertion."""


def adoption_preflight(client, account, state, requested_aid=None,
                       allow_absent=False):
    """Central gate for automatic and manual assertion adoption.

    Adoption is valid only when exactly one assertion matches this proof and every prior
    swear is either terminally incapable of execution or FINALIZED after the same fresh
    scan. UNDETERMINED, unknown, and all in-flight statuses remain blockers.
    """
    statuses = []
    for rec in all_known_submissions(state):
        status, code = gen_tx_status(client, rec["gen_tx"])
        statuses.append((rec, status, code, execution_outcome(status)))
    try:
        matches = matching_assertions(client, account)
    except AdoptionIndeterminate:
        raise
    if not matches and allow_absent:
        blockers = [x for x in statuses if x[3] != WILL_NOT_EXECUTE
                    and x[1] != "FINALIZED"]
        if blockers:
            raise AdoptionRefused(
                "no matching assertion is readable while prior submission(s) remain "
                "unresolved; refusing to swear")
        return None
    if len(matches) != 1:
        raise AdoptionRefused(
            f"expected exactly one matching assertion, found {len(matches)}")
    aid, assertion = matches[0]
    if requested_aid is not None and aid.lower() != requested_aid.lower():
        raise AdoptionRefused(
            f"requested assertion {requested_aid} is not the sole matching assertion {aid}")
    blockers = [x for x in statuses if x[3] != WILL_NOT_EXECUTE
                and x[1] != "FINALIZED"]
    if blockers:
        details = ", ".join(f"{x[0]['gen_tx']}={x[1]}" for x in blockers)
        raise AdoptionRefused(
            "a matching assertion exists but another prior submission may still create "
            f"a second assertion: {details}")
    return aid, assertion


def adopt_assertion(state: dict, aid: str, assertion: dict) -> str:
    """Persist a discovered assertion and reconstruct completed stages from chain."""
    status = assertion.get("status")
    state["assertion_id"] = aid
    state["adopted"] = True
    state.setdefault(
        "swear_tx",
        "ADOPTED: created by a persisted/discovered submission; see submissions.swear "
        "and KNOWN_SUBMITTED_SWEARS",
    )

    if status == "CHALLENGED" or status in (
            "RESOLVED_TRUE", "RESOLVED_FALSE", "RESOLVED_UNRESOLVABLE"):
        state.setdefault("challenge_tx", "RECOVERED_FROM_DURABLE_ASSERTION_STATE")
    if status in ("RESOLVED_TRUE", "RESOLVED_FALSE", "RESOLVED_UNRESOLVABLE"):
        state.setdefault("resolve_tx", "RECOVERED_FROM_DURABLE_ASSERTION_STATE")
        state["expected_payout"] = int(assertion.get("payout_challenger", 0))
        if assertion.get("challenger_pending") or assertion.get("challenger_claimed"):
            state.setdefault("claim_tx", "RECOVERED_FROM_DURABLE_ASSERTION_STATE")
        ref = str(assertion.get("delivery_ref") or "")
        if (assertion.get("challenger_claimed") and not assertion.get("challenger_pending")
                and ref):
            state.setdefault("delivery_tx", ref)
            state.setdefault("attest_tx", "RECOVERED_FROM_DURABLE_ASSERTION_STATE")
    save_state(state)

    if status == "PENDING":
        return "challenge"
    if status == "CHALLENGED":
        return "resolve"
    if assertion.get("challenger_claimed") and not assertion.get("challenger_pending"):
        return "verify"
    if assertion.get("challenger_pending"):
        return "deliver"
    return "claim"


def stage_effect_state(stage: str, assertion: dict, delivery_tx=None) -> str:
    """Classify the exact durable effect relevant to one retryable stage."""
    status = assertion.get("status")
    resolved = status in ("RESOLVED_TRUE", "RESOLVED_FALSE", "RESOLVED_UNRESOLVABLE")
    if stage == "challenge":
        return "NO_EFFECT" if status == "PENDING" else (
            "EFFECT" if status == "CHALLENGED" or resolved else "INDETERMINATE")
    if stage == "resolve":
        return "NO_EFFECT" if status == "CHALLENGED" else (
            "EFFECT" if resolved else "INDETERMINATE")
    if stage == "claim":
        if not resolved:
            return "INDETERMINATE"
        return "EFFECT" if (assertion.get("challenger_pending")
                            or assertion.get("challenger_claimed")) else "NO_EFFECT"
    if stage == "attest":
        if not resolved:
            return "INDETERMINATE"
        pending = bool(assertion.get("challenger_pending"))
        claimed = bool(assertion.get("challenger_claimed"))
        if pending and not claimed:
            return "NO_EFFECT"
        ref = str(assertion.get("delivery_ref") or "")
        if claimed and not pending and delivery_tx and ref.lower() == delivery_tx.lower():
            return "EFFECT"
        return "INDETERMINATE"
    raise ValueError(f"unknown retry stage {stage!r}")


def stage_submission_blockers(client, state: dict, stage: str,
                              finalized_no_effect=False) -> list:
    """Return persisted submissions that are not proven unable to execute."""
    txs = list(state.get("submissions", {}).get(stage, []))
    legacy = state.get(f"{stage}_tx")
    if legacy and str(legacy).startswith("0x") and legacy not in txs:
        txs.append(legacy)
    blockers = []
    for tx in txs:
        status, code = gen_tx_status(client, tx)
        outcome = execution_outcome(status)
        # FINALIZED is retryable only when the caller has already re-read the exact
        # pre-effect contract state for this stage. UNDETERMINED remains blocking.
        if status == "FINALIZED" and finalized_no_effect:
            continue
        if outcome != WILL_NOT_EXECUTE:
            blockers.append((tx, status, code, outcome))
    return blockers


def refuse_stage_resubmit(client, state: dict, stage: str, assertion: dict,
                          delivery_tx=None) -> bool:
    durable = stage_effect_state(stage, assertion, delivery_tx)
    if durable != "NO_EFFECT":
        print(f"ERROR: {stage} durable effect is {durable}; refusing a retry")
        return True
    blockers = stage_submission_blockers(
        client, state, stage, finalized_no_effect=True)
    if not blockers:
        return False
    print(f"ERROR: refusing a second {stage}; persisted submission(s) remain unresolved:")
    for tx, status, code, outcome in blockers:
        print(f"  {tx}: {status} (code {code}) -> {outcome}")
    print("Re-read durable assertion state and wait/reconcile these transaction ids.")
    return True


def swear_preflight(client, account) -> int:
    """Refuse to submit a swear while any prior submission could still execute.

    This is the guard that was missing. The failure it prevents is not a wasted bond, it
    is an AMBIGUOUS PROOF: two assertions with the same statement and asserter, one of
    which the state file knows about, with no way to tell from the contract which
    submission produced which. A proof that cannot name its own transaction is not a proof.

    Fails closed. Unreachable node, unrecognised status, anything unfamiliar -> refuse.
    """
    subs = all_known_submissions(load_state())
    if not subs:
        return 0

    print("-" * 72)
    print("PREFLIGHT: prior swear submissions")
    print("-" * 72)
    blocking = []
    finalized = []
    for rec in subs:
        status, code = gen_tx_status(client, rec["gen_tx"])
        outcome = execution_outcome(status)
        print(f"  {rec['gen_tx']}")
        print(f"    status  : {status} (code {code}) -> {outcome}")
        print(f"    observed: {rec['observed']}")
        if status == "FINALIZED":
            finalized.append((rec, status, outcome))
        elif outcome != WILL_NOT_EXECUTE:
            blocking.append((rec, status, outcome))

    # FINALIZED is conservative MAY_STILL_EXECUTE in _gl.py because status alone does
    # not reveal whether GenVM wrote state. Here we can perform the required positive
    # reconciliation: after finality, scan the published deployment again. A matching
    # assertion must be adopted; no match means those finalized submissions can no
    # longer create one later. This scan occurs after the status reads, avoiding a race
    # where ReadyToFinalize changes to Finalized between an earlier scan and the write.
    if finalized:
        matches = matching_assertions(client, account)
        if matches:
            print("\nFINALIZED submission(s) produced matching assertion state:")
            for aid, _ in matches:
                print(f"  {aid}")
            print("Adopt the assertion; refusing a duplicate swear.")
            blocking.extend(finalized)
        else:
            print("\nFinalized submissions reconciled against the published deployment:")
            print("  no matching assertion exists, so they cannot create one later.")
            print("  This says nothing about whether their bonds were refunded.")

    if not blocking:
        print("\nAll prior submissions are terminal and cannot create an assertion.")
        print("NOTE: that is not a statement about bonds -- some may still be held.")
        return 0

    print()
    print("=" * 72)
    print(f"REFUSING TO SWEAR: {len(blocking)} prior submission(s) may still execute.")
    print("=" * 72)
    for rec, status, outcome in blocking:
        print(f"  {rec['gen_tx']}  {status} ({outcome})")
    print()
    print("Each of these carries a 0.02 GEN bond and the identical statement. If one")
    print("finalizes after a new swear lands, this deployment holds two assertions that")
    print("are indistinguishable by statement and asserter, and the proof loses the")
    print("ability to say which transaction created the assertion it is citing.")
    print()
    print("Run scripts/recover_n4.py and wait for these to resolve. If exactly one")
    print("matching assertion appears, adopt it with 'adopt <assertion_id>' -- do not swear.")
    return 1


def status_stage() -> int:
    client, account = get_client()
    state = load_state()

    print("=" * 72)
    print("N4 TWO-PARTY PROOF STATUS")
    print("=" * 72)
    print(f"contract   : {CONTRACT}")
    print(f"asserter   : {ASSERTER}")
    print(f"challenger : {CHALLENGER}")
    print(f"statement  : {STATEMENT!r}")
    print(f"source     : {SOURCE}")
    print(f"bond       : {gen(BOND)}")

    aid = state.get("assertion_id")
    if aid:
        print(f"\nassertion id: {aid}")
        try:
            a = raw_read(client, account, CONTRACT, "get_assertion", [aid])
            print(f"  status              : {a['status']}")
            print(f"  asserter_claimed    : {a.get('asserter_claimed')}")
            print(f"  asserter_pending    : {a.get('asserter_pending')}")
            print(f"  challenger_claimed  : {a.get('challenger_claimed')}")
            print(f"  challenger_pending  : {a.get('challenger_pending')}")
            print(f"  payout_challenger   : {a.get('payout_challenger')}  ({gen(a.get('payout_challenger', 0))})")
        except Exception as exc:
            print(f"  get_assertion failed: {exc}")

    for stage in ("swear_tx", "challenge_tx", "resolve_tx", "claim_tx", "delivery_tx", "attest_tx"):
        val = state.get(stage)
        if val:
            print(f"{stage:<20}: {val}")

    print("\nStages: status | swear | challenge | resolve | claim | deliver | attest | verify")
    print("=" * 72)
    return 0


def swear_stage() -> int:
    client, account = get_client()
    state = load_state()

    if state.get("assertion_id"):
        print(f"ERROR: assertion_id already exists: {state['assertion_id']}")
        print("Run 'status' to check current state. Do not delete recovery state.")
        return 1

    # A restart may have lost only local state while the stalled submission created an
    # assertion. Adopt that durable result before even considering another bonded call.
    try:
        candidate = adoption_preflight(client, account, state, allow_absent=True)
    except (AdoptionRefused, AdoptionIndeterminate) as exc:
        print(f"ERROR: adoption/swear preflight failed: {exc}")
        return 1
    if candidate is not None:
        aid, a = candidate
        next_stage = adopt_assertion(state, aid, a)
        print(f"existing matching assertion {aid} adopted; no swear sent")
        print(f"next stage: {next_stage}")
        return 0

    print(f"swearing: {STATEMENT!r}")
    print(f"asserter: {account.address}")
    if account.address.lower() != ASSERTER.lower():
        print(f"WARNING: asserter in .env ({account.address}) != expected {ASSERTER}")
        return 1

    bal = client.get_balance(account.address)
    if bal < BOND * 2:
        print(f"ERROR: asserter balance {gen(bal)} < 2*bond {gen(BOND*2)} (need headroom for gas)")
        return 1

    # Last gate before value leaves the wallet.
    if swear_preflight(client, account) != 0:
        return 1

    tx = client.write_contract(address=CONTRACT, function_name="swear",
                               args=[STATEMENT, "WEB_EVENT", [SOURCE], "", ""], value=BOND)
    # First instruction after write_contract(): persist before printing or polling.
    record_submission(state, "swear", tx)
    print(f"swear tx: {tx}")

    result = poll(client, tx)
    print(f"  -> {result}")

    if result not in GOOD.values():
        # Deliberately NOT "the transaction did not execute, re-run swear". poll() returns
        # BAD codes, but also TIMEOUT for anything it has no vocabulary for -- and
        # ReadyToFinalize lands there. Such a transaction is still live: it may finalize
        # and create an assertion minutes later, and its bond is still held by consensus.
        # Advising a retry here is what allowed three concurrent swears for one proof.
        status, code = gen_tx_status(client, tx)
        outcome = execution_outcome(status)
        print(f"\nSTOP: swear did not reach a GOOD consensus status (poll said {result}).")
        print(f"Live status for {tx}: {status} (code {code}) -> {outcome}")
        print(f"The submission is RECORDED in {STATE.name} under 'submitted_swears'.")
        print()
        if outcome == WILL_NOT_EXECUTE:
            print("This transaction is terminal and cannot create an assertion. That")
            print("classification does not itself prove its bond returned; reconcile the")
            print("wallet separately before treating its balance as whole.")
            print("A retry is only safe once 'reconcile' shows no other live submission.")
        else:
            print("This transaction may STILL execute and create an assertion. Do NOT")
            print("re-run 'swear': a second bond would be taken and you could end up with")
            print("two assertions for one proof, only one of which the state file knows.")
            print("Wait for it to leave this status, then run:")
            print("    .venv/bin/python scripts/recover_n4.py")
            print("and adopt the resulting assertion instead of swearing again.")
        return 1

    try:
        candidate = adoption_preflight(client, account, state)
    except (AdoptionRefused, AdoptionIndeterminate) as exc:
        print(f"ERROR: swear finalized but assertion adoption is unsafe: {exc}")
        return 1
    if candidate:
        aid, a = candidate
        state["swear_tx"] = str(tx)
        next_stage = adopt_assertion(state, aid, a)
        print(f"assertion id: {aid}")
        print(f"next stage: {next_stage}")
        return 0

    # Consensus said GOOD but nothing is here. On Bradbury a transaction can finalize
    # with no GenVM execution at all, so this is a real and observed state -- not a
    # contradiction, and emphatically not grounds to swear again.
    print("ERROR: swear reached consensus but no matching assertion is present.")
    print("This is the 'finalized, no GenVM execution' case seen during the validator")
    print("stall. The submission is recorded; the bond may still be held.")
    print("Do NOT retry blindly -- run scripts/recover_n4.py and inspect the contract.")
    return 1


def adopt_stage() -> int:
    """Reconstruct state from an assertion that already exists on chain. Writes no tx.

    The recovery counterpart to `swear`. When a stalled submission finally produces an
    assertion, this is how the proof resumes at `challenge` without a second bond.

    Validates the candidate against every constant this proof depends on, and refuses if
    more than one assertion matches -- ambiguity is the exact condition that makes the
    proof uncitable, so it must stop here rather than pick one.
    """
    if len(sys.argv) < 3:
        print("usage: adopt <assertion_id>")
        return 1
    aid = sys.argv[2].strip()

    client, account = get_client()
    state = load_state()
    if state.get("assertion_id"):
        print(f"ERROR: state already holds assertion_id {state['assertion_id']}")
        return 1

    ids = raw_read(client, account, CONTRACT, "list_assertions", [""])
    if not any(str(i).lower() == aid.lower() for i in ids):
        print(f"ERROR: {aid} is not present on {CONTRACT}")
        return 1

    try:
        matched_aid, a = adoption_preflight(
            client, account, state, requested_aid=aid)
    except (AdoptionRefused, AdoptionIndeterminate) as exc:
        print(f"ERROR: refusing adoption: {exc}")
        return 1
    aid = matched_aid
    if str(a.get("statement", "")).strip() != STATEMENT:
        print(f"ERROR: statement mismatch: {a.get('statement')!r}")
        return 1
    if str(a.get("asserter", "")).lower() != ASSERTER.lower():
        print(f"ERROR: asserter is {a.get('asserter')}, expected {ASSERTER}")
        return 1
    allowed = ("PENDING", "CHALLENGED", "RESOLVED_TRUE", "RESOLVED_FALSE",
               "RESOLVED_UNRESOLVABLE")
    if a.get("status") not in allowed:
        print(f"ERROR: unsupported assertion status {a.get('status')}")
        return 1
    if any(aid.lower().startswith(p.lower()) for p in BASELINE_ASSERTION_PREFIXES):
        print(f"ERROR: {aid} is a BASELINE assertion that predates this proof.")
        return 1

    next_stage = adopt_assertion(state, aid, a)
    print(f"adopted {aid} (status {a.get('status')}). Next stage: {next_stage}")
    return 0


def challenge_stage() -> int:
    client, account = get_client()
    state = load_state()

    aid = state.get("assertion_id")
    if not aid:
        print("ERROR: no assertion_id in state; run 'swear' first")
        return 1
    a = raw_read(client, account, CONTRACT, "get_assertion", [aid])
    if a["status"] == "CHALLENGED" or a["status"] in (
            "RESOLVED_TRUE", "RESOLVED_FALSE", "RESOLVED_UNRESOLVABLE"):
        next_stage = adopt_assertion(state, aid, a)
        print("challenge already exists in durable state; no challenge sent")
        print(f"next stage: {next_stage}")
        return 0
    if a["status"] != "PENDING":
        print(f"ERROR: assertion status is {a['status']}, expected PENDING")
        return 1

    ckey = (os.environ.get("CHALLENGER_PRIVATE_KEY") or "").strip()
    if not ckey or set(ckey.lower().removeprefix("0x")) <= {"0"}:
        raise SystemExit("ERROR: set CHALLENGER_PRIVATE_KEY in .env (scripts/gen_key.py)")
    challenger_account = create_account(ckey)
    if challenger_account.address.lower() != CHALLENGER.lower():
        print(f"ERROR: challenger key gives {challenger_account.address}, expected {CHALLENGER}")
        return 1

    challenger_client = create_client(chain=testnet_bradbury, account=challenger_account)
    bal = challenger_client.get_balance(challenger_account.address)
    if bal < BOND * 2:
        print(f"ERROR: challenger balance {gen(bal)} < 2*bond")
        return 1

    if refuse_stage_resubmit(challenger_client, state, "challenge", a):
        return 1

    print(f"challenging assertion {aid}")
    tx = challenger_client.write_contract(address=CONTRACT, function_name="challenge",
                                         args=[aid], value=BOND)
    record_submission(state, "challenge", tx)
    print(f"challenge tx: {tx}")
    result = poll(challenger_client, tx)
    print(f"  -> {result}")

    if result not in GOOD.values():
        # Deliberately NOT branching on BAD: UNDETERMINED is in BAD, yet its bond stays
        # committed by consensus. "Consensus decided" and "the money is safe" are different
        # questions, and answering the second with the first is what cost three bonds.
        status, _ = gen_tx_status(challenger_client, tx)
        outcome = execution_outcome(status)
        print(f"\nSTOP: challenge did not reach a GOOD status (poll={result}, chain={status}).")
        print(f"submission recorded in {STATE.name} under submissions.challenge: {tx}")
        print("Do NOT re-run 'challenge' on the strength of this message alone: a second")
        print(f"challenge posts a second {gen(BOND)} GEN bond against the same assertion.")
        if outcome == WILL_NOT_EXECUTE:
            print("This submission cannot now create a challenge -- but the bond it carried")
            print("may still be held. Run 'status' and confirm challenger_pending from chain.")
        else:
            print(f"Outcome is {outcome}: this challenge may yet execute. Run 'status' and")
            print("wait for the transaction to resolve before considering any retry.")
        return 1

    # Confirm from durable state, not from the consensus status alone.
    a = raw_read(client, account, CONTRACT, "get_assertion", [aid])
    if a["status"] != "CHALLENGED":
        print(f"ERROR: consensus accepted but status is {a['status']}, expected CHALLENGED")
        return 1

    state["challenge_tx"] = str(tx)
    save_state(state)
    print(f"assertion is CHALLENGED by {a.get('challenger')}")
    return 0


def resolve_stage() -> int:
    client, account = get_client()
    state = load_state()

    aid = state.get("assertion_id")
    if not aid:
        print("ERROR: no assertion_id; run earlier stages first")
        return 1
    a = raw_read(client, account, CONTRACT, "get_assertion", [aid])
    if a["status"] in ("RESOLVED_TRUE", "RESOLVED_FALSE", "RESOLVED_UNRESOLVABLE"):
        next_stage = adopt_assertion(state, aid, a)
        print(f"resolution already exists in durable state; no resolve sent")
        print(f"next stage: {next_stage}")
        return 0
    if a["status"] != "CHALLENGED":
        print(f"ERROR: assertion status is {a['status']}, expected CHALLENGED")
        return 1
    state.setdefault("challenge_tx", "RECOVERED_FROM_DURABLE_ASSERTION_STATE")
    save_state(state)
    if refuse_stage_resubmit(client, state, "resolve", a):
        return 1

    print(f"resolving {aid} (live web + consensus)")
    print(f"statement: {STATEMENT!r}")
    print(f"source   : {SOURCE}")
    print("This will take ~60-120s for consensus to finalize...")

    tx = client.write_contract(address=CONTRACT, function_name="resolve", args=[aid])
    record_submission(state, "resolve", tx)
    print(f"resolve tx: {tx}")
    result = poll(client, tx, secs=180)
    print(f"  -> {result}")

    # resolve() takes no bond, so a retry costs only gas -- but it is NOT free of
    # consequence: a resolve that is merely undecided may still execute and settle the
    # assertion, and a second resolve racing it would have this stage record a tx id that
    # did not produce the settlement it claims. Verify from chain before retrying.
    if result not in GOOD.values():
        status, _ = gen_tx_status(client, tx)
        outcome = execution_outcome(status)
        print(f"\nSTOP: resolve did not reach a GOOD status (poll={result}, chain={status}).")
        print(f"submission recorded in {STATE.name} under submissions.resolve: {tx}")
        if outcome == WILL_NOT_EXECUTE:
            print("This submission is terminal and did not settle the assertion. Confirm")
            print("with 'status' that it is still CHALLENGED, then re-run 'resolve'.")
        else:
            print(f"Outcome is {outcome}: this resolve may STILL execute and settle the")
            print("assertion. Do not re-run yet -- run 'status' until the label appears or")
            print("the transaction reaches a terminal status.")
        return 1

    a = raw_read(client, account, CONTRACT, "get_assertion", [aid])
    label = a.get("label")
    print(f"\nlabel: {label}")

    if label != "FALSE":
        print(f"STOP: statement resolved to {label}, expected decisive FALSE")
        print(f"reason: {a.get('reason')}")
        print("The proof requires FALSE so the distinct challenger wins. Do not continue.")
        state["resolve_tx"] = str(tx)
        save_state(state)
        return 1

    state["resolve_tx"] = str(tx)
    save_state(state)
    print(f"challenger payout: {gen(a.get('payout_challenger', 0))}")
    return 0


def claim_stage() -> int:
    client, account = get_client()
    state = load_state()

    aid = state.get("assertion_id")
    if not aid:
        print("ERROR: no assertion_id; run/adopt earlier stages first")
        return 1

    a = raw_read(client, account, CONTRACT, "get_assertion", [aid])
    if a["status"] not in ("RESOLVED_TRUE", "RESOLVED_FALSE", "RESOLVED_UNRESOLVABLE"):
        print(f"ERROR: assertion not resolved (status={a['status']})")
        return 1
    if a.get("label") != "FALSE":
        print(f"ERROR: label is {a.get('label')}, expected FALSE")
        return 1
    state.setdefault("resolve_tx", "RECOVERED_FROM_DURABLE_ASSERTION_STATE")
    if a.get("challenger_pending") or a.get("challenger_claimed"):
        next_stage = adopt_assertion(state, aid, a)
        print("claim already exists in durable state; no claim sent")
        print(f"next stage: {next_stage}")
        return 0

    ckey = (os.environ.get("CHALLENGER_PRIVATE_KEY") or "").strip()
    if not ckey or set(ckey.lower().removeprefix("0x")) <= {"0"}:
        raise SystemExit("ERROR: set CHALLENGER_PRIVATE_KEY in .env")
    challenger_account = create_account(ckey)
    challenger_client = create_client(chain=testnet_bradbury, account=challenger_account)
    if refuse_stage_resubmit(challenger_client, state, "claim", a):
        return 1

    print(f"challenger claiming {aid}")
    tx = challenger_client.write_contract(address=CONTRACT, function_name="claim_challenger",
                                         args=[aid])
    record_submission(state, "claim", tx)
    print(f"claim_challenger tx: {tx}")
    result = poll(challenger_client, tx)
    print(f"  -> {result}")

    if result not in GOOD.values():
        status, _ = gen_tx_status(challenger_client, tx)
        outcome = execution_outcome(status)
        print(f"\nSTOP: claim did not reach a GOOD status (poll={result}, chain={status}).")
        print(f"submission recorded in {STATE.name} under submissions.claim: {tx}")
        print("Do NOT run 'deliver' on the strength of this message: whether a payout is")
        print("pending is a fact about the contract, not about this transaction's status.")
        if outcome == WILL_NOT_EXECUTE:
            print("This submission is terminal and did not claim. Confirm with 'status',")
            print("then re-run 'claim'.")
        else:
            print(f"Outcome is {outcome}: the claim may STILL execute. Re-running now could")
            print("produce two claims for one payout. Run 'status' and wait for it to settle.")
        return 1

    a = raw_read(client, account, CONTRACT, "get_assertion", [aid])
    if not a.get("challenger_pending"):
        print(f"ERROR: claim landed but challenger_pending={a.get('challenger_pending')}")
        print(f"       challenger_claimed={a.get('challenger_claimed')}, "
              f"route={a.get('challenger_route')}")
        return 1

    state["claim_tx"] = str(tx)
    state["expected_payout"] = int(a["payout_challenger"])
    save_state(state)
    print(f"challenger_pending=True, payout={gen(a['payout_challenger'])}")
    return 0


def deliver_stage() -> int:
    client, account = get_client()
    state = load_state()

    aid = state.get("assertion_id")
    if not aid:
        print("ERROR: no assertion_id; run earlier stages first")
        return 1

    # Read the obligation up front: the recovery path below must compare a candidate
    # transaction against the payout the contract actually owes, not against state.
    a = raw_read(client, account, CONTRACT, "get_assertion", [aid])
    if account.address.lower() != ASSERTER.lower():
        print(f"ERROR: must run as asserter/relayer {ASSERTER}, got {account.address}")
        return 1
    existing_delivery = state.get("delivery_tx")
    if a.get("challenger_claimed") and not a.get("challenger_pending"):
        ref = str(a.get("delivery_ref") or "")
        if ref:
            if existing_delivery and existing_delivery.lower() != ref.lower():
                print("ERROR: local delivery_tx conflicts with durable delivery_ref; "
                      "refusing to choose a payout transaction")
                return 1
            relayer_client = create_client(chain=testnet_bradbury, account=account)
            try:
                verify_cached_delivery(
                    client, account, relayer_client, CONTRACT, aid, "challenger", ref,
                    CHALLENGER, int(a.get("payout_challenger", 0)), ASSERTER,
                    expected_state="claimed",
                )
            except DeliveryUnverified as exc:
                print(f"ERROR: durable delivery_ref cannot be revalidated: {exc}")
                return 1
            state["delivery_tx"] = ref
            state["delivery_recovered"] = True
            save_state(state)
            print(f"delivery already attested in durable state: {ref}")
            return 0
    if not a.get("challenger_pending") or a.get("challenger_claimed"):
        print(f"ERROR: challenger_pending={a.get('challenger_pending')}, "
              f"challenger_claimed={a.get('challenger_claimed')}")
        return 1
    owed = int(a["payout_challenger"])
    to = a["challenger"]
    state.setdefault("claim_tx", "RECOVERED_FROM_DURABLE_ASSERTION_STATE")
    state["expected_payout"] = owed
    save_state(state)

    # These identity guards gate the RECOVERY path as well as the send path. A promoted
    # transaction that paid the relayer itself would be a self-transfer wearing the
    # evidence of a two-party proof -- the precise thing N4 exists to rule out.
    # The entire point of N4 is a TWO-PARTY payout. If the contract's challenger is not
    # the distinct account we expect, delivering would prove nothing -- or pay a stranger.
    if to.lower() != CHALLENGER.lower():
        print(f"ERROR: assertion challenger is {to}, expected {CHALLENGER}")
        return 1
    if to.lower() == account.address.lower():
        print("ERROR: recipient equals the relayer -- that is a self-transfer, not a proof")
        return 1

    # A prior run may have promoted a delivery hash before dying. It is never a reason
    # to enter the fresh-send branch: revalidate it against the still-pending payout,
    # then resume at attestation. Any failed lookup is a closed failure, not permission
    # to pay a second time.
    if existing_delivery:
        relayer_client = create_client(chain=testnet_bradbury, account=account)
        try:
            verify_cached_delivery(
                client, account, relayer_client, CONTRACT, aid, "challenger",
                existing_delivery, to, owed, ASSERTER,
            )
        except DeliveryUnverified as exc:
            print(f"ERROR: existing delivery_tx cannot be revalidated: {exc}")
            return 1
        print(f"existing delivery {existing_delivery} revalidated; no second send")
        return 0

    # A hash here with no `delivery_tx` is the crash-after-broadcast state: the transfer
    # was signed and sent, then the process died before the receipt confirmed it. The
    # money has very likely already moved. Falling through to the send path would pay the
    # challenger a SECOND time -- and the balance-delta check below would then fail
    # against a doubled balance, destroying the evidence as well as the funds.
    #
    # Resolve it against chain instead. Never re-send.
    unverified = state.get("delivery_tx_unverified")
    if unverified:
        print(f"recovering unconfirmed delivery {unverified}")
        relayer_client = create_client(chain=testnet_bradbury, account=account)
        try:
            verify_cached_delivery(client, account, relayer_client, CONTRACT, aid,
                                   "challenger", unverified, to, owed, account.address)
        except DeliveryUnverified as exc:
            print(f"Refusing to promote cached delivery: {exc}")
            return 1

        # It is a genuine, mined, matching delivery. Promote it rather than repeat it.
        state["delivery_tx"] = unverified
        state["delivery_recovered"] = True
        state["challenger_balance_after"] = relayer_client.get_balance(to)
        state["relayer_balance_after"] = relayer_client.get_balance(account.address)
        state.pop("delivery_tx_unverified", None)
        save_state(state)
        print(f"recovered and promoted delivery {unverified}")
        print("NOTE: balance deltas cannot be reconstructed across the crash; 'attest'")
        print("re-derives from={sender} to={recipient} value={amount} directly from chain.")
        return 0

    relayer_client = create_client(chain=testnet_bradbury, account=account)

    winner_before = relayer_client.get_balance(to)
    relayer_before = relayer_client.get_balance(account.address)
    state["challenger_balance_before"] = winner_before
    state["relayer_balance_before"] = relayer_before
    save_state(state)

    print(f"delivering {gen(owed)} to {to}")
    print(f"  challenger before: {gen(winner_before)}")
    print(f"  relayer before   : {gen(relayer_before)}")

    nonce = relayer_client.w3.eth.get_transaction_count(account.address, "pending")
    tx_dict = {
        "from": account.address,
        "to": to,
        "value": owed,
        "nonce": nonce,
        "gas": 21000,
        "gasPrice": relayer_client.gas_price,
        "chainId": CHAIN_ID,
    }
    signed = account.sign_transaction(tx_dict)
    raw = getattr(signed, "raw_transaction", None) or getattr(signed, "rawTransaction", None)
    tx_hash = relayer_client.send_raw_transaction(raw)
    h = tx_hash.hex() if hasattr(tx_hash, "hex") else str(tx_hash)
    if not h.startswith("0x"):
        h = "0x" + h

    # Persist the hash BEFORE waiting on the receipt. Once the transaction is broadcast
    # the money may move whether or not this process survives the wait; a hash that only
    # ever existed in memory would leave a real transfer with no record to reconcile
    # against. It is written unverified on purpose and is NOT yet evidence -- `attest`
    # re-derives every fact from chain before it will touch confirm_delivery().
    state["delivery_tx_unverified"] = h
    save_state(state)
    print(f"delivery tx: {h}")

    receipt = relayer_client.w3.eth.wait_for_transaction_receipt(h, timeout=180)
    if receipt.status != 1:
        print(f"ERROR: delivery reverted (status={receipt.status})")
        return 1

    try:
        verify_cached_delivery(client, account, relayer_client, CONTRACT, aid,
                               "challenger", h, to, owed, account.address)
    except DeliveryUnverified as exc:
        print(f"ERROR: mined delivery failed chain verification: {exc}")
        return 1

    winner_after = relayer_client.get_balance(to)
    relayer_after = relayer_client.get_balance(account.address)
    delta = winner_after - winner_before

    print(f"  challenger after : {gen(winner_after)}  (delta {gen(delta)})")
    print(f"  relayer after    : {gen(relayer_after)}")

    if delta != owed:
        print(f"ERROR: challenger balance delta {gen(delta)} != expected {gen(owed)}")
        return 1

    state["delivery_tx"] = h
    state["challenger_balance_after"] = winner_after
    state["relayer_balance_after"] = relayer_after
    state.pop("delivery_tx_unverified", None)
    save_state(state)
    return 0


def attest_stage() -> int:
    client, account = get_client()
    state = load_state()

    aid = state.get("assertion_id")
    tx_hash = state.get("delivery_tx")
    if not aid or not tx_hash:
        print("ERROR: run earlier stages first (deliver)")
        return 1
    if account.address.lower() != ASSERTER.lower():
        print(f"ERROR: attestation must use relayer {ASSERTER}, got {account.address}")
        return 1
    # Re-derive EVERY fact from chain before attesting. The cached balance delta is used
    # only as a corroborating check when it exists: a delivery recovered after a crash has
    # no before-balance, and refusing to attest a genuine, mined, matching transfer merely
    # because a local number is missing would strand a real payout as permanently
    # unattestable. Chain is the authority; state is a note-to-self.
    relayer_client = create_client(chain=testnet_bradbury, account=account)
    a = raw_read(client, account, CONTRACT, "get_assertion", [aid])
    if (a.get("challenger_claimed") and not a.get("challenger_pending")
            and str(a.get("delivery_ref") or "").lower() == tx_hash.lower()):
        try:
            verify_cached_delivery(
                client, account, relayer_client,
                contract=CONTRACT, aid=aid, role="challenger", tx_hash=tx_hash,
                expected_to=CHALLENGER,
                expected_amount=int(a.get("payout_challenger", 0)),
                relayer_address=ASSERTER, expected_state="claimed",
            )
        except DeliveryUnverified as exc:
            print(f"ERROR: durable attestation exists but L1 evidence is invalid: {exc}")
            return 1
        state["attest_tx"] = "RECOVERED_FROM_DURABLE_ASSERTION_STATE"
        state.pop("attest_tx_unverified", None)
        save_state(state)
        print("attestation already present in durable state; no attest sent")
        return 0
    if state.get("attest_tx"):
        print(f"ERROR: local state says already attested but durable state disagrees: "
              f"{state['attest_tx']}")
        return 1
    if refuse_stage_resubmit(client, state, "attest", a, delivery_tx=tx_hash):
        return 1

    expected_from_state = state.get("expected_payout")
    expected_payout = int(expected_from_state if expected_from_state is not None
                          else a.get("payout_challenger", 0))
    try:
        receipt = verify_cached_delivery(
            client, account, relayer_client,
            contract=CONTRACT, aid=aid, role="challenger", tx_hash=tx_hash,
            expected_to=CHALLENGER, expected_amount=expected_payout,
            relayer_address=ASSERTER,
        )
    except DeliveryUnverified as exc:
        print(f"REFUSING TO ATTEST: {exc}")
        print("\nconfirm_delivery would record this transaction on chain as proof the")
        print("challenger was paid. Nothing about that record is retractable, so it is")
        print("only ever written against facts re-read from chain at this moment.")
        return 1
    except Exception as exc:
        print(f"ERROR: verification could not complete: {exc}")
        print("Failing closed -- an unverifiable delivery is treated as unproven.")
        return 1

    print(f"verified delivery {tx_hash} in block {receipt.blockNumber}")

    cb = state.get("challenger_balance_before")
    ca = state.get("challenger_balance_after")
    if cb is not None and ca is not None:
        if (ca - cb) != expected_payout:
            print(f"ERROR: recorded balance delta {ca - cb} != payout {expected_payout}")
            print("Chain verification passed but the local evidence contradicts it. That")
            print("disagreement is itself disqualifying -- resolve it before attesting.")
            return 1
        print(f"balance delta corroborates: {gen(ca - cb)}")
    elif state.get("delivery_recovered"):
        print("no balance delta recorded (delivery recovered after a crash);")
        print("proof rests on the chain-verified sender, recipient, amount and receipt.")

    a = raw_read(client, account, CONTRACT, "get_assertion", [aid])
    if not a.get("challenger_pending") or a.get("challenger_claimed"):
        print(f"ERROR: assertion state changed (pending={a.get('challenger_pending')}, "
              f"claimed={a.get('challenger_claimed')})")
        return 1

    print(f"attesting delivery {tx_hash} for {aid}")
    atx = client.write_contract(address=CONTRACT, function_name="confirm_delivery",
                                args=[aid, "challenger", tx_hash])
    record_submission(state, "attest", atx)
    state["attest_tx_unverified"] = str(atx)
    save_state(state)
    print(f"confirm_delivery tx: {atx}")
    result = poll(client, atx)
    print(f"  -> {result}")
    if result not in GOOD.values():
        print("Attestation submission remains recorded but is not durable success.")
        return 1

    for _ in range(5):
        time.sleep(2)
        a = raw_read(client, account, CONTRACT, "get_assertion", [aid])
        if (a.get("challenger_claimed") and not a.get("challenger_pending")
            and str(a.get("delivery_ref") or "").lower() == tx_hash.lower()):
            break
    else:
        print(f"WARNING: confirm_delivery landed but durable state incomplete")
        print(f"  challenger_claimed={a.get('challenger_claimed')}, "
              f"challenger_pending={a.get('challenger_pending')}")
        print(f"  delivery_ref={a.get('delivery_ref')}")
        print("Refusing to record attestation success until durable state matches.")
        return 1

    state["attest_tx"] = str(atx)
    state.pop("attest_tx_unverified", None)
    save_state(state)
    return 0


def verify_stage() -> int:
    client, account = get_client()
    state = load_state()

    aid = state.get("assertion_id")
    if not aid:
        print("ERROR: no assertion_id in state")
        return 1

    print("=" * 72)
    print("N4 TWO-PARTY PROOF VERIFICATION TRANSCRIPT")
    print("=" * 72)
    print(f"contract      : {CONTRACT}")
    print(f"chain id      : {CHAIN_ID}")
    print(f"asserter      : {ASSERTER}")
    print(f"challenger    : {CHALLENGER}")
    print(f"statement     : {STATEMENT!r}")
    print(f"source        : {SOURCE}")
    print(f"bond          : {gen(BOND)}")
    print(f"\nassertion id  : {aid}")

    try:
        a = raw_read(client, account, CONTRACT, "get_assertion", [aid])
    except Exception as exc:
        print(f"ERROR: get_assertion failed: {exc}")
        return 1

    print(f"  label               : {a.get('label')}")
    print(f"  status              : {a['status']}")
    print(f"  payout_challenger   : {a.get('payout_challenger')}  ({gen(a.get('payout_challenger', 0))})")
    print(f"  challenger_claimed  : {a.get('challenger_claimed')}")
    print(f"  challenger_pending  : {a.get('challenger_pending')}")
    print(f"  delivery_ref        : {a.get('delivery_ref')}")

    print("\nGenVM transactions:")
    for k in ("swear_tx", "challenge_tx", "resolve_tx", "claim_tx", "attest_tx"):
        v = state.get(k)
        print(f"  {k:<20}: {v or 'NOT RECORDED'}")

    dtx = state.get("delivery_tx")
    print(f"\nL1 delivery transaction: {dtx or 'NOT RECORDED'}")
    delivery_verified = False
    if dtx:
        try:
            relayer_client = create_client(chain=testnet_bradbury, account=account)
            receipt = verify_cached_delivery(
                client, account, relayer_client,
                contract=CONTRACT, aid=aid, role="challenger", tx_hash=dtx,
                expected_to=CHALLENGER,
                expected_amount=int(a.get("payout_challenger", 0)),
                relayer_address=ASSERTER, expected_state="claimed",
            )
            tx = relayer_client.w3.eth.get_transaction(dtx)
            print(f"  status      : {receipt.status}")
            print(f"  block       : {receipt.blockNumber}")
            print(f"  from        : {tx['from']}")
            print(f"  to          : {tx.to}")
            print(f"  value       : {tx.value}  ({gen(tx.value)})")
            delivery_verified = True
        except DeliveryUnverified as exc:
            print(f"  ERROR: L1 delivery could not be revalidated: {exc}")
        except Exception as exc:
            print(f"  ERROR: L1 delivery verification failed: {exc}")

    print("\nBalance evidence:")
    cb = state.get("challenger_balance_before")
    ca = state.get("challenger_balance_after")
    if cb is not None and ca is not None:
        print(f"  challenger before: {gen(cb)}")
        print(f"  challenger after : {gen(ca)}")
        print(f"  delta            : {gen(ca - cb)}")
    rb = state.get("relayer_balance_before")
    ra = state.get("relayer_balance_after")
    if rb is not None and ra is not None:
        print(f"  relayer before   : {gen(rb)}")
        print(f"  relayer after    : {gen(ra)}")
        print(f"  delta            : {gen(ra - rb)} (includes gas)")

    print("\nTwo-party proof validation:")
    checks = {
        "asserter and challenger are distinct": ASSERTER.lower() != CHALLENGER.lower(),
        "statement matches proof": str(a.get("statement", "")).strip() == STATEMENT,
        "asserter matches proof": str(a.get("asserter", "")).lower() == ASSERTER.lower(),
        "challenger matches proof": str(a.get("challenger", "")).lower() == CHALLENGER.lower(),
        "status is exactly RESOLVED_FALSE": a.get("status") == "RESOLVED_FALSE",
        "label is FALSE (challenger wins)": a.get("label") == "FALSE",
        "challenger_claimed is True": a.get("challenger_claimed") is True,
        "challenger_pending is False": a.get("challenger_pending") is False,
        # bool(dtx) is load-bearing: with no delivery recorded and no delivery_ref on
        # chain, "" == "" would report PASS on the one check that proves the money moved.
        "delivery_ref matches L1 tx": bool(dtx) and str(a.get("delivery_ref") or "").lower() == dtx.lower(),
        "L1 delivery transaction revalidates": delivery_verified,
    }
    if cb is not None and ca is not None and a.get("payout_challenger"):
        checks["challenger balance delta matches payout"] = (ca - cb) == int(a["payout_challenger"])

    all_pass = all(checks.values())
    for desc, ok in checks.items():
        print(f"  [{'PASS' if ok else 'FAIL'}] {desc}")

    print("\n" + ("=" * 72))
    if all_pass:
        print("PROOF COMPLETE: relayer delivery mechanism verified with two distinct parties")
    else:
        print("PROOF INCOMPLETE: one or more checks failed")
    print("=" * 72)
    return 0 if all_pass else 1


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 1

    stage = sys.argv[1]
    stages = {
        "status": status_stage,
        "swear": swear_stage,
        "adopt": adopt_stage,
        "challenge": challenge_stage,
        "resolve": resolve_stage,
        "claim": claim_stage,
        "deliver": deliver_stage,
        "attest": attest_stage,
        "verify": verify_stage,
    }

    if stage not in stages:
        print(f"unknown stage: {stage}")
        print("valid stages:", ", ".join(stages.keys()))
        return 1

    return stages[stage]()


if __name__ == "__main__":
    raise SystemExit(main())
