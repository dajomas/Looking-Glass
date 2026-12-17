"""Per-campaign Scrying Glass connections with campaign tokens (I14).

A DM pastes a campaign token created in Scrying Glass. Looking Glass asks
Scrying Glass which campaign the token belongs to (``whoami``) and stores the
token, encrypted, with that campaign's stable ID. The token is never sent to a
browser, logged, or copied into backups, campaign copies or checkpoints; those
keep only a *hint* (origin, campaign ID and name) and need a new token.

Scrying Glass integration API v1, as published by the Scrying Glass project
(``docs/todo/024-scrying-glass-integration-api-2026-12-15.md``):

* ``GET /api/integration/v1/whoami`` →
  ``{"api_version": "v1", "token": {"id", "name", "scopes", "expires_at"}, "campaign": {"id", "name"}}``
* ``GET /api/integration/v1/campaigns/{id}`` →
  ``{"id", "name", "active", "active_setup", "battle_running", "revision", "setups": [{"id", "name"}]}``
* Errors: ``{"error": code, "message": text}``; the message is written for the DM.
"""
import hashlib
import json
import math
import re
import socket
import threading
import time
from dataclasses import dataclass, field
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, build_opener, ProxyHandler

from . import scrying_glass as sg, secret_box

API = "/api/integration/v1"
MAX_TOKEN_LENGTH = 512
SCOPES = ("read", "write")
SUCCESS_TTL = 60
FAILURE_TTL = 30
MAX_ENTRIES = 64

STATUS_LABELS = {
    "ok": "Connected",
    "rejected": "Token rejected",
    "forbidden": "Permission missing",
    "unreachable": "Scrying Glass unreachable",
    "error": "Connection error",
}


class ConnectionError_(Exception):
    """Safe message for the admin UI; ``status`` is one of STATUS_LABELS, ``code`` Scrying Glass's error code."""

    def __init__(self, message, status="error", code=""):
        super().__init__(message)
        self.status = status
        self.code = code


_STATUS_BY_CODE = {401: "rejected", 403: "forbidden", 429: "unreachable"}
_MAX_ERROR_BODY = 4096


def _error_body(exc, token):
    """(code, message) from a Scrying Glass JSON error, or None. Bounded, single line, never echoing the token."""
    try:
        raw = exc.read(_MAX_ERROR_BODY + 1)
        if len(raw) > _MAX_ERROR_BODY:
            return None
        body = json.loads(raw)
    except (OSError, ValueError, UnicodeError, AttributeError):
        return None
    if not isinstance(body, dict) or not isinstance(body.get("message"), str):
        return None
    message = " ".join(body["message"].split())[:300]
    code = body.get("error") if isinstance(body.get("error"), str) else ""
    if not message or token.value in message or "sgc_" in message:
        return None
    return re.sub(r"[^a-z0-9_]", "", code.lower())[:60], message


@dataclass(frozen=True)
class Token:
    origin: str
    value: str = field(repr=False)
    timeout: float = 5.0


@dataclass(frozen=True)
class Identity:
    campaign_id: str
    campaign_name: str
    token_name: str
    scopes: tuple
    expires_at: str | None


# --------------------------------------------------------------- configuration

def settings(raw):
    return sg.connection_settings(raw)


def availability(raw):
    """(available, reason). Connecting needs allowed origins and an encryption key."""
    conf = settings(raw)
    if not conf.origins:
        return False, ("No Scrying Glass address is allowed for campaign connections. The server operator "
                       "lists them in scrying_glass.connection_origins in config.yaml.")
    try:
        box = secret_box.from_environment(conf.secret_key_env)
    except secret_box.SecretBoxError as exc:
        return False, f"The server's token encryption key is invalid ({conf.secret_key_env}): {exc}"
    if box is None:
        return False, (f"The server process has no token encryption key: the environment variable "
                       f"{conf.secret_key_env} is not set (or empty) for the running server. The server operator "
                       f"sets it, at least {secret_box.MIN_KEY_LENGTH} characters, in the environment that starts "
                       f"Looking Glass (exported in that shell, or the service's environment file) and restarts it.")
    return True, ""


def _box(raw):
    conf = settings(raw)
    box = secret_box.from_environment(conf.secret_key_env)
    if box is None:
        raise ConnectionError_(f"The server has no token encryption key ({conf.secret_key_env}).")
    return box


def check_token_text(value):
    if not isinstance(value, str):
        raise ConnectionError_("Paste the campaign token created in Scrying Glass.")
    value = value.strip()
    if not value or len(value) > MAX_TOKEN_LENGTH or not re.fullmatch(r"[\x21-\x7e]+", value):
        raise ConnectionError_("That does not look like a Scrying Glass campaign token. Paste it again, "
                               "without spaces or line breaks.")
    return value


def allowed_origin(raw, origin):
    conf = settings(raw)
    try:
        canonical = sg.normalize_origin(origin)
    except sg.LookupError as exc:
        raise ConnectionError_(str(exc)) from None
    if canonical not in conf.origins:
        raise ConnectionError_("This Scrying Glass address is not allowed by the server configuration.")
    return canonical


# ---------------------------------------------------------------------- client

def _request(token, path, opener_factory=build_opener, body=None):
    # No environment proxies and no redirects (urllib only follows 3xx through
    # HTTPRedirectHandler, which NoRedirects disables); TLS verification stays on.
    opener = opener_factory(ProxyHandler({}), sg.NoRedirects())
    headers = {"Accept": "application/json", "Authorization": f"Bearer {token.value}"}
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    request = Request(token.origin + path, data=data, headers=headers, method="POST" if body is not None else "GET")
    try:
        with opener.open(request, timeout=token.timeout) as response:
            raw = response.read(sg.MAX_RESPONSE + 1)
    except HTTPError as exc:
        code = exc.code
        upstream = _error_body(exc, token)
        exc.close()
        if upstream is not None:
            # Scrying Glass writes these messages for the DM: {"error": code, "message": text}.
            raise ConnectionError_(f"Scrying Glass: {upstream[1]}", _STATUS_BY_CODE.get(code, "error"),
                                   upstream[0]) from None
        if code == 401:
            raise ConnectionError_("Scrying Glass rejected the token: it was revoked, expired or mistyped. "
                                   "Create a new campaign token in Scrying Glass and connect again.", "rejected") from None
        if code == 403:
            raise ConnectionError_("The campaign token does not allow this. Check its permissions in Scrying Glass.",
                                   "forbidden") from None
        if code == 404:
            raise ConnectionError_("Scrying Glass does not know this campaign (any more), or it does not offer "
                                   "the integration API yet.", "error") from None
        if code == 429:
            raise ConnectionError_("Scrying Glass is limiting requests. Try again in a moment.", "unreachable") from None
        if 300 <= code < 400:
            raise ConnectionError_("Scrying Glass answered with a redirect. Check the address (http or https, port).",
                                   "error") from None
        raise ConnectionError_(f"Scrying Glass returned HTTP {code}.", "error") from None
    except (URLError, TimeoutError, socket.timeout, OSError):
        raise ConnectionError_("Cannot reach Scrying Glass. Check the address, port, TLS and that the server runs.",
                               "unreachable") from None
    if len(raw) > sg.MAX_RESPONSE:
        raise ConnectionError_("Scrying Glass sent more than the 2 MiB safety limit.", "error")
    try:
        return json.loads(raw)
    except (ValueError, UnicodeError):
        raise ConnectionError_("Scrying Glass returned an invalid answer.", "error") from None


def _text(value, limit=200):
    if isinstance(value, (int,)) and not isinstance(value, bool):
        value = str(value)
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ConnectionError_("Scrying Glass returned an invalid answer.", "error")
    return value.strip()


def parse_identity(payload):
    if not isinstance(payload, dict) or not isinstance(payload.get("campaign"), dict):
        raise ConnectionError_("Scrying Glass returned an invalid answer.", "error")
    campaign = payload["campaign"]
    token = payload.get("token") if isinstance(payload.get("token"), dict) else {}
    scopes = token.get("scopes", payload.get("scopes", []))
    if not isinstance(scopes, list) or any(not isinstance(s, str) for s in scopes):
        raise ConnectionError_("Scrying Glass returned an invalid answer.", "error")
    expires = token.get("expires_at")
    if expires is not None and (not isinstance(expires, str) or len(expires) > 64):
        raise ConnectionError_("Scrying Glass returned an invalid answer.", "error")
    name = token.get("name", "")
    if not isinstance(name, str):
        raise ConnectionError_("Scrying Glass returned an invalid answer.", "error")
    return Identity(_text(campaign.get("id"), 100), _text(campaign.get("name")), name.strip()[:200],
                    tuple(sorted({s for s in scopes if s in SCOPES})), expires)


class SetupNames(list):
    """Setup names (used for matching) with ``display_names``: {setup name: display name}, only where they differ."""

    def __init__(self, names=(), display_names=None):
        super().__init__(names)
        self.display_names = dict(display_names or {})


def display_text(value, limit=100):
    """A Scrying Glass display name: whitespace runs collapsed, at most 100 characters; None when empty."""
    if not isinstance(value, str):
        return None
    text = " ".join(value.split())[:limit]
    return text or None


def parse_setups(payload):
    """Setup names of ``GET .../campaigns/{id}``; display names (SG-TODO-046) ride along, never used to match."""
    if not isinstance(payload, dict) or not isinstance(payload.get("setups"), list):
        raise ConnectionError_("Scrying Glass returned an invalid campaign.", "error")
    names, displays = [], {}
    for item in payload["setups"]:
        name = item.get("name") if isinstance(item, dict) else item
        if not isinstance(name, str):
            raise ConnectionError_("Scrying Glass returned an invalid campaign.", "error")
        names.append(name)
        display = display_text(item.get("display_name")) if isinstance(item, dict) else None
        if display and display != name:
            displays[name] = display
    return SetupNames(names, displays)


def whoami(token, opener_factory=build_opener):
    identity = parse_identity(_request(token, f"{API}/whoami", opener_factory))
    if "read" not in identity.scopes:
        raise ConnectionError_("The campaign token has no read permission.", "forbidden")
    return identity


def campaign_setups(token, sg_campaign_id, opener_factory=build_opener):
    return parse_setups(_request(token, f"{API}/campaigns/{quote(sg_campaign_id, safe='')}", opener_factory))


def create_setup(token, sg_campaign_id, name, opener_factory=build_opener):
    """Create an empty battle setup unless one with this setup name exists (I9). Returns (created, name, display name).

    ``name`` is the room's name as the DM wrote it: Scrying Glass derives the setup
    name with the same slug rule and keeps the typed name as the display name of a
    new setup. ``if_absent`` makes a repeated click harmless: Scrying Glass answers
    200 with ``"created": false`` and leaves the existing setup as it is. It never
    changes the active campaign, the loaded setup, a running battle or the Client
    Display.
    """
    payload = _request(token, f"{API}/campaigns/{quote(sg_campaign_id, safe='')}/setups", opener_factory,
                       {"name": name, "if_absent": True})
    if not isinstance(payload, dict) or not isinstance(payload.get("created"), bool):
        raise ConnectionError_("Scrying Glass returned an invalid answer.", "error")
    setup = _text(payload.get("name"), 200)
    return payload["created"], setup, display_text(payload.get("display_name")) or setup


def writable(row):
    """Whether a stored connection's token may create things in Scrying Glass."""
    try:
        return row is not None and "write" in json.loads(row["scopes"])
    except (TypeError, ValueError):
        return False


# --------------------------------------------------------------------- storage

def get(conn, campaign_id):
    return conn.execute("SELECT * FROM scrying_glass_connections WHERE campaign_id=?", (campaign_id,)).fetchone()


def public(row):
    """Connection details safe for templates: never the token or its ciphertext."""
    if row is None:
        return None
    return {"origin": row["origin"], "campaign_id": row["sg_campaign_id"], "campaign_name": row["sg_campaign_name"],
            "token_name": row["token_name"], "scopes": json.loads(row["scopes"]), "expires_at": row["expires_at"],
            "connected_at": row["connected_at"], "checked_at": row["checked_at"], "status": row["status"],
            "status_label": STATUS_LABELS.get(row["status"], row["status"]), "message": row["message"]}


def save(conn, raw, campaign_id, origin, token_value, identity, user_id):
    """Store (or replace) the connection; caller owns the write transaction."""
    cipher = _box(raw).encrypt(token_value)
    conn.execute(
        "INSERT INTO scrying_glass_connections(campaign_id,origin,token_cipher,sg_campaign_id,sg_campaign_name,"
        "token_name,scopes,expires_at,connected_by,connected_at,checked_at,status,message) "
        "VALUES(?,?,?,?,?,?,?,?,?,datetime('now'),datetime('now'),'ok','') "
        "ON CONFLICT(campaign_id) DO UPDATE SET origin=excluded.origin,token_cipher=excluded.token_cipher,"
        "sg_campaign_id=excluded.sg_campaign_id,sg_campaign_name=excluded.sg_campaign_name,"
        "token_name=excluded.token_name,scopes=excluded.scopes,expires_at=excluded.expires_at,"
        "connected_by=excluded.connected_by,connected_at=excluded.connected_at,checked_at=excluded.checked_at,"
        "status='ok',message=''",
        (campaign_id, origin, cipher, identity.campaign_id, identity.campaign_name, identity.token_name,
         json.dumps(list(identity.scopes)), identity.expires_at, user_id))
    conn.execute("UPDATE campaigns SET scrying_glass_hint=NULL WHERE id=?", (campaign_id,))
    forget_campaign(campaign_id)


def record_check(conn, campaign_id, status, message="", identity=None):
    if identity is not None:
        conn.execute("UPDATE scrying_glass_connections SET checked_at=datetime('now'),status=?,message=?,"
                     "sg_campaign_name=?,token_name=?,scopes=?,expires_at=? WHERE campaign_id=?",
                     (status, message[:500], identity.campaign_name, identity.token_name,
                      json.dumps(list(identity.scopes)), identity.expires_at, campaign_id))
    else:
        conn.execute("UPDATE scrying_glass_connections SET checked_at=datetime('now'),status=?,message=? "
                     "WHERE campaign_id=?", (status, message[:500], campaign_id))


def delete(conn, campaign_id):
    removed = conn.execute("DELETE FROM scrying_glass_connections WHERE campaign_id=?", (campaign_id,)).rowcount
    forget_campaign(campaign_id)
    watcher.forget(campaign_id)
    return bool(removed)


def token_for(conn, raw, campaign_id):
    """Decrypted Token for an outbound call, or None when the campaign is not connected."""
    row = get(conn, campaign_id)
    if row is None:
        return None, None
    try:
        value = _box(raw).decrypt(row["token_cipher"])
    except secret_box.SecretBoxError as exc:
        raise ConnectionError_(str(exc), "error") from None
    return Token(row["origin"], value, settings(raw).timeout), row


# ---------------------------------------------------------------------- hints

def hint_of(conn, campaign_id):
    """What a backup or copy may carry instead of the token: origin, ID and name only."""
    row = get(conn, campaign_id)
    if row is not None:
        return {"origin": row["origin"], "campaign_id": row["sg_campaign_id"], "campaign_name": row["sg_campaign_name"]}
    campaign = conn.execute("SELECT scrying_glass_hint FROM campaigns WHERE id=?", (campaign_id,)).fetchone()
    if campaign is None or not campaign[0]:
        return None
    try:
        return validate_hint(json.loads(campaign[0]))
    except (ValueError, ConnectionError_):
        return None


def validate_hint(value):
    if value is None:
        return None
    if not isinstance(value, dict) or set(value) != {"origin", "campaign_id", "campaign_name"}:
        raise ValueError("Invalid Scrying Glass connection hint")
    try:
        origin = sg.normalize_origin(value["origin"])
        return {"origin": origin, "campaign_id": _text(value["campaign_id"], 100),
                "campaign_name": _text(value["campaign_name"])}
    except (sg.LookupError, ConnectionError_):
        raise ValueError("Invalid Scrying Glass connection hint") from None


def set_hint(conn, campaign_id, hint):
    """Store a hint for a campaign that is not connected (restored backups, copies)."""
    if get(conn, campaign_id) is not None:
        return  # a connected campaign keeps its own connection
    conn.execute("UPDATE campaigns SET scrying_glass_hint=? WHERE id=?",
                 (json.dumps(hint) if hint else None, campaign_id))


def hint(conn, campaign_id):
    campaign = conn.execute("SELECT scrying_glass_hint FROM campaigns WHERE id=?", (campaign_id,)).fetchone()
    if campaign is None or not campaign[0]:
        return None
    try:
        return validate_hint(json.loads(campaign[0]))
    except ValueError:
        return None


# ------------------------------------------------------------- catalog adapter

class CampaignCache:
    """Bounded per-campaign cache of the linked campaign's setup names."""

    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.lock = threading.Lock()
        self.entries = {}

    def forget(self, campaign_id):
        with self.lock:
            self.entries = {k: v for k, v in self.entries.items() if k[0] != campaign_id}

    def setups(self, campaign_id, token, sg_campaign_id, fetch=None):
        key = (campaign_id, hashlib.sha256(json.dumps([token.origin, token.value, sg_campaign_id]).encode()).hexdigest())
        with self.lock:
            now = self.clock()
            self.entries = {k: v for k, v in self.entries.items() if v[0] > now}
            entry = self.entries.get(key)
            if entry is None:
                try:
                    entry = (self.clock() + SUCCESS_TTL, (fetch or campaign_setups)(token, sg_campaign_id), None, "")
                except ConnectionError_ as exc:
                    entry = (self.clock() + FAILURE_TTL, None, str(exc), exc.status)
                if len(self.entries) >= MAX_ENTRIES:
                    del self.entries[next(iter(self.entries))]
                self.entries[key] = entry
            if entry[2] is not None:
                raise ConnectionError_(entry[2], entry[3])
            return entry[1], max(1, math.ceil(entry[0] - self.clock()))


cache = CampaignCache()


def catalog(token, row, campaign_name, fetch=None):
    """(payload, ttl) in the shape of the account catalog, so the existing matchers apply unchanged.

    The linked campaign is presented under the Looking Glass campaign's name: the
    link is by ID, so renaming either campaign does not break matching.
    """
    try:
        names, ttl = cache.setups(row["campaign_id"], token, row["sg_campaign_id"], fetch)
    except ConnectionError_ as exc:
        raise sg.LookupError(str(exc)) from None
    campaign = {"id": row["sg_campaign_id"], "name": campaign_name, "setups": list(names)}
    displays = getattr(names, "display_names", None)
    if displays:  # same key as Scrying Glass's session lookup
        campaign["setup_display_names"] = dict(displays)
    return {"campaigns": [campaign]}, ttl


# -------------------------------------------------------------------- monsters

MAX_MONSTERS = 2000          # Scrying Glass's own limit per setup
LIVE_TTL = 15                # values of the setup loaded in Scrying Glass change during play
SAVED_TTL = 60
MAX_MONSTER_ENTRIES = 256


def _opt_text(value, limit=200):
    return value.strip()[:limit] if isinstance(value, str) and value.strip() else None


def _opt_int(value):
    return value if isinstance(value, int) and not isinstance(value, bool) and -10**6 < value < 10**6 else None


def parse_monsters(payload):
    """``GET .../setups/{name}/monsters`` → {"live", "truncated", "monsters": [...]}, read-only display fields."""
    if not isinstance(payload, dict) or not isinstance(payload.get("monsters"), list):
        raise ConnectionError_("Scrying Glass returned an invalid monster list.", "error")
    monsters = []
    for item in payload["monsters"][:MAX_MONSTERS]:
        if not isinstance(item, dict) or _opt_text(item.get("name")) is None:
            raise ConnectionError_("Scrying Glass returned an invalid monster list.", "error")
        defeated = item.get("defeated") is True
        monsters.append({
            "name": _opt_text(item["name"]), "species": _opt_text(item.get("species")),
            "ac": _opt_int(item.get("ac")), "hp": _opt_int(item.get("hp")),
            "max_hp": _opt_int(item.get("max_hp")), "temp_hp": _opt_int(item.get("temp_hp")),
            "state": _opt_text(item.get("state"), 40) or ("defeated" if defeated else "alive"),
            "defeated": defeated, "ally": item.get("ally") is True, "in_battle": item.get("in_battle") is True,
        })
    return {"live": payload.get("live") is True,
            "truncated": payload.get("truncated") is True or len(payload["monsters"]) > MAX_MONSTERS,
            "display_name": display_text(payload.get("setup_display_name")),
            "monsters": monsters}


def setup_monsters(token, sg_campaign_id, setup, opener_factory=build_opener):
    return parse_monsters(_request(
        token, f"{API}/campaigns/{quote(sg_campaign_id, safe='')}/setups/{quote(setup, safe='')}/monsters",
        opener_factory))


class MonsterCache:
    """Short-lived monster lists per (campaign, setup); live setups expire sooner."""

    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.lock = threading.Lock()
        self.entries = {}

    def forget(self, campaign_id):
        with self.lock:
            self.entries = {k: v for k, v in self.entries.items() if k[0] != campaign_id}

    def get(self, campaign_id, token, sg_campaign_id, setup, fetch=None):
        key = (campaign_id, hashlib.sha256(json.dumps([token.origin, token.value, sg_campaign_id, setup]).encode()).hexdigest())
        with self.lock:
            now = self.clock()
            self.entries = {k: v for k, v in self.entries.items() if v[0] > now}
            entry = self.entries.get(key)
        if entry is None:
            # Outside the lock: one slow setup must not hold up other campaigns.
            try:
                value = (fetch or setup_monsters)(token, sg_campaign_id, setup)
                entry = (self.clock() + (LIVE_TTL if value["live"] else SAVED_TTL), value, None)
            except ConnectionError_ as exc:
                entry = (self.clock() + FAILURE_TTL / 2, None, (str(exc), exc.status, exc.code))
            with self.lock:
                if len(self.entries) >= MAX_MONSTER_ENTRIES:
                    del self.entries[next(iter(self.entries))]
                self.entries[key] = entry
        if entry[2] is not None:
            raise ConnectionError_(*entry[2])
        return entry[1]


monsters = MonsterCache()


def monsters_for(campaign_id, token, sg_campaign_id, setups, fetch=None):
    """[{"name", "live", "truncated", "monsters"} or {"name", "error"}] for each setup name, in order."""
    out = []
    for name in setups:
        try:
            out.append({"name": name, **monsters.get(campaign_id, token, sg_campaign_id, name, fetch)})
        except ConnectionError_ as exc:
            out.append({"name": name, "error": str(exc)})
    return out


def forget_campaign(campaign_id):
    """Setups of a campaign changed: forget everything read about them."""
    cache.forget(campaign_id)
    monsters.forget(campaign_id)
    from .scrying_glass_history import history  # late: that module builds on this one
    history.forget(campaign_id)


# ---------------------------------------------------------------- change feed

POLL_SECONDS = 15
MAX_EVENT_PAGES = 5
# Event types after which the linked campaign's setups, monsters or battle history must be read again.
SETUP_EVENTS = frozenset({"setup-created", "setup-renamed", "setup-deleted",
                          "battle-started", "battle-ended", "history-changed", "checkpoint-restored"})


def _cursor(value):
    if isinstance(value, bool) or not isinstance(value, (str, int)) or len(str(value)) > 200:
        raise ConnectionError_("Scrying Glass returned an invalid answer.", "error")
    return str(value)


def parse_events(payload):
    """(event types, next cursor, more) from ``GET .../events``."""
    if not isinstance(payload, dict) or not isinstance(payload.get("events", []), list):
        raise ConnectionError_("Scrying Glass returned an invalid answer.", "error")
    types = []
    for event in payload.get("events", []):
        if not isinstance(event, dict) or not isinstance(event.get("type"), str):
            raise ConnectionError_("Scrying Glass returned an invalid answer.", "error")
        types.append(event["type"])
    return types, _cursor(payload.get("next")), payload.get("more") is True


def campaign_events(token, sg_campaign_id, after=None, opener_factory=build_opener):
    path = f"{API}/campaigns/{quote(sg_campaign_id, safe='')}/events"
    if after is not None:
        path += "?after=" + quote(after, safe="")
    return parse_events(_request(token, path, opener_factory))


class ChangeWatcher:
    """Follows each linked campaign's event feed, at most once per POLL_SECONDS.

    ``version`` goes up when setups or battles changed (or may have: an expired cursor), and
    the campaign's setup cache is forgotten then, so the next lookup reads the
    new list. Clients compare versions; the number has no meaning across restarts.
    """

    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.lock = threading.Lock()
        self.entries = {}  # (campaign_id, sg campaign, token hash) -> dict

    def forget(self, campaign_id):
        with self.lock:
            self.entries = {k: v for k, v in self.entries.items() if k[0] != campaign_id}

    def poll(self, campaign_id, token, sg_campaign_id, fetch=None):
        fetch = fetch or campaign_events
        key = (campaign_id, sg_campaign_id, hashlib.sha256(json.dumps([token.origin, token.value]).encode()).hexdigest())
        with self.lock:
            entry = self.entries.get(key)
            if entry is None:
                if len(self.entries) >= MAX_ENTRIES:
                    del self.entries[next(iter(self.entries))]
                entry = self.entries[key] = {"cursor": None, "version": 0, "due": 0.0, "error": None}
            if self.clock() < entry["due"]:
                if entry["error"]:
                    raise ConnectionError_(*entry["error"])
                return entry["version"]
            changed = False
            try:
                if entry["cursor"] is None:
                    # Without ``after`` Scrying Glass returns only the current cursor.
                    _, entry["cursor"], _ = fetch(token, sg_campaign_id, None)
                else:
                    for _ in range(MAX_EVENT_PAGES):
                        types, entry["cursor"], more = fetch(token, sg_campaign_id, entry["cursor"])
                        changed |= bool(SETUP_EVENTS.intersection(types))
                        if not more:
                            break
                    else:
                        changed = True  # more than we read: assume setups changed
                entry["error"] = None
            except ConnectionError_ as exc:
                if exc.code != "cursor_expired":
                    entry["due"] = self.clock() + POLL_SECONDS
                    entry["error"] = (str(exc), exc.status, exc.code)
                    raise
                # Events were dropped (410): start again from the current cursor.
                entry["cursor"], changed, entry["error"] = None, True, None
            entry["due"] = self.clock() + POLL_SECONDS
            if changed:
                entry["version"] += 1
                forget_campaign(campaign_id)
            return entry["version"]


watcher = ChangeWatcher()


def source_for(conn, raw, campaign_id, campaign_name):
    """Catalog function for a connected campaign (call it after closing ``conn``), or None.

    Reads and decrypts inside the caller's connection; the network call happens
    only when the returned function is called.
    """
    try:
        token, row = token_for(conn, raw, campaign_id)
    except ConnectionError_ as exc:
        message = str(exc)

        def broken():
            raise sg.LookupError(message)
        return broken
    if token is None:
        return None
    row = dict(row)
    return lambda: catalog(token, row, campaign_name)
