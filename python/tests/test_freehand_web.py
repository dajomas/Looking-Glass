"""I22: free-hand fog areas over HTTP: marking areas, strokes (saved on release or live), undo."""
import io

import pytest
from PIL import Image

from test_web import env, csrf_of  # noqa: F401  (fixture)
from test_fog_response_web import prepare


@pytest.fixture
def setup(env):
    ctx, dm, alice, cid, mid = prepare(env)              # 400 x 200
    with ctx.db.connect() as conn:
        conn.execute("DELETE FROM fog_ops WHERE map_id=?", (mid,))
        conn.execute("INSERT INTO walls(map_id,x1,y1,x2,y2) VALUES(?,200,0,200,200)", (mid,))
        conn.execute("UPDATE maps SET walls_version=walls_version+1, fog_version=fog_version+1 WHERE id=?", (mid,))
    return ctx, dm, mid, {"X-CSRF-Token": csrf_of(dm)}


def alpha_at(response, x, y, size=(400, 200)):
    assert response.status_code == 200, response.text
    with Image.open(io.BytesIO(response.content)) as image:
        a = image.convert("RGBA")
        return a.getpixel((int(x * a.width / size[0]), int(y * a.height / size[1])))[3]


def test_mark_areas_and_erase_in_them(setup):
    ctx, dm, mid, headers = setup
    api = f"/api/maps/{mid}"
    post = lambda path, body=None: dm.post(api + path, json=body, headers=headers)

    # Strokes only start in free-hand areas.
    stroke = {"op": "erase", "shape": "circle", "size": 40, "points": [[300, 100], [320, 100]]}
    assert post("/strokes", stroke).status_code == 400

    r = post("/freehand-areas/toggle", {"x": 300, "y": 100})
    assert r.status_code == 200, r.text
    assert r.json()["marked"] is True and r.json()["freehand"] == [[300.0, 100.0]]
    overlay = dm.get(f"{api}/freehand.png")
    assert alpha_at(overlay, 300, 100) > 0 and alpha_at(overlay, 100, 100) == 0

    r = post("/strokes", stroke)
    assert r.status_code == 200, r.text
    assert r.json()["op_count"] == 1
    fog = dm.get(f"{api}/fog.png")
    assert alpha_at(fog, 310, 100) == 255 and alpha_at(fog, 390, 10) == 0 and alpha_at(fog, 100, 100) == 0
    # A plain reveal elsewhere still uncovers the whole area.
    assert post("/reveal", {"x": 100, "y": 100}).status_code == 200
    assert alpha_at(dm.get(f"{api}/fog.png"), 20, 20) == 255

    # Undo takes back one step at a time: the reveal, then the stroke.
    post("/undo"); post("/undo")
    assert alpha_at(dm.get(f"{api}/fog.png"), 310, 100) == 0

    # Right-hand brush and "cover again": paint with shape "all".
    post("/strokes", {**stroke, "size": 100})
    assert alpha_at(dm.get(f"{api}/fog.png"), 300, 140) == 255
    assert post("/strokes", {"op": "erase", "shape": "all", "size": 4, "points": [[0, 0]]}).status_code == 400
    r = post("/strokes", {"op": "paint", "shape": "all", "size": 4, "points": [[0, 0]]})
    assert r.status_code == 200, r.text
    assert alpha_at(dm.get(f"{api}/fog.png"), 300, 140) == 0

    # Bad strokes.
    for bad in ({**stroke, "shape": "star"}, {**stroke, "size": 1}, {**stroke, "points": []},
                {**stroke, "points": [[900, 100]]}, {**stroke, "op": "reveal"}):
        assert post("/strokes", bad).status_code in (400, 422)

    # Unmark: an ordinary area again.
    r = post("/freehand-areas/toggle", {"x": 350, "y": 50})
    assert r.json()["marked"] is False and r.json()["freehand"] == []


def test_ctrl_drag_extends_one_stroke_while_drawing(setup):
    ctx, dm, mid, headers = setup
    api = f"/api/maps/{mid}"
    post = lambda path, body=None: dm.post(api + path, json=body, headers=headers)
    post("/freehand-areas/toggle", {"x": 300, "y": 100})
    first = post("/strokes", {"op": "erase", "shape": "square", "size": 20, "points": [[250, 100]], "done": False})
    assert first.status_code == 200, first.text
    sid = first.json()["stroke_id"]
    assert "walls" not in first.json()          # live updates answer briefly
    with ctx.db.connect() as conn:
        versions = conn.execute("SELECT fog_version FROM maps WHERE id=?", (mid,)).fetchone()[0]
    more = post("/strokes", {"op": "erase", "shape": "square", "size": 20, "points": [[250, 100], [350, 100]],
                             "stroke_id": sid, "done": True})
    assert more.status_code == 200, more.text
    assert more.json()["stroke_id"] == sid and more.json()["op_count"] == 1
    assert more.json()["fog_version"] > versions
    assert alpha_at(dm.get(f"{api}/fog.png"), 340, 100) == 255
    # Only the newest step can be extended, with the same first point.
    assert post("/strokes", {"op": "erase", "shape": "square", "size": 20, "points": [[260, 100]],
                             "stroke_id": sid}).status_code == 400
    post("/reveal", {"x": 100, "y": 100})
    assert post("/strokes", {"op": "erase", "shape": "square", "size": 20, "points": [[250, 100]],
                             "stroke_id": sid}).status_code == 400


def test_where_the_party_is_and_uncovering_a_whole_area(setup):
    ctx, dm, mid, headers = setup
    api = f"/api/maps/{mid}"
    post = lambda path, body=None: dm.post(api + path, json=body, headers=headers)
    r = post("/freehand-areas/toggle", {"x": 300, "y": 100})
    assert r.json()["freehand_state"] == {"active": None, "any": False}
    r = post("/strokes", {"op": "erase", "shape": "circle", "size": 20, "points": [[250, 100], [300, 120], [350, 150]]})
    assert r.json()["freehand_state"] == {"active": [350.0, 150.0], "any": True}   # where the stroke ended
    r = post("/strokes", {"op": "erase", "shape": "area", "size": 4, "points": [[350, 150]]})
    assert r.status_code == 200, r.text
    fog = dm.get(f"{api}/fog.png")
    assert alpha_at(fog, 390, 10) == 255 and alpha_at(fog, 100, 100) == 0
    assert post("/strokes", {"op": "erase", "shape": "area", "size": 4, "points": [[350, 150], [360, 150]]}).status_code == 400
    assert post("/strokes", {"op": "paint", "shape": "area", "size": 4, "points": [[350, 150]]}).status_code == 200
    assert alpha_at(dm.get(f"{api}/fog.png"), 390, 10) == 0          # "Cover current area"
    post("/undo")
    assert alpha_at(dm.get(f"{api}/fog.png"), 390, 10) == 255
    r = post("/reveal", {"x": 100, "y": 100})       # the party leaves the free-hand area
    assert r.json()["freehand_state"] == {"active": None, "any": False}
