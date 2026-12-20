"""I14: per-campaign Scrying Glass connections with encrypted campaign tokens (no HTTP server)."""
import io
import json
import zipfile
from urllib.error import HTTPError, URLError

import pytest
from PIL import Image

from looking_glass.config import ConfigError, load_settings
from looking_glass.db import Database
from looking_glass.services import scrying_glass as sg, secret_box
from looking_glass.services import scrying_glass_connection as sgc
from looking_glass.services import room_overview, scrying_glass_access
from looking_glass.services.campaign_backup import export_campaign, restore_campaign
from looking_glass.services.campaign_readiness import check_campaign
from looking_glass.services.duplication import duplicate
from looking_glass.services.fog import FogEngine

KEY = "k" * 40
TOKEN = "sgc_" + "A1b2" * 10
ORIGIN = "https://sg.example:8443"
IDENTITY = {"api_version": 1, "token": {"name": "Looking Glass", "scopes": ["read", "write"], "expires_at": None},
            "campaign": {"id": 7, "name": "Crypt of Bones"}}


def raw(origins=(ORIGIN,), **extra):
    return {"enabled": False, "connection_origins": list(origins), "secret_key_env": "LG_TEST_KEY", "timeout_seconds": 5, **extra}


@pytest.fixture(autouse=True)
def key(monkeypatch):
    monkeypatch.setenv("LG_TEST_KEY", KEY)
    sgc.cache.entries.clear()


# ------------------------------------------------------------------ secret box

def test_secret_box_round_trip_and_key_rules(monkeypatch):
    box = secret_box.SecretBox(KEY)
    cipher = box.encrypt(TOKEN)
    assert TOKEN not in cipher and box.decrypt(cipher) == TOKEN
    assert box.encrypt(TOKEN) != cipher  # randomised
    with pytest.raises(secret_box.SecretBoxError, match="key changed"):
        secret_box.SecretBox("x" * 40).decrypt(cipher)
    with pytest.raises(secret_box.SecretBoxError, match="at least 32"):
        secret_box.SecretBox("short")
    monkeypatch.delenv("LG_TEST_KEY")
    assert secret_box.from_environment("LG_TEST_KEY") is None


# --------------------------------------------------------------- configuration

def test_connection_settings_normalise_and_validate():
    conf = sg.connection_settings(raw(["HTTPS://SG.Example:443/", "https://sg.example", "http://10.0.0.5:3000"]))
    assert conf.origins == ("https://sg.example", "http://10.0.0.5:3000") and conf.secret_key_env == "LG_TEST_KEY"
    for bad in (["ftp://x"], ["https://u:p@x"], ["https://x/path"], ["https://x?q"], "https://x", [""]):
        with pytest.raises(sg.LookupError):
            sg.connection_settings(raw(bad))
    with pytest.raises(sg.LookupError):
        sg.connection_settings({**raw(), "secret_key_env": "1 BAD"})


def test_invalid_connection_origin_is_a_configuration_error(tmp_path):
    path = tmp_path / "c.yaml"
    path.write_text("scrying_glass:\n  connection_origins: ['https://x/admin']\n", encoding="utf-8")
    with pytest.raises(ConfigError, match="origin"):
        load_settings(path)
    assert load_settings(overrides={"storage": {"data_dir": str(tmp_path)}}).section("scrying_glass")["connection_origins"] == []


def test_availability(monkeypatch):
    assert sgc.availability(raw()) == (True, "")
    ok, reason = sgc.availability(raw(()))
    assert not ok and "connection_origins" in reason
    monkeypatch.setenv("LG_TEST_KEY", "short")
    ok, reason = sgc.availability(raw())
    assert not ok and "LG_TEST_KEY" in reason
    monkeypatch.delenv("LG_TEST_KEY")
    ok, reason = sgc.availability(raw())
    assert not ok and "LG_TEST_KEY" in reason and "32" in reason


def test_allowed_origin_and_token_text():
    assert sgc.allowed_origin(raw(), "https://SG.example:8443/") == ORIGIN
    with pytest.raises(sgc.ConnectionError_, match="not allowed"):
        sgc.allowed_origin(raw(), "https://other.example")
    assert sgc.check_token_text(f"  {TOKEN}\n") == TOKEN
    for bad in ("", "has space", "x" * 513, None, "tab\there"):
        with pytest.raises(sgc.ConnectionError_):
            sgc.check_token_text(bad)


# ---------------------------------------------------------------------- client

class Response:
    def __init__(self, body): self.body = body
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def read(self, n): return self.body[:n]


def factory(mode, calls, payload=None):
    def make(*handlers):
        calls.append(("handlers", [type(h).__name__ for h in handlers]))

        class Opener:
            def open(self, request, timeout):
                calls.append((request.full_url, request.get_method(), request.get_header("Authorization"), timeout))
                if mode in (301, 401, 403, 404, 429, 500):
                    raise HTTPError(request.full_url, mode, "upstream secret", {}, io.BytesIO(b"secret body"))
                if mode == "network":
                    raise URLError("upstream secret")
                if mode == "invalid":
                    return Response(b"<html>")
                if mode == "large":
                    return Response(b"x" * (sg.MAX_RESPONSE + 1))
                return Response(json.dumps(payload if payload is not None else IDENTITY).encode())
        return Opener()
    return make


def test_whoami_request_and_parse():
    calls = []
    identity = sgc.whoami(sgc.Token(ORIGIN, TOKEN, 4.0), factory("ok", calls))
    assert identity == sgc.Identity("7", "Crypt of Bones", "Looking Glass", ("read", "write"), None)
    assert calls[0] == ("handlers", ["ProxyHandler", "NoRedirects"])
    assert calls[1] == (f"{ORIGIN}/api/integration/v1/whoami", "GET", f"Bearer {TOKEN}", 4.0)


@pytest.mark.parametrize("mode,status", [(401, "rejected"), (403, "forbidden"), (404, "error"), (429, "unreachable"),
                                         (301, "error"), (500, "error"), ("network", "unreachable"),
                                         ("invalid", "error"), ("large", "error")])
def test_client_errors_are_safe(mode, status):
    with pytest.raises(sgc.ConnectionError_) as exc:
        sgc.whoami(sgc.Token(ORIGIN, TOKEN), factory(mode, []))
    assert exc.value.status == status
    assert "secret" not in str(exc.value) and TOKEN not in str(exc.value)


@pytest.mark.parametrize("payload", [{}, {"campaign": {"id": 7}}, {"campaign": {"id": None, "name": "X"}},
                                     {"campaign": {"id": 7, "name": "X"}, "token": {"scopes": "read"}},
                                     {"campaign": {"id": 7, "name": "X"}, "token": {"scopes": ["write"]}}])
def test_invalid_or_unreadable_identities_are_refused(payload):
    with pytest.raises(sgc.ConnectionError_):
        sgc.whoami(sgc.Token(ORIGIN, TOKEN), factory("ok", [], payload))


def test_campaign_setups_accepts_names_or_objects():
    calls = []
    payload = {"id": "7", "name": "Crypt", "setups": ["crypt-hall", {"name": "crypt-hall-1-4"}]}
    assert sgc.campaign_setups(sgc.Token(ORIGIN, TOKEN), "7/x", factory("ok", calls, payload)) == ["crypt-hall", "crypt-hall-1-4"]
    assert calls[1][0] == f"{ORIGIN}/api/integration/v1/campaigns/7%2Fx"
    with pytest.raises(sgc.ConnectionError_):
        sgc.campaign_setups(sgc.Token(ORIGIN, TOKEN), "7", factory("ok", [], {"setups": [3]}))


# --------------------------------------------------------------------- storage

@pytest.fixture
def env(settings):
    settings.maps_dir.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (20, 30)).save(settings.maps_dir / "map.png")
    db = Database(settings.data_dir / "sg.db")
    db.migrate()
    with db.connect() as c:
        c.execute("INSERT INTO users(id,username,password_hash,role) VALUES(1,'dm','x','admin')")
        c.execute("INSERT INTO campaigns(id,name,owner_id) VALUES(1,'Adventure',1),(2,'Other',1)")
        c.execute("INSERT INTO maps(id,campaign_id,name,image_file,width,height) VALUES(1,1,'Map','map.png',20,30)")
    return db, settings


def connect(db, cid=1, identity=None):
    with db.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        sgc.save(c, raw(), cid, ORIGIN, TOKEN, identity or sgc.parse_identity(IDENTITY), 1)


def test_save_encrypts_and_public_view_has_no_secret(env):
    db, _ = env
    connect(db)
    with db.connect() as c:
        row = c.execute("SELECT * FROM scrying_glass_connections WHERE campaign_id=1").fetchone()
        assert TOKEN not in json.dumps(dict(row)) and secret_box.SecretBox(KEY).decrypt(row["token_cipher"]) == TOKEN
        view = sgc.public(row)
        assert TOKEN not in json.dumps(view) and "token_cipher" not in view
        assert (view["campaign_id"], view["campaign_name"], view["scopes"], view["status"]) == ("7", "Crypt of Bones", ["read", "write"], "ok")
        token, _ = sgc.token_for(c, raw(), 1)
        assert token == sgc.Token(ORIGIN, TOKEN, 5.0) and sgc.token_for(c, raw(), 2) == (None, None)
        sgc.record_check(c, 1, "rejected", "Revoked.")
        assert sgc.public(sgc.get(c, 1))["status_label"] == "Token rejected"
        assert sgc.delete(c, 1) is True and sgc.delete(c, 1) is False


def test_changed_key_is_reported_not_crashing(env, monkeypatch):
    db, _ = env
    connect(db)
    monkeypatch.setenv("LG_TEST_KEY", "z" * 40)
    with db.connect() as c:
        with pytest.raises(sgc.ConnectionError_, match="key changed"):
            sgc.token_for(c, raw(), 1)
        source = sgc.source_for(c, raw(), 1, "Adventure")
    with pytest.raises(sg.LookupError, match="key changed"):
        source()


def test_save_without_key_refuses(env, monkeypatch):
    db, _ = env
    monkeypatch.delenv("LG_TEST_KEY")
    with pytest.raises(sgc.ConnectionError_, match="encryption key"):
        connect(db)


def test_room_matching_uses_the_linked_campaign_whatever_its_name(env, monkeypatch):
    db, _ = env
    connect(db)
    fetched = []

    def fetch(token, sg_id, opener_factory=None):
        fetched.append((token.value, sg_id))
        return ["guard-room", "guard-room-1-4", "crypt"]
    monkeypatch.setattr(sgc, "campaign_setups", fetch)
    with db.connect() as c:
        source = sgc.source_for(c, raw(), 1, "Adventure")   # LG and SG names differ
    rooms = [{"name": "Guard Room", "markdown": "x"}, {"name": "Hall", "markdown": ""}]
    result = room_overview.with_setups({"enabled": False}, "Adventure", rooms, source)
    assert result["enabled"] and result["verified"]
    assert result["rooms"][0]["setup_names"] == ["guard-room", "guard-room-1-4"] and result["rooms"][1]["setup_names"] == []
    assert scrying_glass_access.lookup({"enabled": False}, "Adventure", "Guard Room", source)["exact_match"] is True
    assert scrying_glass_access.access({"enabled": False}, "Adventure", source)["verified"] is True
    assert fetched == [(TOKEN, "7")]  # cached for the three calls
    with db.connect() as c:
        assert sgc.source_for(c, raw(), 2, "Other") is None


def test_failures_are_cached_briefly_and_reported(env):
    db, _ = env
    connect(db)
    calls = []

    def fail(token, sg_id):
        calls.append(1)
        raise sgc.ConnectionError_("Scrying Glass rejected the token.", "rejected")
    with db.connect() as c:
        token, row = sgc.token_for(c, raw(), 1)
    for _ in range(2):
        with pytest.raises(sg.LookupError, match="rejected"):
            sgc.catalog(token, dict(row), "Adventure", fail)
    assert calls == [1]


# ----------------------------------------------------------- backups and copies

def test_backup_carries_hint_never_token_and_restore_rules(env):
    db, settings = env
    connect(db)
    with db.connect() as c:
        cipher = c.execute("SELECT token_cipher FROM scrying_glass_connections").fetchone()[0]
        data = export_campaign(c, 1, settings.maps_dir)
    assert TOKEN.encode() not in data and cipher.encode() not in data
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        campaign = json.loads(z.read("campaign.json"))["campaign"]
        assert campaign["scrying_glass_link"] == {"origin": ORIGIN, "campaign_id": "7", "campaign_name": "Crypt of Bones"}
        assert "scrying_glass_connections" not in json.loads(z.read("campaign.json"))["tables"]
    with db.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        restore_campaign(c, 2, settings.maps_dir, data, 10**8, [])
    with db.connect() as c:
        assert sgc.get(c, 2) is None                                  # not connected: a new token is needed
        assert sgc.hint(c, 2) == campaign["scrying_glass_link"]
        c.execute("BEGIN IMMEDIATE")
        restore_campaign(c, 1, settings.maps_dir, data, 10**8, [])    # a connected target keeps its connection
    with db.connect() as c:
        assert sgc.get(c, 1)["token_cipher"] == cipher and sgc.hint(c, 1) is None


@pytest.mark.parametrize("link", [{"origin": "ftp://x", "campaign_id": "1", "campaign_name": "A"},
                                  {"origin": ORIGIN, "campaign_id": "1"},
                                  {"origin": ORIGIN, "campaign_id": "1", "campaign_name": "A", "token": TOKEN}, "x"])
def test_invalid_hints_are_rejected(env, link):
    db, settings = env
    with db.connect() as c:
        data = export_campaign(c, 1, settings.maps_dir)
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(data)) as src, zipfile.ZipFile(out, "w") as dst:
        for name in src.namelist():
            body = src.read(name)
            if name == "campaign.json":
                doc = json.loads(body); doc["campaign"]["scrying_glass_link"] = link; body = json.dumps(doc).encode()
            dst.writestr(name, body)
    with pytest.raises(ValueError):
        with db.connect() as c:
            c.execute("BEGIN IMMEDIATE")
            restore_campaign(c, 2, settings.maps_dir, out.getvalue(), 10**8, [])


def test_legacy_backup_without_link_clears_the_hint(env):
    db, settings = env
    with db.connect() as c:
        sgc.set_hint(c, 2, {"origin": ORIGIN, "campaign_id": "9", "campaign_name": "Old"})
        data = export_campaign(c, 1, settings.maps_dir)
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(data)) as src, zipfile.ZipFile(out, "w") as dst:
        for name in src.namelist():
            body = src.read(name)
            if name == "campaign.json":
                doc = json.loads(body); doc["schema"] = 19; doc["campaign"].pop("scrying_glass_link")
                for row in doc["tables"]["maps"]:
                    for key in ("labyrinth_enabled", "labyrinth_size", "labyrinth_explored"):
                        row.pop(key, None)
                for row in doc["tables"].get("double_reveal_rooms", []):
                    row.pop("labyrinth_revert", None)
                body = json.dumps(doc).encode()
            dst.writestr(name, body)
    with db.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        restore_campaign(c, 2, settings.maps_dir, out.getvalue(), 10**8, [])
    with db.connect() as c:
        assert sgc.hint(c, 2) is None


def test_campaign_copy_gets_a_hint_not_the_connection(env):
    db, settings = env
    connect(db)
    with db.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        target, _ = duplicate(c, 1, settings.maps_dir, [], "Copy", 1)
    with db.connect() as c:
        assert sgc.get(c, target) is None
        assert sgc.hint(c, target) == {"origin": ORIGIN, "campaign_id": "7", "campaign_name": "Crypt of Bones"}
        assert sgc.get(c, 1) is not None
        c.execute("DELETE FROM campaigns WHERE id=?", (target,))   # cascade-safe without a connection


def test_deleting_a_campaign_deletes_its_connection(env):
    db, _ = env
    connect(db, 2)
    with db.connect() as c:
        c.execute("DELETE FROM campaigns WHERE id=2")
        assert c.execute("SELECT COUNT(*) FROM scrying_glass_connections").fetchone()[0] == 0


def test_readiness_warns_about_a_broken_or_expired_connection(env):
    db, settings = env
    fog = FogEngine(settings.section("fog"), settings.section("viewer"), settings.cache_dir)

    def codes():
        with db.connect() as c:
            c.execute("PRAGMA query_only=ON"); c.execute("BEGIN")
            campaign = c.execute("SELECT * FROM campaigns WHERE id=1").fetchone()
            return [f for f in check_campaign(c, campaign, settings.maps_dir, fog, 10**8)["findings"]
                    if f["code"] == "scrying_glass_connection"]
    connect(db)
    assert codes() == []
    with db.connect() as c:
        sgc.record_check(c, 1, "rejected", "Scrying Glass rejected the token.")
    found = codes()
    assert found[0]["severity"] == "warning" and "rejected the token" in found[0]["message"]
    assert found[0]["url"] == "/campaigns/1#scrying-glass-connection"
    connect(db, identity=sgc.Identity("7", "Crypt", "LG", ("read",), "2001-01-01T00:00:00Z"))
    assert "expired" in codes()[0]["message"]


def test_startup_log_reports_availability_without_the_key(settings, monkeypatch, caplog):
    import logging
    pytest.importorskip("fastapi")
    from looking_glass import server
    caplog.set_level(logging.INFO, logger="looking_glass")
    monkeypatch.setitem(settings.raw["scrying_glass"], "connection_origins", [])
    server._log_scrying_glass_connections(settings)
    assert "Scrying Glass" not in caplog.text                       # not configured: silent
    monkeypatch.setitem(settings.raw["scrying_glass"], "connection_origins", [ORIGIN])
    monkeypatch.setitem(settings.raw["scrying_glass"], "secret_key_env", "LG_TEST_KEY")
    server._log_scrying_glass_connections(settings)
    assert f"Scrying Glass campaign connections: available for {ORIGIN}" in caplog.text and KEY not in caplog.text
    caplog.clear()
    monkeypatch.delenv("LG_TEST_KEY")
    server._log_scrying_glass_connections(settings)
    record = caplog.records[-1]
    assert record.levelname == "WARNING" and "not available" in record.getMessage()
    assert "LG_TEST_KEY is not set" in record.getMessage() and "restarts it" in record.getMessage()


class ErrorFactory:
    def __init__(self, status, body):
        self.status, self.body = status, body

    def __call__(self, *handlers):
        outer = self

        class Opener:
            def open(self, request, timeout):
                raise HTTPError(request.full_url, outer.status, "x", {}, io.BytesIO(outer.body))
        return Opener()


@pytest.mark.parametrize("status,code,label", [(401, "token_invalid", "rejected"), (409, "campaign_not_active", "error"),
                                               (403, "scope_missing", "forbidden"), (429, "rate_limited", "unreachable")])
def test_scrying_glass_error_messages_are_shown_with_their_code(status, code, label):
    body = json.dumps({"error": code, "message": "Checkpoints only work in\nthe active campaign."}).encode()
    with pytest.raises(sgc.ConnectionError_) as exc:
        sgc.whoami(sgc.Token(ORIGIN, TOKEN), ErrorFactory(status, body))
    assert str(exc.value) == "Scrying Glass: Checkpoints only work in the active campaign."
    assert (exc.value.status, exc.value.code) == (label, code)


@pytest.mark.parametrize("body", [json.dumps({"error": "x", "message": f"bad {TOKEN}"}).encode(),
                                  json.dumps({"error": "x", "message": "has sgc_abc"}).encode(),
                                  json.dumps({"message": ""}).encode(), b"x" * 5000, b"<html>secret</html>"])
def test_unusable_error_bodies_fall_back_to_our_own_text(body):
    with pytest.raises(sgc.ConnectionError_) as exc:
        sgc.whoami(sgc.Token(ORIGIN, TOKEN), ErrorFactory(401, body))
    assert str(exc.value).startswith("Scrying Glass rejected the token") and TOKEN not in str(exc.value)


def test_published_v1_answers_parse():
    who = {"api_version": "v1", "token": {"id": "3", "name": "LG – Thu", "scopes": ["read", "write"], "expires_at": None},
           "campaign": {"id": "2", "name": "Curse of Strahd"}}
    assert sgc.whoami(sgc.Token(ORIGIN, TOKEN), factory("ok", [], who)) == \
        sgc.Identity("2", "Curse of Strahd", "LG – Thu", ("read", "write"), None)
    campaign = {"id": "2", "name": "Curse of Strahd", "active": True, "active_setup": "04-silent-room",
                "battle_running": False, "revision": "9f2c", "setups": [{"id": "7", "name": "04-silent-room"}]}
    assert sgc.campaign_setups(sgc.Token(ORIGIN, TOKEN), "2", factory("ok", [], campaign)) == ["04-silent-room"]


class PostFactory:
    def __init__(self, answer=None, status=None, error=None):
        self.answer, self.status, self.error, self.requests = answer, status, error, []

    def __call__(self, *handlers):
        outer = self

        class Opener:
            def open(self, request, timeout):
                outer.requests.append(request)
                if outer.status:
                    raise HTTPError(request.full_url, outer.status, "x", {}, io.BytesIO(json.dumps(outer.error).encode()))
                return Response(json.dumps(outer.answer).encode())
        return Opener()


@pytest.mark.parametrize("created,status", [(True, 201), (False, 200)])
def test_create_setup_posts_if_absent_and_parses(created, status):
    opener = PostFactory({"created": created, "name": "04-silent-room", "display_name": "04  Silent Room", "id": "12",
                          "campaign_id": "7/x"})
    assert sgc.create_setup(sgc.Token(ORIGIN, TOKEN), "7/x", "04 Silent Room", opener) == \
        (created, "04-silent-room", "04 Silent Room")
    request = opener.requests[0]
    assert request.get_method() == "POST"
    assert request.full_url == f"{ORIGIN}/api/integration/v1/campaigns/7%2Fx/setups"
    assert json.loads(request.data) == {"name": "04 Silent Room", "if_absent": True}
    assert request.get_header("Content-type") == "application/json"
    assert request.get_header("Authorization") == f"Bearer {TOKEN}"


@pytest.mark.parametrize("answer", [{"name": "x"}, {"created": "yes", "name": "x"}, {"created": True, "name": ""}, []])
def test_create_setup_rejects_invalid_answers(answer):
    with pytest.raises(sgc.ConnectionError_, match="invalid answer"):
        sgc.create_setup(sgc.Token(ORIGIN, TOKEN), "7", "room", PostFactory(answer))


def test_create_setup_shows_scrying_glass_errors():
    opener = PostFactory(status=403, error={"error": "write_scope_required", "message": "This token is read-only."})
    with pytest.raises(sgc.ConnectionError_) as exc:
        sgc.create_setup(sgc.Token(ORIGIN, TOKEN), "7", "room", opener)
    assert (str(exc.value), exc.value.status, exc.value.code) == \
        ("Scrying Glass: This token is read-only.", "forbidden", "write_scope_required")


def test_get_requests_stay_bodyless():
    opener = PostFactory({"id": "7", "name": "C", "setups": []})
    sgc.campaign_setups(sgc.Token(ORIGIN, TOKEN), "7", opener)
    assert opener.requests[0].get_method() == "GET" and opener.requests[0].data is None


@pytest.mark.parametrize("scopes,expected", [('["read","write"]', True), ('["read"]', False), ("nonsense", False)])
def test_writable(scopes, expected):
    assert sgc.writable({"scopes": scopes}) is expected
    assert sgc.writable(None) is False


def test_parse_events_and_request_url():
    assert sgc.parse_events({"events": [], "next": 41, "more": False}) == ([], "41", False)
    assert sgc.parse_events({"events": [{"cursor": 42, "type": "setup-created", "name": "x"}], "next": "42", "more": True}) == \
        (["setup-created"], "42", True)
    for bad in ([], {"events": [{"type": 3}], "next": 1}, {"events": [], "next": None}, {"events": [], "next": True},
                {"events": "x", "next": 1}, {"events": [], "next": "x" * 201}):
        with pytest.raises(sgc.ConnectionError_):
            sgc.parse_events(bad)
    opener = PostFactory({"events": [], "next": "9", "more": False})
    sgc.campaign_events(sgc.Token(ORIGIN, TOKEN), "7/x", "8 a", opener)
    assert opener.requests[0].full_url == f"{ORIGIN}/api/integration/v1/campaigns/7%2Fx/events?after=8%20a"
    sgc.campaign_events(sgc.Token(ORIGIN, TOKEN), "7", None, opener)
    assert opener.requests[1].full_url.endswith("/campaigns/7/events") and opener.requests[1].get_method() == "GET"


class Feed:
    def __init__(self):
        self.pages, self.calls = [], []

    def __call__(self, token, sg_id, after):
        self.calls.append(after)
        page = self.pages.pop(0)
        if isinstance(page, Exception):
            raise page
        return page


def test_change_watcher(monkeypatch):
    now = [0.0]
    watcher = sgc.ChangeWatcher(clock=lambda: now[0])
    forgotten = []
    monkeypatch.setattr(sgc.cache, "forget", forgotten.append)
    feed, token = Feed(), sgc.Token(ORIGIN, TOKEN)
    feed.pages = [([], "10", False)]
    assert watcher.poll(1, token, "7", feed) == 0 and feed.calls == [None]          # baseline: cursor only
    assert watcher.poll(1, token, "7", feed) == 0 and len(feed.calls) == 1          # throttled
    now[0] += sgc.POLL_SECONDS
    feed.pages = [(["campaign-renamed"], "12", False)]
    assert watcher.poll(1, token, "7", feed) == 0 and feed.calls[-1] == "10" and forgotten == []
    now[0] += sgc.POLL_SECONDS
    feed.pages = [(["campaign-renamed"], "13", True), (["battle-ended"], "14", False)]
    assert watcher.poll(1, token, "7", feed) == 1 and feed.calls[-2:] == ["12", "13"] and forgotten == [1]
    now[0] += sgc.POLL_SECONDS
    feed.pages = [(["setup-created"], str(i), True) for i in range(sgc.MAX_EVENT_PAGES)]
    assert watcher.poll(1, token, "7", feed) == 2                                    # too many pages: assume a change
    now[0] += sgc.POLL_SECONDS
    feed.pages = [sgc.ConnectionError_("Scrying Glass: cursor too old", "error", "cursor_expired")]
    assert watcher.poll(1, token, "7", feed) == 3 and forgotten[-1] == 1
    now[0] += sgc.POLL_SECONDS
    feed.pages = [([], "50", False)]
    assert watcher.poll(1, token, "7", feed) == 3 and feed.calls[-1] is None         # cursor fetched again
    now[0] += sgc.POLL_SECONDS
    feed.pages = [sgc.ConnectionError_("Scrying Glass rejected the token.", "rejected")]
    for _ in range(2):  # the failure is kept until the next poll is due
        with pytest.raises(sgc.ConnectionError_, match="rejected"):
            watcher.poll(1, token, "7", feed)
    calls = len(feed.calls)
    now[0] += sgc.POLL_SECONDS
    feed.pages = [(["setup-renamed"], "51", False)]
    assert watcher.poll(1, token, "7", feed) == 4 and len(feed.calls) == calls + 1
    watcher.forget(1)
    feed.pages = [([], "60", False)]
    assert watcher.poll(1, token, "7", feed) == 0


MONSTERS = {"live": True, "truncated": False, "monsters": [
    {"id": "m1", "name": "Goblin 1", "species": "goblin", "ac": 15, "hp": 4, "max_hp": 7, "temp_hp": 0, "state": "alive",
     "alive": True, "defeated": False, "ally": False, "in_battle": True, "has_statblock": True},
    {"id": "m2", "name": " Wolf ", "species": "", "ac": "x", "hp": True, "max_hp": None, "state": "captured",
     "alive": True, "defeated": True, "ally": True}]}


def test_parse_monsters_keeps_display_fields_only():
    parsed = sgc.parse_monsters(MONSTERS)
    assert parsed["live"] is True and parsed["truncated"] is False
    assert parsed["monsters"] == [
        {"name": "Goblin 1", "species": "goblin", "ac": 15, "hp": 4, "max_hp": 7, "temp_hp": 0, "state": "alive",
         "defeated": False, "ally": False, "in_battle": True},
        {"name": "Wolf", "species": None, "ac": None, "hp": None, "max_hp": None, "temp_hp": None, "state": "captured",
         "defeated": True, "ally": True, "in_battle": False}]
    assert sgc.parse_monsters({"monsters": [{"name": "x", "defeated": True}]})["monsters"][0]["state"] == "defeated"
    many = sgc.parse_monsters({"monsters": [{"name": "x"}] * (sgc.MAX_MONSTERS + 1)})
    assert many["truncated"] is True and len(many["monsters"]) == sgc.MAX_MONSTERS
    for bad in ([], {"monsters": "x"}, {"monsters": [{"name": ""}]}, {"monsters": [3]}):
        with pytest.raises(sgc.ConnectionError_, match="invalid monster list"):
            sgc.parse_monsters(bad)


def test_setup_monsters_request():
    opener = PostFactory(MONSTERS)
    assert sgc.setup_monsters(sgc.Token(ORIGIN, TOKEN), "7", "guard room/1", opener)["live"] is True
    assert opener.requests[0].full_url == f"{ORIGIN}/api/integration/v1/campaigns/7/setups/guard%20room%2F1/monsters"
    assert opener.requests[0].get_method() == "GET"


def test_monster_cache_ttls_errors_and_forget():
    now = [0.0]
    cache = sgc.MonsterCache(clock=lambda: now[0])
    token, calls = sgc.Token(ORIGIN, TOKEN), []

    def fetch(token, sg_id, setup):
        calls.append(setup)
        if setup == "bad":
            raise sgc.ConnectionError_("Scrying Glass: setup gone", "error", "setup_not_found")
        return {"live": setup == "live", "truncated": False, "monsters": []}
    for setup in ("live", "saved"):
        cache.get(1, token, "7", setup, fetch)
        cache.get(1, token, "7", setup, fetch)
    assert calls == ["live", "saved"]
    now[0] += sgc.LIVE_TTL
    cache.get(1, token, "7", "live", fetch); cache.get(1, token, "7", "saved", fetch)
    assert calls == ["live", "saved", "live"]
    now[0] += sgc.SAVED_TTL
    cache.get(1, token, "7", "saved", fetch)
    assert calls[-1] == "saved"
    for _ in range(2):
        with pytest.raises(sgc.ConnectionError_, match="setup gone"):
            cache.get(1, token, "7", "bad", fetch)
    assert calls.count("bad") == 1
    cache.forget(1)
    cache.get(1, token, "7", "saved", fetch)
    assert calls.count("saved") == 3


def test_monsters_for_reports_each_setup(monkeypatch):
    monkeypatch.setattr(sgc, "monsters", sgc.MonsterCache())

    def fetch(token, sg_id, setup):
        if setup == "gone":
            raise sgc.ConnectionError_("Scrying Glass: setup gone", "error")
        return {"live": False, "truncated": False, "monsters": [{"name": setup}]}
    assert sgc.monsters_for(1, sgc.Token(ORIGIN, TOKEN), "7", ["a", "gone"], fetch) == [
        {"name": "a", "live": False, "truncated": False, "monsters": [{"name": "a"}]},
        {"name": "gone", "error": "Scrying Glass: setup gone"}]


def test_forget_campaign_clears_setups_and_monsters(monkeypatch):
    seen = []
    monkeypatch.setattr(sgc.cache, "forget", lambda cid: seen.append(("setups", cid)))
    monkeypatch.setattr(sgc.monsters, "forget", lambda cid: seen.append(("monsters", cid)))
    sgc.forget_campaign(4)
    assert seen == [("setups", 4), ("monsters", 4)]



def test_create_setup_without_display_name_falls_back_and_422_is_shown():
    older = PostFactory({"created": True, "name": "04-silent-room"})
    assert sgc.create_setup(sgc.Token(ORIGIN, TOKEN), "7", "04 Silent Room", older) == (True, "04-silent-room", "04-silent-room")
    invalid = PostFactory(status=422, error={"error": "invalid_name", "message": "A setup name needs letters or digits."})
    with pytest.raises(sgc.ConnectionError_) as exc:
        sgc.create_setup(sgc.Token(ORIGIN, TOKEN), "7", "!!!", invalid)
    assert str(exc.value) == "Scrying Glass: A setup name needs letters or digits." and exc.value.code == "invalid_name"


def test_display_names_ride_along_but_are_never_matched():
    from looking_glass.services import scrying_glass as sg
    from looking_glass.services.scrying_glass_matches import expand_matches
    payload = {"id": "2", "name": "Curse of Strahd", "setups": [
        {"id": "7", "name": "04-silent-room", "display_name": "Silent Room  (old wing)"},
        {"id": "8", "name": "04-silent-room-reinforcements", "display_name": "04-silent-room-reinforcements"},
        {"id": "9", "name": "silent-room-old-wing", "display_name": "04 Silent Room"}]}
    names = sgc.parse_setups(payload)
    assert names == ["04-silent-room", "04-silent-room-reinforcements", "silent-room-old-wing"]
    assert names.display_names == {"04-silent-room": "Silent Room (old wing)", "silent-room-old-wing": "04 Silent Room"}
    sgc.cache.forget(901)
    row = {"campaign_id": 901, "sg_campaign_id": "2"}
    catalog, _ = sgc.catalog(sgc.Token(ORIGIN, TOKEN), row, "LG campaign", fetch=lambda token, sg_id: names)
    result = expand_matches(sg.match_catalog(catalog, "LG campaign", "04 Silent Room"), catalog)
    # Matched on setup names only: the setup whose display name equals the room name does not match.
    assert result["setup_names"] == ["04-silent-room", "04-silent-room-reinforcements"]
    assert result["setup_display_names"] == {"04-silent-room": "Silent Room (old wing)"}
    assert result["message"] == "2 matching battle setups found."
    single = expand_matches(sg.match_catalog(catalog, "LG campaign", "Silent Room Old Wing"), catalog)
    assert single["message"] == "Matching battle setup found: 04 Silent Room."


def test_older_scrying_glass_without_display_names_still_works():
    from looking_glass.services import scrying_glass as sg
    from looking_glass.services.scrying_glass_matches import expand_matches
    names = sgc.parse_setups({"setups": [{"id": "7", "name": "04-silent-room"}, "05-crypt"]})
    assert names == ["04-silent-room", "05-crypt"] and names.display_names == {}
    sgc.cache.forget(902)
    catalog, _ = sgc.catalog(sgc.Token(ORIGIN, TOKEN), {"campaign_id": 902, "sg_campaign_id": "2"}, "C", fetch=lambda token, sg_id: names)
    assert "setup_display_names" not in catalog["campaigns"][0]
    result = expand_matches(sg.match_catalog(catalog, "C", "04 Silent Room"), catalog)
    assert result["matched"] and "setup_display_names" not in result
    assert result["message"] == "Matching battle setup found: 04-silent-room."
    # The session-based account lookup: setup_display_names is optional, malformed entries are ignored.
    account = {"campaigns": [{"id": 3, "name": "C", "setups": ["04-silent-room"],
                              "setup_display_names": {"04-silent-room": "04 Silent Room", "x": 5}}]}
    result = expand_matches(sg.match_catalog(account, "C", "04 Silent Room"), account)
    assert result["setup_display_names"] == {"04-silent-room": "04 Silent Room"}
    account["campaigns"][0]["setup_display_names"] = {"04-silent-room": 7}
    assert "setup_display_names" not in expand_matches(sg.match_catalog(account, "C", "04 Silent Room"), account)


def test_monster_list_keeps_the_setup_display_name():
    assert sgc.parse_monsters({"monsters": [], "setup_display_name": " 04  Silent Room "})["display_name"] == "04 Silent Room"
    assert sgc.parse_monsters({"monsters": []})["display_name"] is None
