import { tsay } from "./themes.js";

export const STAGE_TO_WORLD = {
  new: "line",
  waiting_on_user: "asking",
  in_progress: "talk",
  delegated: "fixing",
  done_local: "served",
  ready: "ready",
  shipping: "on_bus",
  accepted: "leaving_taxi",
  rejected: "thrown_out",
  closed: "leaving",
};

const GONE = "gone";
const FINAL = new Set(["accepted", "rejected", "closed", "shipped"]);
const HIDDEN = new Set(["in_taxi", GONE, "on_bus", "passing"]);
const ENTERING = new Set(["passing", "convinced", "in_taxi"]);
const EXITING = new Set(["leaving", "leaving_taxi", "thrown_out", "tossed", "walk_off", "aboard", "boarding"]);
const ACTIVE_FIXER = new Set(["cooking", "serving", "atpass"]);
const RIDER_STAGES = new Set(["done_local", "ready", "shipping"]);
const STALE_S = 600;
const RANK = { talk: 1, fixing: 2, asking: 3 };

const visible = (it) => !HIDDEN.has(it.stage);
const isBatchRef = (about) => /^batch-/i.test(String(about ?? ""));
const batchIdOf = (about) => String(about).replace(/^batch-/i, "");
export const topicOf = (text) => String(text ?? "").trim().toUpperCase().slice(0, 16);
export const isGeneric = (t) => !t || t === "OTHER" || t === "TASK";
export const taskId = (t) => (isGeneric(t) ? "TASK" : `T:${t}`);
const byId = (a, b) => Number(a.id) - Number(b.id) || a.id.localeCompare(b.id);

const SAY = {
  asking: (label) => tsay("asking", { id: label }),
  talk: (label) => tsay("talk", { id: label }),
  fixing: (label) => tsay("fixing", { id: label }),
  served: (label) => tsay("served", { id: label }),
  ready: (label) => tsay("ready", { id: label }),
  on_bus: (label) => tsay("onBus", { id: label }),
};

export const refOf = (x) => (x && typeof x === "object" ? x.about ?? x.id ?? x.item ?? x.topic ?? x.what : x);

export function itemRef(about, items, kinds) {
  const s = String(about);
  if (items.some(([id]) => id === s)) return s;
  const hit = items.find(([id, label]) => Object.values(kinds ?? {}).some((k) => k?.short && [id, label].includes(`${k.short}${s}`)));
  return hit ? hit[0] : s;
}

function desired(cfg, state) {
  const kinds = cfg.kinds ?? {};
  const out = new Map();
  for (const x of state.items ?? []) {
    if (x?.id == null) continue;
    const id = String(x.id);
    const k = kinds[x.kind] ?? {};
    const known = (x.stage in STAGE_TO_WORLD || x.stage === "shipped") && x.unknown_stage == null;
    const label = id.startsWith(k.short ?? "") ? id : `${k.short}${id}`;
    out.set(id, {
      kind: k.look === "a" ? "rc" : "comment",
      kindLabel: k.label ?? null,
      label: known ? label : `${label}?`,
      title: x.title ?? "",
      stage: known ? x.stage : "new",
      batch: x.batch == null ? null : String(x.batch),
      source: x.source ?? null,
      final: FINAL.has(x.stage) ? x.stage : null,
    });
  }
  return out;
}

function batchesOf(cfg, state, want) {
  if (!cfg.batches) return { current: null, shipped: new Set(), membersOf: () => new Set() };
  const all = (state.batches ?? []).filter((b) => b?.id != null).map((b) => ({ ...b, id: String(b.id) }));
  const members = (b) => new Set([...(b.items ?? []).map(String), ...[...want].filter(([, x]) => x.batch === b.id).map(([id]) => id)]);
  const shippedNow = (b) => {
    const m = [...members(b)];
    return b.state === "shipped" || (m.length > 0 && m.every((id) => want.get(id)?.stage === "shipped"));
  };
  const shipped = new Set(all.filter(shippedNow).map((b) => b.id));
  const cur = all.filter((b) => !shipped.has(b.id)).sort(byId)[0];
  const membersOf = (id) => members(all.find((b) => b.id === String(id)) ?? { id: String(id) });
  return { current: cur ? { ...cur, members: members(cur) } : null, shipped, membersOf };
}

function lightOf(pr) {
  if (!pr) return "yellow";
  const c = pr.checks ?? {};
  if (c.running) return "yellow";
  if (pr.conflicts || c.failed) return "red";
  return pr.mergeable === "MERGEABLE" ? "green" : "red";
}

function prStatus(pr) {
  if (!pr) return "open";
  const c = pr.checks ?? {};
  if (pr.conflicts) return "conflicting";
  if (c.failed) return "checks failing";
  if (c.running) return "checks running";
  return pr.mergeable === "MERGEABLE" ? "mergeable" : "blocked";
}

function busFor(cur, want, prs) {
  if (!cur) return null;
  const pr = cur.pr != null ? prs?.[String(cur.pr)] : null;
  const stages = [...cur.members].map((id) => want.get(id)?.stage);
  const phase = stages.includes("shipping") || pr?.state === "OPEN" ? "pr" : stages.includes("ready") || cur.state === "ready" ? "pushed" : "collecting";
  const light = phase === "pr" ? lightOf(pr) : phase === "pushed" ? "yellow" : "off";
  return { batch: cur.id, light, pr: phase === "pr" && cur.pr != null ? { number: cur.pr, status: prStatus(pr) } : null, boarding: phase === "collecting", phase };
}

export function sync(eng, snap) {
  if (!snap?.state || snap.state_ok === false) return;
  const w = eng.world;
  const first = !eng.synced;
  const prev = eng.synced ?? { lastReport: null, prs: {} };
  const cfg = snap.config ?? {};
  const state = snap.state;
  const at = snap.at ?? 0;
  const prs = snap.prs_ok === false ? prev.prs : snap.prs ?? {};
  const want = desired(cfg, state);
  const sess = snap.session ?? {};
  const labelOf = (id) => want.get(id)?.label ?? w.items.get(id)?.label ?? id;

  const kinds = cfg.kinds ?? {};
  const sources = cfg.sources ?? [];
  const scoutSrc = sources.find((s) => kinds[s?.brings]?.look === "a");
  const courierSrc = sources.find((s) => s && s !== scoutSrc);
  eng.features = {
    carrier: Boolean(cfg.batches),
    scout: Boolean(scoutSrc),
    courier: Boolean(courierSrc),
    residents: Object.values(kinds).some((k) => k?.stages && "accepted" in k.stages) || [...want.values()].some((x) => x.final === "accepted"),
  };

  const subs = snap.subagents ?? [];
  const itemRefs = [...want].map(([id, x]) => [id, x.label]);
  const placeOf = (f) => {
    const items = (f.labels ?? []).map((l) => itemRef(l, itemRefs, kinds)).filter((l) => want.has(l));
    if (items.length) return { item: items[0], items, topic: null };
    const prefix = String(f.description ?? "").match(/^\s*([^:]{1,16}):/)?.[1] ?? f.labels?.[0];
    const t = topicOf(prefix);
    return { item: taskId(t), items: [], topic: isGeneric(t) ? null : t };
  };
  const cooked = new Set(first ? subs.filter((f) => f.finished && !f.cancelled && f.implements).flatMap((f) => placeOf(f).items) : []);
  for (const f of subs) {
    const { item, items, topic } = placeOf(f);
    let fx = w.fixers.find((x) => x.id === f.id);
    if (f.cancelled) {
      if (fx && fx.state === "cooking") { fx.state = "leaving"; fx.calledOff = true; eng.say(tsay("calledOff", { id: topic ?? labelOf(item) })); }
      continue;
    }
    if (!fx) {
      if (f.finished) continue;
      fx = { id: f.id, item, topic, desc: f.description, implements: f.implements, state: "cooking", placed: first };
      w.fixers.push(fx);
      if (!first) eng.say(tsay(f.implements ? (topic ? "cookTopic" : "cookFix") : "cookInvestigate", { id: topic ?? labelOf(item) }));
    }
    fx.implements = f.implements;
    fx.items = items;
    if (f.finished && fx.state === "cooking") { fx.state = "serving"; eng.say(tsay("orderUp", { id: fx.topic ?? labelOf(fx.item) })); }
  }
  for (const fx of w.fixers) if (fx.state === "cooking" && !subs.some((f) => f.id === fx.id && !f.cancelled)) { fx.state = "leaving"; fx.calledOff = true; }
  const holding = new Map(w.fixers.filter((fx) => ACTIVE_FIXER.has(fx.state)).flatMap((fx) => [fx.item, ...(fx.items ?? [])].map((id) => [id, fx])));

  const { current, shipped, membersOf } = batchesOf(cfg, state, want);
  const bus = busFor(current, want, prs);
  if (!cfg.batches) {
    w.bus = null;
  } else if (w.bus && !w.bus.leaving && shipped.has(String(w.bus.batch))) {
    w.bus.leaving = true;
    const departing = membersOf(w.bus.batch);
    for (const it of w.items.values()) {
      if (it.stage === "ready" && departing.has(it.id)) it.stage = "boarding";
      if (["on_bus", "aboard", "boarding"].includes(it.stage)) it.departedBase = want.get(it.id)?.stage;
    }
    w.bus.riders = [...w.items.values()].filter((i) => ["on_bus", "aboard", "boarding"].includes(i.stage)).map((i) => i.id);
    eng.say(tsay("busLeaves", { n: w.bus.batch }));
  } else if (bus && !(w.bus && w.bus.leaving)) {
    if ((!w.bus || w.bus.batch !== bus.batch) && !first) eng.say(bus.pr ? tsay("busArrivesPr", { n: bus.batch, pr: bus.pr.number, status: bus.pr.status }) : tsay("busArrives", { n: bus.batch }));
    w.bus = { ...(w.bus ?? {}), ...bus };
  } else if (!bus && w.bus && !w.bus.leaving) {
    w.bus = null;
  }
  const riders = new Map(w.bus && !w.bus.leaving && current?.id === w.bus.batch
    ? [...current.members].filter((id) => RIDER_STAGES.has(want.get(id)?.stage)).map((id) => [id, true])
    : []);

  const wantRefs = [...want].map(([id, x]) => [id, x.label]);
  const resolveRef = (about) => (isBatchRef(about) ? String(about) : itemRef(about, wantRefs, kinds));
  const namedItems = (text) => new Set((String(text ?? "").match(/[\w#.-]+/g) ?? []).map((t) => itemRef(t, wantRefs, kinds)).filter((id) => want.has(id)));
  const aboutOf = (q) => {
    const about = resolveRef(q.about);
    return current && want.has(about) && namedItems(q.question).size >= 2 ? `batch-${current.id}` : about;
  };
  const waits = (state.waiting_on_user ?? []).filter((q) => q && typeof q === "object").map((q) => ({ ...q, about: refOf(q.about) })).filter((q) => !(isBatchRef(q.about) && shipped.has(batchIdOf(q.about)))).map((q) => (q.about == null ? q : { ...q, about: aboutOf(q) }));
  const askRefs = new Set(waits.map((q) => String(q.about ?? "")).filter((id) => want.has(id)));
  const batchQuestion = waits.some((q) => isBatchRef(q.about));
  const working = (state.working_on ?? []).map((x) => ({ what: x?.what, about: refOf(x) })).filter((x) => x.about).map((x) => ({ ...x, about: resolveRef(x.about) }));
  const isItem = (id) => want.has(id) && !want.get(id).final;
  const refs = new Set(working.map((x) => x.about).filter(isItem));

  const resolve = (id, x) => {
    const it = w.items.get(id);
    if (askRefs.has(id)) return "asking";
    if (x.final) return GONE;
    if (x.stage === "waiting_on_user") return "asking";
    if (holding.has(id)) return "fixing";
    if (refs.has(id) && (x.stage === "new" || x.stage === "in_progress")) return "talk";
    if (!eng.features.carrier && (x.stage === "ready" || x.stage === "shipping")) return "served";
    if (it?.departedBase !== undefined && it.departedBase === x.stage) return "on_bus";
    if (x.stage === "shipping") return w.bus && !w.bus.leaving ? "on_bus" : "ready";
    if (x.stage === "delegated") {
      if (it?.dishBase === "delegated" || cooked.has(id)) return "served";
      if (it?.heldTalk) return "talk";
    }
    return STAGE_TO_WORLD[x.stage];
  };

  const enter = (it, target, x, arriving) => {
    it.next = target === "line" ? null : target;
    if (target === "on_bus") { it.stage = "on_bus"; return; }
    if (arriving && x.source && x.stage === "new") {
      if (x.source === scoutSrc?.name) { it.stage = "passing"; it.from = "street"; eng.say(tsay("recruited", { id: it.label })); return; }
      if (x.source === courierSrc?.name) { it.stage = "in_taxi"; it.from = "taxi"; eng.say(tsay("taxiIn", { id: it.label })); return; }
    }
    it.stage = target;
    it.next = null;
    it.from = "street";
    if (x.final) eng.say(tsay("questionBack", { id: it.label }));
  };

  const apply = (id, x, target) => {
    let it = w.items.get(id);
    if (!it) {
      if (target === GONE) return;
      it = { id, label: x.label, kind: x.kind, kindLabel: x.kindLabel, title: x.title, from: "street", base: x.stage, target };
      w.items.set(id, it);
      if (first) { it.stage = target; it.placed = target !== "on_bus"; return; }
      enter(it, target, x, true);
      return;
    }
    Object.assign(it, { title: x.title, label: x.label, kind: x.kind, kindLabel: x.kindLabel, base: x.stage });
    if (it.target === target) {
      const lost = target !== GONE && target !== "on_bus" && it.stage === GONE;
      const lingering = target === GONE && visible(it) && !EXITING.has(it.stage);
      if (lost) { it.departedBase = undefined; enter(it, target, x, false); }
      else if (lingering) it.stage = "leaving";
      else if (target === GONE && it.stage === "on_bus" && (!w.bus || w.bus.leaving)) it.stage = GONE;
      return;
    }
    it.target = target;
    if (ENTERING.has(it.stage)) {
      if (target === GONE) it.stage = GONE;
      else it.next = target === "line" ? null : target;
      return;
    }
    if (target === GONE) {
      it.departedBase = undefined;
      if (!visible(it)) { if (it.stage !== "on_bus" || !w.bus || w.bus.leaving) it.stage = GONE; return; }
      if (x.final === "accepted") { it.stage = "leaving_taxi"; eng.say(tsay(eng.features.courier || eng.spec?.spots.residentGate ? "accepted" : "acceptedWalk", { id: it.label })); }
      else if (x.final === "rejected") { it.stage = "thrown_out"; eng.say(tsay("pushback", { id: it.label })); }
      else if (!["aboard", "boarding"].includes(it.stage)) { it.stage = "leaving"; eng.say(tsay("done", { id: it.label })); }
      return;
    }
    if (target === "on_bus") {
      it.stage = visible(it) ? "aboard" : "on_bus";
      if (it.stage === "aboard" && !first) eng.say(SAY.on_bus(it.label));
      return;
    }
    if (!visible(it)) {
      it.departedBase = undefined;
      if (it.stage === "on_bus" && w.bus && !w.bus.leaving) { it.from = "bus"; it.stage = target; eng.say(tsay("offBus", { id: it.label })); return; }
      enter(it, target, x, false);
      return;
    }
    it.stage = target;
    const dishUp = target === "fixing" && holding.has(id) && holding.get(id).state !== "cooking";
    if (SAY[target] && !first) eng.say(dishUp ? tsay("dishWait", { id: it.label }) : SAY[target](it.label));
  };

  for (const [id, x] of want) {
    const it = w.items.get(id);
    if (it) {
      const fx = holding.get(id);
      if (fx) it.afterDish = fx.implements ? "served" : "talk";
      if (it.dishBase !== undefined && it.dishBase !== x.stage) it.dishBase = undefined;
      if (it.heldTalk && x.stage !== "delegated") it.heldTalk = false;
    }
    apply(id, x, resolve(id, x));
    const placed = w.items.get(id);
    if (!placed) continue;
    if (cooked.has(id) && x.stage === "delegated") placed.dishBase = "delegated";
    if (x.stage === "delegated" && !holding.has(id)) {
      placed.unheldSince ??= at;
      placed.stale = at - placed.unheldSince >= STALE_S;
    } else {
      placed.unheldSince = undefined;
      placed.stale = false;
    }
  }
  for (const [id, it] of w.items) {
    if (it.kind === "task" || want.has(id) || it.target === GONE) continue;
    it.target = GONE;
    it.stage = visible(it) ? "leaving" : GONE;
  }

  const busAsks = batchQuestion && Boolean(w.bus) && !w.bus.leaving;
  if (w.bus) w.bus.asking = busAsks;
  const tasks = new Map();
  const sameWork = (a, b) => a === b || a.startsWith(`${b}-`) || b.startsWith(`${a}-`);
  const liveTaskIds = () => [...w.items.values()].filter((i) => i.kind === "task" && visible(i) && i.target !== GONE).map((i) => i.id);
  const put = (about, stage, title) => {
    const t = topicOf(about);
    const alias = isGeneric(t) ? null : [...tasks.keys(), ...liveTaskIds()].find((k) => k.startsWith("T:") && sameWork(k.slice(2), t));
    const id = alias ?? taskId(t);
    const cur = tasks.get(id);
    if (!cur || RANK[stage] > RANK[cur.stage]) tasks.set(id, { label: cur?.label ?? (isGeneric(t) ? "TASK" : t), stage, title: String(title).slice(0, 160) });
  };
  for (const q of waits) if (!want.has(String(q.about ?? "")) && !isBatchRef(q.about)) put(q.about, "asking", `Waiting on you: ${q.question ?? ""}`);
  if (!busAsks) for (const q of waits) if (isBatchRef(q.about)) put(q.about, "asking", `Waiting on you: ${q.question ?? ""}`);
  for (const x of working) {
    if (isItem(x.about) || isBatchRef(x.about)) continue;
    put(x.about, "talk", want.has(x.about) ? `Follow-up on ${labelOf(x.about)}, which is already ${want.get(x.about).final}: the orchestrator is still working on it` : `Working on: ${x.what || x.about}`);
  }
  for (const fx of w.fixers) if ((fx.item === "TASK" || fx.item.startsWith("T:")) && holding.get(fx.item) === fx) put(fx.topic, "fixing", `A cook is on it: ${fx.desc ?? fx.topic ?? "off-list work"}`);
  if (sess.alive && sess.asking && !waits.length) put(null, "asking", `Waiting on you: ${sess.snippet || "the orchestrator has a question"}`);
  for (const [id, t] of tasks) {
    const it = w.items.get(id);
    const ask = t.title.replace(/^Waiting on you: /, "");
    if (!it || !visible(it) || it.target === GONE) {
      w.items.set(id, { id, label: t.label, kind: "task", title: t.title, from: "street", stage: t.stage, target: t.stage, placed: first, afterDish: "talk" });
      if (!first) eng.say(t.stage === "asking" ? tsay("taskAsks", { label: t.label, q: ask }) : tsay("taskWork", { label: t.label, title: t.title }));
    } else if (it.target !== t.stage) {
      if (t.stage === "asking") eng.say(tsay("taskAsks", { label: t.label, q: ask }));
      Object.assign(it, { stage: t.stage, target: t.stage, title: t.title, label: t.label, afterDish: "talk" });
    } else {
      Object.assign(it, { title: t.title, label: t.label });
    }
  }
  for (const [id, it] of w.items) if (it.kind === "task" && !tasks.has(id) && it.target !== GONE) { it.target = GONE; it.stage = visible(it) ? "leaving" : GONE; }

  const reportOf = (s) => (state.sources ?? []).find((r) => r?.name === s?.name);
  const ageOf = (s) => {
    const t = Date.parse(reportOf(s)?.last_report ?? "");
    return Number.isFinite(t) ? at - t / 1000 : Infinity;
  };
  const fresh = (s) => ageOf(s) <= (s.stale_min ?? 30) * 60;
  w.promoter = !scoutSrc || !fresh(scoutSrc) || reportOf(scoutSrc)?.ok === false ? "asleep" : "smoke";

  const courierReport = reportOf(courierSrc)?.last_report ?? null;
  const riding = [...w.items.values()].some((i) => i.stage === "in_taxi");
  const polled = !first && courierReport && prev.lastReport && courierReport !== prev.lastReport;
  eng.polls = (eng.polls ?? 0) + (polled ? 1 : 0);
  if (!["out", "returning"].includes(w.taxi)) {
    if (riding) w.taxi = "out";
    else if (!courierSrc || !fresh(courierSrc)) w.taxi = "asleep";
    else if (reportOf(courierSrc)?.ok === false) w.taxi = "broken";
    else if (polled && eng.polls % 3 === 0) { w.taxi = "out"; eng.say(tsay("taxiOut")); }
    else w.taxi = "parked";
  }

  eng.busList = w.bus && !w.bus.leaving ? [...riders.keys()].filter((id) => w.items.has(id) && w.items.get(id).target !== GONE).map((id) => ({ id, aboard: ["on_bus", "aboard"].includes(w.items.get(id).stage) })) : [];
  eng.tickets = new Map(eng.busList.filter((r) => !r.aboard).map((r) => [r.id, w.bus.batch]));
  eng.riders = w.bus?.leaving ? w.bus.riders ?? [] : [...w.items.values()].filter((i) => ["on_bus", "aboard"].includes(i.stage) && i.target === "on_bus").map((i) => i.id);
  const waitingAtStop = [...w.items.values()].filter((i) => riders.has(i.id) && i.target === "ready").length;
  if (w.bus) w.bus.note = w.bus.phase === "pushed" ? `PUSHED · ${waitingAtStop} WAITING` : w.bus.phase === "collecting" ? `COLLECTING · ${[...riders.keys()].filter((id) => want.has(id) && !want.get(id).final).length} READY` : "";
  eng.accepted = [...want].filter(([, x]) => x.final === "accepted").map(([id, x]) => ({ id, kind: x.kind, label: x.label }));
  eng.synced = { lastReport: courierReport, prs };
}
