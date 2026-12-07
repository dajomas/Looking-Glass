"""HTTP: List rooms and Export rooms (requires the dev requirements)."""
import pytest
pytest.importorskip("fastapi")
from fastapi.testclient import TestClient
from test_web import env, login, csrf_of
from test_map_transitions_web import prepare
from looking_glass.services import room_note_import, scrying_glass_access


def name_room(dm, h, mid, name, markdown):
    room = dm.post(f"/api/maps/{mid}/room-at", json={"x": 100, "y": 100}, headers=h).json()
    body = {"x": 100, "y": 100, "area_key": room["area_key"], "revision": room["revision"], "name": name,
            "markdown": markdown, **{k: room[k] for k in ("cache_token", "walls_version", "room_notes_version")}}
    saved = dm.post(f"/api/maps/{mid}/room-notes", json=body, headers=h)
    assert saved.status_code == 200, saved.text


def test_room_list_auth_csrf_and_disabled_lookup(env, settings, monkeypatch):
    monkeypatch.setitem(settings.raw, "scrying_glass", {"enabled": False})
    ctx, admin, viewer, dm, h, cid, mids = prepare(env)
    path = f"/api/maps/{mids[0]}/room-list"
    assert TestClient(admin).post(path).status_code in {303, 401}
    assert dm.post(path).status_code == 403                                    # CSRF required
    stranger = login(admin, "dm2", "dmpass123")
    assert stranger.post(path, headers={"X-CSRF-Token": csrf_of(stranger)}).status_code == 403
    assert TestClient(viewer).post(path).status_code == 404
    empty = dm.post(path, headers=h)
    assert empty.status_code == 200 and empty.json()["rooms"] == [] and not empty.json()["enabled"]
    assert empty.headers["cache-control"] == "no-store"
    name_room(dm, h, mids[0], "Crypt", "**Gold**")
    rooms = dm.post(path, headers=h).json()["rooms"]
    assert rooms == [{"name": "Crypt", "has_notes": True}]


def test_room_list_reports_battle_setups(env, monkeypatch):
    ctx, admin, viewer, dm, h, cid, mids = prepare(env)
    name_room(dm, h, mids[0], "Guard Room", "")
    catalog = {"campaigns": [{"id": "7", "name": "Travel", "setups": ["guard-room-1-4", "guard-room-5-6"]}]}
    monkeypatch.setattr(scrying_glass_access.cache, "catalog", lambda raw: (catalog, 60))
    result = dm.post(f"/api/maps/{mids[0]}/room-list", headers=h).json()
    assert result["verified"]
    assert result["rooms"][0]["setup_names"] == ["guard-room-1-4", "guard-room-5-6"]
    assert result["rooms"][0]["exact_match"] is False


def test_room_export_downloads_reimportable_markdown(env):
    ctx, admin, viewer, dm, h, cid, mids = prepare(env)
    path = f"/api/maps/{mids[0]}/room-export.md"
    assert TestClient(admin).get(path, follow_redirects=False).status_code in {303, 401}
    stranger = login(admin, "dm2", "dmpass123")
    assert stranger.get(path).status_code == 403
    assert TestClient(viewer).get(path).status_code == 404
    empty = dm.get(path)
    assert empty.status_code == 200 and empty.text == ""
    name_room(dm, h, mids[0], "Crypt - Level *1*", "## Altar\n\nA **cursed** altar.")
    state = dm.get(f"/api/maps/{mids[0]}").json()
    response = dm.get(path)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/markdown")
    assert 'attachment; filename="Ground-rooms.md"' in response.headers["content-disposition"]
    assert response.headers["cache-control"] == "no-store"
    entries = room_note_import.parse(response.content)["entries"]
    assert [(e["name"], e["markdown"]) for e in entries] == [("Crypt - Level *1*", "## Altar\n\nA **cursed** altar.")]
    assert dm.get(f"/api/maps/{mids[0]}").json()["fog_version"] == state["fog_version"]   # read-only


def test_name_overlay_marks_rooms_with_battle_setups_blue(env, settings, monkeypatch):
    import base64, io
    from PIL import Image
    ctx, admin, viewer, dm, h, cid, mids = prepare(env)
    name_room(dm, h, mids[0], "Guard Room", "")
    path = f"/api/maps/{mids[0]}/room-name-overlay"

    def pixel(result):
        with Image.open(io.BytesIO(base64.b64decode(result["png"]))) as image:
            return image.convert("RGBA").getpixel((int(100 * image.width / 400), int(100 * image.height / 200)))

    monkeypatch.setitem(settings.raw, "scrying_glass", {"enabled": False})
    plain = dm.post(path, headers=h).json()
    assert (plain["named"], plain["battle"]) == (1, 0) and not plain["scrying_glass"]["enabled"]
    assert pixel(plain) == (46, 204, 113, 90)
    catalog = {"campaigns": [{"id": "7", "name": "Travel", "setups": ["guard-room-1-4"]}]}
    monkeypatch.setattr(scrying_glass_access.cache, "catalog", lambda raw: (catalog, 60))
    blue = dm.post(path, headers=h).json()
    assert blue["scrying_glass"] == {"enabled": True, "verified": True, "message": ""}
    assert (blue["named"], blue["battle"]) == (1, 1) and pixel(blue) == (52, 152, 219, 110)
    catalog["campaigns"][0]["setups"] = ["crypt"]
    assert dm.post(path, headers=h).json()["battle"] == 0
