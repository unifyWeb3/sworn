# GENLAYER-FEEDBACK

Running log of GenVM / SDK / testnet quirks hit while building SWORN, and the workarounds. (The audit flags this kind of documentation as a featuring signal.)

## Confirmed before building (from SDK source + cohort)

- **`gl.block` does not exist.** No block height/timestamp primitive in the Python SDK (`genlayerlabs/genvm` → `runners/genlayer-py-std/src/genlayer`). The only deterministic time source is `gl.message_raw["datetime"]` (an ISO string in `MessageRawType`, part of the consensus message). SWORN's timing is built on it.
- **`run_nondet_unsafe` is not in the current SDK.** Use `gl.vm.run_nondet_default(leader_fn, validator_fn, *, compare_user_errors=…, compare_vm_errors=…)` (recommended; sandboxes the validator, finalizes matching errors) or `gl.vm.run_nondet(...)`. Several older repos used `run_nondet_unsafe`.
- **`read_contract` is broken on Bradbury (≈v0.18).** Reads must go through raw `gen_call`:
  ```python
  data = [A.calldata.encode(A.make_calldata_object(method=fn, args=args, kwargs=None)), b"\x00"]
  client.provider.make_request(method="gen_call", params=[{
      "type": "read", "to": addr, "from": account.address,
      "data": A.serialize(data), "transaction_hash_variant": "latest-nonfinal"}])
  ```
  Implemented in `scripts/_gl.py::raw_read`.
- **Keccak import path:** `from genlayer.py.keccak import Keccak256`.
- **Storage typing:** `int` is forbidden in persistent fields; use `u256`/`bigint`. TreeMap/DynArray must be fully specialized. Calldata mappings use **str keys**.

## To resolve during gate-zero / build  ([VERIFY-ON-DOCS])

- [ ] **G0-TIME:** does a deterministic write reading `gl.message_raw["datetime"]` finalize across validators? (expected yes — it's in the shared message)
- [ ] native-GEN transfer API for `claim_bond` payout — confirm `chain.Account(addr).emit_transfer(value, on='finalized')` works on Bradbury, vs emitting a settlement intent for a relayer.
- [ ] `--fees` shape required for a nondet write on Bradbury (record from gate-zero tx).
- [ ] Phase 3: whether native `gl.evm` view-calls work, or eth_call must go over `gl.nondet.web.post` JSON-RPC (tokenpost found the native path broken).

## Hit during build (append as you go)

- (date) — symptom — workaround — whether reported upstream.
