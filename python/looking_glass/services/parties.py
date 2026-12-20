"""Split party (I18): up to three parties per campaign with their own fog.

A party is a number unique within its campaign (never reused) shown in one of
three colour slots. Fog steps carry the party they belong to (None: everyone);
``split`` and ``merge`` steps in every map's history tell the replay when a
party copies another's knowledge or absorbs it (see ``FogEngine.replay``).
Callers own transactions.
"""
MAX_PARTIES = 3
SLOT_COLOURS = {1: "#f5a524", 2: "#22c3e6", 3: "#8bd450"}   # amber, cyan, lime
NAME_LIMIT = 40


def _valid_step(row):
    op, party, source = row.get("op"), row.get("party"), row.get("source")
    if any(v is not None and (type(v) is not int or v < 1) for v in (party, source)):
        return False
    if op in ("split", "merge"):
        return party is not None and (op == "split" or source is not None)
    return source is None


def validate_backup(value, fog_rows):
    """Normalize the ``parties`` part of a backup's campaign; None when the campaign was not split."""
    if not all(isinstance(r, dict) and _valid_step(r) for r in fog_rows):
        raise ValueError("Invalid party fog step")
    if value is None:
        if any(r.get("party") is not None or r.get("source") is not None for r in fog_rows):
            raise ValueError("Fog steps name parties the backup does not define")
        return None
    if not isinstance(value, dict) or set(value) != {"active", "next", "list"}:
        raise ValueError("Invalid backup parties")
    rows, seen_parties, seen_slots = value["list"], set(), set()
    if not isinstance(rows, list) or not 1 <= len(rows) <= MAX_PARTIES:
        raise ValueError("Invalid backup parties")
    out = []
    for row in rows:
        if (not isinstance(row, dict) or set(row) != {"party", "slot", "name", "labyrinth_size", "labyrinth_explored"}
                or type(row["party"]) is not int or row["party"] < 1 or row["party"] in seen_parties
                or row["slot"] not in (1, 2, 3) or row["slot"] in seen_slots
                or not isinstance(row["name"], str) or not 1 <= len(row["name"].strip()) <= NAME_LIMIT
                or not (row["labyrinth_size"] is None or (type(row["labyrinth_size"]) is int and 1 <= row["labyrinth_size"] <= 99))
                or row["labyrinth_explored"] not in (None, 0, 1)):
            raise ValueError("Invalid backup party")
        seen_parties.add(row["party"]); seen_slots.add(row["slot"])
        out.append(dict(row, name=row["name"].strip()))
    used = {r.get(k) for r in fog_rows for k in ("party", "source")} - {None}
    if type(value["next"]) is not int or value["next"] <= max(seen_parties | used):
        raise ValueError("Invalid backup party counter")
    if value["active"] not in seen_parties:
        raise ValueError("Invalid backup active party")
    return {"active": value["active"], "next": value["next"], "list": out}


def export(conn, campaign_id):
    """The ``parties`` part of a backup or checkpoint; None when the campaign is not split."""
    rows = [dict(r) for r in conn.execute(
        "SELECT party,slot,name,labyrinth_size,labyrinth_explored FROM campaign_parties WHERE campaign_id=? ORDER BY slot",
        (campaign_id,))]
    if not rows:
        return None
    campaign = conn.execute("SELECT active_party,next_party FROM campaigns WHERE id=?", (campaign_id,)).fetchone()
    return {"active": campaign["active_party"], "next": campaign["next_party"], "list": rows}


def replace(conn, campaign_id, value):
    """Store a validated ``parties`` part (from a backup or checkpoint), replacing the current one."""
    conn.execute("DELETE FROM campaign_parties WHERE campaign_id=?", (campaign_id,))
    if value is None:
        conn.execute("UPDATE campaigns SET active_party=NULL,next_party=1 WHERE id=?", (campaign_id,))
        return
    for row in value["list"]:
        conn.execute("INSERT INTO campaign_parties(campaign_id,party,slot,name,labyrinth_size,labyrinth_explored) "
                     "VALUES(?,?,?,?,?,?)", (campaign_id, row["party"], row["slot"], row["name"],
                                              row["labyrinth_size"], row["labyrinth_explored"]))
    conn.execute("UPDATE campaigns SET active_party=?,next_party=? WHERE id=?", (value["active"], value["next"], campaign_id))


# --------------------------------------------------------------- DM actions
def _rows(conn, campaign_id):
    return [dict(r) for r in conn.execute(
        "SELECT party,slot,name,labyrinth_size,labyrinth_explored FROM campaign_parties "
        "WHERE campaign_id=? ORDER BY slot", (campaign_id,))]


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
    campaign = conn.execute("SELECT active_party,next_party FROM campaigns WHERE id=?", (campaign_id,)).fetchone()
    number = campaign["next_party"]
    if not rows:
        first = number
        conn.execute("INSERT INTO campaign_parties(campaign_id,party,slot,name) VALUES(?,?,1,'Party 1')",
                     (campaign_id, first))
        _record(conn, campaign_id, "split", first, None, user_id)
        number, source, slot = first + 1, None, 2
        conn.execute("UPDATE campaigns SET active_party=? WHERE id=?", (first, campaign_id))
    else:
        source = campaign["active_party"]
        slot = min({1, 2, 3} - {r["slot"] for r in rows})
    conn.execute("INSERT INTO campaign_parties(campaign_id,party,slot,name) VALUES(?,?,?,?)",
                 (campaign_id, number, slot, _clean_name(name) if name else f"Party {slot}"))
    conn.execute("UPDATE campaigns SET next_party=? WHERE id=?", (number + 1, campaign_id))
    _record(conn, campaign_id, "split", number, source, user_id)
    return number


def merge(conn, campaign_id, party, into, user_id):
    """``party`` joins ``into``: the remaining party knows everything both saw."""
    if party == into:
        raise ValueError("Choose two different parties.")
    _get(conn, campaign_id, party)
    _get(conn, campaign_id, into)
    _record(conn, campaign_id, "merge", into, party, user_id)
    conn.execute("DELETE FROM campaign_parties WHERE campaign_id=? AND party=?", (campaign_id, party))
    conn.execute("UPDATE campaigns SET active_party=? WHERE id=? AND active_party=?", (into, campaign_id, party))


def set_active(conn, campaign_id, party):
    """The party the DM's fog actions apply to and the shared screen shows."""
    _get(conn, campaign_id, party)
    conn.execute("UPDATE campaigns SET active_party=? WHERE id=?", (party, campaign_id))
    return _refresh(conn, campaign_id)


def update(conn, campaign_id, party, name, size, explored):
    """Rename a party and set its labyrinth window and dimmed view (None: the map's)."""
    _get(conn, campaign_id, party)
    if size is not None and not (1 <= size <= 99):
        raise ValueError("Choose between 1 and 99 areas.")
    conn.execute("UPDATE campaign_parties SET name=?,labyrinth_size=?,labyrinth_explored=? WHERE campaign_id=? AND party=?",
                 (_clean_name(name), size, None if explored is None else int(explored), campaign_id, party))
    return _refresh(conn, campaign_id)


def payload(conn, campaign_id, engine=None, area=None, ops=None):
    """The fog panel's party bar; with a replay of a map, each party's location there (DM only)."""
    rows = _rows(conn, campaign_id)
    if not rows:
        return None
    active = conn.execute("SELECT active_party FROM campaigns WHERE id=?", (campaign_id,)).fetchone()[0]
    replay = engine.replay(area, ops) if engine is not None and area is not None else None
    out = []
    for row in rows:
        location = replay.location(row["party"]) if replay else None
        out.append({"party": row["party"], "slot": row["slot"], "name": row["name"], "colour": SLOT_COLOURS[row["slot"]],
                    "labyrinth_size": row["labyrinth_size"],
                    "labyrinth_explored": None if row["labyrinth_explored"] is None else bool(row["labyrinth_explored"]),
                    "location": list(location) if location else None})
    return {"active": active, "list": out}
