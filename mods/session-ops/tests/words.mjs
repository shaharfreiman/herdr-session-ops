import fs from "node:fs";
import path from "node:path";
const dir = process.argv[2];
const T = await import(path.join(dir, "sim/themes.js"));
await import(path.join(dir, "sim/themes/all.js"));
const keys = new Set();
for (const f of ["sim/stage/engine.js", "sim/sync.js", "sim/render.js"]) for (const m of fs.readFileSync(path.join(dir, f), "utf8").matchAll(/tword\("([A-Za-z_]+)"/g)) keys.add(m[1]);
let pass = 0, fail = 0;
for (const t of T.THEMES) for (const k of keys) { if (t.words?.[k]?.length) pass++; else { fail++; console.log(`FAIL  ${t.id} has no words for ${k}`); } }
console.log(`${pass} passed, ${fail} failed`);
process.exit(fail ? 1 : 0);
