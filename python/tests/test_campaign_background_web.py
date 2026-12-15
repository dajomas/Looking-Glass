"""I7 over HTTP: upload/remove on the admin port, the blank player screen on the viewer port."""
import io
import zipfile

import pytest

pytest.importorskip("fastapi")
from PIL import Image

from test_web import env, csrf_of, login  # noqa: F401 - fixture
from test_fog_response_web import prepare


def png(size=(64, 36), colour=(10, 120, 200), kind="PNG"):
    out = io.BytesIO()
    Image.new("RGB", size, colour).save(out, kind)
    return out.getvalue()


@pytest.fixture
def flow(env, monkeypatch):
    ctx, dm, alice, cid, mid = prepare(env)
    published = []

    async def publish(campaign_id, event):
        published.append((campaign_id, event))
    monkeypatch.setattr(ctx.hub, "publish", publish)
    return ctx, dm, alice, cid, mid, published


def upload(dm, cid, body=None, name="bg.png", token=True):
    data = {"csrf_token": csrf_of(dm)} if token else {}
    return dm.post(f"/campaigns/{cid}/background", data=data,
                   files={"image": (name, body if body is not None else png(), "image/png")}, follow_redirects=False)


def blank(dm, cid):
    response = dm.post(f"/api/campaigns/{cid}/active", json={"map_id": None}, headers={"X-CSRF-Token": csrf_of(dm)})
    assert response.status_code == 200, response.text


def row(ctx, cid):
    with ctx.db.connect() as conn:
        return dict(conn.execute("SELECT * FROM campaigns WHERE id=?", (cid,)).fetchone())


def test_upload_shows_on_the_blank_player_screen(flow):
    ctx, dm, alice, cid, mid, published = flow
    state = alice.get(f"/api/c/{cid}/state").json()
    assert state["map"] is not None and "blank" not in state      # a shown map is unaffected
    response = upload(dm, cid, png((3000, 1500), kind="JPEG"), "bg.jpg")
    assert response.status_code == 303 and "ok=Background" in response.headers["location"]
    assert response.headers["location"].endswith("#campaign-background")
    assert (cid, {"type": "refresh", "reason": "background"}) in published
    saved = row(ctx, cid)
    assert (saved["background_width"], saved["background_height"], saved["background_version"]) == (3000, 1500, 1)
    assert (ctx.settings.maps_dir / saved["background_file"]).exists()
    page = dm.get(f"/campaigns/{cid}")
    assert 'id="campaign-background"' in page.text and "Remove background" in page.text
    preview = dm.get(f"/campaigns/{cid}/background")
    assert preview.status_code == 200 and preview.headers["cache-control"] == "no-store"
    blank(dm, cid)
    state = alice.get(f"/api/c/{cid}/state").json()
    assert state["map"] is None
    assert state["blank"] == {"version": "blank:1", "background_url": f"/api/c/{cid}/background?v=blank:1"}
    image = alice.get(state["blank"]["background_url"])
    assert image.status_code == 200 and image.headers["content-type"] == ctx.fog.viewer_media_type
    assert image.headers["cache-control"] == "no-store"
    with Image.open(io.BytesIO(image.content)) as picture:
        assert max(picture.size) == min(3000, ctx.fog.viewer_max_dim)
    assert image.content == preview.content
    assert alice.get(f"/api/c/{cid}/background?v=blank:0").status_code == 400
    status = dm.get(f"/api/campaigns/{cid}/viewer-status").json()
    assert status["blank"] is True


def test_replace_and_remove(flow):
    ctx, dm, alice, cid, mid, published = flow
    upload(dm, cid)
    first = row(ctx, cid)["background_file"]
    upload(dm, cid, png((40, 40), (255, 0, 0)))
    assert row(ctx, cid)["background_version"] == 2
    blank(dm, cid)
    assert alice.get(f"/api/c/{cid}/state").json()["blank"]["version"] == "blank:2"
    with ctx.db.connect() as conn:
        assert first in {r[0] for r in conn.execute("SELECT image_file FROM image_retirements")}
    published.clear()
    removed = dm.post(f"/campaigns/{cid}/background/delete", data={"csrf_token": csrf_of(dm)}, follow_redirects=False)
    assert removed.status_code == 303 and "Background+image+removed" in removed.headers["location"]
    assert published == [(cid, {"type": "refresh", "reason": "background"})]
    state = alice.get(f"/api/c/{cid}/state").json()
    assert state["blank"] == {"version": "blank", "background_url": None}
    assert alice.get(f"/api/c/{cid}/background").status_code == 404
    assert dm.get(f"/campaigns/{cid}/background").status_code == 404
    again = dm.post(f"/campaigns/{cid}/background/delete", data={"csrf_token": csrf_of(dm)}, follow_redirects=False)
    assert "No+background" in again.headers["location"]


def test_access_rules_and_invalid_uploads(flow, env):
    ctx, dm, alice, cid, mid, published = flow
    assert upload(dm, cid, token=False).status_code == 403
    other = login(env[1], "dm2", "dmpass123")
    assert upload(other, cid).status_code == 403
    assert other.get(f"/campaigns/{cid}/background").status_code == 403
    bad = upload(dm, cid, b"not an image", "bad.png")
    assert bad.status_code == 303 and "err=" in bad.headers["location"]
    assert row(ctx, cid)["background_file"] is None and published == []
    upload(dm, cid)
    bob = login(env[2], "bob", "bobpass12")      # viewer, not assigned
    assert bob.get(f"/api/c/{cid}/background").status_code == 404
    assert alice.get(f"/campaigns/{cid}/background").status_code == 404    # no admin routes on the viewer port


def test_backup_deletion_and_copy(flow):
    ctx, dm, alice, cid, mid, published = flow
    upload(dm, cid)
    backup = dm.post(f"/campaigns/{cid}/backup", data={"csrf_token": csrf_of(dm)})
    assert backup.status_code == 200
    with zipfile.ZipFile(io.BytesIO(backup.content)) as archive:
        assert "background.png" in archive.namelist()
    copy = dm.post(f"/campaigns/{cid}/duplicate", data={"csrf_token": csrf_of(dm), "name": "Copy"}, follow_redirects=False)
    target = int(copy.headers["location"].split("/")[2].split("?")[0])
    assert row(ctx, target)["background_file"] not in (None, row(ctx, cid)["background_file"])
    path = row(ctx, cid)["background_file"]
    name = row(ctx, cid)["name"]
    deleted = dm.post(f"/campaigns/{cid}/delete", data={"csrf_token": csrf_of(dm), "confirm": name}, follow_redirects=False)
    assert deleted.status_code == 303
    with ctx.db.connect() as conn:
        assert path in {r[0] for r in conn.execute("SELECT image_file FROM image_retirements")}
    assert (ctx.settings.maps_dir / path).exists()   # removed by offline collection only
