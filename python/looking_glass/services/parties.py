"""Split party (I18): up to three parties per campaign with their own fog.

A party is a number unique within its campaign (never reused) shown in one of
three colour slots. Fog steps carry the party they belong to (None: everyone);
``split`` and ``merge`` steps in every map's history tell the replay when a
party copies another's knowledge or absorbs it (see ``FogEngine.replay``).
Callers own transactions.
"""
from . import freehand

MAX_PARTIES = 3
# Coral, lavender, lime: apart from the amber double-reveal and cyan travel badges (I24).
SLOT_COLOURS = {1: "#ff6b6b", 2: "#b197fc", 3: "#8bd450"}
NAME_LIMIT = 40


def valid_step(row, scribes=True):
    """Party fields of a fog step are consistent (the fog_ops checks). Backups carry no
    scribe steps (``scribes`` False): they name players, who are not in backups."""
    op, party, source, scribe = row.get("op"), row.get("party"), row.get("source"), row.get("scribe")
    if any(v is not None and (type(v) is not int or v < 1) for v in (party, source, scribe)):
        return False
    if (op == "scribe") != (scribe is not None) or (op == "scribe" and not scribes):
        return False
    if op in ("split", "merge"):
        return party is not None and (op == "split" or source is not None)
    # I22: a stroke step carries a valid stroke, and only a stroke step carries one.
    stroke = row.get("stroke")
    if (op in ("erase", "paint")) != (stroke is not None):
        return False
    if stroke is not None:
        try:
            if freehand.parse(stroke) != stroke:
                return False
        except (ValueError, TypeError):
            return False
    return op == "scribe" or source is None


def validate_backup(value, fog_rows, scribes=False):
    """Normalize the ``parties`` part of a backup's campaign; None when the campaign was not split."""
    if not all(isinstance(r, dict) and valid_step(r, scribes) for r in fog_rows):
        raise ValueError("Invalid party fog step")
    if value is None:
        if any(r.get("party") is not None or r.get("source") is not None for r in fog_rows):
            raise ValueError("Fog steps name parties the backup does not define")
        return None
    # "shared_blank" and each party's "map" arrived with party views (schema 25); without
    # them the shared screen shows the map and every party is on the shared screen's map.
    if not isinstance(value, dict) or set(value) - {"shared_blank"} != {"active", "next", "list"} or (
            value.get("shared_blank", False) not in (True, False)):
        raise ValueError("Invalid backup parties")
    rows, seen_parties, seen_slots = value["list"], set(), set()
    if not isinstance(rows, list) or not 1 <= len(rows) <= MAX_PARTIES:
        raise ValueError("Invalid backup parties")
    out = []
    for row in rows:
        if (not isinstance(row, dict) or set(row) - {"map"} != {"party", "slot", "name", "labyrinth_size", "labyrinth_explored"}
                or not (row.get("map") is None or (type(row["map"]) is int and row["map"] >= 1))
                or type(row["party"]) is not int or row["party"] < 1 or row["party"] in seen_parties
                or row["slot"] not in (1, 2, 3) or row["slot"] in seen_slots
                or not isinstance(row["name"], str) or not 1 <= len(row["name"].strip()) <= NAME_LIMIT
                or not (row["labyrinth_size"] is None or (type(row["labyrinth_size"]) is int and 1 <= row["labyrinth_size"] <= 99))
                or row["labyrinth_explored"] not in (None, 0, 1)):
            raise ValueError("Invalid backup party")
        seen_parties.add(row["party"]); seen_slots.add(row["slot"])
        out.append(dict(row, name=row["name"].strip(), map=row.get("map")))
    used = {r.get(k) for r in fog_rows for k in ("party", "source")} - {None}
    if type(value["next"]) is not int or value["next"] <= max(seen_parties | used):
        raise ValueError("Invalid backup party counter")
    if value["active"] not in seen_parties:
        raise ValueError("Invalid backup active party")
    return {"active": value["active"], "next": value["next"], "list": out,
            "shared_blank": bool(value.get("shared_blank", False))}


def export(conn, campaign_id):
    """The ``parties`` part of a backup or checkpoint; None when the campaign is not split."""
    rows = [dict(r) for r in conn.execute(
        "SELECT party,slot,name,labyrinth_size,labyrinth_explored,map_id AS map FROM campaign_parties "
        "WHERE campaign_id=? ORDER BY slot", (campaign_id,))]
    if not rows:
        return None
    campaign = conn.execute("SELECT active_party,next_party,shared_blank FROM campaigns WHERE id=?", (campaign_id,)).fetchone()
    return {"active": campaign["active_party"], "next": campaign["next_party"], "list": rows,
            "shared_blank": bool(campaign["shared_blank"])}


def replace(conn, campaign_id, value, remap=None):
    """Store a validated ``parties`` part (from a backup or checkpoint), replacing the current one.

    Parties that stay keep their members (player assignments are not part of backups or
    checkpoints). ``remap`` turns a backup's map ids into this campaign's; a map that is
    missing, or not of this campaign, becomes the shared screen's map.
    """
    if value is None:
        conn.execute("DELETE FROM campaign_parties WHERE campaign_id=?", (campaign_id,))
        conn.execute("UPDATE campaigns SET active_party=NULL,next_party=1,shared_blank=0 WHERE id=?", (campaign_id,))
        return
    keep = [row["party"] for row in value["list"]]
    conn.execute(f"DELETE FROM campaign_parties WHERE campaign_id=? AND party NOT IN ({','.join('?' * len(keep))})",
                 (campaign_id, *keep))
    own = set(_map_ids(conn, campaign_id))
    shared = conn.execute("SELECT active_map_id FROM campaigns WHERE id=?", (campaign_id,)).fetchone()[0]
    for row in value["list"]:
        map_id = remap(row["map"]) if remap and row["map"] is not None else row["map"]
        if map_id not in own:
            map_id = shared
        conn.execute("DELETE FROM campaign_parties WHERE campaign_id=? AND slot=? AND party<>?",
                     (campaign_id, row["slot"], row["party"]))
        conn.execute("INSERT INTO campaign_parties(campaign_id,party,slot,name,labyrinth_size,labyrinth_explored,map_id) "
                     "VALUES(?,?,?,?,?,?,?) ON CONFLICT(campaign_id,party) DO UPDATE SET slot=excluded.slot,"
                     "name=excluded.name,labyrinth_size=excluded.labyrinth_size,"
                     "labyrinth_explored=excluded.labyrinth_explored,map_id=excluded.map_id",
                     (campaign_id, row["party"], row["slot"], row["name"], row["labyrinth_size"],
                      row["labyrinth_explored"], map_id))
    # Not through the trigger: the active party's map is set above, the shared screen's stays.
    conn.execute("UPDATE campaigns SET active_party=?,next_party=?,shared_blank=? WHERE id=?",
                 (value["active"], value["next"], int(value["shared_blank"]), campaign_id))


# --------------------------------------------------------------- DM actions
def _rows(conn, campaign_id):
    return [dict(r) for r in conn.execute(
        "SELECT p.party,p.slot,p.name,p.labyrinth_size,p.labyrinth_explored,p.map_id,m.name AS map_name "
        "FROM campaign_parties p LEFT JOIN maps m ON m.id=p.map_id "
        "WHERE p.campaign_id=? ORDER BY p.slot", (campaign_id,))]


def _map_ids(conn, campaign_id):
    return [r[0] for r in conn.execute("SELECT id FROM maps WHERE campaign_id=? ORDER BY id", (campaign_id,))]


def _record(conn, campaign_id, op, party, source, user_id):
    """Write a split or merge step into every map's history and refresh every map."""
    maps = _map_ids(conn, campaign_id)
    for map_id in maps:
        conn.execute("INSERT INTO fog_ops(map_id,op,x,y,created_by,party,source) VALUES(?,?,NULL,NULL,?,?,?)",
                     (map_id, op, user_id, party, source))
    _refresh(conn, campaign_id)
    return maps


def _refresh(conn, campaign_id):
    """Every map shows another party's fog or settings: new fog versions refresh caches and screens."""
    conn.execute("UPDATE maps SET fog_version=fog_version+1 WHERE campaign_id=?", (campaign_id,))
    return _map_ids(conn, campaign_id)


def _get(conn, campaign_id, party):
    row = conn.execute("SELECT * FROM campaign_parties WHERE campaign_id=? AND party=?", (campaign_id, party)).fetchone()
    if row is None:
        raise ValueError("No such party.")
    return row


def _clean_name(name):
    name = (name or "").strip()
    if not 1 <= len(name) <= NAME_LIMIT:
        raise ValueError(f"A party name has 1 to {NAME_LIMIT} characters.")
    return name


def split(conn, campaign_id, user_id, name=None):
    """Split the active party off a new one that knows everything the active party knows.

    The first split turns the group into two parties. Returns the new party's number.
    """
    rows = _rows(conn, campaign_id)
    if len(rows) >= MAX_PARTIES:
        raise ValueError(f"A campaign has at most {MAX_PARTIES} parties.")
    campaign = conn.execute("SELECT active_party,next_party,active_map_id FROM campaigns WHERE id=?",
                            (campaign_id,)).fetchone()
    number = campaign["next_party"]
    # The new party starts where the party it splits from is: the shared screen's map.
    here = campaign["active_map_id"]
    if not rows:
        first = number
        conn.execute("INSERT INTO campaign_parties(campaign_id,party,slot,name,map_id) VALUES(?,?,1,'Party 1',?)",
                     (campaign_id, first, here))
        _record(conn, campaign_id, "split", first, None, user_id)
        number, source, slot = first + 1, None, 2
        conn.execute("UPDATE campaigns SET active_party=? WHERE id=?", (first, campaign_id))
    else:
        source = campaign["active_party"]
        slot = min({1, 2, 3} - {r["slot"] for r in rows})
    conn.execute("INSERT INTO campaign_parties(campaign_id,party,slot,name,map_id) VALUES(?,?,?,?,?)",
                 (campaign_id, number, slot, _clean_name(name) if name else f"Party {slot}", here))
    conn.execute("UPDATE campaigns SET next_party=? WHERE id=?", (number + 1, campaign_id))
    _record(conn, campaign_id, "split", number, source, user_id)
    return number


def merge(conn, campaign_id, party, into, user_id):
    """``party`` joins ``into``: the remaining party knows everything both saw."""
    if party == into:
        raise ValueError("Choose two different parties.")
    _get(conn, campaign_id, party)
    _get(conn, campaign_id, into)
    before = scribes_now(conn, campaign_id)
    _record(conn, campaign_id, "merge", into, party, user_id)
    # Its players (and scribes, with their notes) come along; the remaining party stays on its own map.
    conn.execute("UPDATE campaign_party_members SET party=? WHERE campaign_id=? AND party=?", (into, campaign_id, party))
    record_scribes(conn, campaign_id, user_id, before)
    conn.execute("DELETE FROM campaign_parties WHERE campaign_id=? AND party=?", (campaign_id, party))
    conn.execute("UPDATE campaigns SET active_party=?,active_map_id=(SELECT map_id FROM campaign_parties "
                 "WHERE campaign_id=? AND party=?) WHERE id=? AND active_party=?", (into, campaign_id, into, campaign_id, party))
    if count(conn, campaign_id) < 2:
        conn.execute("UPDATE campaigns SET shared_blank=0 WHERE id=?", (campaign_id,))


def set_active(conn, campaign_id, party):
    """The party the DM's fog actions apply to and the shared screen shows (with its map)."""
    row = _get(conn, campaign_id, party)
    conn.execute("UPDATE campaigns SET active_party=?,active_map_id=?,session_version=session_version+1 WHERE id=?",
                 (party, row["map_id"], campaign_id))
    return _refresh(conn, campaign_id)


def count(conn, campaign_id):
    return conn.execute("SELECT COUNT(*) FROM campaign_parties WHERE campaign_id=?", (campaign_id,)).fetchone()[0]


def set_shared_blank(conn, campaign_id, blank):
    """While the party is split the shared screen can show only the campaign background."""
    if blank and count(conn, campaign_id) < 2:
        raise ValueError("The shared screen can only go blank while the party is split.")
    conn.execute("UPDATE campaigns SET shared_blank=?,session_version=session_version+1 WHERE id=?",
                 (int(bool(blank)), campaign_id))


def players(conn, campaign_id):
    """The campaign's players and the party each belongs to (None: the shared screen)."""
    return [dict(r) for r in conn.execute(
        "SELECT u.id, COALESCE(NULLIF(u.display_name,''), u.username) AS name, m.party, "
        "COALESCE(m.is_scribe, 0) AS scribe "
        "FROM campaign_viewers v JOIN users u ON u.id=v.user_id "
        "LEFT JOIN campaign_party_members m ON m.campaign_id=v.campaign_id AND m.user_id=v.user_id "
        "WHERE v.campaign_id=? ORDER BY lower(name), u.id", (campaign_id,))]


def set_members(conn, campaign_id, party, user_ids, scribe_ids=(), actor=None):
    """The players who see this party's screen: exactly ``user_ids`` (taken from other parties);
    those in ``scribe_ids`` keep notes for it (I18 step 3)."""
    _get(conn, campaign_id, party)
    allowed = {p["id"] for p in players(conn, campaign_id)}
    if not set(user_ids) <= allowed:
        raise ValueError("Only players of this campaign can be in a party.")
    if not set(scribe_ids) <= set(user_ids):
        raise ValueError("A scribe must be one of the party's players.")
    before = scribes_now(conn, campaign_id)
    conn.execute("DELETE FROM campaign_party_members WHERE campaign_id=? AND party=?", (campaign_id, party))
    for user_id in sorted(set(user_ids)):
        conn.execute("INSERT INTO campaign_party_members(campaign_id,user_id,party,is_scribe) VALUES(?,?,?,?) "
                     "ON CONFLICT(campaign_id,user_id) DO UPDATE SET party=excluded.party,is_scribe=excluded.is_scribe",
                     (campaign_id, user_id, party, int(user_id in set(scribe_ids))))
    record_scribes(conn, campaign_id, actor, before)
    conn.execute("UPDATE campaigns SET session_version=session_version+1 WHERE id=?", (campaign_id,))


def scribes_now(conn, campaign_id):
    """{player: party} of the campaign's scribes."""
    return {r[0]: r[1] for r in conn.execute(
        "SELECT user_id, party FROM campaign_party_members WHERE campaign_id=? AND is_scribe=1", (campaign_id,))}


def record_scribes(conn, campaign_id, actor=None, before=None):
    """Write 'scribe' steps into every map where the history disagrees with the current
    scribes, so the replay knows from when a player kept notes with which party (I18 step 3).

    ``before``: the scribes before the change, for maps where a player has no step yet
    (on such a map the replay assumes the player was with their current party from the
    start); a player not in it was no scribe. Without it, only maps whose latest step
    disagrees get a step (after a checkpoint restore put an older history back).
    """
    desired = scribes_now(conn, campaign_id)
    known = before is not None
    before = before or {}
    changed = False
    for map_id in _map_ids(conn, campaign_id):
        last = {r[0]: r[1] for r in conn.execute(
            "SELECT scribe, party FROM fog_ops f WHERE map_id=? AND op='scribe' AND id=(SELECT MAX(id) FROM fog_ops "
            "WHERE map_id=f.map_id AND op='scribe' AND scribe=f.scribe)", (map_id,))}
        for user in sorted(set(desired) | set(last) | set(before)):
            if user in last:
                current = last[user]
            elif known:
                current = before.get(user)   # None: they become a scribe now
            else:
                continue            # no step: the replay already assumes their current party
            if current != desired.get(user):
                conn.execute("INSERT INTO fog_ops(map_id,op,created_by,party,source,scribe) VALUES(?,'scribe',?,?,?,?)",
                             (map_id, actor, desired.get(user), current, user))
                changed = True
    if changed:
        _refresh(conn, campaign_id)


def screen(conn, user_id, campaign):
    """What a player's screen shows: ``(map_id, party)``. ``party`` None is the shared
    screen (the active party's fog); a member of a party sees that party's map and fog."""
    if campaign["active_party"] is None:
        return campaign["active_map_id"], None
    row = conn.execute("SELECT p.party, p.map_id FROM campaign_party_members m JOIN campaign_parties p "
                       "ON p.campaign_id=m.campaign_id AND p.party=m.party WHERE m.campaign_id=? AND m.user_id=?",
                       (campaign["id"], user_id)).fetchone()
    if row is not None and count(conn, campaign["id"]) >= 2:
        return row["map_id"], row["party"]
    if campaign["shared_blank"] and count(conn, campaign["id"]) >= 2:
        return None, None
    return campaign["active_map_id"], None


def update(conn, campaign_id, party, name, size):
    """Rename a party and set its labyrinth window (None: the map's). Its dimmed areas
    are what its scribes noted (I18 step 3)."""
    _get(conn, campaign_id, party)
    if size is not None and not (1 <= size <= 99):
        raise ValueError("Choose between 1 and 99 areas.")
    conn.execute("UPDATE campaign_parties SET name=?,labyrinth_size=?,labyrinth_explored=NULL WHERE campaign_id=? AND party=?",
                 (_clean_name(name), size, campaign_id, party))
    return _refresh(conn, campaign_id)


def payload(conn, campaign_id, engine=None, area=None, ops=None, map_id=None):
    """The fog panel's party bar. With a replay of map ``map_id``: where each party on that
    map is (DM only); a party on another map has no location here."""
    rows = _rows(conn, campaign_id)
    if not rows:
        return None
    campaign = conn.execute("SELECT active_party,shared_blank FROM campaigns WHERE id=?", (campaign_id,)).fetchone()
    replay = engine.replay(area, ops) if engine is not None and area is not None else None
    people = players(conn, campaign_id)
    out = []
    for row in rows:
        location = replay.location(row["party"]) if replay and row["map_id"] == map_id else None
        out.append({"party": row["party"], "slot": row["slot"], "name": row["name"], "colour": SLOT_COLOURS[row["slot"]],
                    "labyrinth_size": row["labyrinth_size"],
                    "labyrinth_explored": None if row["labyrinth_explored"] is None else bool(row["labyrinth_explored"]),
                    "map_id": row["map_id"], "map_name": row["map_name"],
                    "members": [p["id"] for p in people if p["party"] == row["party"]],
                    "scribes": [p["id"] for p in people if p["party"] == row["party"] and p["scribe"]],
                    "location": list(location) if location else None})
    return {"active": campaign["active_party"], "shared_blank": bool(campaign["shared_blank"]), "list": out,
            "players": [{"id": p["id"], "name": p["name"], "party": p["party"], "scribe": bool(p["scribe"])}
                        for p in people]}


def colours(conn, campaign_id):
    """{party: colour} of the campaign's parties (empty when it is not split)."""
    return {r[0]: SLOT_COLOURS[r[1]] for r in conn.execute(
        "SELECT party, slot FROM campaign_parties WHERE campaign_id=?", (campaign_id,))}
