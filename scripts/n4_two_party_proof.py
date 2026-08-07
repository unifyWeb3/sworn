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
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _gl import (get_client, raw_read, poll, gen_tx_status, execution_outcome,  # noqa: E402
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
RESOLVED_ASSERTION_STATUSES = {
    "RESOLVED_TRUE", "RESOLVED_FALSE", "RESOLVED_UNRESOLVABLE",
}
# Bradbury has taken roughly 400 seconds merely to ACCEPT transactions. Refuse to post
# the challenger bond unless substantially more than that remains on the contract clock.
CHALLENGE_SAFETY_HEADROOM_SECS = 900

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


def final_read(client, account, addr, fn, args):
    """Read only finalized contract state; ACCEPTED state is never durable evidence."""
    return raw_read(client, account, addr, fn, args, "latest-final")


def nonfinal_read(client, account, addr, fn, args):
    """Read ACCEPTED state only for the bounded swear-to-challenge deadline path."""
    return raw_read(client, account, addr, fn, args, "latest-nonfinal")


def gen(v):
    """wei -> GEN."""
    return f"{int(v) / 1e18:.6f} GEN"


def is_tx_id(value) -> bool:
    """Return whether value is a concrete 32-byte GenLayer transaction hash."""
    return bool(re.fullmatch(r"0x[0-9a-fA-F]{64}", str(value or "")))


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


def _matching_assertions(client, account, read) -> list:
    """Find this proof's assertion by identity using the explicitly supplied state view."""
    matches = []
    try:
        ids = read(client, account, CONTRACT, "list_assertions", [""])
    except Exception as exc:
        raise AdoptionIndeterminate(f"list_assertions() failed during adoption scan: {exc}") from exc
    for aid in ids:
        try:
            a = read(client, account, CONTRACT, "get_assertion", [aid])
        except Exception as exc:
            raise AdoptionIndeterminate(
                f"get_assertion({aid}) failed during adoption scan: {exc}") from exc
        if (str(a.get("statement", "")).strip() == STATEMENT
                and str(a.get("asserter", "")).lower() == ASSERTER.lower()
                and not any(str(aid).lower().startswith(p.lower())
                            for p in BASELINE_ASSERTION_PREFIXES)):
            matches.append((aid, a))
    return matches


def matching_assertions(client, account) -> list:
    """Find this proof's assertion in finalized state, never by list position."""
    return _matching_assertions(client, account, final_read)


def matching_assertions_nonfinal(client, account) -> list:
    """Find an ACCEPTED swear result solely so its deadline can be challenged in time."""
    return _matching_assertions(client, account, nonfinal_read)


class AdoptionRefused(Exception):
    """The chain is readable but adoption would be ambiguous or unsafe."""


class AdoptionIndeterminate(Exception):
    """A required adoption read failed; never treat that as no assertion."""


def adoption_preflight(client, account, state, requested_aid=None,
                       allow_absent=False, matching_fn=None,
                       permitted_accepted_tx=None):
    """Central gate for automatic and manual assertion adoption.

    Adoption is valid only when exactly one assertion matches this proof and every prior
    swear is either terminally incapable of execution or FINALIZED after the same fresh
    scan. The sole exception is one explicitly named ACCEPTED swear when the caller uses
    the non-final challenge-deadline path. All other in-flight statuses remain blockers.
    """
    if matching_fn is None:
        matching_fn = matching_assertions
    statuses = []
    for rec in all_known_submissions(state):
        status, code = gen_tx_status(client, rec["gen_tx"])
        statuses.append((rec, status, code, execution_outcome(status)))
    try:
        matches = matching_fn(client, account)
    except AdoptionIndeterminate:
        raise

    def blocks_adoption(entry):
        rec, status, _code, outcome = entry
        tx = str(rec["gen_tx"])
        if (permitted_accepted_tx and tx.lower() == permitted_accepted_tx.lower()
                and status == "ACCEPTED"):
            return False
        if status == "FINALIZED":
            # A finalized peer is harmless for ordinary durable adoption, but it cannot
            # establish which transaction created an ACCEPTED assertion unless a prior
            # no-match scan durably reconciled that peer before the target swear.
            return bool(permitted_accepted_tx and not is_finalized_no_effect(state, tx))
        return outcome != WILL_NOT_EXECUTE

    if not matches and allow_absent:
        blockers = [x for x in statuses if blocks_adoption(x)]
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
    blockers = [x for x in statuses if blocks_adoption(x)]
    if blockers:
        details = ", ".join(f"{x[0]['gen_tx']}={x[1]}" for x in blockers)
        raise AdoptionRefused(
            "a matching assertion exists but another prior submission may have created "
            f"it or may still create a second assertion: {details}")
    return aid, assertion


def adopt_assertion(state: dict, aid: str, assertion: dict) -> str:
    """Persist a discovered assertion and reconstruct completed stages from chain."""
    status = assertion.get("status")
    state["assertion_id"] = aid
    state["adopted"] = True
    # An adoption scan proves assertion identity, not which historical swear created it.
    # Keep that distinction explicit; never manufacture a transaction relationship.
    existing_swear = state.get("swear_tx")
    if not (is_tx_id(existing_swear)
            and state.get("swear_provenance") == "EXACT_PROVEN"):
        state.pop("swear_tx", None)
        state["swear_provenance"] = "UNBOUND_ADOPTED_ASSERTION"

    if status in ("RESOLVED_TRUE", "RESOLVED_FALSE", "RESOLVED_UNRESOLVABLE"):
        state["expected_payout"] = int(assertion.get("payout_challenger", 0))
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


def stage_submission_ids(state: dict, stage: str) -> list:
    """All persisted GenLayer ids for one stage, preserving submission order."""
    txs = list(state.get("submissions", {}).get(stage, []))
    for key in (f"{stage}_tx", f"{stage}_tx_unverified"):
        legacy = state.get(key)
        if legacy and str(legacy).startswith("0x") and legacy not in txs:
            txs.append(legacy)
    return txs


def finalized_stage_submission(client, state: dict, stage: str):
    """Return the latest actual stage id proven FINALIZED, else None."""
    finalized = []
    for tx in stage_submission_ids(state, stage):
        status, _ = gen_tx_status(client, tx)
        if status == "FINALIZED":
            finalized.append(tx)
    return finalized[-1] if finalized else None


def latest_stage_submission(state: dict, stage: str):
    """Return the newest persisted submission id for a stage, if any."""
    ids = stage_submission_ids(state, stage)
    return ids[-1] if ids else None


def recorded_swear_ids(state: dict) -> list:
    """All swear IDs durably recorded by this runner, excluding hard-coded history."""
    ids = []
    for tx in (list(state.get("submitted_swears", []))
               + list(state.get("submissions", {}).get("swear", []))):
        tx = str(tx)
        if tx not in ids:
            ids.append(tx)
    return ids


def finalized_no_effect_record(state: dict, tx) -> dict:
    """Return durable finalized/no-effect evidence for one swear, if present."""
    return state.get("swear_reconciliation", {}).get(str(tx).lower(), {})


def is_finalized_no_effect(state: dict, tx) -> bool:
    record = finalized_no_effect_record(state, tx)
    return (record.get("contract", "").lower() == CONTRACT.lower()
            and record.get("status") == "FINALIZED"
            and record.get("effect") == "NO_MATCHING_ASSERTION")


def persist_finalized_no_effect(client, state: dict, txs) -> bool:
    """Persist a finalized/no-match reconciliation after the caller's durable scan."""
    reconciliation = state.setdefault("swear_reconciliation", {})
    for tx in txs:
        status, _ = gen_tx_status(client, tx)
        if status != "FINALIZED":
            print(f"ERROR: cannot record no-effect reconciliation; {tx} is now {status}")
            return False
        reconciliation[str(tx).lower()] = {
            "contract": CONTRACT,
            "status": "FINALIZED",
            "effect": "NO_MATCHING_ASSERTION",
        }
    save_state(state)
    return True


def exact_swear_peer_blockers(client, state: dict, target_tx) -> list:
    """Peers that prevent binding one assertion to the exact target swear."""
    blockers = []
    target = str(target_tx).lower()
    for rec in all_known_submissions(state):
        tx = str(rec["gen_tx"])
        if tx.lower() == target:
            continue
        status, code = gen_tx_status(client, tx)
        outcome = execution_outcome(status)
        if status == "FINALIZED":
            if not is_finalized_no_effect(state, tx):
                blockers.append((tx, status, code, "FINALIZED_UNRECONCILED"))
        elif outcome != WILL_NOT_EXECUTE:
            blockers.append((tx, status, code, outcome))
    return blockers


def sole_recoverable_accepted_swear(client, state: dict):
    """Return one exact recorded ACCEPTED swear when every peer is non-blocking."""
    accepted = []
    blocking = []
    for tx in recorded_swear_ids(state):
        status, code = gen_tx_status(client, tx)
        outcome = execution_outcome(status)
        if status == "ACCEPTED":
            accepted.append(tx)
        elif status != "FINALIZED" and outcome != WILL_NOT_EXECUTE:
            blocking.append((tx, status, code, outcome))
    if blocking:
        print("ERROR: recorded swear submission(s) remain unresolved:")
        for tx, status, code, outcome in blocking:
            print(f"  {tx}: {status} (code {code}) -> {outcome}")
        return None
    if len(accepted) != 1:
        print(f"ERROR: accepted-swear recovery requires exactly one recorded ACCEPTED id; "
              f"found {len(accepted)}")
        return None
    peer_blockers = exact_swear_peer_blockers(client, state, accepted[0])
    if peer_blockers:
        print("ERROR: accepted swear cannot be bound while peer submissions are unresolved:")
        for tx, status, code, outcome in peer_blockers:
            print(f"  {tx}: {status} (code {code}) -> {outcome}")
        return None
    return accepted[0]


def exact_challenged_assertion(assertion: dict, allowed_statuses) -> bool:
    """Validate the N4 identity and challenger binding for a stage prerequisite."""
    return (
        str(assertion.get("statement", "")).strip() == STATEMENT
        and str(assertion.get("asserter", "")).lower() == ASSERTER.lower()
        and str(assertion.get("challenger", "")).lower() == CHALLENGER.lower()
        and assertion.get("status") in allowed_statuses
    )


def finalized_challenge_state(client, account, state: dict, allowed_statuses):
    """Require finalized swear + challenge IDs and finalized assertion identity/state.

    The ACCEPTED path may temporarily keep `*_unverified` fields, but no stage after
    challenge may consume those fields. This helper is the single finality gate for
    resolve, claim, delivery, attestation, and verification.
    """
    aid = state.get("assertion_id")
    if not aid:
        unverified_aid = state.get("assertion_id_unverified")
        swear_candidate = state.get("swear_tx_unverified")
        if unverified_aid and swear_candidate:
            promoted = promote_finalized_swear(
                client, account, state, swear_candidate, unverified_aid)
            if promoted:
                aid = promoted[0]
    if not aid:
        print("ERROR: assertion is not finalized/adopted yet; refusing to continue")
        return None
    swear_tx = state.get("swear_tx")
    if not is_tx_id(swear_tx):
        print("ERROR: assertion has no exact proven swear transaction; provenance is unbound")
        return None
    swear_status, swear_code = gen_tx_status(client, swear_tx)
    if swear_status != "FINALIZED":
        print(f"ERROR: exact swear {swear_tx} is {swear_status} (code {swear_code}), not FINALIZED")
        return None
    if is_finalized_no_effect(state, swear_tx):
        print("ERROR: exact swear is reconciled as FINALIZED with no assertion effect")
        return None
    peer_blockers = exact_swear_peer_blockers(client, state, swear_tx)
    if peer_blockers:
        print("ERROR: exact swear provenance is blocked by peer submissions:")
        for tx, status, code, outcome in peer_blockers:
            print(f"  {tx}: {status} (code {code}) -> {outcome}")
        return None
    challenge_tx = finalized_stage_submission(client, state, "challenge")
    if not challenge_tx:
        print("ERROR: swear and challenge submissions must both be FINALIZED before this stage")
        return None
    unresolved_challenges = stage_submission_blockers(
        client, state, "challenge", finalized_no_effect=True)
    if unresolved_challenges:
        print("ERROR: another recorded challenge submission remains unresolved:")
        for tx, status, code, outcome in unresolved_challenges:
            print(f"  {tx}: {status} (code {code}) -> {outcome}")
        return None
    try:
        _, assertion = adoption_preflight(
            client, account, state, requested_aid=aid)
    except (AdoptionRefused, AdoptionIndeterminate) as exc:
        print(f"ERROR: finalized assertion/challenge preflight failed: {exc}")
        return None
    if not exact_challenged_assertion(assertion, allowed_statuses):
        print("ERROR: finalized assertion identity/status/challenger does not prove N4 challenge")
        return None
    state["swear_provenance"] = "EXACT_PROVEN"
    state["challenge_tx"] = challenge_tx
    state.pop("swear_tx_unverified", None)
    state.pop("challenge_tx_unverified", None)
    save_state(state)
    return assertion


def stage_submission_blockers(client, state: dict, stage: str,
                              finalized_no_effect=False) -> list:
    """Return persisted submissions that are not proven unable to execute."""
    blockers = []
    for tx in stage_submission_ids(state, stage):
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


def swear_preflight(client, account, state=None) -> int:
    """Refuse to submit a swear while any prior submission could still execute.

    This is the guard that was missing. The failure it prevents is not a wasted bond, it
    is an AMBIGUOUS PROOF: two assertions with the same statement and asserter, one of
    which the state file knows about, with no way to tell from the contract which
    submission produced which. A proof that cannot name its own transaction is not a proof.

    Fails closed. Unreachable node, unrecognised status, anything unfamiliar -> refuse.
    """
    if state is None:
        state = load_state()
    subs = all_known_submissions(state)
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
            finalized_ids = [rec["gen_tx"] for rec, _, _ in finalized]
            if not persist_finalized_no_effect(client, state, finalized_ids):
                print("  reconciliation changed during persistence; refusing a fresh swear")
                blocking.extend(finalized)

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


def persist_unverified_swear(state: dict, tx, aid: str) -> None:
    """Record the ACCEPTED assertion identity without promoting it as durable state."""
    state["swear_tx_unverified"] = str(tx)
    state["assertion_id_unverified"] = str(aid)
    save_state(state)


def promote_finalized_swear(client, account, state: dict, tx, requested_aid=None):
    """Promote an exact swear only after FINALIZED plus finalized assertion readback."""
    if not is_tx_id(tx):
        print("ERROR: cannot promote a non-transaction swear provenance marker")
        return None
    if str(tx).lower() not in {item.lower() for item in recorded_swear_ids(state)}:
        print("ERROR: cannot promote a swear absent from the persisted submission ledger")
        return None
    status, _ = gen_tx_status(client, tx)
    if status != "FINALIZED":
        return None
    if is_finalized_no_effect(state, tx):
        print(f"ERROR: {tx} is already reconciled as FINALIZED with no assertion effect")
        return None
    peer_blockers = exact_swear_peer_blockers(client, state, tx)
    if peer_blockers:
        print("ERROR: cannot establish exact swear/assertion identity; peer evidence blocks:")
        for peer, peer_status, code, outcome in peer_blockers:
            print(f"  {peer}: {peer_status} (code {code}) -> {outcome}")
        return None
    try:
        candidate = adoption_preflight(
            client, account, state, requested_aid=requested_aid)
    except (AdoptionRefused, AdoptionIndeterminate) as exc:
        print(f"ERROR: finalized swear adoption is unsafe: {exc}")
        return None
    if not candidate:
        return None
    aid, assertion = candidate
    state["swear_tx"] = str(tx)
    state["swear_provenance"] = "EXACT_PROVEN"
    state["assertion_id"] = str(aid)
    state.pop("swear_tx_unverified", None)
    state.pop("assertion_id_unverified", None)
    save_state(state)
    return aid, assertion


def recover_finalized_swear_candidate(client, account, state: dict,
                                      requested_aid=None):
    """Recover one persisted FINALIZED swear before challenge, proving its identity.

    A unique assertion is attributable to this transaction only when every other
    finalized peer already has durable no-match reconciliation. With no matching
    assertion, the target itself is recorded as finalized/no-effect so a later fresh
    swear can be considered safely.
    """
    recorded = recorded_swear_ids(state)
    finalized = []
    blocking = []
    for tx in recorded:
        status, code = gen_tx_status(client, tx)
        outcome = execution_outcome(status)
        if status == "FINALIZED" and not is_finalized_no_effect(state, tx):
            finalized.append(tx)
        elif status != "FINALIZED" and outcome != WILL_NOT_EXECUTE:
            blocking.append((tx, status, code, outcome))
    if blocking:
        print("ERROR: persisted swear submission(s) remain unresolved:")
        for tx, status, code, outcome in blocking:
            print(f"  {tx}: {status} (code {code}) -> {outcome}")
        return None
    if len(finalized) != 1:
        print("ERROR: finalized-before-challenge recovery requires exactly one "
              f"unreconciled FINALIZED swear; found {len(finalized)}")
        return None
    target = finalized[0]
    try:
        matches = matching_assertions(client, account)
    except (AdoptionRefused, AdoptionIndeterminate) as exc:
        print(f"ERROR: finalized swear recovery scan failed: {exc}")
        return None
    if not matches:
        all_finalized = []
        for rec in all_known_submissions(state):
            status, _ = gen_tx_status(client, rec["gen_tx"])
            if status == "FINALIZED":
                all_finalized.append(rec["gen_tx"])
        if persist_finalized_no_effect(client, state, all_finalized):
            print(f"finalized swear {target} reconciled with no matching assertion")
        return None
    if len(matches) != 1:
        print(f"ERROR: finalized swear recovery found {len(matches)} matching assertions")
        return None
    aid, assertion = matches[0]
    if requested_aid is not None and aid.lower() != requested_aid.lower():
        print(f"ERROR: finalized swear recovery found {aid}, not adopted {requested_aid}")
        return None
    if assertion.get("status") != "PENDING":
        print(f"ERROR: recovered finalized assertion is {assertion.get('status')}, "
              "expected PENDING before challenge")
        return None
    peer_blockers = exact_swear_peer_blockers(client, state, target)
    if peer_blockers:
        print("ERROR: finalized swear cannot be bound while peer submissions are unresolved:")
        for tx, status, code, outcome in peer_blockers:
            print(f"  {tx}: {status} (code {code}) -> {outcome}")
        return None
    state["swear_tx"] = target
    state["swear_provenance"] = "EXACT_PROVEN"
    state["assertion_id"] = aid
    state.pop("swear_tx_unverified", None)
    state.pop("assertion_id_unverified", None)
    save_state(state)
    return aid, assertion, True


def challenge_candidate(client, account, state: dict):
    """Return the assertion view allowed to authorize a challenge, or fail closed.

    A finalized swear uses finalized state. The one bounded exception is the exact newest
    persisted swear in ACCEPTED: it may use latest-nonfinal to avoid burning the contract
    challenge deadline. No other stage receives this non-final view.
    """
    aid = state.get("assertion_id")
    if aid:
        swear_tx = state.get("swear_tx")
        if not is_tx_id(swear_tx):
            recovered = recover_finalized_swear_candidate(
                client, account, state, requested_aid=aid)
            if recovered:
                return recovered
            print("ERROR: adopted assertion has unbound swear provenance; refusing challenge")
            return None
        promoted = promote_finalized_swear(client, account, state, swear_tx, aid)
        if not promoted:
            print("ERROR: exact persisted swear cannot be proven as the assertion creator")
            return None
        final_aid, assertion = promoted
        return final_aid, assertion, True

    aid = state.get("assertion_id_unverified")
    swear_tx = state.get("swear_tx_unverified") or latest_stage_submission(state, "swear")
    recovering_without_aid = not aid
    if recovering_without_aid:
        observed = [(tx, gen_tx_status(client, tx)[0]) for tx in recorded_swear_ids(state)]
        if any(status == "ACCEPTED" for _, status in observed):
            swear_tx = sole_recoverable_accepted_swear(client, state)
            if not swear_tx:
                print("The swear ledger was preserved; reconcile it before challenging.")
                return None
        elif any(status == "FINALIZED" and not is_finalized_no_effect(state, tx)
                 for tx, status in observed):
            return recover_finalized_swear_candidate(client, account, state)
        else:
            print("ERROR: no exact ACCEPTED or unreconciled FINALIZED swear is recoverable")
            print("The swear ledger was preserved; reconcile it before challenging.")
            return None
    if not swear_tx:
        print("ERROR: no persisted swear submission; run 'swear' first")
        return None
    status, code = gen_tx_status(client, swear_tx)
    if status == "FINALIZED":
        promoted = promote_finalized_swear(client, account, state, swear_tx, aid)
        if not promoted:
            print("ERROR: swear finalized but the exact assertion is absent or ambiguous")
            return None
        final_aid, assertion = promoted
        return final_aid, assertion, True
    if status != "ACCEPTED":
        print(f"ERROR: swear {swear_tx} is {status} (code {code}), not ACCEPTED/FINALIZED")
        print("The persisted swear/assertion IDs were preserved; reconcile before retrying.")
        return None
    try:
        candidate = adoption_preflight(
            client, account, state, requested_aid=aid if aid else None,
            matching_fn=matching_assertions_nonfinal,
            permitted_accepted_tx=str(swear_tx),
        )
    except (AdoptionRefused, AdoptionIndeterminate) as exc:
        print(f"ERROR: ACCEPTED swear discovery is unsafe: {exc}")
        return None
    found_aid, assertion = candidate
    if assertion.get("status") != "PENDING":
        print(f"ERROR: ACCEPTED assertion is {assertion.get('status')}, expected PENDING")
        return None
    status_after_scan, code_after_scan = gen_tx_status(client, swear_tx)
    if status_after_scan == "FINALIZED":
        promoted = promote_finalized_swear(client, account, state, swear_tx, found_aid)
        if not promoted:
            print("ERROR: swear finalized during recovery but durable adoption failed")
            return None
        final_aid, final_assertion = promoted
        return final_aid, final_assertion, True
    if status_after_scan != "ACCEPTED":
        print(f"ERROR: swear changed to {status_after_scan} (code {code_after_scan}) "
              "during ACCEPTED recovery; refusing non-final assertion evidence")
        return None
    if recovering_without_aid:
        persist_unverified_swear(state, swear_tx, found_aid)
        print(f"recovered unverified assertion {found_aid} from ACCEPTED swear {swear_tx}")
    return found_aid, assertion, False


def challenge_deadline_safe(assertion: dict) -> bool:
    """Require explicit wall-clock headroom before risking the challenger bond."""
    try:
        deadline = int(assertion["challenge_deadline_ts"])
    except (KeyError, TypeError, ValueError):
        print("ERROR: assertion has no valid challenge_deadline_ts; refusing challenge")
        return False
    remaining = deadline - int(time.time())
    print(f"challenge deadline headroom: {remaining}s "
          f"(required >= {CHALLENGE_SAFETY_HEADROOM_SECS}s)")
    if remaining < CHALLENGE_SAFETY_HEADROOM_SECS:
        print("ERROR: insufficient challenge deadline headroom; refusing challenger bond")
        return False
    return True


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
    unverified_aid = state.get("assertion_id_unverified")
    if aid:
        print(f"\nassertion id: {aid}")
        try:
            a = final_read(client, account, CONTRACT, "get_assertion", [aid])
            print(f"  status              : {a['status']}")
            print(f"  asserter_claimed    : {a.get('asserter_claimed')}")
            print(f"  asserter_pending    : {a.get('asserter_pending')}")
            print(f"  challenger_claimed  : {a.get('challenger_claimed')}")
            print(f"  challenger_pending  : {a.get('challenger_pending')}")
            print(f"  payout_challenger   : {a.get('payout_challenger')}  ({gen(a.get('payout_challenger', 0))})")
        except Exception as exc:
            print(f"  get_assertion failed: {exc}")
    elif unverified_aid:
        swear_tx = state.get("swear_tx_unverified") or latest_stage_submission(state, "swear")
        print(f"\nunverified assertion id: {unverified_aid}")
        print(f"unverified swear tx   : {swear_tx or 'NOT RECORDED'}")
        if swear_tx:
            status, code = gen_tx_status(client, swear_tx)
            print(f"  swear status        : {status} (code {code})")
            if status == "ACCEPTED":
                try:
                    a = nonfinal_read(client, account, CONTRACT, "get_assertion",
                                      [unverified_aid])
                    print(f"  assertion status    : {a.get('status')}")
                    print(f"  challenge deadline  : {a.get('challenge_deadline_ts')}")
                except Exception as exc:
                    print(f"  non-final assertion read failed: {exc}")
        print("  action              : rerun 'challenge' immediately")
    elif recorded_swear_ids(state):
        print("\npersisted swear submissions:")
        for tx in recorded_swear_ids(state):
            status, code = gen_tx_status(client, tx)
            suffix = ""
            if status == "ACCEPTED":
                suffix = " -- rerun 'challenge' immediately"
            elif status == "FINALIZED" and is_finalized_no_effect(state, tx):
                suffix = " -- reconciled no-effect; a fresh 'swear' may be preflighted"
            elif status == "FINALIZED":
                suffix = " -- rerun 'challenge' to adopt or reconcile no-effect"
            elif execution_outcome(status) != WILL_NOT_EXECUTE:
                suffix = " -- unresolved; rerun 'challenge' when ACCEPTED/FINALIZED"
            print(f"  {tx}: {status} (code {code}){suffix}")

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
    if swear_preflight(client, account, state) != 0:
        return 1

    tx = client.write_contract(address=CONTRACT, function_name="swear",
                               args=[STATEMENT, "WEB_EVENT", [SOURCE], "", ""], value=BOND)
    # First instruction after write_contract(): persist before printing or polling.
    record_submission(state, "swear", tx)
    print(f"swear tx: {tx}")

    # Swear is allowed to stop at ACCEPTED because the assertion's challenge window is
    # already running. Only the bounded challenge-discovery path may consume this view;
    # no payout or proof stage treats ACCEPTED as durable.
    result = poll(client, tx)
    print(f"  -> {result}")

    if result == "ACCEPTED":
        try:
            candidate = adoption_preflight(
                client, account, state,
                matching_fn=matching_assertions_nonfinal,
                permitted_accepted_tx=str(tx),
            )
        except (AdoptionRefused, AdoptionIndeterminate) as exc:
            print(f"ERROR: ACCEPTED swear cannot be safely discovered: {exc}")
            print(f"The swear id remains persisted in {STATE.name}; do not re-swear.")
            return 1
        if not candidate:
            print("ERROR: ACCEPTED swear produced no uniquely matching assertion yet.")
            print(f"The swear id remains persisted in {STATE.name}; do not re-swear.")
            return 1
        aid, assertion = candidate
        if assertion.get("status") != "PENDING":
            print(f"ERROR: ACCEPTED assertion is {assertion.get('status')}, expected PENDING")
            return 1
        persist_unverified_swear(state, tx, aid)
        print(f"unverified assertion id: {aid}")
        print("Run 'challenge' immediately; only that stage may use this ACCEPTED view.")
        return 0

    if result != "FINALIZED":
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
            print("Run 'challenge' now. It can recover this persisted swear when ACCEPTED")
            print("(using the bounded latest-nonfinal path) or when FINALIZED (using durable")
            print("peer-reconciled adoption), then submit the time-sensitive challenger bond.")
            print("PENDING, UNDETERMINED, unknown, or unreachable states fail closed while")
            print("preserving every id; use recover_n4.py for diagnosis and rerun challenge")
            print("before the deadline. Do not re-swear.")
        return 1

    promoted = promote_finalized_swear(client, account, state, tx)
    if promoted:
        aid, a = promoted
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

    ids = final_read(client, account, CONTRACT, "list_assertions", [""])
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

    candidate = challenge_candidate(client, account, state)
    if not candidate:
        return 1
    aid, a, _ = candidate
    if a["status"] == "CHALLENGED" or a["status"] in (
            "RESOLVED_TRUE", "RESOLVED_FALSE", "RESOLVED_UNRESOLVABLE"):
        verified = finalized_challenge_state(
            client, account, state,
            {"CHALLENGED", "RESOLVED_TRUE", "RESOLVED_FALSE", "RESOLVED_UNRESOLVABLE"},
        )
        if not verified:
            print("ERROR: challenge effect is visible but swear/challenge proof is not finalized")
            return 1
        next_stage = adopt_assertion(state, aid, verified)
        print("challenge already exists in durable state; no challenge sent")
        print(f"next stage: {next_stage}")
        return 0
    if a["status"] != "PENDING":
        print(f"ERROR: assertion status is {a['status']}, expected PENDING")
        return 1
    if not challenge_deadline_safe(a):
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
    state["challenge_tx_unverified"] = str(tx)
    save_state(state)
    print(f"challenge tx: {tx}")
    result = poll(challenger_client, tx, finalized_only=True)
    print(f"  -> {result}")

    if result != "FINALIZED":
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

    # Both transactions and the exact challenger binding must now be durable. The swear
    # can still lag even though challenge finalized, so this may intentionally stop and
    # let a later invocation reconcile rather than promote partial success.
    verified = finalized_challenge_state(client, account, state, {"CHALLENGED"})
    if not verified:
        print("ERROR: challenge finalized but finalized swear/assertion state is incomplete")
        return 1
    print(f"assertion is durably CHALLENGED by {verified.get('challenger')}")
    return 0


def resolve_stage() -> int:
    client, account = get_client()
    state = load_state()

    aid = state.get("assertion_id")
    if not aid:
        print("ERROR: no assertion_id; run earlier stages first")
        return 1
    a = finalized_challenge_state(
        client, account, state, {"CHALLENGED"} | RESOLVED_ASSERTION_STATUSES)
    if not a:
        return 1
    if a["status"] in ("RESOLVED_TRUE", "RESOLVED_FALSE", "RESOLVED_UNRESOLVABLE"):
        finalized_tx = finalized_stage_submission(client, state, "resolve")
        if not finalized_tx:
            print("ERROR: resolution effect is visible but no submitted resolve is FINALIZED")
            return 1
        next_stage = adopt_assertion(state, aid, a)
        state["resolve_tx"] = finalized_tx
        save_state(state)
        print(f"resolution already exists in durable state; no resolve sent")
        print(f"next stage: {next_stage}")
        return 0
    if a["status"] != "CHALLENGED":
        print(f"ERROR: assertion status is {a['status']}, expected CHALLENGED")
        return 1
    if refuse_stage_resubmit(client, state, "resolve", a):
        return 1

    print(f"resolving {aid} (live web + consensus)")
    print(f"statement: {STATEMENT!r}")
    print(f"source   : {SOURCE}")
    print("This will take ~60-120s for consensus to finalize...")

    tx = client.write_contract(address=CONTRACT, function_name="resolve", args=[aid])
    record_submission(state, "resolve", tx)
    print(f"resolve tx: {tx}")
    result = poll(client, tx, secs=180, finalized_only=True)
    print(f"  -> {result}")

    # resolve() takes no bond, so a retry costs only gas -- but it is NOT free of
    # consequence: a resolve that is merely undecided may still execute and settle the
    # assertion, and a second resolve racing it would have this stage record a tx id that
    # did not produce the settlement it claims. Verify from chain before retrying.
    if result != "FINALIZED":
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

    a = final_read(client, account, CONTRACT, "get_assertion", [aid])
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

    a = finalized_challenge_state(client, account, state, RESOLVED_ASSERTION_STATUSES)
    if not a:
        return 1
    if a["status"] not in ("RESOLVED_TRUE", "RESOLVED_FALSE", "RESOLVED_UNRESOLVABLE"):
        print(f"ERROR: assertion not resolved (status={a['status']})")
        return 1
    if a.get("label") != "FALSE":
        print(f"ERROR: label is {a.get('label')}, expected FALSE")
        return 1
    if a.get("challenger_pending") or a.get("challenger_claimed"):
        finalized_tx = finalized_stage_submission(client, state, "claim")
        if not finalized_tx:
            print("ERROR: claim effect is visible but no submitted claim is FINALIZED")
            return 1
        next_stage = adopt_assertion(state, aid, a)
        state["claim_tx"] = finalized_tx
        save_state(state)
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
    result = poll(challenger_client, tx, finalized_only=True)
    print(f"  -> {result}")

    if result != "FINALIZED":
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

    a = final_read(client, account, CONTRACT, "get_assertion", [aid])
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
    if account.address.lower() != ASSERTER.lower():
        print(f"ERROR: must run as asserter/relayer {ASSERTER}, got {account.address}")
        return 1
    if not finalized_challenge_state(
            client, account, state, RESOLVED_ASSERTION_STATUSES):
        return 1

    # An irreversible L1 payout is permitted only after the actual claim submission is
    # FINALIZED. ACCEPTED plus visible latest-nonfinal state is never sufficient.
    finalized_claim = finalized_stage_submission(client, state, "claim")
    if not finalized_claim:
        print("ERROR: no submitted claim_challenger transaction is FINALIZED; refusing delivery")
        return 1
    state["claim_tx"] = finalized_claim
    save_state(state)

    # Re-read the exact obligation from finalized contract state after proving claim
    # finality. This is the only state allowed to authorize the L1 send.
    a = final_read(client, account, CONTRACT, "get_assertion", [aid])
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
    if not finalized_challenge_state(
            client, account, state, RESOLVED_ASSERTION_STATUSES):
        return 1
    # Re-derive EVERY fact from chain before attesting. The cached balance delta is used
    # only as a corroborating check when it exists: a delivery recovered after a crash has
    # no before-balance, and refusing to attest a genuine, mined, matching transfer merely
    # because a local number is missing would strand a real payout as permanently
    # unattestable. Chain is the authority; state is a note-to-self.
    relayer_client = create_client(chain=testnet_bradbury, account=account)
    a = final_read(client, account, CONTRACT, "get_assertion", [aid])
    if (a.get("challenger_claimed") and not a.get("challenger_pending")
            and str(a.get("delivery_ref") or "").lower() == tx_hash.lower()):
        finalized_attest = finalized_stage_submission(client, state, "attest")
        if not finalized_attest:
            print("ERROR: attestation effect is visible but no confirm_delivery tx is FINALIZED")
            return 1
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
        state["attest_tx"] = finalized_attest
        state.pop("attest_tx_unverified", None)
        save_state(state)
        print("attestation already present in durable state; no attest sent")
        return 0
    if refuse_stage_resubmit(client, state, "attest", a, delivery_tx=tx_hash):
        return 1

    # Older state files promoted `attest_tx` before durable readback. When finalized
    # state still proves NO_EFFECT, classify every recorded id above. Only after all are
    # FINALIZED/no-effect or terminal/no-effect may the legacy success marker be
    # demoted and one retry proceed; ACCEPTED/UNDETERMINED/unknown remain blockers.
    legacy_attest = state.get("attest_tx")
    if legacy_attest:
        submissions = state.setdefault("submissions", {}).setdefault("attest", [])
        if is_tx_id(legacy_attest) and legacy_attest not in submissions:
            submissions.append(legacy_attest)
        state["attest_tx_unverified"] = legacy_attest
        state.pop("attest_tx", None)
        save_state(state)
        print(f"legacy attest_tx {legacy_attest} reconciled as durable no-effect; retrying")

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

    a = final_read(client, account, CONTRACT, "get_assertion", [aid])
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
    result = poll(client, atx, finalized_only=True)
    print(f"  -> {result}")
    if result != "FINALIZED":
        print("Attestation submission remains recorded but is not durable success.")
        return 1

    for _ in range(5):
        time.sleep(2)
        a = final_read(client, account, CONTRACT, "get_assertion", [aid])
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
    attest_tx = state.get("attest_tx")
    if not is_tx_id(attest_tx):
        print("ERROR: verify requires an actual confirm_delivery transaction id")
        return 1
    if not finalized_challenge_state(
            client, account, state, RESOLVED_ASSERTION_STATUSES):
        return 1
    attest_status, _ = gen_tx_status(client, attest_tx)
    if attest_status != "FINALIZED":
        print(f"ERROR: confirm_delivery {attest_tx} is {attest_status}, not FINALIZED")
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
        a = final_read(client, account, CONTRACT, "get_assertion", [aid])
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
