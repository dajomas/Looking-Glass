"""Free-hand fog areas (I22): areas between walls where the DM rubs the fog away.

An area is named by a point in it (``map_freehand_areas``), so it survives wall edits as
long as the point stays inside an area. A stroke is a fog step ('erase' or 'paint') whose
``stroke`` column holds JSON ``{"shape": "circle"|"square"|"all", "size": px, "points":
[[x, y], ...]}`` in map pixels; ``x``,``y`` of the step is its first point. The replay keeps
each party's strokes in order; the fog engine draws them, clipped to free-hand areas.
Callers own transactions.
"""
import json
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

SHAPES = ("circle", "square", "all")
MIN_SIZE, MAX_SIZE = 4, 2000
MAX_POINTS = 5000
OPS = ("erase", "paint")


def parse(value, width=None, height=None):
    """A validated stroke as canonical JSON text; raises ValueError."""
    data = json.loads(value) if isinstance(value, str) else value
    if not isinstance(data, dict) or set(data) != {"shape", "size", "points"} or data["shape"] not in SHAPES:
        raise ValueError("Invalid stroke.")
    size, points = data["size"], data["points"]
    if type(size) not in (int, float) or not MIN_SIZE <= size <= MAX_SIZE:
        raise ValueError(f"Stroke size must be {MIN_SIZE} to {MAX_SIZE} pixels.")
    if not isinstance(points, list) or not 1 <= len(points) <= MAX_POINTS:
        raise ValueError(f"A stroke has 1 to {MAX_POINTS} points.")
    clean = []
    for point in points:
        if (not isinstance(point, (list, tuple)) or len(point) != 2
                or any(type(v) not in (int, float) or not -1e7 <= v <= 1e7 for v in point)):
            raise ValueError("Invalid stroke point.")
        x, y = float(point[0]), float(point[1])
        if width is not None and not (-size <= x <= width + size and -size <= y <= height + size):
            raise ValueError("Stroke point is outside the map.")
        clean.append([round(x, 1), round(y, 1)])
    return json.dumps({"shape": data["shape"], "size": round(float(size), 1), "points": clean},
                      separators=(",", ":"))


@lru_cache(maxsize=4096)
def _loaded(text):
    data = json.loads(text)
    return data["shape"], float(data["size"]), tuple(tuple(p) for p in data["points"])


def draw(layers, shape, scale):
    """Uncovered pixels (bool, ``shape`` = (h, w) at work resolution) of stroke ``layers``.

    Each layer is an ordered list of (op, stroke JSON): erase uncovers, paint covers again,
    in order. A party that joined another keeps its layers, so the result is what any of
    them uncovered (I18). ``scale`` = work pixels per map pixel.
    """
    h, w = shape
    out = np.zeros(shape, dtype=bool)
    for layer in layers:
        if not layer:
            continue
        image = Image.new("L", (w, h), 0)
        pen = ImageDraw.Draw(image)
        for op, text in layer:
            kind, size, points = _loaded(text)
            value = 255 if op == "erase" else 0
            if kind == "all":
                pen.rectangle((0, 0, w, h), fill=value)
                continue
            r = max(0.5, size * scale / 2)
            pts = [(x * scale, y * scale) for x, y in points]
            if kind == "circle":
                if len(pts) > 1:
                    pen.line(pts, fill=value, width=max(1, round(2 * r)), joint="curve")
                for x, y in pts:
                    pen.ellipse((x - r, y - r, x + r, y + r), fill=value)
            else:
                step = max(1.0, r / 2)
                dabs = [pts[0]]
                for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                    n = max(1, int(((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5 / step))
                    dabs += [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(1, n + 1)]
                for x, y in dabs:
                    pen.rectangle((x - r, y - r, x + r, y + r), fill=value)
        out |= np.asarray(image) > 0
    return out


# ------------------------------------------------------------------ areas
def points(conn, map_id):
    return [(r[0], r[1]) for r in conn.execute(
        "SELECT x, y FROM map_freehand_areas WHERE map_id=? ORDER BY id", (map_id,))]


def toggle(conn, engine, spec, segments, map_id, x, y):
    """Make the area at (x, y) a free-hand area, or a normal one again. Returns True when it
    is a free-hand area now; raises ValueError on a wall."""
    area = engine.area_map(spec, segments)
    label = engine.label_at(area, x, y)
    if not label:
        raise ValueError("No open area at that point (clicked on a wall?).")
    rows = conn.execute("SELECT id, x, y FROM map_freehand_areas WHERE map_id=?", (map_id,)).fetchall()
    same = [r[0] for r in rows if engine.label_at(area, r[1], r[2]) == label]
    if same:
        conn.execute(f"DELETE FROM map_freehand_areas WHERE id IN ({','.join('?' * len(same))})", same)
        return False
    conn.execute("INSERT INTO map_freehand_areas(map_id, x, y) VALUES(?,?,?)", (map_id, x, y))
    return True
