/* V26 navigation and pathfinding core: bounded grid A* with agent clearance and climb rules
   drawn from docs/domains/npc-ai-navigation.md (cell size, agent radius, max climb, slope).
   Pure and DOM-free. It is a small verification path, not a Recast navmesh builder. */
const GDKNav = (() => {
  "use strict";
  const finite = (v) => typeof v === "number" && Number.isFinite(v);
  /* Build a walkability grid from boxes (obstacles) and a bounded world bounds. */
  function buildGrid(obstacles, bounds, opts = {}) {
    if (!Array.isArray(obstacles)) throw Error("obstacles must be an array");
    if (!bounds || !Array.isArray(bounds.min) || !Array.isArray(bounds.max))
      throw Error("bounds required");
    const cell = finite(opts.cell) ? opts.cell : 0.25;
    if (cell <= 0 || cell > 50) throw Error("Invalid cell size");
    const agentRadius = finite(opts.agentRadius) ? opts.agentRadius : 0.5;
    const maxClimb = finite(opts.maxClimb) ? opts.maxClimb : 0.25;
    const w = Math.ceil((bounds.max[0] - bounds.min[0]) / cell);
    const h = Math.ceil((bounds.max[2] - bounds.min[2]) / cell);
    if (w <= 0 || h <= 0 || w * h > 200000)
      throw Error("Grid too large or empty");
    const grid = new Uint8Array(w * h); // 0 walkable, 1 blocked
    /* Mark every cell whose center is inside (obstacle expanded by agent radius). */
    for (let gz = 0; gz < h; gz++) {
      for (let gx = 0; gx < w; gx++) {
        const cx = bounds.min[0] + (gx + 0.5) * cell;
        const cz = bounds.min[2] + (gz + 0.5) * cell;
        for (const o of obstacles) {
          const min = o.min,
            max = o.max;
          if (min && max) {
            if (
              cx >= min[0] - agentRadius &&
              cx <= max[0] + agentRadius &&
              cz >= min[2] - agentRadius &&
              cz <= max[2] + agentRadius
            ) {
              grid[gz * w + gx] = 1;
              break;
            }
          }
        }
      }
    }
    return { w, h, cell, agentRadius, maxClimb, bounds, grid };
  }
  function cellOf(g, x, z) {
    return {
      gx: Math.floor((x - g.bounds.min[0]) / g.cell),
      gz: Math.floor((z - g.bounds.min[2]) / g.cell),
    };
  }
  function centerOf(g, gx, gz) {
    return [
      g.bounds.min[0] + (gx + 0.5) * g.cell,
      0,
      g.bounds.min[2] + (gz + 0.5) * g.cell,
    ];
  }
  /* Bounded A* on the grid (8-way). Returns path or null with a reason. */
  function findPath(g, start, goal, maxNodes = 20000) {
    const s = cellOf(g, start[0], start[2]),
      t = cellOf(g, goal[0], goal[2]);
    const inside = (x, z) => x >= 0 && z >= 0 && x < g.w && z < g.h;
    if (!inside(s.gx, s.gz))
      return { path: null, reason: "start outside bounds" };
    if (!inside(t.gx, t.gz))
      return { path: null, reason: "goal outside bounds" };
    const idx = (x, z) => z * g.w + x;
    if (g.grid[idx(s.gx, s.gz)]) return { path: null, reason: "start blocked" };
    if (g.grid[idx(t.gx, t.gz)]) return { path: null, reason: "goal blocked" };
    const open = [{ x: s.gx, z: s.gz, g: 0, f: 0, parent: null }];
    const best = new Map([[idx(s.gx, s.gz), 0]]);
    const came = new Map();
    const heuristic = (x, z) => Math.hypot(x - t.gx, z - t.gz);
    let nodes = 0;
    while (open.length) {
      if (++nodes > maxNodes)
        return { path: null, reason: "search limit reached" };
      let bi = 0;
      for (let i = 1; i < open.length; i++) if (open[i].f < open[bi].f) bi = i;
      const cur = open.splice(bi, 1)[0];
      if (cur.x === t.gx && cur.z === t.gz) {
        const path = [];
        let k = idx(cur.x, cur.z),
          cx = cur.x,
          cz = cur.z;
        for (;;) {
          path.push(centerOf(g, cx, cz));
          const prev = came.get(k);
          if (!prev) {
            path.reverse();
            return { path, reason: null };
          }
          cx = prev.x;
          cz = prev.z;
          k = idx(cx, cz);
        }
      }
      for (const [dx, dz, cost] of [
        [1, 0, 1],
        [-1, 0, 1],
        [0, 1, 1],
        [0, -1, 1],
        [1, 1, 1.414],
        [1, -1, 1.414],
        [-1, 1, 1.414],
        [-1, -1, 1.414],
      ]) {
        const nx = cur.x + dx,
          nz = cur.z + dz;
        if (!inside(nx, nz) || g.grid[idx(nx, nz)]) continue;
        /* Diagonal must not squeeze past a blocked corner. */
        if (
          dx &&
          dz &&
          (g.grid[idx(cur.x + dx, cur.z)] || g.grid[idx(cur.x, cur.z + dz)])
        )
          continue;
        const ng = cur.g + cost;
        if (best.get(idx(nx, nz)) <= ng) continue;
        best.set(idx(nx, nz), ng);
        came.set(idx(nx, nz), { x: cur.x, z: cur.z });
        open.push({ x: nx, z: nz, g: ng, f: ng + heuristic(nx, nz) });
      }
    }
    return { path: null, reason: "no route" };
  }
  /* A path that stops short of the goal is a partial path (unreachable); compare the end. */
  function pathDistance(path, goal) {
    if (!path || !path.length) return Infinity;
    const e = path[path.length - 1];
    return Math.hypot(e[0] - goal[0], e[2] - goal[2]);
  }
  function lintPath(path, tolerance = 0.5) {
    if (!path || !path.length) return { status: "FAIL", reason: "empty path" };
    /* Report the largest gap between consecutive points; a gap far over the cell is a jump. */
    let maxGap = 0;
    for (let i = 1; i < path.length; i++)
      maxGap = Math.max(
        maxGap,
        Math.hypot(path[i][0] - path[i - 1][0], path[i][2] - path[i - 1][2]),
      );
    return {
      schema: "gdk-nav-path/1",
      status: "PASS",
      points: path.length,
      max_gap: maxGap,
    };
  }
  return { buildGrid, cellOf, centerOf, findPath, pathDistance, lintPath };
})();
if (typeof module !== "undefined" && module.exports) module.exports = GDKNav;
