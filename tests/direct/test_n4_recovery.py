"""Offline crash/restart tests for the staged N4 proof runner."""
import json
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parent.parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import n4_two_party_proof as n4  # noqa: E402
import recover_n4 as recovery  # noqa: E402

AID = "0xa41654eaa92481baabbdc13c216cc9e5dada99655f089dc8c9b5519fd0561bc5"
TX = "0x4d55760e3b4bf12ff4a8413f1604d772b1825679d67d7b75001682de07c87980"
ATX = "0xaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
CLAIM_TX = "0xcccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
ATX2 = "0xbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
SWEAR_TX = "0x1111111111111111111111111111111111111111111111111111111111111111"
CHALLENGE_TX = "0x2222222222222222222222222222222222222222222222222222222222222222"
OTHER_SWEAR_TX = "0x3333333333333333333333333333333333333333333333333333333333333333"
OTHER_AID = "0x4444444444444444444444444444444444444444444444444444444444444444"


def assertion(status="PENDING", pending=False, claimed=False, delivery_ref=""):
    return {
        "status": status,
        "statement": n4.STATEMENT,
        "asserter": n4.ASSERTER,
        "challenger": n4.CHALLENGER,
        "label": "FALSE" if status.startswith("RESOLVED") else "",
        "payout_challenger": 39_000_000_000_000_000,
        "challenger_pending": pending,
        "challenger_claimed": claimed,
        "delivery_ref": delivery_ref,
        "challenge_deadline_ts": 2_000_000_000,
    }


def assertion_reader(value):
    """Return a raw_read fake supporting finalized list scans and exact reads."""
    def read(client, account, addr, fn, args, *variant):
        return [AID] if fn == "list_assertions" else value
    return read


def reconciled_historical_swears():
    return {
        rec["gen_tx"].lower(): {
            "contract": n4.CONTRACT,
            "status": "FINALIZED",
            "effect": "NO_MATCHING_ASSERTION",
        }
        for rec in n4.KNOWN_SUBMITTED_SWEARS
    }


def proven_swear_state():
    """State fields proving SWEAR_TX is the exact finalized assertion creator."""
    return {
        "swear_tx": SWEAR_TX,
        "swear_provenance": "EXACT_PROVEN",
        "swear_reconciliation": reconciled_historical_swears(),
    }


class Account:
    address = n4.ASSERTER


class ChallengerAccount:
    address = n4.CHALLENGER


class Receipt:
    status = 1
    blockNumber = 123


class Client:
    def __init__(self):
        self.write_calls = []
        self.w3 = type("W3", (), {
            "eth": type("Eth", (), {
                "wait_for_transaction_receipt": lambda self, tx, timeout: Receipt(),
            })(),
        })()

    def get_balance(self, address):
        return n4.BOND * 10

    def write_contract(self, **kwargs):
        self.write_calls.append(kwargs)
        return ATX


@pytest.fixture
def isolated_state(monkeypatch, tmp_path):
    state_path = tmp_path / ".n4_proof_state.json"
    monkeypatch.setattr(n4, "STATE", state_path)
    return state_path


def test_submission_id_is_persisted_before_poll(monkeypatch, isolated_state):
    """The bonded tx id must survive a crash in poll()."""
    client = Client()
    monkeypatch.setattr(n4, "get_client", lambda: (client, Account()))
    monkeypatch.setattr(n4, "matching_assertions", lambda client, account: [])
    monkeypatch.setattr(n4, "gen_tx_status", lambda client, tx: ("CANCELED", 8))

    def crash_poll(client, tx, secs=900, finalized_only=False):
        assert finalized_only is False
        saved = json.loads(isolated_state.read_text())
        assert saved["submitted_swears"] == [ATX]
        assert saved["submissions"]["swear"] == [ATX]
        raise RuntimeError("simulated process death during poll")

    monkeypatch.setattr(n4, "poll", crash_poll)
    with pytest.raises(RuntimeError, match="process death"):
        n4.swear_stage()
    assert len(client.write_calls) == 1


@pytest.mark.parametrize("live_status", ["PENDING", "FINALIZED"])
def test_swear_timeout_guidance_points_to_challenge_recovery(
        monkeypatch, isolated_state, capsys, live_status):
    client = Client()
    monkeypatch.setattr(n4, "get_client", lambda: (client, Account()))
    monkeypatch.setattr(n4, "matching_assertions", lambda client, account: [])
    monkeypatch.setattr(n4, "gen_tx_status", lambda client, tx: (
        (live_status, 1 if live_status == "PENDING" else 7)
        if tx == ATX else ("FINALIZED", 7)))
    monkeypatch.setattr(n4, "poll", lambda *args, **kwargs: "TIMEOUT(last=1)")

    assert n4.swear_stage() == 1
    out = capsys.readouterr().out
    assert "Run 'challenge' now" in out
    assert "Do not re-swear" in out
    saved = json.loads(isolated_state.read_text())
    assert saved["submitted_swears"] == [ATX]


def test_swear_adopts_discovered_assertion_without_write(monkeypatch, isolated_state):
    """Lost local state must recover the chain assertion, not post another bond."""
    client = Client()
    a = assertion()
    monkeypatch.setattr(n4, "get_client", lambda: (client, Account()))
    monkeypatch.setattr(n4, "matching_assertions", lambda client, account: [(AID, a)])
    monkeypatch.setattr(n4, "gen_tx_status", lambda client, tx: ("CANCELED", 8))

    assert n4.swear_stage() == 0
    saved = json.loads(isolated_state.read_text())
    assert saved["assertion_id"] == AID
    assert saved["adopted"] is True
    assert client.write_calls == []


def test_finalized_submissions_are_reconciled_with_contract_state(monkeypatch,
                                                                  isolated_state):
    """Finalized status is retry-safe only after a fresh deployment scan finds no match."""
    monkeypatch.setattr(n4, "gen_tx_status", lambda client, tx: ("FINALIZED", 7))
    monkeypatch.setattr(n4, "matching_assertions", lambda client, account: [])
    assert n4.swear_preflight(Client(), Account()) == 0


def test_finalized_submission_with_assertion_still_blocks_swear(monkeypatch,
                                                                isolated_state):
    """A finalized tx that wrote the assertion must be adopted, never duplicated."""
    monkeypatch.setattr(n4, "gen_tx_status", lambda client, tx: ("FINALIZED", 7))
    monkeypatch.setattr(
        n4, "matching_assertions", lambda client, account: [(AID, assertion())],
    )
    assert n4.swear_preflight(Client(), Account()) == 1


def test_undetermined_blocks_resubmission(monkeypatch, isolated_state):
    """UNDETERMINED may be appealed/re-evaluated and must remain a blocker."""
    monkeypatch.setattr(n4, "gen_tx_status", lambda client, tx: ("UNDETERMINED", 6))
    monkeypatch.setattr(n4, "matching_assertions", lambda client, account: [])
    assert n4.swear_preflight(Client(), Account()) == 1


def test_matching_assertion_plus_unresolved_submission_refuses_adoption(
        monkeypatch, isolated_state):
    """One visible assertion is still ambiguous while another swear can execute."""
    client = Client()
    a = assertion()
    monkeypatch.setattr(n4, "get_client", lambda: (client, Account()))
    monkeypatch.setattr(n4, "matching_assertions", lambda client, account: [(AID, a)])
    monkeypatch.setattr(n4, "gen_tx_status", lambda client, tx: ("UNDETERMINED", 6))

    assert n4.swear_stage() == 1
    assert client.write_calls == []


def test_accepted_swear_is_challenged_early_then_both_are_finalized(
        monkeypatch, isolated_state):
    """Only the time-sensitive challenge may consume the ACCEPTED assertion view."""
    asserter_client = Client()
    challenger_client = Client()
    phase = {"final": False}
    pending = assertion(status="PENDING")
    pending["challenge_deadline_ts"] = 10_000
    challenged = assertion(status="CHALLENGED")

    def fake_raw_read(client, account, addr, fn, args, variant):
        if variant == "latest-final":
            if fn == "list_assertions":
                return [AID] if phase["final"] else []
            return challenged
        assert variant == "latest-nonfinal"
        return [AID] if fn == "list_assertions" else pending

    def tx_status(client, tx):
        if tx in (SWEAR_TX, CHALLENGE_TX):
            return (("FINALIZED", 7) if phase["final"] else
                    (("ACCEPTED", 5) if tx == SWEAR_TX else ("PENDING", 1)))
        return "FINALIZED", 7

    def asserter_write(**kwargs):
        saved = json.loads(isolated_state.read_text())
        for rec in n4.KNOWN_SUBMITTED_SWEARS:
            assert n4.is_finalized_no_effect(saved, rec["gen_tx"])
        asserter_client.write_calls.append(kwargs)
        assert kwargs["function_name"] == "swear"
        return SWEAR_TX

    def challenger_write(**kwargs):
        challenger_client.write_calls.append(kwargs)
        assert kwargs["function_name"] == "challenge"
        return CHALLENGE_TX

    def fake_poll(client, tx, secs=900, finalized_only=False):
        if tx == SWEAR_TX:
            assert finalized_only is False
            return "ACCEPTED"
        assert tx == CHALLENGE_TX and finalized_only is True
        saved = json.loads(isolated_state.read_text())
        assert saved["submissions"]["challenge"] == [CHALLENGE_TX]
        assert saved["challenge_tx_unverified"] == CHALLENGE_TX
        phase["final"] = True
        return "FINALIZED"

    asserter_client.write_contract = asserter_write
    challenger_client.write_contract = challenger_write
    monkeypatch.setattr(n4, "get_client", lambda: (asserter_client, Account()))
    monkeypatch.setattr(n4, "create_account", lambda key: ChallengerAccount())
    monkeypatch.setattr(n4, "create_client", lambda **kwargs: challenger_client)
    monkeypatch.setattr(n4, "raw_read", fake_raw_read)
    monkeypatch.setattr(n4, "gen_tx_status", tx_status)
    monkeypatch.setattr(n4, "poll", fake_poll)
    monkeypatch.setattr(n4.time, "time", lambda: 1_000)
    monkeypatch.setenv("CHALLENGER_PRIVATE_KEY", "0x01")

    assert n4.swear_stage() == 0
    accepted_state = json.loads(isolated_state.read_text())
    assert accepted_state["assertion_id_unverified"] == AID
    assert accepted_state["swear_tx_unverified"] == SWEAR_TX
    assert "assertion_id" not in accepted_state

    assert n4.challenge_stage() == 0
    saved = json.loads(isolated_state.read_text())
    assert saved["assertion_id"] == AID
    assert saved["swear_tx"] == SWEAR_TX
    assert saved["challenge_tx"] == CHALLENGE_TX
    assert "swear_tx_unverified" not in saved
    assert "challenge_tx_unverified" not in saved


def test_challenge_restart_recovers_accepted_swear_before_deadline_and_key(
        monkeypatch, isolated_state):
    """A crash before ACCEPTED discovery still leaves a route to persist the challenge."""
    asserter_client = Client()
    challenger_client = Client()
    accepted = {"value": False}
    pending = assertion(status="PENDING")
    pending["challenge_deadline_ts"] = 10_000

    def status(client, tx):
        if tx == SWEAR_TX:
            return (("ACCEPTED", 5) if accepted["value"] else ("PENDING", 1))
        if tx == CHALLENGE_TX:
            return "UNDETERMINED", 6
        return "FINALIZED", 7

    def fake_raw_read(client, account, addr, fn, args, variant):
        if variant == "latest-final":
            return [] if fn == "list_assertions" else pytest.fail(
                "the interrupted swear is not finalized")
        assert variant == "latest-nonfinal"
        return [AID] if fn == "list_assertions" else pending

    def load_challenger(key):
        saved = json.loads(isolated_state.read_text())
        assert saved["swear_tx_unverified"] == SWEAR_TX
        assert saved["assertion_id_unverified"] == AID
        return ChallengerAccount()

    real_deadline_check = n4.challenge_deadline_safe

    def deadline_check(assertion_value):
        saved = json.loads(isolated_state.read_text())
        assert saved["swear_tx_unverified"] == SWEAR_TX
        assert saved["assertion_id_unverified"] == AID
        return real_deadline_check(assertion_value)

    def challenge_write(**kwargs):
        challenger_client.write_calls.append(kwargs)
        return CHALLENGE_TX

    def challenge_poll(client, tx, secs=900, finalized_only=False):
        if tx == SWEAR_TX:
            assert finalized_only is False
            saved = json.loads(isolated_state.read_text())
            assert saved["submitted_swears"] == [SWEAR_TX]
            assert saved["submissions"]["swear"] == [SWEAR_TX]
            assert "assertion_id_unverified" not in saved
            raise RuntimeError("simulated interruption before ACCEPTED")
        assert tx == CHALLENGE_TX and finalized_only is True
        saved = json.loads(isolated_state.read_text())
        assert saved["challenge_tx_unverified"] == CHALLENGE_TX
        assert saved["submissions"]["challenge"] == [CHALLENGE_TX]
        return "UNDETERMINED"

    asserter_client.write_contract = lambda **kwargs: (
        asserter_client.write_calls.append(kwargs) or SWEAR_TX)
    challenger_client.write_contract = challenge_write
    monkeypatch.setattr(n4, "get_client", lambda: (asserter_client, Account()))
    monkeypatch.setattr(n4, "create_account", load_challenger)
    monkeypatch.setattr(n4, "create_client", lambda **kwargs: challenger_client)
    monkeypatch.setattr(n4, "raw_read", fake_raw_read)
    monkeypatch.setattr(n4, "gen_tx_status", status)
    monkeypatch.setattr(n4, "poll", challenge_poll)
    monkeypatch.setattr(n4, "challenge_deadline_safe", deadline_check)
    monkeypatch.setattr(n4.time, "time", lambda: 1_000)
    monkeypatch.setenv("CHALLENGER_PRIVATE_KEY", "0x01")

    with pytest.raises(RuntimeError, match="before ACCEPTED"):
        n4.swear_stage()
    accepted["value"] = True

    assert n4.challenge_stage() == 1
    saved = json.loads(isolated_state.read_text())
    assert saved["swear_tx_unverified"] == SWEAR_TX
    assert saved["assertion_id_unverified"] == AID
    assert saved["challenge_tx_unverified"] == CHALLENGE_TX
    assert len(challenger_client.write_calls) == 1


def test_finalized_swear_only_restart_adopts_and_submits_one_challenge(
        monkeypatch, isolated_state):
    """A persisted swear that finalized during downtime resumes without re-swearing."""
    isolated_state.write_text(json.dumps({
        "submitted_swears": [SWEAR_TX],
        "submissions": {"swear": [SWEAR_TX]},
        "swear_reconciliation": reconciled_historical_swears(),
    }))
    asserter_client = Client()
    challenger_client = Client()
    pending = assertion(status="PENDING")
    pending["challenge_deadline_ts"] = 10_000

    def status(client, tx):
        if tx == CHALLENGE_TX:
            return "UNDETERMINED", 6
        return "FINALIZED", 7

    def fake_raw_read(client, account, addr, fn, args, variant):
        assert variant == "latest-final"
        return [AID] if fn == "list_assertions" else pending

    challenger_client.write_contract = lambda **kwargs: (
        challenger_client.write_calls.append(kwargs) or CHALLENGE_TX)
    monkeypatch.setattr(n4, "get_client", lambda: (asserter_client, Account()))
    monkeypatch.setattr(n4, "create_account", lambda key: ChallengerAccount())
    monkeypatch.setattr(n4, "create_client", lambda **kwargs: challenger_client)
    monkeypatch.setattr(n4, "raw_read", fake_raw_read)
    monkeypatch.setattr(n4, "gen_tx_status", status)
    monkeypatch.setattr(n4, "poll", lambda *args, **kwargs: "UNDETERMINED")
    monkeypatch.setattr(n4.time, "time", lambda: 1_000)
    monkeypatch.setenv("CHALLENGER_PRIVATE_KEY", "0x01")

    assert n4.challenge_stage() == 1
    saved = json.loads(isolated_state.read_text())
    assert saved["assertion_id"] == AID
    assert saved["swear_tx"] == SWEAR_TX
    assert saved["submissions"]["swear"] == [SWEAR_TX]
    assert saved["submissions"]["challenge"] == [CHALLENGE_TX]
    assert saved["challenge_tx_unverified"] == CHALLENGE_TX
    assert asserter_client.write_calls == []
    assert len(challenger_client.write_calls) == 1


def test_accepted_recovery_refuses_unreconciled_finalized_peer(
        monkeypatch, isolated_state):
    """A unique visible assertion cannot be attributed while a finalized peer is unknown."""
    isolated_state.write_text(json.dumps({
        "submitted_swears": [SWEAR_TX, OTHER_SWEAR_TX],
        "submissions": {"swear": [SWEAR_TX, OTHER_SWEAR_TX]},
        "swear_reconciliation": reconciled_historical_swears(),
    }))
    client = Client()

    def status(client, tx):
        if tx == SWEAR_TX:
            return "ACCEPTED", 5
        return "FINALIZED", 7

    monkeypatch.setattr(n4, "get_client", lambda: (client, Account()))
    monkeypatch.setattr(n4, "gen_tx_status", status)
    monkeypatch.setattr(n4, "raw_read", lambda *args: pytest.fail(
        "unreconciled finalized peer must block before accepted assertion scan"))

    assert n4.challenge_stage() == 1
    saved = json.loads(isolated_state.read_text())
    assert saved["submitted_swears"] == [SWEAR_TX, OTHER_SWEAR_TX]
    assert not n4.is_finalized_no_effect(saved, OTHER_SWEAR_TX)
    assert "assertion_id_unverified" not in saved
    assert client.write_calls == []


def test_finalized_swear_no_effect_recovery_is_persisted(monkeypatch, isolated_state):
    """A finalized persisted swear with no assertion becomes durable retry evidence."""
    isolated_state.write_text(json.dumps({
        "submitted_swears": [SWEAR_TX],
        "submissions": {"swear": [SWEAR_TX]},
        "swear_reconciliation": reconciled_historical_swears(),
    }))
    client = Client()
    monkeypatch.setattr(n4, "get_client", lambda: (client, Account()))
    monkeypatch.setattr(n4, "gen_tx_status", lambda *args: ("FINALIZED", 7))
    monkeypatch.setattr(n4, "matching_assertions", lambda *args: [])

    assert n4.challenge_stage() == 1
    saved = json.loads(isolated_state.read_text())
    assert n4.is_finalized_no_effect(saved, SWEAR_TX)
    assert "assertion_id" not in saved
    assert "swear_tx" not in saved
    assert saved["submitted_swears"] == [SWEAR_TX]
    assert n4.swear_preflight(client, Account(), saved) == 0


def test_finalized_recovery_refuses_unresolved_peer(monkeypatch, isolated_state):
    """A finalized target is not attributable while another recorded swear is unresolved."""
    isolated_state.write_text(json.dumps({
        "submitted_swears": [SWEAR_TX, OTHER_SWEAR_TX],
        "submissions": {"swear": [SWEAR_TX, OTHER_SWEAR_TX]},
        "swear_reconciliation": reconciled_historical_swears(),
    }))
    client = Client()

    def status(client, tx):
        if tx == OTHER_SWEAR_TX:
            return "UNDETERMINED", 6
        return "FINALIZED", 7

    monkeypatch.setattr(n4, "get_client", lambda: (client, Account()))
    monkeypatch.setattr(n4, "gen_tx_status", status)
    monkeypatch.setattr(n4, "raw_read", lambda *args: pytest.fail(
        "unresolved peer must block before finalized assertion scan"))

    assert n4.challenge_stage() == 1
    saved = json.loads(isolated_state.read_text())
    assert saved["submitted_swears"] == [SWEAR_TX, OTHER_SWEAR_TX]
    assert "assertion_id" not in saved
    assert client.write_calls == []


def test_adopted_assertion_with_multiple_finalized_swears_stays_unbound(
        monkeypatch, isolated_state):
    """Adoption alone never promotes an arbitrary finalized swear as lineage."""
    state = {
        "assertion_id": AID,
        "adopted": True,
        "swear_tx": "ADOPTED: legacy synthetic marker",
        "submitted_swears": [SWEAR_TX, OTHER_SWEAR_TX],
        "submissions": {"swear": [SWEAR_TX, OTHER_SWEAR_TX]},
    }
    n4.adopt_assertion(state, AID, assertion(status="PENDING"))
    saved = json.loads(isolated_state.read_text())
    assert "swear_tx" not in saved
    assert saved["swear_provenance"] == "UNBOUND_ADOPTED_ASSERTION"

    client = Client()
    monkeypatch.setattr(n4, "get_client", lambda: (client, Account()))
    monkeypatch.setattr(n4, "gen_tx_status", lambda *args: ("FINALIZED", 7))
    monkeypatch.setattr(n4, "raw_read", lambda *args: [AID] if args[3] == "list_assertions"
                     else assertion(status="PENDING"))
    client.write_contract = lambda **kwargs: pytest.fail(
        "unbound adopted assertion must not submit a challenge")

    assert n4.challenge_stage() == 1
    saved = json.loads(isolated_state.read_text())
    assert "swear_tx" not in saved
    assert saved["swear_provenance"] == "UNBOUND_ADOPTED_ASSERTION"
    assert client.write_calls == []


def test_adopted_assertion_binds_sole_unreconciled_finalized_swear(
        monkeypatch, isolated_state):
    """The unbound recovery path may bind only the sole peer-reconciled candidate."""
    state = {
        "submitted_swears": [SWEAR_TX],
        "submissions": {"swear": [SWEAR_TX]},
        "swear_reconciliation": reconciled_historical_swears(),
    }
    pending = assertion(status="PENDING")
    pending["challenge_deadline_ts"] = 10_000
    n4.adopt_assertion(state, AID, pending)

    asserter_client = Client()
    challenger_client = Client()
    challenger_client.write_contract = lambda **kwargs: (
        challenger_client.write_calls.append(kwargs) or CHALLENGE_TX)
    monkeypatch.setattr(n4, "get_client", lambda: (asserter_client, Account()))
    monkeypatch.setattr(n4, "create_account", lambda key: ChallengerAccount())
    monkeypatch.setattr(n4, "create_client", lambda **kwargs: challenger_client)
    monkeypatch.setattr(n4, "gen_tx_status", lambda *args: (
        ("UNDETERMINED", 6) if args[1] == CHALLENGE_TX else ("FINALIZED", 7)))
    monkeypatch.setattr(n4, "raw_read", lambda *args: [AID] if args[3] == "list_assertions"
                     else pending)
    monkeypatch.setattr(n4, "poll", lambda *args, **kwargs: "UNDETERMINED")
    monkeypatch.setattr(n4.time, "time", lambda: 1_000)
    monkeypatch.setenv("CHALLENGER_PRIVATE_KEY", "0x01")

    assert n4.challenge_stage() == 1
    saved = json.loads(isolated_state.read_text())
    assert saved["swear_tx"] == SWEAR_TX
    assert saved["swear_provenance"] == "EXACT_PROVEN"
    assert saved["challenge_tx_unverified"] == CHALLENGE_TX
    assert len(challenger_client.write_calls) == 1


@pytest.mark.parametrize("other_status", ["ACCEPTED", "UNDETERMINED"])
def test_challenge_restart_recovery_blocks_multiple_or_unresolved_swears(
        monkeypatch, isolated_state, other_status):
    """Recovery never selects one swear while another recorded submission can execute."""
    isolated_state.write_text(json.dumps({
        "submitted_swears": [SWEAR_TX, OTHER_SWEAR_TX],
        "submissions": {"swear": [SWEAR_TX, OTHER_SWEAR_TX]},
    }))
    client = Client()

    def status(client, tx):
        if tx == SWEAR_TX:
            return "ACCEPTED", 5
        if tx == OTHER_SWEAR_TX:
            return other_status, 5 if other_status == "ACCEPTED" else 6
        return "FINALIZED", 7

    monkeypatch.setattr(n4, "get_client", lambda: (client, Account()))
    monkeypatch.setattr(n4, "gen_tx_status", status)
    monkeypatch.setattr(n4, "raw_read", lambda *args: pytest.fail(
        "ambiguous swear ledger must block before assertion discovery"))

    assert n4.challenge_stage() == 1
    saved = json.loads(isolated_state.read_text())
    assert "assertion_id_unverified" not in saved
    assert "swear_tx_unverified" not in saved
    assert client.write_calls == []


@pytest.mark.parametrize("swear_status", [
    "PENDING", "UNDETERMINED", "UNKNOWN", "UNREACHABLE",
])
def test_challenge_restart_recovery_blocks_nonaccepted_swear_statuses(
        monkeypatch, isolated_state, swear_status):
    """Only ACCEPTED unlocks restart discovery; every other live/unknown state closes."""
    isolated_state.write_text(json.dumps({
        "submitted_swears": [SWEAR_TX],
        "submissions": {"swear": [SWEAR_TX]},
    }))
    client = Client()

    def status(client, tx):
        if tx == SWEAR_TX:
            return swear_status, None
        return "FINALIZED", 7

    monkeypatch.setattr(n4, "get_client", lambda: (client, Account()))
    monkeypatch.setattr(n4, "gen_tx_status", status)
    monkeypatch.setattr(n4, "raw_read", lambda *args: pytest.fail(
        "non-ACCEPTED swear must block before assertion discovery"))

    assert n4.challenge_stage() == 1
    saved = json.loads(isolated_state.read_text())
    assert saved["submitted_swears"] == [SWEAR_TX]
    assert saved["submissions"]["swear"] == [SWEAR_TX]
    assert "assertion_id_unverified" not in saved
    assert client.write_calls == []


@pytest.mark.parametrize("ids", [[], [AID, OTHER_AID]])
def test_challenge_restart_recovery_requires_exactly_one_match(
        monkeypatch, isolated_state, ids):
    """No match and multiple matching assertions both preserve the swear ledger."""
    isolated_state.write_text(json.dumps({
        "submitted_swears": [SWEAR_TX],
        "submissions": {"swear": [SWEAR_TX]},
        "swear_reconciliation": reconciled_historical_swears(),
    }))
    client = Client()
    pending = assertion(status="PENDING")

    def status(client, tx):
        return ("ACCEPTED", 5) if tx == SWEAR_TX else ("FINALIZED", 7)

    def fake_raw_read(client, account, addr, fn, args, variant):
        assert variant == "latest-nonfinal"
        return ids if fn == "list_assertions" else pending

    monkeypatch.setattr(n4, "get_client", lambda: (client, Account()))
    monkeypatch.setattr(n4, "gen_tx_status", status)
    monkeypatch.setattr(n4, "raw_read", fake_raw_read)

    assert n4.challenge_stage() == 1
    saved = json.loads(isolated_state.read_text())
    assert saved["submitted_swears"] == [SWEAR_TX]
    assert "assertion_id_unverified" not in saved
    assert "swear_tx_unverified" not in saved
    assert client.write_calls == []


def test_challenge_restart_persists_candidate_before_insufficient_deadline(
        monkeypatch, isolated_state):
    """Deadline refusal keeps the recovered candidate so the operator can diagnose it."""
    isolated_state.write_text(json.dumps({
        "submitted_swears": [SWEAR_TX],
        "submissions": {"swear": [SWEAR_TX]},
        "swear_reconciliation": reconciled_historical_swears(),
    }))
    client = Client()
    now = 50_000
    pending = assertion(status="PENDING")
    pending["challenge_deadline_ts"] = now + n4.CHALLENGE_SAFETY_HEADROOM_SECS - 1

    def status(client, tx):
        return ("ACCEPTED", 5) if tx == SWEAR_TX else ("FINALIZED", 7)

    def fake_raw_read(client, account, addr, fn, args, variant):
        assert variant == "latest-nonfinal"
        return [AID] if fn == "list_assertions" else pending

    monkeypatch.setattr(n4, "get_client", lambda: (client, Account()))
    monkeypatch.setattr(n4, "gen_tx_status", status)
    monkeypatch.setattr(n4, "raw_read", fake_raw_read)
    monkeypatch.setattr(n4.time, "time", lambda: now)
    monkeypatch.setattr(n4, "create_account", lambda key: pytest.fail(
        "insufficient deadline must block before challenger key loading"))

    assert n4.challenge_stage() == 1
    saved = json.loads(isolated_state.read_text())
    assert saved["swear_tx_unverified"] == SWEAR_TX
    assert saved["assertion_id_unverified"] == AID
    assert "challenge_tx_unverified" not in saved
    assert client.write_calls == []


def test_status_displays_unverified_swear_and_assertion_with_current_status(
        monkeypatch, isolated_state, capsys):
    isolated_state.write_text(json.dumps({
        "swear_tx_unverified": SWEAR_TX,
        "assertion_id_unverified": AID,
    }))
    client = Client()
    pending = assertion(status="PENDING")
    monkeypatch.setattr(n4, "get_client", lambda: (client, Account()))
    monkeypatch.setattr(n4, "gen_tx_status", lambda *_: ("ACCEPTED", 5))
    monkeypatch.setattr(n4, "raw_read", assertion_reader(pending))

    assert n4.status_stage() == 0
    out = capsys.readouterr().out
    assert "unverified assertion id" in out
    assert AID in out
    assert SWEAR_TX in out
    assert "ACCEPTED" in out
    assert "rerun 'challenge'" in out


def test_status_guides_unreconciled_finalized_swear_to_challenge(
        monkeypatch, isolated_state, capsys):
    isolated_state.write_text(json.dumps({
        "submitted_swears": [SWEAR_TX],
        "submissions": {"swear": [SWEAR_TX]},
        "swear_reconciliation": reconciled_historical_swears(),
    }))
    client = Client()
    monkeypatch.setattr(n4, "get_client", lambda: (client, Account()))
    monkeypatch.setattr(n4, "gen_tx_status", lambda *_: ("FINALIZED", 7))

    assert n4.status_stage() == 0
    out = capsys.readouterr().out
    assert SWEAR_TX in out
    assert "FINALIZED" in out
    assert "rerun 'challenge' to adopt or reconcile no-effect" in out


def test_challenge_restart_recovery_requires_pending_assertion(
        monkeypatch, isolated_state):
    """A sole ACCEPTED swear is not recoverable when its exact assertion is not PENDING."""
    isolated_state.write_text(json.dumps({
        "submitted_swears": [SWEAR_TX],
        "submissions": {"swear": [SWEAR_TX]},
        "swear_reconciliation": reconciled_historical_swears(),
    }))
    client = Client()
    challenged = assertion(status="CHALLENGED")

    def status(client, tx):
        return ("ACCEPTED", 5) if tx == SWEAR_TX else ("FINALIZED", 7)

    def fake_raw_read(client, account, addr, fn, args, variant):
        assert variant == "latest-nonfinal"
        return [AID] if fn == "list_assertions" else challenged

    monkeypatch.setattr(n4, "get_client", lambda: (client, Account()))
    monkeypatch.setattr(n4, "gen_tx_status", status)
    monkeypatch.setattr(n4, "raw_read", fake_raw_read)

    assert n4.challenge_stage() == 1
    saved = json.loads(isolated_state.read_text())
    assert "assertion_id_unverified" not in saved
    assert "swear_tx_unverified" not in saved
    assert client.write_calls == []


def test_accepted_swear_rollback_preserves_ids_and_blocks_challenge(
        monkeypatch, isolated_state):
    """A rolled-back swear cannot turn its once-visible assertion into a challenger bond."""
    client = Client()
    status = {"value": "ACCEPTED"}
    pending = assertion(status="PENDING")
    pending["challenge_deadline_ts"] = 10_000

    def fake_raw_read(client, account, addr, fn, args, variant):
        if variant == "latest-final":
            return [] if fn == "list_assertions" else pytest.fail(
                "rolled-back assertion must not exist in finalized state")
        return [AID] if fn == "list_assertions" else pending

    def tx_status(client, tx):
        if tx == SWEAR_TX:
            return status["value"], 5 if status["value"] == "ACCEPTED" else 8
        return "FINALIZED", 7

    client.write_contract = lambda **kwargs: (client.write_calls.append(kwargs) or SWEAR_TX)
    monkeypatch.setattr(n4, "get_client", lambda: (client, Account()))
    monkeypatch.setattr(n4, "raw_read", fake_raw_read)
    monkeypatch.setattr(n4, "gen_tx_status", tx_status)
    monkeypatch.setattr(n4, "poll", lambda *args, **kwargs: "ACCEPTED")

    assert n4.swear_stage() == 0
    status["value"] = "CANCELED"
    client.write_calls.clear()
    assert n4.challenge_stage() == 1
    saved = json.loads(isolated_state.read_text())
    assert saved["swear_tx_unverified"] == SWEAR_TX
    assert saved["assertion_id_unverified"] == AID
    assert saved["submissions"]["swear"] == [SWEAR_TX]
    assert client.write_calls == []


@pytest.mark.parametrize("remaining", [-1, n4.CHALLENGE_SAFETY_HEADROOM_SECS - 1])
def test_challenge_refuses_expired_or_insufficient_deadline(
        monkeypatch, isolated_state, remaining):
    """No challenger bond is posted without the configured deadline safety margin."""
    now = 50_000
    a = assertion(status="PENDING")
    a["challenge_deadline_ts"] = now + remaining
    isolated_state.write_text(json.dumps({
        **proven_swear_state(),
        "assertion_id": AID,
        "submissions": {"swear": [SWEAR_TX]},
    }))
    client = Client()
    monkeypatch.setattr(n4, "get_client", lambda: (client, Account()))
    monkeypatch.setattr(n4, "raw_read", assertion_reader(a))
    monkeypatch.setattr(n4, "gen_tx_status", lambda *args: ("FINALIZED", 7))
    monkeypatch.setattr(n4.time, "time", lambda: now)

    assert n4.challenge_stage() == 1
    assert client.write_calls == []


def test_accepted_swear_with_other_unresolved_submission_blocks_challenge(
        monkeypatch, isolated_state):
    """The accepted exception applies to one exact swear, never another unresolved one."""
    isolated_state.write_text(json.dumps({
        "assertion_id_unverified": AID,
        "swear_tx_unverified": SWEAR_TX,
        "submitted_swears": [SWEAR_TX, OTHER_SWEAR_TX],
        "submissions": {"swear": [SWEAR_TX, OTHER_SWEAR_TX]},
        "swear_reconciliation": reconciled_historical_swears(),
    }))
    client = Client()
    a = assertion(status="PENDING")

    def status(client, tx):
        if tx == SWEAR_TX:
            return "ACCEPTED", 5
        if tx == OTHER_SWEAR_TX:
            return "UNDETERMINED", 6
        return "FINALIZED", 7

    def fake_raw_read(client, account, addr, fn, args, variant):
        assert variant == "latest-nonfinal"
        return [AID] if fn == "list_assertions" else a

    monkeypatch.setattr(n4, "get_client", lambda: (client, Account()))
    monkeypatch.setattr(n4, "gen_tx_status", status)
    monkeypatch.setattr(n4, "raw_read", fake_raw_read)

    assert n4.challenge_stage() == 1
    assert client.write_calls == []


def test_unresolved_challenge_submission_blocks_resolve(monkeypatch, isolated_state):
    """An older finalized challenge cannot mask a newer unresolved challenge attempt."""
    isolated_state.write_text(json.dumps({
        **proven_swear_state(),
        "assertion_id": AID,
        "submissions": {
            "swear": [SWEAR_TX],
            "challenge": [CHALLENGE_TX, ATX],
        },
    }))
    client = Client()
    a = assertion(status="CHALLENGED")

    def status(client, tx):
        return ("ACCEPTED", 5) if tx == ATX else ("FINALIZED", 7)

    monkeypatch.setattr(n4, "get_client", lambda: (client, Account()))
    monkeypatch.setattr(n4, "raw_read", assertion_reader(a))
    monkeypatch.setattr(n4, "gen_tx_status", status)

    assert n4.resolve_stage() == 1
    assert client.write_calls == []


def test_challenge_restart_adopts_durable_state_without_key(monkeypatch, isolated_state):
    """A crash after challenge execution must not require a key or send a second bond."""
    isolated_state.write_text(json.dumps({
        **proven_swear_state(),
        "assertion_id": AID,
        "submissions": {"swear": [SWEAR_TX], "challenge": [TX]},
    }))
    client = Client()
    a = assertion(status="CHALLENGED")
    monkeypatch.setattr(n4, "get_client", lambda: (client, Account()))
    monkeypatch.setattr(n4, "raw_read", assertion_reader(a))
    monkeypatch.setattr(n4, "gen_tx_status", lambda client, tx: ("FINALIZED", 7))
    monkeypatch.delenv("CHALLENGER_PRIVATE_KEY", raising=False)

    assert n4.challenge_stage() == 0
    saved = json.loads(isolated_state.read_text())
    assert saved["challenge_tx"] == TX
    assert client.write_calls == []


def test_unverified_delivery_is_never_resent(monkeypatch, isolated_state):
    """Any cached broadcast hash blocks the fresh-send branch when it cannot verify."""
    isolated_state.write_text(json.dumps({
        **proven_swear_state(),
        "assertion_id": AID,
        "delivery_tx_unverified": TX,
        "submissions": {"swear": [SWEAR_TX], "challenge": [CHALLENGE_TX],
                        "claim": [CLAIM_TX]},
    }))
    client = Client()
    a = assertion(status="RESOLVED_FALSE", pending=True)
    relayer = type("Relayer", (), {"send_raw_transaction": lambda *args: pytest.fail(
        "must not send a second payout")})()
    monkeypatch.setattr(n4, "get_client", lambda: (client, Account()))
    monkeypatch.setattr(n4, "raw_read", assertion_reader(a))
    monkeypatch.setattr(n4, "create_client", lambda **kwargs: relayer)
    monkeypatch.setattr(n4, "gen_tx_status", lambda client, tx: ("FINALIZED", 7))
    monkeypatch.setattr(
        n4, "verify_cached_delivery",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            n4.DeliveryUnverified("cached transaction absent")),
    )

    assert n4.deliver_stage() == 1
    saved = json.loads(isolated_state.read_text())
    assert saved["delivery_tx_unverified"] == TX
    assert "delivery_tx" not in saved


def test_existing_delivery_tx_prevents_second_send(monkeypatch, isolated_state):
    """A promoted delivery is revalidated and can never fall into fresh-send code."""
    isolated_state.write_text(json.dumps({
        **proven_swear_state(),
        "assertion_id": AID,
        "delivery_tx": TX,
        "submissions": {"swear": [SWEAR_TX], "challenge": [CHALLENGE_TX],
                        "claim": [CLAIM_TX]},
    }))
    client = Client()
    a = assertion(status="RESOLVED_FALSE", pending=True)
    relayer = type("Relayer", (), {"send_raw_transaction": lambda *args: pytest.fail(
        "must not send a second payout")})()
    monkeypatch.setattr(n4, "get_client", lambda: (client, Account()))
    monkeypatch.setattr(n4, "raw_read", assertion_reader(a))
    monkeypatch.setattr(n4, "create_client", lambda **kwargs: relayer)
    monkeypatch.setattr(n4, "gen_tx_status", lambda client, tx: ("FINALIZED", 7))
    monkeypatch.setattr(n4, "verify_cached_delivery", lambda *args, **kwargs: Receipt())

    assert n4.deliver_stage() == 0
    assert json.loads(isolated_state.read_text())["delivery_tx"] == TX


def test_finalized_no_effect_permits_challenge_retry(monkeypatch, isolated_state):
    """PENDING assertion + FINALIZED prior challenge proves that attempt had no effect."""
    isolated_state.write_text(json.dumps({
        **proven_swear_state(),
        "assertion_id": AID,
        "submissions": {"swear": [SWEAR_TX], "challenge": [TX]},
    }))
    client = Client()
    a = assertion(status="PENDING")
    monkeypatch.setattr(n4, "get_client", lambda: (client, Account()))
    monkeypatch.setattr(n4, "raw_read", assertion_reader(a))
    monkeypatch.setenv("CHALLENGER_PRIVATE_KEY", "0x01")
    monkeypatch.setattr(n4, "create_account", lambda key: ChallengerAccount())
    monkeypatch.setattr(n4, "create_client", lambda **kwargs: client)
    monkeypatch.setattr(n4, "gen_tx_status", lambda client, tx: ("FINALIZED", 7))
    monkeypatch.setattr(n4, "poll", lambda *args, **kwargs: "UNDETERMINED")

    assert n4.challenge_stage() == 1
    assert len(client.write_calls) == 1
    assert client.write_calls[0]["function_name"] == "challenge"


def test_attestation_success_requires_durable_readback(monkeypatch, isolated_state):
    """A mined confirm tx is not success while pending/claimed/ref remain unchanged."""
    isolated_state.write_text(json.dumps({
        **proven_swear_state(),
        "assertion_id": AID,
        "delivery_tx": TX,
        "expected_payout": 39_000_000_000_000_000,
        "submissions": {"swear": [SWEAR_TX], "challenge": [CHALLENGE_TX]},
    }))
    client = Client()
    a = assertion(status="RESOLVED_FALSE", pending=True)
    monkeypatch.setattr(n4, "get_client", lambda: (client, Account()))
    monkeypatch.setattr(n4, "create_client", lambda **kwargs: client)
    monkeypatch.setattr(n4, "raw_read", assertion_reader(a))
    monkeypatch.setattr(n4, "gen_tx_status", lambda *args: ("FINALIZED", 7))
    monkeypatch.setattr(n4, "verify_cached_delivery", lambda *args, **kwargs: Receipt())
    monkeypatch.setattr(n4, "poll", lambda *args, **kwargs: "FINALIZED")
    monkeypatch.setattr(n4.time, "sleep", lambda seconds: None)
    client.w3.eth.wait_for_transaction_receipt = lambda *args, **kwargs: pytest.fail(
        "GenLayer transaction id must not be used for an EVM receipt lookup")

    assert n4.attest_stage() == 1
    saved = json.loads(isolated_state.read_text())
    assert "attest_tx" not in saved
    assert saved["attest_tx_unverified"] == ATX
    assert saved["submissions"]["attest"] == [ATX]


def test_verify_fails_when_l1_delivery_cannot_revalidate(monkeypatch, isolated_state):
    """Claim flags and delivery_ref alone cannot complete N4."""
    isolated_state.write_text(json.dumps({
        **proven_swear_state(),
        "assertion_id": AID, "delivery_tx": TX, "attest_tx": ATX,
        "submissions": {"swear": [SWEAR_TX], "challenge": [CHALLENGE_TX]},
    }))
    client = Client()
    a = assertion(status="RESOLVED_FALSE", claimed=True, delivery_ref=TX)
    monkeypatch.setattr(n4, "get_client", lambda: (client, Account()))
    monkeypatch.setattr(n4, "create_client", lambda **kwargs: client)
    monkeypatch.setattr(n4, "gen_tx_status", lambda client, tx: ("FINALIZED", 7))
    monkeypatch.setattr(n4, "raw_read", assertion_reader(a))
    monkeypatch.setattr(
        n4, "verify_cached_delivery",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            n4.DeliveryUnverified("transaction missing")),
    )

    assert n4.verify_stage() == 1


def test_verify_rejects_malformed_attestation_transaction_id(monkeypatch, isolated_state):
    """A recovery-looking 0x string is not an actual finalized transaction hash."""
    isolated_state.write_text(json.dumps({
        **proven_swear_state(),
        "assertion_id": AID, "delivery_tx": TX, "attest_tx": "0xRECOVERED",
        "submissions": {"swear": [SWEAR_TX], "challenge": [CHALLENGE_TX]},
    }))
    client = Client()
    monkeypatch.setattr(n4, "get_client", lambda: (client, Account()))
    monkeypatch.setattr(n4, "gen_tx_status", lambda *args: pytest.fail(
        "malformed ids must be rejected before status lookup"))

    assert n4.verify_stage() == 1


def test_verify_requires_exact_assertion_identity_and_status(monkeypatch, isolated_state):
    """Valid payout evidence cannot complete N4 for the wrong assertion semantics."""
    isolated_state.write_text(json.dumps({
        **proven_swear_state(),
        "assertion_id": AID, "delivery_tx": TX, "attest_tx": ATX,
        "submissions": {"swear": [SWEAR_TX], "challenge": [CHALLENGE_TX]},
    }))
    client = Client()
    a = assertion(status="RESOLVED_TRUE", claimed=True, delivery_ref=TX)
    a["statement"] = "Different statement"
    tx = type("Tx", (dict,), {"to": n4.CHALLENGER, "value": a["payout_challenger"]})(
        {"from": n4.ASSERTER})
    client.w3.eth.get_transaction = lambda tx_hash: tx
    monkeypatch.setattr(n4, "get_client", lambda: (client, Account()))
    monkeypatch.setattr(n4, "create_client", lambda **kwargs: client)
    monkeypatch.setattr(n4, "gen_tx_status", lambda client, tx: ("FINALIZED", 7))
    monkeypatch.setattr(n4, "raw_read", assertion_reader(a))
    monkeypatch.setattr(n4, "verify_cached_delivery", lambda *args, **kwargs: Receipt())

    assert n4.verify_stage() == 1


def test_partial_assertion_scan_is_indeterminate(monkeypatch, capsys):
    """One failed get_assertion read must not become a false empty-match verdict."""
    ids = [AID, "0xbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"]

    def safe_read(client, account, fn, args):
        if fn == "list_assertions":
            return ids, None
        if fn == "get_assertion" and args[0] == AID:
            return assertion(), None
        return None, "simulated per-assertion read failure"

    monkeypatch.setattr(recovery, "safe_read", safe_read)
    assert recovery.find_matching_assertions(object(), object()) is None

    monkeypatch.setattr(recovery, "get_client", lambda: (object(), object()))
    monkeypatch.setattr(recovery, "check_stalled_status", lambda client: [])
    monkeypatch.setattr(recovery, "find_matching_assertions", lambda *args: None)
    assert recovery.watch_mode(once=True) == 1
    assert "INDETERMINATE" in capsys.readouterr().out


def test_accepted_claim_cannot_authorize_delivery_and_finalized_no_effect_retries(
        monkeypatch, isolated_state):
    """Rollbackable claim state never unlocks an L1 payout; final no-effect may retry."""
    isolated_state.write_text(json.dumps({
        **proven_swear_state(),
        "assertion_id": AID,
        "submissions": {"swear": [SWEAR_TX], "challenge": [CHALLENGE_TX],
                        "claim": [CLAIM_TX]},
    }))
    client = Client()
    status = {"value": "ACCEPTED"}
    reads = []
    final_no_effect = assertion(status="RESOLVED_FALSE", pending=False)
    claim_landed = {"value": False}

    def fake_raw_read(*args):
        reads.append(args[-1])
        if args[3] == "list_assertions":
            return [AID]
        # This is the rollbackable, latest-nonfinal view an unsafe runner would use.
        if args[-1] == "latest-nonfinal":
            return assertion(status="RESOLVED_FALSE", pending=True)
        return assertion(status="RESOLVED_FALSE", pending=True) if claim_landed["value"] else final_no_effect

    monkeypatch.setattr(n4, "get_client", lambda: (client, Account()))
    monkeypatch.setattr(n4, "raw_read", fake_raw_read)
    monkeypatch.setattr(n4, "gen_tx_status", lambda _, tx: (
        status["value"] if tx in (CLAIM_TX, ATX) else "FINALIZED",
        5 if status["value"] == "ACCEPTED" and tx in (CLAIM_TX, ATX) else 7))
    client.send_raw_transaction = lambda *args: pytest.fail(
        "accepted claim must not trigger an L1 payout")
    client.write_contract = lambda **kwargs: (
        client.write_calls.append(kwargs) or claim_landed.__setitem__("value", True) or ATX)
    monkeypatch.setattr(n4, "create_client", lambda **kwargs: client)

    assert n4.deliver_stage() == 1
    assert client.write_calls == []
    assert "delivery_tx" not in json.loads(isolated_state.read_text())

    # Once the old attempt is FINALIZED and the finalized state proves no effect,
    # exactly one claim retry is allowed and is persisted before polling.
    status["value"] = "FINALIZED"
    monkeypatch.setenv("CHALLENGER_PRIVATE_KEY", "0x01")
    monkeypatch.setattr(n4, "create_account", lambda key: ChallengerAccount())
    monkeypatch.setattr(n4, "poll", lambda *args, **kwargs: (
        pytest.fail("retry poll must require finalized_only=True")
        if kwargs.get("finalized_only") is not True else "FINALIZED"))
    assert n4.claim_stage() == 0
    saved = json.loads(isolated_state.read_text())
    assert saved["submissions"]["claim"] == [CLAIM_TX, ATX]
    assert saved["claim_tx"] == ATX
    assert len(client.write_calls) == 1
    assert all(v == "latest-final" for v in reads)


def test_accepted_attest_cannot_promote_success_and_finalized_no_effect_retries(
        monkeypatch, isolated_state):
    """An ACCEPTED confirm with visible state is not attestation success."""
    isolated_state.write_text(json.dumps({
        **proven_swear_state(),
        "assertion_id": AID,
        "delivery_tx": TX,
        "expected_payout": 39_000_000_000_000_000,
        "submissions": {"swear": [SWEAR_TX], "challenge": [CHALLENGE_TX],
                        "attest": [ATX]},
    }))
    client = Client()
    status = {"value": "ACCEPTED"}
    reads = []
    pending = assertion(status="RESOLVED_FALSE", pending=True, claimed=False)
    claimed = assertion(status="RESOLVED_FALSE", pending=False, claimed=True,
                        delivery_ref=TX)

    def fake_raw_read(*args):
        reads.append(args[-1])
        if args[3] == "list_assertions":
            return [AID]
        # The non-final view claims the payout is complete; finalized state does not.
        return pending if args[-1] == "latest-final" else claimed

    monkeypatch.setattr(n4, "get_client", lambda: (client, Account()))
    monkeypatch.setattr(n4, "raw_read", fake_raw_read)
    monkeypatch.setattr(n4, "create_client", lambda **kwargs: client)
    monkeypatch.setattr(n4, "verify_cached_delivery", lambda *args, **kwargs: Receipt())
    monkeypatch.setattr(n4, "gen_tx_status", lambda _, tx: (
        status["value"] if tx in (ATX, ATX2) else "FINALIZED",
        5 if status["value"] == "ACCEPTED" and tx in (ATX, ATX2) else 7))
    monkeypatch.setattr(n4.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(n4, "poll", lambda *args, **kwargs: (
        pytest.fail("attest poll must require finalized_only=True")
        if kwargs.get("finalized_only") is not True else "FINALIZED"))

    assert n4.attest_stage() == 1
    saved = json.loads(isolated_state.read_text())
    assert "attest_tx" not in saved
    assert saved["submissions"]["attest"] == [ATX]
    assert client.write_calls == []

    status["value"] = "FINALIZED"
    # Finalized no-effect state is retryable; the retry itself remains unpromoted if
    # its final readback does not show claimed/pending/ref coherence.
    client.write_contract = lambda **kwargs: (client.write_calls.append(kwargs) or ATX2)
    assert n4.attest_stage() == 1
    saved = json.loads(isolated_state.read_text())
    assert saved["submissions"]["attest"] == [ATX, ATX2]
    assert "attest_tx" not in saved
    assert saved["attest_tx_unverified"] == ATX2
    assert all(v == "latest-final" for v in reads)


@pytest.mark.parametrize("legacy_status", ["FINALIZED", "CANCELED"])
def test_legacy_attest_final_or_terminal_no_effect_is_migrated_and_retryable(
        monkeypatch, isolated_state, legacy_status):
    """A stale success marker becomes unverified evidence before one safe retry."""
    isolated_state.write_text(json.dumps({
        **proven_swear_state(),
        "assertion_id": AID,
        "delivery_tx": TX,
        "attest_tx": ATX,
        "expected_payout": 39_000_000_000_000_000,
        "submissions": {"swear": [SWEAR_TX], "challenge": [CHALLENGE_TX]},
    }))
    client = Client()
    a = assertion(status="RESOLVED_FALSE", pending=True, claimed=False)
    client.write_contract = lambda **kwargs: (client.write_calls.append(kwargs) or ATX2)

    def status(client, tx):
        if tx == ATX:
            return legacy_status, 7 if legacy_status == "FINALIZED" else 8
        return "FINALIZED", 7

    monkeypatch.setattr(n4, "get_client", lambda: (client, Account()))
    monkeypatch.setattr(n4, "create_client", lambda **kwargs: client)
    monkeypatch.setattr(n4, "raw_read", assertion_reader(a))
    monkeypatch.setattr(n4, "gen_tx_status", status)
    monkeypatch.setattr(n4, "verify_cached_delivery", lambda *args, **kwargs: Receipt())
    monkeypatch.setattr(n4, "poll", lambda *args, **kwargs: "UNDETERMINED")

    assert n4.attest_stage() == 1
    saved = json.loads(isolated_state.read_text())
    assert "attest_tx" not in saved
    assert saved["submissions"]["attest"] == [ATX, ATX2]
    assert saved["attest_tx_unverified"] == ATX2
    assert len(client.write_calls) == 1


@pytest.mark.parametrize("legacy_status", ["ACCEPTED", "UNDETERMINED"])
def test_legacy_attest_unresolved_status_blocks_retry(
        monkeypatch, isolated_state, legacy_status):
    """An old promoted marker is not retryable while its transaction may still execute."""
    isolated_state.write_text(json.dumps({
        **proven_swear_state(),
        "assertion_id": AID,
        "delivery_tx": TX,
        "attest_tx": ATX,
        "expected_payout": 39_000_000_000_000_000,
        "submissions": {"swear": [SWEAR_TX], "challenge": [CHALLENGE_TX]},
    }))
    client = Client()
    a = assertion(status="RESOLVED_FALSE", pending=True, claimed=False)

    def status(client, tx):
        if tx == ATX:
            return legacy_status, 5 if legacy_status == "ACCEPTED" else 6
        return "FINALIZED", 7

    monkeypatch.setattr(n4, "get_client", lambda: (client, Account()))
    monkeypatch.setattr(n4, "create_client", lambda **kwargs: client)
    monkeypatch.setattr(n4, "raw_read", assertion_reader(a))
    monkeypatch.setattr(n4, "gen_tx_status", status)
    monkeypatch.setattr(n4, "verify_cached_delivery", lambda *args, **kwargs: Receipt())

    assert n4.attest_stage() == 1
    saved = json.loads(isolated_state.read_text())
    assert saved["attest_tx"] == ATX
    assert "attest_tx_unverified" not in saved
    assert client.write_calls == []
