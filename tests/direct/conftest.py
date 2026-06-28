"""Direct-mode test fixtures for SWORN.

These tests exercise contract LOGIC with mocked web + LLM, per the GenLayer
direct-test harness (GenLayer Studio running locally; see
https://docs.genlayer.com/developers/decentralized-applications/testing).

The single most important test is test_validator_band.py — it proves the agreement
band finalizes on in-band variation and rejects out-of-band, which is the test the
cautionary-tale repos (questera) skipped.

Run (with Studio up):  pytest -q tests/direct
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "contracts"))

# NOTE: importing sworn.py outside GenVM will fail on `from genlayer import *`.
# In direct mode the GenLayer test harness loads the contract into a sim; these
# fixtures provide the graded-difficulty evidence corpus and label oracles used by
# the band test. Wire them to the harness's deploy/call helpers in Phase 4.

# Graded-difficulty corpus for the finalization-rate measurement (FIX #2c).
# Each entry: (statement, source_url, expected_label, difficulty)
#
# source_url is a real, public, readable page passed to swear() as the assertion's
# only source. scripts/finrate.py runs the full live swear/challenge/resolve cycle
# against it; tests/direct/test_validator_band.py only reads (expected, difficulty)
# from each tuple, so the source_url field doesn't affect the pure-python band test.
GRADED_CORPUS = [
    # --- decisive: TRUE ---------------------------------------------------------
    ("Ethereum's transition to proof-of-stake, known as the Merge, completed on 15 September 2022.",
     "https://en.wikipedia.org/wiki/Ethereum", "TRUE", "decisive"),
    ("The Eiffel Tower is located in Paris, France.",
     "https://en.wikipedia.org/wiki/Eiffel_Tower", "TRUE", "decisive"),
    ("Mount Everest is located in the Himalayas on the border of Nepal and China.",
     "https://en.wikipedia.org/wiki/Mount_Everest", "TRUE", "decisive"),
    ("Python the programming language is named after the comedy group Monty Python.",
     "https://en.wikipedia.org/wiki/Python_(programming_language)", "TRUE", "decisive"),
    # --- decisive: FALSE ---------------------------------------------------------
    ("The 2030 FIFA World Cup final has already been played as of mid-2026.",
     "https://en.wikipedia.org/wiki/2030_FIFA_World_Cup", "FALSE", "decisive"),
    ("The Eiffel Tower is located in London, United Kingdom.",
     "https://en.wikipedia.org/wiki/Eiffel_Tower", "FALSE", "decisive"),
    ("Mount Everest is the tallest mountain in Africa.",
     "https://en.wikipedia.org/wiki/Mount_Everest", "FALSE", "decisive"),
    ("Bitcoin was created after Ethereum launched.",
     "https://en.wikipedia.org/wiki/Bitcoin", "FALSE", "decisive"),
    # --- medium: true/false but requires reading past the lead paragraph --------
    ("Ethereum has experienced at least one major security incident in its history.",
     "https://en.wikipedia.org/wiki/Ethereum", "TRUE", "medium"),
    ("The Great Wall of China is visible from space with the naked eye.",
     "https://en.wikipedia.org/wiki/Great_Wall_of_China", "FALSE", "medium"),
    ("The Eiffel Tower was the tallest man-made structure in the world when it was completed.",
     "https://en.wikipedia.org/wiki/Eiffel_Tower", "TRUE", "medium"),
    # --- ambiguous: subjective/predictive, expected to land UNRESOLVABLE --------
    ("Python is the best programming language.",
     "https://en.wikipedia.org/wiki/Python_(programming_language)", "UNRESOLVABLE", "ambiguous"),
    ("The Eiffel Tower is beautiful.",
     "https://en.wikipedia.org/wiki/Eiffel_Tower", "UNRESOLVABLE", "ambiguous"),
    ("Ethereum will eventually replace traditional banking.",
     "https://en.wikipedia.org/wiki/Ethereum", "UNRESOLVABLE", "ambiguous"),
    ("Bitcoin is a good investment.",
     "https://en.wikipedia.org/wiki/Bitcoin", "UNRESOLVABLE", "ambiguous"),
]
