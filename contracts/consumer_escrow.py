# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }
"""consumer_escrow.py -- a minimal proof that any contract can gate its own value on
a sworn, dispute-tested fact. Deposit GEN tied to a SWORN assertion_id and a
beneficiary; release() reads SWORN's read_truth() and settles the custodied GEN
on-chain: to the beneficiary if the claim resolved TRUE, back to the depositor if it
resolved FALSE or UNRESOLVABLE.

THE WAIT STATE IS THE POINT. An assertion that is still PENDING, CHALLENGED or
RESOLVING has no settled truth yet, and a consumer that treats "not true yet" as
"false" would hand a permanent refund to the depositor while the dispute is still
running -- the asserter could be entirely right and the beneficiary would still be
paid out from under. release() therefore distinguishes three outcomes, not two:

    found:false              -> ERR_TRUTH_NOT_FOUND   (nothing to settle against)
    resolved:false           -> ERR_NOT_YET_RESOLVED  (WAIT -- no state change)
    RESOLVED_TRUE            -> release to beneficiary
    RESOLVED_FALSE           -> refund depositor
    RESOLVED_UNRESOLVABLE    -> refund depositor      (documented in docs/BUILD.md)

A release() that lands in the wait state raises, which reverts the whole transaction:
the escrow is left byte-for-byte as it was and stays callable, so the same escrow can
simply be released again once SWORN settles.
"""
from genlayer import *
from genlayer.py.keccak import Keccak256
from dataclasses import dataclass

ERR_NOT_FOUND = "[EXPECTED] escrow not found"
ERR_ALREADY_SETTLED = "[EXPECTED] already settled"
ERR_BAD_INPUT = "[EXPECTED] invalid deposit input"
ERR_CROSS_CALL_FAILED = "[EXTERNAL] sworn read_truth call failed"
ERR_BAD_TRUTH_SHAPE = "[EXTERNAL] sworn read_truth returned unexpected shape"
ERR_TRUTH_NOT_FOUND = "[EXPECTED] no such sworn assertion"
# Distinct from ERR_TRUTH_NOT_FOUND on purpose: the caller must be able to tell
# "wait, the dispute is still running" apart from "denied / nothing to settle".
ERR_NOT_YET_RESOLVED = "[EXPECTED] sworn truth not yet resolved"
ERR_INSUFFICIENT_CUSTODY = "[EXPECTED] custodied balance below escrow amount"

OUTCOME_RELEASED = "RELEASED"
OUTCOME_REFUNDED = "REFUNDED"

ST_TRUE = "RESOLVED_TRUE"
ST_FALSE = "RESOLVED_FALSE"
ST_UNRESOLVABLE = "RESOLVED_UNRESOLVABLE"

# Same delivery stage, and for the same reason, as contracts/sworn.py's PAYOUT_ON --
# see the long comment there. 'finalized' (the SDK default) queues the transfer
# against a finalization Bradbury does not reliably reach, and silently moves nothing.
PAYOUT_ON = "accepted"


@gl.contract_interface
class Sworn:
    class View:
        def read_truth(self, assertion_id: str) -> dict: ...

    class Write:
        pass


@allow_storage
@dataclass
class Escrow:
    id: str
    assertion_id: str
    depositor: str          # hex
    beneficiary: str        # hex
    amount: u256
    settled: bool
    outcome: str            # "" until settled; RELEASED or REFUNDED


class ConsumerEscrow(gl.Contract):
    sworn_addr: Address
    escrows: TreeMap[str, Escrow]
    id_nonce: u256

    def __init__(self, sworn_addr: str) -> None:
        self.sworn_addr = Address(sworn_addr)
        self.id_nonce = u256(0)

    @gl.public.write.payable
    def deposit(self, assertion_id: str, beneficiary: str) -> str:
        amt = int(gl.message.value)
        if amt <= 0 or not assertion_id or not beneficiary.startswith("0x"):
            raise gl.vm.UserError(ERR_BAD_INPUT)
        n = int(self.id_nonce)
        self.id_nonce = u256(n + 1)
        sender_hex = gl.message.sender_address.as_hex
        pre = assertion_id + "|" + sender_hex + "|" + str(n)
        eid = "0x" + Keccak256(pre.encode("utf-8")).digest().hex()
        e = self.escrows.get_or_insert_default(eid)
        e.id = eid
        e.assertion_id = assertion_id
        e.depositor = sender_hex
        e.beneficiary = beneficiary
        e.amount = u256(amt)
        e.settled = False
        e.outcome = ""
        return eid

    def _pay(self, to_hex: str, amount: int) -> None:
        """Release `amount` of custodied GEN. The single outbound-value seam here."""
        if amount <= 0:
            raise gl.vm.UserError(ERR_BAD_INPUT)
        if int(self.balance) < amount:
            raise gl.vm.UserError(ERR_INSUFFICIENT_CUSTODY)
        gl.get_contract_at(Address(to_hex)).emit_transfer(value=u256(amount), on=PAYOUT_ON)

    @gl.public.write
    def release(self, escrow_id: str) -> None:
        """Settle an escrow against SWORN's verdict -- or wait, if there isn't one yet.

        Every early-exit below happens BEFORE any state mutation and BEFORE any value
        moves, so an escrow that is not yet settleable is left exactly as it was and
        remains callable. Only a resolved verdict can move money, and it moves it once.
        """
        e = self.escrows.get(escrow_id)
        if e is None:
            raise gl.vm.UserError(ERR_NOT_FOUND)
        if e.settled:
            raise gl.vm.UserError(ERR_ALREADY_SETTLED)
        try:
            truth = Sworn(self.sworn_addr).view().read_truth(e.assertion_id)
        except Exception:
            raise gl.vm.UserError(ERR_CROSS_CALL_FAILED)
        if not isinstance(truth, dict):
            raise gl.vm.UserError(ERR_BAD_TRUTH_SHAPE)

        if not bool(truth.get("found", False)):
            raise gl.vm.UserError(ERR_TRUTH_NOT_FOUND)       # nothing to settle against

        # THE WAIT STATE: PENDING / CHALLENGED / RESOLVING. Refusing here is the whole
        # point -- an unresolved dispute must never be settleable in either direction.
        if not bool(truth.get("resolved", False)):
            raise gl.vm.UserError(ERR_NOT_YET_RESOLVED)

        status = str(truth.get("status", ""))
        if status == ST_TRUE:
            recipient, outcome = e.beneficiary, OUTCOME_RELEASED
        elif status == ST_FALSE or status == ST_UNRESOLVABLE:
            # UNRESOLVABLE refunds the depositor: the escrow's condition was never
            # affirmatively established, so the money goes back where it came from
            # rather than to a beneficiary whose claim was never proven.
            recipient, outcome = e.depositor, OUTCOME_REFUNDED
        else:
            # resolved==True with a status we don't recognise -- refuse rather than
            # guess a direction for someone else's money.
            raise gl.vm.UserError(ERR_BAD_TRUTH_SHAPE)

        # Transfer first, mark settled second: a failed transfer reverts the whole
        # transaction, so the escrow is never marked settled against a payment that
        # did not happen.
        self._pay(recipient, int(e.amount))
        e.settled = True
        e.outcome = outcome

    @gl.public.view
    def get_escrow(self, escrow_id: str) -> dict:
        e = self.escrows.get(escrow_id)
        if e is None:
            raise gl.vm.UserError(ERR_NOT_FOUND)
        return {
            "id": e.id,
            "assertion_id": e.assertion_id,
            "depositor": str(e.depositor),
            "beneficiary": str(e.beneficiary),
            "amount": str(int(e.amount)),
            "settled": e.settled,
            "outcome": e.outcome,
        }
