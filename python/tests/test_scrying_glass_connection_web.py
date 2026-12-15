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
