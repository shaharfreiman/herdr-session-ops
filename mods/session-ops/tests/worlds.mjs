const dir = process.argv[2];
const { WorldEngine, TICK_MS } = await import(`${dir}/sim/stage/engine.js`);
const { sync } = await import(`${dir}/sim/sync.js`);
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

for (const th of themes.THEMES.filter((t) => t.world)) {
  themes.setTheme(th.id);
  const W = th.world;
  const nav = W.nav;
  let now = 5e6;
  const eng = new WorldEngine(W, now);
  let d = base();
  const prev = new Map(), bad = new Set(), seen = new Map();
  const tick = (n) => {
    for (let i = 0; i < n; i++) {
      now += TICK_MS;
      eng.tick(now);
      for (const it of eng.world.items.values()) { if (!seen.has(it.id)) seen.set(it.id, new Set()); seen.get(it.id).add(it.stage); }
      for (const e of eng.ents.values()) {
        const p = prev.get(e.id); prev.set(e.id, { x: e.x, y: e.y, gen: e.gen });
        if (!p || p.gen !== e.gen || e.zone === "free" || e.role === "vehicle" || e.role === "portal") continue;
        for (let k = 0; k <= 10; k++) {
          const x = p.x + ((e.x - p.x) * k) / 10, y = p.y + ((e.y - p.y) * k) / 10;
          if (!nav.walkableFoot(x + nav.foot.x, y + nav.foot.y)) { bad.add(`${e.id}@${x.toFixed(0)},${y.toFixed(0)}`); break; }
        }
      }
    }
  };
  const shared = new Set();
  const push = (mut, n = 90) => {
    d = structuredClone(d);
    d.at += 20;
    for (const s of d.state.sources) s.last_report = new Date(d.at * 1000).toISOString();
    mut?.(d);
    sync(eng, d);
    tick(n);
    const spotsUsed = new Map();
    for (const it of eng.world.items.values()) {
      const e = eng.ents.get(it.id);
      if (!e || e.moving || e.path.length || e.role === "staff" || e.zone === "free") continue;
      const key = `${Math.round(e.x)},${Math.round(e.y)}`;
      if (spotsUsed.has(key)) shared.add(`${spotsUsed.get(key)}+${it.id}@${key}`);
      spotsUsed.set(key, it.id);
    }
  };
  const at = (id) => { const e = eng.ents.get(id); return e ? { x: Math.round(e.x), y: Math.round(e.y), stage: eng.world.items.get(id)?.stage } : null; };
  const inRect = (id, [x0, y0, x1, y1]) => { const p = at(id); return Boolean(p && p.x >= x0 && p.x <= x1 && p.y >= y0 && p.y <= y1); };
  const Z = W.zones;
  const n = th.id;
  push();
  expect(n, "new comment roams its intake area", inRect("C1", Z.line), true);
  expect(n, "accepted RC lives as a resident", Z.residents ? Boolean(eng.ents.get("res-RC3")) : true, true);
  push((d) => { d.state.waiting_on_user = [{ about: "C1", question: "q" }]; itemOf(d, "C1").stage = "waiting_on_user"; d.session.asking = true; });
  expect(n, "C1 waits on you at the orchestrator", inRect("C1", Z.ask), true);
  expect(n, "orchestrator rings", eng.ents.get("bartender")?.ring, true);
  push((d) => { d.state.waiting_on_user = []; d.state.working_on = [{ about: "C1", what: "fix" }]; itemOf(d, "C1").stage = "delegated"; d.session.asking = false; d.subagents.push({ id: "f1", labels: ["C1"], description: "C1: fix", implements: true, since: 0, finished: false, cancelled: false }); });
  expect(n, "C1 with a fixer", inRect("C1", Z.fix), true);
  push((d) => { d.subagents[0].finished = true; itemOf(d, "C1").stage = "done_local"; d.state.working_on = []; }, 140);
  expect(n, "C1 done locally -> served area", inRect("C1", Z.served), true);
  push((d) => { itemOf(d, "C1").stage = "ready"; itemOf(d, "C1").batch = "2"; d.state.batches.push({ id: "2", items: ["C1"], state: "pushed" }); });
  expect(n, "C1 pushed -> ready area", inRect("C1", Z.ready), true);
  push((d) => { itemOf(d, "C1").stage = "shipping"; batch(d, "2").pr = 2; d.prs["2"] = { state: "OPEN", mergeable: "BLOCKED", checks: { passed: 1, failed: 0, running: 0 }, conflicts: false, url: "" }; });
  expect(n, "C1 boards the carrier", eng.world.items.get("C1")?.stage, "on_bus");
  push((d) => { itemOf(d, "C1").stage = "shipped"; batch(d, "2").state = "shipped"; d.prs["2"].state = "MERGED"; }, 120);
  expect(n, "carrier gone after merge", eng.world.bus, null);
  push((d) => { d.state.items.push(item("RC9", "rc", "new", { source: "prod watcher" })); }, 200);
  expect(n, "RC9 was recruited from outside", seen.get("RC9")?.has("passing"), true);
  push((d) => { itemOf(d, "RC9").stage = "waiting_on_user"; d.state.waiting_on_user = [{ about: "RC9", question: "q" }]; }, 120);
  expect(n, "new RC recruited and asks", inRect("RC9", Z.ask), true);
  push((d) => { itemOf(d, "C2").stage = "rejected"; }, 160);
  expect(n, "C2 pushed back and gone", eng.world.items.get("C2")?.stage, "gone");
  push((d) => { itemOf(d, "RC1").stage = "accepted"; }, 160);
  expect(n, "RC1 accepted -> resident/gone", Z.residents ? Boolean(eng.ents.get("res-RC1")) : eng.world.items.get("RC1")?.stage === "gone", true);
  expect(n, "no one walked through walls", [...bad].slice(0, 5), []);
  expect(n, "no two characters share a spot", [...shared].slice(0, 5), []);
  if (W.fixing === "clinic") {
    const e2 = new WorldEngine(W, now);
    let d2 = base();
    d2.state.items = ["P1", "P2", "P3"].map((id) => item(id, "comment", "delegated"));
    d2.state.working_on = ["P1", "P2", "P3"].map((about) => ({ about, what: "fix" }));
    const sub = (id, labels) => ({ id, labels, description: `${labels.join(", ")}: fix`, implements: true, since: 0, finished: false, cancelled: false });
    d2.subagents = [sub("fa", ["P1", "P2"])];
    sync(e2, d2);
    for (let i = 0; i < 120; i++) { now += TICK_MS; e2.tick(now); }
    d2 = structuredClone(d2); d2.at += 20; d2.subagents.push(sub("fb", ["P3"]));
    sync(e2, d2);
    for (let i = 0; i < 160; i++) { now += TICK_MS; e2.tick(now); }
    const spots = ["P1", "P2", "P3"].map((id) => { const e = e2.ents.get(id); return e ? `${Math.round(e.x)},${Math.round(e.y)}` : "missing"; });
    expect(n, "patients of two fixers never share a bed", new Set(spots).size, 3);
  }
  {
    const e4 = new WorldEngine(W, now), seatN = W.spots.seats.length;
    const d4 = base();
    const lineIds = [...Array(seatN + 3).keys()].map((i) => `L${i}`);
    d4.state.items = [...lineIds.map((id) => item(id, "comment", "new")), item("A1", "comment", "waiting_on_user"), item("T1", "comment", "in_progress")];
    d4.state.waiting_on_user = [{ about: "A1", question: "q" }];
    d4.state.working_on = [{ about: "T1", what: "x" }];
    sync(e4, d4);
    for (let i = 0; i < 200; i++) { now += TICK_MS; e4.tick(now); }
    const seatsOfCounter = ["A1", "T1"].map((id) => e4.seats.get(id));
    const pts = ["A1", "T1"].map((id) => { const e = e4.ents.get(id); return e ? `${Math.round(e.x)},${Math.round(e.y)}` : "missing"; });
    expect(n, "a long line never takes the seats of those at the counter", [new Set(seatsOfCounter).size, new Set(pts).size, [...e4.seats.keys()].filter((id) => id.startsWith("L"))], [2, 2, []]);
  }
  const crowd = new WorldEngine(W, 1), hangN = W.spots.hang.length, ids = [...Array(hangN + 2).keys()].map((i) => `r${i}`);
  const placed = crowd.pool("hang", W.spots.hang, ids, 1);
  expect(n, "more items than pool spots never stand on each other", new Set([...placed.values()].map((p) => `${p.x},${p.y}`)).size, ids.length);
  {
    const e3 = new WorldEngine(W, now), readyN = W.spots.ready.length;
    const d3 = base();
    const riderIds = [...Array(readyN * 3).keys()].map((i) => `R${i}`);
    d3.state.items = riderIds.map((id) => item(id, "comment", "ready", { batch: "7" }));
    d3.state.batches = [{ id: "7", items: riderIds, state: "collecting" }];
    sync(e3, d3);
    for (let i = 0; i < 200; i++) { now += TICK_MS; e3.tick(now); }
    const riders = riderIds.map((id) => e3.ents.get(id)).filter(Boolean);
    expect(n, "more riders than stop spots never stand on each other", new Set(riders.map((e) => `${Math.round(e.x)},${Math.round(e.y)}`)).size, readyN * 3);
    expect(n, "more riders than stop spots never stand in a wall", riders.filter((e) => !nav.walkableFoot(e.x + nav.foot.x, e.y + nav.foot.y)).length, 0);
  }
  if (W.fixing === "clinic") {
    const e7 = new WorldEngine(W, now), d7 = base(), cooks = (W.spots.clinic.visitors ?? W.spots.seats).length * 3;
    const topics = [...Array(cooks).keys()].map((i) => `TK${i}`);
    d7.subagents = topics.map((t) => ({ id: `f${t}`, labels: [t], description: `${t}: fix`, implements: true, since: 0, finished: false, cancelled: false }));
    sync(e7, d7);
    for (let i = 0; i < 400; i++) { now += TICK_MS; e7.tick(now); }
    const visitors = [...e7.world.items.values()].filter((it) => it.kind === "task").map((it) => e7.ents.get(it.id)).filter(Boolean);
    expect(n, "more cooks than visitor spots never stack", [visitors.length, new Set(visitors.map((e) => `${Math.round(e.x)},${Math.round(e.y)}`)).size], [cooks, cooks]);
    expect(n, "more cooks than visitor spots never stand in a wall", visitors.filter((e) => !nav.walkableFoot(e.x + nav.foot.x, e.y + nav.foot.y)).length, 0);
  }
  for (const [label, stage] of [["asking", "waiting_on_user"], ["working", "in_progress"], ["fixing", "delegated"]]) {
    const e6 = new WorldEngine(W, now), d6 = base(), many = (W.spots.seats.length + (W.spots.clinic?.patients?.length ?? 0)) * 2;
    const ids = [...Array(many).keys()].map((i) => `M${i}`);
    d6.state.items = ids.map((id) => item(id, "comment", stage));
    if (stage === "waiting_on_user") d6.state.waiting_on_user = ids.map((about) => ({ about, question: "q" }));
    if (stage === "in_progress") d6.state.working_on = ids.map((about) => ({ about, what: "x" }));
    if (stage === "delegated") {
      d6.state.working_on = ids.map((about) => ({ about, what: "fix" }));
      d6.subagents = [{ id: "big", labels: ids, description: `${ids.join(", ")}: fix`, implements: true, since: 0, finished: false, cancelled: false }];
    }
    sync(e6, d6);
    for (let i = 0; i < 400; i++) { now += TICK_MS; e6.tick(now); }
    const ents = ids.map((id) => e6.ents.get(id)).filter(Boolean);
    expect(n, `more ${label} than places never stand on each other`, [ents.length, new Set(ents.map((e) => `${Math.round(e.x)},${Math.round(e.y)}`)).size], [ids.length, ids.length]);
    expect(n, `more ${label} than places never stand in a wall`, ents.filter((e) => !nav.walkableFoot(e.x + nav.foot.x, e.y + nav.foot.y)).length, 0);
  }
  for (const [name, pool, make] of [
    ["hang", W.spots.hang, (id) => item(id, "comment", "new")],
    ["ready", W.spots.ready, (id) => item(id, "comment", "ready", { batch: "7" })],
    ["served", W.spots.served ?? W.spots.hang, (id) => item(id, "comment", "replied")],
  ]) {
    const e5 = new WorldEngine(W, now), d5 = base();
    const ids = [...Array(pool.length * 3).keys()].map((i) => `O${i}`);
    d5.state.items = ids.map(make);
    d5.state.batches = [{ id: "7", items: name === "ready" ? ids : [], state: "collecting" }];
    sync(e5, d5);
    for (let i = 0; i < 200; i++) { now += TICK_MS; e5.tick(now); }
    const stuck = ids.map((id) => e5.ents.get(id)).filter((e) => e && e.stage !== "gone" && !nav.walkableFoot(e.x + nav.foot.x, e.y + nav.foot.y));
    expect(n, `overflow in ${name} never stands in a wall`, stuck.length, 0);
  }
  if (W.zones.residents) {
    const e4 = new WorldEngine(W, now);
    const d4 = base();
    const extra = W.spots.residents.length + 1;
    d4.state.items = [...Array(extra).keys()].map((i) => item(`RC${i + 20}`, "rc", "accepted"));
    sync(e4, d4);
    for (let i = 0; i < 150; i++) { now += TICK_MS; e4.tick(now); }
    const res = [...e4.ents.values()].filter((e) => e.role === "resident");
    const RZ = W.zones.residents, m = 12 * (W.scale ?? 1);
    expect(n, "every accepted item lives in the residents area, even past its spot count", res.filter((e) => e.x >= RZ[0] - m && e.x <= RZ[2] + m && e.y >= RZ[1] - m && e.y <= RZ[3] + m).length, extra);
  }
  const fresh = new WorldEngine(W, 1), seatN = W.spots.seats.length;
  expect(n, "every seat is used before any is shared", new Set([...Array(seatN).keys()].map((i) => fresh.seatOf(`s${i}`, seatN))).size, seatN);
  const Sc = W.spots.scout, I = W.spots.intake;
  const crosses = (a, b) => {
    let prev = a;
    for (const q of nav.findPath(a, b)) {
      for (let k = 0; k <= 16; k++) if (!nav.walkableFoot(prev.x + ((q.x - prev.x) * k) / 16 + nav.foot.x, prev.y + ((q.y - prev.y) * k) / 16 + nav.foot.y)) return true;
      prev = q;
    }
    return false;
  };
  const route = [Sc.home, Sc.nap, I.scoutMeet, I.entrance, W.spots.pushback.door, ...(Sc.patrol ?? [])].filter(Boolean);
  const crossing = route.flatMap((a, i) => route.slice(i + 1).filter((b) => crosses(a, b)).map((b) => `${Math.round(a.x)},${Math.round(a.y)}->${Math.round(b.x)},${Math.round(b.y)}`));
  expect(n, "the scout walks between all its spots without crossing a wall", crossing.slice(0, 6), []);
}

const PART_FEATURE = { carrier: "carrier", scout: "scout", courier: "courier", resident: "residents" };
const SETS = {
  all: { carrier: true, scout: true, courier: true, residents: true },
  none: { carrier: false, scout: false, courier: false, residents: false },
  "batches only": { carrier: true, scout: false, courier: false, residents: false },
  "sources only": { carrier: false, scout: true, courier: true, residents: false },
};
const snapFor = (set) => {
  const d = base();
  if (!set.carrier) { delete d.config.batches; delete d.state.batches; }
  if (!set.scout) { delete d.config.sources; delete d.state.sources; }
  if (!set.residents) delete d.config.kinds.rc.stages;
  d.state.items = [item("RC1", "rc", "new"), item("C1", "comment", "new"), item("RC2", "rc", "waiting_on_user"), item("C3", "comment", "done_local")];
  d.state.waiting_on_user = [{ about: "RC2", question: "q" }];
  if (set.carrier) { d.state.items.push(item("C4", "comment", "ready", { batch: "5" })); d.state.batches = [{ id: "5", items: ["C4"], state: "pushed" }]; }
  if (set.residents) d.state.items.push(item("RC3", "rc", "accepted"));
  return d;
};

for (const th of themes.THEMES.filter((t) => t.world)) {
  themes.setTheme(th.id);
  const W = th.world, nav = W.nav, n = th.id;
  const tour = th.tour ?? [];
  for (const f of ["carrier", "scout", "courier", ...(W.zones.residents ? ["residents"] : [])]) expect(n, `tour has a step that needs ${f}`, tour.some((s) => s.needs === f), true);
  for (const [setName, set] of Object.entries(SETS)) {
    let now = 5e6;
    const eng = new WorldEngine(W, now);
    const prev = new Map(), bad = new Set(), offParts = new Set(), seenParts = new Set();
    let taxiOut = false;
    const tick = (k) => {
      for (let i = 0; i < k; i++) {
        now += TICK_MS;
        eng.tick(now);
        if (eng.world.taxi === "out") taxiOut = true;
        for (const e of eng.ents.values()) {
          if (e.part) seenParts.add(e.part);
          if (e.part && !eng.features?.[PART_FEATURE[e.part]]) offParts.add(e.id);
          const p = prev.get(e.id); prev.set(e.id, { x: e.x, y: e.y, gen: e.gen });
          if (!p || p.gen !== e.gen || e.zone === "free" || e.role === "vehicle" || e.role === "portal") continue;
          for (let s = 0; s <= 10; s++) {
            const x = p.x + ((e.x - p.x) * s) / 10, y = p.y + ((e.y - p.y) * s) / 10;
            if (!nav.walkableFoot(x + nav.foot.x, y + nav.foot.y)) { bad.add(`${e.id}@${x.toFixed(0)},${y.toFixed(0)}`); break; }
          }
        }
      }
    };
    let d = snapFor(set);
    sync(eng, d);
    tick(90);
    const label = (s) => `${setName}: ${s}`;
    expect(n, label("features follow the config"), eng.features, set);
    d = structuredClone(d);
    d.at += 20;
    for (const s of d.state.sources ?? []) s.last_report = new Date(d.at * 1000).toISOString();
    d.state.items.push(item("RC9", "rc", "new", { source: "prod watcher" }), item("C9", "comment", "new", { source: "pr watcher" }));
    sync(eng, d);
    tick(300);
    expect(n, label("no entity of a part that is off"), [...offParts].slice(0, 5), []);
    for (const part of ["carrier", "scout", "courier"]) if (set[part]) expect(n, label(`${part} is drawn`), seenParts.has(part), true);
    if (set.residents && W.zones.residents) expect(n, label("residents are drawn"), seenParts.has("resident"), true);
    expect(n, label("sourced items still come in"), ["RC9", "C9"].map((id) => eng.world.items.get(id)?.stage), ["line", "line"]);
    expect(n, label("tour drops steps for parts that are off"), themes.tourSteps(th, eng.features).length, tour.filter((s) => !s.needs || set[s.needs]).length);
    expect(n, label("a project flow adds one first step"), themes.tourSteps(th, eng.features, { guide: { flow: "f" } }).length, tour.filter((s) => !s.needs || set[s.needs]).length + 1);
    taxiOut = false;
    d = structuredClone(d);
    d.at += 20;
    itemOf(d, "RC1").stage = "accepted";
    sync(eng, d);
    const said = [...eng.log];
    tick(200);
    if (!set.courier) {
      expect(n, label("accepted item does not call the courier"), taxiOut, false);
      expect(n, label("accepted narration does not name the courier"), said.some((l) => l.toLowerCase().includes(th.nouns.taxi)), false);
      expect(n, label("accepted item still leaves"), ["gone", undefined].includes(eng.world.items.get("RC1")?.stage), true);
    }
    expect(n, label("no one walked through walls"), [...bad].slice(0, 5), []);
  }
}

for (const th of themes.THEMES.filter((t) => t.world?.spots.scout?.patrol)) {
  themes.setTheme(th.id);
  const W = th.world, nav = W.nav, n = th.id;
  const bad = new Set();
  for (const target of W.spots.scout.patrol) {
    let now = 5e6;
    const eng = new WorldEngine(W, now);
    sync(eng, base());
    const p = eng.ents.get("promoter") ?? (eng.tick(now), eng.ents.get("promoter"));
    let prev = { x: p.x, y: p.y };
    for (let i = 0; i < 120; i++) {
      eng.world.promoter = "work";
      p.patrolTo = target;
      now += TICK_MS;
      eng.tick(now);
      for (let s = 0; s <= 10; s++) {
        const x = prev.x + ((p.x - prev.x) * s) / 10, y = prev.y + ((p.y - prev.y) * s) / 10;
        if (!nav.walkableFoot(x + nav.foot.x, y + nav.foot.y)) { bad.add(`${Math.round(target.x)},${Math.round(target.y)}@${x.toFixed(0)},${y.toFixed(0)}`); break; }
      }
      prev = { x: p.x, y: p.y };
    }
  }
  expect(n, "scout's work patrol stays off walls", [...bad].slice(0, 5), []);
}

{
  const th = themes.THEMES.find((t) => t.world?.zones.residents);
  themes.setTheme(th.id);
  const eng = new WorldEngine(th.world, 5e6);
  const d = base();
  d.state.items = [item("Q3", "rc", "accepted"), item("RC5", "comment", "accepted")];
  sync(eng, d);
  eng.tick(5e6 + TICK_MS);
  const res = (id) => { const e = eng.ents.get(`res-${id}`); return e && { kind: e.kind, look: e.sprite.split("_")[0] }; };
  expect(th.id, "look a resident draws as rc whatever its id", res("Q3"), { kind: "rc", look: "rc" });
  expect(th.id, "look b resident draws as a comment whatever its id", res("RC5"), { kind: "comment", look: "cmt" });
}
const shipCfg = { name: "t", kinds: { bug: { label: "Bug", short: "BUG-", look: "a" }, task: { label: "Task", short: "T", look: "b" } }, batches: { label: "Release" }, world: { default: "bar" } };
const shipSnap = (at, stage, state) => ({
  at, config: shipCfg, config_dir: "/x", state_ok: true, state_error: null, warnings: [], subagents: [], worktrees: [], prs: {}, prs_ok: true,
  session: { id: "s", alive: true, asking: false, asked_at: null, snippet: "", last_activity: at, recent: [] },
  state: { working_on: [], waiting_on_user: [], items: [item("T1", "task", stage), item("BUG-7", "bug", stage), item("T2", "task", "new")], batches: [{ id: "3", items: ["T1", "BUG-7"], state }] },
});
const SHIP_PLANS = {
  "boarding finished": [["done_local", "collecting", 6], ["ready", "ready", 8], ["shipping", "shipping", 8]],
  "shipped while still boarding": [["done_local", "collecting", 6], ["ready", "ready", 8], ["shipping", "shipping", 1]],
  "ready jumps to shipped": [["done_local", "collecting", 6], ["ready", "ready", 8]],
};
for (const th of themes.THEMES.filter((t) => t.world?.spots.carrier)) {
  themes.setTheme(th.id);
  const W = th.world, S = W.spots, n = th.id;
  const spots = [...S.ready, ...S.hang, ...(S.served ?? []), S.exit, S.intake.spawn].filter(Boolean);
  for (const [plan, steps] of Object.entries(SHIP_PLANS)) {
    let now = 5e6, at = 1000;
    const eng = new WorldEngine(W, now);
    const ids = ["T1", "BUG-7"];
    const run = (stage, state, syncs, watch) => {
      for (let s = 0; s < syncs; s++) {
        at += 5;
        sync(eng, shipSnap(at, stage, state));
        watch?.(false);
        for (let k = 0; k < 4; k++) { now += TICK_MS; eng.tick(now); watch?.(true); }
      }
    };
    for (const [stage, state, syncs] of steps) run(stage, state, syncs);
    const stray = new Set(), atSpot = new Set();
    let leftWith = null, carrierSeen = false;
    run("shipped", "shipped", 12, (ticked) => {
      const bus = eng.ents.get("bus");
      if (bus) { carrierSeen = true; leftWith = [...(eng.riders ?? [])].sort(); }
      for (const id of ids) {
        const it = eng.world.items.get(id), e = eng.ents.get(id);
        if (it && !["boarding", "aboard", "on_bus", "gone"].includes(it.stage)) stray.add(`${id}:${it.stage}`);
        if (e && !bus) stray.add(`${id}:visible ${it?.stage} without the carrier`);
        if (ticked && e && !e.moving && !e.path.length && spots.some((p) => Math.hypot(p.x - e.x, p.y - e.y) < 1.5 * (W.scale ?? 1))) atSpot.add(id);
      }
    });
    const label = (s) => `ship (${plan}): ${s}`;
    expect(n, label("riders never show up off the carrier"), [...stray].slice(0, 4), []);
    expect(n, label("riders never reach a stop, street or line spot"), [...atSpot], []);
    expect(n, label("the carrier leaves carrying T1 and BUG-7"), [carrierSeen, leftWith], [true, ["BUG-7", "T1"]]);
    expect(n, label("riders and the carrier are gone in the end"), [ids.map((id) => eng.ents.has(id)), ids.map((id) => eng.world.items.get(id)?.stage), eng.world.bus], [[false, false], ["gone", "gone"], null]);
  }
}
for (const th of themes.THEMES.filter((t) => t.world?.spots.carrier)) {
  themes.setTheme(th.id);
  const W = th.world, n = th.id;
  for (const [plan, steps] of Object.entries(SHIP_PLANS)) {
    let now = 5e6, at = 1000;
    const eng = new WorldEngine(W, now);
    const run = (stage, state, syncs) => {
      for (let s = 0; s < syncs; s++) {
        at += 5;
        sync(eng, shipSnap(at, stage, state));
        for (let k = 0; k < 4; k++) { now += TICK_MS; eng.tick(now); }
      }
    };
    for (const [stage, state, syncs] of steps) run(stage, state, syncs);
    at += 5;
    sync(eng, shipSnap(at, "shipped", "shipped"));
    for (let k = 0; k < 600 && eng.world.bus; k++) { now += TICK_MS; eng.tick(now); }
    for (let k = 0; k < 5; k++) { now += TICK_MS; eng.tick(now); }
    const stages = ["T1", "BUG-7"].map((id) => eng.world.items.get(id)?.stage);
    expect(n, `ship (${plan}): no rider stays aboard once the carrier is gone, without another sync`, [eng.world.bus, stages], [null, ["gone", "gone"]]);
  }
}
console.log(out.join("\n"));
console.log(`\n${pass} passed, ${fail} failed`);
process.exitCode = fail ? 1 : 0;
