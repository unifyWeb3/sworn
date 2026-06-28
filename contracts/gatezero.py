# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }
from genlayer import *


class GateZero(gl.Contract):
    last_label: str
    last_dt: str
    prev_dt: str
    nondet_rounds: u256

    def __init__(self) -> None:
        self.last_label = ""
        self.last_dt = ""
        self.prev_dt = ""
        self.nondet_rounds = u256(0)

    @gl.public.write
    def probe_const(self) -> None:
        def leader_fn() -> dict:
            return {"label": "TRUE"}

        def validator_fn(leader_res: gl.vm.Result) -> bool:
            if not isinstance(leader_res, gl.vm.Return):
                return False
            led = leader_res.calldata
            mine = leader_fn()
            return isinstance(led, dict) and led.get("label") == mine["label"]

        result = gl.vm.run_nondet(leader_fn, validator_fn)
        self.last_label = str(result["label"])
        self.nondet_rounds = u256(int(self.nondet_rounds) + 1)

    @gl.public.write
    def probe_dt(self) -> None:
        self.prev_dt = self.last_dt
        self.last_dt = gl.message_raw["datetime"]

    @gl.public.view
    def get_state(self) -> str:
        return ("nondet_rounds=" + str(int(self.nondet_rounds))
                + " | last_label=" + self.last_label
                + " | prev_dt=" + self.prev_dt
                + " | last_dt=" + self.last_dt)
