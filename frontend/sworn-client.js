/* sworn-client.js — the ONLY integration surface between the SWORN console and
 * the chain (see docs/FRONTEND spec §5). Zero runtime dependencies.
 *
 * READS  : raw `gen_call` JSON-RPC against the public Bradbury RPC, replicating
 *          scripts/_gl.py::raw_read byte-for-byte (the Python SDK's read_contract
 *          is broken on Bradbury v0.18; the raw path is the proven one).
 *          No wallet needed — this is the trustless-reads story.
 * WRITES : injected EIP-1193 wallet (MetaMask with Bradbury as a custom chain).
 *          The tx `data` field carries the same RLP([calldata, leaderOnly]) the
 *          Python harness sends via genlayer_py.
 * POLLING: gen_getTransactionStatus, same status-code table as scripts/_gl.py.
 *
 * Works as a browser ES module and under Node >= 18 (for CI smoke tests).
 */

// ---------------------------------------------------------------- config ----
// Injected at hosting time from deploy/sworn.deployment.json — never hardcode
// the contract address in components; it rotates on redeploy.
export const DEFAULT_CONFIG = {
  contractAddress: null, // REQUIRED — set via configure() or sworn-config.js
  rpcUrl: "https://rpc-bradbury.genlayer.com",
  chainId: 4221,
  chainIdHex: "0x107d",
  explorerBase: "https://explorer-bradbury.genlayer.com",
  proxyHealthUrl: "https://sworn.onrender.com/health",
  // Read Architecture v2 (see docs/FRONTEND.md): the proxy is the single
  // upstream reader for every visitor's browser combined -- a performance
  // layer over public chain state, not a truth layer. Reads try this first
  // and fall back to direct gen_call automatically if it's cold/down.
  proxyBaseUrl: "https://sworn.onrender.com",
  // GenLayer consensus-layer constants (chain-fixed, not deploy-specific).
  // A write is NOT sent to the IC directly — it is wrapped in the consensus
  // contract's addTransaction(sender, recipient, numValidators, maxRotations,
  // calldata, validUntil) and sent HERE (mirrors genlayer_py write_contract).
  consensusMainContract: "0x0112Bf6e83497965A5fdD6Dad1E447a6E004271D",
  numValidators: 5,
  maxRotations: 3,
};

let CONFIG = { ...DEFAULT_CONFIG };
export function configure(overrides) {
  CONFIG = { ...CONFIG, ...overrides };
  return CONFIG;
}
export function getConfig() {
  return { ...CONFIG };
}

// ------------------------------------------------------- calldata codec ----
// Mirrors genlayer_py/abi/calldata (encoder.py / decoder.py / consts.py).
const TYPE_PINT = 1, TYPE_NINT = 2, TYPE_BYTES = 3, TYPE_STR = 4, TYPE_ARR = 5, TYPE_MAP = 6;
const SPECIAL_NULL = 0, SPECIAL_FALSE = 1 << 3, SPECIAL_TRUE = 2 << 3, SPECIAL_ADDR = (3 << 3) | 0;

function uleb128(n) {
  // n may be BigInt for safety on large u256 values
  let i = typeof n === "bigint" ? n : BigInt(n);
  if (i < 0n) throw new Error("uleb128: negative");
  const out = [];
  if (i === 0n) return [0];
  while (i > 0n) {
    let cur = Number(i & 0x7fn);
    i >>= 7n;
    if (i > 0n) cur |= 0x80;
    out.push(cur);
  }
  return out;
}

export function calldataEncode(x) {
  const mem = [];
  const te = new TextEncoder();
  function impl(b) {
    if (b === null || b === undefined) { mem.push(SPECIAL_NULL); return; }
    if (b === true) { mem.push(SPECIAL_TRUE); return; }
    if (b === false) { mem.push(SPECIAL_FALSE); return; }
    if (typeof b === "number" || typeof b === "bigint") {
      let v = typeof b === "bigint" ? b : BigInt(b);
      if (typeof b === "number" && !Number.isInteger(b)) throw new Error("calldata: non-integer number");
      if (v >= 0n) mem.push(...uleb128((v << 3n) | BigInt(TYPE_PINT)));
      else mem.push(...uleb128(((-v - 1n) << 3n) | BigInt(TYPE_NINT)));
      return;
    }
    if (b instanceof Uint8Array) {
      mem.push(...uleb128((BigInt(b.length) << 3n) | BigInt(TYPE_BYTES)));
      for (const byte of b) mem.push(byte);
      return;
    }
    if (typeof b === "string") {
      const bts = te.encode(b);
      mem.push(...uleb128((BigInt(bts.length) << 3n) | BigInt(TYPE_STR)));
      for (const byte of bts) mem.push(byte);
      return;
    }
    if (Array.isArray(b)) {
      mem.push(...uleb128((BigInt(b.length) << 3n) | BigInt(TYPE_ARR)));
      for (const item of b) impl(item);
      return;
    }
    if (typeof b === "object") {
      const keys = Object.keys(b).sort();
      mem.push(...uleb128((BigInt(keys.length) << 3n) | BigInt(TYPE_MAP)));
      for (const k of keys) {
        const kb = te.encode(k);
        mem.push(...uleb128(kb.length));
        for (const byte of kb) mem.push(byte);
        impl(b[k]);
      }
      return;
    }
    throw new Error("calldata: invalid type " + typeof b);
  }
  impl(x);
  return new Uint8Array(mem);
}

export function calldataDecode(mem0) {
  let mem = mem0 instanceof Uint8Array ? mem0 : new Uint8Array(mem0);
  let pos = 0;
  const td = new TextDecoder();
  function readUleb() {
    let ret = 0n, off = 0n;
    for (;;) {
      const m = mem[pos++];
      ret |= BigInt(m & 0x7f) << off;
      off += 7n;
      if ((m & 0x80) === 0) break;
    }
    return ret;
  }
  function asNum(big) {
    // keep protocol integers exact: return Number when safe, else BigInt
    return big <= BigInt(Number.MAX_SAFE_INTEGER) ? Number(big) : big;
  }
  function impl() {
    const code = readUleb();
    const typ = Number(code & 7n);
    if (typ === 0) {
      const c = Number(code);
      if (c === SPECIAL_NULL) return null;
      if (c === SPECIAL_FALSE) return false;
      if (c === SPECIAL_TRUE) return true;
      if (c === SPECIAL_ADDR) {
        const addr = mem.slice(pos, pos + 20);
        pos += 20;
        return "0x" + Array.from(addr, (b) => b.toString(16).padStart(2, "0")).join("");
      }
      throw new Error("calldata: unknown special " + c);
    }
    const val = code >> 3n;
    if (typ === TYPE_PINT) return asNum(val);
    if (typ === TYPE_NINT) return asNum(-val - 1n);
    if (typ === TYPE_BYTES) {
      const out = mem.slice(pos, pos + Number(val));
      pos += Number(val);
      return out;
    }
    if (typ === TYPE_STR) {
      const out = td.decode(mem.slice(pos, pos + Number(val)));
      pos += Number(val);
      return out;
    }
    if (typ === TYPE_ARR) {
      const out = [];
      for (let i = 0n; i < val; i++) out.push(impl());
      return out;
    }
    if (typ === TYPE_MAP) {
      const out = {};
      for (let i = 0n; i < val; i++) {
        const le = Number(readUleb());
        const key = td.decode(mem.slice(pos, pos + le));
        pos += le;
        out[key] = impl();
      }
      return out;
    }
    throw new Error("calldata: invalid type " + typ);
  }
  const res = impl();
  if (pos !== mem.length) throw new Error("calldata: unparsed tail at " + pos + "/" + mem.length);
  return res;
}

// ----------------------------------------------------------------- RLP ----
// Minimal RLP encoder for what gen_call needs: byte strings and (nested) lists.
export function rlpEncode(item) {
  function enc(x) {
    if (x instanceof Uint8Array) {
      if (x.length === 1 && x[0] < 0x80) return x;
      return cat(lenPrefix(x.length, 0x80), x);
    }
    if (Array.isArray(x)) {
      const parts = x.map(enc);
      const total = parts.reduce((n, p) => n + p.length, 0);
      return cat(lenPrefix(total, 0xc0), ...parts);
    }
    throw new Error("rlp: unsupported type");
  }
  function lenPrefix(len, offset) {
    if (len < 56) return new Uint8Array([offset + len]);
    const bytes = [];
    let l = len;
    while (l > 0) { bytes.unshift(l & 0xff); l >>= 8; }
    return new Uint8Array([offset + 55 + bytes.length, ...bytes]);
  }
  function cat(...arrs) {
    const total = arrs.reduce((n, a) => n + a.length, 0);
    const out = new Uint8Array(total);
    let o = 0;
    for (const a of arrs) { out.set(a, o); o += a.length; }
    return out;
  }
  return enc(item);
}

const toHex = (u8) => "0x" + Array.from(u8, (b) => b.toString(16).padStart(2, "0")).join("");
const fromHex = (hex) => {
  const h = hex.startsWith("0x") ? hex.slice(2) : hex;
  const out = new Uint8Array(h.length / 2);
  for (let i = 0; i < out.length; i++) out[i] = parseInt(h.slice(i * 2, i * 2 + 2), 16);
  return out;
};

// ---------------------------------------------------------- JSON-RPC core ----
// Retries transient transport failures (network drop, 429, 5xx, Cloudflare
// hiccups) with backoff — hydrate fires 1+1+N reads and a single flaky request
// used to abort the whole page. JSON-RPC application errors (obj.error) are
// deterministic and are NOT retried. Same URL + payload as scripts/_gl.py.
let rpcId = 1;
const RPC_RETRIES = 3;
const RPC_BACKOFF_MS = [200, 600, 1400];
async function rpc(method, params) {
  let lastErr;
  for (let attempt = 0; attempt <= RPC_RETRIES; attempt++) {
    try {
      return await rpcOnce(method, params);
    } catch (e) {
      lastErr = e;
      if (e && e.__rpcApplicationError) throw e;   // deterministic — don't retry
      if (attempt < RPC_RETRIES) await new Promise((r) => setTimeout(r, RPC_BACKOFF_MS[attempt] || 1400));
    }
  }
  throw lastErr;
}
async function rpcOnce(method, params) {
  const res = await fetch(CONFIG.rpcUrl, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ jsonrpc: "2.0", id: rpcId++, method, params }),
  });
  if (!res.ok) throw new Error("rpc http " + res.status);
  const obj = await res.json();
  if (obj.error) { const err = new Error("rpc error: " + (obj.error.message || JSON.stringify(obj.error))); err.__rpcApplicationError = true; throw err; }
  return obj.result;
}

// -------------------------------------------------------------- READS ----
const ZERO_ADDR = "0x0000000000000000000000000000000000000000";

async function genCallRead(fn, args, { finality = "latest-nonfinal", from } = {}) {
  if (!CONFIG.contractAddress) throw new Error("sworn-client: configure({contractAddress}) first");
  const calldata = calldataEncode(args && args.length ? { method: fn, args } : { method: fn });
  const data = toHex(rlpEncode([calldata, new Uint8Array([0])]));
  const result = await rpc("gen_call", [{
    type: "read",
    to: CONFIG.contractAddress,
    from: from || CONFIG.readFrom || ZERO_ADDR,
    data,
    transaction_hash_variant: finality,
  }]);
  const payload = result && typeof result === "object" ? result.data : result;
  return calldataDecode(fromHex(String(payload)));
}

export const getParams = (opts) => genCallRead("params", [], opts);
export const listAssertions = (statusFilter = "", opts) => genCallRead("list_assertions", [statusFilter], opts);
export const getAssertion = (id, opts) => genCallRead("get_assertion", [id], opts);
export const getDisputeSummary = (id, opts) => genCallRead("dispute_summary", [id], opts);
export const readTruth = (id, opts) => genCallRead("read_truth", [id], opts);
export const readTruthByRef = (ref, opts) => genCallRead("read_truth_by_ref", [ref], opts);

export async function getAssertionsBatch(ids, { concurrency = 3, ...opts } = {}) {
  const out = [];
  for (let i = 0; i < ids.length; i += concurrency) {
    const chunk = ids.slice(i, i + concurrency);
    out.push(...await Promise.all(chunk.map((id) => getAssertion(id, opts))));
  }
  return out;
}

export async function listByStatuses(statuses, opts) {
  const lists = await Promise.all(statuses.map((s) => listAssertions(s, opts)));
  return [...new Set(lists.flat())];
}

export async function getBalance(addr) {
  const hex = await rpc("eth_getBalance", [addr, "latest"]);
  return BigInt(hex);
}

// ------------------------------------------------ CACHED STATE (proxy) ----
// Read Architecture v2: the Render proxy is the single upstream reader for
// every visitor's browser combined (O(1) upstream load instead of
// O(visitors x assertions)). Reads try the proxy's cache first; on any
// failure (cold start, 503, network) they fall back to the direct gen_call
// path above automatically -- same shape either way, so callers don't branch.
// The cache is a performance layer, never a truth layer: writes never touch
// it, and verifyOnChain() re-reads straight from the chain, bypassing it.
const _stateEtag = {};   // cache key -> last ETag seen
const _stateBody = {};   // cache key -> last parsed body for that ETag (304 reuse)
const _stateInflight = {}; // cache key -> in-flight promise (coalesce concurrent callers)
let _proxyWarned = false;

async function _fetchState(path, key) {
  const url = CONFIG.proxyBaseUrl + path;
  const headers = {};
  if (_stateEtag[key]) headers["If-None-Match"] = _stateEtag[key];
  const res = await fetch(url, { method: "GET", headers });
  if (res.status === 304 && _stateBody[key]) return _stateBody[key];
  if (!res.ok) throw new Error("proxy state http " + res.status);
  const body = await res.json();
  const etag = res.headers.get("ETag");
  if (etag) { _stateEtag[key] = etag; _stateBody[key] = body; }
  return body;
}

function _coalesce(key, fn) {
  if (_stateInflight[key]) return _stateInflight[key];
  const p = fn().finally(() => { delete _stateInflight[key]; });
  _stateInflight[key] = p;
  return p;
}

/** {params, assertions, fetched_at, source: "proxy"|"direct"}. Tries the
 * proxy's joined /state/summary (one request, no browser-side N+1); falls
 * back to the direct params+list+batch path used before Read Architecture v2. */
export function getStateSummary() {
  return _coalesce("summary", async () => {
    try {
      const snap = await _fetchState("/state/summary", "summary");
      return { ...snap, source: "proxy" };
    } catch (e) {
      if (!_proxyWarned) { console.warn("sworn-client: proxy read unavailable, falling back to direct RPC", e); _proxyWarned = true; }
      const params = await getParams();
      const ids = await listAssertions("");
      const assertions = ids.length ? await getAssertionsBatch(ids) : [];
      return { params, assertions, fetched_at: Date.now() / 1000, source: "direct" };
    }
  });
}

/** {assertion, dispute_summary, read_truth, fetched_at, source}. Same
 * try-proxy-then-fall-back shape as getStateSummary, keyed per assertion id. */
export function getStateAssertion(id) {
  return _coalesce("detail:" + id, async () => {
    try {
      const snap = await _fetchState("/state/assertion/" + id, "detail:" + id);
      return { ...snap, source: "proxy" };
    } catch (e) {
      if (!_proxyWarned) { console.warn("sworn-client: proxy read unavailable, falling back to direct RPC", e); _proxyWarned = true; }
      const [assertion, dispute_summary, read_truth] = await Promise.all([
        getAssertion(id), getDisputeSummary(id), readTruth(id),
      ]);
      return { assertion, dispute_summary, read_truth, fetched_at: Date.now() / 1000, source: "direct" };
    }
  });
}

/** The trustlessness affordance made visible: re-read one assertion straight
 * from the chain, bypassing the proxy cache entirely, so a user can confirm
 * the cached view matches what the chain itself says right now. */
export async function verifyOnChain(id) {
  const [assertion, read_truth] = await Promise.all([getAssertion(id), readTruth(id)]);
  return { assertion, read_truth, verified_at: Date.now() / 1000 };
}

// -------------------------------------------------- polling scheduler ----
// Recursive setTimeout (not setInterval): jittered base interval so many
// open tabs don't all poll in lockstep, exponential backoff on failure
// (2s -> 4s -> 8s .. capped 60s), reset to the base interval on success.
function _jitter(ms) {
  const delta = ms * 0.2;
  return Math.round(ms - delta + Math.random() * 2 * delta);
}
export function createPoller(fn, baseMs) {
  let stopped = false, timer = null, backoffStep = 0;
  function schedule(ms) { if (!stopped) timer = setTimeout(tick, ms); }
  async function tick() {
    if (stopped) return;
    try {
      await fn();
      backoffStep = 0;
      schedule(_jitter(baseMs));
    } catch (e) {
      backoffStep += 1;
      schedule(Math.min(60000, 2000 * 2 ** (backoffStep - 1)));
    }
  }
  schedule(_jitter(baseMs));
  return () => { stopped = true; if (timer) clearTimeout(timer); };
}

// ------------------------------------------------------------ TX STATUS ----
// Mirrors scripts/_gl.py: GOOD = {5 ACCEPTED, 7 FINALIZED};
// BAD = {6 UNDETERMINED, 8 CANCELED, 12 VALIDATORS_TIMEOUT, 13 LEADER_TIMEOUT}
export const TX_GOOD = { 5: "ACCEPTED", 7: "FINALIZED" };
export const TX_BAD = { 6: "UNDETERMINED", 8: "CANCELED", 12: "VALIDATORS_TIMEOUT", 13: "LEADER_TIMEOUT" };

export async function txStatus(hash) {
  const res = await rpc("gen_getTransactionStatus", [{ txId: hash }]);
  return res || {};
}

/** Poll until terminal status. onTick(statusName, code, elapsedSec) fires on change. */
export async function pollTx(hash, { timeoutMs = 600000, intervalMs = 5000, onTick } = {}) {
  const t0 = Date.now();
  let last = null;
  for (;;) {
    if (Date.now() - t0 > timeoutMs) return { done: false, status: "TIMEOUT", lastCode: last };
    const res = await txStatus(hash);
    const code = res.statusCode;
    if (code !== last) {
      last = code;
      if (onTick) onTick(res.status, code, Math.round((Date.now() - t0) / 1000));
    }
    if (code in TX_GOOD) return { done: true, ok: true, status: TX_GOOD[code], code };
    if (code in TX_BAD) return { done: true, ok: false, status: TX_BAD[code], code };
    await new Promise((r) => setTimeout(r, intervalMs));
  }
}

// -------------------------------------------------------------- WRITES ----
// Injected EIP-1193 wallet (MetaMask). Adds Bradbury as a custom chain on demand.
export async function ensureWallet() {
  const eth = typeof window !== "undefined" && window.ethereum;
  if (!eth) throw new Error("No injected wallet found — install MetaMask to submit transactions.");
  const accounts = await eth.request({ method: "eth_requestAccounts" });
  const currentChain = await eth.request({ method: "eth_chainId" });
  if (parseInt(currentChain, 16) !== CONFIG.chainId) {
    try {
      await eth.request({ method: "wallet_switchEthereumChain", params: [{ chainId: CONFIG.chainIdHex }] });
    } catch (e) {
      if (e && (e.code === 4902 || String(e.message || "").includes("Unrecognized"))) {
        await eth.request({
          method: "wallet_addEthereumChain",
          params: [{
            chainId: CONFIG.chainIdHex,
            chainName: "GenLayer Bradbury Testnet",
            rpcUrls: [CONFIG.rpcUrl],
            nativeCurrency: { name: "GEN Token", symbol: "GEN", decimals: 18 },
            blockExplorerUrls: [CONFIG.explorerBase],
          }],
        });
      } else throw e;
    }
  }
  return accounts[0];
}

// --- minimal ABI encoding for the one call we make: addTransaction(...) ------
const word = (hexOrBig) => {
  if (typeof hexOrBig === "string") {               // address
    const h = hexOrBig.replace(/^0x/, "").toLowerCase();
    return h.slice(-40).padStart(64, "0");
  }
  return BigInt(hexOrBig).toString(16).padStart(64, "0"); // uint256
};
function encodeAddTransaction(sender, recipient, numV, maxRot, calldataBytes, validUntil) {
  // signature: addTransaction(address,address,uint256,uint256,bytes,uint256)
  const selector = "e71d5196";
  const HEAD_WORDS = 6;
  const offset = HEAD_WORDS * 32; // dynamic `bytes` starts right after the head
  const head =
    word(sender) + word(recipient) + word(numV) + word(maxRot) + word(offset) + word(validUntil);
  // tail: 32-byte length, then the bytes right-padded to a 32-byte boundary
  const len = calldataBytes.length;
  const padded = Math.ceil(len / 32) * 32;
  const body = new Uint8Array(padded);
  body.set(calldataBytes);
  const tail = word(len) + Array.from(body, (b) => b.toString(16).padStart(2, "0")).join("");
  return "0x" + selector + head + tail;
}

async function walletWrite(fn, args, { valueWei = 0n } = {}) {
  const from = await ensureWallet();
  // inner GenVM calldata, RLP([calldata, leaderOnly=False]); False -> empty bytes (0x80)
  const calldata = calldataEncode(args && args.length ? { method: fn, args } : { method: fn });
  const innerRlp = rlpEncode([calldata, new Uint8Array([])]);
  // wrap in the consensus contract's addTransaction; the bond rides as tx value
  const data = encodeAddTransaction(
    from, CONFIG.contractAddress, CONFIG.numValidators, CONFIG.maxRotations, innerRlp, 0);
  const tx = {
    from,
    to: CONFIG.consensusMainContract,
    data,
    value: valueWei ? "0x" + BigInt(valueWei).toString(16) : "0x0",
  };
  const l1Hash = await window.ethereum.request({ method: "eth_sendTransaction", params: [tx] });
  // The pollable GenLayer tx id is emitted (NewTransaction/CreatedTransaction) in
  // the receipt, not the L1 hash. Resolve it before returning so callers can poll.
  return (await genTxIdFromReceipt(l1Hash)) || l1Hash;
}

// NewTransaction(bytes32 txId, address, address) / CreatedTransaction(bytes32 txId, uint256)
const TOPIC_NEW = "0xdab9102861c7483a187584d6371d88316f005af507982ccf95c110879f3ed5a5";
const TOPIC_CREATED = "0x8620e7f03a280a3d2aa84bd41ba19524c2d7f1dbfa9d79cb81877b0f8c963f9b";
async function genTxIdFromReceipt(l1Hash, { tries = 20, intervalMs = 1500 } = {}) {
  for (let i = 0; i < tries; i++) {
    let receipt = null;
    try { receipt = await rpc("eth_getTransactionReceipt", [l1Hash]); } catch (e) {}
    if (receipt && receipt.logs) {
      const cm = CONFIG.consensusMainContract.toLowerCase();
      for (const log of receipt.logs) {
        if ((log.address || "").toLowerCase() !== cm) continue;
        const t0 = (log.topics && log.topics[0] || "").toLowerCase();
        if ((t0 === TOPIC_NEW || t0 === TOPIC_CREATED) && log.topics[1]) return log.topics[1];
      }
      if (receipt.status && parseInt(receipt.status, 16) === 0)
        throw new Error("Transaction reverted at the consensus contract.");
      return null; // mined but no GenLayer tx event — surface the L1 hash
    }
    await new Promise((r) => setTimeout(r, intervalMs));
  }
  return null;
}

export const swear = ({ statement, kind, sources = [], specJson = "", refHash = "", bondWei }) =>
  walletWrite("swear", [statement, kind, sources, specJson, refHash], { valueWei: bondWei });
export const challenge = ({ id, bondWei }) => walletWrite("challenge", [id], { valueWei: bondWei });
export const resolve = (id) => walletWrite("resolve", [id]);
export const finalizeUnchallenged = (id) => walletWrite("finalize_unchallenged", [id]);
export const claimBond = (id) => walletWrite("claim_bond", [id]);

// -------------------------------------------------------------- helpers ----
export async function warmProxy() {
  try {
    const r = await fetch(CONFIG.proxyHealthUrl, { method: "GET" });
    return r.ok;
  } catch { return false; }
}

/** Contract ERR_* static strings → friendly UI copy. */
const ERROR_MAP = [
  ["duplicate live assertion", "An identical live statement already exists — reword it or wait for the existing one to settle."],
  ["bond below minimum", "Bond is below this address's required minimum — raise the bond and retry."],
  ["challenge window closed", "The challenge window has closed — this assertion can now be finalized."],
  ["challenge window still open", "The challenge window is still open — finalization unlocks when it ends."],
  ["already settled", "This assertion is already settled."],
  ["assertion not found", "No assertion exists at that id."],
  ["assertion is not challenged", "This assertion has no active challenge to resolve."],
  ["wrong status for this action", "This action isn't available in the assertion's current state."],
  ["nothing to claim", "Nothing to claim for this address on this assertion."],
  ["forbidden token", "The statement contains disallowed control text — remove instruction-like phrases."],
  ["invalid assertion input", "The statement or inputs are invalid — check length and formatting."],
  ["invalid onchain metric spec", "The ONCHAIN_METRIC spec JSON is invalid — check the six required fields."],
  ["no evidence reachable", "No evidence was reachable for this claim."],
  ["resolve disabled", "Resolution is currently disabled by the protocol admin."],
  ["admin only", "This action is admin-only."],
];
export function mapError(rawMsg) {
  const msg = String(rawMsg || "");
  for (const [needle, friendly] of ERROR_MAP) {
    if (msg.toLowerCase().includes(needle)) return friendly;
  }
  if (msg.includes("reverted")) return "Transaction reverted — the contract rejected this action.";
  return msg;
}

/** Wei string/BigInt → GEN display at 6dp (all display math client-side only). */
export function fmtGen(wei) {
  const w = BigInt(wei || 0);
  const whole = w / 10n ** 18n;
  const frac = (w % 10n ** 18n) / 10n ** 12n; // 6 dp
  return whole.toString() + "." + frac.toString().padStart(6, "0");
}

export const explorerTx = (hash) => CONFIG.explorerBase + "/tx/" + hash;
export const explorerContract = (addr) => CONFIG.explorerBase + "/contract/" + addr;
