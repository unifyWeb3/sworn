#!/usr/bin/env python
"""READ-ONLY recovery probe and watch for RESUBMISSION-AUDIT N4.

Sends nothing, signs nothing, writes no files, prints no key material. Every
number below comes from the chain via raw RPC / gen_call.

Purpose:
  * reconcile the stalled `swear` (baseline was count=2, custodied 0.06 GEN)
  * watch three stalled GenLayer tx ids until each resolves
  * detect when exactly one matching assertion appears, for `adopt`

Modes:
  python scripts/recover_n4.py              # full probe snapshot
  python scripts/recover_n4.py watch        # poll until ready to adopt
  python scripts/recover_n4.py watch --once # single iteration, exit status
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _gl import get_client, raw_read, gen_tx_status, execution_outcome  # noqa: E402
from _gl import MAY_STILL_EXECUTE, WILL_NOT_EXECUTE  # noqa: E402

ADDRESS = "0x74Cd8e753E970D2D70Bfca46068e10CEEb6d9B99"
MAIN = "0x3211d1419709682b81c53CC51cb63622E25488d3"
CHALLENGER = "0xF7f8eD86C8b528859d1923046e3c4efC5Eb80009"
STATEMENT = "The Eiffel Tower is located in London, United Kingdom."

BASELINE_COUNT = 2
BASELINE_PREFIXES = ("0x468f654c", "0x11e1fa790")

# The legacy unconfirmed relay-state entry, verified before anything attests it.
LEGACY_AID = "0xa41654eaa92481baabbdc13c216cc9e5dada99655f089dc8c9b5519fd0561bc5"
LEGACY_TX = "0x4d55760e3b4bf12ff4a8413f1604d772b1825679d67d7b75001682de07c87980"
EXPECTED_TO = CHALLENGER
EXPECTED_VALUE = 39000000000000000  # 0.039 GEN

# Retained under its original name for the probe body below.
STALLED_STATEMENT = STATEMENT

# The three GenLayer tx ids submitted during the 2026-08-05 validator stall.
STALLED_SWEARS = [
    {"gen_tx": "0xea0f0769fe0fdae4333b32512da736b9369fdd3245cef00cd0363e14f597feac",
     "evm_tx": "0xf9813fb60b4c5dc94479341f425b53aef6c6ac2a28585809af099a9b132ff153",
     "observed": "Finalized, no GenVM execution, 0.02 GEN refunded"},
    {"gen_tx": "0x2e47f580a1170e68ca6b213baa48c1d09c457157cedbafeaa799771509e84d56",
     "evm_tx": "0x88c48252576a645f9d76777160c444739fe30e4230ee5838fc9a77aa30df38e8",
     "observed": "Undetermined, 0.02 GEN still held by consensus"},
    {"gen_tx": "0x568f3c0c539ceb55b7d43e69ff5f429cce7f30f4b591f0d02d7cd10b7b6ba89d",
     "evm_tx": "0x167a633137d011ffce951fa740ec024026bd56e76f9bd2661a968516e7c38ac6",
     "observed": "ReadyToFinalize, 0.02 GEN still held"},
]

SEP = "=" * 72


def compact_error(exc, limit=500):
    """Keep GenVM error payloads from burying the recovery verdict."""
    text = f"{type(exc).__name__}: {exc}"
    if len(text) > limit:
        return text[:limit] + "... [truncated]"
    return text


def gen(v):
    """wei -> GEN, tolerating str/int/None."""
    try:
        return f"{int(v) / 1e18:.6f} GEN"
    except (TypeError, ValueError):
        return f"<{v!r}>"


def safe_read(client, account, fn, args):
    """gen_call read that reports failure instead of aborting the whole probe."""
    try:
        return raw_read(client, account, ADDRESS, fn, args, "latest-final"), None
    except Exception as exc:
        return None, compact_error(exc)


def check_stalled_status(client) -> list:
    """Poll each stalled swear's GenLayer status, classify for retry-safety."""
    out = []
    for rec in STALLED_SWEARS:
        status, code = gen_tx_status(client, rec["gen_tx"])
        outcome = execution_outcome(status)
        out.append({
            "gen_tx": rec["gen_tx"],
            "evm_tx": rec["evm_tx"],
            "observed_at_submission": rec["observed"],
            "current_status": status,
            "status_code": code,
            "outcome": outcome,
        })
    return out


def find_matching_assertions(client, account) -> list:
    """Return assertion ids that match the stalled swear's statement and asserter."""
    ids, err = safe_read(client, account, "list_assertions", [""])
    if err:
        return None  # transport failure; caller must handle
    matches = []
    for aid in ids:
        if any(aid.lower().startswith(p.lower()) for p in BASELINE_PREFIXES):
            continue  # baseline assertion predating the proof
        a, err = safe_read(client, account, "get_assertion", [aid])
        if err or not a:
            return None  # partial scan is indeterminate, never an empty scan
        if (str(a.get("statement", "")).strip() == STATEMENT
                and str(a.get("asserter", "")).lower() == MAIN.lower()):
            matches.append((aid, a))
    return matches


def watch_mode(once=False) -> int:
    """Poll until exactly one matching assertion appears and all stalled swears resolve.

    Returns 0 when the assertion exists and nothing blocks adopting it, 1 otherwise.
    """
    client, account = get_client()
    iteration = 0
    while True:
        iteration += 1
        print(f"\n[{time.strftime('%H:%M:%S')}] iteration {iteration}")

        stalled = check_stalled_status(client)

        matches = find_matching_assertions(client, account)
        if matches is None:
            print("  INDETERMINATE: assertion scan was incomplete; will retry")
            if once:
                return 1
            time.sleep(30)
            continue

        # A submission blocks adoption only while it could still create an assertion we
        # have not yet seen. FINALIZED is MAY_STILL_EXECUTE in _gl.py on purpose -- that
        # classifier answers "may I retry?" with no chain lookup available, so it must
        # refuse to guess. Here we DO have the lookup, and _gl.py names it explicitly:
        # only a positive on-chain reconciliation may downgrade FINALIZED. Counting the
        # assertions is that reconciliation, so a decided submission stops blocking while
        # a genuinely undecided one (ReadyToFinalize, Pending, Accepted) still does.
        #
        # Without this, the third stalled swear finalizing would flip it from
        # ReadyToFinalize to FINALIZED -- still MAY_STILL_EXECUTE -- and watch mode would
        # wait forever on a condition that had already been satisfied.
        undecided = [s for s in stalled
                     if s["outcome"] != WILL_NOT_EXECUTE and s["current_status"] != "FINALIZED"]
        finalized = [s for s in stalled if s["current_status"] == "FINALIZED"]
        blocking = undecided

        print(f"  stalled swears: {len(undecided)} undecided, {len(finalized)} finalized, "
              f"{len(stalled) - len(undecided) - len(finalized)} terminal / {len(stalled)} total")
        for s in stalled:
            if s["outcome"] != WILL_NOT_EXECUTE:
                print(f"    {s['gen_tx'][:18]}... {s['current_status']} ({s['outcome']})")
        print(f"  matching assertions on chain: {len(matches)}")
        for aid, a in matches:
            print(f"    {aid} status={a.get('status')} asserter={a.get('asserter')}")

        if len(matches) == 1 and not blocking:
            aid, a = matches[0]
            print(f"\n{SEP}")
            print("READY TO ADOPT")
            print(SEP)
            print(f"  assertion id: {aid}")
            print(f"  status      : {a.get('status')}")
            print(f"  asserter    : {a.get('asserter')}")
            print(f"  bond        : {gen(a.get('bond'))}")
            print(f"  statement   : {a.get('statement')!r}")
            print("\nNo submission is still undecided, and exactly one matching assertion")
            print("exists -- so its lineage is unambiguous even though the runner never")
            print("recorded which submission created it. Run:")
            print(f"  .venv/bin/python scripts/n4_two_party_proof.py adopt {aid}")
            print("\nSeparately, and NOT resolved by adopting: bonds from the submissions")
            print("that did not create this assertion may still be held by consensus.")
            return 0

        if len(matches) > 1:
            print("\n!! More than one assertion matches the statement and asserter.")
            print("   The proof requires unambiguous lineage. Do not adopt any of them;")
            print("   this is a terminal condition requiring manual reconciliation.")
            return 1

        if not matches and not undecided:
            # Every submission is decided and none produced an assertion. Waiting longer
            # cannot change that, so say so rather than spin. This does NOT authorise a
            # resubmit -- swear_preflight() still refuses while any submission is
            # FINALIZED, and the outstanding bonds are a separate question from whether
            # an assertion exists.
            print(f"\n{SEP}")
            print("ALL SUBMISSIONS DECIDED, NO ASSERTION CREATED")
            print(SEP)
            print("  Nothing further will appear from these three submissions. There is")
            print("  no assertion to adopt.")
            print("\n  This is NOT clearance to swear again. Reconcile the outstanding")
            print("  bonds first, and re-read section 11 of the full probe:")
            print("    .venv/bin/python scripts/recover_n4.py")
            return 1

        if once:
            print("\n(--once mode: exiting after one iteration)")
            return 1

        time.sleep(30)


def rpc(client, method, params):
    """Raw JSON-RPC. Returns (result, error) -- never raises for 'not found'."""
    try:
        resp = client.provider.make_request(method=method, params=params)
    except Exception as exc:  # transport/SSL/etc
        return None, compact_error(exc)
    if isinstance(resp, dict) and resp.get("error"):
        return None, str(resp["error"])
    return (resp or {}).get("result"), None


def hexint(v):
    if v is None:
        return None
    if isinstance(v, int):
        return v
    try:
        return int(str(v), 16)
    except ValueError:
        return None


def account_report(client, label, address):
    """Print balance + both nonces. Returns (latest, pending) for later reasoning."""
    print(f"\n{label}: {address}")
    bal, err = rpc(client, "eth_getBalance", [address, "latest"])
    print(f"  balance        : {gen(hexint(bal)) if bal else f'UNAVAILABLE ({err})'}")
    out = {}
    for tag in ("latest", "pending"):
        n, err = rpc(client, "eth_getTransactionCount", [address, tag])
        n = hexint(n)
        out[tag] = n
        print(f"  nonce {tag:<7}: {n if n is not None else f'UNAVAILABLE ({err})'}")
    return out["latest"], out["pending"]


def main() -> int:
    client, account = get_client()
    print(SEP)
    print("SWORN N4 READ-ONLY RECOVERY PROBE (no writes, no transactions)")
    print(SEP)
    print("contract     :", ADDRESS)
    deployed = None
    dep = Path(__file__).resolve().parent.parent / "deploy" / "sworn.deployment.json"
    if dep.exists():
        deployed = json.loads(dep.read_text()).get("address")
    print("deploy json  :", deployed)
    if deployed and deployed.lower() != ADDRESS.lower():
        print("  !! deploy/sworn.deployment.json points at a DIFFERENT contract than the")
        print("     published address this probe targets. Reads below use the published one.")
    print("reader account:", account.address, "(reads only; no key material printed)")

    # ---- 1. params() ---------------------------------------------------
    print(f"\n{SEP}\n1. params()\n{SEP}")
    params, err = safe_read(client, account, "params", [])
    if err:
        print("  UNAVAILABLE:", err)
    else:
        for k in sorted(params):
            v = params[k]
            if k in ("custodied_balance", "protocol_fees", "min_bond"):
                print(f"  {k:<24}: {v}  ({gen(v)})")
            else:
                print(f"  {k:<24}: {v}")
        print(f"\n  custodied_balance -> {gen(params.get('custodied_balance'))} "
              f"(session baseline 0.060000 GEN)")

    # ---- 2. list_assertions() ------------------------------------------
    print(f"\n{SEP}\n2. list_assertions()\n{SEP}")
    ids, err = safe_read(client, account, "list_assertions", [""])
    # A failed read must NOT collapse to an empty list: "no assertions" and "could
    # not ask" lead to opposite conclusions in step 9, and only one of them is safe.
    ids_ok = err is None
    if err:
        print("  UNAVAILABLE:", err)
        ids = []
    else:
        print(f"  count = {len(ids)}   (session baseline count = {BASELINE_COUNT})")
        for i, aid in enumerate(ids):
            print(f"    [{i}] {aid}")

    # ---- 3. per-assertion detail ---------------------------------------
    print(f"\n{SEP}\n3. get_assertion() + dispute_summary() for each assertion\n{SEP}")
    records = {}
    assertion_reads_ok = True
    assertion_read_errors = []
    for i, aid in enumerate(ids):
        print(f"\n--- [{i}] {aid} ---")
        a, err = safe_read(client, account, "get_assertion", [aid])
        if err:
            assertion_reads_ok = False
            assertion_read_errors.append(f"get_assertion({aid}): {err}")
            print("  get_assertion UNAVAILABLE:", err)
        else:
            records[aid.lower()] = a
            for k in sorted(a):
                v = a[k]
                if k.startswith("payout") or k in ("bond", "challenge_bond", "protocol_fee"):
                    print(f"  {k:<24}: {v}  ({gen(v)})")
                else:
                    print(f"  {k:<24}: {str(v)[:200]}")
        d, err = safe_read(client, account, "dispute_summary", [aid])
        if err:
            assertion_reads_ok = False
            assertion_read_errors.append(f"dispute_summary({aid}): {err}")
        print("  dispute_summary:", f"UNAVAILABLE ({err})" if err else d)

    # ---- 4. the legacy assertion, in full ------------------------------
    print(f"\n{SEP}\n4. legacy assertion in full\n{SEP}")
    print("  aid:", LEGACY_AID)
    in_deployment = any(a.lower() == LEGACY_AID.lower() for a in ids)
    print("  present in list_assertions() of this deployment:", in_deployment)
    a, err = safe_read(client, account, "get_assertion", [LEGACY_AID])
    if err:
        print("  get_assertion UNAVAILABLE:", err)
        legacy = None
    else:
        legacy = a
        for k in sorted(a):
            v = a[k]
            if k.startswith("payout") or k in ("bond", "challenge_bond", "protocol_fee"):
                print(f"  {k:<24}: {v}  ({gen(v)})")
            else:
                print(f"  {k:<24}: {str(v)[:200]}")
    d, err = safe_read(client, account, "dispute_summary", [LEGACY_AID])
    print("  dispute_summary:", f"UNAVAILABLE ({err})" if err else d)

    # ---- 5 & 6. account state ------------------------------------------
    print(f"\n{SEP}\n5-6. account balances and nonces (latest + pending)\n{SEP}")
    nl, npd = account_report(client, "main / asserter / relayer", MAIN)
    account_report(client, "challenger / recipient   ", CHALLENGER)

    blk, _ = rpc(client, "eth_blockNumber", [])
    head = hexint(blk)
    print(f"\n  current block: {head if head is not None else 'UNAVAILABLE'}")

    # ---- 7 & 8. the cached delivery transaction ------------------------
    print(f"\n{SEP}\n7-8. legacy delivery transaction (chain lookup, not the state file)\n{SEP}")
    print("  tx:", LEGACY_TX)
    tx, tx_err = rpc(client, "eth_getTransactionByHash", [LEGACY_TX])
    rcpt, rc_err = rpc(client, "eth_getTransactionReceipt", [LEGACY_TX])
    print("  eth_getTransactionByHash :", "found" if tx else f"NOT FOUND ({tx_err or 'null'})")
    print("  eth_getTransactionReceipt:", "found" if rcpt else f"NOT FOUND ({rc_err or 'null'})")

    checks = {}
    if tx or rcpt:
        src = rcpt or {}
        status = hexint(src.get("status")) if rcpt else None
        blocknum = hexint((rcpt or tx or {}).get("blockNumber"))
        frm = (tx or rcpt or {}).get("from")
        to = (tx or rcpt or {}).get("to")
        value = hexint((tx or {}).get("value")) if tx else None

        print(f"\n  receipt status : {status if status is not None else 'UNKNOWN'}"
              f"   (1 = success)")
        print(f"  block number   : {blocknum if blocknum is not None else 'UNKNOWN (pending?)'}")
        if head is not None and blocknum is not None:
            print(f"  confirmations  : {head - blocknum}  (head {head})")
        else:
            print(f"  confirmations  : UNKNOWN (head={head}, block={blocknum})")
        print(f"  from           : {frm}")
        print(f"  to             : {to}")
        print(f"  value          : {value}  ({gen(value) if value is not None else 'UNKNOWN'})")

        checks["status==1"] = status == 1
        checks["mined (has block)"] = blocknum is not None
        checks[f"to == {EXPECTED_TO}"] = bool(to) and to.lower() == EXPECTED_TO.lower()
        checks[f"value == {EXPECTED_VALUE}"] = value == EXPECTED_VALUE
        checks[f"from == {MAIN}"] = bool(frm) and frm.lower() == MAIN.lower()

        print("\n  validation:")
        for k, v in checks.items():
            print(f"    [{'PASS' if v else 'FAIL'}] {k}")
    else:
        print("\n  Nothing to validate: the node has no record of this hash. A hash that")
        print("  exists only in scripts/.relay_state.json is NOT evidence that GEN moved.")

    # ---- 9. hunt for the stalled swear ---------------------------------
    print(f"\n{SEP}\n9. stalled-swear reconciliation\n{SEP}")
    print(f"  baseline count {BASELINE_COUNT} -> current count {len(ids)}")
    print(f"  looking for statement: {STALLED_STATEMENT!r}")
    print(f"  authored by          : {MAIN}")

    # Identify the stalled swear by its OWN evidence -- statement text, asserter and
    # count change -- not by a hard-coded list of ids to exclude. An allowlist of
    # "known" ids is only as complete as the session that wrote it: the first version
    # of this probe omitted a pre-existing assertion and reported it as the stalled
    # swear, which is a false positive that would have justified a wrong retry.
    matches = []
    if assertion_reads_ok:
        for aid in ids:
            a = records.get(aid.lower())
            if not a:
                continue
            stmt = str(a.get("statement", "")).strip()
            asserter = str(a.get("asserter", ""))
            if stmt == STALLED_STATEMENT and asserter.lower() == MAIN.lower():
                matches.append((aid, a))

    grew = len(ids) - BASELINE_COUNT
    if not ids_ok or not assertion_reads_ok:
        print("\n  INDETERMINATE: the assertion scan did not complete.")
        if not ids_ok:
            print("    list_assertions() failed")
        for err in assertion_read_errors:
            print(f"    {err}")
        print("  Do not infer assertion absence, adoption safety, or retry clearance.")
    elif matches:
        print(f"\n  FOUND {len(matches)} assertion(s) matching the stalled swear:")
        for aid, a in matches:
            print(f"\n    aid       : {aid}")
            print(f"      asserter  : {a.get('asserter')}")
            print(f"      bond      : {a.get('bond')}  ({gen(a.get('bond'))})")
            print(f"      status    : {a.get('status')}")
            print(f"      label     : {a.get('label')}")
            print(f"      created_ts: {a.get('created_ts')}")
            print(f"      challenger: {a.get('challenger') or '(none)'}")
            print(f"      chall_pend: {a.get('challenger_pending')}"
                  f"  chall_claimed: {a.get('challenger_claimed')}")
        print("\n  The swear DID land. Do not re-send it; resume from the stage that")
        print("  matches the status above.")
    elif grew > 0:
        print(f"\n  Count grew by {grew}, but no assertion carries the expected statement")
        print("  from the expected asserter. Something else was created -- inspect the")
        print("  full listing in section 3 before assuming anything about the swear.")
    else:
        # NOT "the swear was dropped". Absence of an assertion is absence of EVIDENCE,
        # not evidence of absence, and the two were conflated here before: a submission
        # sitting in ReadyToFinalize creates no assertion and shows no pending nonce, and
        # looks from this vantage point exactly like one that never happened. Three bonds
        # are outstanding because that inference was drawn once already.
        #
        # The only thing that settles it is the submission's own GenLayer status, which
        # section 11 reads directly. This section reports what it saw and defers.
        print("\n  NO MATCHING ASSERTION. No assertion in this deployment carries that")
        print("  statement from that asserter, and the count did not grow.")
        print("\n  This does NOT mean the swear was dropped. A submission awaiting")
        print("  consensus has created nothing yet and may still create it. Section 11")
        print("  below reads each submission's status, which is the only fact that")
        print("  distinguishes 'never happened' from 'has not happened yet'.")
        if npd is not None and nl is not None:
            if npd > nl:
                print(f"\n  !! nonce pending ({npd}) > latest ({nl}): a transaction is STILL")
                print("     queued from this account. Do NOT retry -- it may yet land.")
            else:
                # Deliberately not "no collision risk". The EVM nonce advances when the
                # transaction is MINED; GenLayer consensus runs afterwards. All three
                # stalled swears are mined with equal latest/pending nonces, and all
                # three are still outstanding. This line says nothing about them.
                print(f"\n  nonce latest == pending ({nl}): nothing is queued at the EVM")
                print("     layer. That is NOT a statement about GenLayer consensus --")
                print("     a mined transaction awaiting consensus advances the nonce and")
                print("     still holds its bond. See section 11.")
        if params is not None:
            cb = int(params.get("custodied_balance", 0))
            print(f"  custodied_balance {gen(cb)} -- compare to the 0.060000 GEN baseline;")
            print("  an unchanged figure means no bond has been absorbed into custody --")
            print("  which is NOT the same as the bonds having returned. A bond held by")
            print("  consensus for an undecided transaction is in neither place.")

    # ---- 10. classification --------------------------------------------
    print(f"\n{SEP}\n10. CLASSIFICATION (no state changed by this script)\n{SEP}")

    # A is the only verdict that authorises attestation, so it must carry the FULL
    # burden of proof: a valid transaction is necessary but nowhere near sufficient.
    # The first version of this probe validated the transfer in isolation and returned
    # A for a transaction belonging to a RETIRED deployment -- the assertion did not
    # exist on the published contract, so confirm_delivery() would have reverted.
    # Bucket E now names that case instead of mislabelling it as actionable.
    print("  assertion-side preconditions for bucket A:")
    a_present = LEGACY_AID.lower() in {i.lower() for i in ids}
    a_readable = legacy is not None
    role = "challenger"
    a_pending = bool(legacy.get(f"{role}_pending")) if legacy else False
    a_unclaimed = not bool(legacy.get(f"{role}_claimed")) if legacy else False
    a_recipient = (str(legacy.get(role, "")).lower() == EXPECTED_TO.lower()) if legacy else False
    a_amount = (int(legacy.get(f"payout_{role}", 0)) == EXPECTED_VALUE) if legacy else False
    for lbl, ok in (
        ("assertion present in list_assertions()", a_present),
        ("get_assertion() succeeded", a_readable),
        (f"{role}_pending is True", a_pending),
        (f"{role}_claimed is False", a_unclaimed),
        ("assertion recipient matches expected", a_recipient),
        ("assertion payout matches expected amount", a_amount),
    ):
        print(f"    [{'PASS' if ok else 'FAIL'}] {lbl}")
    assertion_ok = all((a_present, a_readable, a_pending, a_unclaimed, a_recipient, a_amount))
    tx_ok = bool(checks) and all(checks.values())

    # D takes precedence over B: a transport failure looks exactly like "absent" from
    # the outside, and mistaking one for the other is how a real payout gets attested
    # (or a phantom one does). Only a definitive null from a reachable node means absent.
    transport_failed = (params is None or not ids_ok or not assertion_reads_ok
                        or (tx_err is not None and "not found" not in str(tx_err).lower())
                        or (rc_err is not None and "not found" not in str(rc_err).lower()))
    if transport_failed:
        reasons = []
        if params is None:
            reasons.append("params() read failed")
        if not ids_ok:
            reasons.append("list_assertions() read failed")
        if not assertion_reads_ok:
            reasons.append("one or more per-assertion reads failed")
        if tx_err is not None and "not found" not in str(tx_err).lower():
            reasons.append(f"tx lookup errored: {tx_err}")
        if rc_err is not None and "not found" not in str(rc_err).lower():
            reasons.append(f"receipt lookup errored: {rc_err}")
        verdict = ("D: insufficient RPC information -- a required read failed for transport "
                   f"reasons rather than returning a definitive answer ({'; '.join(reasons)}). "
                   "Re-run before acting on anything above.")
    elif not tx and not rcpt:
        verdict = ("B: legacy transaction is ABSENT/UNMINED. The node has no record of "
                   f"{LEGACY_TX[:18]}... Do not attest it. The cached hash in "
                   "scripts/.relay_state.json must not be passed to confirm_delivery().")
    elif not tx_ok:
        failed = [k for k, v in checks.items() if not v]
        verdict = ("C: legacy transaction EXISTS but does NOT match expectations. Failing "
                   f"checks: {failed}. Do not attest it.")
    elif not assertion_ok:
        if not a_present or not a_readable:
            why = ("the assertion is ABSENT from this deployment -- it belongs to a retired "
                   "contract, so there is nothing here to attest")
        elif not a_pending or not a_unclaimed:
            why = (f"the assertion exists but {role} is not an open pending payout "
                   f"(pending={a_pending}, claimed={not a_unclaimed})")
        else:
            why = "the assertion's recipient/amount do not match this delivery"
        verdict = ("E: delivery transaction is VALID, but " + why + ". confirm_delivery() "
                   f"against {ADDRESS} would revert. Preserve the ledger record as "
                   "historical evidence; do NOT attest it and do NOT treat it as pending work.")
    else:
        verdict = ("A: legacy delivery is VALID and awaiting attestation -- assertion is live "
                   f"in this deployment with {role} pending and unclaimed, recipient and amount "
                   f"match, and the transfer is mined with status 1 from {MAIN} to {EXPECTED_TO} "
                   f"for {EXPECTED_VALUE} wei. All assertion-side and transaction-side checks pass.")
    print("\n  " + verdict)

    # ---- 11. the three stalled swear submissions -----------------------
    # This is the section that governs whether `swear` may ever run again. The
    # question is NOT "did consensus decide?" but "can this submission still
    # execute and create state?" -- FINALIZED answers the first and says nothing
    # about the second, which is exactly how three submissions got issued.
    print(f"\n{SEP}\n11. stalled swear submissions (2026-08-05 validator stall)\n{SEP}")
    stalled = check_stalled_status(client)
    # FINALIZED needs the contract scan above to answer the state question. When the
    # scan succeeded and found no matching assertion, finality is positive evidence
    # that the submission can no longer create one later. Bond disposition remains a
    # separate financial reconciliation and is deliberately not inferred here.
    blocking = [s for s in stalled
                if s["outcome"] != WILL_NOT_EXECUTE
                and not (ids_ok and assertion_reads_ok and matches == []
                         and s["current_status"] == "FINALIZED")]
    for s in stalled:
        print(f"\n  gen tx : {s['gen_tx']}")
        print(f"  evm tx : {s['evm_tx']}")
        print(f"  at submission : {s['observed_at_submission']}")
        print(f"  now           : {s['current_status']} (code {s['status_code']})")
        print(f"  retry-safety  : {s['outcome']}")
        if ids_ok and assertion_reads_ok and matches == [] and s["current_status"] == "FINALIZED":
            print("                  -> finalized + no matching assertion on deployment;")
            print("                     cannot create one later (bond refund not proven)")
        elif s["outcome"] == MAY_STILL_EXECUTE:
            print("                  -> may yet execute and create an assertion")
        elif s["outcome"] == WILL_NOT_EXECUTE:
            print("                  -> terminal, cannot create state (bond may still be held)")
        else:
            print("                  -> UNRECOGNISED; treated as dangerous, fail closed")

    print(f"\n  {len(blocking)} of {len(stalled)} submission(s) still block a resubmit.")
    if blocking:
        print("  `swear` MUST NOT be re-run. swear_preflight() will refuse.")
    else:
        print("  No submission remains capable of creating a matching assertion.")
        print("  A resubmit is no longer execution-blocked, but bond disposition is not")
        print("  proven by these reads; reconcile/accept that financial risk separately.")

    print(f"\n{SEP}")
    print("Probe complete. No transaction was sent, no file was written, no key printed.")
    print(SEP)
    return 0


def usage() -> int:
    print(__doc__)
    return 2


if __name__ == "__main__":
    argv = sys.argv[1:]
    if not argv:
        raise SystemExit(main())
    if argv[0] == "watch":
        raise SystemExit(watch_mode(once="--once" in argv))
    raise SystemExit(usage())
