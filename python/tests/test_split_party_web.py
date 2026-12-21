"""I18 step 1: the party bar over HTTP: split, active party, scopes, move, merge, settings, editor page."""
import pytest
pytest.importorskip("fastapi")

from looking_glass.repositories import fog_ops as fog_repo
from looking_glass.web.access import fog_inputs
from test_labyrinth_web import maze, reveal  # noqa: F401 - fixture
from test_web import env  # noqa: F401 - fixture


def rooms(ctx, mid, view=fog_repo.ACTIVE):
    with ctx.db.connect() as conn:
        spec, segs, ops = fog_inputs(ctx, conn, mid, view)
    area = ctx.fog.area_map(spec, segs)
    room = {ctx.fog.label_at(area, i * 100 + 50, 100): i for i in range(4)}
    return {room[label] for label in ctx.fog.revealed_labels(area, ops)}


def test_split_active_party_scopes_move_and_merge(maze):
    ctx, dm, alice, cid, mid, headers = maze
    base = f"/api/maps/{mid}/parties"
    assert dm.get(f"/api/maps/{mid}").json()["parties"] is None
    reveal(dm, mid, headers, 0)
    assert dm.post(f"{base}/split", json={}).status_code == 403                               # CSRF
    assert alice.post(f"{base}/split", json={}, headers=headers).status_code in (401, 403, 404)
    data = dm.post(f"{base}/split", json={"name": "Scouts"}, headers=headers).json()
    bar = data["parties"]
    assert bar["active"] == 1
    assert [(p["party"], p["slot"], p["name"]) for p in bar["list"]] == [(1, 1, "Party 1"), (2, 2, "Scouts")]
    assert bar["list"][0]["location"] == [50, 100]                                           # where the group was
    reveal(dm, mid, headers, 1)                                                              # party 1
    dm.post(f"{base}/active", json={"party": 2}, headers=headers)
    reveal(dm, mid, headers, 3)                                                              # party 2
    assert rooms(ctx, mid) == {0, 3} and rooms(ctx, mid, 1) == {0, 1} and rooms(ctx, mid, None) == {0, 1, 3}
    preview = dm.get(f"/api/maps/{mid}/viewer-preview", params={"party": 1})
    assert preview.status_code == 200
    assert dm.get(f"/api/maps/{mid}/viewer-preview", params={"party": 9}).status_code == 400
    # Reset for the active party only, then Undo; "all" covers every party.
    dm.post(f"/api/maps/{mid}/reset", headers=headers)
    assert rooms(ctx, mid) == set() and rooms(ctx, mid, 1) == {0, 1}
    dm.post(f"/api/maps/{mid}/undo", headers=headers)
    dm.post(f"/api/maps/{mid}/reveal-all", params={"scope": "all"}, headers=headers)
    assert rooms(ctx, mid, 1) == rooms(ctx, mid, 2) == {0, 1, 2, 3}
    dm.post(f"/api/maps/{mid}/reset", params={"scope": "all"}, headers=headers)
    assert rooms(ctx, mid, None) == set()
    reveal(dm, mid, headers, 2)                                                              # party 2 in room 2
    moved = dm.post(f"{base}/2/move", json={"x": 50, "y": 100}, headers=headers).json()      # backtracked to room 0
    assert next(p for p in moved["parties"]["list"] if p["party"] == 2)["location"] == [50, 100]
    assert dm.post(f"{base}/9/move", json={"x": 50, "y": 100}, headers=headers).status_code == 400
    named = dm.post(f"{base}/2", json={"name": "Rogues", "labyrinth_size": 2},
                    headers=headers).json()
    assert next(p for p in named["parties"]["list"] if p["party"] == 2)["labyrinth_size"] == 2
    assert dm.post(f"{base}/2", json={"name": ""}, headers=headers).status_code == 422
    merged = dm.post(f"{base}/merge", json={"party": 2, "into": 1}, headers=headers).json()
    assert [p["party"] for p in merged["parties"]["list"]] == [1] and merged["parties"]["active"] == 1
    assert rooms(ctx, mid) == {0, 2}                                                         # everything both saw


def test_editor_page_has_the_party_bar(maze):
    ctx, dm, alice, cid, mid, headers = maze
    page = dm.get(f"/maps/{mid}").text
    for marker in ('id="parties-panel"', 'id="party-bar"', 'id="party-split"', 'id="party-markers"', 'party_bar.js?v=party-5'):
        assert marker in page


def test_party_members_see_their_party_screen(maze):
    from looking_glass.repositories import maps as maps_repo
    ctx, dm, alice, cid, mid, headers = maze
    base = f"/api/maps/{mid}/parties"
    with ctx.db.connect() as conn:
        other = maps_repo.create(conn, cid, "Cellar", *conn.execute(
            "SELECT image_file,width,height FROM maps WHERE id=?", (mid,)).fetchone(), True)
    reveal(dm, mid, headers, 0)
    bar = dm.post(f"{base}/split", json={}, headers=headers).json()["parties"]
    assert [p["name"] for p in bar["players"]] == ["alice"]
    assert dm.post(f"{base}/2/members", json={"user_ids": [1]}, headers=headers).status_code == 400  # not a player
    assert dm.post(f"{base}/2/members", json={"user_ids": [], "scribe_ids": [4]},
                   headers=headers).status_code == 400                          # a scribe must be a member
    bar = dm.post(f"{base}/2/members", json={"user_ids": [4], "scribe_ids": [4]}, headers=headers).json()["parties"]
    assert bar["list"][1]["members"] == [4] and bar["list"][1]["scribes"] == [4]
    assert bar["players"][0]["scribe"] is True
    reveal(dm, mid, headers, 1)                                         # party 1 (active)
    shared = alice.get(f"/api/c/{cid}/state").json()
    assert shared["party"] == "Party 2" and shared["map"]["version"].endswith("@p2")
    assert alice.get(shared["map"]["image_url"]).status_code == 200
    # Party 1 travels: "Show this map" moves the active party; alice's party stays.
    assert dm.post(f"/api/campaigns/{cid}/active", json={"map_id": other, "fog_action": "restore"},
                   headers=headers).status_code == 200
    assert alice.get(f"/api/c/{cid}/state").json()["map"]["name"] == "Map"
    page = dm.get(f"/api/maps/{other}").json()["parties"]
    assert [(p["party"], p["map_name"]) for p in page["list"]] == [(1, "Cellar"), (2, "Map")]
    # Choosing party 2 brings the shared screen to its map.
    assert dm.post(f"/api/maps/{other}/parties/active", json={"party": 2}, headers=headers).json()["is_active"] is False
    with ctx.db.connect() as conn:
        assert conn.execute("SELECT active_map_id FROM campaigns WHERE id=?", (cid,)).fetchone()[0] == mid
    blank = dm.post(f"{base}/shared", json={"blank": True}, headers=headers).json()
    assert blank["parties"]["shared_blank"] is True
    assert alice.get(f"/api/c/{cid}/state").json()["map"]["name"] == "Map"   # her party's screen, not the shared one
    status = dm.get(f"/api/campaigns/{cid}/viewer-status")
    assert status.status_code == 200
