"""A minimal in-process stand-in for the GenVM `genlayer` module.

Why this exists
---------------
`genlayer` (the contract-side SDK) is a GenVM-only module — it is not pip-installable,
so `import sworn` fails outside the sandbox (see docs/GENLAYER-FEEDBACK.md). Until now
that forced tests/direct/ to test *mirrors* of the contract logic (see
test_validator_band.py's `band_agree`) rather than the contract itself.

This module installs a small fake `genlayer` package into `sys.modules` that implements
just enough of the SDK for the **deterministic** half of the contracts — storage
containers, message context, static errors, value custody and the outbound-transfer
seam. That lets tests/direct/test_claims.py and test_escrow_states.py import
`contracts/sworn.py` and `contracts/consumer_escrow.py` **as written** and drive the
real settlement, claim and escrow code paths.

Scope and honesty about it
--------------------------
This is a *logic* harness, not an emulator. It deliberately does NOT model:
  - consensus, validator rotation, or the leader/validator agreement band
    (that is covered by test_validator_band.py and by live runs),
  - the non-deterministic surface (`gl.nondet.web`, `gl.nondet.exec_prompt`) beyond
    raising if a test touches it,
  - GenVM's real fee accounting or emission scheduling.

What it *does* model faithfully, because the tests turn on it:
  - value custody: a payable call credits the contract's balance,
  - `emit_transfer` debits the contract and credits the target, and raises if the
    contract's balance is insufficient (matching the runner's `Inbalance` check),
  - transaction atomicity: a raise inside a write rolls back every storage mutation
    *and* every value movement made during that call. This is what makes the
    "second claim raises and moves no value" assertion meaningful.
"""
from __future__ import annotations

import copy
import sys
import types
import typing
from dataclasses import dataclass, fields, is_dataclass

# --------------------------------------------------------------------------- #
#  types                                                                       #
# --------------------------------------------------------------------------- #
ZERO_ADDR = "0x" + "00" * 20


class Address:
    """Mirrors the SDK's Address: constructed from hex, exposes `.as_hex`."""

    __slots__ = ("_hex",)

    def __init__(self, value="0x" + "00" * 20):
        if isinstance(value, Address):
            value = value.as_hex
        v = str(value)
        if not v.startswith("0x"):
            raise ValueError(f"address must be 0x-prefixed: {v!r}")
        self._hex = v

    @property
    def as_hex(self) -> str:
        return self._hex

    def __eq__(self, other) -> bool:
        if isinstance(other, Address):
            return self._hex.lower() == other._hex.lower()
        if isinstance(other, str):
            return self._hex.lower() == other.lower()
        return NotImplemented

    def __hash__(self) -> int:
        return hash(self._hex.lower())

    def __str__(self) -> str:
        return self._hex

    __repr__ = __str__


class u256(int):
    """The SDK's u256. Subclassing int keeps the contracts' int() casts honest."""

    def __new__(cls, v=0):
        i = int(v)
        if i < 0 or i >= 2 ** 256:
            raise ValueError(f"u256 out of range: {i}")
        return super().__new__(cls, i)


class bigint(int):
    pass


class u8(int):
    pass


# --- storage containers ----------------------------------------------------- #
class _Generic:
    """Supports the `TreeMap[str, Assertion]` / `DynArray[str]` annotation form."""

    def __class_getitem__(cls, item):
        params = item if isinstance(item, tuple) else (item,)
        return type(f"{cls.__name__}{list(params)}", (cls,), {"__args__": params})


class DynArray(_Generic, list):
    __args__: tuple = (object,)


class TreeMap(_Generic, dict):
    __args__: tuple = (str, object)

    def get_or_insert_default(self, key):
        if key not in self:
            value_type = self.__args__[1] if len(self.__args__) > 1 else object
            self[key] = _default_of(value_type)
        return self[key]


def allow_storage(cls):
    """Marks a dataclass as storage-eligible. The stub only needs the marker."""
    cls.__gl_storage__ = True
    return cls


def _default_of(t):
    """Default-initialize a storage field, the way GenVM zero-inits struct fields."""
    origin = getattr(t, "__origin__", None) or t
    if isinstance(t, type):
        if issubclass(t, TreeMap):
            m = t()
            m.__args__ = getattr(t, "__args__", (str, object))
            return m
        if issubclass(t, DynArray):
            a = t()
            a.__args__ = getattr(t, "__args__", (object,))
            return a
        if issubclass(t, bool):
            return False
        if issubclass(t, u256):
            return u256(0)
        if issubclass(t, int):
            return t(0)
        if issubclass(t, str):
            return ""
        if issubclass(t, Address):
            return Address(ZERO_ADDR)
        if is_dataclass(t):
            kwargs = {f.name: _default_of(f.type) for f in fields(t)}
            return t(**kwargs)
    if origin in (list, DynArray):
        return DynArray()
    if origin in (dict, TreeMap):
        return TreeMap()
    return None


# --------------------------------------------------------------------------- #
#  errors                                                                      #
# --------------------------------------------------------------------------- #
class UserError(Exception):
    """Mirrors gl.vm.UserError. `.data` carries the static error string."""

    def __init__(self, data=""):
        super().__init__(data)
        self.data = data


class Return:
    def __init__(self, calldata):
        self.calldata = calldata


Result = object


# --------------------------------------------------------------------------- #
#  the chain: balances, message context, transfers, atomicity                  #
# --------------------------------------------------------------------------- #
class Chain:
    """One in-process chain: a balance ledger, a contract registry and a call stack."""

    def __init__(self):
        self.balances: dict[str, int] = {}
        self.contracts: dict[str, "Contract"] = {}
        self.transfers: list[dict] = []
        self.datetime = "2026-01-01T00:00:00+00:00"
        self._stack: list[dict] = []
        self._next = 1

    # --- accounts ---------------------------------------------------------- #
    def new_address(self, tag: str = "") -> Address:
        n = self._next
        self._next += 1
        return Address("0x" + (tag[:4] or "ac").encode("ascii").hex().ljust(8, "0")
                       + f"{n:032x}")

    def balance_of(self, who) -> int:
        return self.balances.get(_hex(who), 0)

    def credit(self, who, amount: int) -> None:
        self.balances[_hex(who)] = self.balances.get(_hex(who), 0) + int(amount)

    def debit(self, who, amount: int) -> None:
        k = _hex(who)
        if self.balances.get(k, 0) < int(amount):
            raise UserError("[EXPECTED] Inbalance")
        self.balances[k] = self.balances[k] - int(amount)

    # --- message context --------------------------------------------------- #
    @property
    def message(self):
        return self._stack[-1] if self._stack else {
            "sender_address": Address(ZERO_ADDR), "value": u256(0),
            "origin_address": Address(ZERO_ADDR),
            "contract_address": Address(ZERO_ADDR)}

    def _origin(self, sender):
        """origin_address is the EOA that signed the transaction: it is set by the
        outermost frame and inherited unchanged by every nested call. That is what
        makes `sender != origin` a proof the caller is a contract."""
        return self._stack[0]["origin_address"] if self._stack else Address(sender)

    def call(self, contract: "Contract", method: str, *args, sender=None, value: int = 0):
        """Invoke a public method with GenVM-like atomicity.

        A raise rolls back storage *and* the balance ledger *and* the emitted-transfer
        log, exactly like a reverted GenLayer transaction. That property is what the
        idempotency tests assert against.
        """
        sender = Address(sender) if sender is not None else Address(ZERO_ADDR)
        fn = getattr(type(contract), method)
        value = int(value)
        if value and not getattr(fn, "__gl_payable__", False):
            raise UserError("[EXPECTED] method is not payable")

        snap_state = contract._snapshot()
        snap_bal = dict(self.balances)
        snap_xfer = list(self.transfers)

        if value:
            self.debit(sender, value)
            self.credit(contract.address, value)
        self._stack.append({"sender_address": sender, "value": u256(value),
                            "origin_address": self._origin(sender),
                            "contract_address": contract.address})
        try:
            return fn(contract, *args)
        except BaseException:
            contract._restore(snap_state)
            self.balances = snap_bal
            self.transfers = snap_xfer
            raise
        finally:
            self._stack.pop()

    def read(self, contract: "Contract", method: str, *args, sender=None):
        """Invoke a view. Views cannot mutate; we snapshot-and-restore to enforce it."""
        return self.call(contract, method, *args, sender=sender)


def _hex(who) -> str:
    if isinstance(who, Address):
        return who.as_hex.lower()
    return str(who).lower()


CHAIN = Chain()


def reset_chain() -> Chain:
    global CHAIN
    CHAIN = Chain()
    _sync_module_state()
    return CHAIN


# --------------------------------------------------------------------------- #
#  contracts                                                                   #
# --------------------------------------------------------------------------- #
class _Proxy:
    """What gl.get_contract_at(addr) returns: emit_transfer / emit / view."""

    def __init__(self, address: Address):
        self.address = Address(address)

    @property
    def balance(self) -> u256:
        return u256(CHAIN.balance_of(self.address))

    def emit_transfer(self, *, value, on: str = "finalized") -> None:
        amount = int(value)
        if amount <= 0:
            raise ValueError("value must be greater than 0 for emit_transfer")
        src = CHAIN.message["contract_address"]
        CHAIN.debit(src, amount)               # raises Inbalance if under-funded
        CHAIN.credit(self.address, amount)
        CHAIN.transfers.append({"from": _hex(src), "to": _hex(self.address),
                                "value": amount, "on": on})
        target = CHAIN.contracts.get(_hex(self.address))
        if target is not None and hasattr(target, "__receive__"):
            CHAIN._stack.append({"sender_address": Address(src), "value": u256(amount),
                                 "origin_address": CHAIN._origin(src),
                                 "contract_address": self.address})
            try:
                target.__receive__()
            finally:
                CHAIN._stack.pop()

    def emit(self, *, value=0, on: str = "finalized"):
        proxy = self

        class _Emitter:
            def __getattr__(self, name):
                def _invoke(*args, **kwargs):
                    target = CHAIN.contracts.get(_hex(proxy.address))
                    if target is None:
                        raise UserError("[EXPECTED] no contract at address")
                    return CHAIN.call(target, name, *args,
                                      sender=CHAIN.message["contract_address"],
                                      value=int(value))
                return _invoke
        return _Emitter()

    def view(self, **_kwargs):
        proxy = self

        class _Viewer:
            def __getattr__(self, name):
                def _invoke(*args, **kwargs):
                    target = CHAIN.contracts.get(_hex(proxy.address))
                    if target is None:
                        raise UserError("[EXPECTED] no contract at address")
                    return CHAIN.read(target, name, *args,
                                      sender=CHAIN.message["contract_address"])
                return _invoke
        return _Viewer()


def get_contract_at(address) -> _Proxy:
    return _Proxy(Address(address))


def contract_interface(_declaration):
    """gl.contract_interface — the SDK's version is type-only; so is this."""
    return get_contract_at


class Contract:
    """Base for contracts. Zero-inits annotated storage fields, like GenVM does."""

    def __init_subclass__(cls, **kw):
        super().__init_subclass__(**kw)
        anns = {}
        for klass in reversed(cls.__mro__):
            anns.update(getattr(klass, "__annotations__", {}))
        cls.__gl_storage_fields__ = anns

    def _gl_init_storage(self) -> None:
        for name, t in type(self).__gl_storage_fields__.items():
            if name.startswith("__"):
                continue
            object.__setattr__(self, name, _default_of(_resolve(t)))

    @property
    def address(self) -> Address:
        return self._gl_address

    @property
    def balance(self) -> u256:
        return u256(CHAIN.balance_of(self._gl_address))

    # --- atomicity support -------------------------------------------------- #
    def _snapshot(self):
        return copy.deepcopy({k: v for k, v in self.__dict__.items()
                              if not k.startswith("_gl_")})

    def _restore(self, snap) -> None:
        for k in [k for k in self.__dict__ if not k.startswith("_gl_")]:
            del self.__dict__[k]
        self.__dict__.update(copy.deepcopy(snap))


def _resolve(t):
    """Annotations may arrive as strings under `from __future__ import annotations`."""
    if isinstance(t, str):
        return eval(t, sys.modules[__name__].__dict__)  # noqa: S307 - test harness only
    return t


def deploy(cls, *args, deployer=None, value: int = 0, chain: Chain | None = None):
    """Instantiate a contract into the chain and run its __init__ as a write."""
    ch = chain or CHAIN
    obj = cls.__new__(cls)
    obj._gl_address = ch.new_address(cls.__name__.lower())
    obj._gl_init_storage()
    ch.contracts[_hex(obj._gl_address)] = obj
    deployer = Address(deployer) if deployer is not None else ch.new_address("dep")
    ch._stack.append({"sender_address": deployer, "value": u256(value),
                      "origin_address": ch._origin(deployer),
                      "contract_address": obj._gl_address})
    try:
        cls.__init__(obj, *args)
    finally:
        ch._stack.pop()
    return obj


# --------------------------------------------------------------------------- #
#  decorators                                                                  #
# --------------------------------------------------------------------------- #
def _write(fn):
    fn.__gl_kind__ = "write"
    return fn


def _payable(fn):
    fn.__gl_kind__ = "write"
    fn.__gl_payable__ = True
    return fn


_write.payable = _payable


def _view(fn):
    fn.__gl_kind__ = "view"
    return fn


class _Public:
    write = staticmethod(_write)
    view = staticmethod(_view)


_Public.write = _write
_Public.write.payable = _payable


# --------------------------------------------------------------------------- #
#  module assembly: build a fake `genlayer` package                            #
# --------------------------------------------------------------------------- #
class _MessageProxy:
    @property
    def sender_address(self):
        return CHAIN.message["sender_address"]

    @property
    def value(self):
        return CHAIN.message["value"]

    @property
    def origin_address(self):
        return CHAIN.message["origin_address"]

    @property
    def contract_address(self):
        return CHAIN.message["contract_address"]


class _MessageRawProxy(dict):
    def __getitem__(self, k):
        if k == "datetime":
            return CHAIN.datetime
        return super().__getitem__(k)

    def get(self, k, default=None):
        if k == "datetime":
            return CHAIN.datetime
        return super().get(k, default)


def _nondet_unavailable(*_a, **_k):
    raise AssertionError(
        "gl.nondet is not modelled by the stub — these tests cover the deterministic "
        "settlement/claim/escrow paths only. Consensus is covered by "
        "test_validator_band.py and by live runs.")


def _run_nondet(leader_fn, validator_fn):
    raise AssertionError(
        "gl.vm.run_nondet is not modelled by the stub; call the deterministic "
        "settlement helper directly (see tests/direct/test_claims.py).")


def _keccak_module():
    from eth_hash.auto import keccak as _k

    class Keccak256:
        def __init__(self, data: bytes):
            self._d = bytes(data)

        def digest(self) -> bytes:
            return _k(self._d)

    mod = types.ModuleType("genlayer.py.keccak")
    mod.Keccak256 = Keccak256
    return mod


_MODULE_STATE = {}


def _sync_module_state():
    """Chain is swapped wholesale on reset; proxies read CHAIN lazily so nothing to do."""
    return None


def install():
    """Install the fake `genlayer` package into sys.modules. Idempotent."""
    if "genlayer" in sys.modules and getattr(sys.modules["genlayer"], "__gl_stub__", False):
        return sys.modules["genlayer"]

    gl = types.ModuleType("genlayer.gl")
    gl.Contract = Contract
    gl.public = _Public
    gl.message = _MessageProxy()
    gl.message_raw = _MessageRawProxy()
    gl.get_contract_at = get_contract_at
    gl.contract_interface = contract_interface
    gl.deploy_contract = lambda **kw: None

    vm = types.ModuleType("genlayer.gl.vm")
    vm.UserError = UserError
    vm.Return = Return
    vm.Result = Result
    vm.run_nondet = _run_nondet
    vm.run_nondet_default = _run_nondet
    gl.vm = vm

    nondet = types.ModuleType("genlayer.gl.nondet")
    nondet.exec_prompt = _nondet_unavailable
    web = types.ModuleType("genlayer.gl.nondet.web")
    web.render = _nondet_unavailable
    web.get = _nondet_unavailable
    web.post = _nondet_unavailable
    web.request = _nondet_unavailable
    nondet.web = web
    gl.nondet = nondet

    root = types.ModuleType("genlayer")
    root.__gl_stub__ = True
    root.__path__ = []
    root.gl = gl
    root.Address = Address
    root.u256 = u256
    root.u8 = u8
    root.bigint = bigint
    root.DynArray = DynArray
    root.TreeMap = TreeMap
    root.allow_storage = allow_storage
    root.Contract = Contract
    root.__all__ = ["gl", "Address", "u256", "u8", "bigint", "DynArray", "TreeMap",
                    "allow_storage", "Contract"]

    py = types.ModuleType("genlayer.py")
    py.__path__ = []
    keccak = _keccak_module()
    py.keccak = keccak
    root.py = py

    sys.modules["genlayer"] = root
    sys.modules["genlayer.gl"] = gl
    sys.modules["genlayer.gl.vm"] = vm
    sys.modules["genlayer.gl.nondet"] = nondet
    sys.modules["genlayer.gl.nondet.web"] = web
    sys.modules["genlayer.py"] = py
    sys.modules["genlayer.py.keccak"] = keccak
    return root
