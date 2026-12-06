import { View, div, image } from "gpui-kit";
import { v_flex, h_flex, TextView, InputState, Input, ScrollHandle } from "gpui-base";
import { props, closeOverlay, exec, appHome, checking } from "herdr";
import * as fs from "fs/promises";
import { newChat, restore, remember, runTurn, runSummary, retrySummary, split, aboutRows } from "./chat.js";

const DOS = "PxPlus IBM VGA 8x16";
const INK = "#14101a";
const PAPER = "#fff4d6";
const C = { text: "#e8eaf0", muted: "#cfd3dd", dim: "#9a9eab", warn: "#ffcc33", err: "#ff6b7a", log: "#0000aa", logLine: "#aaaaaa", logKey: "#ffff55", go: "#46c45a", off: "#5a5d68" };
const BAR_LOOK = { world: "bar", name: "BAR", font: DOS, ground: "#1a0f0a", floor: "#29160e", accent: "#ffb347", sprite: null, tag: null };

export function lookOf(p) {
  const look = { ...BAR_LOOK, ...(p?.look ?? {}) };
  const card = p?.card ?? {};
  return { ...look, tag: look.tag ?? { text: String(card.label ?? card.id ?? "item"), bg: "#e0a020", fg: INK } };
}

const storeDir = () => `${appHome()}/data/session-ops-ask`;
const storeFile = () => `${storeDir()}/chats.json`;

async function readAll() {
  try { return JSON.parse(await fs.readFile(storeFile(), "utf8")) ?? {}; } catch { return {}; }
}

export default class AskWindow extends View {
  given() {
    return props() ?? {};
  }

  init(_props, cx) {
    this.chat = newChat();
    this.loaded = false;
    this.toEnd = true;
    this.scroll = ScrollHandle.new();
    this.input = InputState.new({ placeholder: "Ask about this item…" });
    this.input.on("submit", (_e, cx) => this.send(cx));
    this.input.focus();
    const key = this.given().chat?.storeKey;
    cx.spawn(async (cx) => {
      if (key) {
        const saved = restore((await readAll())[key]);
        if (!this.chat.messages.length) this.chat = saved;
      }
      this.loaded = true;
      this.toEnd = true;
      cx.notify();
      if (this.chat.busy) this.watch(key, cx);
      else await this.summarize(cx);
    });
  }

  watch(key, cx) {
    cx.timer.every(1000, async (cx) => {
      if (!this.chat.busy || this.running) return;
      const saved = restore((await readAll())[key]);
      if (saved.busy) return;
      this.chat = saved;
      this.toEnd = true;
      cx.notify();
    });
  }

  turnContext(cx) {
    return {
      spec: this.given().chat,
      exec: exec,
      changed: async () => { this.toEnd = true; cx.notify(); await this.persist(); },
    };
  }

  async track(cx, run) {
    this.running = true;
    try { await run(this.chat, this.turnContext(cx)); } finally { this.running = false; }
  }

  summarize(cx) {
    return this.track(cx, runSummary);
  }

  retry(cx) {
    return this.track(cx, retrySummary);
  }

  async persist() {
    const key = this.given().chat?.storeKey;
    if (!key || checking()) return;
    try {
      await fs.mkdir(storeDir(), { recursive: true });
      await fs.writeFile(storeFile(), JSON.stringify(remember(await readAll(), key, this.chat)));
    } catch {}
  }

  send(cx) {
    const spec = this.given().chat;
    const text = this.input.value();
    if (!this.loaded || this.chat.busy || !spec || !text.trim()) return;
    this.input.set_value("");
    const context = this.turnContext(cx);
    cx.spawn(() => runTurn(this.chat, { ...context, text }));
  }

  async close() {
    try { this.input?.release(); } catch {}
    try { this.scroll?.release(); } catch {}
  }

  render() {
    const p = this.given();
    const card = p.card ?? {};
    const look = lookOf(p);
    const font = look.font || DOS;
    const overlay = p.overlay;
    const shut = () => { if (overlay) closeOverlay(overlay); };
    const chat = this.chat;
    const dos = (size, color) => div().font_family(font).text_size(size).text_color(color);
    const heading = (text) => h_flex().pt(8).gap(8).items_center()
      .child(dos(13, look.accent).flex_none().child(text))
      .child(div().flex_1().h(2).bg(look.accent).opacity(0.45));
    const fact = (r) => h_flex().gap(10).items_start().text_size(12).line_height("17px")
      .child(dos(12, C.logKey).w(132).flex_none().child(r.name.toUpperCase()))
      .child(div().flex_1().min_w(0).text_color(r.key === "question" ? C.warn : "#ffffff")
        .child(r.key === "link" ? TextView.markdown(`about-link-${r.value.length}`, r.value).selectable(true) : r.value));
    const { summary, rest } = split(chat);
    const line = (m, i) => m.who === "claude"
      ? div().w_full().p(8).bg(look.floor).border(2).border_color(look.accent).text_size(12.5).text_color(C.text)
        .child(TextView.markdown(`ask-md-${i}-${m.text.length}`, m.text).selectable(true))
      : m.who === "error"
        ? div().w_full().text_size(12).text_color(C.err).child(m.text)
        : h_flex().w_full().gap(8).items_start().text_size(12.5)
          .child(dos(13, look.accent).flex_none().child("YOU>"))
          .child(div().flex_1().min_w(0).text_color(C.muted).child(m.text));
    const rows = aboutRows(card);
    const body = [
      dos(16, "#ffffff").line_height("20px").child(card.title || "(no title)"),
      heading("ABOUT THIS ITEM"),
      v_flex().p(8).gap(5).bg(C.log).border(2).border_color(C.logLine)
        .children(rows.length ? rows.map(fact) : [dos(12, C.logLine).child("THE PANEL HAS NOTHING MORE ON THIS ITEM.")]),
      heading("WHAT THIS IS"),
      ...(!this.loaded ? [dos(12, C.dim).child("LOADING THE CONVERSATION...")]
        : summary?.who === "error"
          ? [h_flex().gap(8).items_center().text_size(12).text_color(C.err).child(summary.text)
            .child(dos(12, look.accent).id("ask-retry").flex_none().cursor_pointer().child("retry")
              .on_click((_e, cx) => { cx.stop_propagation(); this.retry(cx); }))]
          : summary ? [line(summary, 0)]
            : chat.busy ? [dos(13, look.accent).child("SUMMARIZING...").loop("opacity", { from: 1, to: 0.35, period: 700 })]
              : []),
      heading("ASK"),
      ...(!this.loaded ? []
        : rest.length ? rest.map((m, i) => line(m, i + 1))
        : summary || !chat.busy ? [div().text_size(12).text_color(C.dim).child("Ask anything about this item. A read-only Claude session answers; it can ask the orchestrator for changes but never makes them.")] : []),
      ...(chat.busy && (summary || chat.messages.length) ? [dos(13, look.accent).child("THINKING...").loop("opacity", { from: 1, to: 0.35, period: 700 })] : []),
    ];
    if (this.toEnd) {
      this.toEnd = false;
      try { this.scroll.scroll_to_item(body.length - 1); } catch {}
    }
    const ready = this.loaded && !chat.busy;
    const tag = look.tag;
    return v_flex().id("ask-window").size_full().p(3).bg(INK)
      .on_key_down((e, cx) => { if (e.key === "escape") { cx.stop_propagation(); shut(); } })
      .child(v_flex().id("ask-frame").size_full().bg(look.ground).border(2).border_color(look.accent).text_color("#ffffff")
        .child(h_flex().id("ask-title").flex_none().h(54).px(10).gap(10).items_center().bg(PAPER).border_b(2).border_color(INK)
          .child(div().id("ask-sprite").flex_none().w(48).h(40).flex().items_center().justify_center().bg(look.floor).border(2).border_color(INK)
            .when(Boolean(look.sprite), (el) => el.child(image(look.sprite).w(40).h(28))))
          .child(v_flex().flex_1().min_w(0).gap(3)
            .child(h_flex().gap(8).items_center()
              .child(dos(16, tag.fg).flex_none().px(4).bg(tag.bg).border(2).border_color(INK).child(tag.text))
              .when(Boolean(card.kindLabel), (el) => el.child(dos(13, INK).flex_none().child(String(card.kindLabel).toUpperCase()))))
            .child(dos(11, "#6a5a40").child(`ASK THE ${String(look.name).toUpperCase()}`)))
          .child(dos(13, INK).id("ask-close").flex_none().px(6).py(1).bg(PAPER).border(2).border_color(INK)
            .on_click((_e, cx) => { cx.stop_propagation(); shut(); }).child("✕ CLOSE")))
        .child(v_flex().id("ask-scroll").flex_1().min_h(0).overflow_y_scrollbar().track_scroll(this.scroll).px(14).py(12).gap(8).children(body))
        .child(h_flex().flex_none().px(10).py(8).gap(8).items_center().bg(look.floor).border_t(2).border_color(INK)
          .child(div().id("ask-field").flex_1().min_w(0).h(30).px(8).flex().items_center().bg("#000000aa").border(2).border_color(INK).cursor_text()
            .child(Input.new(this.input).w_full().h_full().text_size(12.5).text_color("#ffffff")))
          .child(dos(13, INK).id("ask-send").flex_none().px(10).py(3)
            .bg(ready ? C.go : C.off).border(2).border_color(INK)
            .when(ready, (el) => el.on_click((_e, cx) => { cx.stop_propagation(); this.send(cx); }))
            .child(chat.busy ? "..." : "SEND"))));
  }
}
