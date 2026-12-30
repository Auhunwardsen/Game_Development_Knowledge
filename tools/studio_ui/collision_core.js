/* V26 collision and convex-hull core: turns preview geometry into simple collision shapes
   and runs bounded overlap/clearance checks. Pure and DOM-free.
   It does not build a physics solver; it reports shapes and simple overlap/clearance so a
   studio can catch the common "collider smaller than the mesh" / "overlapping spawns" bugs. */
const GDKCollision = (() => {
  "use strict";
  const finite = (v) => typeof v === "number" && Number.isFinite(v);
  const v3 = (p) => Array.isArray(p) && p.length === 3 && p.every(finite);

  function bounds(points) {
    if (!Array.isArray(points) || !points.length) throw Error("No points");
    const min = [Infinity, Infinity, Infinity],
      max = [-Infinity, -Infinity, -Infinity];
    for (const p of points) {
      if (!v3(p)) throw Error("Point must be three finite numbers");
      for (let i = 0; i < 3; i++) {
        if (p[i] < min[i]) min[i] = p[i];
        if (p[i] > max[i]) max[i] = p[i];
      }
    }
    return { min, max };
  }
  function aabbOverlap(a, b, pad = 0) {
    for (let i = 0; i < 3; i++) {
      if (a.min[i] - pad > b.max[i] || b.min[i] - pad > a.max[i]) return false;
    }
    return true;
  }
  function aabbSize(b) {
    return [b.max[0] - b.min[0], b.max[1] - b.min[1], b.max[2] - b.min[2]];
  }
  function aabbCenter(b) {
    return [
      (b.max[0] + b.min[0]) / 2,
      (b.max[1] + b.min[1]) / 2,
      (b.max[2] + b.min[2]) / 2,
    ];
  }

  /* 2D convex hull (Andrew's monotone chain) for footprint colliders. */
  function convexHull2D(points) {
    if (!Array.isArray(points) || points.length < 3)
      throw Error("Need at least 3 points");
    const pts = points
      .map((p) => [p[0], p[1]])
      .sort((a, b) => a[0] - b[0] || a[1] - b[1]);
    const cross = (o, a, b) =>
      (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
    const lower = [];
    for (const p of pts) {
      while (
        lower.length >= 2 &&
        cross(lower[lower.length - 2], lower[lower.length - 1], p) <= 0
      )
        lower.pop();
      lower.push(p);
    }
    const upper = [];
    for (let i = pts.length - 1; i >= 0; i--) {
      const p = pts[i];
      while (
        upper.length >= 2 &&
        cross(upper[upper.length - 2], upper[upper.length - 1], p) <= 0
      )
        upper.pop();
      upper.push(p);
    }
    lower.pop();
    upper.pop();
    return lower.concat(upper);
  }
  function pointInPolygon2D(p, poly) {
    let inside = false;
    for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
      const xi = poly[i][0],
        yi = poly[i][1],
        xj = poly[j][0],
        yj = poly[j][1];
      const hit =
        yi > p[1] !== yj > p[1] &&
        p[0] < ((xj - xi) * (p[1] - yi)) / (yj - yi) + xi;
      if (hit) inside = !inside;
    }
    return inside;
  }

  /* Build simple collision shapes from the studio's preview parts. */
  function shapesFromParts(parts) {
    if (!Array.isArray(parts) || !parts.length) throw Error("No model parts");
    return parts.map((part) => {
      const pts = (part.v || []).filter(v3);
      if (!pts.length)
        throw Error("Part has no valid vertices: " + (part.name || "?"));
      const b = bounds(pts);
      return {
        name: part.name || "part",
        type: "box",
        min: b.min,
        max: b.max,
        size: aabbSize(b),
        center: aabbCenter(b),
        footprint: convexHull2D(pts.map((p) => [p[0], p[2]])),
      };
    });
  }

  /* Check a set of placed colliders (from level actors) for overlap and clearance. */
  function checkPlacements(shapes, opts = {}) {
    const pad = finite(opts.pad) ? opts.pad : 0;
    const overlaps = [];
    for (let i = 0; i < shapes.length; i++) {
      for (let j = i + 1; j < shapes.length; j++) {
        if (aabbOverlap(shapes[i], shapes[j], pad))
          overlaps.push({ a: shapes[i].name || i, b: shapes[j].name || j });
      }
    }
    const status = overlaps.length ? "FAIL" : "PASS";
    return {
      schema: "gdk-collision-check/1",
      status,
      overlaps,
      count: shapes.length,
    };
  }
  function summarize(shapes) {
    if (!Array.isArray(shapes) || !shapes.length) throw Error("No shapes");
    const b = bounds(shapes.flatMap((s) => [s.min, s.max]));
    return {
      schema: "gdk-collision-shapes/1",
      count: shapes.length,
      bounds: b,
      shapes: shapes.map((s) => ({
        name: s.name,
        size: s.size,
        center: s.center,
      })),
    };
  }
  function demo() {
    return shapesFromParts([
      {
        name: "crate",
        v: [
          [-0.5, 0, -0.5],
          [0.5, 0, -0.5],
          [0.5, 1, -0.5],
          [-0.5, 1, -0.5],
          [-0.5, 0, 0.5],
          [0.5, 0, 0.5],
          [0.5, 1, 0.5],
          [-0.5, 1, 0.5],
        ],
      },
    ]);
  }
  return {
    bounds,
    aabbOverlap,
    aabbSize,
    aabbCenter,
    convexHull2D,
    pointInPolygon2D,
    shapesFromParts,
    checkPlacements,
    summarize,
    demo,
  };
})();
if (typeof module !== "undefined" && module.exports)
  module.exports = GDKCollision;
