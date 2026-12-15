"""Bug 35: backups move between databases with and without the pre-migration-7 maps columns."""
import io
import json
import zipfile

import pytest
from PIL import Image

from looking_glass.db import Database
from looking_glass.services.campaign_backup import export_campaign, inspect_campaign, restore_campaign

LEGACY = ("ALTER TABLE maps ADD COLUMN viewer_center_enabled INTEGER NOT NULL DEFAULT 1;"
          "ALTER TABLE maps ADD COLUMN viewer_fit_enabled INTEGER NOT NULL DEFAULT 1;"
          "ALTER TABLE maps ADD COLUMN disabled_wall_types TEXT;")


def make(tmp_path, name, legacy):
    db = Database(tmp_path / f"{name}.db")
    db.migrate()
    maps = tmp_path / f"{name}-maps"
    (maps / "1").mkdir(parents=True)
    Image.new("RGB", (20, 30)).save(maps / "1/a.png")
    with db.connect() as c:
        if legacy:
            c.executescript(LEGACY)
        c.execute("INSERT INTO users(id,username,password_hash,role) VALUES(1,'dm','x','admin')")
        c.execute("INSERT INTO campaigns(id,name,owner_id) VALUES(1,'Adventure',1)")
        c.execute("INSERT INTO maps(id,campaign_id,name,image_file,width,height) VALUES(1,1,'Map','1/a.png',20,30)")
        c.execute("INSERT INTO walls(id,map_id,x1,y1,x2,y2,kind) VALUES(1,1,0,0,20,0,'door')")
    return db, maps


def restore(db, maps, raw):
    with db.connect() as c:
        assert inspect_campaign(c, 1, raw, 10**7)["maps"][0]["name"] == "Map"
    with db.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        restore_campaign(c, 1, maps, raw, 10**7, [])


def test_fresh_backup_restores_into_a_legacy_database(tmp_path):
    fresh, fresh_maps = make(tmp_path, "fresh", False)
    with fresh.connect() as c:
        c.execute("INSERT INTO map_wall_type_settings VALUES(1,'[\"door\"]')")
        raw = export_campaign(c, 1, fresh_maps)
    old, old_maps = make(tmp_path, "old", True)
    restore(old, old_maps, raw)
    with old.connect() as c:
        row = c.execute("SELECT id,disabled_wall_types,viewer_center_enabled,viewer_fit_enabled FROM maps").fetchone()
        assert tuple(row[1:]) == ('["door"]', 1, 1)
        assert c.execute("SELECT disabled_types FROM map_wall_type_settings WHERE map_id=?", (row[0],)).fetchone()[0] == '["door"]'


@pytest.mark.parametrize("saved", [False, True])
def test_legacy_backup_leaves_old_columns_out_and_keeps_the_wall_type_setting(tmp_path, saved):
    old, old_maps = make(tmp_path, "old", True)
    with old.connect() as c:
        c.execute("UPDATE maps SET disabled_wall_types='[\"secret\",\"door\"]'")
        if saved:
            c.execute("INSERT INTO map_wall_type_settings VALUES(1,'[\"window\"]')")
        raw = export_campaign(c, 1, old_maps)
    data = json.loads(zipfile.ZipFile(io.BytesIO(raw)).read("campaign.json"))
    assert not {"disabled_wall_types", "viewer_center_enabled", "viewer_fit_enabled"} & set(data["tables"]["maps"][0])
    fresh, fresh_maps = make(tmp_path, "fresh", False)
    restore(fresh, fresh_maps, raw)
    with fresh.connect() as c:
        assert c.execute("SELECT disabled_types FROM map_wall_type_settings").fetchone()[0] == \
            ('["window"]' if saved else '["door", "secret"]')


def test_backup_from_an_older_version_with_legacy_columns_restores_into_a_fresh_database(tmp_path):
    fresh, fresh_maps = make(tmp_path, "fresh", False)
    with fresh.connect() as c:
        raw = export_campaign(c, 1, fresh_maps)
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(raw)) as src, zipfile.ZipFile(out, "w") as dst:
        for name in src.namelist():
            body = src.read(name)
            if name == "campaign.json":
                data = json.loads(body)
                data["tables"]["maps"][0].update(disabled_wall_types='["portal"]', viewer_center_enabled=0, viewer_fit_enabled=1)
                body = json.dumps(data).encode()
            dst.writestr(name, body)
    restore(fresh, fresh_maps, out.getvalue())
    with fresh.connect() as c:
        assert c.execute("SELECT disabled_types FROM map_wall_type_settings").fetchone()[0] == '["portal"]'


def test_invalid_legacy_setting_is_refused(tmp_path):
    old, old_maps = make(tmp_path, "old", True)
    with old.connect() as c:
        c.execute("UPDATE maps SET disabled_wall_types='[\"lava\"]'")
        with pytest.raises(ValueError, match="legacy wall-type"):
            export_campaign(c, 1, old_maps)
