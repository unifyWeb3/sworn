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

import pytest

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / "contracts"))

# Importing sworn.py outside GenVM fails on `from genlayer import *` — the
# contract-side SDK is a GenVM-only module and is not pip-installable. glstub installs
# a minimal in-process stand-in (storage containers, message context, value custody,
# the outbound-transfer seam, transaction atomicity) so the deterministic settlement,
# claim and escrow paths can be driven against the REAL contract source rather than a
# re-implemented mirror. See tests/direct/glstub.py for exactly what it does and does
# not model. Consensus/agreement-band behaviour is NOT modelled and is covered
# separately by test_validator_band.py and by live runs.
import glstub  # noqa: E402

glstub.install()

import consumer_escrow as escrow_mod  # noqa: E402
import sworn as sworn_mod  # noqa: E402

BOND = 20_000_000_000_000_000        # 0.02 GEN, above the 0.01 default min_bond
FUNDED = 10 ** 18                    # 1 GEN starting balance for test accounts


@pytest.fixture
def chain():
    """A fresh in-process chain per test."""
    return glstub.reset_chain()


@pytest.fixture
def actors(chain):
    """Funded admin / asserter / challenger / outsider addresses."""
    who = {name: chain.new_address(name) for name in
           ("admin", "asserter", "challenger", "outsider", "beneficiary")}
    for a in who.values():
        chain.credit(a, FUNDED)
    return who


@pytest.fixture
def sworn(chain, actors):
    """A deployed Sworn contract, admin = actors['admin']."""
    return glstub.deploy(sworn_mod.Sworn, deployer=actors["admin"], chain=chain)


def register_onchain(chain, sworn, who):
    """Register `who` as on-chain-deliverable, the way a real contract recipient does.

    register_onchain_recipient() only accepts a caller whose sender_address differs
    from origin_address — i.e. an internal call, which only a contract can make. This
    pushes an outer frame so the registering call looks contract-originated, exactly
    as it would on-chain.
    """
    chain._stack.append({"sender_address": glstub.Address(glstub.ZERO_ADDR),
                         "origin_address": chain.new_address("eoa"),
                         "value": glstub.u256(0),
                         "contract_address": glstub.Address(glstub.ZERO_ADDR)})
    try:
        chain.call(sworn, "register_onchain_recipient", sender=who)
    finally:
        chain._stack.pop()


@pytest.fixture
def onchain(chain, sworn, actors):
    """Both parties and the admin verified as native-transfer recipients, so claims
    take the ONCHAIN route and settle inside the claim transaction."""
    for role in ("asserter", "challenger", "admin"):
        register_onchain(chain, sworn, actors[role])
    return actors


def swear_and_challenge(chain, sworn, actors, statement="The sky is blue today.",
                        bond=BOND, cbond=BOND):
    """Drive a real swear() + challenge() and return the assertion id."""
    aid = chain.call(sworn, "swear", statement, "WEB_EVENT", ["https://example.com"],
                     "", "", sender=actors["asserter"], value=bond)
    chain.call(sworn, "challenge", aid, sender=actors["challenger"], value=cbond)
    return aid


def settle(chain, sworn, aid, label):
    """Resolve an assertion to `label` using the contract's REAL settlement math.

    resolve() itself is gated behind consensus (gl.vm.run_nondet), which the stub does
    not model; _settle() is the deterministic half resolve() delegates to, so calling
    it directly exercises the production slash/split arithmetic with a chosen label.
    """
    a = sworn.assertions.get(aid)
    chain._stack.append({"sender_address": glstub.Address(glstub.ZERO_ADDR),
                         "value": glstub.u256(0),
                         "contract_address": sworn.address})
    try:
        a.label = label
        a.resolved_ts = glstub.u256(1)
        a.settlement_nonce = glstub.u256(int(a.settlement_nonce) + 1)
        sworn._settle(a, label)
    finally:
        chain._stack.pop()
    return a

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
