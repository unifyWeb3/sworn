import { readFileSync } from "fs";
const html = readFileSync(new URL("./SWORN Console.dc.html", import.meta.url), "utf8");
const m = html.match(/data-dc-script[^>]*>([\s\S]*?)<\/script>/);
if (!m) { console.error("no dc-script found"); process.exit(1); }
const src = m[1];
try {
  // Same wrapping support.js uses; compiling validates syntax without running.
  new Function("DCLogic", "StreamableLogic", "React",
    src + '\n;return (typeof Component!=="undefined"&&Component)||undefined;');
  console.log("DCLogic script: SYNTAX OK (" + src.split("\n").length + " lines)");
} catch (e) {
  console.error("SYNTAX ERROR:", e.message);
  process.exit(1);
}
