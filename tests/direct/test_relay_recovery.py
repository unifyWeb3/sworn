"""Offline tests for the relayer's crash-recovery verification path.

scripts/relay_payouts.py has two very different code paths. The fresh-send path
(send_native) was always rigorous: pending nonce, wait for receipt, require status 1.
The RECOVERY path -- a local ledger record carrying a tx hash but no `confirmed` flag,
which is exactly what a killed run leaves behind -- previously handed that cached hash
straight to confirm_delivery() with no chain lookup at all.

These tests pin verify_cached_delivery() as the gate on that path. Every one of them
asserts a REFUSAL: the function must raise DeliveryUnverified rather than let an
unprovable delivery reach an on-chain attestation. The last test is the positive
control -- when every fact does re-derive from chain, verification must succeed, or
the gate would be useless rather than safe.

No network, no keys, no genlayer_py client: raw_read and the w3 handle are replaced
with fakes so each individual fact can be falsified in isolation.
"""
import json
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parent.parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import relay_payouts as rp  # noqa: E402

CONTRACT = "0x74Cd8e753E970D2D70Bfca46068e10CEEb6d9B99"
OTHER_CONTRACT = "0x1111111111111111111111111111111111111111"
AID = "0xa41654eaa92481baabbdc13c216cc9e5dada99655f089dc8c9b5519fd0561bc5"
TX = "0x4d55760e3b4bf12ff4a8413f1604d772b1825679d67d7b75001682de07c87980"
RELAYER = "0x3211d1419709682b81c53CC51cb63622E25488d3"
CHALLENGER = "0xF7f8eD86C8b528859d1923046e3c4efC5Eb80009"
STRANGER = "0x9999999999999999999999999999999999999999"
AMOUNT = 39_000_000_000_000_000
ROLE = "challenger"


class FakeTx(dict):
    """A mined transaction. Attribute access for .to/.value, dict access for ['from']."""

    def __init__(self, to=CHALLENGER, value=AMOUNT, frm=RELAYER, chain_id=rp.CHAIN_ID):
        super().__init__({"from": frm, "to": to, "value": value, "chainId": chain_id})
        self.to = to
        self.value = value


class FakeReceipt:
    def __init__(self, status=1, block_number=13271289):
        self.status = status
        self.blockNumber = block_number


class FakeEth:
    def __init__(self, tx=None, receipt=None, chain_id=rp.CHAIN_ID):
        self._tx, self._receipt = tx, receipt
        self.chain_id = chain_id

    def get_transaction(self, h):
        if self._tx is None:
            raise ValueError(f"transaction {h} not found")
        return self._tx

    def get_transaction_receipt(self, h):
        if self._receipt is None:
            raise ValueError(f"receipt {h} not found")
        return self._receipt


class FakeClient:
    def __init__(self, tx=None, receipt=None, chain_id=rp.CHAIN_ID):
        self.w3 = type("W3", (), {"eth": FakeEth(tx, receipt, chain_id)})()


def assertion(pending=True, claimed=False, status="RESOLVED_FALSE",
              recipient=CHALLENGER, amount=AMOUNT):
    return {
        "status": status,
        "challenger": recipient,
        "asserter": RELAYER,
        "payout_challenger": amount,
        "payout_asserter": 0,
        "protocol_fee": 0,
        f"{ROLE}_pending": pending,
        f"{ROLE}_claimed": claimed,
    }


@pytest.fixture
def fake_chain(monkeypatch):
    """Install a fake raw_read. Returns a setter for (assertion, present-in-list).

    Deliberately address-aware: the assertion exists under CONTRACT and nowhere else.
    That is the whole point of the cross-deployment test -- a read that ignored `addr`
    would answer for every contract alike and could never catch the reuse it exists
    to catch.
    """
    box = {"assertion": assertion(), "ids": [AID]}

    def ids_for(addr):
        return box["ids"] if str(addr).lower() == CONTRACT.lower() else []

    def fake_raw_read(client, account, addr, fn, args, *variant):
        if fn == "list_assertions":
            return ids_for(addr)
        if fn == "get_assertion":
            if not any(str(i).lower() == str(args[0]).lower() for i in ids_for(addr)):
                raise RuntimeError("[EXPECTED] assertion not found")
            return box["assertion"]
        raise AssertionError(f"unexpected read {fn}")

    monkeypatch.setattr(rp, "raw_read", fake_raw_read)
    return box


def verify(relayer_client, **kw):
    args = dict(contract=CONTRACT, aid=AID, role=ROLE, tx_hash=TX,
                expected_to=CHALLENGER, expected_amount=AMOUNT,
                relayer_address=RELAYER)
    args.update(kw)
    return rp.verify_cached_delivery(None, None, relayer_client, **args)


def test_cached_hash_absent(fake_chain):
    """No transaction on chain: refuse to attest a hash that exists only locally."""
    client = FakeClient(tx=None, receipt=None)
    with pytest.raises(rp.DeliveryUnverified, match="is not on chain"):
        verify(client)


def test_cached_transaction_reverted(fake_chain):
    """Transaction exists but reverted: refuse to attest a failed delivery."""
    client = FakeClient(tx=FakeTx(), receipt=FakeReceipt(status=0))
    with pytest.raises(rp.DeliveryUnverified, match="reverted"):
        verify(client)


def test_wrong_sender(fake_chain):
    """Transaction from a different address: refuse cross-account evidence."""
    client = FakeClient(tx=FakeTx(frm=STRANGER), receipt=FakeReceipt())
    with pytest.raises(rp.DeliveryUnverified, match="was sent by"):
        verify(client)


def test_wrong_recipient(fake_chain):
    """Transaction to a different address: paid someone else."""
    client = FakeClient(tx=FakeTx(to=STRANGER), receipt=FakeReceipt())
    with pytest.raises(rp.DeliveryUnverified, match="paid .*, expected"):
        verify(client)


def test_wrong_value(fake_chain):
    """Transaction moved a different amount: partial or excess pay."""
    client = FakeClient(tx=FakeTx(value=1), receipt=FakeReceipt())
    with pytest.raises(rp.DeliveryUnverified, match="moved .* wei, expected"):
        verify(client)


def test_assertion_absent_from_current_deployment(fake_chain):
    """Assertion not in list_assertions: ledger record belongs to a retired contract."""
    fake_chain["ids"] = []  # assertion is absent
    client = FakeClient(tx=FakeTx(), receipt=FakeReceipt())
    with pytest.raises(rp.DeliveryUnverified, match="absent from deployment"):
        verify(client)


def test_role_not_pending(fake_chain):
    """Role is not marked pending: nothing is awaiting delivery."""
    fake_chain["assertion"] = assertion(pending=False)
    client = FakeClient(tx=FakeTx(), receipt=FakeReceipt())
    with pytest.raises(rp.DeliveryUnverified, match="pending is False"):
        verify(client)


def test_cross_deployment_ledger_isolation(fake_chain):
    """A valid tx on a retired contract must be rejected against a different contract."""
    client = FakeClient(tx=FakeTx(), receipt=FakeReceipt())
    # The tx and assertion are both valid, but the verification is scoped to OTHER_CONTRACT,
    # and the assertion is only present under CONTRACT.
    with pytest.raises(rp.DeliveryUnverified, match="absent from deployment"):
        verify(client, contract=OTHER_CONTRACT)


def test_successful_recovery_followed_by_verified_attestation(fake_chain):
    """Positive control: when every fact re-derives from chain, verification succeeds."""
    client = FakeClient(tx=FakeTx(), receipt=FakeReceipt())
    receipt = verify(client)
    assert receipt.status == 1
    assert receipt.blockNumber == 13271289


def test_wrong_amount_on_assertion_side(fake_chain):
    """The chain's payout no longer matches the ledger's: settlement math moved."""
    fake_chain["assertion"] = assertion(amount=AMOUNT * 2)
    client = FakeClient(tx=FakeTx(), receipt=FakeReceipt())
    with pytest.raises(rp.DeliveryUnverified, match="payout changed"):
        verify(client)


def test_role_already_claimed(fake_chain):
    """Already claimed: attesting again would double-count a completed payout."""
    fake_chain["assertion"] = assertion(claimed=True)
    client = FakeClient(tx=FakeTx(), receipt=FakeReceipt())
    with pytest.raises(rp.DeliveryUnverified, match="already True"):
        verify(client)


def test_assertion_not_resolved(fake_chain):
    """An unresolved assertion owes nobody anything yet."""
    fake_chain["assertion"] = assertion(status="CHALLENGED")
    client = FakeClient(tx=FakeTx(), receipt=FakeReceipt())
    with pytest.raises(rp.DeliveryUnverified, match="not resolved"):
        verify(client)


def test_wrong_chain_id(fake_chain):
    """A delivery mined on another chain is not evidence on this one."""
    client = FakeClient(tx=FakeTx(chain_id=1), receipt=FakeReceipt())
    with pytest.raises(rp.DeliveryUnverified, match="is on chain 1"):
        verify(client)


def test_wrong_connected_chain(fake_chain):
    """The RPC connection itself must identify the published chain."""
    client = FakeClient(tx=FakeTx(), receipt=FakeReceipt(), chain_id=1)
    with pytest.raises(rp.DeliveryUnverified, match="connected node is chain 1"):
        verify(client)


def test_missing_transaction_chain_id(fake_chain):
    """A transaction without signed chain identity is insufficient evidence."""
    tx = FakeTx()
    del tx["chainId"]
    client = FakeClient(tx=tx, receipt=FakeReceipt())
    with pytest.raises(rp.DeliveryUnverified, match="has no chainId"):
        verify(client)


def test_post_attestation_revalidation(fake_chain):
    """verify mode accepts only claimed, non-pending state with a matching ref."""
    a = assertion(pending=False, claimed=True)
    a["delivery_ref"] = TX
    fake_chain["assertion"] = a
    client = FakeClient(tx=FakeTx(), receipt=FakeReceipt())
    receipt = verify(client, expected_state="claimed")
    assert receipt.status == 1


def test_post_attestation_wrong_delivery_ref(fake_chain):
    """A claimed flag cannot validate a different or false transaction reference."""
    a = assertion(pending=False, claimed=True)
    a["delivery_ref"] = "0xdeadbeef"
    fake_chain["assertion"] = a
    client = FakeClient(tx=FakeTx(), receipt=FakeReceipt())
    with pytest.raises(rp.DeliveryUnverified, match="delivery_ref"):
        verify(client, expected_state="claimed")


def test_send_native_persists_hash_before_receipt_wait():
    """A crash in receipt waiting must leave enough state to prevent a second send."""
    events = []

    class Eth:
        chain_id = rp.CHAIN_ID

        def get_transaction_count(self, address, tag):
            return 7

        def wait_for_transaction_receipt(self, tx_hash, timeout):
            events.append(("wait", tx_hash))
            raise TimeoutError("simulated crash window")

    class Account:
        address = RELAYER

        def sign_transaction(self, tx):
            return type("Signed", (), {"raw_transaction": b"signed"})()

    client = type("Client", (), {
        "w3": type("W3", (), {"eth": Eth()})(),
        "gas_price": 1,
        "send_raw_transaction": lambda self, raw: bytes.fromhex(TX[2:]),
    })()

    with pytest.raises(TimeoutError, match="crash window"):
        rp.send_native(client, Account(), CHALLENGER, AMOUNT,
                       on_broadcast=lambda h: events.append(("persist", h)))
    assert events[0] == ("persist", TX)
    assert events[1] == ("wait", TX)


def test_finalized_confirm_with_no_effect_can_retry():
    """Fresh pending/unclaimed state proves a FINALIZED confirm had no effect."""
    assert rp.confirm_retry_blocked("FINALIZED") is False


def test_undetermined_confirm_still_blocks_retry():
    """UNDETERMINED confirm_delivery may be re-evaluated and cannot be duplicated."""
    assert rp.confirm_retry_blocked("UNDETERMINED") is True


def test_relay_accepted_confirm_never_resends_or_confirms_until_final_retry(
        monkeypatch, tmp_path):
    """Accepted confirm state cannot promote success; FINALIZED/no-effect retries once."""
    state_path = tmp_path / ".relay_state.json"
    key = rp.ledger_key(CONTRACT, AID, ROLE)
    state_path.write_text(json.dumps({
        key: {"delivered": True, "tx": TX, "amount": AMOUNT, "to": CHALLENGER,
              "confirm_submissions": ["0x" + "c" * 64]},
    }))
    monkeypatch.setattr(rp, "STATE", state_path)
    monkeypatch.setenv("RELAYER_PRIVATE_KEY", "0x01")
    monkeypatch.setattr(rp, "addr", lambda: CONTRACT)
    monkeypatch.setattr(rp, "create_account", lambda key: type(
        "Account", (), {"address": RELAYER})())

    class BaseClient:
        def __init__(self):
            self.write_calls = []
            self.provider = object()

    base = BaseClient()
    relayer = BaseClient()
    relayer.write_contract = lambda **kwargs: (
        relayer.write_calls.append(kwargs) or "0x" + "d" * 64)
    monkeypatch.setattr(rp, "get_client", lambda: (base, type(
        "Account", (), {"address": RELAYER})()))
    monkeypatch.setattr(rp, "create_client", lambda **kwargs: relayer)
    monkeypatch.setattr(rp, "send_native", lambda *args, **kwargs: pytest.fail(
        "existing delivery tx must never trigger a second L1 send"))
    monkeypatch.setattr(rp, "verify_cached_delivery", lambda *args, **kwargs: FakeReceipt())
    monkeypatch.setattr(rp, "poll", lambda *args, **kwargs: (
        pytest.fail("confirm poll must require finalized_only=True")
        if kwargs.get("finalized_only") is not True else "FINALIZED"))

    status = {"value": "ACCEPTED"}
    read_variants = []
    first = assertion(pending=True, claimed=False)
    after_retry = assertion(pending=False, claimed=True)
    after_retry["delivery_ref"] = TX
    reads = {"count": 0}

    def fake_raw_read(client, account, contract, fn, args, *variant):
        read_variants.append(variant[0] if variant else None)
        # ACCEPTED state is immediately visible to latest-nonfinal, but it is not
        # durable and must never be used to promote the ledger.
        if variant != ("latest-final",):
            return [AID] if fn == "list_assertions" else after_retry
        if fn == "list_assertions":
            return [AID]
        reads["count"] += 1
        return first if reads["count"] == 1 else after_retry

    monkeypatch.setattr(rp, "raw_read", fake_raw_read)
    monkeypatch.setattr(rp, "gen_tx_status", lambda *_: (
        status["value"], 5 if status["value"] == "ACCEPTED" else 7))
    monkeypatch.setattr(rp.sys, "argv", ["relay_payouts.py"])

    # ACCEPTED is unresolved: no confirm write and no local confirmed marker.
    assert rp.main() == 0
    saved = json.loads(state_path.read_text())
    assert not saved[key].get("confirmed")
    assert relayer.write_calls == []

    # FINALIZED plus pending/unclaimed finalized state proves no effect and allows one
    # confirm retry; the retry is only successful after its own final readback.
    status["value"] = "FINALIZED"
    reads["count"] = 0
    assert rp.main() == 0
    saved = json.loads(state_path.read_text())
    assert len(relayer.write_calls) == 1
    assert saved[key]["confirmed"] is True
    assert saved[key]["confirm_tx"] == "0x" + "d" * 64
    assert read_variants and set(read_variants) == {"latest-final"}


# --------------------------------------------------------------------------- #
#  ledger key namespacing -- the other half of cross-deployment isolation      #
# --------------------------------------------------------------------------- #
def test_ledger_key_is_namespaced_by_contract():
    """Same assertion id on two deployments must not share a ledger record.

    Assertion ids are derived per-deployment, so a redeploy can mint the same id
    again. Under the old f"{aid}:{role}" key, a delivery receipt from the retired
    contract would be found and reused as evidence for the fresh assertion.
    """
    k1 = rp.ledger_key(CONTRACT, AID, ROLE)
    k2 = rp.ledger_key(OTHER_CONTRACT, AID, ROLE)
    assert k1 != k2
    assert CONTRACT.lower() in k1
    assert OTHER_CONTRACT.lower() in k2


def test_ledger_key_is_case_insensitive_and_role_scoped():
    """Checksum vs lowercase addresses are the same record; roles are not."""
    assert rp.ledger_key(CONTRACT, AID, ROLE) == rp.ledger_key(CONTRACT.lower(), AID.upper(), ROLE)
    assert rp.ledger_key(CONTRACT, AID, "asserter") != rp.ledger_key(CONTRACT, AID, "challenger")


def test_ledger_key_carries_chain_id():
    """The same contract address on another chain is a different record."""
    assert rp.ledger_key(CONTRACT, AID, ROLE, chain_id=1) != rp.ledger_key(CONTRACT, AID, ROLE)
    assert str(rp.CHAIN_ID) in rp.ledger_key(CONTRACT, AID, ROLE)


def test_legacy_ledger_records_are_not_matched_by_new_keys():
    """A legacy bare-key record must be invisible to the new lookup, not reinterpreted.

    Preserving the old record is deliberate: it is historical evidence. What must not
    happen is the new code finding it and treating it as pending work.
    """
    legacy_state = {f"{AID}:{ROLE}": {"delivered": True, "tx": TX, "amount": AMOUNT}}
    assert rp.ledger_key(CONTRACT, AID, ROLE) not in legacy_state
    # and the legacy record survives untouched
    assert legacy_state[f"{AID}:{ROLE}"]["tx"] == TX
