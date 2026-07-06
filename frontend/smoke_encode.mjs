// Verify the JS write encoding matches the genlayer_py reference byte-for-byte.
import { calldataEncode, rlpEncode } from "./sworn-client.js";

const toHex = (u8) => "0x" + Array.from(u8, (b) => b.toString(16).padStart(2, "0")).join("");

// reproduce walletWrite's inner encoding for the sample swear
const calldata = calldataEncode({ method: "swear", args: ["test statement", "WEB_EVENT", [], "", ""] });
console.log("INNER_CALLDATA", toHex(calldata));
const innerRlp = rlpEncode([calldata, new Uint8Array([])]);
console.log("INNER_RLP     ", toHex(innerRlp));

// reproduce encodeAddTransaction (inline copy to avoid exporting internals)
const word = (x) => typeof x === "string"
  ? x.replace(/^0x/, "").toLowerCase().slice(-40).padStart(64, "0")
  : BigInt(x).toString(16).padStart(64, "0");
const SENDER = "0x3211d1419709682b81c53CC51cb63622E25488d3";
const SWORN = "0x8666000Ef799ab17B8d7330D3fAdA060b94dF3Cd";
const len = innerRlp.length, padded = Math.ceil(len / 32) * 32;
const body = new Uint8Array(padded); body.set(innerRlp);
const data = "0xe71d5196" + word(SENDER) + word(SWORN) + word(5) + word(3) + word(6 * 32) + word(0)
  + word(len) + Array.from(body, (b) => b.toString(16).padStart(2, "0")).join("");
console.log("ADDTX_DATA    ", data);

const REF = {
  INNER_CALLDATA: "0x1604617267732d74746573742073746174656d656e744c5745425f4556454e54050404066d6574686f642c7377656172",
  INNER_RLP: "0xf2b01604617267732d74746573742073746174656d656e744c5745425f4556454e54050404066d6574686f642c737765617280",
  ADDTX_DATA: "0xe71d51960000000000000000000000003211d1419709682b81c53cc51cb63622e25488d30000000000000000000000008666000ef799ab17b8d7330d3fada060b94df3cd0000000000000000000000000000000000000000000000000000000000000005000000000000000000000000000000000000000000000000000000000000000300000000000000000000000000000000000000000000000000000000000000c000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000033f2b01604617267732d74746573742073746174656d656e744c5745425f4556454e54050404066d6574686f642c73776561728000000000000000000000000000",
};
let failed = false;
for (const [k, v] of Object.entries(REF)) {
  const got = { INNER_CALLDATA: toHex(calldata), INNER_RLP: toHex(innerRlp), ADDTX_DATA: data }[k];
  const match = got.toLowerCase() === v.toLowerCase();
  console.log((match ? "  ok  " : " FAIL ") + k);
  if (!match) { failed = true; console.log("    ref:", v, "\n    got:", got); }
}
console.log(failed ? "\nENCODING MISMATCH" : "\nENCODING MATCHES genlayer_py byte-for-byte.");
process.exit(failed ? 1 : 0);
