import { View, div } from "gpui-kit";
import { v_flex, h_flex, TextView } from "gpui-base";
import { exec, theme, home, appHome, notify, watchFolder, checking, props, panes, focused, run, openOverlay, closeOverlay } from "herdr";
import { renderWorld, savedTheme, switchWorld, badges, rulesList, simList, DOS } from "./sim/render.js";
import { THEMES } from "./sim/themes.js";
import { itemRef } from "./sim/sync.js";
import { fill, unsafeVars } from "./actions/placeholders.js";
import { askProps, askLook, projectFolder, ASK_WINDOW } from "./actions/ask.js";

const POLL_MS = 5000;
const CONFIRM_MS = 6000;
const ACTION_TIMEOUT_MS = 120000;
const NOTIFY_TIMEOUT_MS = 200000;
const STAGE_NAMES = {
  new: "new",
  waiting_on_user: "waiting on you",
  in_progress: "in progress",
  delegated: "delegated",
  done_local: "done locally",
  ready: "ready",
  shipping: "shipping",
  shipped: "shipped",
  accepted: "accepted",
  rejected: "rejected",
  closed: "closed",
};
const FINISHED = new Set(["shipped", "accepted", "rejected", "closed"]);
const SECTION_TITLES = {
  waiting: "Waiting on you",
  working: "Working on",
  batches: "Batches",
  items: "Items",
  sessions: "Sessions",
  sources: "Sources",
  actions: "Actions",
};

const modDir = () => `${appHome()}/mods/session-ops`;
const expand = (p) => (typeof p === "string" && p.startsWith("~/") ? home() + p.slice(1) : p ?? "");
const lastLine = (s) => String(s ?? "").trim().split("\n").pop();
const clock = (ms) => new Date(ms).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

function seconds(at) {
  if (at == null || at === "") return null;
  if (typeof at === "number") return at;
  const ms = Date.parse(at);
  return Number.isNaN(ms) ? null : ms / 1000;
}

function ago(at, now) {
  const s = seconds(at);
  if (s == null) return "";
  const m = Math.max(0, Math.round((now - s) / 60));
  return m < 60 ? `${m}m` : `${Math.floor(m / 60)}h${String(m % 60).padStart(2, "0")}`;
}

function stateFolder(snap) {
  const file = snap.config?.state || "ops-state.json";
  const path = file.startsWith("/") ? file : `${snap.config_dir}/${file.replace(/^\.\//, "")}`;
  return path.slice(0, path.lastIndexOf("/"));
}

function prStatus(pr) {
  if (!pr) return "unknown";
  if (pr.state === "MERGED") return "merged";
  if (pr.state === "CLOSED") return "closed";
  if (pr.conflicts) return "conflicts";
  if (pr.checks?.failed) return "checks failing";
  if (pr.checks?.running) return "checks running";
  return pr.mergeable === "MERGEABLE" ? "mergeable" : "open";
}

const prOpen = (pr) => pr?.state === "OPEN";
const prMergeable = (pr) => prOpen(pr) && prStatus(pr) === "mergeable";

export default class SessionOps extends View {
  init(p, cx) {
    this.configPath = expand(p?.config ?? props()?.config);
    this.snap = null;
    this.config = {};
    this.state = null;
    this.prs = null;
    this.stateBadSince = null;
    this.error = null;
    this.inlineOpen = new Set();
    this.busy = {};
    this.outcome = {};
    this.confirm = null;
    this.confirmMerge = null;
    this.folds = this.load("folds", {}) ?? {};
    this.mode = this.load("mode", "ops") === "world" ? "world" : "ops";
    this.demoApplied = {};
    if (!this.configPath || checking()) return;
    this.refresh(cx);
    cx.timer.every(POLL_MS, (cx) => this.refresh(cx));
  }

  storeKey(key) {
    return `${this.configPath}::${key}`;
  }

  load(key, fallback) {
    try {
      const raw = localStorage.getItem(this.storeKey(key));
      return raw == null ? fallback : JSON.parse(raw);
    } catch {
      return fallback;
    }
  }

  save(key, value) {
    try { localStorage.setItem(this.storeKey(key), JSON.stringify(value)); } catch {}
  }

  ownPane(given = props()?.pane, list = panes(), tab = focused()?.tab) {
    if (given) return given;
    const mine = list.filter((p) => p.mod === "session-ops" && p.tab === tab);
    return mine.length === 1 && mine[0].focused ? mine[0].pane : null;
  }

  movePanel(direction, runCommand = run) {
    const title = this.config.name ?? "session ops";
    try {
      const pane = this.ownPane();
      if (!pane) {
        notify({ title, body: "Can't tell which panel this is, so it was not moved", level: "warning" });
        return;
      }
      runCommand("pane.swap", { pane, direction });
    } catch (e) {
      notify({ title, body: `Could not move panel ${direction}`, level: "warning" });
    }
  }

  refresh(cx) {
    if (this.loading) return;
    this.loading = true;
    cx.spawn(async (cx) => {
      try {
        const r = await exec("python3", ["-I", `${modDir()}/collect.py`, "--config", this.configPath], { timeout: 60000 });
        if (r.code !== 0) throw new Error(lastLine(r.stderr) || `collector exited ${r.code}`);
        this.adopt(JSON.parse(r.stdout), cx);
        this.error = null;
      } catch (e) {
        this.error = String(e?.message ?? e);
      }
      this.loading = false;
      cx.notify();
    });
  }

  adopt(s, cx) {
    if (s.config && Object.keys(s.config).length) this.config = s.config;
    if (s.state_ok) {
      this.state = s.state;
      this.stateBadSince = null;
    } else if (this.stateBadSince == null) {
      this.stateBadSince = Date.now();
    }
    this.prs = s.prs_ok ? s.prs ?? null : { ...(this.prs ?? {}), ...(s.prs ?? {}) };
    this.snap = { ...s, config_path: this.configPath, config: this.config, state: this.state, prs: this.prs };
    if (s.state_ok) this.watch(stateFolder(this.snap), cx);
    this.applyDemo(s.state_ok ? s.state?.demo : null);
  }

  applyDemo(cue) {
    if (!cue || typeof cue !== "object" || Array.isArray(cue)) return;
    if (this.demoApplied[this.configPath] === cue.id) return;
    this.demoApplied[this.configPath] = cue.id;
    if (cue.do === "open") {
      const ref = String(cue.ref ?? "");
      this.openItem(ref.startsWith("T:") ? { topic: ref.slice(2) } : { item: ref });
    } else if (cue.do === "close") {
      this.closeItem();
    } else if (cue.do === "mode") {
      if (cue.value === "ops" || cue.value === "world") { this.mode = cue.value; this.save("mode", cue.value); }
    } else if (cue.do === "world") {
      if (THEMES.some((t) => t.id === cue.value)) switchWorld(this, cue.value);
    }
  }

  watch(folder, cx) {
    if (checking() || this.watched === folder) return;
    this.watched = folder;
    cx.spawn(async (cx) => {
      while (this.watched === folder) {
        try { await watchFolder(folder); } catch { return; }
        this.refresh(cx);
      }
    });
  }

  vars(batch) {
    return { pr: batch?.pr != null ? String(batch.pr) : "", pr_repo: this.config.batches?.pr_repo ?? "", id: batch?.id != null ? String(batch.id) : "" };
  }

  unsafe(action, batch) {
    return unsafeVars([...(action.run ?? []), action.then_tell_session ?? ""], this.vars(batch));
  }

  prOf(batch) {
    return batch?.pr != null ? this.prs?.[String(batch.pr)] ?? null : null;
  }

  holds(action, batch) {
    if (action.when === "always") return true;
    if (action.when === "pr_open") return prOpen(this.prOf(batch));
    if (action.when === "pr_mergeable") return prMergeable(this.prOf(batch));
    return false;
  }

  targets(action) {
    if (action.on === "batch") return (this.state?.batches ?? []).filter((b) => this.holds(action, b));
    return this.holds(action, null) ? [null] : [];
  }

  actionKey(action, batch) {
    return `${action.id}:${batch?.id ?? ""}`;
  }

  actionTitle(action, batch) {
    return batch ? `${action.label ?? action.id} · ${this.batchName(batch)}` : action.label ?? action.id;
  }

  batchName(batch) {
    return `${this.config.batches?.label ?? "Batch"} ${batch.id}`;
  }

  press(action, batch, cx) {
    const key = this.actionKey(action, batch);
    if (this.busy[key]) return;
    if (this.confirm?.key !== key || Date.now() > this.confirm.until) {
      this.confirm = { key, until: Date.now() + CONFIRM_MS };
      cx.timer.after(CONFIRM_MS + 50, (cx) => cx.notify());
      cx.notify();
      return;
    }
    this.confirm = null;
    this.runAction(action, batch, cx);
  }

  goAction(pr) {
    const batch = (this.state?.batches ?? []).find((b) => String(b.pr) === String(pr?.number));
    const batchActions = (this.config.actions ?? []).filter((a) => a.on === "batch");
    const action = batchActions.find((a) => a.id === "merge") ?? batchActions.find((a) => a.when === "pr_mergeable");
    return batch && action && this.holds(action, batch) ? { action, batch } : null;
  }

  carrierKey(pr) {
    const go = this.goAction(pr);
    return go ? this.actionKey(go.action, go.batch) : null;
  }

  merge(pr, cx) {
    const go = this.goAction(pr);
    if (!go) {
      notify({ title: this.config.name ?? "session ops", body: "No merge action for this PR right now", level: "warning" });
      return;
    }
    const why = this.unsafe(go.action, go.batch);
    if (why) {
      notify({ title: this.actionTitle(go.action, go.batch), body: `Not run: ${why}`, level: "error" });
      return;
    }
    if (this.confirmMerge?.n !== pr.number || Date.now() > this.confirmMerge.until) {
      this.confirmMerge = { n: pr.number, until: Date.now() + CONFIRM_MS };
      cx.timer.after(CONFIRM_MS + 50, (cx) => cx.notify());
      cx.notify();
      return;
    }
    this.confirmMerge = null;
    this.runAction(go.action, go.batch, cx);
  }

  runAction(action, batch, cx) {
    const key = this.actionKey(action, batch);
    const title = this.actionTitle(action, batch);
    const vars = this.vars(batch);
    const why = this.unsafe(action, batch);
    if (why) {
      notify({ title, body: `Not run: ${why}`, level: "error" });
      return;
    }
    const argv = (action.run ?? []).map((x) => fill(x, vars));
    if (!argv.length) {
      notify({ title, body: "This action has no command", level: "error" });
      return;
    }
    this.busy[key] = true;
    cx.notify();
    cx.spawn(async (cx) => {
      const r = await exec(argv[0], argv.slice(1), { cwd: this.snap?.config_dir, timeout: ACTION_TIMEOUT_MS })
        .catch((e) => ({ code: 1, stdout: "", stderr: String(e?.message ?? e) }));
      delete this.busy[key];
      const ok = r.code === 0;
      this.outcome[key] = { ok, text: ok ? "Done" : lastLine(r.stderr || r.stdout) || `exited ${r.code}` };
      const tell = ok && action.then_tell_session;
      if (!tell) notify({ title, body: this.outcome[key].text, level: ok ? "success" : "error" });
      this.refresh(cx);
      cx.notify();
      if (tell) this.tellSession(key, title, fill(action.then_tell_session, vars), cx);
    });
  }

  tellSession(key, title, text, cx) {
    const peer = this.state?.session?.peer;
    if (!peer) {
      this.outcome[key] = { ok: false, text: `${this.outcome[key].text} · no session peer in the state file` };
      notify({ title, body: "Done, could not tell session: the state file names no session peer", level: "error" });
      cx.notify();
      return;
    }
    this.outcome[key] = { ...this.outcome[key], text: `${this.outcome[key].text} · telling the session…` };
    cx.notify();
    cx.spawn(async (cx) => {
      const r = await exec("python3", ["-I", `${modDir()}/actions/notify_session.py`, `--peer=${peer}`, `--text=${text}`], { timeout: NOTIFY_TIMEOUT_MS })
        .catch((e) => ({ code: 1, stdout: "", stderr: String(e?.message ?? e) }));
      let res;
      try { res = JSON.parse(r.stdout); } catch { res = { ok: false, result: (r.stderr || "no output").trim().slice(-160) }; }
      const told = res.ok ? "session told" : `could not tell session: ${res.result}`;
      this.outcome[key] = { ok: res.ok, text: this.outcome[key].text.replace(" · telling the session…", "") + ` · ${told}` };
      notify({ title, body: `Done, ${told}`, level: res.ok ? "success" : "error" });
      cx.notify();
    });
  }

  itemTarget(ref) {
    if (!this.snap) return null;
    if (ref.topic != null) return { topic: String(ref.topic) };
    return this.items().find((i) => String(i.id) === String(ref.item)) ?? null;
  }

  itemLook(target) {
    const id = this.worldThemeId ?? savedTheme(this, this.snap);
    const world = THEMES.find((t) => t.id === id) ?? THEMES[0];
    const eng = this.barEngine;
    if (target.topic != null) {
      const task = [...(eng?.world.items.values() ?? [])].find((it) => it.kind === "task" && it.label === target.topic);
      return askLook(world, { kind: "task", tag: target.topic, id: task?.id ?? target.topic, title: task?.title, sprite: eng?.ents.get(task?.id)?.sprite });
    }
    const kind = this.config.kinds?.[target.kind]?.look === "a" ? "rc" : "comment";
    const e = eng?.ents.get(String(target.id)) ?? eng?.ents.get(`res-${target.id}`);
    return askLook(world, { kind, tag: this.label(target), id: String(target.id), sprite: e?.role === "item" || e?.role === "resident" ? e.sprite : null });
  }

  askSpec(ref) {
    const target = this.itemTarget(ref);
    if (!target) return null;
    const key = target.topic != null ? `chat:t:${target.topic}` : `chat:i:${target.id}`;
    const props = askProps(target, this.snap, { cwd: expand(projectFolder(this.snap)), storeKey: this.storeKey(key), look: this.itemLook(target) });
    return { ...ASK_WINDOW, props };
  }

  openItem(ref, open = openOverlay, close = closeOverlay) {
    const spec = this.askSpec(ref);
    if (!spec) return null;
    if (this.askWindow) { try { close(this.askWindow); } catch {} }
    this.askWindow = open(spec);
    return this.askWindow;
  }

  closeItem(close = closeOverlay) {
    if (!this.askWindow) return;
    try { close(this.askWindow); } catch {}
    this.askWindow = null;
  }

  toggleInline(key, cx) {
    if (this.inlineOpen.has(key)) this.inlineOpen.delete(key);
    else this.inlineOpen.add(key);
    cx.notify();
  }

  isFolded(key, byDefault) {
    return this.folds[key] ?? byDefault;
  }

  toggleFold(key, byDefault, cx) {
    this.folds[key] = !this.isFolded(key, byDefault);
    this.save("folds", this.folds);
    cx.notify();
  }

  section(t, key, right, body, byDefault = false) {
    const folded = this.isFolded(`s:${key}`, byDefault);
    const header = h_flex().id(`sec-${key}`).pt(14).pb(5).gap(6).items_center().hover((s) => s.text_color(t.foreground))
      .on_click((_e, cx) => this.toggleFold(`s:${key}`, byDefault, cx))
      .child(div().flex_none().w(10).text_size(9).text_color(t.dim).child(folded ? "▸" : "▾"))
      .child(div().flex_none().text_size(10.5).font_semibold().text_color(t.dim).child(SECTION_TITLES[key].toUpperCase()))
      .child(div().flex_1())
      .when(Boolean(right), (el) => el.child(div().min_w(0).truncate().text_size(11).text_color(t.dim).child(right)));
    return [header, ...(folded ? [] : body)];
  }

  group(t, key, title, items, byDefault = false, color = null) {
    if (!items.length) return [];
    const folded = this.isFolded(`g:${key}`, byDefault);
    const header = h_flex().id(`grp-${key}`).pl(10).pr(8).pt(6).pb(2).gap(6).items_center().text_size(11.5).text_color(color ?? t.muted)
      .hover((s) => s.text_color(t.foreground)).on_click((_e, cx) => this.toggleFold(`g:${key}`, byDefault, cx))
      .child(div().flex_none().w(10).text_size(9).child(folded ? "▸" : "▾"))
      .child(div().font_semibold().child(title))
      .child(div().text_color(t.dim).child(String(items.length)));
    return [header, ...(folded ? [] : items.map((el) => div().pl(10).child(el)))];
  }

  row(t, id, onClick) {
    const el = h_flex().id(id).w_full().min_w(0).px(8).py(4).gap(8).items_center().rounded(5);
    return onClick ? el.hover((s) => s.bg(t.hover)).on_click(onClick) : el;
  }

  chip(t, text, color) {
    return div().flex_none().px(6).py(1).rounded(4).text_size(10.5).border(1).border_color(color).text_color(color).child(text);
  }

  dot(color) {
    return div().size(7).rounded(4).flex_none().bg(color);
  }

  empty(t, text, color = t.muted) {
    return div().px(8).py(4).text_color(color).child(text);
  }

  button(t, id, label, { enabled = true, primary = false, danger = false, whyNot = null } = {}, onClick) {
    const color = !enabled ? t.dim : danger ? t.ansi1 : primary ? t.accent_foreground : t.foreground;
    return div().id(id).flex_none().px(10).py(3).rounded(5).text_size(11.5).border(1)
      .border_color(!enabled ? t.border : danger ? t.ansi1 : primary ? t.accent : t.input ?? t.border)
      .bg(enabled && primary ? t.accent : t.chrome).text_color(color)
      .when(enabled, (el) => el.hover((s) => s.bg(primary ? t.accent : t.hover)).on_click((_e, cx) => { cx.stop_propagation(); onClick(cx); }))
      .when(!enabled && Boolean(whyNot), (el) => el.on_click((_e, cx) => { cx.stop_propagation(); whyNot(); }))
      .child(label);
  }

  detailBox(t, key, children) {
    return v_flex().id(`inl-${key}`).mx(8).mt(2).mb(8).p(10).gap(4).rounded(6).border(1).border_color(t.border).bg(t.background).text_size(12)
      .children(children);
  }

  withDetail(t, key, rowEl, children) {
    return this.inlineOpen.has(key) ? v_flex().w_full().child(rowEl).child(this.detailBox(t, key, children())) : rowEl;
  }

  fact(t, label, value) {
    return h_flex().gap(8).items_start()
      .child(div().w(64).flex_none().text_color(t.dim).child(label))
      .child(div().flex_1().min_w(0).text_color(t.muted).child(String(value)));
  }

  stageColor(t, stage) {
    return {
      new: t.muted, waiting_on_user: t.blocked, in_progress: t.working, delegated: t.working, done_local: t.done,
      ready: t.done, shipping: t.accent, shipped: t.dim, accepted: t.dim, rejected: t.dim, closed: t.dim,
    }[stage] ?? t.muted;
  }

  stageName(item) {
    return this.config.kinds?.[item.kind]?.stages?.[item.stage] ?? STAGE_NAMES[item.stage] ?? item.stage;
  }

  label(item) {
    const short = this.config.kinds?.[item.kind]?.short ?? "";
    const id = String(item.id ?? "?");
    return id.startsWith(short) ? id : `${short}${id}`;
  }

  items() {
    return (this.state?.items ?? []).filter((i) => i && typeof i === "object");
  }

  itemRow(t, item) {
    const key = `item-${item.id}`;
    return this.row(t, key, () => this.openItem({ item: item.id }))
      .child(div().flex_none().min_w(44).font_semibold().child(this.label(item)))
      .child(div().flex_1().min_w(0).truncate().text_color(t.muted).child(item.title ?? ""))
      .when(item.stale === true, (el) => el.child(this.chip(t, "stale", t.dim)))
      .child(this.chip(t, this.stageName(item), this.stageColor(t, item.stage)));
  }

  recentDetail(t, now) {
    return () => {
      const recent = this.snap.session?.recent ?? [];
      if (!recent.length) return [div().text_color(t.dim).child("No recent messages")];
      return recent.map((m, i) => v_flex().gap(2)
        .child(div().text_size(11).text_color(t.dim).child(`${m.who} · ${ago(m.at, now)} ago`))
        .child(TextView.markdown(`recent-${i}-${String(m.text ?? "").length}`, String(m.text ?? "")).selectable(true)));
    };
  }

  waitingSection(t, now) {
    const rows = [];
    const ask = (w, i) => {
      const items = this.items();
      const ref = w.about == null ? null : itemRef(w.about, items.map((x) => [String(x.id), this.label(x)]), this.config.kinds);
      const item = items.find((x) => String(x.id) === ref);
      const key = `wait-${i}`;
      return this.row(t, key, item ? () => this.openItem({ item: item.id }) : null).bg(t.hover).py(6)
        .child(this.dot(t.blocked))
        .child(div().flex_1().min_w(0).child(w.about ? `${w.about}: ${w.question ?? ""}` : w.question ?? ""))
        .when(Boolean(w.since), (el) => el.child(div().flex_none().text_size(11).text_color(t.blocked).child(ago(w.since, now))));
    };
    (this.state?.waiting_on_user ?? []).forEach((w, i) => rows.push(ask(w, i)));
    const s = this.snap.session;
    if (s?.asking) {
      const el = this.row(t, "wait-session", (_e, cx) => this.toggleInline("wait-session", cx)).bg(t.hover).py(6)
        .child(this.dot(t.blocked))
        .child(div().flex_1().min_w(0).child(`${this.config.session?.role ?? "session"} asks: ${s.snippet || "a question"}`))
        .child(div().flex_none().text_size(11).text_color(t.blocked).child(ago(s.asked_at, now)));
      rows.push(this.withDetail(t, "wait-session", el, this.recentDetail(t, now)));
    }
    for (const b of this.state?.batches ?? []) {
      const pr = this.prOf(b);
      if (!prOpen(pr)) continue;
      const status = prStatus(pr);
      const text = { mergeable: "PR ready to merge", "checks failing": "PR checks failing", conflicts: "PR has conflicts" }[status];
      if (!text) continue;
      rows.push(this.row(t, `wait-pr-${b.id}`).bg(t.hover).py(6)
        .child(this.dot(status === "mergeable" ? t.done : t.ansi1))
        .child(div().flex_1().min_w(0).child(`${this.batchName(b)} ${text} (#${b.pr})`)));
    }
    return this.section(t, "waiting", rows.length ? String(rows.length) : "", rows.length ? rows : [this.empty(t, "Nothing waiting on you", t.done)]);
  }

  workingSection(t, now) {
    const rows = (this.state?.working_on ?? []).map((w, i) => this.row(t, `work-${i}`)
      .child(this.dot(t.working))
      .child(div().flex_none().font_semibold().child(String(w.about ?? "")))
      .child(div().flex_1().min_w(0).truncate().text_color(t.muted).child(w.what ?? "")));
    const subs = (this.snap.subagents ?? []).map((a) => this.row(t, `sub-${a.id}`)
      .child(this.dot(a.cancelled ? t.ansi1 : a.finished ? t.done : t.working))
      .child(div().flex_none().font_semibold().child(a.labels?.length ? a.labels.join(", ") : "subagent"))
      .child(div().flex_1().min_w(0).truncate().text_color(t.muted).child(a.description ?? ""))
      .child(div().flex_none().text_size(11).text_color(t.dim).child(a.cancelled ? "cancelled" : a.finished ? "finished" : ago(a.since, now))));
    const body = [...this.group(t, "w-session", "Session", rows), ...this.group(t, "w-subagents", "Subagents", subs)];
    return this.section(t, "working", subs.length ? `${subs.length} subagents` : "", body.length ? body : [this.empty(t, "Nothing in progress")]);
  }

  actionButtons(t, batch) {
    return (this.config.actions ?? []).filter((a) => (batch ? a.on === "batch" : true) && (batch ? this.holds(a, batch) : true))
      .flatMap((a) => (batch ? [batch] : this.targets(a)).map((b) => {
        const key = this.actionKey(a, b);
        const busy = this.busy[key];
        const confirming = this.confirm?.key === key && Date.now() < this.confirm.until;
        const why = this.unsafe(a, b);
        const name = batch ? a.label ?? a.id : this.actionTitle(a, b);
        const label = why ? `${name} (blocked: ${why})` : busy ? `${a.label ?? a.id}…` : confirming ? "Click again" : name;
        const whyNot = why ? () => notify({ title: this.actionTitle(a, b), body: `Not run: ${why}`, level: "error" }) : null;
        return this.button(t, `act-${key}`, label, { enabled: !busy && !why, primary: !confirming, danger: confirming, whyNot }, (cx) => this.press(a, b, cx));
      }));
  }

  outcomes(t, keys) {
    return keys.map((k) => this.outcome[k]).filter(Boolean)
      .map((o) => div().text_size(11.5).text_color(o.ok ? t.done : t.ansi1).child(o.text));
  }

  batchCard(t, b) {
    const pr = this.prOf(b);
    const byId = new Map(this.items().map((i) => [i.id, i]));
    const members = (b.items ?? []).map((id) => (byId.has(id) ? this.label(byId.get(id)) : id)).join(", ");
    const c = pr?.checks ?? {};
    const checks = [c.passed && `${c.passed} passed`, c.running && `${c.running} running`, c.failed && `${c.failed} failing`].filter(Boolean).join(" · ") || "no checks";
    const status = prStatus(pr);
    const buttons = this.actionButtons(t, b);
    const keys = (this.config.actions ?? []).filter((a) => a.on === "batch").map((a) => this.actionKey(a, b));
    return v_flex().id(`batch-${b.id}`).mx(2).my(3).p(10).gap(6).rounded(7).border(1)
      .border_color(prMergeable(pr) ? t.done : t.border).bg(b.state === "shipped" ? t.chrome : t.background)
      .child(h_flex().gap(8).items_center()
        .child(div().flex_none().font_semibold().child(this.batchName(b)))
        .when(b.pr != null, (el) => el.child(div().flex_none().text_color(t.muted).child(`PR #${b.pr}`)))
        .child(div().flex_1())
        .child(this.chip(t, String(b.state ?? "?"), b.state === "shipped" ? t.dim : t.working)))
      .when(Boolean(members), (el) => el.child(div().text_size(11.5).text_color(t.muted).child(members)))
      .when(b.pr != null, (el) => el.child(div().text_size(11.5).text_color(t.dim).child(pr ? `${status} · checks: ${checks}` : "PR state not known yet")))
      .when(buttons.length > 0, (el) => el.child(h_flex().gap(6).items_center().children(buttons)))
      .children(this.outcomes(t, keys));
  }

  batchesSection(t) {
    const all = this.state?.batches ?? [];
    const flight = all.filter((b) => b.state !== "shipped");
    const shipped = all.filter((b) => b.state === "shipped");
    const body = [
      ...this.group(t, "b-flight", "In flight", flight.map((b) => this.batchCard(t, b))),
      ...this.group(t, "b-shipped", "Shipped", shipped.map((b) => this.batchCard(t, b)), true),
    ];
    return this.section(t, "batches", flight.length ? `${flight.length} in flight` : "", body.length ? body : [this.empty(t, "No batches")]);
  }

  itemsSection(t) {
    const all = this.items();
    const open = all.filter((i) => !FINISHED.has(i.stage));
    const kinds = [...new Set([...Object.keys(this.config.kinds ?? {}), ...open.map((i) => i.kind)])];
    const body = [
      ...kinds.flatMap((k) => this.group(t, `i-${k}`, this.config.kinds?.[k]?.label ?? String(k ?? "other"),
        open.filter((i) => i.kind === k).map((i) => this.itemRow(t, i)))),
      ...this.group(t, "i-finished", "Finished", all.filter((i) => FINISHED.has(i.stage)).map((i) => this.itemRow(t, i)), true),
    ];
    return this.section(t, "items", `${open.length} open`, body.length ? body : [this.empty(t, "No items")]);
  }

  sessionsSection(t, now) {
    const s = this.snap.session ?? {};
    const recentActive = seconds(s.last_activity) != null && now - seconds(s.last_activity) < 120;
    const color = s.alive === false ? t.ansi1 : s.asking ? t.blocked : recentActive ? t.working : t.muted;
    const status = !s.id ? "no session id" : s.alive === false ? "not running" : s.alive == null ? "unknown" : s.asking ? "waiting for you" : recentActive ? "active" : "idle";
    const el = this.row(t, "sess-main", (_e, cx) => this.toggleInline("sess-main", cx))
      .child(this.dot(color))
      .child(div().flex_1().min_w(0).truncate().child(this.config.session?.role ?? "session"))
      .child(div().flex_none().text_size(11).text_color(color).child(status))
      .child(div().flex_none().w(34).text_size(11).text_color(t.dim).child(ago(s.last_activity, now)));
    return this.section(t, "sessions", "click for recent messages", [this.withDetail(t, "sess-main", el, this.recentDetail(t, now))]);
  }

  sourcesSection(t, now) {
    const reported = this.state?.sources ?? [];
    const configured = this.config.sources ?? [];
    const names = [...new Set([...configured.map((s) => s.name), ...reported.map((s) => s.name)])];
    const rows = names.map((name, i) => {
      const cfg = configured.find((s) => s.name === name) ?? {};
      const rep = reported.find((s) => s.name === name) ?? {};
      const at = seconds(rep.last_report);
      const stale = at == null || (cfg.stale_min != null && now - at > cfg.stale_min * 60);
      const color = stale ? t.ansi1 : rep.ok === false ? t.ansi3 : t.done;
      const brings = cfg.brings ? `brings ${this.config.kinds?.[cfg.brings]?.label ?? cfg.brings}` : "";
      return this.row(t, `src-${i}`)
        .child(this.dot(color))
        .child(div().flex_none().child(name))
        .child(div().flex_1().min_w(0).truncate().text_size(11).text_color(t.dim).child(brings))
        .when(stale, (el) => el.child(this.chip(t, "stale", t.ansi1)))
        .when(rep.ok === false && !stale, (el) => el.child(this.chip(t, "not ok", t.ansi3)))
        .child(div().flex_none().text_size(11).text_color(t.dim).child(at == null ? "no report yet" : ago(at, now)));
    });
    return this.section(t, "sources", "", rows.length ? rows : [this.empty(t, "No sources")]);
  }

  actionsSection(t) {
    const buttons = this.actionButtons(t, null);
    const keys = (this.config.actions ?? []).flatMap((a) => (a.on === "batch" ? (this.state?.batches ?? []) : [null]).map((b) => this.actionKey(a, b)));
    const body = [
      buttons.length ? h_flex().px(8).py(4).gap(6).flex_wrap().children(buttons) : this.empty(t, "No actions available now"),
      ...this.outcomes(t, keys).map((el) => el.px(8)),
    ];
    return this.section(t, "actions", "", body);
  }

  warnings(t) {
    const lines = [];
    if (this.error) lines.push([`collector: ${this.error}`, t.ansi1]);
    if (this.stateBadSince != null) lines.push([`state unreadable since ${clock(this.stateBadSince)}${this.snap?.state_error ? `: ${this.snap.state_error}` : ""}`, t.ansi1]);
    if (this.snap && this.snap.prs_ok === false) lines.push(["GitHub query failed, showing the last known PR state", t.ansi3]);
    for (const w of this.snap?.warnings ?? []) lines.push([w, t.ansi3]);
    if (!lines.length) return [];
    return [v_flex().id("warnings").mt(8).px(8).py(6).gap(2).rounded(5).border(1).border_color(t.border).bg(t.background).text_size(11)
      .children(lines.map(([text, color]) => div().text_color(color).child(text)))];
  }

  render(cx) {
    const t = theme();
    const root = v_flex().id("session-ops").size_full().on_size_change((size, cx) => { this.size = size; cx.notify(); })
      .bg(t.chrome).px(12).pb(12).overflow_y_scrollbar().text_size(12.5).text_color(t.foreground);
    if (!this.configPath) return root.child(div().pt(20).text_color(t.muted).child("No project config. Set this panel up with the session-ops skill: say 'set up session-ops for this session' in the Claude session to monitor."));
    const header = h_flex().pt(12).items_center().justify_between()
      .child(h_flex().gap(8).items_center().child(div().text_size(14).font_semibold().child(this.config.name ?? "session ops"))
        .child(h_flex().border(1).border_color(t.border).rounded(5).text_size(10.5)
          .children(["ops", "world"].map((m) => div().id(`mode-${m}`).px(7).py(1).rounded(4)
            .bg(this.mode === m ? t.accent : t.chrome).text_color(this.mode === m ? t.accent_foreground : t.muted)
            .on_click((_e, cx) => { this.mode = m; this.save("mode", m); cx.notify(); }).child(m.toUpperCase())))))
      .child(h_flex().gap(6).items_center()
        .children([["left", "◀"], ["right", "▶"]].map(([dir, glyph]) => div().id(`move-${dir}`).px(5).py(1).rounded(4).text_size(10.5).text_color(t.muted)
          .hover((s) => s.text_color(t.foreground)).on_click(() => this.movePanel(dir)).child(glyph)))
        .child(this.chip(t, this.loading ? "Refreshing…" : "Refresh", this.loading ? t.accent : t.muted).id("reload").hover((s) => s.text_color(t.foreground))
          .on_click((_e, cx) => this.refresh(cx))));
    const d = this.snap;
    if (!d) return root.child(header).child(div().pt(20).text_color(this.error ? t.ansi1 : t.muted).child(this.error ?? "Loading…"));
    if (this.mode === "world") return root.child(header).children(this.warnings(t)).child(div().pt(8).child(renderWorld(this, t, d, cx)));
    const now = d.at;
    const builders = {
      waiting: () => this.waitingSection(t, now),
      working: () => this.workingSection(t, now),
      batches: () => this.batchesSection(t),
      items: () => this.itemsSection(t),
      sessions: () => this.sessionsSection(t, now),
      sources: () => this.sourcesSection(t, now),
      actions: () => this.actionsSection(t),
    };
    const top = badges(this, d), simIssues = simList(this);
    const sections = (this.config.sections ?? []).filter((name) => builders[name]).flatMap((name) => builders[name]());
    return root.child(header)
      .child(div().pt(2).text_size(11).text_color(t.dim).child(`updated ${new Date(d.at * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" })}`))
      .children(this.warnings(t))
      .when(Boolean(top), (el) => el.child(h_flex().pt(8).child(top)))
      .when(Boolean(this.rulesOpen && d.contract?.length), (el) => el.child(div().pt(4).child(rulesList(this, d))))
      .when(Boolean(simIssues), (el) => el.child(div().pt(4).child(simIssues)))
      .children(sections);
  }
}
