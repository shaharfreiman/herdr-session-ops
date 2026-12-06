const dir = process.argv[2];
const themes = await import(`${dir}/sim/themes.js`);
await import(`${dir}/sim/themes/all.js`);

let pass = 0, fail = 0;
const expect = (label, got, want) => {
  const ok = JSON.stringify(got) === JSON.stringify(want);
  ok ? pass++ : fail++;
  if (!ok || process.env.VERBOSE) console.log(`${ok ? "PASS" : "FAIL"}  ${label}${ok ? "" : ` (got ${JSON.stringify(got)}, want ${JSON.stringify(want)})`}`);
};

const CFG = {
  name: "acme review",
  session: { role: "orchestrator", name: "the acme orchestrator" },
  kinds: {
    rc: { label: "Root cause", short: "RC", look: "a", stages: { ready: "pushed to main", accepted: "won't fix" } },
    comment: { label: "Review comment", short: "#", look: "b" },
  },
  batches: { label: "Deploy", pr_repo: "acme/deploy-config" },
  sources: [{ name: "pr watcher", brings: "comment", stale_min: 30 }, { name: "prod watcher", brings: "rc", stale_min: 30 }],
};
const FLOW = "A prod divergence becomes an RC, gets a fixer, and ships in the next deploy PR.";
const PARTS = ["carrier", "scout", "courier", "residents"];
const combos = Array.from({ length: 16 }, (_, m) => Object.fromEntries(PARTS.map((p, i) => [p, Boolean(m & (1 << i))])));
const unresolved = (steps) => steps.flatMap((s) => [s.title, s.text]).join(" ").match(/\{[\w:]+\}/g) ?? [];
const all = (steps) => steps.map((s) => s.text).join(" ");
const worlds = themes.THEMES.filter((t) => t.world);

expect("all five worlds have a tour", worlds.map((t) => t.id).sort(), ["bar", "critters", "hotel", "lab", "zoo"]);

for (const th of worlds) {
  const n = th.id;
  const keys = th.tour.map((s) => s.key);
  expect(`${n}: every step has a key`, keys.every((k) => typeof k === "string" && k), true);
  expect(`${n}: step keys are unique`, new Set(keys).size, keys.length);
  for (const cfg of [CFG, {}, null, { kinds: {} }, { guide: { flow: FLOW } }]) {
    for (const f of combos) {
      const steps = themes.tourSteps(th, f, cfg);
      expect(`${n}: no unresolved placeholders (${JSON.stringify(cfg)?.slice(0, 20)} ${JSON.stringify(f)})`, unresolved(steps), []);
    }
  }
  const full = themes.tourSteps(th, Object.fromEntries(PARTS.map((p) => [p, true])), CFG);
  const text = all(full);
  for (const want of ["Root causes (RC…)", "Review comments (#…)", "the acme orchestrator", "Deploy", "acme/deploy-config", "\"prod watcher\"", "\"pr watcher\"", "pushed to main"]) {
    expect(`${n}: tour text names ${want}`, text.includes(want), true);
  }
  expect(`${n}: without config.guide there is no THIS PROJECT step`, full.some((s) => s.title === "THIS PROJECT"), false);
  expect(`${n}: without config the tour is as long as the needs filter says`, themes.tourSteps(th, { carrier: true, scout: false, courier: false, residents: false }).length, th.tour.filter((s) => !s.needs || s.needs === "carrier").length);

  const withFlow = themes.tourSteps(th, { carrier: true }, { ...CFG, guide: { flow: FLOW } });
  expect(`${n}: with a flow, THIS PROJECT is first`, withFlow[0]?.title, "THIS PROJECT");
  expect(`${n}: THIS PROJECT shows the flow`, withFlow[0]?.text, FLOW);
  expect(`${n}: THIS PROJECT covers the whole map`, withFlow[0]?.rect, [0, 0, th.world.W, th.world.H]);
  expect(`${n}: with a flow the tour is one step longer`, withFlow.length, themes.tourSteps(th, { carrier: true }, CFG).length + 1);
  expect(`${n}: an empty flow adds no step`, themes.tourSteps(th, {}, { guide: { flow: "  " } }).length, themes.tourSteps(th, {}).length);

  const key = th.tour[1].key;
  const over = themes.tourSteps(th, {}, { ...CFG, guide: { steps: { [key]: "Here {orchestrator} decides." } } });
  expect(`${n}: a step override replaces its text by key`, over.find((s) => s.key === key)?.text, "Here the acme orchestrator decides.");
  expect(`${n}: a step override keeps the title`, over.find((s) => s.key === key)?.title, th.tour[1].title);
  expect(`${n}: other steps are untouched by an override`, over.filter((s) => s.key !== key).map((s) => s.text), themes.tourSteps(th, {}, CFG).filter((s) => s.key !== key).map((s) => s.text));

  const bare = all(themes.tourSteps(th, Object.fromEntries(PARTS.map((p) => [p, true])), {}));
  for (const want of ["one item family", "the orchestrator", "the first watcher in your config", "the other watcher", "the batch PR"]) {
    expect(`${n}: fallback keeps the generic "${want}"`, bare.includes(want), true);
  }
}

const vars = themes.guideVars;
expect("kindA joins labels with their short prefix", vars(CFG).kindA, "Root causes (RC…)");
expect("kindB falls back to the default look", vars({ kinds: { x: { label: "Bug", short: "B" } } }).kindB, "Bugs (B…)");
expect("kind without a short prefix is just its label", vars({ kinds: { x: { label: "Comments", look: "a" } } }).kindA, "Comments");
expect("two kinds of one look are joined", vars({ kinds: { a: { label: "Bug", short: "B", look: "a" }, b: { label: "Crash", look: "a" } } }).kindA, "Bugs (B…) and Crashes");
expect("stage uses the config's display name", themes.fillGuide("{stage:accepted}", CFG), "won't fix");
expect("stage falls back to plain English", themes.fillGuide("{stage:waiting_on_user}", CFG), "waiting on you");
expect("unknown stage falls back to its words", themes.fillGuide("{stage:done_local}", {}), "done locally");
expect("batch label", themes.fillGuide("{batch}", CFG), "Deploy");
expect("batch fallback", themes.fillGuide("{batch}", {}), "batch");
expect("carrierWhat from pr_repo", themes.fillGuide("{carrierWhat}", CFG), "the Deploy PR in acme/deploy-config");
expect("carrierWhat from guide.ship", themes.fillGuide("{carrierWhat}", { ...CFG, guide: { ship: "the release tag" } }), "the release tag");
expect("carrierWhat fallback", themes.fillGuide("{carrierWhat}", {}), "the batch PR");
expect("scout is the source bringing look a", themes.fillGuide("{scoutWho}", CFG), "the watcher \"prod watcher\"");
expect("courier is the other source", themes.fillGuide("{courierWho}", CFG), "the watcher \"pr watcher\"");
expect("scout fallback", themes.fillGuide("{scoutWho}", {}), "the first watcher in your config");
expect("courier fallback", themes.fillGuide("{courierWho}", {}), "the other watcher");
expect("orchestrator fallback", themes.fillGuide("{orchestrator}", { session: { role: "orchestrator" } }), "the orchestrator");
expect("unknown placeholders are left alone", themes.fillGuide("{nope}", CFG), "{nope}");

console.log(`\n${pass} passed, ${fail} failed`);
process.exit(fail ? 1 : 0);
