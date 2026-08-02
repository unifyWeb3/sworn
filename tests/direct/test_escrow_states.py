"""Focused tests for the example escrow's state transitions.

The defect these exist to prevent: contracts/consumer_escrow.py used to treat
`read_truth()` as a two-way switch — "resolved and true" released to the beneficiary,
*everything else* refunded the depositor. That made a PENDING or CHALLENGED assertion
trigger a permanent, irreversible refund while the dispute was still running. An
asserter who went on to win would already have lost the escrow.

These drive contracts/consumer_escrow.py **as written** against a real
contracts/sworn.py through the glstub harness — including the cross-contract
`read_truth()` call — so the truth values under test are produced by SWORN's own
lifecycle rather than hand-stubbed dicts.
"""
import pytest

from conftest import BOND, escrow_mod, register_onchain, settle, swear_and_challenge
import glstub

DEPOSIT = 50_000_000_000_000_000       # 0.05 GEN
ERR_NOT_YET = "[EXPECTED] sworn truth not yet resolved"
ERR_TRUTH_NOT_FOUND = "[EXPECTED] no such sworn assertion"
ERR_ALREADY_SETTLED = "[EXPECTED] already settled"


def _err(excinfo):
    return str(excinfo.value.data)


@pytest.fixture
def escrow_onchain(chain, escrow, actors):
    """Beneficiary and depositor verified as native-transfer recipients, so a decided
    escrow settles inside the release() transaction."""
    for role in ("beneficiary", "asserter"):
        register_onchain(chain, escrow, actors[role])
    return actors


@pytest.fixture
def escrow(chain, sworn):
    return glstub.deploy(escrow_mod.ConsumerEscrow, sworn.address.as_hex,
                         deployer=chain.new_address("dep"), chain=chain)


def _deposit(chain, escrow, actors, aid):
    return chain.call(escrow, "deposit", aid, actors["beneficiary"].as_hex,
                      sender=actors["asserter"], value=DEPOSIT)


def _pending(chain, sworn, actors):
    return chain.call(sworn, "swear", "A claim still inside its window.", "WEB_EVENT",
                      ["https://example.com"], "", "",
                      sender=actors["asserter"], value=BOND)


# --------------------------------------------------------------------------- #
#  the wait states — none of these may move money, in either direction         #
# --------------------------------------------------------------------------- #
def test_pending_does_not_refund(chain, sworn, escrow, actors):
    aid = _pending(chain, sworn, actors)
    eid = _deposit(chain, escrow, actors, aid)
    assert sworn.assertions.get(aid).status == "PENDING"

    depositor_before = chain.balance_of(actors["asserter"])
    beneficiary_before = chain.balance_of(actors["beneficiary"])

    with pytest.raises(Exception) as ei:
        chain.call(escrow, "release", eid, sender=actors["asserter"])
    assert _err(ei) == ERR_NOT_YET

    e = escrow.escrows.get(eid)
    assert e.settled is False and e.outcome == ""
    assert int(escrow.balance) == DEPOSIT, "the escrow must still hold the deposit"
    assert chain.balance_of(actors["asserter"]) == depositor_before
    assert chain.balance_of(actors["beneficiary"]) == beneficiary_before


def test_challenged_does_not_refund(chain, sworn, escrow, actors):
    """The case that matters most: a live dispute must not settle anything."""
    aid = swear_and_challenge(chain, sworn, actors,
                              statement="A claim someone has bonded against.")
    eid = _deposit(chain, escrow, actors, aid)
    assert sworn.assertions.get(aid).status == "CHALLENGED"

    with pytest.raises(Exception) as ei:
        chain.call(escrow, "release", eid, sender=actors["challenger"])
    assert _err(ei) == ERR_NOT_YET

    e = escrow.escrows.get(eid)
    assert e.settled is False and e.outcome == ""
    assert int(escrow.balance) == DEPOSIT


def test_resolving_does_not_refund(chain, sworn, escrow, actors):
    aid = swear_and_challenge(chain, sworn, actors,
                              statement="A claim mid-consensus.")
    sworn.assertions.get(aid).status = "RESOLVING"
    eid = _deposit(chain, escrow, actors, aid)

    with pytest.raises(Exception) as ei:
        chain.call(escrow, "release", eid, sender=actors["asserter"])
    assert _err(ei) == ERR_NOT_YET

    assert escrow.escrows.get(eid).settled is False
    assert int(escrow.balance) == DEPOSIT


def test_unknown_assertion_is_distinguishable_from_waiting(chain, escrow, actors):
    """'nothing to settle against' and 'wait' are different errors, deliberately —
    a caller polling for resolution must not confuse them."""
    eid = chain.call(escrow, "deposit", "0xdeadbeef", actors["beneficiary"].as_hex,
                     sender=actors["asserter"], value=DEPOSIT)

    with pytest.raises(Exception) as ei:
        chain.call(escrow, "release", eid, sender=actors["asserter"])
    assert _err(ei) == ERR_TRUTH_NOT_FOUND
    assert _err(ei) != ERR_NOT_YET
    assert escrow.escrows.get(eid).settled is False


# --------------------------------------------------------------------------- #
#  the settled states — money moves, once, in the right direction              #
# --------------------------------------------------------------------------- #
def test_true_releases_to_beneficiary(chain, sworn, escrow, actors, escrow_onchain):
    aid = swear_and_challenge(chain, sworn, actors)
    eid = _deposit(chain, escrow, actors, aid)
    settle(chain, sworn, aid, "TRUE")

    before = chain.balance_of(actors["beneficiary"])
    chain.call(escrow, "release", eid, sender=actors["outsider"])

    e = escrow.escrows.get(eid)
    assert e.settled is True and e.outcome == "RELEASED"
    assert chain.balance_of(actors["beneficiary"]) - before == DEPOSIT
    assert int(escrow.balance) == 0


def test_false_refunds_depositor(chain, sworn, escrow, actors, escrow_onchain):
    aid = swear_and_challenge(chain, sworn, actors)
    eid = _deposit(chain, escrow, actors, aid)
    settle(chain, sworn, aid, "FALSE")

    before = chain.balance_of(actors["asserter"])
    beneficiary_before = chain.balance_of(actors["beneficiary"])
    chain.call(escrow, "release", eid, sender=actors["outsider"])

    e = escrow.escrows.get(eid)
    assert e.settled is True and e.outcome == "REFUNDED"
    assert chain.balance_of(actors["asserter"]) - before == DEPOSIT
    assert chain.balance_of(actors["beneficiary"]) == beneficiary_before


def test_unresolvable_refunds_depositor(chain, sworn, escrow, actors, escrow_onchain):
    """Documented choice (docs/BUILD.md): an unproven condition returns the money."""
    aid = swear_and_challenge(chain, sworn, actors)
    eid = _deposit(chain, escrow, actors, aid)
    settle(chain, sworn, aid, "UNRESOLVABLE")

    before = chain.balance_of(actors["asserter"])
    chain.call(escrow, "release", eid, sender=actors["outsider"])

    e = escrow.escrows.get(eid)
    assert e.settled is True and e.outcome == "REFUNDED"
    assert chain.balance_of(actors["asserter"]) - before == DEPOSIT


def test_unchallenged_true_releases_to_beneficiary(chain, sworn, escrow, actors, escrow_onchain):
    """The optimistic path resolves TRUE too, and the escrow follows it."""
    aid = _pending(chain, sworn, actors)
    eid = _deposit(chain, escrow, actors, aid)
    chain.datetime = "2026-01-03T00:00:00+00:00"          # past the 24h window
    chain.call(sworn, "finalize_unchallenged", aid, sender=actors["outsider"])

    before = chain.balance_of(actors["beneficiary"])
    chain.call(escrow, "release", eid, sender=actors["outsider"])
    assert escrow.escrows.get(eid).outcome == "RELEASED"
    assert chain.balance_of(actors["beneficiary"]) - before == DEPOSIT


# --------------------------------------------------------------------------- #
#  waiting leaves the escrow usable                                            #
# --------------------------------------------------------------------------- #
def test_escrow_still_callable_after_early_attempt(chain, sworn, escrow, actors, escrow_onchain):
    """An early release() must be a no-op the escrow can recover from: the same
    escrow settles correctly once SWORN actually resolves."""
    aid = swear_and_challenge(chain, sworn, actors)
    eid = _deposit(chain, escrow, actors, aid)

    snapshot = dict(escrow.escrows.get(eid).__dict__)
    for _ in range(3):                                     # poll a few times, as a consumer would
        with pytest.raises(Exception) as ei:
            chain.call(escrow, "release", eid, sender=actors["asserter"])
        assert _err(ei) == ERR_NOT_YET
    assert escrow.escrows.get(eid).__dict__ == snapshot, "escrow state must be untouched"
    assert int(escrow.balance) == DEPOSIT

    settle(chain, sworn, aid, "TRUE")
    before = chain.balance_of(actors["beneficiary"])
    chain.call(escrow, "release", eid, sender=actors["asserter"])

    assert escrow.escrows.get(eid).outcome == "RELEASED"
    assert chain.balance_of(actors["beneficiary"]) - before == DEPOSIT


def test_early_attempt_does_not_block_a_later_refund(chain, sworn, escrow, actors, escrow_onchain):
    """Same, in the refund direction — waiting must not bias the eventual outcome."""
    aid = swear_and_challenge(chain, sworn, actors)
    eid = _deposit(chain, escrow, actors, aid)

    with pytest.raises(Exception) as ei:
        chain.call(escrow, "release", eid, sender=actors["asserter"])
    assert _err(ei) == ERR_NOT_YET

    settle(chain, sworn, aid, "FALSE")
    before = chain.balance_of(actors["asserter"])
    chain.call(escrow, "release", eid, sender=actors["asserter"])
    assert escrow.escrows.get(eid).outcome == "REFUNDED"
    assert chain.balance_of(actors["asserter"]) - before == DEPOSIT


def test_release_is_once_only(chain, sworn, escrow, actors, escrow_onchain):
    aid = swear_and_challenge(chain, sworn, actors)
    eid = _deposit(chain, escrow, actors, aid)
    settle(chain, sworn, aid, "TRUE")
    chain.call(escrow, "release", eid, sender=actors["outsider"])

    after = chain.balance_of(actors["beneficiary"])
    with pytest.raises(Exception) as ei:
        chain.call(escrow, "release", eid, sender=actors["outsider"])
    assert _err(ei) == ERR_ALREADY_SETTLED
    assert chain.balance_of(actors["beneficiary"]) == after


# --------------------------------------------------------------------------- #
#  delivery routing — a decided escrow is not a delivered escrow               #
# --------------------------------------------------------------------------- #
def test_wallet_beneficiary_is_not_marked_settled(chain, sworn, escrow, actors):
    """The escrow's version of the same trap SWORN's claims avoid.

    A native transfer to a wallet is a silent no-op on this runner. If release() marked
    the escrow settled anyway, the deposit would read as paid out while still sitting in
    custody. Unregistered recipient => pending, not settled, and the money stays put.
    """
    aid = swear_and_challenge(chain, sworn, actors)
    eid = _deposit(chain, escrow, actors, aid)
    settle(chain, sworn, aid, "TRUE")

    before = chain.balance_of(actors["beneficiary"])
    chain.call(escrow, "release", eid, sender=actors["outsider"])

    e = escrow.escrows.get(eid)
    assert e.outcome == "RELEASED", "the verdict is still recorded"
    assert e.pending is True
    assert e.settled is False, "not delivered yet — must not read as settled"
    assert chain.balance_of(actors["beneficiary"]) == before
    assert int(escrow.balance) == DEPOSIT


def test_pending_escrow_cannot_be_released_again(chain, sworn, escrow, actors):
    aid = swear_and_challenge(chain, sworn, actors)
    eid = _deposit(chain, escrow, actors, aid)
    settle(chain, sworn, aid, "TRUE")
    chain.call(escrow, "release", eid, sender=actors["outsider"])

    with pytest.raises(Exception) as ei:
        chain.call(escrow, "release", eid, sender=actors["outsider"])
    assert _err(ei) == ERR_ALREADY_SETTLED
    assert int(escrow.balance) == DEPOSIT


def test_relayer_confirmation_settles_the_escrow(chain, sworn, escrow, actors):
    aid = swear_and_challenge(chain, sworn, actors)
    eid = _deposit(chain, escrow, actors, aid)
    settle(chain, sworn, aid, "FALSE")
    chain.call(escrow, "set_relayer", actors["outsider"].as_hex, sender=escrow.admin)
    chain.call(escrow, "release", eid, sender=actors["outsider"])
    assert escrow.escrows.get(eid).settled is False

    chain.call(escrow, "confirm_delivery", eid, "0xfeed", sender=actors["outsider"])
    e = escrow.escrows.get(eid)
    assert e.settled is True and e.pending is False
    assert e.outcome == "REFUNDED" and e.delivery_ref == "0xfeed"


def test_escrow_confirmation_requires_the_relayer(chain, sworn, escrow, actors):
    aid = swear_and_challenge(chain, sworn, actors)
    eid = _deposit(chain, escrow, actors, aid)
    settle(chain, sworn, aid, "TRUE")
    chain.call(escrow, "set_relayer", actors["outsider"].as_hex, sender=escrow.admin)
    chain.call(escrow, "release", eid, sender=actors["asserter"])

    with pytest.raises(Exception) as ei:
        chain.call(escrow, "confirm_delivery", eid, "0x1", sender=actors["beneficiary"])
    assert _err(ei) == "[EXPECTED] settlement relayer only"
    assert escrow.escrows.get(eid).settled is False


def test_contract_beneficiary_settles_onchain(chain, sworn, escrow, actors, escrow_onchain):
    """The counterpart: a verified recipient really is paid out of custody."""
    aid = swear_and_challenge(chain, sworn, actors)
    eid = _deposit(chain, escrow, actors, aid)
    settle(chain, sworn, aid, "TRUE")

    before = chain.balance_of(actors["beneficiary"])
    chain.call(escrow, "release", eid, sender=actors["outsider"])

    e = escrow.escrows.get(eid)
    assert e.settled is True and e.pending is False
    assert chain.balance_of(actors["beneficiary"]) - before == DEPOSIT
    assert int(escrow.balance) == 0
