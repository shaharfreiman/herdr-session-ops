import { spawnSync } from "node:child_process";
import { mkdtempSync, copyFileSync, writeFileSync, chmodSync, mkdirSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const dir = process.argv[2];
const FIX = `${dir}/tests/fixtures`;

let pass = 0, fail = 0;
const expect = (label, got, want) => {
  const ok = JSON.stringify(got) === JSON.stringify(want);
  ok ? pass++ : fail++;
  console.log(`${ok ? "PASS" : "FAIL"}  ${label}${ok ? "" : ` (got ${JSON.stringify(got)}, want ${JSON.stringify(want)})`}`);
};

const tmp = mkdtempSync(join(tmpdir(), "audit-cli-"));
const bin = join(tmp, "bin");
mkdirSync(bin);
writeFileSync(join(bin, "claude"), "#!/bin/sh\necho '[]'\n");
chmodSync(join(bin, "claude"), 0o755);
mkdirSync(join(tmp, "projects"));

function project(name, state) {
  const p = join(tmp, name);
  mkdirSync(p);
  copyFileSync(`${FIX}/audit-config.json`, join(p, "ops.config.json"));
  copyFileSync(`${FIX}/${state}`, join(p, "ops-state.json"));
  return join(p, "ops.config.json");
}

function cli(config, args = [], env = {}) {
  const r = spawnSync("node", [`${dir}/tools/audit_cli.mjs`, config, ...args], {
    encoding: "utf8", timeout: 120000,
    env: { ...process.env, PATH: `${bin}:${process.env.PATH}`, SESSION_OPS_PROJECTS: join(tmp, "projects"), SESSION_OPS_AUDIT_FAULT: "", ...env },
  });
  let json = null;
  try { json = JSON.parse(r.stdout); } catch {}
  return { code: r.status, json, stderr: r.stderr };
}
const keys = (vs) => (vs ?? []).map((v) => `${v.rule}:${v.ref}`);

try {
  const clean = project("clean", "audit-state.json");
  const r = cli(clean);
  expect("clean: exits 0", r.code, 0);
  expect("clean: prints the report shape", Object.keys(r.json ?? {}).slice(0, 4), ["contract", "sim", "world", "at"]);
  expect("clean: no contract issue", keys(r.json?.contract), []);
  expect("clean: no sim issue over 90 simulated seconds", keys(r.json?.sim), []);
  expect("clean: world defaults to the config's", r.json?.world, "bar");

  for (const w of ["hotel", "lab", "zoo", "critters"]) {
    const o = cli(clean, ["--seconds", "60", "--world", w]);
    expect(`clean: --world ${w} audits clean`, [o.json?.world, keys(o.json?.contract), keys(o.json?.sim)], [w, [], []]);
  }

  const broken = cli(project("broken", "audit-state-broken.json"), ["--seconds", "20"]);
  expect("broken state: a contract issue for the non-canonical stage", keys(broken.json?.contract), ["stage:C1"]);
  expect("broken state: the sim still audits clean", keys(broken.json?.sim), []);

  const fault = cli(clean, ["--seconds", "40"], { SESSION_OPS_AUDIT_FAULT: "C2" });
  expect("forced fault: the vanished item is a sim ghost", keys(fault.json?.sim), ["ghost:C2"]);
  expect("forced fault: the contract stays clean", keys(fault.json?.contract), []);

  const short = cli(clean, ["--seconds", "5"], { SESSION_OPS_AUDIT_FAULT: "C2" });
  expect("forced fault: grace hides an issue younger than its grace period", keys(short.json?.sim), []);

  const bad = cli(clean, ["--world", "nowhere"]);
  expect("unknown world: exits 2 with a message", [bad.code, /unknown world/.test(bad.stderr)], [2, true]);
  const none = spawnSync("node", [`${dir}/tools/audit_cli.mjs`], { encoding: "utf8" });
  expect("no config: exits 2 with usage", [none.status, /usage:/.test(none.stderr)], [2, true]);
} finally {
  rmSync(tmp, { recursive: true, force: true });
}

console.log(`\n${pass} passed, ${fail} failed`);
process.exit(fail ? 1 : 0);
