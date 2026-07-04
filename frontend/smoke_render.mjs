// Headless render smoke: extract the DCLogic class, stub the DCLogic base +
// window.SwornClient (real client), and exercise renderVals() on:
//   (1) initial empty state (renders before componentDidMount),
//   (2) a hydrated state (live records),
//   (3) a detail state.
// Verifies the binding logic never throws and produces the keys the template needs.
import { readFileSync } from "fs";
import * as Client from "./sworn-client.js";
import { SWORN_CONFIG } from "./sworn-config.js";
Client.configure(SWORN_CONFIG);

globalThis.window = { SwornClient: Client };
globalThis.document = { hidden: false, addEventListener() {}, removeEventListener() {}, querySelector() { return null; } };
globalThis.localStorage = { getItem() { return null; }, setItem() {} };

class DCLogic {
  constructor() { this.state = {}; this.props = {}; }
  setState(patch) { this.state = { ...this.state, ...(typeof patch === "function" ? patch(this.state) : patch) }; }
}
const React = { createElement: () => ({}) };

const html = readFileSync(new URL("./SWORN Console.dc.html", import.meta.url), "utf8");
const src = html.match(/data-dc-script[^>]*>([\s\S]*?)<\/script>/)[1];
const Component = new Function("DCLogic", "StreamableLogic", "React",
  src + '\n;return Component;')(DCLogic, DCLogic, React);

let failed = false;
const ok = (c, m) => { console.log((c ? "  ok  " : " FAIL ") + m); if (!c) failed = true; };

const c = new Component();
c.state = { ...c.state };          // instance copy of the class-field default state
c.C = Client;

const routes = ["dashboard", "assertions", "detail", "swear", "readtruth", "activity", "validators", "wallet", "developers", "docs", "settings"];

// (1) initial empty state — must not throw for any route
for (const r of routes) {
  c.state.route = r;
  try { const v = c.renderVals(); ok(!!v && typeof v === "object", "empty-state renderVals(" + r + ")"); }
  catch (e) { ok(false, "empty-state renderVals(" + r + ") threw: " + e.message); }
}

// (2) hydrate from live chain, then render every route
console.log("\n-- hydrating from live chain --");
await c.hydrate();
ok(Array.isArray(c.state.records), "records hydrated (" + (c.state.records || []).length + ")");
for (const r of routes) {
  c.state.route = r;
  try { c.renderVals(); ok(true, "hydrated renderVals(" + r + ")"); }
  catch (e) { ok(false, "hydrated renderVals(" + r + ") threw: " + e.message); }
}

// (3) detail state on a real id
if ((c.state.records || []).length) {
  const id = c.state.records[0].id;
  await c.refreshDetail(id);
  c.state.route = "detail"; c.state.detailId = id;
  try {
    const v = c.renderVals();
    ok(v.detail && v.detail.a && v.detail.steps.length === 6, "detail view-model built (label=" + v.detail.a.label + ")");
    console.log("  detail.canChallenge=" + v.detail.canChallenge + " canFinalize=" + v.detail.canFinalize + " canResolve=" + v.detail.canResolve + " settled=" + v.detail.settled);
  } catch (e) { ok(false, "detail renderVals threw: " + e.message); }
}

// (4) read_truth explorer against a real id
if ((c.state.records || []).length) {
  await c.runRt(c.state.records[0].id);
  ok(c.state.rt && (c.state.rt.found || c.state.rt.missing), "runRt produced a result (found=" + (c.state.rt && c.state.rt.found) + ")");
}

console.log(failed ? "\nRENDER SMOKE FAILED" : "\nRENDER SMOKE OK — binding logic runs clean on empty + live state across all routes.");
process.exit(failed ? 1 : 0);
