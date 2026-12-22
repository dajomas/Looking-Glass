"""I22: free-hand fog areas: strokes, replay per party, labyrinth window, storage."""
import json

import pytest
from PIL import Image

from looking_glass.config import DEFAULTS
from looking_glass.services import freehand
from looking_glass.services.fog import FogEngine, MapSpec
from looking_glass.services.wall_model import Calibration, FogOp, FogOps, WallSegment

W, H = 500, 100            # five rooms of 100 px in a row; room 2 (x 200-300) is free-hand
FREE = [(250.0, 50.0)]


@pytest.fixture
def engine(tmp_path):
    fog = dict(DEFAULTS["fog"], work_max_dim=500, feather_px=0)
    return FogEngine(fog, dict(DEFAULTS["viewer"], image_format="png"), tmp_path / "cache")


@pytest.fixture
def spec(tmp_path):
    image = tmp_path / "a.png"
    Image.new("RGB", (W, H), (200, 40, 40)).save(image)
    segs = [WallSegment(0, 0, W, 0), WallSegment(0, H, W, H), WallSegment(0, 0, 0, H), WallSegment(W, 0, W, H)]
    segs += [WallSegment(x, 0, x, H) for x in range(100, W, 100)]
    return MapSpec(1, W, H, image, Calibration(), True, 1, 1), segs


def stroke(op, points, size=20, shape="circle", party=None):
    text = freehand.parse({"shape": shape, "size": size, "points": points})
    return FogOp(op, points[0][0], points[0][1], party, stroke=text)


version = iter(range(1, 10**6))


def shown(engine, spec, ops, *points):
    s = spec[0]
    s = MapSpec(s.id, s.width, s.height, s.image_path, s.calibration, s.doors_block, s.walls_version, next(version),
                labyrinth_explored=s.labyrinth_explored)
    m = engine.mask(s, spec[1], ops)
    return [bool(m[int(y * m.shape[0] / H), int(x * m.shape[1] / W)]) for x, y in points]


def test_parse_validates_and_normalises():
    text = freehand.parse({"shape": "square", "size": 30, "points": [[1, 2], [3.25, 4]]}, 100, 100)
    assert json.loads(text) == {"shape": "square", "size": 30.0, "points": [[1.0, 2.0], [3.2, 4.0]]}
    for bad in ({"shape": "star", "size": 30, "points": [[1, 2]]}, {"shape": "circle", "size": 1, "points": [[1, 2]]},
                {"shape": "circle", "size": 30, "points": []}, {"shape": "circle", "size": 30, "points": [[1, "a"]]},
                {"shape": "circle", "size": 30, "points": [[1, 2]], "x": 1}):
        with pytest.raises(ValueError):
            freehand.parse(bad)
    with pytest.raises(ValueError):
        freehand.parse({"shape": "circle", "size": 10, "points": [[900, 2]]}, 100, 100)


def test_strokes_uncover_only_what_they_touch_in_free_hand_areas(engine, spec):
    ops = FogOps([stroke("erase", [[230, 50], [250, 50]])], freehand=FREE)
    assert shown(engine, spec, ops, (240, 50), (290, 90), (150, 50)) == [True, False, False]
    # A plain reveal in a free-hand area uncovers nothing more there; elsewhere whole areas.
    ops = FogOps(list(ops) + [FogOp("reveal", 280, 80), FogOp("reveal", 150, 50)], freehand=FREE)
    assert shown(engine, spec, ops, (240, 50), (280, 80), (150, 50)) == [True, False, True]
    # The eraser never reaches past the area's walls, even when it overlaps them.
    ops = FogOps([stroke("erase", [[210, 50]], size=60), FogOp("reveal", 50, 50)], freehand=FREE)
    assert shown(engine, spec, ops, (205, 50), (185, 50)) == [True, False]
    # Paint covers again, in order; a square eraser is square.
    ops = FogOps([stroke("erase", [[250, 50]], 60), stroke("paint", [[250, 50]], 20, "square")], freehand=FREE)
    assert shown(engine, spec, ops, (250, 50), (275, 50), (258, 58)) == [False, True, False]
    # Without the free-hand mark the same stroke does nothing (and a reveal uncovers the whole area).
    ops = FogOps([stroke("erase", [[250, 50]], 60)])
    assert shown(engine, spec, ops, (250, 50)) == [False]


def test_reset_reveal_all_and_hide(engine, spec):
    base = [stroke("erase", [[250, 50]], 40)]
    assert shown(engine, spec, FogOps(base + [FogOp("hide_all")], freehand=FREE), (250, 50)) == [False]
    assert shown(engine, spec, FogOps([FogOp("reveal_all")], freehand=FREE), (290, 90), (250, 50)) == [True, True]
    # Hiding the area covers it, but its strokes are remembered: entering it again shows them.
    hidden = base + [FogOp("hide", 280, 80)]
    assert shown(engine, spec, FogOps(hidden, freehand=FREE), (250, 50)) == [False]
    assert shown(engine, spec, FogOps(hidden + [FogOp("reveal", 280, 80)], freehand=FREE), (250, 50)) == [True]
    # Covering all free-hand areas again: a paint stroke over everything.
    cover = base + [stroke("paint", [[0, 0]], shape="all")]
    assert shown(engine, spec, FogOps(cover, freehand=FREE), (250, 50)) == [False]


def test_labyrinth_counts_a_free_hand_area_as_one_and_remembers_it(engine, spec):
    ops = [stroke("erase", [[230, 50]], 20), stroke("erase", [[270, 50]], 20), FogOp("reveal", 50, 50)]
    lab = FogOps(ops, 2, freehand=FREE)
    assert shown(engine, spec, lab, (230, 50), (270, 50), (50, 50)) == [True, True, True]   # 2 areas, not 3
    gone = FogOps(ops + [FogOp("reveal", 150, 50)], 2, freehand=FREE)
    assert shown(engine, spec, gone, (230, 50), (50, 50), (150, 50)) == [False, True, True]
    back = FogOps(ops + [FogOp("reveal", 150, 50), stroke("erase", [[250, 80]], 10)], 2, freehand=FREE)
    assert shown(engine, spec, back, (230, 50), (270, 50), (250, 80), (50, 50)) == [True, True, True, False]
    replay = engine.replay(engine.area_map(*spec), back)
    assert replay.location(None) == (250, 80)


def test_parties_keep_their_own_strokes_and_a_join_keeps_both(engine, spec):
    ops = [FogOp("split", party=1), FogOp("split", party=2),
           stroke("erase", [[220, 50]], 20, party=1), stroke("erase", [[280, 50]], 20, party=2)]
    view = lambda v, extra=(): FogOps(ops + list(extra), view=v, freehand=FREE)
    assert shown(engine, spec, view(1), (220, 50), (280, 50)) == [True, False]
    assert shown(engine, spec, view(2), (220, 50), (280, 50)) == [False, True]
    assert shown(engine, spec, view(None), (220, 50), (280, 50)) == [True, True]
    joined = [FogOp("merge", party=1, source=2), stroke("paint", [[220, 50]], 20, party=1)]
    assert shown(engine, spec, view(1, joined), (220, 50), (280, 50)) == [False, True]


# ------------------------------------------------------------------ storage
@pytest.fixture
def db(tmp_path):
    from looking_glass.db import Database
    image = tmp_path / "maps" / "1" / "a.png"
    image.parent.mkdir(parents=True)
    Image.new("RGB", (W, H), (200, 40, 40)).save(image)
    db = Database(tmp_path / "t.db"); db.migrate()
    with db.connect() as c:
        c.execute("INSERT INTO users(id,username,password_hash,role) VALUES(1,'dm','x','admin')")
        for cid in (1, 2):
            c.execute("INSERT INTO campaigns(id,name,owner_id) VALUES(?,?,1)", (cid, f"C{cid}"))
        c.execute("INSERT INTO maps(id,campaign_id,name,image_file,width,height) VALUES(1,1,'M','1/a.png',?,?)", (W, H))
        for x in range(100, W, 100):
            c.execute("INSERT INTO walls(map_id,x1,y1,x2,y2) VALUES(1,?,0,?,?)", (x, x, H))
    return db


def test_marked_areas_and_strokes_survive_backups_checkpoints_and_copies(tmp_path, engine, spec, db):
    from looking_glass.repositories import fog_ops as fog_repo
    from looking_glass.services import parties, session_checkpoints as checkpoints
    from looking_glass.services.campaign_backup import export_campaign, restore_campaign
    from looking_glass.services.duplication import duplicate
    maps = tmp_path / "maps"
    text = freehand.parse({"shape": "circle", "size": 30, "points": [[240, 50], [260, 50]]})
    with db.connect() as c:
        assert freehand.toggle(c, engine, spec[0], spec[1], 1, 250, 50) is True
        assert freehand.toggle(c, engine, spec[0], spec[1], 1, 220, 20) is False     # same area: unmarked
        assert freehand.toggle(c, engine, spec[0], spec[1], 1, 250, 50) is True
        fog_repo.add(c, 1, "erase", 240, 50, 1, stroke=text)
        ops = fog_repo.list_for_map(c, 1)
        assert list(ops.freehand) == [(250.0, 50.0)] and ops[-1].stroke == text
        with pytest.raises(Exception):     # a stroke step needs a stroke, and only stroke steps have one
            c.execute("INSERT INTO fog_ops(map_id,op) VALUES(1,'erase')")
        with pytest.raises(Exception):
            c.execute("INSERT INTO fog_ops(map_id,op,stroke) VALUES(1,'reveal',?)", (text,))
        raw = export_campaign(c, 1, maps)
    with db.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        restore_campaign(c, 2, maps, raw, 10**8, [])
        new = c.execute("SELECT MIN(id) FROM maps WHERE campaign_id=2").fetchone()[0]
        assert [tuple(r) for r in c.execute("SELECT x,y FROM map_freehand_areas WHERE map_id=?", (new,))] == [(250.0, 50.0)]
        assert [tuple(r) for r in c.execute("SELECT op,stroke FROM fog_ops WHERE map_id=?", (new,))] == [("erase", text)]
        c.execute("ROLLBACK")

    # Steps are checked: a stroke must parse, and only erase/paint carry one.
    assert parties.valid_step({"op": "erase", "stroke": text})
    assert not parties.valid_step({"op": "erase", "stroke": None})
    assert not parties.valid_step({"op": "reveal", "stroke": text})
    assert not parties.valid_step({"op": "paint", "stroke": '{"shape":"star"}'})

    config = dict(DEFAULTS["fog"])
    with db.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        saved = checkpoints.create(c, 1, "cp", "", maps, config, 1)
        c.execute("DELETE FROM fog_ops WHERE map_id=1")
        c.execute("COMMIT")
    with db.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        view = checkpoints.preview(c, 1, saved, maps, config)
        checkpoints.restore(c, 1, saved, maps, config, 1, view["token"])
        c.execute("COMMIT")
        assert [tuple(r) for r in c.execute("SELECT op,stroke FROM fog_ops WHERE map_id=1")] == [("erase", text)]

    with db.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        created = []
        copy = duplicate(c, 1, maps, created, "Copy", 1, map_id=1)
        target = c.execute("SELECT MAX(id) FROM maps WHERE campaign_id=1").fetchone()[0]
        assert [tuple(r) for r in c.execute("SELECT x,y FROM map_freehand_areas WHERE map_id=?", (target,))] == [(250.0, 50.0)]
        c.execute("ROLLBACK")


def test_strokes_stay_in_the_area_they_start_in(engine, spec):
    """Reported 2026-12-22: a stroke erased past walls into another free-hand area."""
    both = [(250.0, 50.0), (350.0, 50.0)]
    ops = [stroke("erase", [[340, 50]], 10), stroke("erase", [[270, 50], [330, 50]], 30)]
    assert shown(engine, spec, FogOps(ops, freehand=both), (290, 50), (320, 50), (340, 50)) == [True, False, True]
    # "Uncover entire area": the whole area of its point, nothing beyond.
    ops = [stroke("erase", [[250, 50]], shape="area"), FogOp("reveal", 350, 50)]
    assert shown(engine, spec, FogOps(ops, freehand=both), (205, 5), (295, 95), (310, 50)) == [True, True, False]
    ops += [stroke("paint", [[260, 50]], 20)]
    assert shown(engine, spec, FogOps(ops, freehand=both), (260, 50), (290, 90)) == [False, True]


def test_the_party_is_where_the_stroke_ended(engine, spec):
    """Reported 2026-12-22: the party marker went to the start of the drag."""
    ops = FogOps([stroke("erase", [[210, 50], [250, 50], [290, 80], [320, 80]])], freehand=FREE)
    replay = engine.replay(engine.area_map(*spec), ops)
    assert replay.location(None) == (290.0, 80.0)      # the last point still in the area


def test_uncovering_a_whole_area_shows_its_walls_like_a_reveal(engine, spec):
    """Reported 2026-12-22: after "Uncover entire area" fog lines stayed along the walls
    between the area and an uncovered neighbour."""
    import numpy as np
    s, segs = spec

    def mask(ops):
        s2 = MapSpec(s.id, s.width, s.height, s.image_path, s.calibration, s.doors_block, s.walls_version, next(version))
        return engine.mask(s2, segs, ops)
    for neighbours in ([], [FogOp("reveal", 150, 50)], [FogOp("reveal", 150, 50), FogOp("reveal", 350, 50)]):
        erased = mask(FogOps(neighbours + [stroke("erase", [[250, 50]], shape="area")], freehand=FREE))
        revealed = mask(FogOps(neighbours + [FogOp("reveal", 250, 50)]))
        assert np.array_equal(erased, revealed), len(neighbours)
