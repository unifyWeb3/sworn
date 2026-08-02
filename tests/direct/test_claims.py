"""Focused tests for bond settlement: separate, idempotent, per-recipient claims.

These drive contracts/sworn.py **as written** through the glstub harness (see
tests/direct/glstub.py), so every assertion below is about the real claim code and the
real slash math — not a mirror of it. Value movement is real within the harness: a
payable call credits the contract, `emit_transfer` debits it, and a raise reverts
storage *and* balances, which is what makes "moves no value" checkable.

Covered: the five invariants documented in contracts/sworn.py's settlement section and
in docs/CONSENSUS_DESIGN.md — idempotency, authorization, conservation,
ordering-independence, and no-claims-before-resolution.
"""
import pytest

from conftest import BOND, settle, swear_and_challenge

TRUE, FALSE, UNRESOLVABLE = "TRUE", "FALSE", "UNRESOLVABLE"
ERR_NOTHING = "[EXPECTED] nothing to claim"
ERR_NOT_A_PARTY = "[EXPECTED] caller is not this party to the assertion"
ERR_WRONG_STATUS = "[EXPECTED] wrong status for this action"
ERR_NOT_ADMIN = "[EXPECTED] admin only"


def _err(excinfo):
    return str(excinfo.value.data)


# --------------------------------------------------------------------------- #
#  the happy path: each recipient is paid, exactly once                        #
# --------------------------------------------------------------------------- #
def test_claim_asserter_once(chain, sworn, actors):
    """A TRUE verdict pays the asserter their bond plus the slashed challenger bond."""
    aid = swear_and_challenge(chain, sworn, actors)
    a = settle(chain, sworn, aid, TRUE)
    owed = int(a.payout_asserter)
    assert owed > BOND, "winner must take more than their own bond back"

    before = chain.balance_of(actors["asserter"])
    contract_before = int(sworn.balance)

    chain.call(sworn, "claim_asserter", aid, sender=actors["asserter"])

    assert chain.balance_of(actors["asserter"]) - before == owed
    assert contract_before - int(sworn.balance) == owed
    assert sworn.assertions.get(aid).asserter_claimed is True
    assert sworn.assertions.get(aid).challenger_claimed is False


def test_claim_challenger_once(chain, sworn, actors):
    """A FALSE verdict pays the challenger their bond plus the slashed asserter bond."""
    aid = swear_and_challenge(chain, sworn, actors)
    a = settle(chain, sworn, aid, FALSE)
    owed = int(a.payout_challenger)
    assert owed > BOND

    before = chain.balance_of(actors["challenger"])
    chain.call(sworn, "claim_challenger", aid, sender=actors["challenger"])

    assert chain.balance_of(actors["challenger"]) - before == owed
    assert sworn.assertions.get(aid).challenger_claimed is True
    assert sworn.assertions.get(aid).asserter_claimed is False


# --------------------------------------------------------------------------- #
#  invariant 1 — idempotency                                                   #
# --------------------------------------------------------------------------- #
def test_claim_twice_is_rejected(chain, sworn, actors):
    """The second claim raises ERR_NOTHING_TO_CLAIM and moves not one wei."""
    aid = swear_and_challenge(chain, sworn, actors)
    settle(chain, sworn, aid, TRUE)
    chain.call(sworn, "claim_asserter", aid, sender=actors["asserter"])

    balance_after_first = chain.balance_of(actors["asserter"])
    contract_after_first = int(sworn.balance)

    with pytest.raises(Exception) as ei:
        chain.call(sworn, "claim_asserter", aid, sender=actors["asserter"])
    assert _err(ei) == ERR_NOTHING

    assert chain.balance_of(actors["asserter"]) == balance_after_first
    assert int(sworn.balance) == contract_after_first


def test_claim_twice_via_router_is_rejected(chain, sworn, actors):
    """The claim_bond() compatibility router inherits the same once-only guarantee."""
    aid = swear_and_challenge(chain, sworn, actors)
    settle(chain, sworn, aid, FALSE)
    chain.call(sworn, "claim_bond", aid, sender=actors["challenger"])

    before = chain.balance_of(actors["challenger"])
    with pytest.raises(Exception) as ei:
        chain.call(sworn, "claim_bond", aid, sender=actors["challenger"])
    assert _err(ei) == ERR_NOTHING
    assert chain.balance_of(actors["challenger"]) == before


def test_no_path_allows_double_payment(chain, sworn, actors):
    """Mixing the direct claim and the router must not open a second payout."""
    aid = swear_and_challenge(chain, sworn, actors)
    a = settle(chain, sworn, aid, TRUE)
    owed = int(a.payout_asserter)

    before = chain.balance_of(actors["asserter"])
    chain.call(sworn, "claim_bond", aid, sender=actors["asserter"])
    with pytest.raises(Exception) as ei:
        chain.call(sworn, "claim_asserter", aid, sender=actors["asserter"])
    assert _err(ei) == ERR_NOTHING
    assert chain.balance_of(actors["asserter"]) - before == owed  # paid exactly once


# --------------------------------------------------------------------------- #
#  invariant 4 — ordering-independence                                         #
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("first", ["asserter", "challenger"])
def test_claims_are_independent(chain, sworn, actors, first):
    """Either party may claim first; neither blocks nor consumes the other's share.

    UNRESOLVABLE is the only verdict where both sides are owed something at once,
    which makes it the case where independence actually has teeth.
    """
    aid = swear_and_challenge(chain, sworn, actors)
    a = settle(chain, sworn, aid, UNRESOLVABLE)
    owed_a, owed_c = int(a.payout_asserter), int(a.payout_challenger)
    assert owed_a > 0 and owed_c > 0

    order = ["asserter", "challenger"] if first == "asserter" else ["challenger", "asserter"]
    before = {r: chain.balance_of(actors[r]) for r in order}

    for role in order:
        method = "claim_asserter" if role == "asserter" else "claim_challenger"
        chain.call(sworn, method, aid, sender=actors[role])

    assert chain.balance_of(actors["asserter"]) - before["asserter"] == owed_a
    assert chain.balance_of(actors["challenger"]) - before["challenger"] == owed_c


def test_one_claim_does_not_flag_the_other(chain, sworn, actors):
    aid = swear_and_challenge(chain, sworn, actors)
    settle(chain, sworn, aid, UNRESOLVABLE)
    chain.call(sworn, "claim_asserter", aid, sender=actors["asserter"])

    a = sworn.assertions.get(aid)
    assert a.asserter_claimed is True
    assert a.challenger_claimed is False, "asserter's claim must not consume the challenger's"


# --------------------------------------------------------------------------- #
#  invariant 2 — authorization                                                 #
# --------------------------------------------------------------------------- #
def test_non_party_cannot_claim(chain, sworn, actors):
    aid = swear_and_challenge(chain, sworn, actors)
    settle(chain, sworn, aid, TRUE)
    before = int(sworn.balance)

    for method in ("claim_asserter", "claim_challenger", "claim_bond"):
        with pytest.raises(Exception) as ei:
            chain.call(sworn, method, aid, sender=actors["outsider"])
        assert _err(ei) == ERR_NOT_A_PARTY
    assert int(sworn.balance) == before


def test_asserter_cannot_take_challengers_share(chain, sworn, actors):
    """And vice versa — the cross-claim is an authorization failure, not a payout."""
    aid = swear_and_challenge(chain, sworn, actors)
    settle(chain, sworn, aid, UNRESOLVABLE)
    before = int(sworn.balance)

    with pytest.raises(Exception) as ei:
        chain.call(sworn, "claim_challenger", aid, sender=actors["asserter"])
    assert _err(ei) == ERR_NOT_A_PARTY

    with pytest.raises(Exception) as ei:
        chain.call(sworn, "claim_asserter", aid, sender=actors["challenger"])
    assert _err(ei) == ERR_NOT_A_PARTY

    assert int(sworn.balance) == before


# --------------------------------------------------------------------------- #
#  invariant 5 — nothing is claimable before resolution                        #
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("status", ["PENDING", "CHALLENGED", "RESOLVING"])
def test_claim_before_resolution_rejected(chain, sworn, actors, status):
    """PENDING, CHALLENGED and RESOLVING are all unclaimable, for every entry point."""
    aid = chain.call(sworn, "swear", "A statement under bond.", "WEB_EVENT",
                     ["https://example.com"], "", "",
                     sender=actors["asserter"], value=BOND)
    if status in ("CHALLENGED", "RESOLVING"):
        chain.call(sworn, "challenge", aid, sender=actors["challenger"], value=BOND)
    if status == "RESOLVING":
        sworn.assertions.get(aid).status = "RESOLVING"

    assert sworn.assertions.get(aid).status == status
    contract_before = int(sworn.balance)

    for method, who in (("claim_asserter", "asserter"),
                        ("claim_challenger", "challenger"),
                        ("claim_bond", "asserter")):
        with pytest.raises(Exception) as ei:
            chain.call(sworn, method, aid, sender=actors[who])
        assert _err(ei) == ERR_WRONG_STATUS
    assert int(sworn.balance) == contract_before, "no value may leave before resolution"


# --------------------------------------------------------------------------- #
#  invariant 3 — conservation                                                  #
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("label", [TRUE, FALSE, UNRESOLVABLE])
def test_conservation(chain, sworn, actors, label):
    """payout_asserter + payout_challenger + protocol_fee == bond + challenger_bond.

    Integer-exact, no floats, for every label. This is the identity that makes the
    per-recipient claims safe: the three claims between them release exactly the
    custodied total and never a wei more.
    """
    aid = swear_and_challenge(chain, sworn, actors)
    a = settle(chain, sworn, aid, label)

    custodied = int(a.bond) + int(a.challenger_bond)
    paid_out = int(a.payout_asserter) + int(a.payout_challenger) + int(a.protocol_fee)
    assert paid_out == custodied, f"{label}: {paid_out} != {custodied}"
    assert int(sworn.balance) == custodied, "contract must hold exactly what it owes"


def test_conservation_unchallenged(chain, sworn, actors):
    """The optimistic path too: an unchallenged assertion returns the bond in full."""
    aid = chain.call(sworn, "swear", "Nobody disputes this.", "WEB_EVENT",
                     ["https://example.com"], "", "",
                     sender=actors["asserter"], value=BOND)
    chain.datetime = "2026-01-03T00:00:00+00:00"          # past the 24h window
    chain.call(sworn, "finalize_unchallenged", aid, sender=actors["outsider"])

    a = sworn.assertions.get(aid)
    assert a.status == "RESOLVED_TRUE"
    assert int(a.payout_asserter) + int(a.payout_challenger) + int(a.protocol_fee) == BOND


@pytest.mark.parametrize("label", [TRUE, FALSE, UNRESOLVABLE])
def test_all_claims_drain_custody_exactly(chain, sworn, actors, label):
    """End to end: after every owed party claims, the contract holds nothing left."""
    aid = swear_and_challenge(chain, sworn, actors)
    a = settle(chain, sworn, aid, label)

    if int(a.payout_asserter) > 0:
        chain.call(sworn, "claim_asserter", aid, sender=actors["asserter"])
    if int(a.payout_challenger) > 0:
        chain.call(sworn, "claim_challenger", aid, sender=actors["challenger"])
    if int(a.protocol_fee) > 0:
        chain.call(sworn, "claim_protocol_fee", aid, sender=actors["admin"])

    assert int(sworn.balance) == 0, "custody must be fully released, and no more"


# --------------------------------------------------------------------------- #
#  protocol fee                                                                #
# --------------------------------------------------------------------------- #
def test_protocol_fee_claim_idempotent(chain, sworn, actors):
    """Admin-only, once, and it does not double-count against protocol_fees."""
    aid = swear_and_challenge(chain, sworn, actors)
    a = settle(chain, sworn, aid, TRUE)
    fee = int(a.protocol_fee)
    assert fee > 0
    assert int(sworn.protocol_fees) == fee

    before = chain.balance_of(actors["admin"])
    chain.call(sworn, "claim_protocol_fee", aid, sender=actors["admin"])
    assert chain.balance_of(actors["admin"]) - before == fee
    assert int(sworn.protocol_fees) == 0, "accrued-unwithdrawn must drop by the fee"
    assert int(sworn.protocol_fees_claimed) == fee

    admin_after = chain.balance_of(actors["admin"])
    with pytest.raises(Exception) as ei:
        chain.call(sworn, "claim_protocol_fee", aid, sender=actors["admin"])
    assert _err(ei) == ERR_NOTHING
    assert chain.balance_of(actors["admin"]) == admin_after
    assert int(sworn.protocol_fees_claimed) == fee, "must not double-count"


def test_protocol_fee_is_admin_only(chain, sworn, actors):
    aid = swear_and_challenge(chain, sworn, actors)
    settle(chain, sworn, aid, TRUE)
    before = int(sworn.balance)

    for role in ("asserter", "challenger", "outsider"):
        with pytest.raises(Exception) as ei:
            chain.call(sworn, "claim_protocol_fee", aid, sender=actors[role])
        assert _err(ei) == ERR_NOT_ADMIN
    assert int(sworn.balance) == before


def test_protocol_fee_accounting_across_two_assertions(chain, sworn, actors):
    """Two disputes accrue independently; claiming one leaves the other's fee intact."""
    aid1 = swear_and_challenge(chain, sworn, actors, statement="First disputed claim.")
    a1 = settle(chain, sworn, aid1, TRUE)
    aid2 = swear_and_challenge(chain, sworn, actors, statement="Second disputed claim.")
    a2 = settle(chain, sworn, aid2, FALSE)

    total = int(a1.protocol_fee) + int(a2.protocol_fee)
    assert int(sworn.protocol_fees) == total

    chain.call(sworn, "claim_protocol_fee", aid1, sender=actors["admin"])
    assert int(sworn.protocol_fees) == int(a2.protocol_fee)
    assert int(sworn.protocol_fees_claimed) == int(a1.protocol_fee)

    chain.call(sworn, "claim_protocol_fee", aid2, sender=actors["admin"])
    assert int(sworn.protocol_fees) == 0
    assert int(sworn.protocol_fees_claimed) == total


# --------------------------------------------------------------------------- #
#  custody safety                                                              #
# --------------------------------------------------------------------------- #
def test_claim_with_zero_payout_is_rejected(chain, sworn, actors):
    """A TRUE verdict owes the challenger nothing — that is a rejection, not a no-op
    payout, and it must not set the flag."""
    aid = swear_and_challenge(chain, sworn, actors)
    a = settle(chain, sworn, aid, TRUE)
    assert int(a.payout_challenger) == 0

    with pytest.raises(Exception) as ei:
        chain.call(sworn, "claim_challenger", aid, sender=actors["challenger"])
    assert _err(ei) == ERR_NOTHING
    assert sworn.assertions.get(aid).challenger_claimed is False


def test_flag_not_set_when_transfer_fails(chain, sworn, actors):
    """If the payout cannot be delivered, no claim is recorded.

    Custody is drained out from under the contract to force `_pay` to fail. The claim
    must revert with the flag still False, leaving the claim retryable — never
    'claimed' against money that was not moved.

    Note on what this does and does not prove: the guarantee here comes from
    transaction atomicity (a raise reverts storage), so it holds whether the flag is
    assigned before or after the transfer call. The source in sworn.py transfers first
    and flags second anyway — belt and braces, and it keeps the intent legible — but
    this test cannot distinguish the two orderings and does not claim to.
    """
    aid = swear_and_challenge(chain, sworn, actors)
    settle(chain, sworn, aid, TRUE)
    chain.balances[sworn.address.as_hex.lower()] = 1     # custody accounting broken

    with pytest.raises(Exception) as ei:
        chain.call(sworn, "claim_asserter", aid, sender=actors["asserter"])
    assert _err(ei) == "[EXPECTED] custodied balance below payout"
    assert sworn.assertions.get(aid).asserter_claimed is False
