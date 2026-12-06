import { makeNav, rect, circle } from "../../stage/nav.js";
import { GRID } from "./grid.js";

const dir = "mods/session-ops/sim/themes/bar/hd";

const ITEM = [14, 20];
const STAFF = [12, 21];
const FOOT = { x: 7, y: 19 };
const it = (fx, fy) => ({ x: fx - FOOT.x, y: fy - FOOT.y });
const st = (fx, fy) => ({ x: fx - 6, y: fy - 20 });

export const LAYOUT = {
  W: 224, H: 528,
  stools: [24, 46, 68, 90, 112, 134, 156, 178],
  stoolY: 137,
  laneY: 104,
  stoves: [10, 38, 162, 190],
  round: [[40, 268], [100, 270], [162, 286], [40, 330], [102, 336], [46, 388]],
  high: [[200, 156], [200, 204], [200, 250]],
  pool: [94, 146, 132, 224],
  juke: [8, 160, 34, 178],
  booth: [146, 352, 216, 402],
  door: [100, 124],
  lampsTop: [12, 92, 218],
  lampsBot: [124, 208],
};

const L = LAYOUT;
const BLOCKED = [
  ...L.stoves.map((x) => rect(x - 2, 28, x + 26, 60)),
  rect(64, 28, 90, 58), rect(110, 28, 160, 58),
  rect(...L.juke), rect(...L.pool),
  ...L.round.map(([x, y]) => rect(x - 6, y - 2, x + 6, y + 5)),
  ...L.high.map(([x, y]) => circle(x, y + 4, 6)),
  rect(146, 352, 216, 360), rect(146, 352, 155, 385), rect(168, 374, 196, 384),
  circle(14, 397, 5), rect(194, 300, 216, 323), rect(86, 396, 94, 403),
  rect(144, 420, 216, 438), rect(15, 428, 45, 436),
  ...L.lampsTop.map((x) => rect(x - 2, 454, x + 2, 459)),
  rect(2, 508, 10, 528),
  ...L.lampsBot.map((x) => rect(x - 2, 520, x + 2, 525)),
];
const OPEN = [
  rect(8, 56, 216, 73),
  rect(8, 95, 199, 108),
  rect(9, 131, 215, 403),
  rect(100, 400, 124, 432),
  rect(-48, 430, 280, 458),
  rect(62, 455, 86, 512),
  rect(-48, 510, 280, 527),
];

export const NAV = { bounds: [-48, -32, 280, 544], open: OPEN, blocked: BLOCKED, cell: 4, foot: FOOT };

const roam = (pts, act) => pts.map(([x, y]) => ({ ...it(x, y), act }));
const lane = (fx) => st(fx, L.laneY);
const seats = L.stools.map((x) => it(x, L.stoolY));

export const world = {
  W: L.W, H: L.H,
  scale: 2,
  sizes: { item: ITEM, staff: STAFF },
  fixing: "counter",
  disguise: true,
  smoking: true,
  steam: true,
  zones: { line: [0, 126, 216, 386], ask: [10, 110, 180, 125], fix: [10, 110, 180, 125], served: [0, 126, 216, 386], ready: [136, 425, 210, 440] },
  sprites: { walkers: 3, task: "task" },
  props: { scan: "flyer" },
  carrierLabel: "BATCH {n}",
  spots: {
    seats,
    orch: {
      home: lane(112),
      bell: lane(192),
      stand: (s) => lane(s.x + FOOT.x),
      idle: [30, 64, 112, 150, 182].map((x) => ({ ...lane(x), word: "idle" })),
    },
    hang: [
      ...roam(L.round.flatMap(([x, y]) => [[x - 12, y + 7], [x + 12, y + 7]]), "chat"),
      ...roam([[178, 369], [202, 369], [160, 392], [206, 394]], "chat"),
      ...roam([[86, 176], [86, 210], [140, 170], [140, 204], [113, 234]], "pool"),
      ...roam([[186, 162], [186, 210], [186, 256], [206, 224]], "beer"),
      ...roam([[44, 170], [24, 200], [44, 206], [62, 196], [30, 228], [56, 230]], "juke"),
    ],
    ready: [it(150, 450), it(163, 452), it(176, 450), it(189, 452), it(202, 450)],
    clinic: {
      stations: L.stoves.map((x) => st(x + 12, 66)),
      patients: [],
      visitors: [seats[3], seats[4]],
      entry: st(100, 64),
      handoff: st(112, 72),
      pickup: lane(112),
    },
    intake: { spawn: it(250, 452), meet: it(78, 452), scoutMeet: st(66, 452), entrance: it(112, 396) },
    exit: it(-30, 450),
    pushback: { door: it(112, 438), toss: it(52, 452), off: it(-30, 454) },
    scout: { home: st(86, 446), nap: st(30, 444), patrol: [st(18, 452), st(60, 452), st(126, 450), st(136, 446)] },
    courier: {
      size: [48, 26], park: { x: 6, y: 482 }, away: { x: 300, y: 482 }, returnFrom: { x: -70, y: 482 }, curb: it(32, 520),
      driverHome: st(48, 522), driverNap: st(20, 522), driverWork: [st(48, 522), st(28, 522)],
    },
    carrier: { kind: "vehicle", size: [88, 36], enter: { x: -110, y: 454 }, park: { x: 122, y: 454 }, exit: { x: 330, y: 454 }, door: it(194, 455) },
  },
};

export default {
  id: "bar",
  name: "BAR",
  dir,
  background: `${dir}/world-v2.png`,
  glow: null,
  tour: [
    { key: "read", rect: [0, 0, 224, 528], title: "How to read the bar", text: "Every guest is one item {orchestrator} tracks: a red tag is {kindA} and a blue tag is {kindB} (the tag text names the item), an amber tag is orchestrator work that is not a tracked item. A blinking tag means it is waiting on YOU. Click anyone to see what they are doing." },
    { key: "orch", rect: [8, 94, 216, 142], title: "The bar counter", text: "The bartender is {orchestrator}. Guests at the counter are {stage:in_progress}: talking = {orchestrator} is working on it; a blinking guest with the bartender ringing the bell = it is {stage:waiting_on_user} and needs your decision (answer in {orchestrator}'s pane)." },
    { key: "fixers", rect: [8, 26, 216, 76], title: "The kitchen", text: "Each cook is a subagent {orchestrator} started. A guest whose cook is busy is {stage:delegated}; the cook's tag says which item (or topic) it works on. When it finishes it calls ORDER UP and the bartender carries the dish to the guest." },
    { key: "waiting", rect: [8, 142, 216, 404], title: "The floor", text: "Guests hanging out at tables, the pool table or the jukebox are items nobody is handling right now (“{stage:new}”, or waiting their turn). A guest holding a drink is “{stage:done_local}”: its work is done and waits for what comes next." },
    { key: "carrier", rect: [120, 420, 224, 492], title: "Bus stop and bus", needs: "carrier", text: "Each bus is one {batch}: the items that ship together in {carrierWhat}. Items marked “{stage:ready}” wait at the stop, board when the PR opens, and ride to prod when you merge it. Click the bus tab to merge or send the PR. A B7 marker on a tag means it is counted for {batch} 7." },
    { key: "scout", rect: [0, 420, 100, 462], title: "Street and promoter", needs: "scout", text: "The promoter is {scoutWho}. When it reports a new item, it talks a passer-by into the bar. Smoking = idle between checks, asleep = the watcher is down or stale." },
    { key: "courier", rect: [0, 476, 90, 528], title: "Taxi", needs: "courier", text: "The taxi driver is {courierWho}: it drives off to check its source and comes back with new items as passengers. Items marked “{stage:accepted}” go home by taxi." },
    { key: "rejected", rect: [88, 392, 136, 446], title: "The door", text: "Items marked “{stage:rejected}” get thrown out the door and walk off. Items marked “{stage:closed}” walk out." },
  ],
  world: { ...world, nav: makeNav({ ...NAV, grid: GRID || undefined }) },
};
