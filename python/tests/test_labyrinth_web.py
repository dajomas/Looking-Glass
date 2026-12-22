"""I16: labyrinth mode over HTTP: settings, refresh on reveal, overlay, double-reveal option, editor page."""
import io

import pytest
pytest.importorskip("fastapi")
from PIL import Image

from test_web import env, csrf_of  # noqa: F401 - fixture
from test_fog_response_web import prepare


@pytest.fixture
def maze(env):
    ctx, dm, alice, cid, mid = prepare(env)
    with ctx.db.connect() as conn:
        conn.execute("DELETE FROM fog_ops WHERE map_id=?", (mid,))
        walls = [(0, 0, 400, 0), (0, 200, 400, 200), (0, 0, 0, 200), (400, 0, 400, 200)]
        walls += [(x, 0, x, 200) for x in (100, 200, 300)]
        conn.executemany("INSERT INTO walls(map_id,x1,y1,x2,y2) VALUES(?,?,?,?,?)", [(mid, *w) for w in walls])
        conn.execute("UPDATE maps SET walls_version=walls_version+1 WHERE id=?", (mid,))
    return ctx, dm, alice, cid, mid, {"X-CSRF-Token": csrf_of(dm)}


def reveal(dm, mid, headers, room, op="reveal"):
    return dm.post(f"/api/maps/{mid}/{op}", json={"x": room * 100 + 50, "y": 100}, headers=headers)


def test_settings_payload_overlay_and_off(maze):
    ctx, dm, alice, cid, mid, headers = maze
    assert dm.get(f"/api/maps/{mid}").json()["labyrinth"] == {"enabled": False, "size": 3, "explored": False, "state": None}
    for room in range(4):
        reveal(dm, mid, headers, room)
    path = f"/api/maps/{mid}/labyrinth"
    assert dm.post(path, json={"enabled": True, "size": 2}).status_code == 403              # CSRF
    assert dm.post(path, json={"enabled": True, "size": 0}, headers=headers).status_code == 422
    on = dm.post(path, json={"enabled": True, "size": 2, "explored": True}, headers=headers)
    assert on.status_code == 200
    data = on.json()
    assert data["labyrinth"] == {"enabled": True, "size": 2, "explored": True,
                                 "state": {"visible": 2, "previously_seen": 2, "all_revealed": False}}
    assert data["reverted_rooms"] == 0
    overlay = dm.get(f"/api/maps/{mid}/labyrinth.png")
    assert overlay.status_code == 200 and overlay.headers["cache-control"] == "no-store"
    png = Image.open(io.BytesIO(overlay.content))
    scale = data["work_scale"]
    assert png.getpixel((int(50 * scale), int(100 * scale)))[3] > 0                       # room 0 seen before
    assert png.getpixel((int(350 * scale), int(100 * scale)))[3] == 0                     # room 3 visible
    assert alice.get(f"/api/maps/{mid}/labyrinth.png").status_code in (401, 403, 404)      # DM only
    off = dm.post(path, json={"enabled": False, "size": 2}, headers=headers).json()
    assert off["labyrinth"]["enabled"] is False and off["labyrinth"]["state"] is None
    with ctx.db.connect() as conn:
        ops = [r[0] for r in conn.execute("SELECT op FROM fog_ops WHERE map_id=? ORDER BY id", (mid,))]
    assert ops == ["reveal"] * 4 + ["hide"] * 2                                            # map stays as it is


def test_revealing_a_visible_area_refreshes_it(maze):
    ctx, dm, alice, cid, mid, headers = maze
    dm.post(f"/api/maps/{mid}/labyrinth", json={"enabled": True, "size": 2}, headers=headers)
    for room in (0, 1):
        reveal(dm, mid, headers, room)
    newest = reveal(dm, mid, headers, 1).json()                                          # already newest
    assert newest["changed"] is False
    refreshed = reveal(dm, mid, headers, 0).json()                                       # refresh room 0
    assert refreshed.get("changed", True) is not False
    reveal(dm, mid, headers, 2)                                                           # room 1 drops out
    state = dm.get(f"/api/maps/{mid}").json()["labyrinth"]["state"]
    assert state == {"visible": 2, "previously_seen": 1, "all_revealed": False}
    with ctx.db.connect() as conn:
        assert conn.execute("SELECT COUNT(*) FROM fog_ops WHERE map_id=?", (mid,)).fetchone()[0] == 4


def test_editor_page_and_double_reveal_option(maze):
    ctx, dm, alice, cid, mid, headers = maze
    page = dm.get(f"/maps/{mid}").text
    for marker in ('id="labyrinth-controls"', 'id="labyrinth-enabled"', 'id="labyrinth-size"',
                   'id="labyrinth-explored"', 'id="double-labyrinth-revert"', "admin_map_editor.js?v=panel-column-2"):
        assert marker in page


def test_turning_off_with_dimmed_areas_revealed(maze):
    ctx, dm, alice, cid, mid, headers = maze
    path = f"/api/maps/{mid}/labyrinth"
    dm.post(path, json={"enabled": True, "size": 2, "explored": True}, headers=headers)
    for room in range(4):
        reveal(dm, mid, headers, room)
    assert dm.post(path, json={"enabled": False, "size": 2, "seen": "maybe"}, headers=headers).status_code == 422
    off = dm.post(path, json={"enabled": False, "size": 2, "explored": True, "seen": "reveal"}, headers=headers)
    assert off.status_code == 200 and off.json()["labyrinth"]["enabled"] is False
    with ctx.db.connect() as conn:
        ops = [r[0] for r in conn.execute("SELECT op FROM fog_ops WHERE map_id=? ORDER BY id", (mid,))]
    assert ops == ["reveal"] * 4                                  # everything seen stays uncovered: nothing to add
    page = dm.get(f"/maps/{mid}").text
    assert 'id="labyrinth-off-dialog"' in page and ">Reveal them<" in page and ">Hide them<" in page


@pytest.mark.parametrize("explored", [False, True])
def test_player_fit_includes_dimmed_areas_only_when_shown(maze, explored):
    ctx, dm, alice, cid, mid, headers = maze
    dm.post(f"/api/maps/{mid}/labyrinth", json={"enabled": True, "size": 2, "explored": explored}, headers=headers)
    for room in range(4):
        reveal(dm, mid, headers, room)                       # rooms 2-3 visible, 0-1 seen before
    bounds = alice.get(f"/api/c/{cid}/state").json()["map"]["revealed_bounds"]
    assert (bounds["x"] < 50) is explored and bounds["x"] + bounds["width"] <= 410
