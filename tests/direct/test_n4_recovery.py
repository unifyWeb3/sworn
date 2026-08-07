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

    def crash_poll(client, tx, secs=900):
        saved = json.loads(isolated_state.read_text())
        assert saved["submitted_swears"] == [ATX]
        assert saved["submissions"]["swear"] == [ATX]
        raise RuntimeError("simulated process death during poll")

    monkeypatch.setattr(n4, "poll", crash_poll)
    with pytest.raises(RuntimeError, match="process death"):
        n4.swear_stage()
    assert len(client.write_calls) == 1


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


def test_challenge_restart_adopts_durable_state_without_key(monkeypatch, isolated_state):
    """A crash after challenge execution must not require a key or send a second bond."""
    isolated_state.write_text(json.dumps({
        "assertion_id": AID,
        "submissions": {"challenge": [TX]},
    }))
    client = Client()
    a = assertion(status="CHALLENGED")
    monkeypatch.setattr(n4, "get_client", lambda: (client, Account()))
    monkeypatch.setattr(n4, "raw_read", lambda *args: a)
    monkeypatch.setattr(n4, "gen_tx_status", lambda client, tx: ("FINALIZED", 7))
    monkeypatch.delenv("CHALLENGER_PRIVATE_KEY", raising=False)

    assert n4.challenge_stage() == 0
    saved = json.loads(isolated_state.read_text())
    assert saved["challenge_tx"] == "RECOVERED_FROM_DURABLE_ASSERTION_STATE"
    assert client.write_calls == []


def test_unverified_delivery_is_never_resent(monkeypatch, isolated_state):
    """Any cached broadcast hash blocks the fresh-send branch when it cannot verify."""
    isolated_state.write_text(json.dumps({
        "assertion_id": AID,
        "delivery_tx_unverified": TX,
    }))
    client = Client()
    a = assertion(status="RESOLVED_FALSE", pending=True)
    relayer = type("Relayer", (), {"send_raw_transaction": lambda *args: pytest.fail(
        "must not send a second payout")})()
    monkeypatch.setattr(n4, "get_client", lambda: (client, Account()))
    monkeypatch.setattr(n4, "raw_read", lambda *args: a)
    monkeypatch.setattr(n4, "create_client", lambda **kwargs: relayer)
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
        "assertion_id": AID,
        "delivery_tx": TX,
    }))
    client = Client()
    a = assertion(status="RESOLVED_FALSE", pending=True)
    relayer = type("Relayer", (), {"send_raw_transaction": lambda *args: pytest.fail(
        "must not send a second payout")})()
    monkeypatch.setattr(n4, "get_client", lambda: (client, Account()))
    monkeypatch.setattr(n4, "raw_read", lambda *args: a)
    monkeypatch.setattr(n4, "create_client", lambda **kwargs: relayer)
    monkeypatch.setattr(n4, "verify_cached_delivery", lambda *args, **kwargs: Receipt())

    assert n4.deliver_stage() == 0
    assert json.loads(isolated_state.read_text())["delivery_tx"] == TX


def test_finalized_no_effect_permits_challenge_retry(monkeypatch, isolated_state):
    """PENDING assertion + FINALIZED prior challenge proves that attempt had no effect."""
    isolated_state.write_text(json.dumps({
        "assertion_id": AID,
        "submissions": {"challenge": [TX]},
    }))
    client = Client()
    a = assertion(status="PENDING")
    monkeypatch.setattr(n4, "get_client", lambda: (client, Account()))
    monkeypatch.setattr(n4, "raw_read", lambda *args: a)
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
        "assertion_id": AID,
        "delivery_tx": TX,
        "expected_payout": 39_000_000_000_000_000,
    }))
    client = Client()
    a = assertion(status="RESOLVED_FALSE", pending=True)
    monkeypatch.setattr(n4, "get_client", lambda: (client, Account()))
    monkeypatch.setattr(n4, "create_client", lambda **kwargs: client)
    monkeypatch.setattr(n4, "raw_read", lambda *args: a)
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
    isolated_state.write_text(json.dumps({"assertion_id": AID, "delivery_tx": TX}))
    client = Client()
    a = assertion(status="RESOLVED_FALSE", claimed=True, delivery_ref=TX)
    monkeypatch.setattr(n4, "get_client", lambda: (client, Account()))
    monkeypatch.setattr(n4, "create_client", lambda **kwargs: client)
    monkeypatch.setattr(n4, "raw_read", lambda *args: a)
    monkeypatch.setattr(
        n4, "verify_cached_delivery",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            n4.DeliveryUnverified("transaction missing")),
    )

    assert n4.verify_stage() == 1


def test_verify_requires_exact_assertion_identity_and_status(monkeypatch, isolated_state):
    """Valid payout evidence cannot complete N4 for the wrong assertion semantics."""
    isolated_state.write_text(json.dumps({"assertion_id": AID, "delivery_tx": TX}))
    client = Client()
    a = assertion(status="RESOLVED_TRUE", claimed=True, delivery_ref=TX)
    a["statement"] = "Different statement"
    tx = type("Tx", (dict,), {"to": n4.CHALLENGER, "value": a["payout_challenger"]})(
        {"from": n4.ASSERTER})
    client.w3.eth.get_transaction = lambda tx_hash: tx
    monkeypatch.setattr(n4, "get_client", lambda: (client, Account()))
    monkeypatch.setattr(n4, "create_client", lambda **kwargs: client)
    monkeypatch.setattr(n4, "raw_read", lambda *args: a)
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
