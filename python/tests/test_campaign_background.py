"""I7: campaign background for the blank player screen (services, no HTTP)."""
import io
import json
import zipfile

import pytest
from PIL import Image

from looking_glass.db import Database
from looking_glass.services import campaign_background as bg
from looking_glass.services import images
from looking_glass.services.campaign_backup import export_campaign, inspect_campaign, restore_campaign
from looking_glass.services.campaign_readiness import check_campaign
from looking_glass.services.duplication import duplicate
from looking_glass.services.fog import FogEngine


def png(size=(64, 36), colour=(10, 120, 200)):
    out = io.BytesIO()
    Image.new("RGB", size, colour).save(out, "PNG")
    return out.getvalue()


@pytest.fixture
def env(settings):
    settings.maps_dir.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (20, 30)).save(settings.maps_dir / "map.png")
    db = Database(settings.data_dir / "background.db")
    db.migrate()
    with db.connect() as c:
        c.execute("INSERT INTO users(id,username,password_hash,role) VALUES(1,'dm','x','admin')")
        c.execute("INSERT INTO campaigns(id,name,owner_id) VALUES(1,'Adventure',1),(2,'Other',1)")
        c.execute("INSERT INTO maps(id,campaign_id,name,image_file,width,height) VALUES(1,1,'Map','map.png',20,30)")
    fog = FogEngine(settings.section("fog"), settings.section("viewer"), settings.cache_dir)
    return db, settings.maps_dir, fog


def set_bg(db, maps, cid=1, raw=None):
    stored = images.store_map_image(raw or png(), maps, cid)
    with db.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        bg.set_background(c, cid, stored)
    return stored


def campaign(db, cid=1):
    with db.connect() as c:
        return c.execute("SELECT * FROM campaigns WHERE id=?", (cid,)).fetchone()


def retired(db):
    with db.connect() as c:
        if c.execute("SELECT 1 FROM sqlite_master WHERE name='image_retirements'").fetchone() is None:
            return set()
        return {r[0] for r in c.execute("SELECT image_file FROM image_retirements")}


def test_versions_urls_set_replace_and_clear(env):
    db, maps, _ = env
    assert bg.blank_version(campaign(db)) == "blank" and bg.background_url(campaign(db)) is None
    first = set_bg(db, maps)
    row = campaign(db)
    assert (row["background_file"], row["background_width"], row["background_height"]) == (first.relative_path, 64, 36)
    assert bg.blank_version(row) == "blank:1"
    assert bg.background_url(row) == "/api/c/1/background?v=blank:1"
    second = set_bg(db, maps, raw=png((80, 20)))
    assert bg.blank_version(campaign(db)) == "blank:2" and retired(db) == {first.relative_path}
    with db.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        assert bg.clear_background(c, 1) is True
    with db.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        assert bg.clear_background(c, 1) is False
    row = campaign(db)
    assert row["background_file"] is None and bg.blank_version(row) == "blank"
    assert retired(db) == {first.relative_path, second.relative_path}
    assert (maps / second.relative_path).exists()  # retired, collected offline only


def test_player_copy_is_scaled_encoded_and_cached(env, settings):
    db, maps, fog = env
    stored = set_bg(db, maps, raw=png((6000, 3000)))
    source = bg.source_path(maps, stored.relative_path)
    data = fog.background_bytes(1, "blank:1", source)
    with Image.open(io.BytesIO(data)) as image:
        assert max(image.size) == fog.viewer_max_dim and image.format == {"jpg": "JPEG", "png": "PNG"}.get(fog.viewer_ext, "WEBP")
    assert len(list(settings.cache_dir.glob("background_1_*"))) == 1
    assert fog.background_bytes(1, "blank:1", source) == data
    fog.background_bytes(1, "blank:2", source)
    assert [p.name for p in settings.cache_dir.glob("background_1_*")] == [f"background_1_blank2.{fog.viewer_ext}"]
    with pytest.raises(ValueError):
        bg.source_path(maps, "../outside.png")


def test_backup_round_trip_and_restore_without_background(env):
    db, maps, _ = env
    set_bg(db, maps, raw=png((50, 40), (200, 10, 10)))
    with db.connect() as c:
        raw = export_campaign(c, 1, maps)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        assert "background.png" in z.namelist()
        assert json.loads(z.read("campaign.json"))["campaign"]["background"] is True
    # Restore into campaign 2, which has no background.
    created = []
    with db.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        restore_campaign(c, 2, maps, raw, 10**8, created)
    row = campaign(db, 2)
    assert row["background_file"] in created and (row["background_width"], row["background_height"]) == (50, 40)
    assert bg.blank_version(row) == "blank:1"
    with Image.open(maps / row["background_file"]) as image:
        assert image.getpixel((0, 0)) == (200, 10, 10)
    # A backup without a background clears the target's background.
    with db.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        bg.clear_background(c, 1)
    with db.connect() as c:
        plain = export_campaign(c, 1, maps)
    with db.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        restore_campaign(c, 2, maps, plain, 10**8, [])
    row = campaign(db, 2)
    assert row["background_file"] is None and bg.blank_version(row) == "blank"


def rewrite(raw, change, drop=()):
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(raw)) as src, zipfile.ZipFile(out, "w") as dst:
        for name in src.namelist():
            if name in drop:
                continue
            body = src.read(name)
            if name == "campaign.json":
                data = json.loads(body); change(data); body = json.dumps(data).encode()
            dst.writestr(name, body)
    return out.getvalue()


@pytest.mark.parametrize("case", ["missing_entry", "unexpected_entry", "bad_flag", "legacy_with_background", "corrupt_image"])
def test_invalid_background_backups_are_rejected_without_changes(env, case):
    db, maps, _ = env
    set_bg(db, maps)
    with db.connect() as c:
        with_bg = export_campaign(c, 1, maps)
    if case == "missing_entry":
        raw = rewrite(with_bg, lambda d: None, drop={"background.png"})
    elif case == "unexpected_entry":
        raw = rewrite(with_bg, lambda d: d["campaign"].update(background=False))
    elif case == "bad_flag":
        raw = rewrite(with_bg, lambda d: d["campaign"].update(background="yes"))
    elif case == "legacy_with_background":
        raw = rewrite(with_bg, lambda d: (d.update(schema=18), older(d)))
    else:
        out = io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(with_bg)) as src, zipfile.ZipFile(out, "w") as dst:
            for name in src.namelist():
                dst.writestr(name, b"not an image" if name == "background.png" else src.read(name))
        raw = out.getvalue()
    before = dict(campaign(db, 2))
    with pytest.raises(ValueError):
        with db.connect() as c:
            c.execute("BEGIN IMMEDIATE")
            restore_campaign(c, 2, maps, raw, 10**8, [])
    assert dict(campaign(db, 2)) == before


def test_legacy_schema_18_backup_restores_and_clears_background(env):
    db, maps, _ = env
    with db.connect() as c:
        raw = rewrite(export_campaign(c, 1, maps), lambda d: (d.update(schema=18), d["campaign"].pop("background"), older(d)))
    set_bg(db, maps, cid=2)
    with db.connect() as c:
        assert inspect_campaign(c, 2, raw, 10**8)["schema"] == 18
    with db.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        restore_campaign(c, 2, maps, raw, 10**8, [])
    assert campaign(db, 2)["background_file"] is None


def test_campaign_copy_has_its_own_background_and_map_copy_none(env):
    db, maps, _ = env
    stored = set_bg(db, maps)
    created = []
    with db.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        target, _ = duplicate(c, 1, maps, created, "Copy", 1)
    row = campaign(db, target)
    assert row["background_file"] in created and row["background_file"] != stored.relative_path
    assert bg.blank_version(row) == "blank:1"
    assert (maps / row["background_file"]).read_bytes() == (maps / stored.relative_path).read_bytes()
    with db.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        duplicate(c, 1, maps, [], "Map copy", 1, 1)
    assert campaign(db)["background_file"] == stored.relative_path


def test_readiness_reports_a_missing_background(env):
    db, maps, fog = env
    stored = set_bg(db, maps)

    def run():
        with db.connect() as c:
            c.execute("PRAGMA query_only=ON"); c.execute("BEGIN")
            return check_campaign(c, campaign(db), maps, fog, 10**8)
    assert "background_unreadable" not in {f["code"] for f in run()["findings"]}
    (maps / stored.relative_path).unlink()
    report = run()
    finding = [f for f in report["findings"] if f["code"] == "background_unreadable"]
    assert finding and finding[0]["severity"] == "error" and finding[0]["url"] == "/campaigns/1#campaign-background"
    assert not report["size_complete"]


def older(data):
    """Remove what later schemas added (labyrinth mode, schema 23) from a downgraded backup."""
    for row in data["tables"]["maps"]:
        for key in ("labyrinth_enabled", "labyrinth_size", "labyrinth_explored"):
            row.pop(key, None)
    for row in data["tables"].get("double_reveal_rooms", []):
        row.pop("labyrinth_revert", None)
