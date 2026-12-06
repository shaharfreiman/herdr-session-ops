const dir = process.argv[2];
const { WorldEngine, TICK_MS } = await import(`${dir}/sim/stage/engine.js`);
const { sync } = await import(`${dir}/sim/sync.js`);
const { audit, GRACE_MS } = await import(`${dir}/sim/audit.js`);
const themes = await import(`${dir}/sim/themes.js`);
await import(`${dir}/sim/themes/all.js`);

let pass = 0, fail = 0;
const out = [];
const expect = (name, label, got, want) => {
  const ok = JSON.stringify(got) === JSON.stringify(want);
  ok ? pass++ : fail++;
  out.push(`${ok ? "PASS" : "FAIL"}  ${name} :: ${label}${ok ? "" : ` (got ${JSON.stringify(got)}, want ${JSON.stringify(want)})`}`);
};

const item = (id, kind, stage, extra = {}) => ({ id, kind, title: "t", stage, ...extra });
const sub = (id, labels, extra = {}) => ({ id, labels, description: `${labels.join(", ")}: fix`, implements: true, since: 0, finished: false, cancelled: false, ...extra });
const base = () => ({
  at: 1000,
  config: {
    name: "t",
    kinds: { rc: { label: "Root cause", short: "", look: "a", stages: { accepted: "accepted" } }, comment: { label: "Comment", short: "#", look: "b" } },
    batches: { label: "Batch" },
    sources: [{ name: "prod watcher", brings: "rc", stale_min: 30 }, { name: "pr watcher", brings: "comment", stale_min: 30 }],
    world: { default: "bar" },
  },
  config_dir: "/x",
  state: {
    working_on: [], waiting_on_user: [],
    items: [item("RC1", "rc", "new"), item("RC3", "rc", "accepted"), item("C1", "comment", "new"), item("C2", "comment", "new")],
    batches: [{ id: "1", items: [], state: "shipped", pr: 1 }],
    sources: [{ name: "prod watcher", last_report: null, ok: true }, { name: "pr watcher", last_report: null, ok: true }],
  },
  state_ok: true, state_error: null, warnings: [],
  session: { id: "s", alive: true, asking: false, asked_at: null, snippet: "", last_activity: 1000, recent: [] },
  subagents: [], worktrees: [],
  prs: { "1": { state: "MERGED", mergeable: "UNKNOWN", checks: { passed: 1, failed: 0, running: 0 }, conflicts: false, url: "" } }, prs_ok: true,
});
const itemOf = (d, id) => d.state.items.find((x) => x.id === id);
const batch = (d, id) => d.state.batches.find((b) => b.id === id);
const fmt = (v) => `${v.rule} · ${v.ref}: ${v.text}`;

function run(W, d0, now) {
  const eng = new WorldEngine(W, now);
  const memo = new Map(), seen = new Set();
  let d = d0;
  sync(eng, d);
  const tick = (n) => {
    for (let i = 0; i < n; i++) {
      if (i % 4 === 3) { d = { ...d, at: d.at + 5 }; sync(eng, d); }
      now += TICK_MS;
      eng.tick(now);
      for (const v of audit(eng, d, now, memo)) seen.add(fmt(v));
    }
  };
  const push = (mut, n = 90) => {
    d = structuredClone(d);
    d.at += 20;
    for (const s of d.state.sources ?? []) s.last_report = new Date(d.at * 1000).toISOString();
    mut?.(d);
    sync(eng, d);
    tick(n);
  };
  return { eng, seen, tick, push, snap: () => d, now: () => now };
}

const settle = (eng, d, now, n = 200) => {
  sync(eng, d);
  for (let i = 0; i < n; i++) { now += TICK_MS; eng.tick(now); }
  return now;
};

for (const th of themes.THEMES.filter((t) => t.world)) {
  themes.setTheme(th.id);
  const W = th.world, n = th.id, k = W.scale ?? 1;

  const r = run(W, base(), 5e6);
  r.tick(90);
  r.push((d) => { d.state.waiting_on_user = [{ about: "C1", question: "q" }]; itemOf(d, "C1").stage = "waiting_on_user"; d.session.asking = true; });
  r.push((d) => { d.state.waiting_on_user = []; d.state.working_on = [{ about: "C1", what: "fix" }]; itemOf(d, "C1").stage = "delegated"; d.session.asking = false; d.subagents.push(sub("f1", ["C1"])); });
  r.push((d) => { d.subagents[0].finished = true; itemOf(d, "C1").stage = "done_local"; d.state.working_on = []; }, 140);
  r.push((d) => { itemOf(d, "C1").stage = "ready"; itemOf(d, "C1").batch = "2"; d.state.batches.push({ id: "2", items: ["C1"], state: "pushed" }); });
  r.push((d) => { itemOf(d, "C1").stage = "shipping"; batch(d, "2").pr = 2; d.prs["2"] = { state: "OPEN", mergeable: "BLOCKED", checks: { passed: 1, failed: 0, running: 0 }, conflicts: false, url: "" }; });
  r.push((d) => { itemOf(d, "C1").stage = "shipped"; batch(d, "2").state = "shipped"; d.prs["2"].state = "MERGED"; }, 120);
  r.push((d) => { d.state.items.push(item("RC9", "rc", "new", { source: "prod watcher" })); }, 200);
  r.push((d) => { itemOf(d, "RC9").stage = "waiting_on_user"; d.state.waiting_on_user = [{ about: "RC9", question: "q" }]; }, 120);
  r.push((d) => { d.state.working_on = [{ about: "docs", what: "write the guide" }]; d.subagents.push(sub("f2", ["DOCS"])); }, 120);
  r.push((d) => { d.subagents[1].finished = true; d.state.working_on = []; }, 120);
  r.push((d) => { itemOf(d, "C2").stage = "rejected"; }, 160);
  r.push((d) => { itemOf(d, "RC1").stage = "accepted"; }, 160);
  r.push((d) => { d.state.items.push(item("C9", "comment", "new", { source: "pr watcher" })); }, 300);
  expect(n, "a clean lifecycle raises no sim issue", [...r.seen].slice(0, 6), []);

  if (W.fixing === "clinic") {
    const d2 = base();
    d2.state.items = ["P1", "P2", "P3"].map((id) => item(id, "comment", "delegated"));
    d2.state.working_on = ["P1", "P2", "P3"].map((about) => ({ about, what: "fix" }));
    d2.subagents = [sub("fa", ["P1", "P2"])];
    const c = run(W, d2, 5e6);
    c.tick(120);
    c.push((d) => { d.subagents.push(sub("fb", ["P3"])); }, 160);
    c.push((d) => { d.subagents.forEach((f) => { f.finished = true; }); d.state.items.forEach((x) => { x.stage = "done_local"; }); d.state.working_on = []; }, 200);
    expect(n, "two cooks in the clinic raise no sim issue", [...c.seen].slice(0, 6), []);
  }

  const ok = base();
  let now = 5e6;
  const eng = new WorldEngine(W, now);
  now = settle(eng, ok, now);
  expect(n, "a settled clean world audits clean", audit(eng, ok).map(fmt), []);
  const rules = (vs, ref) => [...new Set(vs.filter((v) => !ref || v.ref === ref).map((v) => v.rule))].sort();

  {
    const it = eng.world.items.get("C1");
    const was = it.stage;
    it.stage = "served";
    expect(n, "place: an item shown at the wrong stage", rules(audit(eng, ok), "C1"), ["place"]);
    const memo = new Map();
    const early = audit(eng, ok, now, memo).length, late = audit(eng, ok, now + GRACE_MS.place, memo).map((v) => v.rule);
    expect(n, "place waits out its grace period", [early, late.includes("place")], [0, true]);
    it.stage = was;
  }
  {
    const a = eng.ents.get("C1"), b = eng.ents.get("C2");
    const was = { x: b.x, y: b.y };
    Object.assign(b, { x: a.x + 0.5 * k, y: a.y });
    const got = audit(eng, ok).filter((v) => v.rule === "stack").map((v) => v.ref);
    expect(n, "stack: two settled characters on one spot", got.includes("C1+C2"), true);
    b.path = [{ x: 0, y: 0 }];
    expect(n, "stack: a walker mid-path is ignored", audit(eng, ok).some((v) => v.rule === "stack" && v.ref === "C1+C2"), false);
    Object.assign(b, was, { path: [] });
  }
  {
    const e = eng.ents.get("C1"), nav = W.nav;
    const was = { x: e.x, y: e.y };
    let wall = null;
    for (let y = 0; y < W.H && !wall; y += 2) for (let x = 0; x < W.W && !wall; x += 2) if (!nav.walkableFoot(x + nav.foot.x, y + nav.foot.y)) wall = { x, y };
    Object.assign(e, wall);
    expect(n, "wall: a settled character inside a wall", rules(audit(eng, ok), "C1").includes("wall"), true);
    Object.assign(e, was);
  }
  {
    const e = eng.ents.get("C1");
    e.path = [{ x: e.x + 4, y: e.y }];
    const memo = new Map();
    const early = audit(eng, ok, now, memo).some((v) => v.rule === "stuck"), late = audit(eng, ok, now + GRACE_MS.stuck, memo).some((v) => v.rule === "stuck" && v.ref === "C1");
    expect(n, "stuck: a target unreached past a minute", [early, late], [false, true]);
    e.path = [];
  }
  {
    const extra = structuredClone(ok);
    extra.state.items.push(item("C77", "comment", "new"));
    expect(n, "ghost: a ledger item with nobody in the world", rules(audit(eng, extra), "C77"), ["ghost"]);
    const fewer = structuredClone(ok);
    fewer.state.items = fewer.state.items.filter((x) => x.id !== "C2");
    expect(n, "ghost: a world person missing from the ledger", rules(audit(eng, fewer), "C2"), ["ghost"]);
    eng.world.items.set("T:LOST", { id: "T:LOST", label: "LOST", kind: "task", title: "x", stage: "talk", target: "talk" });
    expect(n, "ghost: a topic person with no work behind it", rules(audit(eng, ok), "T:LOST"), ["ghost"]);
    eng.world.items.delete("T:LOST");
  }
  {
    const d = structuredClone(ok);
    d.subagents = [sub("fz", ["ORPHAN"])];
    const e2 = new WorldEngine(W, now);
    now = settle(e2, d, now);
    expect(n, "fixer: a topic cook with its person audits clean", audit(e2, d).map(fmt), []);
    e2.world.items.delete("T:ORPHAN");
    expect(n, "fixer: a running cook with no item and no topic person", rules(audit(e2, d), "fz"), ["fixer"]);
    const lone = structuredClone(ok);
    lone.subagents = [sub("fy", ["C1"])];
    expect(n, "fixer: a running subagent with no cook", rules(audit(eng, lone), "fy"), ["fixer"]);
    const it = eng.world.items.get("C2");
    it.stage = "fixing";
    expect(n, "fixer: a fixing item with no cook", rules(audit(eng, ok), "C2").includes("fixer"), true);
    it.stage = "line";
  }
  expect(n, "an unreadable state audits to nothing", audit(eng, { ...ok, state: null, state_ok: false }), []);
}

for (const th of themes.THEMES.filter((t) => t.world)) {
  themes.setTheme(th.id);
  const W = th.world;
  const ids = (p, n) => [...Array(n).keys()].map((i) => `${p}${i}`);
  const L = ids("L", W.spots.hang.length * 2), A = ids("A", W.spots.seats.length), F = ids("F", 4), R = ids("R", W.spots.ready.length * 2), S = ids("S", 6), X = ids("X", 8);
  const d = base();
  d.state.items = [...L.map((i) => item(i, "comment", "new")), ...A.map((i) => item(i, "comment", "waiting_on_user")), ...F.map((i) => item(i, "comment", "delegated")),
    ...R.map((i) => item(i, "comment", "ready", { batch: "7" })), ...S.map((i) => item(i, "comment", "done_local")), ...X.map((i) => item(i, "rc", "accepted"))];
  d.state.waiting_on_user = A.map((about) => ({ about, question: "q" }));
  d.state.batches = [{ id: "7", items: R, state: "collecting" }];
  d.subagents = [sub("fc", F.slice(0, 2)), sub("ft", ["TOPIC"])];
  const r = run(W, d, 5e6);
  r.tick(400);
  expect(th.id, "a crowd past every spot count raises no sim issue", [...r.seen].slice(0, 6), []);
}

const PART_SETS = {
  none: { carrier: false, scout: false, courier: false, residents: false },
  "batches only": { carrier: true, scout: false, courier: false, residents: false },
  "sources only": { carrier: false, scout: true, courier: true, residents: false },
};
for (const th of themes.THEMES.filter((t) => t.world)) {
  themes.setTheme(th.id);
  for (const [setName, set] of Object.entries(PART_SETS)) {
    const d = base();
    if (!set.carrier) { delete d.config.batches; delete d.state.batches; }
    if (!set.scout) { delete d.config.sources; delete d.state.sources; }
    if (!set.residents) delete d.config.kinds.rc.stages;
    d.state.items = [item("RC1", "rc", "new"), item("C1", "comment", "new"), item("RC2", "rc", "waiting_on_user"), item("C3", "comment", "done_local")];
    d.state.waiting_on_user = [{ about: "RC2", question: "q" }];
    if (set.carrier) { d.state.items.push(item("C4", "comment", "ready", { batch: "5" })); d.state.batches = [{ id: "5", items: ["C4"], state: "pushed" }]; }
    const r = run(th.world, d, 5e6);
    r.tick(90);
    r.push((d) => { d.state.items.push(item("RC9", "rc", "new", { source: "prod watcher" }), item("C9", "comment", "new", { source: "pr watcher" })); }, 300);
    r.push((d) => { itemOf(d, "RC1").stage = "accepted"; }, 200);
    expect(th.id, `${setName}: a clean run raises no sim issue`, [...r.seen].slice(0, 6), []);
  }
}

console.log(out.join("\n"));
console.log(`\n${pass} passed, ${fail} failed`);
process.exitCode = fail ? 1 : 0;
