const BASE = "mods/session-ops/sim";

const BAR = {
  id: "bar",
  name: "BAR",
  dir: `${BASE}/assets`,
  background: `${BASE}/themes/bar/hd/world-v2.png`,
  nouns: {
    venue: "bar", counter: "bar", bartender: "bartender", cook: "cook", kitchen: "kitchen", promoter: "promoter",
    taxi: "taxi", driver: "taxi driver", bus: "bus", stop: "bus stop", drink: "drink", dish: "dish", tables: "tables",
    street: "street", prod: "prod",
  },
  words: {
    scoutIdle: ["*PUFF*", "SLOW NIGHT"],
    driverIdle: ["*YAWN*", "TAXI?"],
    resident: ["*CHILLS*", "HOME SWEET HOME"],
    hang_chat: ["HAHA", "NO WAY!", "SO THEN..."],
    hang_pool: ["*clack*", "NICE SHOT", "MY TURN"],
    hang_beer: ["*sip*", "CHEERS!"],
    hang_juke: ["*dancing*", "GOOD SONG"],
    ask: ["?!", "BOSS?"],
    talk: ["SO...", "HMM"],
    fixing: ["WAITING", "SMELLS GOOD"],
    stop: ["BUS?"],
    convinced: ["UH... OK"],
    angry: ["#@!"],
    thrown: ["HEY! WAIT!"],
    tossed: ["WHOA!"],
    walkoff: ["HMPH"],
    deliver: ["{id}, HERE YOU GO"],
    coming: ["COMING!"],
    gotit: ["GOT IT"],
    ring: ["DING!", "YOUR CALL!"],
    callover: ["{id}! OVER HERE"],
    listen: ["I SEE", "LET ME CHECK"],
    idle: ["*polish*"],
    cooking: ["*chop*", "*sizzle*"],
    orderup: ["ORDER UP!"],
    calledoff: ["CALLED OFF"],
    lure: ["HAPPY HOUR!"],
    hey: ["HEY, YOU!"],
    thisway: ["RIGHT THIS WAY"],
    stayout: ["AND STAY OUT!"],
    again: ["YOU AGAIN?"],
    flyers: ["FLYER?", "2 FOR 1!"],
    found: ["{n} NEW!"],
    nothing: ["NOTHING"],
    kick: ["*KICK*", "COME ON!!"],
    busask: ["YOUR OK?"],
    busgo: ["GO?"],
    busstamp: ["NEED A STAMP"],
    busci: ["CI..."],
  },
  say: {},
};

const SAY = {
  open: "Doors open.",
  calledOff: "{id}'s {cook} was called off and leaves without serving.",
  cookFix: "A {cook} starts on {id}'s fix.",
  cookTopic: "A {cook} starts on {id}.",
  cookInvestigate: "A {cook} starts investigating {id}.",
  orderUp: "{id}'s {cook} calls ORDER UP.",
  busLeaves: "Batch {n} is merged: the {bus} leaves for {prod}.",
  busArrivesPr: "Batch {n}'s {bus} pulls up: the batch PR (#{pr}) is {status}.",
  busArrives: "Batch {n}'s {bus} pulls up and starts boarding.",
  questionBack: "{id} comes back in: the orchestrator has a question about it.",
  nff: "{id} is NOT FULLY FIXED after the deploy: the {promoter} spots it on the {street} again and walks it back in.",
  recruited: "The {promoter} spotted {id} out on the {street} and is talking it into the {venue}.",
  taxiIn: "{id}: the {taxi} brings it in.",
  accepted: "{id} is accepted as is and takes the {taxi} home.",
  acceptedWalk: "{id} is accepted as is and heads out.",
  pushback: "{id} was pushed back: it gets thrown out.",
  done: "{id} is done here and heads out.",
  asking: "{id} needs YOUR decision: the {bartender} rings your bell.",
  talk: "The {bartender} calls {id} over to the {counter}.",
  fixing: "{id} is at the {counter} while a {cook} works on it.",
  dishWait: "{id} waits at the {counter} for its {dish}.",
  served: "{id}'s fix is done: it takes its {drink} back to the {tables}.",
  ready: "{id} is pushed: it walks out to the {stop}.",
  onBus: "{id} is in the batch: it gets on the {bus}.",
  offBus: "{id} gets off the {bus}.",
  taskAsks: "{label} asks you: {q}",
  taskWork: "{label}: {title}",
  taxiOut: "The {driver} goes to check its source for new items.",
};

const NAMES = {
  bartender: "BARTENDER (orchestrator)",
  cook: "COOK (fixer on {id})",
  promoter: "PROMOTER (watcher)",
  taxi: "TAXI (second watcher)",
  driver: "TAXI DRIVER (second watcher)",
  bus: "BUS (batch {n})",
};

const themed = (t) => ({ ...t, tour: t.tour ?? [], say: { ...SAY, ...(t.say ?? {}) }, names: { ...NAMES, ...(t.names ?? {}) }, words: { ...BAR.words, ...(t.words ?? {}) }, nouns: { ...BAR.nouns, ...(t.nouns ?? {}) } });

export const THEMES = [themed(BAR)];
export const themeIds = () => THEMES.map((t) => t.id);
export const registerTheme = (t) => { const x = themed(t); const i = THEMES.findIndex((y) => y.id === x.id); if (i >= 0) THEMES[i] = x; else THEMES.push(x); };

let current = THEMES[0];
export const theme = () => current;
export const setTheme = (id) => { current = THEMES.find((t) => t.id === id) ?? THEMES[0]; return current; };

const fill = (s, vars = {}) => s.replace(/\{(\w+)\}/g, (m, k) => (k in vars ? String(vars[k]) : current.nouns[k] ?? m));
export const tfill = (s, vars) => fill(s, vars);
export const tsay = (key, vars) => fill(current.say[key] ?? SAY[key] ?? key, vars);
export const tname = (key, vars) => fill(current.names[key] ?? NAMES[key] ?? key, vars);
export const tword = (key, r = Math.random, vars) => { const pool = current.words[key] ?? BAR.words[key] ?? [key]; return fill(pool[Math.floor(r() * pool.length) % pool.length], vars); };
export const alertWords = () => [...(current.words.angry ?? []), ...(current.words.kick ?? []), ...(current.words.ring ?? []), ...(current.words.busask ?? [])];
const STAGE_WORDS = {
  new: "new", waiting_on_user: "waiting on you", in_progress: "in progress", delegated: "delegated", done_local: "done locally",
  ready: "pushed", shipping: "shipping", shipped: "shipped", accepted: "accepted", rejected: "rejected", closed: "closed",
};
const plural = (w) => (/s$/i.test(w) ? w : /(x|z|ch|sh)$/i.test(w) ? `${w}es` : /[^aeiou]y$/i.test(w) ? `${w.slice(0, -1)}ies` : `${w}s`);
const kindsOf = (cfg, look) => Object.values(cfg?.kinds ?? {}).filter((k) => k?.label && (k.look === "a" ? "a" : "b") === look)
  .map((k) => (k.short ? `${plural(k.label)} (${k.short}…)` : plural(k.label))).join(" and ");
const watcher = (s) => (s?.name ? `the watcher "${s.name}"` : null);

export const guideVars = (cfg) => {
  const kinds = cfg?.kinds ?? {};
  const sources = cfg?.sources ?? [];
  const scout = sources.find((s) => kinds[s?.brings]?.look === "a");
  const courier = sources.find((s) => s && s !== scout);
  const label = cfg?.batches?.label || "batch";
  const repo = cfg?.batches?.pr_repo;
  return {
    kindA: kindsOf(cfg, "a") || "one item family",
    kindB: kindsOf(cfg, "b") || "the other family",
    batch: label,
    carrierWhat: cfg?.guide?.ship || (cfg?.batches ? `the ${label} PR${repo ? ` in ${repo}` : ""}` : "the batch PR"),
    scoutWho: watcher(scout) ?? "the first watcher in your config",
    courierWho: watcher(courier) ?? "the other watcher",
    orchestrator: cfg?.session?.name || "the orchestrator",
  };
};
const stageName = (cfg, st) => Object.values(cfg?.kinds ?? {}).map((k) => k?.stages?.[st]).find(Boolean) ?? STAGE_WORDS[st] ?? st.replace(/_/g, " ");
export const fillGuide = (s, cfg, vars = guideVars(cfg)) => String(s).replace(/\{(\w+)(?::(\w+))?\}/g, (m, k, arg) =>
  (k === "stage" && arg ? stageName(cfg, arg) : !arg && k in vars ? vars[k] : m));

export const tourSteps = (t, features, cfg) => {
  const vars = guideVars(cfg);
  const over = cfg?.guide?.steps ?? {};
  const steps = (t?.tour ?? []).filter((s) => !s.needs || features?.[s.needs] !== false)
    .map((s) => ({ ...s, title: fillGuide(s.title, cfg, vars), text: fillGuide(typeof over[s.key] === "string" ? over[s.key] : s.text, cfg, vars) }));
  const flow = typeof cfg?.guide?.flow === "string" ? cfg.guide.flow.trim() : "";
  if (!flow) return steps;
  const W = t?.world?.W ?? 224, H = t?.world?.H ?? 528;
  return [{ key: "project", rect: [0, 0, W, H], title: "THIS PROJECT", text: fillGuide(typeof over.project === "string" ? over.project : flow, cfg, vars) }, ...steps];
};
export const asset = (name) => `${current.dir}/sprites/${name}.svg`;
