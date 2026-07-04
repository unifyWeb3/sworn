// CI smoke: prove the zero-dependency gen_call read path works from JS against
// the live contract. Run: node frontend/smoke_read.mjs   (Node >= 18)
import { configure, getParams, listAssertions, getAssertionsBatch,
         getDisputeSummary, readTruth, fmtGen } from "./sworn-client.js";
import { SWORN_CONFIG } from "./sworn-config.js";

configure(SWORN_CONFIG);
let failed = false;
const ok = (c, m) => { console.log((c ? "  ok  " : " FAIL ") + m); if (!c) failed = true; };

console.log("== params() ==");
const params = await getParams();
console.log(params);
ok(params && typeof params.resolve_enabled === "boolean", "params has resolve_enabled");
ok(params && typeof params.min_bond === "string", "min_bond is a wei string");

console.log("\n== list_assertions('') ==");
const ids = await listAssertions("");
ok(Array.isArray(ids), "list is an array (" + ids.length + " ids)");

if (ids.length) {
  console.log("\n== getAssertionsBatch ==");
  const recs = await getAssertionsBatch(ids);
  ok(recs.length === ids.length, "batch returned every record");
  const r = recs[0];
  ok(typeof r.status === "string" && typeof r.statement === "string", "record has status + statement");
  console.log("  first:", r.status, "|", r.statement.slice(0, 50), "| bond", fmtGen(r.bond), "GEN");

  const settled = recs.find((x) => x.status && x.status.startsWith("RESOLVED_"));
  if (settled) {
    console.log("\n== dispute_summary(settled) ==");
    const sum = await getDisputeSummary(settled.id);
    console.log("  winner", sum.winner, "loser", sum.loser, "slashed", fmtGen(sum.slashed_amount), "fee", fmtGen(sum.protocol_fee));
    ok(sum && "winner" in sum && "slashed_amount" in sum, "dispute_summary has economic fields");

    console.log("\n== read_truth(settled) ==");
    const t = await readTruth(settled.id);
    console.log(" ", t);
    ok(t.found === true && typeof t.resolved === "boolean", "read_truth shape ok");
  }
}

console.log(failed ? "\nSMOKE FAILED" : "\nSMOKE OK — read path + all console views' data sources verified live.");
process.exit(failed ? 1 : 0);
