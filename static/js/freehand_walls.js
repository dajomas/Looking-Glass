// I23: turn a free-hand line into straight walls. Area detection, doors, portals and UVTT
// export all work with straight segments, so the line is simplified (Ramer–Douglas–Peucker):
// the walls stay within `detail` image pixels of what was drawn.
(function (root) {
  "use strict";

  // The points of `points` ([[x, y], ...]) that keep the line within `tolerance` of the original.
  function simplify(points, tolerance) {
    const n = points.length;
    if (n < 3) return points.map((p) => p.slice());
    const keep = new Uint8Array(n);
    keep[0] = keep[n - 1] = 1;
    const stack = [[0, n - 1]];
    while (stack.length) {
      const [first, last] = stack.pop();
      const [ax, ay] = points[first], [bx, by] = points[last];
      const dx = bx - ax, dy = by - ay, length = Math.hypot(dx, dy);
      let index = -1, max = tolerance;
      for (let i = first + 1; i < last; i++) {
        const [px, py] = points[i];
        const distance = length
          ? Math.abs(dy * px - dx * py + bx * ay - by * ax) / length
          : Math.hypot(px - ax, py - ay);
        if (distance > max) { max = distance; index = i; }
      }
      if (index >= 0) { keep[index] = 1; stack.push([first, index], [index, last]); }
    }
    return points.filter((_, i) => keep[i]).map((p) => p.slice());
  }

  // The walls a free-hand line becomes: [[x1, y1, x2, y2], ...] and whether it closed.
  // `snap(x, y)` gives the point to use for a line end (a nearby wall end, or the point);
  // `closeWithin`: a line ending this near its start, with at least three walls, closes.
  function build(points, {detail, close, closeWithin, snap}) {
    if (!points || points.length < 2) return {walls: [], closed: false};
    let corners = simplify(points, detail);
    const first = corners[0], last = corners[corners.length - 1];
    let closed = false;
    if (close && corners.length >= 4 && Math.hypot(last[0] - first[0], last[1] - first[1]) <= closeWithin) {
      const start = snap ? snap(first[0], first[1]) : first;
      corners[0] = start;
      corners[corners.length - 1] = start.slice();
      closed = true;
    } else if (snap) {
      corners[0] = snap(first[0], first[1]);
      corners[corners.length - 1] = snap(last[0], last[1]);
    }
    const walls = [];
    for (let i = 0; i + 1 < corners.length; i++) {
      const [x1, y1] = corners[i], [x2, y2] = corners[i + 1];
      if (Math.hypot(x2 - x1, y2 - y1) >= 0.5) walls.push([x1, y1, x2, y2]);
    }
    return {walls, closed: closed && walls.length >= 3};
  }

  // Wall types a free-hand line may have: not doors or portals.
  const KINDS = new Set(["wall", "window", "invisible", "ethereal"]);

  root.LGFreehandWalls = {simplify, build, KINDS};
})(typeof window !== "undefined" ? window : globalThis);
