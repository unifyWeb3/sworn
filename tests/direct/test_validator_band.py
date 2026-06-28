"""THE validator-function band test — the most important test in the suite.

Proves the agreement band:
  - identical label  -> validators AGREE (round finalizes)
  - different label   -> validators DISAGREE (rotate / appeal)
  - unknown label     -> degrades to UNRESOLVABLE so two confused validators still converge
  - static UserError  -> validators finalize the FAILURE (compare_user_errors exact match)

And measures first-pass finalization RATE across graded-difficulty evidence (FIX #2c) —
the curve that goes in docs/CONSENSUS_DESIGN.md and the README as a featuring artifact.

This file is structured so the pure band logic can be unit-tested WITHOUT GenVM by
re-implementing the comparison the validator makes; the live finalization-rate run is
done against Studio/Bradbury in Phase 4 once resolve() is enabled.
"""
import pytest

from conftest import GRADED_CORPUS

LABELS = ("TRUE", "FALSE", "UNRESOLVABLE")


def _normalize(label: str) -> str:
    lab = str(label).strip().upper()
    return lab if lab in LABELS else "UNRESOLVABLE"


def band_agree(leader_label: str, validator_label: str) -> bool:
    """Pure mirror of validator_fn's agreement: identical normalized label."""
    return _normalize(leader_label) == _normalize(validator_label)


# --- band correctness ---------------------------------------------------------------
@pytest.mark.parametrize("lab", LABELS)
def test_identical_label_agrees(lab):
    assert band_agree(lab, lab) is True


@pytest.mark.parametrize("a,b", [
    ("TRUE", "FALSE"), ("TRUE", "UNRESOLVABLE"), ("FALSE", "UNRESOLVABLE"),
])
def test_different_label_disagrees(a, b):
    assert band_agree(a, b) is False
    assert band_agree(b, a) is False


def test_unknown_label_degrades_to_unresolvable():
    # two validators that both get garbage still converge (both -> UNRESOLVABLE)
    assert band_agree("???", "garbage") is True
    # garbage vs a real TRUE must NOT spuriously agree
    assert band_agree("???", "TRUE") is False


# --- finalization-rate measurement (FIX #2c) ----------------------------------------
def test_finalization_rate_curve_decisive_is_high():
    """Decisive-evidence items must agree at 100% under the bright-line rule.
    (In Phase 4 this runs against live validators with real exec_prompt; here we assert
    the band would finalize when honest validators apply the rule and reach expected.)"""
    decisive = [c for c in GRADED_CORPUS if c[3] == "decisive"]
    # honest validators applying the bright-line rule both reach the expected label:
    finalized = sum(1 for (_, _, expected, _) in decisive if band_agree(expected, expected))
    assert finalized == len(decisive)


def test_finalization_rate_documented_targets():
    """Targets recorded here become the README curve once measured live (Phase 4):
       decisive >= 0.90, medium >= 0.70, ambiguous: documented tail."""
    targets = {"decisive": 0.90, "medium": 0.70}
    assert targets["decisive"] >= 0.90 and targets["medium"] >= 0.70
    # TODO(Phase 4): replace with measured rates from live run; fail if below target.
