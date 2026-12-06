import { View, div, image } from "gpui-kit";
import { v_flex, h_flex } from "gpui-base";
import { props, openOverlay, closeOverlay } from "herdr";

const DOS = "PxPlus IBM VGA 8x16";

export default class Room extends View {
  init(_props, cx) {}

  given() {
    return props() ?? {};
  }

  pick(it, open = openOverlay, close = closeOverlay) {
    if (!it?.open) return null;
    const own = this.given().overlay;
    if (own) close(own);
    return open(it.open);
  }

  render() {
    const { title = "Room", note = "", items = [], ground = "#1d2a1d", overlay } = this.given();
    const close = (_e, cx) => { cx.stop_propagation(); if (overlay) closeOverlay(overlay); };
    const card = (it) => v_flex().id(`room-${it.id}`).w(168).p(8).gap(6).items_center().rounded(6).bg("#00000040").border(1).border_color("#ffffff22")
      .when(Boolean(it.open), (el) => el.hover((s) => s.border_color("#ffe14a")).on_click((_e, cx) => { cx.stop_propagation(); this.pick(it); }))
      .child(div().w(80).h(64).flex().items_center().justify_center().child(image(it.sprite).w(it.w ?? 80).h(it.h ?? 64)))
      .child(div().px(4).bg(it.color ?? "#b01c18").border(1).border_color("#14101a").font_family(DOS).text_size(13).text_color("#ffffff").child(it.id))
      .child(div().w_full().text_size(11.5).line_height("15px").text_color("#e8eaf0").text_center().child(it.title ?? ""));
    return v_flex().size_full().bg(ground).text_color("#ffffff")
      .child(h_flex().flex_none().h(40).px(14).gap(10).items_center().justify_between().bg("#00000055").border_b(1).border_color("#ffffff22")
        .child(h_flex().gap(10).items_center()
          .child(div().font_family(DOS).text_size(15).text_color("#ffe14a").child(title))
          .child(div().text_size(12).text_color("#cfd3dd").child(`${items.length}`))
          .when(Boolean(note), (el) => el.child(div().text_size(12).text_color("#9a9eab").child(note))))
        .child(div().id("room-close").px(8).py(2).rounded(4).bg("#2a2d36").border(1).border_color("#5a5d68").text_size(12).on_click(close).child("✕ close")))
      .child(div().id("room-scroll").flex_1().min_h(0).overflow_y_scroll().p(14)
        .child(h_flex().flex_wrap().gap(12).children(items.map(card))));
  }
}
