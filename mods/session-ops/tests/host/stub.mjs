export const host = (globalThis.__host ??= { opened: [], closed: [], execs: [], props: {}, colors: {} });

export function resetHost(props = {}) {
  host.opened.length = 0;
  host.closed.length = 0;
  host.execs.length = 0;
  host.props = props;
  host.results = [];
  delete host.appHome;
  delete host.checking;
}

function el(kind, ...args) {
  const node = { kind, args, children: [], style: {}, handlers: {} };
  const proxy = new Proxy(function () {}, {
    get(_t, k) {
      if (k === "__node") return node;
      if (k === "then" || typeof k === "symbol") return undefined;
      return (...a) => {
        if (k === "child") { if (a[0] != null && a[0] !== false) node.children.push(a[0]); }
        else if (k === "children") node.children.push(...(a[0] ?? []).filter((x) => x != null && x !== false));
        else if (k === "when") return a[0] ? a[1](proxy) : proxy;
        else if (k.startsWith("on_")) node.handlers[k] = a.at(-1);
        else node.style[k] = a.length === 0 ? true : a.length === 1 ? a[0] : a;
        return proxy;
      };
    },
  });
  return proxy;
}

export const div = () => el("div");
export const image = (src) => el("image", src);
export const svg = () => el("svg");
export const v_flex = () => el("div");
export const h_flex = () => el("div");
export const TextView = { markdown: (id, text) => el("markdown", id, text) };
export const Input = { new: (state) => el("input", state) };
export const InputState = {
  new: (opts) => {
    const handlers = {};
    let value = "";
    return { opts, handlers, on: (ev, f) => { handlers[ev] = f; }, focus() {}, release() {}, value: () => value, set_value: (v) => { value = v; } };
  },
};
export const ScrollHandle = { new: () => ({ scroll_to_item() {}, release() {} }) };
export class View {}
export const Anchor = {};
export const Element = {};
export const NativeElement = {};
export const ClickEvent = {};
export const Context = {};

export const openOverlay = (spec) => { host.opened.push(spec); return `ov-${host.opened.length}`; };
export const closeOverlay = (id) => { host.closed.push(id); return null; };
export const props = () => host.props;
export const theme = () => new Proxy({ name: "Test" }, { get: (t, k) => t[k] ?? host.colors[k] ?? "#808080" });
export const checking = () => host.checking ?? true;
export const exec = async (cmd, args, opts) => {
  host.execs.push({ cmd, args, opts });
  const next = host.results?.shift();
  if (typeof next === "function") return next();
  return next ?? { code: 0, stdout: "", stderr: "" };
};
export const appHome = () => host.appHome ?? "/nonexistent/herdr-app";
export const home = () => "/nonexistent";
export const panes = () => [];
export const spaces = () => [];
export const focused = () => null;
export const run = () => null;
export const notify = () => "n-1";
export const playSound = () => null;
export const setBadge = () => null;
export const watchFolder = () => new Promise(() => {});
export const readTextFile = async () => null;

if (!globalThis.localStorage) {
  const m = new Map();
  globalThis.localStorage = { getItem: (k) => (m.has(k) ? m.get(k) : null), setItem: (k, v) => m.set(k, String(v)), removeItem: (k) => m.delete(k) };
}

export const node = (x) => x?.__node ?? null;

export function pathTo(root, id, trail = []) {
  const n = node(root);
  if (!n) return null;
  const here = [...trail, n];
  if (n.style.id === id) return here;
  for (const c of n.children) {
    const found = pathTo(c, id, here);
    if (found) return found;
  }
  return null;
}

export function fakeCx() {
  const cx = { stopped: false, spawned: [], notify() {}, stop_propagation() { cx.stopped = true; }, propagate() { cx.stopped = false; },
    spawn(f) { const p = f(cx); cx.spawned.push(p); return p; }, timer: { every() {}, after() {} } };
  return cx;
}

function dispatch(nodes, cx) {
  for (const n of nodes) {
    n.handlers.on_click?.({ click_count: 1, modifiers: {} }, cx);
    if (cx.stopped) break;
  }
  return cx;
}

export function clickId(root, id) {
  const path = pathTo(root, id);
  if (!path) throw new Error(`no element ${id}`);
  return dispatch([...path].reverse(), fakeCx());
}

export function clickAt(scene, x, y) {
  const s = node(scene);
  const hits = s.children.map(node).filter((n) => n && n.handlers.on_click).filter((n) => {
    const left = n.style.left ?? 0, top = n.style.top ?? 0;
    const body = node(n.children[0]);
    const w = body?.style.w ?? n.style.w ?? 0, h = body?.style.h ?? n.style.h ?? 0;
    return x >= left && x < left + w && y >= top && y < top + h;
  });
  return dispatch([...hits.reverse(), s], fakeCx());
}
