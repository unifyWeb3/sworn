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
def test_claim_asserter_once(chain, sworn, actors, onchain):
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


def test_claim_challenger_once(chain, sworn, actors, onchain):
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


def test_no_path_allows_double_payment(chain, sworn, actors, onchain):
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
def test_claims_are_independent(chain, sworn, actors, onchain, first):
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


def test_one_claim_does_not_flag_the_other(chain, sworn, actors, onchain):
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
def test_all_claims_drain_custody_exactly(chain, sworn, actors, onchain, label):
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
def test_protocol_fee_claim_idempotent(chain, sworn, actors, onchain):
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


def test_protocol_fee_accounting_across_two_assertions(chain, sworn, actors, onchain):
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


def test_flag_not_set_when_transfer_fails(chain, sworn, actors, onchain):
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


# --------------------------------------------------------------------------- #
#  capability-based delivery routing                                           #
# --------------------------------------------------------------------------- #
#  A native transfer to an address with no code is a silent no-op on this runner
#  (docs/GENLAYER-FEEDBACK.md, "Phase 6"), and capability cannot be probed in-line
#  because a cross-contract call to such an address traps uncatchably. So delivery is
#  routed off a registry that an address can only populate by proving, through its
#  call origin, that it is a contract. These tests pin that routing down.

ERR_NOT_A_CONTRACT = "[EXPECTED] caller did not prove it is a contract"
ERR_NOT_RELAYER = "[EXPECTED] settlement relayer only"
ERR_NOTHING_TO_CONFIRM = "[EXPECTED] no pending delivery to confirm"


def test_wallet_cannot_register_itself_as_onchain(chain, sworn, actors):
    """The safety property the whole registry rests on.

    A wallet calling register_onchain_recipient() directly has sender == origin. If it
    were allowed to register, its payouts would route to a native transfer that this
    runner silently swallows — the claim would be marked settled and the money would
    never arrive. So it must be refused.
    """
    with pytest.raises(Exception) as ei:
        chain.call(sworn, "register_onchain_recipient", sender=actors["asserter"])
    assert _err(ei) == ERR_NOT_A_CONTRACT
    assert sworn.payout_onchain.get(actors["asserter"].as_hex, False) is False


def test_unregistered_recipient_routes_to_relayer(chain, sworn, actors):
    """An ordinary wallet is NOT paid natively, and is NOT marked claimed."""
    aid = swear_and_challenge(chain, sworn, actors)
    settle(chain, sworn, aid, TRUE)
    assert chain.read(sworn, "get_assertion", aid,
                      sender=actors["asserter"])["asserter_route"] == "RELAYER"

    before = chain.balance_of(actors["asserter"])
    contract_before = int(sworn.balance)
    chain.call(sworn, "claim_asserter", aid, sender=actors["asserter"])

    a = sworn.assertions.get(aid)
    assert a.asserter_pending is True
    assert a.asserter_claimed is False, "not delivered yet — must not read as settled"
    assert chain.balance_of(actors["asserter"]) == before
    assert int(sworn.balance) == contract_before, "custody stays put until delivery"


def test_registered_recipient_routes_onchain(chain, sworn, actors, onchain):
    """A proven contract recipient is paid natively, inside the claim transaction."""
    aid = swear_and_challenge(chain, sworn, actors)
    a = settle(chain, sworn, aid, TRUE)
    assert chain.read(sworn, "get_assertion", aid,
                      sender=actors["asserter"])["asserter_route"] == "ONCHAIN"

    before = chain.balance_of(actors["asserter"])
    chain.call(sworn, "claim_asserter", aid, sender=actors["asserter"])

    assert chain.balance_of(actors["asserter"]) - before == int(a.payout_asserter)
    assert sworn.assertions.get(aid).asserter_claimed is True
    assert sworn.assertions.get(aid).asserter_pending is False


def test_pending_claim_cannot_be_claimed_again(chain, sworn, actors):
    """Idempotency must hold on the relayer route too — a pending delivery is not a
    second claiming opportunity."""
    aid = swear_and_challenge(chain, sworn, actors)
    settle(chain, sworn, aid, TRUE)
    chain.call(sworn, "claim_asserter", aid, sender=actors["asserter"])

    for method in ("claim_asserter", "claim_bond"):
        with pytest.raises(Exception) as ei:
            chain.call(sworn, method, aid, sender=actors["asserter"])
        assert _err(ei) == ERR_NOTHING
    assert sworn.assertions.get(aid).asserter_claimed is False


def test_relayer_confirmation_completes_the_claim(chain, sworn, actors):
    """The claim becomes settled only when the relayer attests actual delivery."""
    aid = swear_and_challenge(chain, sworn, actors)
    settle(chain, sworn, aid, TRUE)
    chain.call(sworn, "set_relayer", actors["outsider"].as_hex, sender=actors["admin"])
    chain.call(sworn, "claim_asserter", aid, sender=actors["asserter"])
    assert sworn.assertions.get(aid).asserter_claimed is False

    chain.call(sworn, "confirm_delivery", aid, "asserter", "0xdeadbeef",
               sender=actors["outsider"])

    a = sworn.assertions.get(aid)
    assert a.asserter_claimed is True and a.asserter_pending is False
    assert a.delivery_ref == "0xdeadbeef", "attestation must be auditable, not a bare bool"


def test_only_the_relayer_can_confirm_delivery(chain, sworn, actors):
    aid = swear_and_challenge(chain, sworn, actors)
    settle(chain, sworn, aid, TRUE)
    chain.call(sworn, "set_relayer", actors["outsider"].as_hex, sender=actors["admin"])
    chain.call(sworn, "claim_asserter", aid, sender=actors["asserter"])

    for role in ("asserter", "challenger", "admin"):
        with pytest.raises(Exception) as ei:
            chain.call(sworn, "confirm_delivery", aid, "asserter", "0x1",
                       sender=actors[role])
        assert _err(ei) == ERR_NOT_RELAYER
    assert sworn.assertions.get(aid).asserter_claimed is False


def test_confirmation_is_idempotent(chain, sworn, actors):
    """A second attestation for the same payout raises — the relayer cannot re-settle
    a delivery, and cannot attest one that never went pending."""
    aid = swear_and_challenge(chain, sworn, actors)
    settle(chain, sworn, aid, TRUE)
    chain.call(sworn, "set_relayer", actors["outsider"].as_hex, sender=actors["admin"])
    chain.call(sworn, "claim_asserter", aid, sender=actors["asserter"])
    chain.call(sworn, "confirm_delivery", aid, "asserter", "0x1", sender=actors["outsider"])

    with pytest.raises(Exception) as ei:
        chain.call(sworn, "confirm_delivery", aid, "asserter", "0x2", sender=actors["outsider"])
    assert _err(ei) == ERR_NOTHING_TO_CONFIRM

    # and a party that never claimed has nothing to attest either
    with pytest.raises(Exception) as ei:
        chain.call(sworn, "confirm_delivery", aid, "challenger", "0x3", sender=actors["outsider"])
    assert _err(ei) == ERR_NOTHING_TO_CONFIRM


def test_onchain_route_cannot_be_confirmed_by_relayer(chain, sworn, actors, onchain):
    """A payout already settled natively is not pending, so the relayer cannot mark it
    delivered a second time — the two routes cannot double-count one payout."""
    aid = swear_and_challenge(chain, sworn, actors)
    settle(chain, sworn, aid, TRUE)
    chain.call(sworn, "set_relayer", actors["outsider"].as_hex, sender=actors["admin"])
    chain.call(sworn, "claim_asserter", aid, sender=actors["asserter"])

    with pytest.raises(Exception) as ei:
        chain.call(sworn, "confirm_delivery", aid, "asserter", "0x1", sender=actors["outsider"])
    assert _err(ei) == ERR_NOTHING_TO_CONFIRM


def test_protocol_fee_stays_owed_until_delivered(chain, sworn, actors):
    """A relayer-routed fee must not be booked as withdrawn before it is delivered."""
    aid = swear_and_challenge(chain, sworn, actors)
    a = settle(chain, sworn, aid, TRUE)
    fee = int(a.protocol_fee)
    chain.call(sworn, "set_relayer", actors["outsider"].as_hex, sender=actors["admin"])
    chain.call(sworn, "claim_protocol_fee", aid, sender=actors["admin"])

    assert sworn.assertions.get(aid).protocol_fee_pending is True
    assert int(sworn.protocol_fees) == fee, "still owed until it actually lands"
    assert int(sworn.protocol_fees_claimed) == 0

    chain.call(sworn, "confirm_delivery", aid, "protocol", "0x9", sender=actors["outsider"])
    assert int(sworn.protocol_fees) == 0
    assert int(sworn.protocol_fees_claimed) == fee


def test_admin_can_revoke_but_not_grant_onchain_route(chain, sworn, actors, onchain):
    """Admin may drop a registration; admin may not create one, because only the
    address itself can prove it has code."""
    assert sworn.payout_onchain.get(actors["asserter"].as_hex, False) is True
    chain.call(sworn, "revoke_onchain_recipient", actors["asserter"].as_hex,
               sender=actors["admin"])
    assert sworn.payout_onchain.get(actors["asserter"].as_hex, False) is False

    assert not hasattr(type(sworn), "grant_onchain_recipient"), \
        "there must be no admin path to GRANT a route without the recipient's own proof"
