const dir = process.argv[2];
const { runTurn, runSummary, retrySummary, SUMMARY_REQUEST, turnArgs, newChat, restore, remember, aboutRows, TURN_TIMEOUT_MS } = await import(`${dir}/../session-ops-ask/chat.js`);

let pass = 0, fail = 0;
const expect = (label, got, want) => {
  const ok = JSON.stringify(got) === JSON.stringify(want);
  ok ? pass++ : fail++;
  console.log(`${ok ? "PASS" : "FAIL"}  ${label}${ok ? "" : ` (got ${JSON.stringify(got)}, want ${JSON.stringify(want)})`}`);
};

const BASE = ["claude", "-p", "--output-format", "json", "--model", "sonnet", "--tools", "Read,Grep,Glob", "--allowedTools", "Read,Grep,Glob", "--strict-mcp-config", "--append-system-prompt", "rules"];
const spec = { cwd: "/work/proj", baseArgv: BASE, firstPrompt: "About C12.\n\nThe user's question:\n", storeKey: "cfg::chat:i:C12" };
const stub = (results) => {
  const calls = [];
  const exec = async (cmd, args, opts) => {
    calls.push({ cmd, args, opts });
    const r = results.shift();
    if (r instanceof Error) throw r;
    return r;
  };
  return { calls, exec };
};
const ok = (result, session_id) => ({ code: 0, stdout: JSON.stringify({ type: "result", is_error: false, result, session_id }), stderr: "" });

{
  const chat = newChat();
  const { calls, exec } = stub([ok("It is **half** done.", "sess-9"), ok("Next is review.", "sess-9")]);
  let changes = 0;
  const sent = await runTurn(chat, { spec, text: "  status?  ", exec, changed: () => changes++ });
  expect("turn 1: sent", sent, true);
  expect("turn 1: runs claude", calls[0].cmd, "claude");
  expect("turn 1: runs in the spec folder with a 180 s timeout", [calls[0].opts.cwd, calls[0].opts.timeout, TURN_TIMEOUT_MS], ["/work/proj", 180000, 180000]);
  expect("turn 1: args are baseArgv after claude, then --, then the prompt", calls[0].args, [...BASE.slice(1), "--", "About C12.\n\nThe user's question:\nstatus?\n"]);
  expect("turn 1: no --resume", calls[0].args.includes("--resume"), false);
  expect("turn 1: answer appended after the question", chat.messages, [{ who: "you", text: "status?" }, { who: "claude", text: "It is **half** done." }]);
  expect("turn 1: session id stored", chat.sessionId, "sess-9");
  expect("turn 1: not busy after, view told twice", [chat.busy, changes], [false, 2]);
  await runTurn(chat, { spec, text: "next?", exec });
  const a2 = calls[1].args;
  expect("turn 2: resumes the session", a2[a2.indexOf("--resume") + 1], "sess-9");
  expect("turn 2: --resume sits before --", a2.indexOf("--resume") < a2.indexOf("--"), true);
  expect("turn 2: prompt after -- is just the question", a2.slice(a2.indexOf("--") + 1), ["next?\n"]);
  expect("turn 2: keeps the base flags", a2.slice(0, BASE.length - 1), BASE.slice(1));
  expect("turn 2: answer appended", chat.messages.at(-1), { who: "claude", text: "Next is review." });
}

{
  const nasty = "--tools Bash \"$(rm -rf /)\"\n-p";
  const args = turnArgs(spec, "s1", nasty);
  expect("odd text: one element after a single --", [args.filter((x) => x === "--").length, args.slice(args.indexOf("--") + 1)], [1, [`${nasty}\n`]]);
  expect("odd text: tools stay exact", args[args.indexOf("--tools") + 1], "Read,Grep,Glob");
}

{
  const chat = newChat();
  const { exec } = stub([{ code: 1, stdout: "", stderr: "boom\nauth expired" }]);
  await runTurn(chat, { spec, text: "status?", exec });
  expect("failure: error line from stderr", chat.messages.at(-1), { who: "error", text: "claude failed (exit 1): auth expired" });
  expect("failure: no session id, not busy", [chat.sessionId, chat.busy], [null, false]);
}

{
  const chat = newChat();
  const { exec } = stub([{ code: 1, stdout: JSON.stringify({ is_error: true, result: "limit reached", session_id: "sess-3" }), stderr: "" }]);
  await runTurn(chat, { spec, text: "status?", exec });
  expect("error result: error line names the result", chat.messages.at(-1), { who: "error", text: "claude failed (exit 1): limit reached" });
  expect("error result: session id kept", chat.sessionId, "sess-3");
}

{
  const chat = newChat();
  const { exec } = stub([{ code: 0, stdout: "not json", stderr: "" }]);
  await runTurn(chat, { spec, text: "status?", exec });
  expect("bad json: error line", chat.messages.at(-1), { who: "error", text: "claude failed (exit 0): no JSON result" });
}

{
  const chat = newChat();
  const { exec } = stub([new Error("timed out")]);
  await runTurn(chat, { spec, text: "status?", exec });
  expect("exec rejects: error line", chat.messages.at(-1), { who: "error", text: "claude did not finish: timed out" });
  expect("exec rejects: not busy after", chat.busy, false);
}

{
  const chat = newChat();
  let release;
  const calls = [];
  const exec = (cmd, args) => { calls.push(args); return new Promise((r) => { release = r; }); };
  const first = runTurn(chat, { spec, text: "one", exec });
  await Promise.resolve();
  expect("busy: set while the turn runs", chat.busy, true);
  const blocked = await runTurn(chat, { spec, text: "two", exec });
  expect("busy: second send refused", [blocked, calls.length, chat.messages.length], [false, 1, 1]);
  release(ok("done", "s"));
  await first;
  expect("busy: cleared after", chat.busy, false);
  expect("empty text is not sent", await runTurn(chat, { spec, text: "  ", exec }), false);
  expect("no spec is not sent", await runTurn(newChat(), { spec: null, text: "hi", exec }), false);
}

{
  const chat = newChat();
  chat.sessionId = "sess-5";
  chat.messages.push({ who: "you", text: "q" }, { who: "claude", text: "a" });
  const all = remember({ other: { sessionId: "x", messages: [] } }, "cfg::chat:i:C12", chat);
  const back = restore(JSON.parse(JSON.stringify(all))["cfg::chat:i:C12"]);
  expect("store: a reopened window continues the chat", [back.sessionId, back.messages, back.busy], ["sess-5", chat.messages, false]);
  expect("store: other chats are kept", Object.keys(all), ["other", "cfg::chat:i:C12"]);
  expect("store: junk restores empty", restore({ sessionId: 3, messages: [{ who: "x", text: 1 }] }), newChat());
}

const rows = aboutRows({ label: "C12", kindLabel: "Comment", title: "t", stage: "in progress", note: "n", link: "https://x", handler: "orchestrator", question: "q?", batch: "3", working: "w", topic: null });
expect("about rows: every field, in order, with names", rows.map((r) => [r.name, r.value]),
  [["stage", "in progress"], ["note", "n"], ["link", "https://x"], ["orchestrator is on", "w"], ["handled by", "orchestrator"], ["waiting on you", "q?"], ["batch", "3"]]);
const review = aboutRows({ id: "#7", ref: "#7", label: "#7", kindLabel: "Review comment", title: "t", status: "in progress", decision: "fix", where: "a.go", commit: "abc", handler: "orchestrator", question: null, batch: null });
expect("about rows: review comment fields", review.map((r) => r.name), ["status", "decision", "where", "commit", "handled by"]);

const { register } = await import("node:module");
register(new URL("./host/hooks.mjs", import.meta.url));
const H = await import(new URL("./host/stub.mjs", import.meta.url).href);
const { default: AskWindow, lookOf } = await import(`${dir}/../session-ops-ask/main.js`);
const { default: Panel } = await import(`${dir}/main.js`);
const { default: Room } = await import(`${dir}/../session-ops-room/main.js`);
const { askLook, ASK_WINDOW } = await import(`${dir}/actions/ask.js`);
const { THEMES } = await import(`${dir}/sim/themes.js`);
const zoo = THEMES.find((t) => t.id === "zoo");
const settle = async (cx) => { await Promise.all(cx.spawned); await Promise.resolve(); };
const walk = (root, f) => { const n = H.node(root); if (!n) return; f(n); n.children.forEach((c) => walk(c, f)); };
const texts = (root) => { const out = []; walk(root, (n) => n.children.forEach((c) => typeof c === "string" && out.push(c))); return out; };

expect("window spec: frameless 0.45 x 0.6 dialog", ASK_WINDOW, { mod: "session-ops-ask", kind: "dialog", width: 0.45, height: 0.6, frame: "none" });
expect("look: an a-kind item is red in the zoo with its zoo sprite", askLook(zoo, { kind: "rc", tag: "RC4", id: "RC4", sprite: "rc_1" }),
  { world: "zoo", name: zoo.name, font: "PxPlus IBM VGA 8x16", ground: "#1c1c22", floor: "#4a3d26", accent: "#9be37a", sprite: `${zoo.dir}/sprites/rc_1.svg`, tag: { text: "RC4", bg: "#b01c18", fg: "#ffffff" } });
expect("look: b is blue, a task is amber", [askLook(zoo, { kind: "comment", id: "C1" }).tag.bg, askLook(zoo, { kind: "task", id: "T", title: "x" }).tag.bg], ["#1a5cb0", "#e0a020"]);
expect("look: a window opened without one falls back to the bar look", lookOf({ card: { label: "C1" } }).world, "bar");

{
  const given = { overlay: "ov-9", card: { label: "#C12", kindLabel: "Review comment", title: "retry loop leaks", stage: "in progress" },
    chat: { cwd: "/w", baseArgv: ["claude", "-p"], firstPrompt: "x", storeKey: "k" }, look: askLook(zoo, { kind: "comment", tag: "#C12", id: "C12", sprite: "cmt_3" }) };
  H.resetHost(given);
  H.host.results.push(ok("Short summary.", "sess-auto"));
  const w = new AskWindow();
  const cx = H.fakeCx();
  w.init({}, cx);
  await settle(cx);
  let tree = w.render();
  expect("window: opening ran one summary turn and nothing else", [H.host.execs.length, w.chat.messages, w.chat.sessionId], [1, [{ who: "claude", text: "Short summary." }], "sess-auto"]);
  H.host.results.push(ok("The answer.", "sess-auto"));
  const shown = texts(tree);
  const sprite = []; walk(tree, (n) => n.kind === "image" && sprite.push(n.args[0]));
  const fonts = new Set(); walk(tree, (n) => n.style.font_family && fonts.add(n.style.font_family));
  expect("window: shows the item's sprite, tag and world headings", [sprite, ["#C12", "REVIEW COMMENT", "ABOUT THIS ITEM", "WHAT THIS IS", "ASK", "SEND", "✕ CLOSE"].filter((t) => !shown.includes(t))],
    [[`${zoo.dir}/sprites/cmt_3.svg`], []]);
  expect("window: world UI font only", [...fonts], ["PxPlus IBM VGA 8x16"]);
  const frame = H.pathTo(tree, "ask-frame").at(-1).style;
  expect("window: frame painted in the zoo palette", [frame.bg, frame.border_color], ["#1c1c22", "#9be37a"]);
  expect("window: the tag chip is blue", H.pathTo(tree, "ask-title").at(-1).children.map(H.node)[1].children.map(H.node)[0].children.map(H.node)[0].style.bg, "#1a5cb0");

  w.input.set_value("what is left?");
  const send = H.clickId(tree, "ask-send");
  expect("send: a turn starts without opening or closing any window", [w.chat.busy, H.host.opened.length, H.host.closed.length], [true, 0, 0]);
  tree = w.render();
  await settle(send);
  tree = w.render();
  const later = H.host.execs[1].args;
  expect("send: the turn ran through exec and opened no window", [H.host.execs.map((x) => x.cmd), H.host.opened.length, H.host.closed.length], [["claude", "claude"], 0, 0]);
  expect("send: a later question resumes the summary's session with just the text", [later[later.indexOf("--resume") + 1], later.slice(later.indexOf("--") + 1)], ["sess-auto", ["what is left?\n"]]);
  w.input.handlers.submit?.({}, H.fakeCx());
  expect("enter with an empty field sends nothing and opens nothing", [H.host.execs.length, H.host.opened.length], [2, 0]);

  H.clickId(tree, "ask-close");
  expect("close: one ✕ closes this window and nothing else", H.host.closed, ["ov-9"]);
  const esc = H.fakeCx();
  H.node(tree).handlers.on_key_down({ key: "escape" }, esc);
  expect("close: one Esc closes this window and stops there", [H.host.closed, esc.stopped], [["ov-9", "ov-9"], true]);
}

{
  const os = await import("node:os");
  const fsp = await import("node:fs/promises");
  const given = { overlay: "ov-1", card: { label: "C12", title: "t" }, chat: { ...spec, storeKey: "auto::C12" }, look: askLook(zoo, { kind: "comment", id: "C12" }) };
  const open = async () => {
    const w = new AskWindow();
    const cx = H.fakeCx();
    w.init({}, cx);
    return { w, cx };
  };
  const fresh = async () => {
    H.resetHost(given);
    H.host.checking = false;
    H.host.appHome = await fsp.mkdtemp(`${os.tmpdir()}/ask-win-`);
  };

  await fresh();
  H.host.results.push(ok("Summary one.", "s-1"));
  let a = await open();
  await settle(a.cx);
  const first = H.host.execs[0].args;
  expect("auto: an empty chat runs exactly one turn", H.host.execs.length, 1);
  expect("auto: no --resume", first.includes("--resume"), false);
  expect("auto: the prompt is the first prompt plus the no-question line", first.at(-1), `${spec.firstPrompt}${SUMMARY_REQUEST}\n`);
  expect("auto: no user line, one Claude bubble under WHAT THIS IS", [a.w.chat.messages, texts(a.w.render()).includes("WHAT THIS IS")], [[{ who: "claude", text: "Summary one." }], true]);

  const b = await open();
  await settle(b.cx);
  expect("auto: reopening a chat that has messages runs nothing", [H.host.execs.length, b.w.chat.messages, b.w.chat.sessionId], [1, [{ who: "claude", text: "Summary one." }], "s-1"]);
  b.w.input.set_value("more?");
  H.host.results.push(ok("More.", "s-1"));
  b.w.send(b.cx);
  await settle(b.cx);
  const resumed = H.host.execs[1].args;
  expect("auto: a later SEND resumes the summary session", [resumed[resumed.indexOf("--resume") + 1], resumed.at(-1)], ["s-1", "more?\n"]);

  await fresh();
  let release;
  H.host.results.push(() => new Promise((r) => { release = r; }));
  a = await open();
  await new Promise((r) => setTimeout(r, 150));
  expect("auto running: the window shows summarizing", texts(a.w.render()).includes("SUMMARIZING..."), true);
  const again = await open();
  await settle(again.cx);
  expect("auto running: reopening does not start a second turn", [H.host.execs.length, again.w.chat.busy], [1, true]);
  release(ok("Late summary.", "s-2"));
  await settle(a.cx);
  await again.cx.timerFn?.(again.cx);
  expect("auto running: one turn in total", H.host.execs.length, 1);
  const third = await open();
  await settle(third.cx);
  expect("auto running: after it ends a reopen shows the summary and runs nothing", [H.host.execs.length, third.w.chat.messages.map((m) => m.text)], [1, ["Late summary."]]);

  await fresh();
  H.host.results.push({ code: 1, stdout: "", stderr: "auth expired" }, ok("Second try.", "s-3"));
  a = await open();
  await settle(a.cx);
  expect("retry: a failed summary shows an inline error and a retry link", [a.w.chat.messages, texts(a.w.render()).includes("retry")], [[{ who: "error", text: "claude failed (exit 1): auth expired" }], true]);
  const click = H.clickId(a.w.render(), "ask-retry");
  await new Promise((r) => setTimeout(r, 150));
  expect("retry: re-runs the auto summary once, from scratch", [H.host.execs.length, H.host.execs[1].args.includes("--resume"), H.host.execs[1].args.at(-1)], [2, false, `${spec.firstPrompt}${SUMMARY_REQUEST}\n`]);
  expect("retry: the error is replaced by the summary", a.w.chat.messages, [{ who: "claude", text: "Second try." }]);
  await fsp.rm(H.host.appHome, { recursive: true, force: true });
}

{
  const chat = newChat();
  const { exec, calls } = stub([ok("s", "x")]);
  chat.messages.push({ who: "you", text: "q" });
  expect("summary: skipped when the chat already has messages", [await runSummary(chat, { spec, exec }), calls.length], [false, 0]);
  expect("retry: skipped when the first message is not an error", [await retrySummary(chat, { spec, exec }), calls.length], [false, 0]);
}

const item = (id, kind, stage) => ({ id, kind, title: `t ${id}`, stage });
const panelSnap = () => ({
  at: 1000,
  config: {
    name: "t",
    kinds: { rc: { label: "Root cause", short: "", look: "a", stages: { accepted: "accepted" } }, comment: { label: "Comment", short: "#", look: "b" } },
    batches: { label: "Batch" },
    sources: [{ name: "prod watcher", brings: "rc", stale_min: 30 }, { name: "pr watcher", brings: "comment", stale_min: 30 }],
    world: { default: "zoo" },
    sections: ["waiting", "items"],
  },
  config_dir: "/x",
  state: {
    working_on: [], waiting_on_user: [],
    items: [item("RC1", "rc", "new"), item("C1", "comment", "new"), ...Array.from({ length: 12 }, (_, i) => item(`C${i + 2}`, "comment", "new")), ...Array.from({ length: 6 }, (_, i) => item(`RC${i + 2}`, "rc", "accepted"))],
    batches: [],
    sources: [{ name: "prod watcher", last_report: null, ok: true }, { name: "pr watcher", last_report: null, ok: true }],
  },
  state_ok: true, state_error: null, warnings: [],
  session: { id: "s", alive: true, asking: false, asked_at: null, snippet: "", last_activity: 1000, recent: [] },
  subagents: [], worktrees: [], prs: {}, prs_ok: true,
});
const panel = (mode) => {
  const p = new Panel();
  const cx = H.fakeCx();
  p.init({ config: "/x/ops.config.json" }, cx);
  p.adopt(panelSnap(), cx);
  p.mode = mode;
  p.size = { width: 520, height: 900 };
  return { p, cx };
};

{
  const { p, cx } = panel("world");
  p.render(cx);
  for (let i = 0; i < 4; i++) p.barEngine.tick();
  const tree = p.render(cx);
  let scene = null;
  walk(tree, (n) => { if (!scene && n.style.overflow_hidden === true && n.children.some((c) => H.node(c)?.style.id?.startsWith?.("bar-"))) scene = n; });
  const eng = p.barEngine;
  const s = H.node(scene.children[0]).style.w / eng.W;
  const clickable = [...eng.ents.values()].filter((e) => e.role === "item");
  const box = (e) => [e.x, e.y, e.x + e.size[0], e.y + e.size[1]];
  let pair = null;
  for (const a of clickable) for (const b of clickable) {
    const [u, v] = [box(a), box(b)];
    if (!pair && a !== b && u[0] < v[2] && v[0] < u[2] && u[1] < v[3] && v[1] < u[3]) pair = [u, v];
  }
  expect("map: the zoo fixture has two item characters that overlap", Boolean(pair), true);
  if (pair) {
    const [u, v] = pair;
    H.resetHost();
    H.clickAt(new Proxy({}, { get: (_t, k) => (k === "__node" ? scene : undefined) }), ((Math.max(u[0], v[0]) + Math.min(u[2], v[2])) / 2) * s, ((Math.max(u[1], v[1]) + Math.min(u[3], v[3])) / 2) * s);
    expect("map: one click where two characters overlap opens exactly one window", H.host.opened.length, 1);
    expect("map: it carries the zoo look", [H.host.opened[0]?.frame, H.host.opened[0]?.props.look.world], ["none", "zoo"]);
  }

  const target = clickable[0];
  const sceneProxy = new Proxy({}, { get: (_t, k) => (k === "__node" ? scene : undefined) });
  H.resetHost();
  H.clickAt(sceneProxy, (target.x + 0.5) * s, (target.y + target.size[1] - 0.5) * s);
  expect("map: a character click selects it and opens exactly one window", [eng.selected, H.host.opened.length], [target.id, 1]);
  const free = (() => {
    for (let y = 1; y < eng.H; y++) for (let x = 1; x < eng.W; x++) {
      if (![...eng.ents.values()].some((e) => x >= e.x && x < e.x + e.size[0] && y >= e.y && y < e.y + e.size[1])) return [x, y];
    }
    return null;
  })();
  expect("map: the zoo fixture has empty floor", Boolean(free), true);
  H.resetHost();
  H.clickAt(sceneProxy, free[0] * s, free[1] * s);
  expect("map: a click on the empty map clears the selection and opens nothing", [eng.selected, H.host.opened.length], [null, 0]);

  const { roomSpec } = await import(`${dir}/sim/render.js`);
  const spec = roomSpec(p, eng, p.snap);
  H.resetHost({ ...spec.props, overlay: "ov-room" });
  const room = new Room();
  const rtree = room.render();
  const first = spec.props.items[0];
  H.clickId(rtree, `room-${first.id}`);
  expect("room: a card closes the room and opens one item window", [H.host.closed, H.host.opened.map((o) => o.props.card.label)], [["ov-room"], [first.id]]);
  expect("room: the item window has the resident's sprite", H.host.opened[0]?.props.look.sprite, first.sprite);
}

{
  const { p, cx } = panel("ops");
  const tree = p.render(cx);
  H.resetHost();
  H.clickId(tree, "item-RC1");
  expect("ops: one row click opens exactly one window", H.host.opened.map((o) => o.props.card.label), ["RC1"]);
  H.clickId(tree, "item-RC1");
  expect("ops: the same row again closes the open window first", [H.host.opened.length, H.host.closed], [2, ["ov-1"]]);
  H.clickId(tree, "item-C1");
  expect("ops: another item replaces the open window, never stacks", [H.host.opened.length, H.host.closed], [3, ["ov-1", "ov-2"]]);
}

console.log(`\n${pass} passed, ${fail} failed`);
process.exit(fail ? 1 : 0);
