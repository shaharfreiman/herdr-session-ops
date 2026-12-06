import { tword, tname, tsay, tfill } from "../themes.js";

export const TICK_MS = 1200;
const WALK = 16;
const DRIVE = 70;
const BOARD_WAIT_MS = 20000;
const PERSON = [10, 7];
const AT_COUNTER = new Set(["talk", "asking", "angry"]);
const PART_FEATURE = { carrier: "carrier", scout: "scout", courier: "courier", resident: "residents" };

const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y);
const rnd = (seed) => { let s = seed >>> 0; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); };
const hash = (str) => [...String(str)].reduce((h, c) => (h * 31 + c.charCodeAt(0)) >>> 0, 7);
const pick = (arr, k) => arr[((k % arr.length) + arr.length) % arr.length];

export class WorldEngine {
  constructor(world, now = Date.now(), { live = true } = {}) {
    this.spec = world;
    this.k = world.scale ?? 1;
    this.itemSize = world.sizes?.item ?? PERSON;
    this.staffSize = world.sizes?.staff ?? PERSON;
    this.W = world.W;
    this.H = world.H;
    this.live = live;
    this.features = { carrier: true, scout: true, courier: true, residents: true };
    this.ents = new Map();
    this.selected = null;
    this.epoch = 0;
    this.reset(now);
  }

  reset(now = Date.now()) {
    this.epoch += 1;
    this.seats = new Map();
    this.pools = new Map();
    this.world = { items: new Map(), fixers: [], promoter: "smoke", taxi: "parked", bus: null };
    this.t0 = now;
    this.log = [tsay("open")];
    for (const e of this.ents.values()) e.gen = (e.gen ?? 0) + 1;
    this.ents.clear();
  }

  say(line) {
    this.log = [line, ...this.log.filter((l) => l !== line)].slice(0, 4);
  }

  ent(id, init) {
    let e = this.ents.get(id);
    if (!e) {
      e = { id, x: init.x, y: init.y, path: [], arriveAt: 0, dur: 0, gen: 0, ...init };
      this.ents.set(id, e);
    }
    return e;
  }

  goto(e, target, speed = WALK) {
    if (!target) return;
    if (e.snap) {
      e.snap = false;
      Object.assign(e, { x: target.x, y: target.y, path: [], dur: 0 });
      return;
    }
    const last = e.path.length ? e.path[e.path.length - 1] : e;
    if (dist(last, target) < 0.5) return;
    e.path = e.role === "vehicle" || e.zone === "free" ? [target] : this.spec.nav.findPath(e, target, e.zone);
    e.speed = speed * this.k;
  }

  teleport(e, p) {
    Object.assign(e, { x: p.x, y: p.y, path: [], dur: 0 });
    e.gen += 1;
  }

  arrived(e, p, tol = 1) {
    return !e.moving && !e.path.length && dist(e, p) < tol * this.k;
  }

  step(now) {
    for (const e of this.ents.values()) {
      e.moving = now < e.arriveAt;
      if (e.moving || !e.path.length) continue;
      const next = e.path.shift();
      e.dur = Math.round((dist(e, next) / (e.speed ?? WALK)) * 1000);
      e.x = next.x;
      e.y = next.y;
      e.arriveAt = now + e.dur;
      e.moving = e.dur > 0;
    }
  }

  tick(now = Date.now()) {
    this.direct(now);
    this.step(now);
  }

  pool(name, spots, ids, now) {
    let p = this.pools.get(name);
    if (!p) this.pools.set(name, (p = new Map()));
    for (const id of [...p.keys()]) if (!ids.includes(id)) p.delete(id);
    const taken = new Set([...p.values()].map((v) => v.k));
    const L = spots.length;
    const gcd = (a, b) => (b ? gcd(b, a % b) : a);
    const stride = [7, 5, 3, 2, 1].find((s) => gcd(s, L) === 1);
    const free = (seed) => {
      for (let lap = 0; ; lap++) for (let n = 0; n < L; n++) {
        const k = lap * L + ((seed + n * stride) % L);
        if (!taken.has(k)) return k;
      }
    };
    const dwell = (id) => (90 + (hash(`${id}:${now}`) % 210)) * 1000;
    let moved = false;
    for (const id of ids) {
      let v = p.get(id);
      if (!v) {
        v = { k: free(hash(id)), until: now + dwell(id) };
        taken.add(v.k);
        p.set(id, v);
      } else if (v.k >= L && free(hash(id)) < v.k) {
        taken.delete(v.k);
        v.k = free(hash(id));
        taken.add(v.k);
      } else if (now > v.until && !moved && spots.length > ids.length) {
        taken.delete(v.k);
        v.k = free(hash(id) + Math.floor(now / 1000));
        v.until = now + dwell(id);
        taken.add(v.k);
        moved = true;
      }
    }
    return new Map(ids.map((id) => [id, this.spotAt(spots, p.get(id).k)]));
  }

  spotAt(spots, k) {
    this.laid ??= new WeakMap();
    const laid = this.laid.get(spots) ?? [...spots];
    this.laid.set(spots, laid);
    const L = spots.length, nav = this.spec.nav;
    const walkable = (q) => !nav || nav.walkableFoot(q.x + nav.foot.x, q.y + nav.foot.y);
    const clear = (q) => walkable(q) && laid.every((o) => Math.hypot(o.x - q.x, o.y - q.y) >= 3 * this.k);
    while (laid.length <= k) {
      const n = laid.length, i = n % L, lap = Math.floor(n / L), s = spots[i];
      const toward = (t, g) => ({ x: Math.round(s.x + (t.x - s.x) * g), y: Math.round(s.y + (t.y - s.y) * g) });
      const near = [spots[i + 1], spots[i - 1], spots[(i + 1) % L]].filter((t) => t && t !== s);
      const f = lap / (lap + 2);
      const rings = [1, 2, 3, 4].flatMap((r) => { const d = 6 * this.k * (lap + r - 1); return [[d, 0], [-d, 0], [0, d], [0, -d], [d, d], [-d, d], [d, -d], [-d, -d]].map(([x, y]) => ({ x: s.x + x, y: s.y + y })); });
      const options = [...near.flatMap((t) => [toward(t, f), toward(t, f / 2), toward(t, (1 + f) / 2)]), ...rings];
      laid.push({ ...s, ...(options.find(clear) ?? options.find(walkable) ?? s) });
    }
    return laid[k];
  }

  seatOf(id, n) {
    if (!this.seats.has(id)) {
      const taken = new Set(this.seats.values());
      const gcd = (a, b) => (b ? gcd(b, a % b) : a);
      const stride = [3, 2, 1].find((s) => gcd(s, n) === 1);
      let k = [...Array(n).keys()].map((i) => (i * stride) % n).find((i) => !taken.has(i));
      for (k ??= n; taken.has(k); k++);
      this.seats.set(id, k);
    }
    return this.seats.get(id);
  }

  direct(now) {
    const S = this.spec.spots, w = this.world;
    const r = rnd(Math.floor(now / TICK_MS));
    const items = [...w.items.values()];
    const live = new Set();
    const clinicMode = this.spec.fixing === "clinic";
    const counterStages = new Set([...AT_COUNTER, ...(clinicMode ? [] : ["fixing"])]);

    for (const id of [...this.seats.keys()]) if (!items.some((i) => i.id === id && counterStages.has(i.stage))) this.seats.delete(id);
    const lineIds = items.filter((i) => i.stage === "line").map((i) => i.id).sort();
    const servedIds = items.filter((i) => i.stage === "served").map((i) => i.id).sort();
    const sharedServed = !S.served;
    const hangAt = this.pool("hang", S.hang, sharedServed ? [...lineIds, ...servedIds] : lineIds, now);
    const servedAt = sharedServed ? hangAt : this.pool("served", S.served, servedIds, now);
    const readyAt = this.pool("ready", S.ready, items.filter((i) => i.stage === "ready").map((i) => i.id).sort(), now);
    const fixerOf = new Map();
    w.fixers.forEach((f, k) => { for (const id of [f.item, ...(f.items ?? [])]) if (!fixerOf.has(id)) fixerOf.set(id, { f, k }); });
    const bed = new Map();
    for (const f of w.fixers) for (const id of [f.item, ...(f.items ?? [])]) {
      const it = w.items.get(id);
      if (it && it.kind !== "task" && it.stage === "fixing" && fixerOf.get(id)?.f === f && !bed.has(id)) bed.set(id, bed.size);
    }
    for (const it of items) if (it.kind !== "task" && it.stage === "fixing" && !bed.has(it.id)) bed.set(it.id, bed.size);

    for (const it of items) {
      if (it.stage === "in_taxi" || it.stage === "gone" || it.stage === "on_bus") continue;
      const look = it.kind === "task" ? `${this.spec.sprites.task ?? "walker"}_${hash(it.title ?? it.id) % (this.spec.sprites.walkers ?? 3)}` : `${it.kind === "rc" ? "rc" : "cmt"}_${hash(it.id) % 6}`;
      const spawn = it.from === "taxi" ? S.courier.curb : it.from === "bus" ? S.carrier.door : S.intake.spawn;
      const e = this.ent(it.id, { sprite: look, size: this.itemSize, x: spawn.x, y: spawn.y, kind: it.kind, tag: it.label ?? it.id, role: "item", snap: Boolean(it.placed) });
      it.placed = false;
      live.add(it.id);
      const disguised = this.spec.disguise !== false && (it.stage === "passing" || it.stage === "convinced");
      e.sprite = disguised ? `walker_${hash(it.id) % (this.spec.sprites.walkers ?? 3)}` : look;
      e.tag = disguised ? null : it.label ?? it.id;
      e.alert = it.stage === "asking";
      e.bubble = null;
      e.drink = false;
      e.prop = null;
      const seat = counterStages.has(it.stage) || it.stage === "angry" ? this.spotAt(S.seats, this.seatOf(it.id, S.seats.length)) : null;
      switch (it.stage) {
        case "line": {
          const spot = hangAt.get(it.id);
          this.goto(e, spot);
          if (r() < 0.14) e.bubble = tword(`hang_${spot.act}`, r);
          break;
        }
        case "served": {
          const spot = servedAt.get(it.id);
          this.goto(e, spot);
          e.drink = true;
          if (r() < 0.12) e.bubble = tword(sharedServed ? `hang_${spot.act}` : "served", r);
          break;
        }
        case "asking":
          this.goto(e, seat);
          if (r() < 0.4) e.bubble = tword("ask", r);
          break;
        case "talk":
          this.goto(e, seat);
          if (!e.moving && !e.path.length && Math.floor(now / 1800) % 2 === 0) e.bubble = tword("talk", r);
          break;
        case "fixing": {
          if (!clinicMode) {
            this.goto(e, seat);
            if (r() < 0.12) e.bubble = tword("fixing", r);
            break;
          }
          const fx = fixerOf.get(it.id);
          if (it.kind === "task") {
            this.goto(e, this.spotAt(S.clinic.visitors ?? S.seats, fx ? fx.k : 0));
            if (r() < 0.08) e.bubble = tword("talk", r);
          } else if (fx && (fx.f.state === "escorting" || fx.f.state === "atpass")) {
            const chef = this.ents.get(`chef-${fx.f.id}`);
            this.goto(e, chef ? { x: chef.x + 6, y: chef.y + 2 } : S.clinic.handoff);
          } else {
            this.goto(e, this.spotAt(S.clinic.patients, bed.get(it.id) ?? 0));
            if (r() < 0.12) e.bubble = tword("fixing", r);
          }
          break;
        }
        case "ready":
          this.goto(e, readyAt.get(it.id));
          if (this.arrived(e, readyAt.get(it.id))) e.prop = this.spec.readyProp ?? null;
          if (r() < 0.12) e.bubble = tword("stop", r);
          break;
        case "boarding":
        case "aboard": {
          const door = S.carrier.door;
          this.goto(e, door);
          if (this.arrived(e, door)) it.stage = "on_bus";
          break;
        }
        case "passing":
          this.goto(e, S.intake.meet, 12);
          if (this.arrived(e, S.intake.meet) && w.promoterAt) { it.stage = "convinced"; it.until = now + 3600; }
          break;
        case "convinced":
          e.bubble = Math.floor(now / 1200) % 2 ? tword("convinced", r) : null;
          if (now > it.until) { it.stage = it.next ?? "line"; it.next = null; it.escort = true; }
          break;
        case "angry":
          this.goto(e, seat);
          e.bubble = tword("angry", r);
          if (this.arrived(e, seat)) it.stage = "asking";
          break;
        case "thrown_out":
          this.goto(e, S.pushback.door, 30);
          e.bubble = tword("thrown", r);
          if (this.arrived(e, S.pushback.door)) it.stage = "tossed";
          break;
        case "tossed":
          this.goto(e, S.pushback.toss, 70);
          e.bubble = tword("tossed", r);
          if (this.arrived(e, S.pushback.toss)) { it.stage = "walk_off"; it.until = now + 1500; }
          break;
        case "walk_off":
          if (now > it.until) this.goto(e, S.pushback.off, 9);
          if (r() < 0.3) e.bubble = tword("walkoff", r);
          if (this.arrived(e, S.pushback.off)) it.stage = "gone";
          break;
        case "leaving":
          this.goto(e, S.exit, 12);
          if (this.arrived(e, S.exit)) it.stage = "gone";
          break;
        case "leaving_taxi": {
          const byTaxi = !S.residentGate && this.features.courier;
          const to = S.residentGate ?? (byTaxi ? S.courier.curb : S.exit);
          this.goto(e, to);
          if (this.arrived(e, to)) { it.stage = "gone"; if (byTaxi && w.taxi === "parked") w.taxi = "out"; }
          break;
        }
      }
    }
    for (const id of [...this.ents.keys()]) {
      const e = this.ents.get(id);
      if (e.role === "item" && !live.has(id)) this.ents.delete(id);
    }

    const F = this.features;
    for (const id of [...this.ents.keys()]) {
      const part = this.ents.get(id).part;
      if (part && !F[PART_FEATURE[part]]) this.ents.delete(id);
    }
    if (F.residents) this.residents(now, r);
    this.orchestrator(now, r, items, clinicMode);
    this.fixers(now, r, clinicMode);
    if (F.scout) this.scout(now, r, items);
    if (F.courier) this.courier(now, r);
    if (F.carrier) this.carrier(now, r);
    for (const d of this.spec.decor ?? []) this.ent(`decor-${d.id}`, { ...d, role: "decor", zone: "free", size: d.size, sprite: d.sprite });
  }

  residents(now, r) {
    const R = this.spec.spots.residents;
    if (!R) return;
    const list = this.accepted ?? [];
    const ids = list.map((a) => a.id);
    const at = this.pool("residents", R, ids, now);
    for (const id of [...this.ents.keys()]) if (id.startsWith("res-") && !ids.includes(id.slice(4))) this.ents.delete(id);
    for (const { id, kind, label } of list) {
      const spot = at.get(id);
      const tag = label ?? id;
      const e = this.ent(`res-${id}`, { sprite: `${kind === "rc" ? "rc" : "cmt"}_${hash(id) % 6}`, size: this.itemSize, x: spot.x, y: spot.y, kind, tag, role: "resident", part: "resident", dim: true, name: tfill(this.spec.residentName ?? "{id}: accepted, lives here now", { id: tag }) });
      this.goto(e, spot, 6);
      e.bubble = r() < 0.04 ? tword("resident", r) : null;
    }
  }

  orchestrator(now, r, items, clinicMode) {
    const S = this.spec.spots, w = this.world;
    const o = this.ent("bartender", { sprite: "bartender", size: this.staffSize, x: S.orch.home.x, y: S.orch.home.y, role: "staff", zone: S.orch.zone ?? null, name: tname("bartender") });
    o.name = tname("bartender");
    o.bubble = null;
    o.ring = false;
    o.drink = false;
    const stand = (seatSpot) => (S.orch.stand ? S.orch.stand(seatSpot) : { x: seatSpot.x, y: seatSpot.y - 10 });
    const asking = items.find((i) => i.stage === "asking") ?? (w.bus?.asking ? { id: "bus" } : null);
    const talking = items.find((i) => i.stage === "talk");
    const waiting = !clinicMode && w.fixers.find((f) => f.state === "atpass");
    if (!clinicMode && w.delivery) {
      const seat = this.spotAt(S.seats, this.seatOf(w.delivery.item, S.seats.length));
      o.drink = true;
      this.goto(o, stand(seat));
      o.bubble = tword("deliver", () => 0, { id: w.delivery.item });
      if (this.arrived(o, stand(seat))) {
        const it = w.items.get(w.delivery.item);
        if (it && it.stage === "fixing") this.finishDish(it);
        w.delivery = null;
      }
    } else if (waiting) {
      const pickup = S.clinic.pickup ?? S.clinic.handoff;
      this.goto(o, pickup);
      o.bubble = tword("coming", () => 0);
      if (this.arrived(o, pickup)) {
        const it = w.items.get(waiting.item);
        w.delivery = it && it.stage === "fixing" ? { item: it.id } : null;
        waiting.state = "leaving";
        o.bubble = tword("gotit", () => 0);
      }
    } else if (asking) {
      this.goto(o, S.orch.bell);
      if (!o.moving) o.bubble = tword("ring", () => (Math.floor(now / 1200) % 2 ? 0 : 0.99));
      o.ring = true;
    } else if (talking) {
      const seat = this.spotAt(S.seats, this.seatOf(talking.id, S.seats.length));
      this.goto(o, stand(seat));
      const guest = this.ents.get(talking.id);
      if (guest && dist(guest, seat) > 2) o.bubble = tword("callover", () => 0, { id: talking.id });
      else if (Math.floor(now / 1800) % 2 === 1) o.bubble = tword("listen", r);
    } else {
      const chores = S.orch.idle ?? [S.orch.home];
      if (!o.chore || now > o.choreUntil) { o.chore = pick(chores, hash(now) % 997); o.choreUntil = now + 15000 + (hash(`o${now}`) % 20000); }
      this.goto(o, o.chore, 10);
      if (this.arrived(o, o.chore, 2) && r() < 0.1) o.bubble = tword(o.chore.word ?? "idle", r);
    }
  }

  finishDish(it) {
    it.stage = it.afterDish ?? "served";
    it.target = it.stage;
    if (it.stage === "talk") it.heldTalk = true;
    else it.dishBase = it.base;
  }

  fixers(now, r, clinicMode) {
    const S = this.spec.spots, w = this.world;
    const C = S.clinic;
    const chefs = new Set();
    w.fixers.forEach((f, k) => {
      const id = `chef-${f.id}`;
      chefs.add(id);
      const c = this.ent(id, { sprite: "chef", size: this.staffSize, x: C.entry.x, y: C.entry.y, role: "staff", tag: f.topic ?? f.item, kind: w.items.get(f.item)?.kind, name: tname("cook", { id: f.topic ?? f.item }), snap: Boolean(f.placed) });
      c.name = tname("cook", { id: f.topic ?? f.item });
      f.placed = false;
      c.bubble = null;
      c.steam = false;
      c.drink = false;
      const station = this.spotAt(C.stations, k);
      if (f.state === "cooking") {
        this.goto(c, station);
        c.steam = Boolean(this.spec.steam);
        if (r() < 0.15) c.bubble = tword("cooking", r);
      } else if (f.state === "serving") {
        if (clinicMode) {
          f.state = "escorting";
        } else {
          c.drink = true;
          this.goto(c, C.handoff);
          if (this.arrived(c, C.handoff)) f.state = "atpass";
        }
      } else if (f.state === "escorting") {
        this.goto(c, C.handoff, 12);
        c.bubble = tword("orderup", () => 0);
        if (this.arrived(c, C.handoff)) {
          for (const id of [f.item, ...(f.items ?? [])]) { const it = w.items.get(id); if (it && it.stage === "fixing") this.finishDish(it); }
          f.state = "leaving";
        }
      } else if (f.state === "atpass") {
        c.drink = true;
        c.bubble = tword("orderup", () => 0);
      } else if (f.state === "leaving") {
        if (f.calledOff) c.bubble = tword("calledoff", () => 0);
        this.goto(c, C.entry);
        if (this.arrived(c, C.entry)) f.state = "done";
      }
    });
    w.fixers = w.fixers.filter((f) => f.state !== "done");
    for (const id of [...this.ents.keys()]) if (id.startsWith("chef-") && !chefs.has(id)) this.ents.delete(id);
  }

  scout(now, r, items) {
    const S = this.spec.spots, w = this.world, P = S.scout;
    const p = this.ent("promoter", { sprite: "promoter", size: this.staffSize, x: P.home.x, y: P.home.y, role: "staff", part: "scout", name: tname("promoter") });
    p.name = tname("promoter");
    p.bubble = null;
    p.asleep = false;
    p.prop = null;
    p.smoking = false;
    const recruit = items.find((i) => i.stage === "passing" || i.stage === "convinced");
    const escorting = items.find((i) => i.escort);
    w.promoterAt = false;
    if (recruit) {
      this.goto(p, S.intake.scoutMeet);
      w.promoterAt = this.arrived(p, S.intake.scoutMeet);
      p.prop = this.spec.props?.catch ?? null;
      if (recruit.stage === "convinced") p.bubble = Math.floor(now / 1200) % 2 ? null : tword("lure", r);
      else if (r() < 0.4) p.bubble = tword("hey", r);
    } else if (escorting) {
      const e = this.ents.get(escorting.id);
      this.goto(p, S.intake.entrance);
      p.bubble = tword("thisway", () => 0);
      if (e && this.arrived(e, e.path.length ? e.path[e.path.length - 1] : e) && dist(e, S.intake.entrance) > 6) escorting.escort = false;
    } else if (items.some((i) => i.stage === "thrown_out" || i.stage === "tossed")) {
      this.goto(p, S.pushback.door);
      p.bubble = tword("stayout", () => 0);
    } else if (items.some((i) => i.stage === "angry")) {
      this.goto(p, P.home);
      p.bubble = tword("again", () => 0);
    } else if (w.promoter === "work") {
      p.prop = this.spec.props?.scan ?? null;
      if (!p.patrolTo || this.arrived(p, p.patrolTo, 2)) p.patrolTo = pick(P.patrol, Math.floor(r() * 97));
      this.goto(p, p.patrolTo, 9);
      if (r() < 0.15) p.bubble = tword("flyers", r);
    } else if (w.promoter === "smoke") {
      this.goto(p, P.home, 9);
      p.prop = this.spec.props?.idle ?? null;
      p.smoking = Boolean(this.spec.smoking);
      if (r() < 0.05) p.bubble = tword("scoutIdle", r);
    } else {
      this.goto(p, P.nap, 9);
      p.asleep = this.arrived(p, P.nap, 2);
    }
  }

  courier(now, r) {
    const C = this.spec.spots.courier, w = this.world;
    const v = this.ent("taxi", { sprite: "taxi", size: C.size, x: C.park.x, y: C.park.y, role: "vehicle", part: "courier", name: tname("taxi") });
    v.name = tname("taxi");
    const d = this.ent("driver", { sprite: "driver", size: this.staffSize, x: C.driverHome.x, y: C.driverHome.y, role: "staff", zone: "free", part: "courier", name: tname("driver") });
    d.name = tname("driver");
    d.bubble = null;
    d.asleep = false;
    d.hidden = false;
    d.prop = null;
    d.smoking = false;
    v.hazard = v.engineSmoke = false;
    if (w.taxi === "parked") {
      this.goto(v, C.park, DRIVE);
      const job = C.driverWork ? pick(C.driverWork, Math.floor(now / 20000)) : C.driverHome;
      this.goto(d, job, 8);
      d.prop = this.spec.props?.driver ?? null;
      d.smoking = Boolean(this.spec.smoking);
      if (r() < 0.06) d.bubble = tword("driverIdle", r);
    } else if (w.taxi === "out") {
      d.hidden = true;
      this.teleport(d, { x: C.park.x + 4, y: C.park.y });
      if (!v.leftAt) { v.leftAt = now; this.goto(v, C.away, DRIVE); }
      if (this.arrived(v, C.away, 2)) { this.teleport(v, C.returnFrom); w.taxi = "returning"; }
    } else if (w.taxi === "returning") {
      d.hidden = true;
      this.goto(v, C.park, DRIVE * 0.8);
      if (this.arrived(v, C.park)) {
        v.leftAt = null;
        this.teleport(d, C.driverHome);
        const riders = [...w.items.values()].filter((i) => i.stage === "in_taxi");
        riders.forEach((i) => { i.stage = i.next ?? "line"; i.next = null; i.from = "taxi"; i.placed = false; });
        for (const i of riders) this.ents.delete(i.id);
        d.bubble = riders.length ? tword("found", () => 0, { n: riders.length }) : tword("nothing", () => 0);
        w.taxi = "parked";
      }
    } else if (w.taxi === "broken") {
      this.goto(v, C.park, DRIVE);
      this.goto(d, C.driverHome);
      v.hazard = true;
      v.engineSmoke = true;
      d.bubble = tword("kick", () => (Math.floor(now / 1500) % 2 ? 0 : 0.99));
    } else if (w.taxi === "asleep") {
      this.goto(v, C.park, DRIVE);
      this.goto(d, C.driverNap ?? C.driverHome);
      d.asleep = true;
    }
  }

  carrier(now, r) {
    const K = this.spec.spots.carrier, w = this.world;
    if (!w.bus) { this.ents.delete("bus"); return; }
    const portal = K.kind === "portal";
    const b = this.ent("bus", { sprite: "bus", size: K.size, x: portal ? K.park.x : K.enter.x, y: portal ? K.park.y : K.enter.y, role: portal ? "portal" : "vehicle", zone: "free", part: "carrier", name: tname("bus", { n: w.bus.batch }) });
    b.name = tname("bus", { n: w.bus.batch });
    b.label = K.label === false ? null : tfill(this.spec.carrierLabel ?? "BATCH {n}", { n: w.bus.batch });
    b.light = K.light === false ? null : w.bus.light;
    w.bus.x = b.x;
    if (w.bus.leaving) {
      const boarding = [...w.items.values()].filter((i) => i.stage === "boarding" || i.stage === "aboard");
      w.bus.boardUntil ??= now + BOARD_WAIT_MS;
      if (boarding.length && now < w.bus.boardUntil) {
        if (portal) { b.pulse = "open"; this.teleport(b, K.park); b.gen -= 1; } else this.goto(b, K.park, DRIVE * 0.8);
        return;
      }
      const depart = () => {
        this.ents.delete("bus");
        w.bus = null;
        for (const i of [...w.items.values()].filter((x) => x.stage === "on_bus" || boarding.includes(x))) i.stage = i.target === "gone" ? "gone" : "on_bus";
      };
      if (portal) {
        b.pulse = "flash";
        b.leftAt ??= now;
        if (now - b.leftAt > 3500) depart();
      } else {
        this.goto(b, K.exit, DRIVE * 0.7);
        if (this.arrived(b, K.exit, 2)) depart();
      }
      return;
    }
    if (portal) {
      b.pulse = w.bus.phase === "pr" ? "open" : w.bus.phase === "pushed" ? "warm" : "faint";
      this.teleport(b, K.park);
      b.gen -= 1;
    } else {
      this.goto(b, K.park, DRIVE * 0.8);
      b.engine = true;
    }
    b.bubble = w.bus.asking ? tword("busask", () => 0) : w.bus.pr ? null : w.bus.note ? w.bus.note : w.bus.light === "green" ? tword("busgo", () => 0) : w.bus.light === "red" ? tword("busstamp", () => 0) : tword("busci", () => 0);
  }

  info() {
    const e = this.selected && this.ents.get(this.selected);
    if (!e) return null;
    if (e.role === "item") {
      const it = this.world.items.get(e.id);
      const what = tfill({ passing: "out on the {street}: the {promoter} has spotted it", convinced: "being brought in by the {promoter}", line: "{hangDesc}", asking: "WAITING ON YOU: the {bartender} is calling you", talk: "with the {bartender} (orchestrator working on it)",
        served: "fix committed, not pushed yet: waiting in the {servedPlace}", ready: "pushed: waiting at the {stop} for the next batch", aboard: "boarding the {bus}", boarding: "boarding the {bus} to {prod}", on_bus: "in the open batch",
        angry: "came back: NOT FULLY FIXED after deploy", leaving_taxi: this.spec.spots.residentGate ? "accepted as is: moving in for good" : this.features.courier ? "accepted as is: leaving by {taxi}" : "accepted as is: heading out", leaving: "done: heading out", fixing: "with a {cook} (a subagent is working on it)", thrown_out: "pushed back: getting thrown out", tossed: "pushed back", walk_off: "pushed back: leaving" }[it?.stage] ?? it?.stage ?? "");
      if (e.kind === "task") return `ORCHESTRATOR WORK (not a tracked item): ${it?.stage === "asking" ? "WAITING ON YOU" : "being worked on"}. ${it?.title ?? ""}`;
      return `${String(it?.kindLabel ?? "item").toUpperCase()} ${it?.label ?? e.id}: ${what}. ${it?.title ?? ""}`;
    }
    return e.name ?? e.id;
  }
}
