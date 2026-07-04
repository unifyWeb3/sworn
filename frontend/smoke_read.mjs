// Phase 0 spike: prove the zero-dependency gen_call read path works from JS.
// Run: node frontend/_spike_read.mjs   (Node >= 18)
import { configure, getParams, listAssertions, getAssertion, readTruth, fmtGen } from "./sworn-client.js";
import { SWORN_CONFIG } from "./sworn-config.js";

configure(SWORN_CONFIG);

console.log("== params() ==");
const params = await getParams();
console.log(params);

console.log("\n== list_assertions('') ==");
const ids = await listAssertions("");
console.log(ids);

if (ids.length) {
  console.log("\n== get_assertion(first) ==");
  const a = await getAssertion(ids[0]);
  console.log(a);
  console.log("bond in GEN:", fmtGen(a.bond));

  console.log("\n== read_truth(first) ==");
  console.log(await readTruth(ids[0]));
}

console.log("\nSPIKE OK — raw gen_call read path works from JS with zero deps.");
