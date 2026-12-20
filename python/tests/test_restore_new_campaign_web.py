"""Restore a campaign backup into a brand-new campaign from the campaigns page."""
import io
import zipfile
from urllib.parse import parse_qs, urlsplit

import pytest
pytest.importorskip("fastapi")

from test_web import env, csrf_of  # noqa: F401 - fixture
from test_fog_response_web import prepare


def restore(client, raw, name=None, token=True):
    data = {"csrf_token": csrf_of(client)} if token else {}
    if name is not None:
        data["name"] = name
    return client.post("/campaigns/restore", data=data, follow_redirects=False,
                       files={"backup": ("backup.zip", raw, "application/zip")})


def campaigns(ctx):
    with ctx.db.connect() as conn:
        return {r["id"]: dict(r) for r in conn.execute("SELECT id,name,owner_id,active_map_id FROM campaigns")}


def test_restore_as_new_campaign(env):
    ctx, dm, alice, cid, mid = prepare(env)
    with ctx.db.connect() as conn:
        source_name = conn.execute("SELECT name FROM campaigns WHERE id=?", (cid,)).fetchone()[0]
        source_maps = conn.execute("SELECT COUNT(*) FROM maps WHERE campaign_id=?", (cid,)).fetchone()[0]
    raw = dm.post(f"/campaigns/{cid}/backup", data={"csrf_token": csrf_of(dm)}).content
    page = dm.get("/").text
    assert 'action="/campaigns/restore"' in page and "Restore as new campaign" in page
    before = campaigns(ctx)
    response = restore(dm, raw)
    assert response.status_code == 303
    new_id = int(urlsplit(response.headers["location"]).path.split("/")[2])
    assert new_id not in before and set(campaigns(ctx)) == set(before) | {new_id}
    new = campaigns(ctx)[new_id]
    # Same name as an existing campaign: marked as restored; the user owns it.
    assert new["name"] == f"{source_name} (restored)" and new["owner_id"] == before[cid]["owner_id"]
    assert "restored as the new campaign" in parse_qs(urlsplit(response.headers["location"]).query)["ok"][0]
    with ctx.db.connect() as conn:
        assert conn.execute("SELECT COUNT(*) FROM maps WHERE campaign_id=?", (new_id,)).fetchone()[0] == source_maps
        assert conn.execute("SELECT COUNT(*) FROM campaign_viewers WHERE campaign_id=?", (new_id,)).fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM maps WHERE campaign_id=?", (cid,)).fetchone()[0] == source_maps
    assert campaigns(ctx)[cid] == before[cid]                              # the source is untouched
    named = restore(dm, raw, name="  The   Amazing Maze ")
    assert campaigns(ctx)[int(urlsplit(named.headers["location"]).path.split("/")[2])]["name"] == "The Amazing Maze"


def test_restore_as_new_campaign_refusals(env):
    ctx, dm, alice, cid, mid = prepare(env)
    raw = dm.post(f"/campaigns/{cid}/backup", data={"csrf_token": csrf_of(dm)}).content
    before = campaigns(ctx)
    assert restore(dm, raw, token=False).status_code == 403                  # CSRF
    assert restore(alice, raw).status_code in (403, 404)                     # players cannot create campaigns
    broken = restore(dm, b"not a zip")
    assert broken.status_code == 303 and urlsplit(broken.headers["location"]).path == "/"
    assert "No campaign was created" in parse_qs(urlsplit(broken.headers["location"]).query)["err"][0]
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(raw)) as src, zipfile.ZipFile(out, "w") as dst:
        for item in src.namelist():
            if not item.startswith("images/"):
                dst.writestr(item, src.read(item))                          # map image missing
    assert "No campaign was created" in restore(dm, out.getvalue()).headers["location"].replace("+", " ")
    assert campaigns(ctx) == before
