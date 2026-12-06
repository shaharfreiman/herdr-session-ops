import { STAGE_TO_WORLD, refOf, itemRef, topicOf, isGeneric } from "./sync.js";

export const GRACE_MS = { place: 15000, stack: 5000, wall: 5000, stuck: 60000, ghost: 15000, fixer: 15000 };

const FINAL = new Set(["accepted", "rejected", "closed", "shipped"]);
const TRANSIT = new Set(["passing", "convinced", "in_taxi", "boarding", "aboard", "angry", "thrown_out", "tossed", "walk_off", "leaving", "leaving_taxi"]);
const UNDRAWN = new Set(["gone", "on_bus", "in_taxi"]);
const COOKING = new Set(["cooking", "serving", "atpass", "escorting"]);
const PEOPLE = new Set(["item", "resident", "staff"]);
const ALLOWED = {
  new: ["line", "talk"],
  waiting_on_user: ["asking"],
  in_progress: ["talk"],
  delegated: ["fixing", "served", "talk"],
  done_local: ["served"],
  ready: ["ready", "on_bus"],
  shipping: ["on_bus", "ready"],
};

const settled = (e) => Boolean(e) && !e.moving && !e.path?.length;
const sameWork = (a, b) => a === b || a.startsWith(`${b}-`) || b.startsWith(`${a}-`);

function ledger(snap) {
  const kinds = snap.config?.kinds ?? {};
  const items = new Map((snap.state.items ?? []).filter((x) => x?.id != null).map((x) => [String(x.id), x]));
  const refs = [...items].map(([id, x]) => {
    const short = kinds[x.kind]?.short ?? "";
    return [id, id.startsWith(short) ? id : `${short}${id}`];
  });
  const resolve = (about) => itemRef(about, refs, kinds);
  const stageOf = (x) => ((x.stage in STAGE_TO_WORLD || x.stage === "shipped") && x.unknown_stage == null ? x.stage : "new");
  const waits = (snap.state.waiting_on_user ?? []).filter((q) => q && typeof q === "object").map((q) => refOf(q.about));
  const working = (snap.state.working_on ?? []).map((x) => refOf(x)).filter(Boolean);
  const running = (snap.subagents ?? []).filter((f) => !f.finished && !f.cancelled);
  const asked = new Set(waits.filter((a) => a != null).map((a) => resolve(a)));
  const topics = [...waits, ...working, ...running.flatMap((f) => [String(f.description ?? "").match(/^\s*([^:]{1,16}):/)?.[1], ...(f.labels ?? [])])]
    .filter((a) => a == null || !items.has(resolve(a)) || FINAL.has(stageOf(items.get(resolve(a))))).map(topicOf);
  const generic = topics.some(isGeneric) || waits.some((a) => a == null) || Boolean(snap.session?.alive && snap.session?.asking);
  const named = topics.filter((t) => !isGeneric(t));
  const backsTask = (id) => (id === "TASK" ? generic : named.some((t) => sameWork(id.slice(2), t)));
  return { items, resolve, stageOf, asked, running, backsTask };
}

function candidates(eng, snap) {
  const w = eng.world, L = ledger(snap), nav = eng.spec?.nav, k = eng.k ?? 1;
  const out = [];
  const add = (rule, ref, text) => out.push({ rule, ref: String(ref), text });
  const cooks = w.fixers.filter((f) => COOKING.has(f.state));
  const cooked = (id) => cooks.some((f) => f.item === id || (f.items ?? []).includes(id)) || w.delivery?.item === id;
  const drawn = (it) => !UNDRAWN.has(it.stage);
  const atRest = (it) => !TRANSIT.has(it.stage) && (!drawn(it) || settled(eng.ents.get(it.id)));

  for (const [id, x] of L.items) {
    const stage = L.stageOf(x);
    const it = w.items.get(id);
    if (FINAL.has(stage)) {
      if (it && it.kind !== "task" && atRest(it) && it.stage !== "gone" && !(stage === "shipped" && it.stage === "on_bus") && !L.asked.has(id))
        add("place", id, `${id} is still in the world as "${it.stage}" but the ledger says it is ${stage}`);
      if (stage === "accepted" && eng.features?.residents && eng.spec?.spots?.residents && !eng.ents.has(`res-${id}`))
        add("ghost", id, `${id} is accepted but no resident stands for it`);
      continue;
    }
    if (!it || it.stage === "gone" || (drawn(it) && !eng.ents.has(id))) {
      add("ghost", id, `${id} is in the ledger as ${stage} but nobody in the world stands for it`);
      continue;
    }
    if (!atRest(it)) continue;
    const ok = new Set(ALLOWED[stage] ?? []);
    if (L.asked.has(id)) ok.add("asking");
    if (cooked(id)) ok.add("fixing");
    if (!eng.features?.carrier && (stage === "ready" || stage === "shipping")) ok.add("served");
    if (!ok.has(it.stage)) add("place", id, `${id} is shown as "${it.stage}" but its ledger stage is ${stage}, which belongs at "${STAGE_TO_WORLD[stage]}"`);
  }

  for (const [id, it] of w.items) {
    if (it.target === "gone" || it.stage === "gone") continue;
    if (it.kind === "task" ? !L.backsTask(id) : !L.items.has(id)) add("ghost", id, it.kind === "task" ? `the ${it.label ?? id} person has no matching work or question in the snapshot` : `${id} walks the world but is not in the ledger`);
    if (TRANSIT.has(it.stage) || (drawn(it) && eng.ents.has(id) && !settled(eng.ents.get(id)))) add("stuck", id, `${id} has not reached where it is going (${it.stage})`);
    if (it.stage === "fixing" && atRest(it) && !cooked(id) && L.items.get(id)?.stage !== "delegated") add("fixer", id, `${id} waits with a cook but no cook is working on it`);
  }

  const people = [...eng.ents.values()].filter((e) => PEOPLE.has(e.role) && !e.hidden && settled(e));
  const bodies = people.filter((e) => e.role !== "staff");
  for (let i = 0; i < bodies.length; i++) for (let j = i + 1; j < bodies.length; j++) {
    const a = bodies[i], b = bodies[j];
    if (Math.hypot(a.x - b.x, a.y - b.y) < 2 * k) add("stack", [a.id, b.id].sort().join("+"), `${a.tag ?? a.id} and ${b.tag ?? b.id} stand on top of each other`);
  }
  if (nav) for (const e of people) {
    if (e.zone === "free") continue;
    if (!nav.walkableFoot(e.x + nav.foot.x, e.y + nav.foot.y)) add("wall", e.id, `${e.tag ?? e.name ?? e.id} stands inside a wall`);
  }

  for (const f of L.running.filter((f) => f.implements)) {
    const fx = w.fixers.find((c) => c.id === f.id);
    const what = (f.labels ?? []).join(", ") || "unlabeled work";
    if (!fx) { add("fixer", f.id, `subagent ${f.id} is fixing ${what} but no cook is in the world`); continue; }
    const helped = [fx.item, ...(fx.items ?? [])].some((id) => { const it = w.items.get(id); return it && it.stage !== "gone" && it.target !== "gone"; });
    if (!helped) add("fixer", f.id, `the cook for subagent ${f.id} works on ${what} but no item or topic person is there for it`);
  }
  return out;
}

export function audit(eng, snap, now = 0, memo = null) {
  if (!eng?.world || !snap?.state || snap.state_ok === false) return [];
  const found = candidates(eng, snap);
  if (!memo) return found;
  const keys = new Set(found.map((v) => `${v.rule}:${v.ref}`));
  for (const key of [...memo.keys()]) if (!keys.has(key)) memo.delete(key);
  return found.filter((v) => {
    const key = `${v.rule}:${v.ref}`;
    if (!memo.has(key)) memo.set(key, now);
    return now - memo.get(key) >= GRACE_MS[v.rule];
  });
}
