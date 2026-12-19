"""I16: labyrinth mode replay, admin overlay, dimmed player view, settings and double-reveal reverts."""
import io

import numpy as np
import pytest
from PIL import Image

from looking_glass.config import DEFAULTS
from looking_glass.db import Database
from looking_glass.repositories import fog_ops as fog_repo
from looking_glass.services import labyrinth
from looking_glass.services.fog import FogEngine, MapSpec
from looking_glass.services.wall_model import Calibration, FogOp, FogOps, WallSegment

W, H, ROOMS = 500, 100, 5          # five rooms of 100 px in a row


@pytest.fixture
def engine(tmp_path):
    fog = dict(DEFAULTS["fog"], work_max_dim=500, feather_px=0)
    return FogEngine(fog, dict(DEFAULTS["viewer"], image_format="png"), tmp_path / "cache")


def rooms_spec(tmp_path, map_id=1, explored=False):
    image = tmp_path / "map.png"
    Image.new("RGB", (W, H), (200, 40, 40)).save(image)
    segs = [WallSegment(0, 0, W, 0), WallSegment(0, H, W, H), WallSegment(0, 0, 0, H), WallSegment(W, 0, W, H)]
    segs += [WallSegment(x, 0, x, H) for x in range(100, W, 100)]
    return MapSpec(map_id, W, H, image, Calibration(), True, 1, 1, labyrinth_explored=explored), segs


def reveal(i):
    return FogOp("reveal", i * 100 + 50, 50)


def labels(engine, spec, segs, ops):
    area = engine.area_map(spec, segs)
    room = {engine.label_at(area, i * 100 + 50, 50): i for i in range(ROOMS)}
    return {room[label] for label in engine.revealed_labels(area, ops)}, area, room


def test_only_the_last_n_areas_stay_uncovered(engine, tmp_path):
    spec, segs = rooms_spec(tmp_path)
    ops = FogOps([reveal(0), reveal(1), reveal(2), reveal(3)], 3)
    visible, area, room = labels(engine, spec, segs, ops)
    assert visible == {1, 2, 3}
    state = engine.labyrinth_state(area, ops, 3)
    assert {room[l] for l in state.previously_seen} == {0}
    # The same operations without labyrinth mode replay as before.
    assert labels(engine, spec, segs, FogOps(ops, None))[0] == {0, 1, 2, 3}
    assert labels(engine, spec, segs, list(ops))[0] == {0, 1, 2, 3}


def test_revealing_a_visible_area_refreshes_it(engine, tmp_path):
    spec, segs = rooms_spec(tmp_path)
    ops = FogOps([reveal(0), reveal(1), reveal(2), reveal(0), reveal(3)], 3)
    assert labels(engine, spec, segs, ops)[0] == {0, 2, 3}


@pytest.mark.parametrize("ops,visible,seen", [
    ([reveal(0), reveal(1), FogOp("hide", 150, 50), reveal(2)], {0, 2}, {1}),            # hide leaves the window
    ([reveal(0), reveal(1), FogOp("reveal_all")], {0, 1, 2, 3, 4}, set()),                 # everything until...
    ([reveal(0), reveal(1), FogOp("reveal_all"), reveal(4)], {1, 4}, {0, 2, 3}),           # ...the next reveal
    ([reveal(0), FogOp("reveal_all"), FogOp("hide", 250, 50)], {0, 1, 3, 4}, {2}),
    ([reveal(0), reveal(1), FogOp("hide_all"), reveal(2)], {2}, set()),                    # hide all starts over
])
def test_hide_reveal_all_and_hide_all(engine, tmp_path, ops, visible, seen):
    spec, segs = rooms_spec(tmp_path)
    got, area, room = labels(engine, spec, segs, FogOps(ops, 2))
    assert got == visible
    assert {room[l] for l in engine.labyrinth_state(area, FogOps(ops, 2), 2).previously_seen} == seen


def test_admin_overlay_tints_previously_seen_areas_only(engine, tmp_path):
    spec, segs = rooms_spec(tmp_path)
    ops = FogOps([reveal(0), reveal(1), reveal(2)], 2)
    png = Image.open(io.BytesIO(engine.labyrinth_png(spec, segs, ops)))
    scale = engine.work_scale(W, H)
    at = lambda x: png.getpixel((int(x * scale), int(50 * scale)))
    assert at(50) == engine.LABYRINTH_SEEN_RGBA                       # room 0: seen before
    assert at(150)[3] == 0 and at(250)[3] == 0 and at(350)[3] == 0     # visible or never seen
    plain = Image.open(io.BytesIO(engine.labyrinth_png(spec, segs, FogOps(ops, None))))
    assert plain.getextrema()[3] == (0, 0)


@pytest.mark.parametrize("explored", [False, True])
def test_player_view_full_fog_or_dimmed(engine, tmp_path, explored):
    spec, segs = rooms_spec(tmp_path, explored=explored)
    ops = FogOps([reveal(0), reveal(1), reveal(2)], 2)
    image = Image.open(engine.viewer_image(spec, segs, ops)).convert("RGB")
    sx = image.width / W
    pixel = lambda x: image.getpixel((int(x * sx), int(50 * sx)))
    fog = engine.fog_rgb
    assert pixel(250) == (200, 40, 40)                                 # visible
    assert pixel(350) == fog                                           # never seen
    if explored:
        seen = pixel(50)
        assert seen != fog and seen != (200, 40, 40)                   # dimmed, not shown
        assert max(seen) - min(seen) < 3                               # greyscale
    else:
        assert pixel(50) == fog


def make_db(tmp_path, spec):
    db = Database(tmp_path / "t.db"); db.migrate()
    with db.connect() as c:
        c.execute("INSERT INTO users(id,username,password_hash,role) VALUES(1,'dm','x','admin')")
        c.execute("INSERT INTO campaigns(id,name) VALUES(1,'C')")
        c.execute("INSERT INTO maps(id,campaign_id,name,image_file,width,height) VALUES(1,1,'M','map.png',?,?)", (W, H))
        for i in range(ROOMS):
            fog_repo.add(c, 1, "reveal", i * 100 + 50, 50, 1)
    return db


def test_repository_carries_the_setting(engine, tmp_path):
    spec, segs = rooms_spec(tmp_path)
    db = make_db(tmp_path, spec)
    with db.connect() as c:
        assert fog_repo.list_for_map(c, 1).labyrinth is None
        c.execute("UPDATE maps SET labyrinth_enabled=1, labyrinth_size=2 WHERE id=1")
        ops = fog_repo.list_for_map(c, 1)
        assert ops.labyrinth == 2 and len(ops) == ROOMS
        assert labyrinth.summary(engine, spec, segs, ops) == {"visible": 2, "previously_seen": 3, "all_revealed": False}


def test_turning_it_off_keeps_the_map_as_it_is_without_hide_all(engine, tmp_path):
    spec, segs = rooms_spec(tmp_path)
    db = make_db(tmp_path, spec)
    with db.connect() as c:
        c.execute("INSERT INTO door_runtime_states(wall_id,kind) SELECT 1,'locked_door' WHERE 0")  # table exists
        labyrinth.update(c, engine, spec, segs, 1, True, 2, False, 1)
        version = c.execute("SELECT fog_version FROM maps WHERE id=1").fetchone()[0]
        assert labels(engine, spec, segs, fog_repo.list_for_map(c, 1))[0] == {3, 4}
        labyrinth.update(c, engine, spec, segs, 1, False, 2, False, 1)
        ops = fog_repo.list_for_map(c, 1)
        assert ops.labyrinth is None and labels(engine, spec, segs, ops)[0] == {3, 4}
        assert [op.op for op in ops[ROOMS:]] == ["hide"] * 3                 # plain hides, never hide_all
        assert c.execute("SELECT fog_version FROM maps WHERE id=1").fetchone()[0] > version
        # Turning it on again with a larger window: nothing comes back that was hidden on purpose.
        labyrinth.update(c, engine, spec, segs, 1, True, 5, False, 1)
        assert labels(engine, spec, segs, fog_repo.list_for_map(c, 1))[0] == {3, 4}
    with pytest.raises(ValueError, match="between 1 and 99"):
        with db.connect() as c:
            labyrinth.update(c, engine, spec, segs, 1, True, 0, False, 1)


def test_reverting_double_reveal_rooms(engine, tmp_path):
    from looking_glass.services import double_reveal
    spec, segs = rooms_spec(tmp_path)
    db = Database(tmp_path / "t.db"); db.migrate()
    with db.connect() as c:
        c.execute("INSERT INTO users(id,username,password_hash,role) VALUES(1,'dm','x','admin')")
        c.execute("INSERT INTO campaigns(id,name) VALUES(1,'C')")
        c.execute("INSERT INTO maps(id,campaign_id,name,image_file,width,height,labyrinth_enabled,labyrinth_size) "
                  "VALUES(1,1,'M','map.png',?,?,1,2)", (W, H))
        c.execute("INSERT INTO double_reveal_maps(map_id,image_file) VALUES(1,'alt.png')")
        area = engine.area_map(spec, segs)
        for room, revert in ((0, True), (1, False)):
            key = double_reveal.configure(c, spec, area, room * 100 + 50, 50, 0, True, None, revert)
            double_reveal.change(c, spec, area, key, 1, True)
        for i in (0, 1):
            fog_repo.add(c, 1, "reveal", i * 100 + 50, 50, 1)
        before = fog_repo.list_for_map(c, 1)
        fog_repo.add(c, 1, "reveal", 250, 50, 1)                            # room 0 leaves the window
        assert labyrinth.revert_rooms(c, engine, spec, segs, before) == 1
        state = {r["x"]: (r["true_active"], r["labyrinth_revert"]) for r in c.execute("SELECT * FROM double_reveal_rooms")}
        assert state == {50: (0, 1), 150: (1, 0)}                           # only the marked room reverted
        double_reveal.undo(c, spec, area)                                   # an ordinary, undoable change
        assert c.execute("SELECT true_active FROM double_reveal_rooms WHERE x=50").fetchone()[0] == 1
        # Without labyrinth mode nothing reverts.
        c.execute("UPDATE maps SET labyrinth_enabled=0 WHERE id=1")
        before = fog_repo.list_for_map(c, 1)
        fog_repo.add(c, 1, "hide", 50, 50, 1)
        assert labyrinth.revert_rooms(c, engine, spec, segs, before) == 0


def test_label_point_maps_back_to_its_area(engine, tmp_path):
    spec, segs = rooms_spec(tmp_path)
    area = engine.area_map(spec, segs)
    for label in range(1, area.count + 1):
        point = labyrinth.label_point(area, label)
        assert engine.label_at(area, *point) == label


def test_backups_keep_the_setting_and_older_backups_restore_with_it_off(tmp_path):
    import json
    import zipfile
    from looking_glass.services.campaign_backup import export_campaign, restore_campaign
    db = Database(tmp_path / "b.db"); db.migrate()
    maps = tmp_path / "maps"; (maps / "1").mkdir(parents=True)
    Image.new("RGB", (20, 30)).save(maps / "1/a.png")
    with db.connect() as c:
        c.execute("INSERT INTO users(id,username,password_hash,role) VALUES(1,'dm','x','admin')")
        for cid in (1, 2):
            c.execute("INSERT INTO campaigns(id,name,owner_id) VALUES(?,?,1)", (cid, f"C{cid}"))
        c.execute("INSERT INTO maps(id,campaign_id,name,image_file,width,height,labyrinth_enabled,labyrinth_size,"
                  "labyrinth_explored) VALUES(1,1,'M','1/a.png',20,30,1,4,1)")
        raw = export_campaign(c, 1, maps)

    def restored(raw):
        with db.connect() as c:
            c.execute("BEGIN IMMEDIATE")
            restore_campaign(c, 2, maps, raw, 10**7, [])
        with db.connect() as c:
            row = c.execute("SELECT labyrinth_enabled,labyrinth_size,labyrinth_explored FROM maps WHERE campaign_id=2").fetchone()
            return tuple(row)
    assert restored(raw) == (1, 4, 1)
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(raw)) as src, zipfile.ZipFile(out, "w") as dst:
        for name in src.namelist():
            body = src.read(name)
            if name == "campaign.json":
                data = json.loads(body); data["schema"] = 22
                for row in data["tables"]["maps"]:
                    for key in ("labyrinth_enabled", "labyrinth_size", "labyrinth_explored"):
                        row.pop(key)
                body = json.dumps(data).encode()
            dst.writestr(name, body)
    assert restored(out.getvalue()) == (0, 3, 0)


def test_turning_off_can_reveal_the_areas_seen_before(engine, tmp_path):
    spec, segs = rooms_spec(tmp_path)
    db = make_db(tmp_path, spec)                                  # rooms 0-4 revealed in order
    with db.connect() as c:
        fog_repo.add(c, 1, "hide", 450, 50, 1)                    # room 4 hidden by hand while plain
        labyrinth.update(c, engine, spec, segs, 1, True, 2, True, 1)
        # The window held rooms 3 and 4; room 4 was hidden afterwards, so only room 3 is uncovered.
        assert labels(engine, spec, segs, fog_repo.list_for_map(c, 1))[0] == {3}
        labyrinth.update(c, engine, spec, segs, 1, False, 2, True, 1, reveal_seen=True)
        ops = fog_repo.list_for_map(c, 1)
        # Rooms 0-2 and 4 were seen before (dimmed for players): all stay uncovered, room 4 included.
        assert ops.labyrinth is None and labels(engine, spec, segs, ops)[0] == {0, 1, 2, 3, 4}
        assert [op.op for op in ops[ROOMS + 1:]] == ["reveal"]    # only what the plain replay lacked


@pytest.mark.parametrize("explored", [False, True])
def test_player_fit_covers_the_dimmed_areas_when_shown(engine, tmp_path, explored):
    from looking_glass.services.reveal_bounds import revealed_bounds
    spec, segs = rooms_spec(tmp_path, explored=explored)
    ops = FogOps([reveal(0), reveal(1), reveal(2), reveal(3)], 2)        # rooms 2-3 visible, 0-1 seen before
    bounds = revealed_bounds(engine.player_visible(spec, segs, ops), W, H)
    assert bounds["x"] < 20 if explored else 180 <= bounds["x"] <= 210   # room 0 starts at 0, room 2 at 200
    assert bounds["x"] + bounds["width"] <= 420                         # room 4 never seen
    plain = revealed_bounds(engine.mask(spec, segs, ops), W, H)
    assert (bounds == plain) is not explored
