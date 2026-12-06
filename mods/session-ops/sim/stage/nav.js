
export const rect = (x0, y0, x1, y1) => (x, y) => x >= x0 && x <= x1 && y >= y0 && y <= y1;
export const circle = (cx, cy, r) => (x, y) => (x - cx) ** 2 + (y - cy) ** 2 <= r * r;

export function makeNav({ bounds, open, blocked, grid, cell = 2, foot = { x: 5, y: 5 } }) {
  const CELL = cell, FOOT = foot;
  const [X0, Y0, X1, Y1] = bounds;
  const COLS = (X1 - X0) / CELL, ROWS = (Y1 - Y0) / CELL;
  const walkableFoot = (x, y) => open.some((f) => f(x, y)) && !blocked.some((f) => f(x, y));
  const buildGrid = () => {
    const out = [];
    for (let r = 0; r < ROWS; r++) {
      for (let c = 0; c < COLS; c++) {
        const x = X0 + c * CELL + 1, y = Y0 + r * CELL + 1;
        out.push([[0, 0], [CELL, 0], [-CELL, 0], [0, CELL], [0, -CELL], [CELL, CELL], [-CELL, -CELL], [CELL, -CELL], [-CELL, CELL]].every(([dx, dy]) => walkableFoot(x + dx, y + dy)) ? "1" : "0");
      }
    }
    return out.join("");
  };
  const cells = new Uint8Array(COLS * ROWS);
  const src = grid ?? buildGrid();
  for (let i = 0; i < src.length; i++) cells[i] = src.charCodeAt(i) - 48;

  const toCell = (p) => [Math.floor((p.x + FOOT.x - X0) / CELL), Math.floor((p.y + FOOT.y - Y0) / CELL)];
  const fromCell = (c, r) => ({ x: X0 + c * CELL + 1 - FOOT.x, y: Y0 + r * CELL + 1 - FOOT.y });
  const ok = (c, r) => c >= 0 && r >= 0 && c < COLS && r < ROWS && cells[r * COLS + c] === 1;

  const nearestOpen = ([c, r]) => {
    if (ok(c, r)) return [c, r];
    for (let d = 1; d < 40; d++) {
      for (let dr = -d; dr <= d; dr++) {
        for (let dc = -d; dc <= d; dc++) {
          if (Math.max(Math.abs(dc), Math.abs(dr)) === d && ok(c + dc, r + dr)) return [c + dc, r + dr];
        }
      }
    }
    return [c, r];
  };

  const clearLine = (a, b) => {
    const n = Math.ceil(Math.max(Math.abs(b[0] - a[0]), Math.abs(b[1] - a[1])) * 2) || 1;
    for (let i = 0; i <= n; i++) {
      const c = Math.round(a[0] + ((b[0] - a[0]) * i) / n), r = Math.round(a[1] + ((b[1] - a[1]) * i) / n);
      if (!ok(c, r)) return false;
    }
    return true;
  };

  const findPath = (from, to, zone) => {
    if (zone === "free") return [to];
    const start = nearestOpen(toCell(from)), goal = nearestOpen(toCell(to));
    if (start[0] === goal[0] && start[1] === goal[1]) return [to];
    if (clearLine(start, goal)) return [to];
    const key = (c, r) => r * COLS + c;
    const h = (c, r) => Math.hypot(c - goal[0], r - goal[1]);
    const g = new Float64Array(COLS * ROWS).fill(Infinity);
    const came = new Int32Array(COLS * ROWS).fill(-1);
    const closed = new Uint8Array(COLS * ROWS);
    const heap = [];
    const push = (f, k) => {
      heap.push([f, k]);
      let i = heap.length - 1;
      while (i > 0) { const p = (i - 1) >> 1; if (heap[p][0] <= heap[i][0]) break; [heap[p], heap[i]] = [heap[i], heap[p]]; i = p; }
    };
    const pop = () => {
      const top = heap[0], last = heap.pop();
      if (heap.length) {
        heap[0] = last;
        let i = 0;
        for (;;) {
          const l = 2 * i + 1, r = l + 1;
          let m = i;
          if (l < heap.length && heap[l][0] < heap[m][0]) m = l;
          if (r < heap.length && heap[r][0] < heap[m][0]) m = r;
          if (m === i) break;
          [heap[m], heap[i]] = [heap[i], heap[m]];
          i = m;
        }
      }
      return top;
    };
    const sk = key(...start), gk = key(...goal);
    g[sk] = 0;
    push(h(...start), sk);
    let found = false;
    while (heap.length) {
      const [, k] = pop();
      if (closed[k]) continue;
      closed[k] = 1;
      if (k === gk) { found = true; break; }
      const c = k % COLS, r = (k - c) / COLS;
      for (const [dc, dr] of [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]]) {
        const nc = c + dc, nr = r + dr;
        if (!ok(nc, nr) || (dc && dr && (!ok(c + dc, r) || !ok(c, r + dr)))) continue;
        const nk = key(nc, nr), ng = g[k] + (dc && dr ? 1.414 : 1);
        if (ng < g[nk]) { g[nk] = ng; came[nk] = k; push(ng + h(nc, nr), nk); }
      }
    }
    if (!found) return [to];
    const path = [];
    for (let k = gk; k !== -1; k = came[k]) path.unshift([k % COLS, Math.floor(k / COLS)]);
    const smooth = [path[0]];
    let i = 0;
    while (i < path.length - 1) {
      let j = path.length - 1;
      while (j > i + 1 && !clearLine(path[i], path[j])) j--;
      smooth.push(path[j]);
      i = j;
    }
    return [...smooth.slice(1, -1).map(([c, r]) => fromCell(c, r)), to];
  };

  return { walkableFoot, buildGrid, findPath, foot: FOOT };
}
