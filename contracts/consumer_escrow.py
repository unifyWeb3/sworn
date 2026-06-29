# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }
"""consumer_escrow.py -- a minimal proof that any contract can gate its own value on
a sworn, dispute-tested fact. Deposit GEN tied to a SWORN assertion_id and a
beneficiary; release() reads SWORN's read_truth() and settles to the beneficiary
only if the claim resolved TRUE, otherwise back to the depositor.

Like SWORN itself, this contract cannot deliver native GEN from its own custodied
balance -- emit_transfer is confirmed broken on this runner (see
docs/GENLAYER-FEEDBACK.md), a structural limitation of the runner, not something
specific to SWORN. So release() records a settlement intent (settled + outcome);
delivery is the same non-custodial relayer pattern, via scripts/consumer_smoke.py.
"""
from genlayer import *
from genlayer.py.keccak import Keccak256
from dataclasses import dataclass

ERR_NOT_FOUND = "[EXPECTED] escrow not found"
ERR_ALREADY_SETTLED = "[EXPECTED] already settled"
ERR_BAD_INPUT = "[EXPECTED] invalid deposit input"
ERR_CROSS_CALL_FAILED = "[EXTERNAL] sworn read_truth call failed"
ERR_BAD_TRUTH_SHAPE = "[EXTERNAL] sworn read_truth returned unexpected shape"

OUTCOME_RELEASED = "RELEASED"
OUTCOME_REFUNDED = "REFUNDED"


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

    @gl.public.write
    def release(self, escrow_id: str) -> None:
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
        e.settled = True
        if bool(truth.get("resolved", False)) and bool(truth.get("true", False)):
            e.outcome = OUTCOME_RELEASED
        else:
            e.outcome = OUTCOME_REFUNDED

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
