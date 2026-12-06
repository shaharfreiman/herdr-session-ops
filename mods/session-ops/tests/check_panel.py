import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.dirname(HERE)
ASK_MOD = os.path.join(os.path.dirname(MOD), "session-ops-ask")
ROOM_MOD = os.path.join(os.path.dirname(MOD), "session-ops-room")
FIX = os.path.join(HERE, "fixtures")
sys.path.insert(0, MOD)
import collect

PRS = {
    "41": {"state": "OPEN", "mergeable": "MERGEABLE", "checks": {"passed": 3, "failed": 0, "running": 0}, "conflicts": False, "url": "https://example.com/41"},
    "40": {"state": "MERGED", "mergeable": "UNKNOWN", "checks": {"passed": 3, "failed": 0, "running": 0}, "conflicts": False, "url": "https://example.com/40"},
}
ALL_TITLES = ["WAITING ON YOU", "WORKING ON", "BATCHES", "ITEMS", "SESSIONS", "SOURCES", "ACTIONS"]

CASES = [
    ("min", "config-min.json", "ops", ["WAITING ON YOU", "ITEMS"], ["▸ RULES · 1 ISSUE"]),
    ("full", "config-full.json", "ops", ALL_TITLES, ["Merge", "Nudge", "stale", "PR ready to merge"]),
    ("full-world", "config-full.json", "world", [], []),
    ("min-world", "config-min.json", "world", [], ["▸ RULES · 1 ISSUE"]),
    ("full-degraded", "config-full.json", "ops", ALL_TITLES, ["state unreadable since", "GitHub query failed", "PR ready to merge", "retry loop leaks"]),
    ("full-unsafe", "config-full.json", "ops", ALL_TITLES, ["Merge (blocked: {pr} is", "Merge · Batch 3 (blocked: {pr} is"]),
]

TWO_VIEWS = """import Panel from "./panel.js";
import { div } from "gpui-kit";
import { theme } from "./sim/themes.js";
const A = %s;
const B = %s;
export default class extends Panel {
  init(_props, cx) {
    super.init({ config: A[0].config_dir + "/config-min.json" }, cx);
    this.mode = "world";
    for (const s of A) this.adopt(s, cx);
    this.other = new Panel();
    this.other.init({ config: B[0].config_dir + "/config-full.json" }, cx);
    this.other.mode = "world";
    for (const s of B) this.other.adopt(s, cx);
  }
  render(cx) {
    const seen = [];
    super.render(cx);
    seen.push(theme().id);
    this.other.render(cx);
    seen.push(theme().id);
    const again = super.render(cx);
    seen.push(theme().id);
    this.other.render(cx);
    seen.push(theme().id);
    return div().child(`THEMES ${seen.join(",")}`).child(again);
  }
}
"""

WRAPPER = """import Panel from "./panel.js";
const SNAPS = %s;
export default class extends Panel {
  init(_props, cx) {
    super.init({ config: SNAPS[0].config_dir + "/%s" }, cx);
    this.mode = "%s";
    for (const s of SNAPS) this.adopt(s, cx);
  }
}
"""


RULES_OPEN = """import Panel from "./panel.js";
import { div } from "gpui-kit";
const SNAPS = %s;
export default class extends Panel {
  init(_props, cx) {
    super.init({ config: SNAPS[0].config_dir + "/config-min.json" }, cx);
    for (const s of SNAPS) this.adopt(s, cx);
    this.rulesOpen = true;
  }
  render(cx) {
    this.mode = "world";
    const world = super.render(cx);
    this.mode = "ops";
    return div().child(world).child(super.render(cx));
  }
}
"""


SIM_OPEN = """import Panel from "./panel.js";
import { div } from "gpui-kit";
import { auditWorld } from "./sim/render.js";
const SNAPS = %s;
export default class extends Panel {
  init(_props, cx) {
    super.init({ config: SNAPS[0].config_dir + "/config-full.json" }, cx);
    for (const s of SNAPS) this.adopt(s, cx);
  }
  render(cx) {
    this.mode = "world";
    super.render(cx);
    for (let t = 0; t <= 20000; t += 1000) auditWorld(this, 1e9 + t);
    const before = (this.simIssues ?? []).length;
    this.barEngine.world.items.set("Z9", { id: "Z9", label: "#Z9", kind: "comment", title: "x", stage: "line", target: "line" });
    for (let t = 21000; t <= 40000; t += 1000) auditWorld(this, 1e9 + t);
    this.simOpen = true;
    const world = super.render(cx);
    this.mode = "ops";
    return div().child(`SIMCLEAN ${before}`).child(world).child(super.render(cx));
  }
}
"""


MOVE = """import Panel from "./panel.js";
import { div } from "gpui-kit";
const SNAPS = %s;
export default class extends Panel {
  init(_props, cx) {
    super.init({ config: SNAPS[0].config_dir + "/config-min.json" }, cx);
    for (const s of SNAPS) this.adopt(s, cx);
    this.ownPane = () => "pane-7";
  }
  render(cx) {
    const calls = [];
    this.movePanel("left", (name, args) => calls.push([name, args]));
    this.movePanel("right", (name, args) => calls.push([name, args]));
    this.movePanel("left", () => { throw new Error("no neighbour"); });
    const own = (given, list) => Panel.prototype.ownPane.call(this, given, list, "t1");
    const p = (pane, tab, focused, mod = "session-ops") => ({ pane, tab, focused, mod });
    const picks = [
      own("pane-9", []),
      own(null, [p("a", "t1", true)]),
      own(null, [p("a", "t1", false)]),
      own(null, [p("a", "t1", true), p("b", "t1", false)]),
      own(null, [p("a", "t1", true), p("b", "t2", true)]),
      own(null, [p("a", "t1", true, "other")]),
    ];
    const blind = [];
    this.ownPane = () => null;
    this.movePanel("left", (name, args) => blind.push([name, args]));
    return div().child(`SWAPS ${JSON.stringify(calls)}`).child(`PICKS ${JSON.stringify(picks)}`).child(`BLIND ${JSON.stringify(blind)}`).child(super.render(cx));
  }
}
"""


CLICK = """import Panel from "./panel.js";
import { div } from "gpui-kit";
import { pickEntity } from "./sim/render.js";
const SNAPS = %s;
export default class extends Panel {
  init(_props, cx) {
    super.init({ config: SNAPS[0].config_dir + "/config-full.json" }, cx);
    for (const s of SNAPS) this.adopt(s, cx);
    this.opened = [];
    this.closed = [];
    this.clicks = {};
  }
  openItem(ref) {
    return super.openItem(ref, (spec) => { this.opened.push(spec); return `ov-${this.opened.length}`; }, (id) => { this.closed.push(id); });
  }
  row(t, id, onClick) {
    if (onClick) this.clicks[id] = onClick;
    return super.row(t, id, onClick);
  }
  render(cx) {
    const fake = { notify() {}, stop_propagation() { this.stopped = true; } };
    this.mode = "ops";
    const ops = super.render(cx);
    this.clicks["item-C12"]?.({}, fake);
    this.clicks["wait-0"]?.({}, fake);
    this.mode = "world";
    super.render(cx);
    const eng = this.barEngine;
    const e = eng.ents.get("C12");
    fake.stopped = false;
    if (e) pickEntity(this, eng, e, false, fake);
    this.closed.push(`map-stopped:${fake.stopped}`);
    this.mode = "ops";
    const seen = this.opened.map((o) => ({ mod: o.mod, kind: o.kind, width: o.width, height: o.height, frame: o.frame, label: o.props.card.label,
      stage: o.props.card.stage, handler: o.props.card.handler, question: o.props.card.question ?? null, cwd: o.props.chat.cwd,
      store: o.props.chat.storeKey, claude: o.props.chat.baseArgv[0], first: o.props.chat.firstPrompt.endsWith("The user's question:\\n") }));
    return div().child(`OPENED ${JSON.stringify(seen)}`).child(`CLOSED ${JSON.stringify(this.closed)}`).child(`SELECTED ${eng.selected}`).child(ops);
  }
}
"""


WINDOW = """import Window from "./window.js";
import { div } from "gpui-kit";
const GIVEN = %s;
export default class extends Window {
  given() {
    return GIVEN;
  }
  init(props, cx) {
    super.init(props, cx);
    this.chat.messages.push({ who: "you", text: "what is left?" }, { who: "claude", text: "Only **the review** is left." }, { who: "error", text: "claude failed (exit 1): auth expired" });
    this.chat.busy = true;
    this.loaded = true;
  }
}
"""


ROOM = """import Panel from "./panel.js";
import { div } from "gpui-kit";
import { roomSpec } from "./sim/render.js";
const SNAPS = %s;
export default class extends Panel {
  init(_props, cx) {
    super.init({ config: SNAPS[0].config_dir + "/config-full.json" }, cx);
    for (const s of SNAPS) this.adopt(s, cx);
    this.mode = "world";
  }
  render(cx) {
    const out = super.render(cx);
    const spec = roomSpec(this, this.barEngine, this.snap);
    const seen = spec && { mod: spec.mod, kind: spec.kind, width: spec.width, height: spec.height, title: spec.props.title,
      items: spec.props.items.map((i) => [i.id, i.title, i.color, i.open?.mod ?? null, i.open?.props.card.label ?? null]) };
    return div().child(`ROOM ${JSON.stringify(seen)}`).child(out);
  }
}
"""


ROOM_WINDOW = """import Room from "./room.js";
import { div } from "gpui-kit";
const GIVEN = %s;
export default class extends Room {
  given() {
    return GIVEN;
  }
  render(cx) {
    const opened = [];
    const closed = [];
    this.pick(GIVEN.items[0], (spec) => { opened.push(spec.mod); return "ov-2"; }, (id) => closed.push(id));
    this.pick(GIVEN.items[1], (spec) => { opened.push(spec.mod); return "ov-3"; }, (id) => closed.push(id));
    return div().child(`PICKED ${JSON.stringify(opened)}`).child(`ROOMCLOSED ${JSON.stringify(closed)}`).child(super.render(cx));
  }
}
"""


DEMO = """import Panel from "./panel.js";
import { div } from "gpui-kit";
const SNAPS = %s;
const cue = (snap, demo) => ({ ...snap, state: { ...snap.state, demo } });
export default class extends Panel {
  init(_props, cx) {
    super.init({ config: SNAPS[0].config_dir + "/config-full.json" }, cx);
    this.log = [];
    this.mode = "world";
    const base = SNAPS[0];
    const step = (demo) => { this.adopt(cue(base, demo), cx); return this.log.length; };
    const seen = [];
    seen.push(step({ id: 1, do: "open", ref: "C12" }));
    seen.push(step({ id: 1, do: "open", ref: "C12" }));
    seen.push(step({ id: 2, do: "close" }));
    seen.push(step({ id: 3, do: "mode", value: "ops" }));
    seen.push(this.mode);
    seen.push(step({ id: 4, do: "bogus" }));
    seen.push(this.mode);
    seen.push(step({ id: 5, do: "world", value: "zoo" }));
    seen.push(this.worldThemeId);
    this.seen = seen;
  }
  openItem(ref) {
    return super.openItem(ref, (spec) => { this.log.push(["open", spec.props.card.label]); return "ov-1"; }, (id) => this.log.push(["close", id]));
  }
  closeItem() {
    return super.closeItem((id) => this.log.push(["close", id]));
  }
  render(cx) {
    return div().child(`DEMO ${JSON.stringify(this.seen)} ${JSON.stringify(this.log)}`);
  }
}
"""


def snapshot(config, projects):
    with mock.patch.dict(os.environ, {"SESSION_OPS_PROJECTS": projects}), \
         mock.patch("collect.agent_listing", return_value=[{"id": "sess-1", "sessionId": "sess-1"}]), \
         mock.patch("collect.fetch_prs", side_effect=lambda c, s, **_: (PRS, True) if (c.get("batches") or {}).get("pr_repo") else (None, True)):
        return collect.snapshot(os.path.join(FIX, config))


def snapshots(name, config, projects):
    good = snapshot(config, projects)
    if name.endswith("-unsafe"):
        good["state"]["batches"][0]["pr"] = "--admin"
        good["prs"] = {**good["prs"], "--admin": PRS["41"]}
        return [good]
    if not name.endswith("-degraded"):
        return [good]
    bad = {**good, "state": None, "state_ok": False, "state_error": "Expecting value: line 1 column 1 (char 0)", "prs": {}, "prs_ok": False}
    return [good, bad]


def check(folder):
    r = subprocess.run(["herdr-app", "check", folder, "--print-spec"], capture_output=True, text=True, timeout=120)
    return r.returncode, r.stdout + r.stderr


def main():
    tmp = tempfile.mkdtemp()
    failures = []
    try:
        projects = os.path.join(tmp, "projects")
        shutil.copytree(os.path.join(FIX, "projects"), projects)
        now = time.time()
        for base, _, files in os.walk(projects):
            for name in files:
                os.utime(os.path.join(base, name), (now, now))

        code, out = check(MOD)
        ok = code == 0 and "No project config. Set this panel up with the session-ops skill" in out and not any(t in out for t in ALL_TITLES)
        print(f"{'PASS' if ok else 'FAIL'} no-config (exit {code})")
        if not ok:
            failures.append(("no-config", out[-2000:]))

        for name, config, mode, want, texts in CASES:
            copy = os.path.join(tmp, name, "session-ops")
            shutil.copytree(MOD, copy, ignore=shutil.ignore_patterns(".git", ".superpowers", "__pycache__"))
            os.rename(os.path.join(copy, "main.js"), os.path.join(copy, "panel.js"))
            with open(os.path.join(copy, "main.js"), "w") as f:
                f.write(WRAPPER % (json.dumps(snapshots(name, config, projects)), config, mode))
            code, out = check(copy)
            missing = [t for t in want + texts if t not in out]
            extra = [t for t in ALL_TITLES if t not in want and t in out] + [t for t in ["RULES ·"] if t in out and not any("RULES" in w for w in texts)] + [t for t in ["SIM ·"] if t in out]
            ok = code == 0 and not missing and not extra
            print(f"{'PASS' if ok else 'FAIL'} {name} (exit {code}) missing={missing} unexpected={extra}")
            if not ok:
                failures.append((name, out[-2000:]))

        copy = os.path.join(tmp, "two-views", "session-ops")
        shutil.copytree(MOD, copy, ignore=shutil.ignore_patterns(".git", ".superpowers", "__pycache__"))
        os.rename(os.path.join(copy, "main.js"), os.path.join(copy, "panel.js"))
        with open(os.path.join(copy, "main.js"), "w") as f:
            f.write(TWO_VIEWS % (json.dumps(snapshots("a", "config-min.json", projects)), json.dumps(snapshots("b", "config-full.json", projects))))
        code, out = check(copy)
        ok = code == 0 and "THEMES bar,zoo,bar,zoo" in out
        print(f"{'PASS' if ok else 'FAIL'} two-views keep their own worlds (exit {code})")
        if not ok:
            failures.append(("two-views", out[-2000:]))

        copy = os.path.join(tmp, "rules", "session-ops")
        shutil.copytree(MOD, copy, ignore=shutil.ignore_patterns(".git", ".superpowers", "__pycache__"))
        os.rename(os.path.join(copy, "main.js"), os.path.join(copy, "panel.js"))
        with open(os.path.join(copy, "main.js"), "w") as f:
            f.write(RULES_OPEN % json.dumps(snapshots("r", "config-min.json", projects)))
        code, out = check(copy)
        texts = ["▾ RULES · 1 ISSUE", "The state file breaks the session-ops contract. The orchestrator should fix these:", "kind · RC2: kind 'rc' is not in the config"]
        missing = [t for t in texts if t not in out]
        ok = code == 0 and not missing and out.count("▾ RULES · 1 ISSUE") == 2 and out.count("kind · RC2") == 2
        print(f"{'PASS' if ok else 'FAIL'} rules badge opens the list in world and ops (exit {code}) missing={missing}")
        if not ok:
            failures.append(("rules", out[-3000:]))

        copy = os.path.join(tmp, "sim", "session-ops")
        shutil.copytree(MOD, copy, ignore=shutil.ignore_patterns(".git", ".superpowers", "__pycache__"))
        os.rename(os.path.join(copy, "main.js"), os.path.join(copy, "panel.js"))
        with open(os.path.join(copy, "main.js"), "w") as f:
            f.write(SIM_OPEN % json.dumps(snapshots("s", "config-full.json", projects)))
        code, out = check(copy)
        texts = ["SIMCLEAN 0", "▾ SIM · 1 ISSUE", "The simulator disagrees with the ledgers. These are bugs in the panel, not in the session:", "ghost · Z9: Z9 walks the world but is not in the ledger"]
        missing = [t for t in texts if t not in out]
        ok = code == 0 and not missing and out.count("▾ SIM · 1 ISSUE") == 2 and out.count("ghost · Z9") == 2
        print(f"{'PASS' if ok else 'FAIL'} sim badge appears for a broken world and opens the list in world and ops (exit {code}) missing={missing}")
        if not ok:
            failures.append(("sim", out[-3000:]))

        copy = os.path.join(tmp, "move", "session-ops")
        shutil.copytree(MOD, copy, ignore=shutil.ignore_patterns(".git", ".superpowers", "__pycache__"))
        os.rename(os.path.join(copy, "main.js"), os.path.join(copy, "panel.js"))
        with open(os.path.join(copy, "main.js"), "w") as f:
            f.write(MOVE % json.dumps(snapshots("m", "config-min.json", projects)))
        code, out = check(copy)
        swaps = '[["pane.swap",{"pane":"pane-7","direction":"left"}],["pane.swap",{"pane":"pane-7","direction":"right"}]]'
        picks = '["pane-9","a",null,null,"a",null]'
        ok = code == 0 and "◀" in out and "▶" in out and json.dumps(f"SWAPS {swaps}") in out \
            and json.dumps(f"PICKS {picks}") in out and json.dumps("BLIND []") in out
        print(f"{'PASS' if ok else 'FAIL'} move buttons render and swap this pane (exit {code})")
        if not ok:
            failures.append(("move", out[-2000:]))

        copy = os.path.join(tmp, "click", "session-ops")
        shutil.copytree(MOD, copy, ignore=shutil.ignore_patterns(".git", ".superpowers", "__pycache__"))
        os.rename(os.path.join(copy, "main.js"), os.path.join(copy, "panel.js"))
        with open(os.path.join(copy, "main.js"), "w") as f:
            f.write(CLICK % json.dumps(snapshots("k", "config-full.json", projects)))
        code, out = check(copy)
        cfg = os.path.join(FIX, "config-full.json")
        window = {"mod": "session-ops-ask", "kind": "dialog", "width": 0.45, "height": 0.6, "frame": "none"}
        c12 = {**window, "label": "#C12", "stage": "in_progress", "handler": "orchestrator", "question": None, "cwd": MOD,
               "store": f"{cfg}::chat:i:C12", "claude": "claude", "first": True}
        rc3 = {**window, "label": "RC3", "stage": "waiting_on_user", "handler": "orchestrator", "question": "accept this divergence?", "cwd": MOD,
               "store": f"{cfg}::chat:i:RC3", "claude": "claude", "first": True}
        want = [c12, rc3, c12]
        gone = [t for t in ["card-bubble", "card-send", "card-input", "card-close"] if t in out]
        closed = json.dumps(["ov-1", "ov-2", "map-stopped:true"], separators=(',', ':'))
        ok = code == 0 and not gone and json.dumps(f"OPENED {json.dumps(want, separators=(',', ':'))}", ensure_ascii=False) in out \
            and json.dumps(f"CLOSED {closed}") in out and json.dumps("SELECTED C12") in out
        print(f"{'PASS' if ok else 'FAIL'} item row, waiting row and map character each open one ask window, closing the last (exit {code}) leftover={gone}")
        if not ok:
            failures.append(("click", out[-3000:]))
        copy = os.path.join(tmp, "demo", "session-ops")
        shutil.copytree(MOD, copy, ignore=shutil.ignore_patterns(".git", ".superpowers", "__pycache__"))
        os.rename(os.path.join(copy, "main.js"), os.path.join(copy, "panel.js"))
        with open(os.path.join(copy, "main.js"), "w") as f:
            f.write(DEMO % json.dumps(snapshots("d", "config-full.json", projects)[:1]))
        code, out = check(copy)
        want = 'DEMO [1,1,2,2,\\"ops\\",2,\\"ops\\",2,\\"zoo\\"] [[\\"open\\",\\"#C12\\"],[\\"close\\",\\"ov-1\\"]]'
        ok = code == 0 and want in out
        print(f"{'PASS' if ok else 'FAIL'} demo cues apply once each and ignore unknown (exit {code})")
        if not ok:
            failures.append(("demo", out[-2000:]))

        copy = os.path.join(tmp, "window", "session-ops-ask")
        shutil.copytree(ASK_MOD, copy)
        os.rename(os.path.join(copy, "main.js"), os.path.join(copy, "window.js"))
        given = {"overlay": "ov-1", "card": {"label": "#C12", "kindLabel": "Review comment", "title": "retry loop leaks", "stage": "in progress",
                 "note": "touches the worker", "link": "https://example.com/c12", "handler": "orchestrator", "question": "ship it?", "batch": "3"},
                 "chat": {"cwd": "/w", "baseArgv": ["claude", "-p"], "firstPrompt": "x", "storeKey": "check-panel::window"}}
        with open(os.path.join(copy, "main.js"), "w") as f:
            f.write(WINDOW % json.dumps(given))
        code, out = check(copy)
        texts = ["#C12", "REVIEW COMMENT", "retry loop leaks", "ABOUT THIS ITEM", "touches the worker", "https://example.com/c12", "HANDLED BY",
                 "WAITING ON YOU", "ship it?", "BATCH", "ASK", "what is left?", "the review", "auth expired", "THINKING...", "ask-send", "ask-field", "✕ CLOSE", "YOU>"]
        missing = [t for t in texts if t not in out]
        ok = code == 0 and not missing
        print(f"{'PASS' if ok else 'FAIL'} ask window explains the item and shows the chat (exit {code}) missing={missing}")
        if not ok:
            failures.append(("window", out[-3000:]))
        copy = os.path.join(tmp, "room", "session-ops")
        shutil.copytree(MOD, copy, ignore=shutil.ignore_patterns(".git", ".superpowers", "__pycache__"))
        os.rename(os.path.join(copy, "main.js"), os.path.join(copy, "panel.js"))
        snaps = snapshots("r", "config-full.json", projects)[:1]
        for it in snaps[0]["state"]["items"]:
            if it["id"] in ("RC4", "C14"):
                it["stage"] = "accepted"
        with open(os.path.join(copy, "main.js"), "w") as f:
            f.write(ROOM % json.dumps(snaps))
        code, out = check(copy)
        want = {"mod": "session-ops-room", "kind": "dialog", "width": 0.7, "height": 0.8, "title": "ACCEPTED",
                "items": [["#C14", "drop the old path", "#1a5cb0", "session-ops-ask", "#C14"], ["RC4", "empty body", "#b01c18", "session-ops-ask", "RC4"]]}
        ok = code == 0 and "SHOW ALL · 2" in out and json.dumps(f"ROOM {json.dumps(want, separators=(',', ':'))}", ensure_ascii=False) in out
        print(f"{'PASS' if ok else 'FAIL'} show all opens the room with every resident, each opening its item window (exit {code})")
        if not ok:
            failures.append(("room", out[-3000:]))

        copy = os.path.join(tmp, "room-window", "session-ops-room")
        shutil.copytree(ROOM_MOD, copy)
        os.rename(os.path.join(copy, "main.js"), os.path.join(copy, "room.js"))
        given = {"overlay": "ov-1", "title": "ACCEPTED", "note": "living in the zoo",
                 "items": [{"id": "RC4", "title": "empty body", "sprite": "/nope.svg", "w": 80, "h": 56, "color": "#b01c18", "open": {"mod": "session-ops-ask", "kind": "dialog", "props": {}}},
                           {"id": "#C14", "title": "drop the old path", "sprite": "/nope.svg", "w": 80, "h": 56, "color": "#1a5cb0", "open": None}]}
        with open(os.path.join(copy, "main.js"), "w") as f:
            f.write(ROOM_WINDOW % json.dumps(given))
        code, out = check(copy)
        texts = ["ACCEPTED", "living in the zoo", "RC4", "empty body", "#C14", "drop the old path", "✕ close", 'PICKED [\\"session-ops-ask\\"]', 'ROOMCLOSED [\\"ov-1\\"]']
        missing = [t for t in texts if t not in out]
        ok = code == 0 and not missing
        print(f"{'PASS' if ok else 'FAIL'} room window lists items and swaps itself for the item window (exit {code}) missing={missing}")
        if not ok:
            failures.append(("room-window", out[-3000:]))
        r = subprocess.run(["node", os.path.join(HERE, "panel_bounds.mjs"), MOD], capture_output=True, text=True, timeout=120)
        ok = r.returncode == 0
        print(f"{'PASS' if ok else 'FAIL'} carrier panel stays inside the map in every world")
        if not ok:
            failures.append(("panel-bounds", r.stdout + r.stderr))
    finally:
        shutil.rmtree(tmp, True)
    for name, out in failures:
        print(f"--- {name} ---\n{out}")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
