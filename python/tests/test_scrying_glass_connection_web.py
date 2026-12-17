"""I14 over HTTP: connect, test and disconnect a campaign's Scrying Glass connection."""
import pytest

pytest.importorskip("fastapi")

from test_web import env, csrf_of, login  # noqa: F401 - fixture
from test_fog_response_web import prepare
from test_room_overview_web import name_room
from looking_glass.services import scrying_glass_connection as sgc

KEY = "s" * 40
TOKEN = "sgc_" + "Zx9y" * 12
ORIGIN = "https://sg.example:8443"


@pytest.fixture
def flow(env, settings, monkeypatch):
    monkeypatch.setitem(settings.raw["scrying_glass"], "connection_origins", [ORIGIN])
    monkeypatch.setitem(settings.raw["scrying_glass"], "secret_key_env", "LG_TEST_SECRET")
    monkeypatch.setenv("LG_TEST_SECRET", KEY)
    sgc.cache.entries.clear()
    calls = []
    answers = {"identity": sgc.Identity("7", "Crypt of Bones", "LG token", ("read", "write"), None), "error": None}

    def whoami(token, opener_factory=None):
        calls.append(token)
        if answers["error"]:
            raise answers["error"]
        return answers["identity"]
    monkeypatch.setattr(sgc, "whoami", whoami)
    ctx, dm, alice, cid, mid = prepare(env)
    return ctx, dm, cid, mid, calls, answers


def post(client, path, **data):
    return client.post(path, data={"csrf_token": csrf_of(client), **data}, follow_redirects=False)


def test_connect_shows_details_never_the_token(flow):
    ctx, dm, cid, mid, calls, answers = flow
    page = dm.get(f"/campaigns/{cid}")
    assert 'id="scrying-glass-connection"' in page.text and "Not connected." in page.text
    assert f'<option value="{ORIGIN}"' in page.text
    response = post(dm, f"/campaigns/{cid}/scrying-glass/connect", origin="https://SG.example:8443/", token=f" {TOKEN} ")
    assert response.status_code == 303
    assert response.headers["location"] == f"/campaigns/{cid}?ok=Connected+to+Scrying+Glass+campaign+Crypt+of+Bones#scrying-glass-connection"
    assert calls == [sgc.Token(ORIGIN, TOKEN, 5.0)]
    with ctx.db.connect() as conn:
        row = conn.execute("SELECT * FROM scrying_glass_connections WHERE campaign_id=?", (cid,)).fetchone()
        assert row["sg_campaign_id"] == "7" and TOKEN not in row["token_cipher"]
    page = dm.get(f"/campaigns/{cid}")
    assert "Crypt of Bones" in page.text and "(ID 7)" in page.text and "Replace token" in page.text
    assert TOKEN not in page.text and row["token_cipher"] not in page.text
    tested = post(dm, f"/campaigns/{cid}/scrying-glass/test")
    assert "ok=Connection+works" in tested.headers["location"] and len(calls) == 2
    removed = post(dm, f"/campaigns/{cid}/scrying-glass/disconnect")
    assert "ok=Disconnected" in removed.headers["location"]
    with ctx.db.connect() as conn:
        assert sgc.get(conn, cid) is None


@pytest.mark.parametrize("origin,token,message", [("https://other.example", TOKEN, "not+allowed"),
                                                  (ORIGIN, "has space", "does+not+look"),
                                                  (ORIGIN, "", "does+not+look")])
def test_invalid_input_is_refused_without_contacting_scrying_glass(flow, origin, token, message):
    ctx, dm, cid, mid, calls, answers = flow
    response = post(dm, f"/campaigns/{cid}/scrying-glass/connect", origin=origin, token=token)
    assert "err=" in response.headers["location"] and message in response.headers["location"]
    assert calls == []
    with ctx.db.connect() as conn:
        assert sgc.get(conn, cid) is None


def test_rejected_token_is_not_stored_and_failed_test_is_recorded(flow):
    ctx, dm, cid, mid, calls, answers = flow
    answers["error"] = sgc.ConnectionError_("Scrying Glass rejected the token.", "rejected")
    response = post(dm, f"/campaigns/{cid}/scrying-glass/connect", origin=ORIGIN, token=TOKEN)
    assert "err=Scrying+Glass+rejected" in response.headers["location"]
    with ctx.db.connect() as conn:
        assert sgc.get(conn, cid) is None
    answers["error"] = None
    post(dm, f"/campaigns/{cid}/scrying-glass/connect", origin=ORIGIN, token=TOKEN)
    answers["error"] = sgc.ConnectionError_("Scrying Glass rejected the token.", "rejected")
    assert "err=" in post(dm, f"/campaigns/{cid}/scrying-glass/test").headers["location"]
    with ctx.db.connect() as conn:
        assert sgc.get(conn, cid)["status"] == "rejected"
    assert "Token rejected" in dm.get(f"/campaigns/{cid}").text
    answers["error"] = None
    answers["identity"] = sgc.Identity("8", "Other", "LG token", ("read",), None)
    assert "another+Scrying+Glass+campaign" in post(dm, f"/campaigns/{cid}/scrying-glass/test").headers["location"]


def test_access_rules_and_unavailable_server(flow, env, settings, monkeypatch):
    ctx, dm, cid, mid, calls, answers = flow
    assert dm.post(f"/campaigns/{cid}/scrying-glass/connect", data={"origin": ORIGIN, "token": TOKEN},
                   follow_redirects=False).status_code == 403
    other = login(env[1], "dm2", "dmpass123")
    for action in ("connect", "test", "disconnect"):
        assert post(other, f"/campaigns/{cid}/scrying-glass/{action}", origin=ORIGIN, token=TOKEN).status_code == 403
    root = login(env[1], "root", "rootpass1")
    assert "ok=Connected" in post(root, f"/campaigns/{cid}/scrying-glass/connect", origin=ORIGIN, token=TOKEN).headers["location"]
    monkeypatch.delenv("LG_TEST_SECRET")
    page = dm.get(f"/campaigns/{cid}")
    assert "Connecting is not available on this server" in page.text and "LG_TEST_SECRET" in page.text
    assert "err=" in post(dm, f"/campaigns/{cid}/scrying-glass/connect", origin=ORIGIN, token=TOKEN).headers["location"]


def test_room_list_uses_the_campaign_connection(flow, monkeypatch):
    ctx, dm, cid, mid, calls, answers = flow
    post(dm, f"/campaigns/{cid}/scrying-glass/connect", origin=ORIGIN, token=TOKEN)
    seen = []

    def setups(token, sg_id, opener_factory=None):
        seen.append((token.value, sg_id))
        return ["guard-room-1-4"]
    monkeypatch.setattr(sgc, "campaign_setups", setups)
    headers = {"X-CSRF-Token": csrf_of(dm)}
    name_room(dm, headers, mid, "Guard Room", "")
    listing = dm.post(f"/api/maps/{mid}/room-list", headers=headers).json()
    assert listing["verified"] is True and listing["rooms"][0]["setup_names"] == ["guard-room-1-4"]
    assert seen == [(TOKEN, "7")]


def selected_room(dm, headers, mid):
    room = dm.post(f"/api/maps/{mid}/room-at", json={"x": 100, "y": 100}, headers=headers).json()
    return {"x": 100, "y": 100, "area_key": room["area_key"], "revision": room["revision"]}


@pytest.fixture
def creating(flow, monkeypatch):
    ctx, dm, cid, mid, calls, answers = flow
    post(dm, f"/campaigns/{cid}/scrying-glass/connect", origin=ORIGIN, token=TOKEN)
    state = {"setups": [], "created": [], "error": None}

    def setups(token, sg_id, opener_factory=None):
        return list(state["setups"])

    def create(token, sg_id, name, opener_factory=None):
        from looking_glass.services.scrying_glass import setup_slug
        if state["error"]:
            raise state["error"]
        state["created"].append((token.value, sg_id, name))
        slug = setup_slug(name)
        fresh = slug not in state["setups"]
        state["setups"].append(slug) if fresh else None
        return fresh, slug, name if fresh else state.get("existing_display", slug)
    monkeypatch.setattr(sgc, "campaign_setups", setups)
    monkeypatch.setattr(sgc, "create_setup", create)
    headers = {"X-CSRF-Token": csrf_of(dm)}
    name_room(dm, headers, mid, "04 Silent Room", "")
    return ctx, dm, cid, mid, headers, state, answers


def test_create_setup_from_room(creating):
    ctx, dm, cid, mid, headers, state, answers = creating
    room = selected_room(dm, headers, mid)
    check = dm.post(f"/api/maps/{mid}/scrying-glass/check", json=room, headers=headers).json()
    assert check["matched"] is False and check["can_create"] is True and check["setup_name"] == "04-silent-room"
    made = dm.post(f"/api/maps/{mid}/scrying-glass/create-setup", json=room, headers=headers)
    assert made.status_code == 200 and made.headers["cache-control"] == "no-store"
    assert made.json() == {"ok": True, "created": True, "setup_name": "04-silent-room", "display_name": "04 Silent Room",
                           "message": "Created battle setup 04 Silent Room in Scrying Glass."}
    assert state["created"] == [(TOKEN, "7", "04 Silent Room")]            # the room's own name, not a slug
    # The cached setup list was forgotten: the match shows at once.
    check = dm.post(f"/api/maps/{mid}/scrying-glass/check", json=room, headers=headers).json()
    assert check["matched"] is True and check["can_create"] is False
    listing = dm.post(f"/api/maps/{mid}/room-list", headers=headers).json()
    assert listing["rooms"][0]["setup_names"] == ["04-silent-room"]
    again = dm.post(f"/api/maps/{mid}/scrying-glass/create-setup", json=room, headers=headers).json()
    assert again["created"] is False and again["message"] == "Battle setup 04-silent-room already exists in Scrying Glass."
    state["existing_display"] = "Silent Room (old wing)"
    again = dm.post(f"/api/maps/{mid}/scrying-glass/create-setup", json=room, headers=headers).json()
    assert again["display_name"] == "Silent Room (old wing)" and "Silent Room (old wing) already exists" in again["message"]


def test_create_setup_refusals(creating, env):
    ctx, dm, cid, mid, headers, state, answers = creating
    room = selected_room(dm, headers, mid)
    path = f"/api/maps/{mid}/scrying-glass/create-setup"
    assert dm.post(path, json=room).status_code == 403                                   # CSRF
    stale = dm.post(path, json={**room, "revision": room["revision"] + 1}, headers=headers)
    assert stale.status_code == 400 and "changed" in stale.text
    other = login(env[1], "dm2", "dmpass123")
    assert other.post(path, json=room, headers={"X-CSRF-Token": csrf_of(other)}).status_code in (403, 404)
    with ctx.db.connect() as conn:
        conn.execute("UPDATE scrying_glass_connections SET scopes='[\"read\"]' WHERE campaign_id=?", (cid,))
    assert dm.post(f"/api/maps/{mid}/scrying-glass/check", json=room, headers=headers).json()["can_create"] is False
    readonly = dm.post(path, json=room, headers=headers)
    assert readonly.status_code == 400 and "read-only" in readonly.text
    post(dm, f"/campaigns/{cid}/scrying-glass/disconnect")
    assert "Connect this campaign" in dm.post(path, json=room, headers=headers).text
    assert state["created"] == []


def test_create_setup_failure_is_reported_and_recorded(creating):
    ctx, dm, cid, mid, headers, state, answers = creating
    state["error"] = sgc.ConnectionError_("Scrying Glass: The token was revoked.", "rejected", "token_invalid")
    failed = dm.post(f"/api/maps/{mid}/scrying-glass/create-setup", json=selected_room(dm, headers, mid), headers=headers)
    assert failed.status_code == 502 and failed.json() == {"ok": False, "error": "Scrying Glass: The token was revoked."}
    with ctx.db.connect() as conn:
        row = sgc.get(conn, cid)
        assert (row["status"], row["message"]) == ("rejected", "Scrying Glass: The token was revoked.")


def test_room_panel_has_the_create_button(creating):
    ctx, dm, cid, mid, headers, state, answers = creating
    page = dm.get(f"/maps/{mid}")
    assert 'id="scrying-room-create"' in page.text and "Create battle setup in Scrying Glass" in page.text
    assert 'data-scrying-changes="1"' in page.text
    post(dm, f"/campaigns/{cid}/scrying-glass/disconnect")
    assert 'data-scrying-changes' not in dm.get(f"/maps/{mid}").text


def test_change_feed_endpoint(creating, monkeypatch):
    ctx, dm, cid, mid, headers, state, answers = creating
    sgc.watcher.entries.clear()
    pages = [([], "5", False), (["setup-created"], "6", False)]
    def events(token, sg_id, after, opener_factory=None):
        page = pages.pop(0)
        if isinstance(page, Exception):
            raise page
        return page
    monkeypatch.setattr(sgc, "campaign_events", events)
    path = f"/api/maps/{mid}/scrying-glass/changes"
    assert dm.post(path).status_code == 403                                               # CSRF
    first = dm.post(path, headers=headers)
    assert first.headers["cache-control"] == "no-store"
    assert first.json() == {"ok": True, "enabled": True, "version": 0, "retry_after_seconds": sgc.POLL_SECONDS}
    for entry in sgc.watcher.entries.values():
        entry["due"] = 0
    assert dm.post(path, headers=headers).json()["version"] == 1
    for entry in sgc.watcher.entries.values():
        entry["due"] = 0
    pages.append(sgc.ConnectionError_("Scrying Glass: The token was revoked.", "rejected"))
    failed = dm.post(path, headers=headers).json()
    assert failed["enabled"] is True and failed["version"] is None and "revoked" in failed["error"]
    post(dm, f"/campaigns/{cid}/scrying-glass/disconnect")
    assert sgc.watcher.entries == {}
    assert dm.post(path, headers=headers).json() == {"ok": True, "enabled": False, "error": None}


def fake_monsters(monkeypatch, calls):
    def fetch(token, sg_id, setup, opener_factory=None):
        calls.append(setup)
        return {"live": setup.endswith("silent-room"), "truncated": False,
                "monsters": [{"name": "Goblin", "species": "goblin", "ac": 15, "hp": 7, "max_hp": 7, "temp_hp": None,
                              "state": "alive", "defeated": False, "ally": False, "in_battle": False}]}
    monkeypatch.setattr(sgc, "setup_monsters", fetch)
    sgc.monsters.entries.clear()


def test_room_monsters(creating, monkeypatch):
    ctx, dm, cid, mid, headers, state, answers = creating
    calls = []
    fake_monsters(monkeypatch, calls)
    state["setups"] = ["04-silent-room", "04-silent-room-5"]
    room = selected_room(dm, headers, mid)
    path = f"/api/maps/{mid}/scrying-glass/monsters"
    assert dm.post(path, json=room).status_code == 403                                      # CSRF
    data = dm.post(path, json=room, headers=headers)
    assert data.headers["cache-control"] == "no-store"
    data = data.json()
    assert data["enabled"] is True and data["more"] == 0 and data["refresh_seconds"] == sgc.LIVE_TTL
    assert [s["name"] for s in data["setups"]] == ["04-silent-room", "04-silent-room-5"]
    assert data["setups"][0]["live"] is True and data["setups"][0]["monsters"][0]["name"] == "Goblin"
    assert sorted(calls) == ["04-silent-room", "04-silent-room-5"]
    dm.post(path, json=room, headers=headers)
    assert len(calls) == 2                                                                   # cached
    stale = dm.post(path, json={**room, "revision": room["revision"] + 1}, headers=headers)
    assert stale.status_code == 400
    post(dm, f"/campaigns/{cid}/scrying-glass/disconnect")
    assert dm.post(path, json=room, headers=headers).json() == {"ok": True, "enabled": False, "setups": []}


def test_export_with_monsters(creating, monkeypatch):
    ctx, dm, cid, mid, headers, state, answers = creating
    calls = []
    fake_monsters(monkeypatch, calls)
    state["setups"] = ["04-silent-room"]
    page = dm.get(f"/maps/{mid}")
    assert 'id="room-export-monsters"' in page.text and 'id="room-export-monsters-form"' in page.text
    path = f"/api/maps/{mid}/room-export.md"
    plain = dm.get(path)
    assert plain.status_code == 200 and "Battle setup" not in plain.text and calls == []
    assert dm.post(path).status_code == 403                                                  # CSRF
    full = dm.post(path, data={"csrf_token": csrf_of(dm)})
    assert full.status_code == 200 and full.headers["content-disposition"].startswith("attachment;")
    assert "# 04 Silent Room" in full.text
    assert "## Battle setup 04-silent-room (loaded in Scrying Glass; live values)" in full.text
    assert "| Goblin | goblin | 15 | 7/7 | alive |" in full.text
    post(dm, f"/campaigns/{cid}/scrying-glass/disconnect")
    refused = dm.post(path, data={"csrf_token": csrf_of(dm)})
    assert refused.status_code == 400 and "campaign token" in refused.text
    assert 'id="room-export-monsters"' not in dm.get(f"/maps/{mid}").text


def fake_history(monkeypatch, battles):
    from looking_glass.services import scrying_glass_history as sgh
    sgh.history.entries.clear()
    calls = []

    def fetch(token, sg_id, cursor, opener_factory=None):
        calls.append(cursor)
        return list(battles), None, []
    monkeypatch.setattr(sgh, "campaign_battles", fetch)
    return sgh, calls


def history_battle(battle_id, outcome, setup="04-silent-room"):
    return {"battle_id": battle_id, "setup": setup, "current_setup": setup, "started_at": "2026-12-16T19:14:00Z",
            "ended_at": "2026-12-16T19:31:00Z", "rounds": 3, "outcome": outcome, "estimated": False,
            "foes": [{"name": "Ghoul", "species": "ghoul", "state": "dead", "defeated": True, "xp": 200}]}


def test_room_history_and_cleared_marker(creating, monkeypatch):
    ctx, dm, cid, mid, headers, state, answers = creating
    battles = [history_battle("9", "cleared"), history_battle("3", "ended"), history_battle("2", "cleared", "hall")]
    sgh, calls = fake_history(monkeypatch, battles)
    room = selected_room(dm, headers, mid)
    path = f"/api/maps/{mid}/scrying-glass/history"
    assert dm.post(path, json=room).status_code == 403                                      # CSRF
    data = dm.post(path, json=room, headers=headers).json()
    assert data["enabled"] is True and data["slug"] == "04-silent-room"
    assert (data["cleared"], data["dismissed"], data["running"], data["latest_battle_id"]) == (True, False, False, "9")
    assert [b["battle_id"] for b in data["battles"]] == ["9", "3"] and data["total"] == 2 and data["complete"] is True
    # The marker shows in the overlay (grey) and List rooms.
    overlay = dm.post(f"/api/maps/{mid}/room-name-overlay", headers=headers).json()
    assert overlay["cleared"] == 1 and overlay["battle"] == 0
    assert dm.post(f"/api/maps/{mid}/room-list", headers=headers).json()["rooms"][0]["cleared"] is True
    assert len(calls) == 1                                                                  # one cached history
    marker = f"/api/maps/{mid}/scrying-glass/cleared"
    assert dm.post(marker, json={**room, "battle_id": "3", "show": False}, headers=headers).status_code == 400
    assert dm.post(marker, json={**room, "battle_id": "9", "show": False}, headers=headers).json() == {"ok": True, "cleared": False}
    data = dm.post(path, json=room, headers=headers).json()
    assert (data["cleared"], data["dismissed"]) == (False, True)
    assert dm.post(f"/api/maps/{mid}/room-name-overlay", headers=headers).json()["cleared"] == 0
    assert dm.post(marker, json={**room, "battle_id": "9", "show": True}, headers=headers).json()["cleared"] is True
    assert dm.post(path, json=room, headers=headers).json()["cleared"] is True
    # A newer cleared battle marks the room again after a dismissal.
    dm.post(marker, json={**room, "battle_id": "9", "show": False}, headers=headers)
    battles.insert(0, history_battle("10", "cleared"))
    sgh.history.entries.clear()
    assert dm.post(path, json=room, headers=headers).json()["cleared"] is True
    post(dm, f"/campaigns/{cid}/scrying-glass/disconnect")
    assert dm.post(path, json=room, headers=headers).json() == {"ok": True, "enabled": False}
    assert dm.post(marker, json={**room, "battle_id": "10", "show": False}, headers=headers).status_code == 400


def test_room_history_failure_hides_markers(creating, monkeypatch):
    ctx, dm, cid, mid, headers, state, answers = creating
    from looking_glass.services import scrying_glass_history as sgh
    sgh.history.entries.clear()

    def down(token, sg_id, cursor, opener_factory=None):
        raise sgc.ConnectionError_("Scrying Glass: down", "unreachable")
    monkeypatch.setattr(sgh, "campaign_battles", down)
    room = selected_room(dm, headers, mid)
    assert dm.post(f"/api/maps/{mid}/scrying-glass/history", json=room, headers=headers).json() == \
        {"ok": True, "enabled": True, "error": "Scrying Glass: down"}
    assert dm.post(f"/api/maps/{mid}/room-name-overlay", headers=headers).json()["cleared"] == 0


def test_export_with_battle_history(creating, monkeypatch):
    ctx, dm, cid, mid, headers, state, answers = creating
    fake_monsters(monkeypatch, [])
    state["setups"] = ["04-silent-room"]
    fake_history(monkeypatch, [history_battle("9", "cleared")])
    full = dm.post(f"/api/maps/{mid}/room-export.md", data={"csrf_token": csrf_of(dm)}).text
    assert "## Encounter history" in full and "Cleared: the latest battle ended" in full
    assert "- 2026-12-16 19:14 UTC – 19:31 UTC · cleared · setup 04-silent-room · 3 rounds" in full and "  Defeated: Ghoul (200 XP)" in full
    assert "Include monsters and battles from Scrying Glass" in dm.get(f"/maps/{mid}").text


@pytest.fixture
def paired(flow, monkeypatch):
    import re as _re
    from looking_glass.services import scrying_glass_checkpoints as sgcp
    ctx, dm, cid, mid, calls, answers = flow
    post(dm, f"/campaigns/{cid}/scrying-glass/connect", origin=ORIGIN, token=TOKEN)
    sg = {"error": None, "created": [], "restored": [], "preview": {"label": "Before", "setup": "crypt", "created_at": None,
                                                                    "monsters": 2, "combatants": 3, "battle_running": False,
                                                                    "revision": "17"}}

    def create(token, sg_id, label, note="", request_id=None, opener_factory=None):
        if sg["error"]:
            raise sg["error"]
        sg["created"].append((sg_id, label, note))
        return {"checkpoint_id": "41", "created_at": "2026-12-16T20:00:00Z", "setup": "crypt", "battle_running": False}

    def preview(token, sg_id, cp_id, opener_factory=None):
        return sg["preview"]

    def restore(token, sg_id, cp_id, revision, opener_factory=None):
        if sg["error"]:
            raise sg["error"]
        sg["restored"].append((sg_id, cp_id, revision))
        return True
    monkeypatch.setattr(sgcp, "create", create)
    monkeypatch.setattr(sgcp, "preview", preview)
    monkeypatch.setattr(sgcp, "restore", restore)
    with ctx.db.connect() as conn:
        name = conn.execute("SELECT name FROM campaigns WHERE id=?", (cid,)).fetchone()[0]

    def save(**extra):
        response = post(dm, f"/campaigns/{cid}/checkpoints", name="Before", notes="n", **extra)
        with ctx.db.connect() as conn:
            checkpoint = conn.execute("SELECT MAX(id) FROM campaign_checkpoints WHERE campaign_id=?", (cid,)).fetchone()[0]
        return response.headers["location"], checkpoint

    def restore_with(checkpoint, **extra):
        page = dm.get(f"/campaigns/{cid}/checkpoints/{checkpoint}")
        state = _re.search(r'name="token" value="([a-f0-9]+)"', page.text).group(1)
        return page, post(dm, f"/campaigns/{cid}/checkpoints/{checkpoint}/restore", token=state, confirm=name, **extra)
    return ctx, dm, cid, sg, save, restore_with


def test_paired_checkpoint_save_list_preview_restore(paired):
    from urllib.parse import parse_qs, urlsplit
    ctx, dm, cid, sg, save, restore_with = paired
    page = dm.get(f"/campaigns/{cid}/checkpoints")
    assert 'name="scrying_glass" value="1" checked' in page.text and "Crypt of Bones" in page.text
    location, checkpoint = save(scrying_glass="1")
    query = parse_qs(urlsplit(location).query)
    assert query["ok"] == ["Session checkpoint saved with Scrying Glass checkpoint 41 (setup crypt). Player display unchanged."]
    assert "err" not in query and sg["created"] == [("7", "Before", "n")]
    assert "+ Scrying Glass · crypt" in dm.get(f"/campaigns/{cid}/checkpoints").text
    preview_page, response = restore_with(checkpoint, scrying_glass="1", sg_revision="17")
    assert "Paired Scrying Glass checkpoint" in preview_page.text and "2 monsters, 3 combatants" in preview_page.text
    assert 'name="sg_revision" value="17"' in preview_page.text
    query = parse_qs(urlsplit(response.headers["location"]).query)
    assert query["ok"][0].endswith(", and Scrying Glass checkpoint 41 restored.") and "err" not in query
    assert sg["restored"] == [("7", "41", "17")]


def test_paired_checkpoint_failures_are_reported_separately(paired):
    from urllib.parse import parse_qs, urlsplit
    ctx, dm, cid, sg, save, restore_with = paired
    location, plain = save()                                                 # box not ticked: no Scrying Glass call
    assert sg["created"] == [] and "err=" not in location
    sg["error"] = sgc.ConnectionError_("Scrying Glass: not active", "error", "campaign_not_active")
    location, checkpoint = save(scrying_glass="1")
    query = parse_qs(urlsplit(location).query)
    assert query["ok"] == ["Session checkpoint saved. Player display unchanged."]
    assert "not the active campaign in Scrying Glass" in query["err"][0]
    with ctx.db.connect() as conn:
        assert conn.execute("SELECT COUNT(*) FROM scrying_glass_checkpoint_pairs").fetchone()[0] == 0
    # Unpaired checkpoints offer no Scrying Glass restore; asking anyway says why.
    page, response = restore_with(checkpoint, scrying_glass="1", sg_revision="17")
    assert "Paired Scrying Glass checkpoint" not in page.text
    assert "has no paired Scrying Glass checkpoint" in page.text and "Scrying Glass stays as it is" in page.text
    assert "no paired Scrying Glass checkpoint" in parse_qs(urlsplit(response.headers["location"]).query)["err"][0]
    sg["error"] = None
    _, checkpoint = save(scrying_glass="1")
    sg["error"] = sgc.ConnectionError_("Scrying Glass: changed", "error", "stale_revision")
    _, response = restore_with(checkpoint, scrying_glass="1", sg_revision="17")
    query = parse_qs(urlsplit(response.headers["location"]).query)
    assert query["ok"][0].startswith("Session state restored.") and "changed after the preview" in query["err"][0]
    sg["preview"] = None
    page, _ = restore_with(checkpoint)
    assert "no longer exists" in page.text and 'name="sg_revision"' not in page.text


def test_read_only_token_cannot_pair(paired):
    ctx, dm, cid, sg, save, restore_with = paired
    with ctx.db.connect() as conn:
        conn.execute("UPDATE scrying_glass_connections SET scopes='[\"read\"]' WHERE campaign_id=?", (cid,))
    page = dm.get(f"/campaigns/{cid}/checkpoints")
    assert 'name="scrying_glass"' not in page.text and "read-only" in page.text
    location, _ = save(scrying_glass="1")
    assert "read-only" in location and sg["created"] == []


def test_display_names_are_shown_not_matched(creating, monkeypatch):
    ctx, dm, cid, mid, headers, state, answers = creating
    sgc.cache.forget(cid)
    monkeypatch.setattr(sgc, "campaign_setups", lambda token, sg_id, opener_factory=None: sgc.SetupNames(
        ["04-silent-room-reinforcements", "silent-room-old-wing"],
        {"04-silent-room-reinforcements": "Reinforcements", "silent-room-old-wing": "04 Silent Room"}))
    room = selected_room(dm, headers, mid)
    check = dm.post(f"/api/maps/{mid}/scrying-glass/check", json=room, headers=headers).json()
    # The suffixed setup matches by setup name, so no second setup is offered; the display name equal
    # to the room name belongs to a setup whose setup name does not match.
    assert check["matched"] is True and check["can_create"] is False
    assert check["setup_names"] == ["04-silent-room-reinforcements"]
    assert check["setup_display_names"] == {"04-silent-room-reinforcements": "Reinforcements"}
    assert check["message"] == "Matching battle setup found: Reinforcements."
    room_list = dm.post(f"/api/maps/{mid}/room-list", headers=headers).json()["rooms"][0]
    assert room_list["setup_display_names"] == {"04-silent-room-reinforcements": "Reinforcements"}
