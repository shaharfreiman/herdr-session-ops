import { readFileSync } from "node:fs";

const dir = process.argv[2];
const { WorldEngine, TICK_MS } = await import(`${dir}/sim/stage/engine.js`);
const { sync, STAGE_TO_WORLD, itemRef } = await import(`${dir}/sim/sync.js`);
const themes = await import(`${dir}/sim/themes.js`);
await import(`${dir}/sim/themes/all.js`);

let pass = 0, fail = 0;
const out = [];
const expect = (name, label, got, want) => {
  const ok = JSON.stringify(got) === JSON.stringify(want);
  ok ? pass++ : fail++;
  out.push(`${ok ? "PASS" : "FAIL"}  ${name} :: ${label}${ok ? "" : ` (got ${JSON.stringify(got)}, want ${JSON.stringify(want)})`}`);
};

themes.setTheme("bar");
const W = themes.THEMES.find((t) => t.id === "bar").world;

function run(name, onStep) {
  const { base, steps } = JSON.parse(readFileSync(`${dir}/tests/snaps/${name}.json`, "utf8"));
  let now = 5e6;
  const eng = new WorldEngine(W, now);
  const seen = new Map();
  const ctx = { eng, seen, busEver: false };
  let at = base.at;
  steps.forEach((step, i) => {
    const { ticks = 90, ...over } = step;
    at = over.at ?? (i === 0 ? base.at : at + 20);
    const snap = structuredClone({ ...base, ...over, at });
    sync(eng, snap);
    const record = () => {
      for (const it of eng.world.items.values()) { if (!seen.has(it.id)) seen.set(it.id, new Set()); seen.get(it.id).add(it.stage); }
      if (eng.world.bus) ctx.busEver = true;
    };
    record();
    ctx.afterSync = new Map([...eng.world.items].map(([id, it]) => [id, it.stage]));
    for (let k = 0; k < ticks; k++) { now += TICK_MS; eng.tick(now); record(); }
    onStep(i, ctx);
  });
  return ctx;
}

expect("table", "STAGE_TO_WORLD", STAGE_TO_WORLD, { new: "line", waiting_on_user: "asking", in_progress: "talk", delegated: "fixing", done_local: "served", ready: "ready", shipping: "on_bus", accepted: "leaving_taxi", rejected: "thrown_out", closed: "leaving" });

{
  const ctx = run("lifecycle", (i, { eng }) => {
    const it = eng.world.items.get("C1");
    if (i === 0) {
      expect("lifecycle", "label is short + id", it?.label, "#C1");
      expect("lifecycle", "look b item has kind comment", it?.kind, "comment");
      expect("lifecycle", "collecting batch brings the carrier", eng.world.bus?.batch, "1");
    }
    if (i === 2) expect("lifecycle", "delegated with a subagent is fixing", it?.stage, "fixing");
    if (i === 3) expect("lifecycle", "done_local is served after the dish", it?.stage, "served");
    if (i === 4) expect("lifecycle", "ready waits at the stop", it?.stage, "ready");
    if (i === 5) expect("lifecycle", "shipping boards the carrier", it?.stage, "on_bus");
    if (i === 6) {
      expect("lifecycle", "C1 gone after shipped", !it || it.stage === "gone", true);
      expect("lifecycle", "carrier left with its riders", eng.world.bus, null);
    }
  });
  const stages = ctx.seen.get("C1") ?? new Set();
  expect("lifecycle", "world stages seen", ["line", "talk", "fixing", "served", "ready", "on_bus"].filter((s) => !stages.has(s)), []);
}

{
  const ctx = run("no_batches", (i, { eng, afterSync }) => {
    if (i === 1) expect("no_batches", "done_local is served", eng.world.items.get("C5")?.stage, "served");
    if (i === 2) expect("no_batches", "closed walks out", afterSync.get("C5"), "leaving");
  });
  expect("no_batches", "no carrier ever", ctx.busEver, false);
}

run("vanished", (i, { eng, afterSync }) => {
  if (i === 0) expect("vanished", "C2 in_progress talks", eng.world.items.get("C2")?.stage, "talk");
  if (i === 1) expect("vanished", "unreadable state keeps the world", eng.world.items.get("C2")?.stage, "talk");
  if (i === 2) expect("vanished", "missing C2 walks out", afterSync.get("C2"), "leaving");
});

run("restart", (i, { eng }) => {
  const it = eng.world.items.get("C3");
  if (i <= 2) expect("restart", `step ${i}: delegated without subagent still fixing`, [it?.stage, Boolean(it?.stale)], ["fixing", false]);
  if (i === 3) expect("restart", "after 10 minutes it is stale", [it?.stage, it?.stale], ["fixing", true]);
  if (i === 4) expect("restart", "a subagent picking it up clears stale", Boolean(it?.stale), false);
});

run("topic", (i, { eng }) => {
  const it = eng.world.items.get("T:FLAKY CI");
  if (i === 1) expect("topic", "topic becomes a task person talking", [it?.kind, it?.label, it?.stage], ["task", "FLAKY CI", "talk"]);
  if (i === 2) expect("topic", "a subagent on the topic outranks talk", it?.stage, "fixing");
  if (i === 3) expect("topic", "a question outranks fixing", it?.stage, "asking");
  if (i === 4) expect("topic", "topic ends -> leaves", it?.stage, "leaving");
  if (i >= 1) expect("topic", `step ${i}: one task person`, [...eng.world.items.values()].filter((x) => x.kind === "task").length, 1);
});

{
  const name = "a subagent topic and the orchestrator's longer name for it are one task";
  const ctx = run("topic_alias", (i, { eng }) => {
    const tasks = [...eng.world.items.values()].filter((x) => x.kind === "task" && x.target !== "gone");
    expect(name, `step ${i}: exactly one task item`, tasks.map((x) => x.id), ["T:MEMORY"]);
    if (i === 1) expect(name, "working on the longer name: talk under the newer name", [tasks[0]?.target, tasks[0]?.label], ["talk", "MEMORY-BURSTS"]);
    if (i === 2) expect(name, "the question on the longer name: asking", [tasks[0]?.stage, tasks[0]?.label], ["asking", "MEMORY-BURSTS"]);
  });
  expect(name, "no task item was ever made for the longer name", ctx.seen.has("T:MEMORY-BURSTS"), false);
}

run("question_on_closed",(i, { eng }) => {
  const it = eng.world.items.get("C4");
  if (i === 1) expect("question_on_closed", "closed C4 left", it?.stage, "gone");
  if (i === 2) expect("question_on_closed", "a question brings C4 back asking", it?.stage, "asking");
});

run("labels", (i, { eng }) => {
  expect("labels", "prefix already in the id is not repeated; otherwise short + id", ["B3", "12"].map((id) => eng.world.items.get(id)?.label), ["B3", "#12"]);
});

run("off_bus", (i, { eng }) => {
  const it = eng.world.items.get("C6");
  if (i === 0) expect("off_bus", "shipping rider starts on the carrier with a green light", [it?.stage, eng.world.bus?.light], ["on_bus", "green"]);
  if (i === 1) expect("off_bus", "rider steps off at the door; failed PR query keeps the light", [it?.stage, it?.from, eng.world.bus?.light], ["talk", "bus", "green"]);
});

{
  const ctx = run("sources", (i, { eng }) => {
    const w = eng.world;
    if (i === 0) expect("sources", "fresh sources wake scout and courier", [w.promoter !== "asleep", w.taxi !== "asleep"], [true, true]);
    if (i === 1) expect("sources", "arrivals end in line", ["RC7", "C7", "C8"].map((id) => w.items.get(id)?.stage), ["line", "line", "line"]);
    if (i === 2) expect("sources", "stale scout sleeps, failing courier breaks", [w.promoter, w.taxi], ["asleep", "broken"]);
    if (i === 3) expect("sources", "no sources: both asleep", [w.promoter, w.taxi], ["asleep", "asleep"]);
  });
  expect("sources", "look a source item recruited by the scout", ctx.seen.get("RC7")?.has("passing"), true);
  expect("sources", "look b source item rides the courier", ctx.seen.get("C7")?.has("in_taxi"), true);
  expect("sources", "unsourced item walks straight in", ["passing", "in_taxi"].some((s) => ctx.seen.get("C8")?.has(s)), false);
}


{
  let atReady = false;
  const ctx = run("ready_no_batches", (i, { eng }) => {
    if (i === 1) expect("ready_no_batches", "without batches ready and shipping are served", ["C1", "C2"].map((id) => eng.world.items.get(id)?.stage), ["served", "served"]);
  });
  for (const id of ["C1", "C2"]) if (["ready", "on_bus", "aboard", "boarding"].some((s) => ctx.seen.get(id)?.has(s))) atReady = true;
  expect("ready_no_batches", "no item ever goes to the ready area or carrier", atReady, false);
}

run("bare_id", (i, { eng }) => {
  if (i !== 1) return;
  const tasks = [...eng.world.items.values()].filter((x) => x.kind === "task").map((x) => x.label);
  expect("bare_id", "bare number in working_on means that item, not a topic", [eng.world.items.get("#38")?.stage, tasks], ["talk", []]);
  expect("bare_id", "bare number in waiting_on_user means that item", eng.world.items.get("#40")?.stage, "asking");
});

{
  const eng = new WorldEngine(W, 5e6);
  const { base } = JSON.parse(readFileSync(`${dir}/tests/snaps/lifecycle.json`, "utf8"));
  const snap = structuredClone(base);
  snap.state.items = [{ id: "C1", kind: "comment", title: "t", stage: "closed", batch: "1" }];
  sync(eng, snap);
  expect("collecting_note", "a batch listing a closed item and no ready items counts 0", eng.world.bus?.note, "COLLECTING · 0 READY");
}

{
  const eng = new WorldEngine(W, 5e6);
  const { base } = JSON.parse(readFileSync(`${dir}/tests/snaps/lifecycle.json`, "utf8"));
  const snap = structuredClone(base);
  snap.state.batches = [{ id: "1", items: ["C1"], state: "ready" }];
  sync(eng, snap);
  expect("batch_ready", "a ready batch is in the pushed phase", [eng.world.bus?.phase, eng.world.bus?.light], ["pushed", "yellow"]);
}

{
  const eng = new WorldEngine(W, 5e6);
  const { base } = JSON.parse(readFileSync(`${dir}/tests/snaps/lifecycle.json`, "utf8"));
  const snap = structuredClone(base);
  snap.config.kinds = { comment: { ...(snap.config.kinds?.comment ?? {}), short: "#" } };
  snap.state.items = [
    { id: "#41", kind: "comment", title: "a", stage: "new" },
    { id: "#43", kind: "comment", title: "b", stage: "new" },
  ];
  snap.state.working_on = [];
  snap.state.waiting_on_user = [];
  snap.subagents = [{ id: "s1", description: "41, 43: engine config", labels: ["41", "43"], implements: true }];
  sync(eng, snap);
  expect("bare_labels", "bare-number subagent labels hold both items", ["#41", "#43"].map((id) => eng.world.items.get(id)?.stage), ["fixing", "fixing"]);
  expect("bare_labels", "no task person is created", [...eng.world.items.values()].filter((x) => x.kind === "task").length, 0);
}

function collecting(items, over = {}) {
  const eng = new WorldEngine(W, 5e6);
  const { base } = JSON.parse(readFileSync(`${dir}/tests/snaps/lifecycle.json`, "utf8"));
  const snap = structuredClone(base);
  snap.config.kinds = { comment: { ...(snap.config.kinds?.comment ?? {}), short: "#" } };
  snap.state.items = items.map(([id, stage]) => ({ id, kind: "comment", title: id, stage, batch: "1" }));
  snap.state.batches = [{ id: "1", items: items.map(([id]) => id), state: "collecting" }];
  snap.state.working_on = [];
  snap.state.waiting_on_user = [];
  Object.assign(snap.state, over);
  sync(eng, snap);
  return eng;
}

{
  const eng = collecting([["#41", "ready"], ["#42", "new"]], { working_on: [{ about: "41", what: "x" }] });
  expect("own_stage", "ready item still listed in working_on stays at the stop", eng.world.items.get("#41")?.stage, "ready");
}

{
  const eng = collecting([["#41", "done_local"], ["#42", "new"]], { working_on: [{ about: "41", what: "x" }] });
  expect("own_stage", "done_local item in working_on stays served", eng.world.items.get("#41")?.stage, "served");
}

{
  const eng = collecting([["#41", "in_progress"]], { working_on: [{ about: "41", what: "x" }] });
  expect("own_stage", "in_progress item in working_on talks", eng.world.items.get("#41")?.stage, "talk");
}

{
  const eng = collecting([["#41", "closed"]], { waiting_on_user: [{ about: "41", question: "reopen?" }] });
  expect("own_stage", "a question about a closed item brings it back", eng.world.items.get("#41")?.stage, "asking");
}

{
  const eng = collecting([["#41", "ready"], ["#42", "done_local"]]);
  expect("collecting_riders", "a collecting batch places each rider by its own stage", ["#41", "#42"].map((id) => eng.world.items.get(id)?.stage), ["ready", "served"]);
}

{
  const eng = collecting([["#1", "ready"], ["#2", "done_local"], ["#3", "new"], ["#4", "in_progress"], ["#5", "waiting"]], { waiting_on_user: [{ about: "5", question: "which one?" }] });
  expect("collecting_riders", "open items listed in a collecting batch keep their own place until done", [...["#3", "#4", "#5", "#1", "#2"].map((id) => eng.world.items.get(id)?.stage), eng.world.bus?.note], ["line", "talk", "asking", "ready", "served", "PUSHED · 1 WAITING"]);
  const pre = collecting([["#2", "done_local"], ["#6", "done_local"], ["#3", "new"], ["#4", "in_progress"]]);
  expect("collecting_riders", "open items listed in a collecting batch are not counted in the carrier note", pre.world.bus?.note, "COLLECTING · 2 READY");
}

{
  const eng = collecting([["#41", "in_progress"], ["#42", "in_progress"], ["#43", "ready"]], { waiting_on_user: [{ about: "41", question: "push 41/42/43 branch?" }] });
  expect("batch_question", "a question naming several items is about the batch", [eng.world.items.get("#41")?.stage, eng.world.bus?.asking], ["talk", true]);
}

{
  const eng = collecting([["#41", "in_progress"], ["#42", "in_progress"]], { waiting_on_user: [{ about: "41", question: "is 41 right?" }] });
  expect("batch_question", "a question naming one item stays about that item", [eng.world.items.get("#41")?.stage, eng.world.bus?.asking], ["asking", false]);
}

{
  const eng = collecting([["#1", "in_progress"], ["#2", "in_progress"], ["#3", "in_progress"], ["#6", "in_progress"], ["#7", "in_progress"], ["#8", "in_progress"], ["#9", "in_progress"]], { waiting_on_user: [{ about: "protocol-team", question: "send topics #6-#9 to Yuval?" }, { about: "memory-bursts", question: "engine options 1/2/3?" }] });
  const tasks = [...eng.world.items.values()].filter((x) => String(x.id).startsWith("T:"));
  expect("topic_question", "a question about a topic stays with that topic even when it quotes numbers", [tasks.map((x) => [x.id, x.stage]), eng.world.bus?.asking], [[["T:PROTOCOL-TEAM", "asking"], ["T:MEMORY-BURSTS", "asking"]], false]);
}

{
  const eng = new WorldEngine(W, 5e6);
  const d = JSON.parse(readFileSync(`${dir}/tests/snaps/bare_id.json`, "utf8")).base;
  d.state.items = [{ id: "#71", kind: "comment", title: "t", stage: "in_progress" }, { id: "#72", kind: "comment", title: "t", stage: "in_progress" }];
  d.state.working_on = [{ id: "#71", what: "fixing" }, { about: "#72" }, null, "", { what: "" }];
  d.state.waiting_on_user = [{ about: { id: "#71" }, question: "q" }];
  sync(eng, d);
  const tasks = [...eng.world.items.values()].filter((x) => x.kind === "task").map((x) => x.label);
  expect("object_ref", "an object in working_on means the item it names", [eng.world.items.get("#71")?.stage, eng.world.items.get("#72")?.stage, tasks], ["asking", "talk", []]);
}

{
  const snapAt = (at, finished) => {
    const { base } = JSON.parse(readFileSync(`${dir}/tests/snaps/bare_id.json`, "utf8"));
    const snap = structuredClone(base);
    snap.at = at;
    snap.state.items = [{ id: "#61", kind: "comment", title: "t", stage: "delegated" }];
    snap.subagents = [{ id: "s61", description: "61: fix", labels: ["#61"], implements: true, finished }];
    return snap;
  };
  const settle = (eng, now) => { for (let k = 0; k < 600; k++) eng.tick(now += TICK_MS); };
  const watching = new WorldEngine(W, 5e6);
  for (let i = 0; i < 4; i++) { sync(watching, snapAt(1000 + i * 20, false)); settle(watching, 5e6 + i * 1e5); }
  sync(watching, snapAt(1100, true));
  settle(watching, 6e6);
  const fresh = new WorldEngine(W, 5e6);
  sync(fresh, snapAt(1100, true));
  settle(fresh, 6e6);
  const a = watching.world.items.get("#61")?.stage;
  const b = fresh.world.items.get("#61")?.stage;
  expect("fresh_panel", "a panel opened after a subagent finished shows the same as one that watched", b, a);
  expect("fresh_panel", "the watching panel shows the dish served", a, "served");
}

{
  const kinds = { comment: { short: "#" } };
  const items = [["#38", "#38"], ["C1", "#C1"]];
  expect("item_ref", "bare number maps to the short-prefixed id", itemRef("38", items, kinds), "#38");
  expect("item_ref", "bare id maps through its label", itemRef("C1", items, kinds), "C1");
  expect("item_ref", "unknown ref stays as given", itemRef("99", items, kinds), "99");
}

{
  const eng = new WorldEngine(W, 5e6);
  const { base } = JSON.parse(readFileSync(`${dir}/tests/snaps/labels.json`, "utf8"));
  const snap = structuredClone(base);
  snap.state.items = [
    { id: "B3", kind: "bug", title: "t", stage: "new", unknown_stage: "blocked" },
    { id: "12", kind: "comment", title: "t", stage: "waiting" },
    { id: "13", kind: "comment", title: "t", stage: "new" },
  ];
  sync(eng, snap);
  const look = () => ["B3", "12", "13"].map((id) => [eng.world.items.get(id)?.label, eng.world.items.get(id)?.stage]);
  expect("unknown_stage", "an unknown stage marks the label with ? and stays in line", look(), [["B3?", "line"], ["#12?", "line"], ["#13", "line"]]);
  snap.at += 20;
  snap.state.items[0] = { id: "B3", kind: "bug", title: "t", stage: "in_progress" };
  snap.state.items[1].stage = "new";
  sync(eng, snap);
  expect("unknown_stage", "the ? goes once the stage is fixed", look().map(([label]) => label), ["B3", "#12", "#13"]);
}

console.log(out.join("\n"));
console.log(`\n${pass} passed, ${fail} failed`);
process.exitCode = fail ? 1 : 0;
