import { div, image } from "gpui-kit";
import { openOverlay } from "herdr";
import { v_flex, h_flex } from "gpui-base";
import { sync } from "./sync.js";
import { audit } from "./audit.js";
import { THEMES, theme, setTheme, alertWords, asset, tourSteps } from "./themes.js";
import { WorldEngine, TICK_MS } from "./stage/engine.js";
import "./themes/all.js";

export const DOS = "PxPlus IBM VGA 8x16";
const A = (name) => asset(name);

const PROP_SIZE = { net: [6, 6], bucket: [4, 4], binoculars: [5, 3], crate: [12, 9] };

function smoke(s, dx, dy) {
  return [2400, 3100, 3700, 2900].map((period, k) => div().absolute().left((dx + k * 0.6) * s).top(dy * s)
    .w((1.4 + k * 0.6) * s).h((1.4 + k * 0.6) * s).rounded(999).bg("#d8d8e0")
    .loop("top", { from: dy * s, to: (dy - 12 - k * 2) * s, period, easing: "linear" })
    .loop("opacity", { from: 0.85, to: 0, period, easing: "linear" }));
}

function tagEl(s, e, ticket, k = 1) {
  const bg = e.kind === "rc" ? "#b01c18" : e.kind === "comment" ? "#1a5cb0" : "#e0a020";
  const fs = Math.max(9, 3 * k * s);
  const el = h_flex().absolute().left(-1 * s).top(-5.5 * k * s).bg(bg).border(1).border_color(e.alert ? "#ffe14a" : "#14101a")
    .whitespace_nowrap().font_family(DOS).text_size(fs).line_height(`${fs + 1}px`).text_color(e.kind === "task" ? "#14101a" : "#ffffff")
    .child(div().px(1).child(e.alert ? `${e.tag}!` : e.tag))
    .when(Boolean(ticket), (x) => x.child(div().px(1).bg("#e8b830").text_color("#14101a").child(`B${ticket}`)));
  return e.alert ? el.loop("opacity", { from: 1, to: 0.35, period: 700 }) : el;
}

function bubbleEl(s, text, alignRight = false, k = 1) {
  return (alignRight ? div().absolute().right(0) : div().absolute().left(6 * k * s)).top(-9 * k * s).px(2).whitespace_nowrap().bg("#fff4d6").border(1).border_color("#14101a")
    .font_family(DOS).text_size(Math.max(9, 3.4 * k * s)).text_color(alertWords().includes(text) ? "#c0102a" : "#14101a").child(text);
}

export function pickEntity(view, eng, e, sel, cx) {
  const it = e.role === "item" ? eng.world.items.get(e.id) : null;
  cx.stop_propagation();
  if (e.role === "item" && view.openItem) {
    eng.selected = e.id;
    view.openItem(it?.kind === "task" ? { topic: it.label } : { item: e.id });
  } else {
    eng.selected = sel ? null : e.id;
  }
  cx.notify();
}

function entityEl(view, eng, s, e) {
  const [w, h] = e.size;
  const k = eng.k ?? 1;
  const body = div().relative().w(w * s).h(h * s)
    .child(div().absolute().left(s).top(s).w(w * s).h(h * s).rounded(e.role === "vehicle" ? 2 : 999).bg("#00000066"))
    .child(div().absolute().left(0).top(0).when(Boolean(e.moving && e.role !== "vehicle"), (el) => el.loop("top", { from: 0, to: -0.7 * s, period: 260, easing: "linear" }))
      .when(Boolean(e.engine), (el) => el.loop("top", { from: 0, to: 0.4 * s, period: 140, easing: "linear" }))
      .child(image(A(e.sprite)).w(w * s).h(h * s)));
  if (e.flyers) body.child(div().absolute().left(8 * s).top(1 * s).w(3 * s).h(2 * s).bg("#ffe14a").border(1).border_color("#14101a"));
  if (e.smoking) body.child(image(A("cigarette")).absolute().left((w - k) * s).top(h * 0.45 * s).w(3 * k * s).h(k * s))
    .child(div().absolute().left((w + 2 * k) * s).top(h * 0.45 * s).w(k * s).h(k * s).bg("#ff6a20").loop("opacity", { from: 1, to: 0.3, period: 600 }))
    .children(smoke(s * k, (w + 1.5 * k) / k, (h * 0.45 - 1.5 * k) / k));
  if (e.steam) body.children(smoke(s, 3, -2));
  if (e.engineSmoke) body.children(smoke(s, 14, 0));
  if (e.asleep) body.child(div().absolute().left(8 * s).top(-6 * s).font_family(DOS).text_size(Math.max(10, 4 * s)).text_color("#9be7ff")
    .loop("top", { from: -6 * s, to: -10 * s, period: 2000 }).frames(["z", "zZ", "zZz", "zZz", ""], 600));
  if (e.drink) body.child(image(A("drink")).absolute().left((w - 2 * k) * s).top(2 * k * s).w(3 * k * s).h(4 * k * s));
  if (e.prop === "crate") body.child(image(A("crate")).absolute().left(-1 * k * s).top(-1 * k * s).w((w + 2 * k) * s).h((h + 2 * k) * s));
  else if (e.prop) body.child(image(A(e.prop)).absolute().left((w - 2 * k) * s).top(0).w((PROP_SIZE[e.prop]?.[0] ?? 5) * k * s).h((PROP_SIZE[e.prop]?.[1] ?? 5) * k * s));
  if (e.pulse) body.child(div().absolute().left(-2 * s).top(-2 * s).w((w + 4) * s).h((h + 4) * s).rounded(999).bg(e.pulse === "flash" ? "#ffffff" : theme().portalGlow ?? "#7affd8")
    .loop("opacity", { from: e.pulse === "faint" ? 0.05 : 0.15, to: e.pulse === "open" || e.pulse === "flash" ? 0.6 : 0.3, period: e.pulse === "flash" ? 200 : 1400 }));
  if (e.hazard) body.child(div().absolute().left(0).top(0).w(w * s).h(h * s).border(2).border_color("#ffa020").loop("opacity", { from: 1, to: 0, period: 600 }));
  if (e.ring) body.child(image(A("bell")).absolute().left((w - 2 * k) * s).top(-2 * k * s).w(6 * k * s).h(4 * k * s).loop("left", { from: 8 * s, to: 9 * s, period: 160 }));
  if (e.label) body.child(div().absolute().left(3 * s).top(2.4 * s).whitespace_nowrap().font_family(DOS).text_size(Math.max(9, 3 * s)).text_color("#3a2008").child(e.label));
  if (e.light) body.child(div().absolute().left((w + 3) * s).top(-1 * s).w(3 * s).h(7 * s).bg("#141018")
    .child(div().absolute().left(0.5 * s).top((e.light === "red" ? 0.5 : e.light === "yellow" ? 2.5 : 4.5) * s).w(2 * s).h(2 * s).rounded(999)
      .bg({ red: "#ff3030", yellow: "#ffcc33", green: "#30d158" }[e.light] ?? "#3a3a44")));
  if (e.tag) body.child(tagEl(s, e, eng.tickets?.get(e.id), k));
  if (e.bubble) body.child(bubbleEl(s, e.bubble, e.role === "vehicle", k));
  const sel = eng.selected === e.id;
  return div().id(`bar-${eng.epoch}-${e.id}-${e.gen}`).absolute().left(e.x * s).top(e.y * s)
    .transition("left", { duration: e.dur, easing: e.role === "vehicle" ? "ease-in-out" : "linear" })
    .transition("top", { duration: e.dur, easing: "linear" })
    .opacity(e.hidden ? 0 : 1)
    .on_click((_ev, cx) => pickEntity(view, eng, e, sel, cx))
    .when(sel, (el) => el.border(1).border_color("#ffe14a"))
    .child(body);
}

function pixelButton(id, label, color, onClick) {
  return div().id(id).px(6).py(1).bg(color).border(2).border_color("#14101a").font_family(DOS).text_size(12).text_color("#14101a")
    .on_click((_e, cx) => { cx.stop_propagation(); onClick(cx); }).child(label);
}

const PANEL_MAX_H = 90;

function panelOpen(view, pr) {
  return (view.load("carrierPanel", {}) ?? {})[pr.number] === true;
}

function setPanelOpen(view, pr, open, cx) {
  view.save("carrierPanel", { ...(view.load("carrierPanel", {}) ?? {}), [pr.number]: open });
  cx.notify();
}

function busTab(view, s, bus, pr) {
  const ready = pr.status === "mergeable" && Boolean(view.goAction?.(pr));
  const busy = view.busy?.[view.carrierKey?.(pr)];
  const tab = div().id(`bar-tab-${pr.number}`).px(3).bg(ready ? "#46c45a" : "#fff4d6").border(2).border_color("#14101a")
    .whitespace_nowrap().font_family(DOS).text_size(Math.max(9, 3 * s)).text_color("#14101a")
    .on_click((_e, cx) => { cx.stop_propagation(); setPanelOpen(view, pr, true, cx); })
    .child(busy ? `#${pr.number} ...` : ready ? `#${pr.number} GO? ▸` : `#${pr.number} ▸`);
  return div().absolute().left(bus.x * s).top(Math.max(0, (bus.y - 5) * s))
    .child(ready ? tab.loop("opacity", { from: 1, to: 0.45, period: 700 }) : tab);
}

export function busControls(view, s, bus, pr, sceneW, sceneH) {
  if (!panelOpen(view, pr)) return busTab(view, s, bus, pr);
  const key = view.carrierKey?.(pr);
  const busy = view.busy?.[key];
  const outcome = view.outcome?.[key];
  const confirming = view.confirmMerge?.n === pr.number && Date.now() < view.confirmMerge.until;
  const batchLabel = (view.config?.batches?.label ?? "Batch").toUpperCase();
  const PW = Math.min(260, sceneW - 8);
  const panel = v_flex().w(PW).gap(3).p(4).bg("#fff4d6").border(2).border_color("#14101a")
    .child(h_flex().gap(6).items_center()
      .child(div().flex_1().min_w(0).truncate().font_family(DOS).text_size(12).text_color("#14101a").child(`${batchLabel} ${bus.batch ?? pr.batch ?? ""} · PR #${pr.number}`))
      .child(div().id(`bar-close-${pr.number}`).flex_none().px(3).border(1).border_color("#14101a").font_family(DOS).text_size(12).text_color("#14101a")
        .on_click((_e, cx) => { cx.stop_propagation(); setPanelOpen(view, pr, false, cx); }).child("✕")))
    .child(div().font_family(DOS).text_size(11).text_color("#14101a").child(pr.status));
  if (busy) {
    panel.child(div().font_family(DOS).text_size(12).text_color("#c0102a").child("Starting the engine..."));
  } else if (pr.status === "mergeable" && view.goAction?.(pr)) {
    panel.child(h_flex().gap(4).child(pixelButton(`bar-go-${pr.number}`, confirming ? "SURE? GO!" : "GO! (merge)", confirming ? "#ff6b7a" : "#46c45a", (cx) => view.merge(pr, cx))));
  }
  if (outcome) panel.child(div().font_family(DOS).text_size(11).text_color(outcome.ok ? "#2a8a3a" : "#c0102a").child(outcome.text.slice(0, 70)));
  const left = Math.max(4, Math.min(bus.x * s - 170, sceneW - PW - 4));
  const top = Math.max(0, Math.min((bus.y - 26) * s, sceneH - PANEL_MAX_H));
  return div().absolute().left(left).top(top).child(panel);
}

export function rulesBadge(view, d) {
  const issues = d?.contract ?? [];
  if (!issues.length) return null;
  const toggle = (_e, cx) => { cx.stop_propagation(); view.rulesOpen = !view.rulesOpen; cx.notify(); };
  return div().id("rules-badge").flex_none().px(4).py(1).rounded(3).bg("#3a0f14").border(1).border_color("#ff6b7a")
    .font_family(DOS).text_size(11).text_color("#ff6b7a").on_click(toggle)
    .child(`${view.rulesOpen ? "▾" : "▸"} RULES · ${issues.length} ISSUE${issues.length === 1 ? "" : "S"}`);
}

export function rulesList(view, d) {
  const issues = d?.contract ?? [];
  if (!view.rulesOpen || !issues.length) return null;
  const shown = issues.slice(0, 12);
  return v_flex().id("rules-list").p(6).gap(2).bg("#1a0b0e").border(2).border_color("#ff6b7a")
    .child(div().font_family(DOS).text_size(11).text_color("#ffb3bb").child("The state file breaks the session-ops contract. The orchestrator should fix these:"))
    .children(shown.map((v) => div().font_family(DOS).text_size(11).text_color("#ff6b7a").child(`${v.rule} · ${v.ref}: ${v.text}`)))
    .when(issues.length > shown.length, (el) => el.child(div().font_family(DOS).text_size(11).text_color("#ffb3bb").child(`+${issues.length - shown.length} more`)));
}

export function simBadge(view) {
  const issues = view.simIssues ?? [];
  if (!issues.length) return null;
  const toggle = (_e, cx) => { cx.stop_propagation(); view.simOpen = !view.simOpen; cx.notify(); };
  return div().id("sim-badge").flex_none().px(4).py(1).rounded(3).bg("#2e2208").border(1).border_color("#ffb84a")
    .font_family(DOS).text_size(11).text_color("#ffb84a").on_click(toggle)
    .child(`${view.simOpen ? "▾" : "▸"} SIM · ${issues.length} ISSUE${issues.length === 1 ? "" : "S"}`);
}

export function simList(view) {
  const issues = view.simIssues ?? [];
  if (!view.simOpen || !issues.length) return null;
  const shown = issues.slice(0, 12);
  return v_flex().id("sim-list").p(6).gap(2).bg("#1a1306").border(2).border_color("#ffb84a")
    .child(div().font_family(DOS).text_size(11).text_color("#ffd9a0").child("The simulator disagrees with the ledgers. These are bugs in the panel, not in the session:"))
    .children(shown.map((v) => div().font_family(DOS).text_size(11).text_color("#ffb84a").child(`${v.rule} · ${v.ref}: ${v.text}`)))
    .when(issues.length > shown.length, (el) => el.child(div().font_family(DOS).text_size(11).text_color("#ffd9a0").child(`+${issues.length - shown.length} more`)));
}

export function badges(view, d) {
  const rules = d?.contract?.length ? rulesBadge(view, d) : null;
  const sim = simBadge(view);
  if (!rules && !sim) return null;
  return h_flex().gap(6).when(Boolean(rules), (el) => el.child(rules)).when(Boolean(sim), (el) => el.child(sim));
}

export function auditWorld(view, now = Date.now()) {
  const eng = view.barEngine, d = view.barSnap;
  if (!eng || !d) return;
  const last = view.simAuditAt ?? -Infinity;
  if (now - last < 1000) return;
  if (now - last > 5000) view.simMemo = new Map();
  view.simAuditAt = now;
  view.simIssues = audit(eng, d, now, view.simMemo);
}

export function savedTheme(view, d) {
  return view.load("worldTheme", d?.config?.world?.default ?? "bar");
}

export function switchWorld(view, id) {
  setTheme(id);
  view.worldThemeId = id;
  view.save("worldTheme", id);
  view.barEngine = makeEngine((view.barEngine?.epoch ?? 0) + 1);
  view.barSyncedAt = null;
  view.simIssues = [];
  view.simAuditAt = null;
  view.tour = null;
}

function themePicker(view, eng, s, cfg) {
  const cur = theme().id;
  return h_flex().gap(4).flex_wrap().children(THEMES.map((th) => div().id(`theme-${th.id}`).px(6).py(1).rounded(4)
    .bg(th.id === cur ? "#2f6fdb" : "#2a2d36").border(1).border_color(th.id === cur ? "#5a8ff0" : "#3a3d48")
    .font_family(DOS).text_size(11).text_color(th.id === cur ? "#ffffff" : "#b8bcc8")
    .on_click((_e, cx) => {
      cx.stop_propagation();
      if (th.id === theme().id) return;
      switchWorld(view, th.id);
      cx.notify();
    })
    .child(th.name)))
    .when(Boolean(tourSteps(theme(), eng.features, cfg).length), (el) => el.child(div().id("guide").px(6).py(1).rounded(4).bg(view.tour != null ? "#e8b830" : "#3a3220").border(1).border_color("#e8b830")
      .font_family(DOS).text_size(11).text_color(view.tour != null ? "#14101a" : "#e8b830")
      .on_click((_e, cx) => { cx.stop_propagation(); view.tour = view.tour == null ? 0 : null; cx.notify(); })
      .child("? GUIDE")));
}

function tourOverlay(view, s, SW, SH, cfg) {
  const steps = tourSteps(theme(), view.barEngine?.features, cfg);
  const k = view.tour;
  if (k == null || !steps[k]) return null;
  const st = steps[k];
  const [x0, y0, x1, y1] = st.rect;
  const dim = "#000000";
  const boxW = Math.min(SW * s * 0.7, 270);
  const rightSide = (x0 + x1) / 2 < SW / 2;
  let left = rightSide ? (x1 + 3) * s : (x0 - 3) * s - boxW;
  if (left < 4 || left + boxW > SW * s - 4) left = Math.max(4, Math.min(SW * s - boxW - 4, ((x0 + x1) / 2) * s - boxW / 2));
  const overlaps = left < x1 * s && left + boxW > x0 * s;
  let top = overlaps ? (y1 + 3) * s : y0 * s;
  if (overlaps && top > SH * s - 170) top = Math.max(4, (y0 - 3) * s - 170);
  top = Math.max(4, Math.min(SH * s - 170, top));
  const btn = (id, label, on) => div().id(id).px(6).py(1).rounded(3).bg("#2a2d36").border(1).border_color("#5a5d68").text_size(11).text_color("#ffffff")
    .on_click((_e, cx) => { cx.stop_propagation(); on(); cx.notify(); }).child(label);
  return div().absolute().left(0).top(0).w(SW * s).h(SH * s)
    .child(div().absolute().left(0).top(0).w(SW * s).h(y0 * s).bg(dim).opacity(0.55))
    .child(div().absolute().left(0).top(y1 * s).w(SW * s).h(Math.max(0, (SH - y1) * s)).bg(dim).opacity(0.55))
    .child(div().absolute().left(0).top(y0 * s).w(x0 * s).h((y1 - y0) * s).bg(dim).opacity(0.55))
    .child(div().absolute().left(x1 * s).top(y0 * s).w(Math.max(0, (SW - x1) * s)).h((y1 - y0) * s).bg(dim).opacity(0.55))
    .child(div().absolute().left(x0 * s - 2).top(y0 * s - 2).w((x1 - x0) * s + 4).h((y1 - y0) * s + 4).border(2).border_color("#ffe14a").rounded(3)
      .loop("opacity", { from: 1, to: 0.4, period: 900 }))
    .child(v_flex().id("tour-box").absolute().left(left).top(top).w(boxW).p(8).gap(5).rounded(6).bg("#14161cf0").border(1).border_color("#ffe14a")
      .child(h_flex().justify_between().child(div().text_size(10).text_color("#9a9eab").child(`${k + 1} / ${steps.length}`))
        .child(div().id("tour-x").text_size(12).text_color("#cfd3dd").on_click((_e, cx) => { cx.stop_propagation(); view.tour = null; cx.notify(); }).child("✕")))
      .child(div().text_size(13).text_color("#ffe14a").child(st.title))
      .child(div().text_size(12).line_height("16px").text_color("#e8eaf0").child(st.text))
      .child(h_flex().gap(6).mt(2)
        .when(k > 0, (el) => el.child(btn("tour-back", "◀ BACK", () => { view.tour = k - 1; })))
        .child(k < steps.length - 1 ? btn("tour-next", "NEXT ▶", () => { view.tour = k + 1; }) : btn("tour-done", "DONE", () => { view.tour = null; }))));
}

export const ROOM_WINDOW = { mod: "session-ops-room", kind: "dialog", width: 0.7, height: 0.8 };
const LOOK_COLOR = { rc: "#b01c18", comment: "#1a5cb0" };

export function roomSpec(view, eng, d) {
  const Z = theme().world?.zones?.residents;
  const res = [...eng.ents.values()].filter((e) => e.role === "resident").sort((a, b) => String(a.tag).localeCompare(String(b.tag), undefined, { numeric: true }));
  if (!eng.features?.residents || !Z || !res.length) return null;
  const [iw, ih] = Array.isArray(eng.itemSize) ? eng.itemSize : [eng.itemSize?.w ?? 10, eng.itemSize?.h ?? 7];
  const items = res.map((e) => {
    const id = e.id.slice(4);
    return {
      id: e.tag,
      title: (d?.state?.items ?? []).find((x) => String(x.id) === id)?.title ?? "",
      sprite: A(e.sprite), w: 80, h: Math.round((80 * ih) / iw), color: LOOK_COLOR[e.kind] ?? LOOK_COLOR.comment,
      open: view.askSpec?.({ item: id }) ?? null,
    };
  });
  return { ...ROOM_WINDOW, props: { title: "ACCEPTED", note: `living in the ${theme().name.toLowerCase()}`, items } };
}

function showAllButton(view, eng, d, s) {
  const Z = theme().world?.zones?.residents;
  const count = [...eng.ents.values()].filter((e) => e.role === "resident").length;
  if (!eng.features?.residents || !Z || !count) return null;
  const open = (_e, cx) => {
    cx.stop_propagation();
    const spec = roomSpec(view, eng, d);
    if (spec) openOverlay(spec);
  };
  return div().id("show-all").absolute().left(Z[0] * s + 2).top(Z[1] * s + 2).px(4).py(1).rounded(3).bg("#14161ce8").border(1).border_color("#ffe14a")
    .font_family(DOS).text_size(Math.max(10, 3 * s)).text_color("#ffe14a").on_click(open).child(`SHOW ALL · ${count}`);
}

function makeEngine(epoch = 1) {
  const eng = new WorldEngine(theme().world, Date.now());
  eng.epoch = epoch;
  return eng;
}

export function renderWorld(view, t, d, cx) {
  view.worldThemeId = savedTheme(view, d);
  setTheme(view.worldThemeId);
  const eng = (view.barEngine ??= makeEngine());
  if (d && d.at !== view.barSyncedAt) {
    sync(eng, d);
    view.barSyncedAt = d.at;
    view.barSnap = d;
  }
  if (!view.barTimer) {
    view.barTimer = true;
    eng.tick();
    cx.timer.every(TICK_MS, (cx) => {
      if (view.mode !== "world") return;
      setTheme(view.worldThemeId);
      view.barEngine.tick();
      auditWorld(view);
      cx.notify();
    });
  }
  const width = (view.size?.width ?? 520) - 24;
  const height = (view.size?.height ?? 900) - 178;
  const SW = eng.W, SH = eng.H;
  const s = Math.max(1.2, Math.min(width / SW, height / SH));
  const busEnt = eng.ents.get("bus");
  const pr = eng.world.bus?.pr;
  const scene = div().id("map-scene").relative().w(SW * s).h(SH * s).overflow_hidden()
    .on_click((_e, cx) => { eng.selected = null; cx.notify(); })
    .child(image(theme().background).absolute().left(0).top(0).w(SW * s).h(SH * s))
    .when(theme().glow !== null, (el) => el.child(div().absolute().left(34 * s).top(3 * s).w(44 * s).h(6 * s).bg(theme().glow ?? "#ff4fd8").opacity(0.08).loop("opacity", { from: 0.04, to: 0.16, period: 1900 })))

    .children([...eng.ents.values()].sort((a, b) => (a.role === "vehicle") - (b.role === "vehicle") || a.y - b.y).map((e) => entityEl(view, eng, s, e)))
    .when(Boolean(busEnt && pr && pr.state === "OPEN" && !eng.world.bus?.leaving), (el) => el.child(busControls(view, s, busEnt, pr, SW * s, SH * s)))
    .when(Boolean(busEnt && eng.riders?.length), (el) => el.child(h_flex().absolute().left(busEnt.x * s).top((busEnt.y + 10) * s).gap(1)
      .children(eng.riders.map((id) => { const it = eng.world.items.get(id); return div().px(1).bg(it?.kind === "rc" ? "#b01c18" : "#1a5cb0").border(1).border_color("#14101a")
        .font_family(DOS).text_size(Math.max(9, 3 * s)).text_color("#ffffff").child(id); }))))
    .when(view.tour == null, (el) => { const b = showAllButton(view, eng, d, s); return b ? el.child(b) : el; })
    .when(view.tour != null, (el) => { const o = tourOverlay(view, s, SW, SH, d?.config); return o ? el.child(o) : el; });
  const lines = [eng.info(), ...eng.log].filter(Boolean).slice(0, 4);
  const top = badges(view, d), simIssues = simList(view);
  return v_flex().gap(6).w(SW * s)
    .child(themePicker(view, eng, s, d?.config))
    .when(Boolean(top), (el) => el.child(top))
    .when(Boolean(view.rulesOpen && d?.contract?.length), (el) => el.child(rulesList(view, d)))
    .when(Boolean(simIssues), (el) => el.child(simIssues))
    .child(scene)
    .child(v_flex().w(SW * s).p(6).gap(2).bg("#0000aa").border(2).border_color("#aaaaaa")
      .children(lines.map((l, i) => div().font_family(DOS).text_size(12).text_color(i === 0 ? "#ffff55" : "#aaaaaa").child(l))));
}
