import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { dirname, resolve } from "node:path";
import { WorldEngine, TICK_MS } from "../sim/stage/engine.js";
import { sync } from "../sim/sync.js";
import { audit } from "../sim/audit.js";
import { THEMES, setTheme } from "../sim/themes.js";
import "../sim/themes/all.js";

const MOD = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const POLL_MS = 5000;
const USAGE = "usage: audit_cli.mjs <config path> [--seconds N] [--world <id>]";

function parseArgs(argv) {
  const args = { config: null, seconds: 90, world: null };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === "--seconds") args.seconds = Number(argv[++i]);
    else if (a === "--world") args.world = argv[++i];
    else if (!args.config && !a.startsWith("--")) args.config = a;
    else throw new Error(`unknown argument ${a}`);
  }
  if (!args.config) throw new Error("missing config path");
  if (!(args.seconds > 0)) throw new Error("--seconds must be a positive number");
  return args;
}

function collect(config) {
  const out = execFileSync("python3", ["-I", `${MOD}/collect.py`, "--config", resolve(config)], { encoding: "utf8", timeout: 60000, maxBuffer: 64 << 20 });
  const s = JSON.parse(out);
  return { ...s, config_path: resolve(config) };
}

function forceFault(eng, id) {
  if (!id) return;
  eng.world.items.delete(id);
  eng.ents.delete(id);
}

function simulate(snap, worldId, seconds) {
  const th = THEMES.find((t) => t.id === worldId && t.world);
  if (!th) throw new Error(`unknown world "${worldId}"; one of ${THEMES.filter((t) => t.world).map((t) => t.id).join(", ")}`);
  setTheme(th.id);
  let now = Date.now();
  const end = now + seconds * 1000;
  const eng = new WorldEngine(th.world, now);
  const fault = process.env.SESSION_OPS_AUDIT_FAULT;
  const memo = new Map(), seen = new Map();
  let d = snap, syncedAt = now;
  sync(eng, d);
  while (now < end) {
    now += TICK_MS;
    if (now - syncedAt >= POLL_MS) {
      d = { ...d, at: d.at + Math.round((now - syncedAt) / 1000) };
      sync(eng, d);
      syncedAt = now;
    }
    eng.tick(now);
    forceFault(eng, fault);
    for (const v of audit(eng, d, now, memo)) seen.set(`${v.rule}:${v.ref}`, v);
  }
  return [...seen.values()];
}

try {
  const args = parseArgs(process.argv.slice(2));
  const snap = collect(args.config);
  const world = args.world ?? snap.config?.world?.default ?? "bar";
  const sim = snap.state_ok ? simulate(snap, world, args.seconds) : [];
  const report = { contract: snap.contract ?? [], sim, world, at: snap.at, state_ok: Boolean(snap.state_ok), state_error: snap.state_error ?? null, warnings: snap.warnings ?? [] };
  process.stdout.write(`${JSON.stringify(report)}\n`);
} catch (e) {
  process.stderr.write(`audit_cli: ${e?.message ?? e}\n${USAGE}\n`);
  process.exitCode = 2;
}
