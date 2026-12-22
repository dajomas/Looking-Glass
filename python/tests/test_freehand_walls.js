// I23: free-hand lines become straight walls.
const fs = require("node:fs"), vm = require("node:vm"), assert = require("node:assert/strict");
const ctx = {};
vm.runInNewContext(fs.readFileSync("static/js/freehand_walls.js", "utf8"), ctx);
const {simplify, build, KINDS} = ctx.LGFreehandWalls;
const same = (a, b, m) => assert.equal(JSON.stringify(a), JSON.stringify(b), m);   // arrays from another context

// A straight but wobbly line becomes one wall; the wobble stays within the detail.
const wobbly = Array.from({length: 51}, (_, i) => [i * 4, 100 + (i % 2 ? 2 : -2)]);
assert.equal(simplify(wobbly, 6).length, 2);
assert.ok(simplify(wobbly, 1).length > 10);              // a low detail follows the wobble

// An L keeps its corner.
const ell = [...Array.from({length: 21}, (_, i) => [i * 10, 0]), ...Array.from({length: 20}, (_, i) => [200, (i + 1) * 10])];
same(simplify(ell, 3), [[0, 0], [200, 0], [200, 200]]);

// Every original point stays within the detail of the walls.
const circle = Array.from({length: 200}, (_, i) => [300 + 120 * Math.cos(i / 31.6), 300 + 120 * Math.sin(i / 31.6)]);
for (const detail of [1, 4, 12]) {
  const kept = simplify(circle, detail);
  const near = ([px, py]) => kept.slice(1).some(([bx, by], j) => {
    const [ax, ay] = kept[j], dx = bx - ax, dy = by - ay;
    const t = Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy || 1)));
    return Math.hypot(px - ax - t * dx, py - ay - t * dy) <= detail + 1e-9;
  });
  assert.ok(circle.every(near), `detail ${detail}`);
}
assert.ok(simplify(circle, 12).length < simplify(circle, 1).length);

// Ending near the start closes the shape; the ends are joined exactly.
const loop = [...circle, [circle[0][0] + 3, circle[0][1] + 2]];
let r = build(loop, {detail: 4, close: true, closeWithin: 12});
assert.equal(r.closed, true);
same(r.walls[0].slice(0, 2), r.walls[r.walls.length - 1].slice(2));
r = build(loop, {detail: 4, close: false, closeWithin: 12});
assert.equal(r.closed, false);

// Without closing, both ends snap to nearby wall ends.
const snap = (x, y) => Math.hypot(x - 0, y - 0) < 10 ? [0, 0] : [x, y];
r = build([[3, 4], [50, 4], [100, 4]], {detail: 4, close: true, closeWithin: 12, snap});
same(r.walls, [[0, 0, 100, 4]]);

// Too short: nothing.
same(build([[5, 5]], {detail: 4}).walls, []);
same(build([[5, 5], [5.2, 5]], {detail: 4}).walls, []);

// No doors or portals.
same([...KINDS].sort(), ["ethereal", "invisible", "wall", "window"]);
console.log("freehand walls ok");
