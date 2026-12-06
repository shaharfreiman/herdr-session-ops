const dir = process.argv[2];
const { register } = await import("node:module");
register(new URL("./host/hooks.mjs", import.meta.url));
const { THEMES, setTheme } = await import(`${dir}/sim/themes.js`);
await import(`${dir}/sim/themes/all.js`);
const { WorldEngine } = await import(`${dir}/sim/stage/engine.js`);
const { busControls } = await import(`${dir}/sim/render.js`);

let fail = 0;
const pr = { number: 41, state: "OPEN", status: "mergeable" };
const view = { load: () => ({ 41: true }), save() {}, carrierKey: () => "41", busy: {}, outcome: {}, goAction: () => null };

for (const th of THEMES.filter((t) => t.world)) {
  setTheme(th.id);
  const eng = new WorldEngine(th.world, 5e6);
  const K = th.world.spots.carrier.park;
  for (const s of [1.2, 2.2, 3]) {
    const sceneW = eng.W * s, sceneH = eng.H * s;
    const root = busControls(view, s, { x: K.x, y: K.y, batch: "1" }, pr, sceneW, sceneH).__node;
    const PW = root.children[0].__node.style.w;
    const left = root.style.left, top = root.style.top;
    const ok = left >= 4 && left + PW <= sceneW - 4 && top >= 0;
    if (!ok) fail++;
    console.log(`${ok ? "PASS" : "FAIL"}  ${th.id} s=${s} panel left=${left.toFixed(1)} width=${PW} scene=${sceneW.toFixed(1)}`);
  }
}

const panel = busControls({ ...view, config: { batches: { label: "A VERY LONG CARRIER LABEL THAT WOULD PUSH THE CLOSE BUTTON" } } }, 1.2, { x: 10, y: 40, batch: "12345" }, { ...pr, status: "checks running" }, 200, 300).__node.children[0].__node;
const [title, close] = panel.children[0].__node.children.map((c) => c.__node);
const status = panel.children[1]?.__node;
const header = title.style.min_w === 0 && title.style.truncate === true && close.style.flex_none === true && close.children.includes("✕")
  && !String(title.children[0]).includes("checks running") && String(status?.children[0]).includes("checks running");
if (!header) fail++;
console.log(`${header ? "PASS" : "FAIL"}  carrier header truncates its title and keeps ✕, status on its own line`);
process.exit(fail ? 1 : 0);
