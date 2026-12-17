"""Battle history of a linked Scrying Glass campaign: cleared rooms (I12) and encounter history (I13).

Read through the campaign token (``GET /api/integration/v1/campaigns/{id}/battles``,
newest first). Cleared state is always derived from this history; Looking Glass
stores only the DM's dismissal of a marker for one battle.

"Cleared" is Scrying Glass's own verdict: at least one foe took part and every
foe still hostile at the end is defeated or captured (turned foes count as
overcome). A room's battles are those whose setup name, at battle time or now,
is the room's slug or the slug followed by ``-`` and a suffix (the same rule as
the setup lookup).
"""
import hashlib
import json
import threading
import time
from urllib.parse import quote, urlencode
from urllib.request import build_opener

from . import scrying_glass_connection as sgc

OUTCOMES = ("cleared", "ended", "interrupted", "running")
PAGE_SIZE = 50                # Scrying Glass's maximum per page
MAX_PAGES = 4                 # at most 200 battles per campaign
MAX_FOES = 200
HISTORY_TTL = 60              # the change feed forgets it sooner on battle events
FAILURE_TTL = 15
MAX_ENTRIES = 64


def _opt_text(value, limit=200):
    return value.strip()[:limit] if isinstance(value, str) and value.strip() else None


def _opt_int(value):
    return value if isinstance(value, int) and not isinstance(value, bool) and 0 <= value < 10**9 else None


def _invalid():
    return sgc.ConnectionError_("Scrying Glass returned an invalid battle history.", "error")


def parse_battles(payload):
    """(battles, next cursor or None, notes) from one page."""
    if not isinstance(payload, dict) or not isinstance(payload.get("battles"), list):
        raise _invalid()
    battles = []
    for item in payload["battles"]:
        if not isinstance(item, dict):
            raise _invalid()
        battle_id = item.get("battle_id")
        if isinstance(battle_id, bool) or not isinstance(battle_id, (str, int)) or not str(battle_id).strip() \
                or len(str(battle_id)) > 100:
            raise _invalid()
        foes = item.get("foes") if isinstance(item.get("foes"), list) else []
        battles.append({
            "battle_id": str(battle_id).strip(),
            "setup": _opt_text(item.get("setup")),
            "current_setup": _opt_text(item.get("current_setup")),
            "setup_display": sgc.display_text(item.get("current_setup_display_name")),
            "started_at": _opt_text(item.get("started_at"), 64),
            "ended_at": _opt_text(item.get("ended_at"), 64),
            "rounds": _opt_int(item.get("rounds")),
            "outcome": item.get("outcome") if item.get("outcome") in OUTCOMES else "unknown",
            "estimated": item.get("estimated") is True,
            "foes": [{"name": _opt_text(f.get("name")) or "?", "species": _opt_text(f.get("species")),
                      "state": _opt_text(f.get("state"), 40), "defeated": f.get("defeated") is True,
                      "xp": _opt_int(f.get("xp"))}
                     for f in foes[:MAX_FOES] if isinstance(f, dict)],
        })
    nxt = payload.get("next")
    cursor = None if nxt in (None, "") else sgc._cursor(nxt)
    notes = payload.get("notes")
    notes = [notes] if isinstance(notes, str) else notes if isinstance(notes, list) else []
    return battles, cursor, [n.strip()[:300] for n in notes if isinstance(n, str) and n.strip()][:5]


def campaign_battles(token, sg_campaign_id, cursor=None, opener_factory=build_opener):
    query = {"limit": PAGE_SIZE}
    if cursor is not None:
        query["cursor"] = cursor
    return parse_battles(sgc._request(
        token, f"{sgc.API}/campaigns/{quote(sg_campaign_id, safe='')}/battles?{urlencode(query)}", opener_factory))


def fetch_history(token, sg_campaign_id, fetch=None):
    """{"battles", "complete", "notes"}: up to MAX_PAGES pages, newest first, duplicates dropped."""
    fetch = fetch or campaign_battles
    battles, seen, notes, cursor = [], set(), [], None
    for _ in range(MAX_PAGES):
        page, cursor, page_notes = fetch(token, sg_campaign_id, cursor)
        notes += [n for n in page_notes if n not in notes]
        for battle in page:
            if battle["battle_id"] not in seen:
                seen.add(battle["battle_id"])
                battles.append(battle)
        if cursor is None:
            return {"battles": battles, "complete": True, "notes": notes}
    return {"battles": battles, "complete": False, "notes": notes}


class HistoryCache:
    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.lock = threading.Lock()
        self.entries = {}

    def forget(self, campaign_id):
        with self.lock:
            self.entries = {k: v for k, v in self.entries.items() if k[0] != campaign_id}

    def get(self, campaign_id, token, sg_campaign_id, fetch=None):
        key = (campaign_id, hashlib.sha256(json.dumps([token.origin, token.value, sg_campaign_id]).encode()).hexdigest())
        with self.lock:
            now = self.clock()
            self.entries = {k: v for k, v in self.entries.items() if v[0] > now}
            entry = self.entries.get(key)
        if entry is None:
            try:
                entry = (self.clock() + HISTORY_TTL, fetch_history(token, sg_campaign_id, fetch), None)
            except sgc.ConnectionError_ as exc:
                entry = (self.clock() + FAILURE_TTL, None, (str(exc), exc.status, exc.code))
            with self.lock:
                if len(self.entries) >= MAX_ENTRIES:
                    del self.entries[next(iter(self.entries))]
                self.entries[key] = entry
        if entry[2] is not None:
            raise sgc.ConnectionError_(*entry[2])
        return entry[1]


history = HistoryCache()


def matches(name, slug):
    return bool(name) and bool(slug) and (name == slug or (name.startswith(slug + "-") and len(name) > len(slug) + 1))


def room_battles(battles, slug):
    return [b for b in battles if matches(b["current_setup"], slug) or matches(b["setup"], slug)]


def room_state(battles, slug, dismissed=None):
    """Cleared marker of a room: its latest battle ended cleared and the DM did not remove it for that battle."""
    own = room_battles(battles, slug)
    latest = own[0] if own else None
    cleared = bool(latest and latest["outcome"] == "cleared")
    return {"battles": own, "latest_battle_id": latest["battle_id"] if latest else None,
            "cleared": cleared and latest["battle_id"] != dismissed,
            "dismissed": cleared and latest["battle_id"] == dismissed,
            "running": bool(latest and latest["outcome"] == "running")}


# ------------------------------------------------------------------ dismissals

def dismissals(conn, campaign_id):
    return {r["room_slug"]: r["battle_id"] for r in conn.execute(
        "SELECT room_slug, battle_id FROM scrying_glass_cleared_dismissals WHERE campaign_id=?", (campaign_id,))}


def dismiss(conn, campaign_id, slug, battle_id, user_id):
    conn.execute("INSERT INTO scrying_glass_cleared_dismissals(campaign_id,room_slug,battle_id,dismissed_by) "
                 "VALUES(?,?,?,?) ON CONFLICT(campaign_id,room_slug) DO UPDATE SET battle_id=excluded.battle_id,"
                 "dismissed_by=excluded.dismissed_by,dismissed_at=datetime('now')",
                 (campaign_id, slug, battle_id, user_id))


def undismiss(conn, campaign_id, slug):
    conn.execute("DELETE FROM scrying_glass_cleared_dismissals WHERE campaign_id=? AND room_slug=?", (campaign_id, slug))


def cleared_names(conn_result, room_names):
    """Names of rooms whose cleared marker shows, from ``linked_history`` results; empty when unavailable."""
    data, dismissed = conn_result
    if data is None:
        return frozenset()
    from .scrying_glass import setup_slug
    return frozenset(name for name in room_names
                     if room_state(data["battles"], setup_slug(name), dismissed.get(setup_slug(name)))["cleared"])


def linked(conn, raw, campaign_id):
    """(token, sg_campaign_id, dismissals) for a campaign-token connection, or None. Reads only the DB."""
    try:
        token, row = sgc.token_for(conn, raw, campaign_id)
    except sgc.ConnectionError_:
        return None
    if token is None:
        return None
    return token, row["sg_campaign_id"], dismissals(conn, campaign_id)


def history_for(campaign_id, link):
    """(history or None, dismissals) after the DB connection is closed; failures give None (markers just hide)."""
    if link is None:
        return None, {}
    token, sg_campaign_id, dismissed = link
    try:
        return history.get(campaign_id, token, sg_campaign_id), dismissed
    except sgc.ConnectionError_:
        return None, dismissed
