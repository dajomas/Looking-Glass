"""Bug 4 HTTP regressions; require the normal application dependencies."""
import io
import pytest
pytest.importorskip("fastapi")
from PIL import Image
from conftest import png_bytes
from test_web import env, login
from looking_glass.services import images
from looking_glass.repositories import maps as maps_repo


def prepare(env):
    ctx, admin, viewer = env
    with ctx.db.connect() as conn:
        cid = conn.execute("INSERT INTO campaigns(name,owner_id) VALUES('Race test',2)").lastrowid
        stored = images.store_map_image(png_bytes(),ctx.settings.maps_dir,cid)
        mid = maps_repo.create(conn,cid,"Map",stored.relative_path,stored.width,stored.height,True)
        conn.execute("INSERT INTO fog_ops(map_id,op) VALUES(?,'reveal_all')",(mid,))
        conn.execute("UPDATE campaigns SET active_map_id=? WHERE id=?",(mid,cid))
        conn.execute("INSERT INTO campaign_viewers(campaign_id,user_id) VALUES(?,4)",(cid,))
    return ctx, login(admin,"dm","dmpass123"), login(viewer,"alice","alicepass"), cid, mid


@pytest.mark.parametrize("endpoint",["viewer","preview"])
def test_response_survives_composite_cleanup(env, monkeypatch, endpoint):
    ctx, dm, alice, cid, mid = prepare(env)
    capture = ctx.fog.viewer_bytes
    def prune(*args):
        body = capture(*args)
        ctx.fog.invalidate(mid)
        return body
    monkeypatch.setattr(ctx.fog,"viewer_bytes",prune)
    response = alice.get(f"/api/c/{cid}/image") if endpoint == "viewer" else dm.get(f"/api/maps/{mid}/viewer-preview")
    assert response.status_code == 200, response.text
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["content-type"] == ctx.fog.viewer_media_type
    assert int(response.headers["content-length"]) == len(response.content)
    with Image.open(io.BytesIO(response.content)) as image:
        assert image.size == (400,200)
    assert not list(ctx.fog.cache_dir.glob(f"viewer_{mid}_*"))


def test_stale_version_rejected_before_capture(env, monkeypatch):
    ctx, dm, alice, cid, mid = prepare(env)
    def forbidden(*args):
        raise AssertionError("stale request rendered")
    monkeypatch.setattr(ctx.fog,"viewer_bytes",forbidden)
    assert alice.get(f"/api/c/{cid}/image?v=stale").status_code == 400


@pytest.mark.parametrize("change,status",[("walls",400),("blank",400),("revoke",404),("fog",200)])
def test_post_render_checks_remain(env, monkeypatch, change, status):
    """Another scene during rendering is refused; only newer fog is fine (I22: the eraser
    changes the fog faster than a screen loads, and the next refresh follows anyway)."""
    ctx, dm, alice, cid, mid = prepare(env)
    capture = ctx.fog.viewer_bytes
    def mutate(*args):
        body = capture(*args)
        with ctx.db.connect() as conn:
            if change == "walls":
                conn.execute("UPDATE maps SET walls_version=walls_version+1 WHERE id=?",(mid,))
            elif change == "blank":
                conn.execute("UPDATE campaigns SET active_map_id=NULL WHERE id=?",(cid,))
            elif change == "fog":
                conn.execute("UPDATE maps SET fog_version=fog_version+1 WHERE id=?",(mid,))
            else:
                conn.execute("DELETE FROM campaign_viewers WHERE campaign_id=? AND user_id=4",(cid,))
        return body
    monkeypatch.setattr(ctx.fog,"viewer_bytes",mutate)
    assert alice.get(f"/api/c/{cid}/image").status_code == status


def test_an_older_fog_version_gets_the_current_fog(env, monkeypatch):
    """Reported 2026-12-22: during a Ctrl+drag every player image request was refused,
    because the fog had moved on since the screen read the state."""
    ctx, dm, alice, cid, mid = prepare(env)
    version = alice.get(f"/api/c/{cid}/state").json()["map"]["version"]
    with ctx.db.connect() as conn:
        conn.execute("UPDATE maps SET fog_version=fog_version+2 WHERE id=?",(mid,))
        fog = conn.execute("SELECT fog_version FROM maps WHERE id=?",(mid,)).fetchone()[0]
    rendered = []
    capture = ctx.fog.viewer_bytes
    monkeypatch.setattr(ctx.fog,"viewer_bytes",lambda spec,*a: rendered.append(spec.fog_version) or capture(spec,*a))
    r = alice.get(f"/api/c/{cid}/image?v={version}")
    assert r.status_code == 200 and rendered == [fog]            # the current fog, never the old one
    assert r.headers["x-display-version"].endswith(f"-{fog}")
    scene, fog_before = version.rsplit("-", 1)
    newer = f"{scene}-{int(fog_before) + 9}"                      # a version from the future: refused
    assert alice.get(f"/api/c/{cid}/image?v={newer}").status_code == 400
    walls = scene.rsplit("-", 1)[0] + "-999-" + fog_before         # other walls: another scene
    assert alice.get(f"/api/c/{cid}/image?v={walls}").status_code == 400
