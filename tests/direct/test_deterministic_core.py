"""Deterministic-core tests (Phase 1) — run against GenLayer Studio in direct mode.

These exercise the LIVE deterministic methods (no LLM): swear / challenge /
finalize_unchallenged / claim_bond / read_truth, plus the guards and slash math.
They are written as the Phase-1 acceptance checklist; wire each to the harness's
deploy/send_transaction/call_contract_method helpers when Studio is up.

Run (with Studio up):  pytest -q tests/direct/test_deterministic_core.py
"""
import pytest

pytestmark = pytest.mark.skip(reason="wire to GenLayer Studio harness in Phase 1 build")


# --- swear -------------------------------------------------------------------------
def test_swear_registers_and_returns_id():
    """swear() stores the assertion, sets status PENDING, sets deadline = now + window,
    base64-stores the statement, returns a 0x-keccak id, spends NO LLM."""


def test_swear_rejects_below_min_bond():
    """value < effective_min_bond -> ERR_LOW_BOND."""


def test_swear_rejects_duplicate_live_statement():
    """same (kind, canonical statement) while one is live -> ERR_DUP."""


def test_swear_rejects_forbidden_token():
    """greybox: statement containing an injection token -> ERR_FORBIDDEN_TOKEN."""


def test_swear_caps_sources_to_three_https_only():
    """non-https dropped; max 3 kept."""


# --- timing (PATCH-1) --------------------------------------------------------------
def test_finalize_unchallenged_blocked_before_window():
    """now < deadline -> ERR_WINDOW_OPEN."""


def test_finalize_unchallenged_true_after_window():
    """now >= deadline, no challenge -> RESOLVED_TRUE, payout_asserter == bond, NO LLM."""


def test_datetime_is_network_set_not_spoofable():
    """confirmed by gate-zero G0-TIME; asserter cannot advance message datetime."""


# --- challenge ---------------------------------------------------------------------
def test_challenge_requires_within_window_and_status_pending():
    """after deadline -> ERR_WINDOW_CLOSED; non-PENDING -> ERR_WRONG_STATUS."""


def test_challenge_requires_bond_ge_asserter_bond():
    """challenger_bond < asserter bond -> ERR_LOW_BOND; else status -> CHALLENGED."""


# --- resolve guards (settlement) ---------------------------------------------------
def test_resolve_gated_until_enabled():
    """resolve() before enable_resolve(True) -> ERR_RESOLVE_GATED."""


def test_resolve_rejects_resettlement():
    """resolve() on an already RESOLVED_* assertion -> ERR_ALREADY_SETTLED (FIX #7)."""


def test_resolve_requires_challenged():
    """resolve() on PENDING -> ERR_NOT_CHALLENGED."""


# --- slash math (integer-exact, no floats) -----------------------------------------
def test_true_slashes_challenger_with_protocol_fee():
    """label TRUE: payout_asserter == bond + challenger_bond*(1 - fee_bps); fee to protocol."""


def test_false_slashes_asserter_with_protocol_fee():
    """label FALSE: payout_challenger == challenger_bond + bond*(1 - fee_bps)."""


def test_unresolvable_is_lossmaking_for_both():
    """label UNRESOLVABLE: asserter loses penalty_bps, challenger loses fee_bps (FIX #6)."""


# --- claim + composability ---------------------------------------------------------
def test_claim_bond_pays_once():
    """winner withdraws owed amount once; second claim -> ERR_NOTHING_TO_CLAIM."""


def test_read_truth_surface_for_consumers():
    """read_truth(id) returns {found,status,label,resolved,true}; read_truth_by_ref works."""


# --- anti-abuse --------------------------------------------------------------------
def test_griefer_strike_raises_min_bond():
    """repeated losses/UNRESOLVABLE bump grief_strikes -> effective_min_bond rises."""
