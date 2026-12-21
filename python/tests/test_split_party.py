"""I18 step 1: split party — fog per party, split and merge steps, scopes, backups and checkpoints."""
import io
import json
import zipfile

import pytest
from PIL import Image

from looking_glass.config import DEFAULTS
from looking_glass.db import Database
from looking_glass.repositories import fog_ops as fog_repo
from looking_glass.services import labyrinth, parties
from looking_glass.services.fog import FogEngine, MapSpec
from looking_glass.services.wall_model import Calibration, FogOp, FogOps, WallSegment

W, H, ROOMS = 500, 100, 5          # five rooms of 100 px in a row


@pytest.fixture
def engine(tmp_path):
    fog = dict(DEFAULTS["fog"], work_max_dim=500, feather_px=0)
    return FogEngine(fog, dict(DEFAULTS["viewer"], image_format="png"), tmp_path / "cache")


@pytest.fixture
def spec(tmp_path):
    image = tmp_path / "maps" / "1" / "a.png"
    image.parent.mkdir(parents=True)
    Image.new("RGB", (W, H), (200, 40, 40)).save(image)
    segs = [WallSegment(0, 0, W, 0), WallSegment(0, H, W, H), WallSegment(0, 0, 0, H), WallSegment(W, 0, W, H)]
    segs += [WallSegment(x, 0, x, H) for x in range(100, W, 100)]
    return MapSpec(1, W, H, image, Calibration(), True, 1, 1), segs


@pytest.fixture
def db(tmp_path):
    db = Database(tmp_path / "t.db"); db.migrate()
    with db.connect() as c:
        c.execute("INSERT INTO users(id,username,password_hash,role) VALUES(1,'dm','x','admin')")
        for cid in (1, 2):
            c.execute("INSERT INTO campaigns(id,name,owner_id) VALUES(?,?,1)", (cid, f"C{cid}"))
        c.execute("INSERT INTO maps(id,campaign_id,name,image_file,width,height) VALUES(1,1,'M','1/a.png',?,?)", (W, H))
        c.execute("INSERT INTO maps(id,campaign_id,name,image_file,width,height) VALUES(2,1,'N','1/a.png',?,?)", (W, H))
    return db


def rooms(engine, spec, ops):
    spec, segs = spec
    area = engine.area_map(spec, segs)
    room = {engine.label_at(area, i * 100 + 50, 50): i for i in range(ROOMS)}
    return {room[label] for label in engine.revealed_labels(area, ops)}


def reveal(c, i, party=fog_repo.ACTIVE):
    fog_repo.add(c, 1, "reveal", i * 100 + 50, 50, 1, party)


def test_replay_gives_each_party_its_own_fog(engine, spec):
    ops = [FogOp("reveal", 50, 50), FogOp("split", party=1), FogOp("split", party=2),
           FogOp("reveal", 150, 50, 1), FogOp("reveal", 250, 50, 2), FogOp("reveal", 350, 50)]
    assert rooms(engine, spec, FogOps(ops, view=1)) == {0, 1, 3}        # its own, shared and for-everyone steps
    assert rooms(engine, spec, FogOps(ops, view=2)) == {0, 2, 3}
    assert rooms(engine, spec, FogOps(ops, view=None)) == {0, 1, 2, 3}  # the DM: every party together
    merged = ops + [FogOp("merge", party=1, source=2), FogOp("hide", 50, 50, 1)]
    assert rooms(engine, spec, FogOps(merged, view=1)) == {1, 2, 3}     # knows everything both saw
    assert rooms(engine, spec, FogOps(merged, view=None)) == {1, 2, 3}


def test_labyrinth_window_per_party_with_its_own_size(engine, spec):
    ops = [FogOp("split", party=1), FogOp("split", party=2)]
    ops += [FogOp("reveal", i * 100 + 50, 50, 1) for i in range(4)] + [FogOp("reveal", 450, 50, 2)]
    assert rooms(engine, spec, FogOps(ops, 2, view=1)) == {2, 3}
    assert rooms(engine, spec, FogOps(ops, 2, {1: 3}, view=1)) == {1, 2, 3}   # the party's own N overrides the map's
    assert rooms(engine, spec, FogOps(ops, 2, view=None)) == {2, 3, 4}
    state = engine.labyrinth_state(engine.area_map(*spec), FogOps(ops, 2, view=1), 2)
    assert len(state.previously_seen) == 2
    # Party 2 (rooms 3 and 4, both newer) joins party 1 in room 1: party 1's location stays uncovered.
    joined = ops[:4] + [FogOp("reveal", 350, 50, 2), FogOp("reveal", 450, 50, 2), FogOp("merge", party=1, source=2)]
    assert rooms(engine, spec, FogOps(joined, 2, view=1)) == {1, 4}
    replay = engine.replay(engine.area_map(*spec), FogOps(joined, 2))
    assert replay.location(1) == (150, 50)


def test_split_merge_and_active_party(engine, spec, db):
    with db.connect() as c:
        reveal(c, 0)
        assert parties.split(c, 1, 1) == 2              # the group becomes parties 1 and 2
        # Both maps of the campaign record the split in their history.
        assert [r[0] for r in c.execute("SELECT op FROM fog_ops WHERE map_id=2")] == ["split", "split"]
        reveal(c, 1)                                    # the active party (1)
        parties.set_active(c, 1, 2)
        reveal(c, 2)
        assert rooms(engine, spec, fog_repo.list_for_map(c, 1)) == {0, 2}
        assert rooms(engine, spec, fog_repo.list_for_map(c, 1, 1)) == {0, 1}
        assert rooms(engine, spec, fog_repo.list_for_map(c, 1, None)) == {0, 1, 2}
        third = parties.split(c, 1, 1, "Scouts")        # knows what the active party (2) knows
        assert rooms(engine, spec, fog_repo.list_for_map(c, 1, third)) == {0, 2}
        with pytest.raises(ValueError):
            parties.split(c, 1, 1)                      # three at most
        parties.merge(c, 1, 2, 1, 1)                    # the active party joins party 1
        assert c.execute("SELECT active_party FROM campaigns WHERE id=1").fetchone()[0] == 1
        assert rooms(engine, spec, fog_repo.list_for_map(c, 1)) == {0, 1, 2}
        bar = parties.payload(c, 1, engine, engine.area_map(*spec), fog_repo.list_for_map(c, 1, None))
        assert [(p["party"], p["slot"], p["name"]) for p in bar["list"]] == [(1, 1, "Party 1"), (3, 3, "Scouts")]
        assert bar["list"][0]["location"] == [150, 50]   # party 2 came to party 1: party 1's location stays
        assert parties.split(c, 1, 1) == 4              # numbers are never reused; the free slot is reused
        assert c.execute("SELECT slot FROM campaign_parties WHERE party=4").fetchone()[0] == 2


def test_party_reset_keeps_doors_and_undo_stays_after_the_split(db):
    with db.connect() as c:
        c.execute("INSERT INTO walls(id,map_id,x1,y1,x2,y2,kind,blocks) VALUES(1,1,100,0,100,100,'unlocked_door',1)")
        reveal(c, 0)
        parties.split(c, 1, 1)
        c.execute("INSERT INTO door_runtime_states(wall_id,kind) VALUES(1,'locked_door')")
        fog_repo.add(c, 1, "hide_all", None, None, 1)               # the active party only
        assert c.execute("SELECT COUNT(*) FROM door_runtime_states").fetchone()[0] == 1
        assert fog_repo.undo(c, 1) and not fog_repo.undo(c, 1)      # never past the split
        fog_repo.add(c, 1, "hide_all", None, None, 1, None)         # everyone: doors reset too
        assert c.execute("SELECT COUNT(*) FROM door_runtime_states").fetchone()[0] == 0


def test_turning_labyrinth_off_freezes_each_party(engine, spec, db):
    with db.connect() as c:
        c.execute("UPDATE maps SET labyrinth_enabled=1,labyrinth_size=1 WHERE id=1")
        parties.split(c, 1, 1)
        reveal(c, 0, 1); reveal(c, 1, 1); reveal(c, 3, 2); reveal(c, 4, 2)
        labyrinth.update(c, engine, spec[0], spec[1], 1, False, 1, False, 1)
        assert rooms(engine, spec, fog_repo.list_for_map(c, 1, 1)) == {1}
        assert rooms(engine, spec, fog_repo.list_for_map(c, 1, 2)) == {4}


def test_backups_and_checkpoints_keep_the_parties(tmp_path, spec, db):
    from looking_glass.services.campaign_backup import export_campaign, restore_campaign
    from looking_glass.services import session_checkpoints as checkpoints
    maps = tmp_path / "maps"
    with db.connect() as c:
        reveal(c, 0)
        parties.split(c, 1, 1)
        parties.update(c, 1, 2, "Scouts", 4)
        reveal(c, 1)
        raw = export_campaign(c, 1, maps)
    with db.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        restore_campaign(c, 2, maps, raw, 10**8, [])
    with db.connect() as c:
        assert [tuple(r) for r in c.execute("SELECT party,slot,name,labyrinth_size,labyrinth_explored "
                                            "FROM campaign_parties WHERE campaign_id=2 ORDER BY slot")] == [
            (1, 1, "Party 1", None, None), (2, 2, "Scouts", 4, None)]
        assert tuple(c.execute("SELECT active_party,next_party FROM campaigns WHERE id=2").fetchone()) == (1, 3)
        new_map = c.execute("SELECT MIN(id) FROM maps WHERE campaign_id=2").fetchone()[0]
        assert [(r[0], r[1]) for r in c.execute("SELECT op,party FROM fog_ops WHERE map_id=? ORDER BY id", (new_map,))] == [
            ("reveal", None), ("split", 1), ("split", 2), ("reveal", 1)]

    def downgraded(schema, change=None):
        out = io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(raw)) as src, zipfile.ZipFile(out, "w") as dst:
            for name in src.namelist():
                body = src.read(name)
                if name == "campaign.json":
                    from backup_downgrade import strip_newer
                    data = json.loads(body)
                    if schema < 24:
                        strip_newer(data, schema); data["schema"] = schema
                    if change:
                        change(data)
                    body = json.dumps(data).encode()
                dst.writestr(name, body)
        return out.getvalue()

    with db.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        restore_campaign(c, 2, maps, downgraded(23), 10**8, [])     # older backups: one group, untagged steps
        assert c.execute("SELECT COUNT(*) FROM campaign_parties WHERE campaign_id=2").fetchone()[0] == 0
        c.execute("ROLLBACK")

    def bad_active(data):
        data["campaign"]["parties"]["active"] = 9
    with db.connect() as c, pytest.raises(ValueError):
        c.execute("BEGIN IMMEDIATE")
        restore_campaign(c, 2, maps, downgraded(24, bad_active), 10**8, [])

    config = dict(DEFAULTS["fog"])
    with db.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        saved = checkpoints.create(c, 1, "cp", "", maps, config, 1)
        parties.merge(c, 1, 2, 1, 1)
        c.execute("COMMIT")
    with db.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        view = checkpoints.preview(c, 1, saved, maps, config)
        checkpoints.restore(c, 1, saved, maps, config, 1, view["token"])
        c.execute("COMMIT")
        assert c.execute("SELECT COUNT(*) FROM campaign_parties WHERE campaign_id=1").fetchone()[0] == 2
        assert "merge" not in [r[0] for r in c.execute("SELECT op FROM fog_ops WHERE map_id=1")]


# ------------------------------------------------------------------ step 2: party views
def players(c):
    for uid, name in ((2, "alice"), (3, "bob"), (4, "carol")):
        c.execute("INSERT INTO users(id,username,password_hash,role) VALUES(?,?,'x','viewer')", (uid, name))
    for uid in (2, 3):
        c.execute("INSERT INTO campaign_viewers(campaign_id,user_id) VALUES(1,?)", (uid,))


def campaign(c):
    return c.execute("SELECT * FROM campaigns WHERE id=1").fetchone()


def test_each_party_has_its_own_map_and_the_shared_screen_follows_the_active_party(db):
    with db.connect() as c:
        players(c)
        c.execute("UPDATE campaigns SET active_map_id=1 WHERE id=1")
        parties.split(c, 1, 1)
        assert [r[0] for r in c.execute("SELECT map_id FROM campaign_parties ORDER BY party")] == [1, 1]
        c.execute("UPDATE campaigns SET active_map_id=2 WHERE id=1")       # Show this map / travel: party 1 goes
        assert [r[0] for r in c.execute("SELECT map_id FROM campaign_parties ORDER BY party")] == [2, 1]
        parties.set_active(c, 1, 2)                                         # the shared screen follows party 2
        assert campaign(c)["active_map_id"] == 1
        parties.set_members(c, 1, 1, [2])
        parties.set_members(c, 1, 2, [3])
        with pytest.raises(ValueError):
            parties.set_members(c, 1, 2, [4])                               # not a player of this campaign
        # Players see their party's map and fog; anyone else the shared screen.
        assert parties.screen(c, 2, campaign(c)) == (2, 1)
        assert parties.screen(c, 3, campaign(c)) == (1, 2)
        assert parties.screen(c, 1, campaign(c)) == (1, None)
        parties.set_shared_blank(c, 1, True)
        assert parties.screen(c, 1, campaign(c)) == (None, None) and parties.screen(c, 2, campaign(c)) == (2, 1)
        bar = parties.payload(c, 1, map_id=2)
        assert [(p["party"], p["map_id"], p["map_name"], p["members"]) for p in bar["list"]] == [
            (1, 2, "N", [2]), (2, 1, "M", [3])]
        assert bar["shared_blank"] and [(p["name"], p["party"]) for p in bar["players"]] == [("alice", 1), ("bob", 2)]
        # Party 2 (active) joins party 1: its players come along, the shared screen goes to party 1's map.
        parties.merge(c, 1, 2, 1, 1)
        assert tuple(campaign(c)[k] for k in ("active_party", "active_map_id", "shared_blank")) == (1, 2, 0)
        assert parties.screen(c, 3, campaign(c)) == (2, None)              # one party: everyone shares the screen
        assert [r[0] for r in c.execute("SELECT party FROM campaign_party_members ORDER BY user_id")] == [1, 1]
        with pytest.raises(ValueError):
            parties.set_shared_blank(c, 1, True)
        c.execute("DELETE FROM campaign_viewers WHERE user_id=3")           # leaving the campaign leaves the party
        assert c.execute("SELECT COUNT(*) FROM campaign_party_members").fetchone()[0] == 1
        c.execute("DELETE FROM maps WHERE id=2")
        assert c.execute("SELECT map_id FROM campaign_parties").fetchone()[0] is None


def test_backups_and_checkpoints_keep_party_maps_but_not_players(tmp_path, spec, db):
    from looking_glass.services.campaign_backup import export_campaign, restore_campaign
    from looking_glass.services import session_checkpoints as checkpoints
    maps = tmp_path / "maps"
    with db.connect() as c:
        players(c)
        c.execute("UPDATE campaigns SET active_map_id=1 WHERE id=1")
        parties.split(c, 1, 1)
        parties.set_active(c, 1, 2)
        c.execute("UPDATE campaigns SET active_map_id=2 WHERE id=1")       # party 2 travels to map 2
        parties.set_members(c, 1, 2, [2])
        parties.set_shared_blank(c, 1, True)
        raw = export_campaign(c, 1, maps)
    with db.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        restore_campaign(c, 2, maps, raw, 10**8, [])
        new = {r["name"]: r["id"] for r in c.execute("SELECT id,name FROM maps WHERE campaign_id=2")}
        assert [tuple(r) for r in c.execute("SELECT party,map_id FROM campaign_parties WHERE campaign_id=2 ORDER BY party")] == [
            (1, new["M"]), (2, new["N"])]
        row = c.execute("SELECT active_party,active_map_id,shared_blank FROM campaigns WHERE id=2").fetchone()
        assert tuple(row) == (2, new["N"], 1)
        assert c.execute("SELECT COUNT(*) FROM campaign_party_members WHERE campaign_id=2").fetchone()[0] == 0
    config = dict(DEFAULTS["fog"])
    with db.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        saved = checkpoints.create(c, 1, "cp", "", maps, config, 1)
        parties.set_active(c, 1, 1)
        c.execute("UPDATE campaigns SET active_map_id=2 WHERE id=1")       # party 1 follows to map 2
        c.execute("COMMIT")
    with db.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        view = checkpoints.preview(c, 1, saved, maps, config)
        checkpoints.restore(c, 1, saved, maps, config, 1, view["token"])
        c.execute("COMMIT")
        assert [tuple(r) for r in c.execute("SELECT party,map_id FROM campaign_parties WHERE campaign_id=1 ORDER BY party")] == [
            (1, 1), (2, 2)]
        assert c.execute("SELECT active_party FROM campaigns WHERE id=1").fetchone()[0] == 2
        assert c.execute("SELECT party FROM campaign_party_members WHERE user_id=2").fetchone()[0] == 2   # players stay


def test_showing_a_map_reads_its_saved_fog_with_parties(engine, spec, db):
    """Regression (3.6.2): saved fog with a join in it made "Show" fail."""
    from looking_glass.services import map_display
    from looking_glass.services.restore_options import checkpoint_operations, has_restorable_reveals
    with db.connect() as c:
        map_display.activate(c, 1, 1, "reset", 1)
        reveal(c, 0)
        parties.split(c, 1, 1)
        parties.merge(c, 1, 2, 1, 1)
        parties.split(c, 1, 1)
        map_display.checkpoint(c, 1)
        parties.set_active(c, 1, 3)
        c.execute("UPDATE campaigns SET active_map_id=2 WHERE id=1")      # party 3 goes elsewhere
        reveal(c, 1, 1)                                                  # party 1 still on map 1
        map_display.checkpoint(c, 1)
        saved = checkpoint_operations(c, 1, fog_repo.list_for_map(c, 1, 3))
        assert [(o.op, o.party, o.source) for o in saved][:4] == [
            ("reveal", None, None), ("split", 1, None), ("split", 2, None), ("merge", 1, 2)]
        assert rooms(engine, spec, saved) == {0}                          # what party 3 would see
        assert has_restorable_reveals(engine, *spec, saved)
    # Partyless split and merge steps (never written, but tolerated) do not break a replay.
    assert rooms(engine, spec, [FogOp("reveal", 50, 50), FogOp("split"), FogOp("merge")]) == {0}


# ------------------------------------------------------------------ step 3: scribes
def dimmed(engine, spec, ops):
    spec_, segs = spec
    area = engine.area_map(spec_, segs)
    room = {engine.label_at(area, i * 100 + 50, 50): i for i in range(ROOMS)}
    return {room[label] for label in engine.labyrinth_state(area, ops, ops.labyrinth).previously_seen}


def test_a_party_remembers_what_its_scribes_noted_and_notes_travel_with_them(engine, spec, db):
    with db.connect() as c:
        players(c)
        c.execute("UPDATE maps SET labyrinth_enabled=1,labyrinth_size=1 WHERE id=1")
        c.execute("UPDATE campaigns SET active_map_id=1 WHERE id=1")
        reveal(c, 0)                                                     # the whole group sees room 0
        parties.split(c, 1, 1)
        parties.set_members(c, 1, 1, [2], [2], 1)                        # alice keeps notes for party 1
        parties.set_members(c, 1, 2, [3], [], 1)                         # bob is in party 2, no scribe
        reveal(c, 1, 1); reveal(c, 2, 1)
        reveal(c, 3, 2); reveal(c, 4, 2)
        view = lambda party: fog_repo.list_for_map(c, 1, party)
        assert dimmed(engine, spec, view(1)) == {0, 1}                   # her notes, before the split too
        assert dimmed(engine, spec, view(2)) == set()                    # no scribe: no dimmed areas
        assert dimmed(engine, spec, view(None)) == {0, 1, 3}             # the DM sees everything seen
        # Alice moves to party 2: her notes go with her, party 1 forgets.
        parties.set_members(c, 1, 2, [2, 3], [2], 1)
        assert [(o.party, o.source, o.scribe) for o in view(2) if o.op == "scribe"] == [(1, None, 2), (2, 1, 2)]
        assert dimmed(engine, spec, view(1)) == set()
        assert dimmed(engine, spec, view(2)) == {0, 1, 2, 3}             # her notes and what party 2 saw
        # Bob becomes a scribe: he knows everything his party saw, not alice's notes from party 1.
        parties.set_members(c, 1, 2, [2, 3], [3], 1)
        assert dimmed(engine, spec, view(2)) == {0, 3}
        # A scribe's notes cover every map, including maps added later.
        c.execute("INSERT INTO maps(id,campaign_id,name,image_file,width,height,labyrinth_enabled,labyrinth_size) "
                  "VALUES(3,1,'O','1/a.png',?,?,1,1)", (W, H))
        fog_repo.add(c, 3, "reveal", 50, 50, 1, 2); fog_repo.add(c, 3, "reveal", 150, 50, 1, 2)
        assert dimmed(engine, spec, fog_repo.list_for_map(c, 3, 2)) == {0}
        # Reset for party 2 starts its scribe's notes over.
        fog_repo.add(c, 1, "hide_all", None, None, 1, 2)
        reveal(c, 4, 2)
        assert dimmed(engine, spec, view(2)) == set()
        # Joining moves scribes along: party 2 joins party 1, which then knows everything both saw.
        reveal(c, 3, 2)
        parties.merge(c, 1, 2, 1, 1)
        assert parties.scribes_now(c, 1) == {3: 1}
        assert dimmed(engine, spec, view(1)) == {0, 1, 3, 4}            # party 1 stays in room 2
        # Only party members can be scribes.
        with pytest.raises(ValueError):
            parties.set_members(c, 1, 1, [2], [3], 1)


def test_checkpoints_keep_scribe_steps_and_learn_the_current_scribes(engine, spec, tmp_path, db):
    from looking_glass.services import session_checkpoints as checkpoints
    maps, config = tmp_path / "maps", dict(DEFAULTS["fog"])
    with db.connect() as c:
        players(c)
        c.execute("UPDATE maps SET labyrinth_enabled=1,labyrinth_size=1 WHERE id=1")
        c.execute("UPDATE campaigns SET active_map_id=1 WHERE id=1")
        parties.split(c, 1, 1)
        parties.set_members(c, 1, 1, [2], [2], 1)
        reveal(c, 0, 1); reveal(c, 1, 1)
        c.execute("BEGIN IMMEDIATE") if not c.in_transaction else None
        saved = checkpoints.create(c, 1, "cp", "", maps, config, 1)
        parties.set_members(c, 1, 2, [2], [2], 1)                       # alice moves to party 2 afterwards
        c.execute("COMMIT")
    with db.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        view = checkpoints.preview(c, 1, saved, maps, config)
        checkpoints.restore(c, 1, saved, maps, config, 1, view["token"])
        c.execute("COMMIT")
        assert parties.scribes_now(c, 1) == {2: 2}                       # players keep their roles
        steps = [(o.party, o.source, o.scribe) for o in fog_repo.list_for_map(c, 1) if o.op == "scribe"]
        assert steps == [(1, None, 2), (2, 1, 2)]                       # the restored history learns the move
        assert dimmed(engine, spec, fog_repo.list_for_map(c, 1, 2)) == {0, 1}  # her notes from party 1
        # Backups leave scribe steps (players) out, also from the last-shown fog.
        from looking_glass.services.campaign_backup import campaign_payload
        data = campaign_payload(c, 1)
        assert all(r["op"] != "scribe" for r in data["tables"]["fog_ops"])
        assert all('"scribe", "x"' not in r["operations"] and '"op": "scribe"' not in r["operations"]
                   for r in data["tables"]["map_fog_snapshots"])


def test_dm_map_tints_each_partys_history_in_its_colour(engine, spec):
    """Reported 2026-12-21: parties' routes on the DM map in their own colours (I18)."""
    import io as _io
    ops = [FogOp("reveal", 50, 50), FogOp("split", party=1), FogOp("split", party=2),
           FogOp("reveal", 150, 50, 1), FogOp("reveal", 250, 50, 1),
           FogOp("reveal", 350, 50, 2), FogOp("reveal", 450, 50, 2)]
    fog_ops = FogOps(ops, 1, view=None)
    assert engine.party_history(*spec, fog_ops) == {
        1: {engine.label_at(engine.area_map(*spec), x, 50) for x in (50, 150)},
        2: {engine.label_at(engine.area_map(*spec), x, 50) for x in (50, 350)}}
    png = engine.labyrinth_png(*spec, fog_ops, {1: "#f5a524", 2: "#22c3e6"})
    image = Image.open(_io.BytesIO(png)).convert("RGBA")
    at = lambda x, y: image.getpixel((x * image.width // W, y * image.height // H))
    assert at(150, 50)[:3] == (0xf5, 0xa5, 0x24) and at(350, 50)[:3] == (0x22, 0xc3, 0xe6)
    assert at(250, 50)[3] == 0 and at(450, 50)[3] == 0                  # visible now: not tinted
    stripes = {image.getpixel((x, y))[:3] for x in range(0, image.width // ROOMS - 2) for y in range(2, image.height - 2)}
    assert {(0xf5, 0xa5, 0x24), (0x22, 0xc3, 0xe6)} <= stripes            # room 0: seen by both
    plain = Image.open(_io.BytesIO(engine.labyrinth_png(*spec, fog_ops))).convert("RGBA")
    assert plain.getpixel((150 * plain.width // W, 50 * plain.height // H)) == FogEngine.LABYRINTH_SEEN_RGBA


def test_a_scribes_party_screen_shows_the_noted_areas_dimmed(engine, spec, db):
    """Rendering check: only a party with a scribe gets dimmed areas on its screen."""
    import dataclasses
    import io as _io
    with db.connect() as c:
        players(c)
        c.execute("UPDATE maps SET labyrinth_enabled=1,labyrinth_size=1,labyrinth_explored=1 WHERE id=1")
        parties.split(c, 1, 1)
        parties.set_members(c, 1, 2, [2], [2], 1)
        reveal(c, 0, 2); reveal(c, 1, 2); reveal(c, 3, 1); reveal(c, 4, 1)
        with_scribe, without = fog_repo.list_for_map(c, 1, 2), fog_repo.list_for_map(c, 1, 1)
    spec_ = dataclasses.replace(spec[0], labyrinth_explored=True)
    def pixel(ops, x):
        image = Image.open(_io.BytesIO(engine.viewer_bytes(spec_, spec[1], ops))).convert("RGB")
        return image.getpixel((x * image.width // W, 50 * image.height // H))
    fog = pixel(without, 50)                                             # never seen by party 1
    assert pixel(with_scribe, 50) != fog                                 # party 2: room 0 dimmed
    assert pixel(without, 350) == fog                                    # party 1 has no scribe
    # The scribe decides, not the map's "Players see areas seen before, dimmed" (off here).
    spec_ = dataclasses.replace(spec[0], labyrinth_explored=False)
    assert pixel(with_scribe, 50) != fog and pixel(without, 350) == fog
    assert engine.dimmed(spec_, with_scribe) and not engine.dimmed(spec_, without)
    assert not engine.dimmed(spec_, with_scribe.with_view(None))         # not a party's screen: the map's setting


def test_walls_between_dimmed_areas_are_not_cut_out(engine, spec):
    """Reported 2026-12-21: dimmed areas showed fog lines where their walls are."""
    import dataclasses
    import io as _io
    spec_ = dataclasses.replace(spec[0], labyrinth_explored=True)
    ops = FogOps([FogOp("reveal", x, 50) for x in (50, 150, 250)], 1)      # room 2 uncovered, 0 and 1 dimmed
    image = Image.open(_io.BytesIO(engine.viewer_bytes(spec_, spec[1], ops))).convert("RGB")
    at = lambda x: image.getpixel((min(image.width - 1, x * image.width // W), 50 * image.height // H))
    fog = at(450)                                                        # never seen
    assert at(50) != fog and at(100) == at(50)                           # the wall between two dimmed rooms
    assert at(200) != fog                                                # between dimmed and uncovered
    assert at(300) == fog                                                # next to a never-seen room: fog side
