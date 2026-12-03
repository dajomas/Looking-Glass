"""Battle port (default 5200): player login, DM toggle/clear, blanking rules and the room-only image."""
import io
import json
import queue
import threading
from urllib.parse import urlsplit

import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient
from PIL import Image

from conftest import two_room_scene
from test_web import env, csrf_of, login  # noqa: F401 - fixture
from test_fog_response_web import prepare
from looking_glass.web.app_factory import create_battle_app


@pytest.fixture
def battle(env):
    ctx, dm, alice, cid, mid = prepare(env)
    headers = {"X-CSRF-Token": csrf_of(dm)}
    prefix = f"/api/maps/{mid}"
    assert dm.post(f"{prefix}/reset", headers=headers).status_code == 200
    response = dm.post(f"{prefix}/walls", headers=headers,
        files={"file": ("scene.json", json.dumps(two_room_scene()).encode(), "application/json")})
    assert response.status_code == 200, response.text
    for x in (100, 300):
        assert dm.post(f"{prefix}/reveal", json={"x": x, "y": 100}, headers=headers).status_code == 200
    app = create_battle_app(ctx)
    player = login(app, "alice", "alicepass")
    return ctx, dm, headers, player, app, cid, mid


def zoom(dm, headers, mid, x=100, y=100):
    m = dm.get(f"/api/maps/{mid}").json()
    body = {"x": x, "y": y, "cache_token": m["cache_token"], "walls_version": m["walls_version"],
            "fog_version": m["fog_version"]}
    response = dm.post(f"/api/maps/{mid}/viewer-zoom", json=body, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def focus(player, cid):
    response = player.get(f"/api/c/{cid}/battle")
    assert response.status_code == 200, response.text
    assert response.headers["cache-control"] == "no-store"
    return response.json()["focus"]


def image(player, url):
    response = player.get(url)
    assert response.status_code == 200, response.text
    with Image.open(io.BytesIO(response.content)) as picture:
        return picture.size


def test_battle_app_identity_login_and_pages(battle, env):
    ctx, _, _, player, app, cid, _ = battle
    assert TestClient(app).get("/healthz").json() == {"ok": True, "entry": "viewer", "display": "battle",
                                                      "version": ctx_version()}
    assert TestClient(env[1]).get("/healthz").json()["display"] == "admin"
    assert TestClient(env[2]).get("/healthz").json()["display"] == "viewer"
    assert TestClient(app).get("/", follow_redirects=False).headers["location"] == "/login"
    assert TestClient(app).get(f"/api/c/{cid}/battle").status_code == 401
    assert player.get("/", follow_redirects=False).headers["location"] == f"/c/{cid}"
    page = player.get(f"/c/{cid}")
    assert page.status_code == 200 and "battle_display.js" in page.text and 'id="battle-map"' in page.text
    assert "pan_zoom.js" not in page.text  # the battle screen has no player camera controls
    assert player.cookies.get("lg_viewer_session")  # same player session kind as the viewer port
    bob = login(app, "bob", "bobpass12")  # not assigned to this campaign
    assert bob.get(f"/api/c/{cid}/battle").status_code == 404
    assert bob.get(f"/c/{cid}").status_code == 404


def ctx_version():
    from looking_glass import __version__
    return __version__


def test_starts_blank_and_dm_double_click_toggles(battle):
    ctx, dm, headers, player, _, cid, mid = battle
    assert focus(player, cid) is None
    assert player.get(f"/api/c/{cid}/battle-image?v=x").status_code == 404
    result = zoom(dm, headers, mid)
    assert result["battle"] == "zoomed" and result["battle_screens"] == 0
    shown = focus(player, cid)
    assert shown["version"].startswith(f"{mid}:") and shown["map"] == "Map"
    width, height = image(player, shown["image_url"])
    assert width < 260 and height <= 200  # cropped to the left room, not the whole 400x200 map
    assert player.get(f"/api/c/{cid}/battle-image?v=stale").status_code == 400
    other = zoom(dm, headers, mid, x=300)  # another room replaces it
    assert other["battle"] == "zoomed" and focus(player, cid)["version"] != shown["version"]
    again = zoom(dm, headers, mid, x=310)  # the same room again zooms out
    assert again["battle"] == "cleared" and focus(player, cid) is None


def test_hidden_click_leaves_battle_screen_alone(battle):
    ctx, dm, headers, player, _, cid, mid = battle
    zoom(dm, headers, mid)
    before = focus(player, cid)
    assert dm.post(f"/api/maps/{mid}/hide", json={"x": 300, "y": 100}, headers=headers).status_code == 200
    result = zoom(dm, headers, mid, x=300)
    assert result["reason"] == "not-revealed" and result["battle"] is None
    assert focus(player, cid)["version"] != before["version"]  # fog changed, same room still shown
    assert focus(player, cid) is not None


def test_hiding_the_room_blanks_the_battle_screen(battle):
    ctx, dm, headers, player, _, cid, mid = battle
    zoom(dm, headers, mid)
    assert dm.post(f"/api/maps/{mid}/hide", json={"x": 100, "y": 100}, headers=headers).status_code == 200
    assert ctx.battle.get(cid) is None and focus(player, cid) is None
    assert dm.post(f"/api/maps/{mid}/reveal", json={"x": 100, "y": 100}, headers=headers).status_code == 200
    assert zoom(dm, headers, mid)["battle"] == "zoomed"  # re-revealed room zooms in, not out


@pytest.mark.parametrize("change", ["blank", "walls"])
def test_map_switch_blank_and_wall_change_blank_the_battle_screen(battle, change):
    ctx, dm, headers, player, _, cid, mid = battle
    zoom(dm, headers, mid)
    if change == "blank":
        response = dm.post(f"/api/campaigns/{cid}/active", json={"map_id": None}, headers=headers)
    else:
        response = dm.post(f"/api/maps/{mid}/walls", headers=headers,
            files={"file": ("scene.json", json.dumps(two_room_scene(door=True)).encode(), "application/json")})
    assert response.status_code == 200, response.text
    assert focus(player, cid) is None and ctx.battle.get(cid) is None


def test_clear_button_requires_csrf_and_campaign_manager(battle, env):
    ctx, dm, headers, player, _, cid, mid = battle
    zoom(dm, headers, mid)
    path = f"/api/campaigns/{cid}/battle/clear"
    assert dm.post(path, json={}).status_code == 403
    other = login(env[1], "dm2", "dmpass123")
    assert other.post(path, json={}, headers={"X-CSRF-Token": csrf_of(other)}).status_code in (403, 404)
    assert TestClient(env[1]).post(path, json={}, headers=headers).status_code == 401
    assert focus(player, cid) is not None
    response = dm.post(path, json={}, headers=headers)
    assert response.status_code == 200 and response.json()["cleared"] is True
    assert focus(player, cid) is None
    assert dm.post(path, json={}, headers=headers).json()["cleared"] is False


def receive(ws):
    result = queue.Queue()
    threading.Thread(target=lambda: result.put(ws.receive()), daemon=True).start()
    try:
        return result.get(timeout=3)
    except queue.Empty:
        pytest.fail("Timed out waiting for a WebSocket frame")


def test_battle_socket_is_not_a_player_screen(battle):
    ctx, _, _, _, app, cid, _ = battle
    with TestClient(app) as client:
        origin = urlsplit(str(client.base_url))
        assert client.post("/login", data={"username": "alice", "password": "alicepass"},
                           headers={"Origin": f"{origin.scheme}://{origin.netloc}"},
                           follow_redirects=False).status_code == 303
        with client.websocket_connect(f"/ws/c/{cid}") as ws:
            ws.send_text("ping")
            assert receive(ws) == {"type": "websocket.send", "text": '{"type":"pong"}'}
            assert ctx.hub.viewer_count(cid) == 0
            assert ctx.hub.viewer_count(cid, "battle") == 1
            ws.send_text('{"type":"viewer-status","state":"ready","version":"x"}')  # ignored, no sync row
            ws.send_text("ping")
            assert receive(ws)["text"] == '{"type":"pong"}'
            assert not [r for r in ctx.hub.sync.records.values() if r.get("closed") is None]
