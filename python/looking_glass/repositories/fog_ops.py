import sqlite3

from ..services.wall_model import FogOp, FogOps


def labyrinth_size(conn: sqlite3.Connection, map_id: int) -> int | None:
    """N when the map is in labyrinth mode (I16), else None."""
    row = conn.execute("SELECT labyrinth_enabled, labyrinth_size FROM maps WHERE id = ?", (map_id,)).fetchone()
    return int(row[1]) if row is not None and row[0] else None


ACTIVE = object()
"""``view``/``party`` default: the campaign's active party (None when it is not split)."""


def _campaign_parties(conn: sqlite3.Connection, map_id: int):
    """(active party, rows of campaign_parties) for the map's campaign."""
    row = conn.execute("SELECT c.id, c.active_party FROM maps m JOIN campaigns c ON c.id = m.campaign_id "
                       "WHERE m.id = ?", (map_id,)).fetchone()
    if row is None:
        return None, [], None
    rows = conn.execute("SELECT party, labyrinth_size FROM campaign_parties WHERE campaign_id = ?", (row[0],)).fetchall()
    scribes = None
    if rows:   # I18 step 3: a split campaign's parties remember what their scribes noted
        scribes = {}
        for member in conn.execute("SELECT party, user_id FROM campaign_party_members "
                                   "WHERE campaign_id = ? AND is_scribe = 1", (row[0],)):
            scribes.setdefault(member["party"], []).append(member["user_id"])
    return row[1], rows, scribes


def active_party(conn: sqlite3.Connection, map_id: int) -> int | None:
    return _campaign_parties(conn, map_id)[0]


def list_for_map(conn: sqlite3.Connection, map_id: int, view=ACTIVE) -> FogOps:
    """The map's fog history, replayed for ``view``: a party, None for every party together
    (what the DM sees), or by default the active party (what the shared screen shows)."""
    rows = conn.execute("SELECT op, x, y, party, source, scribe, stroke FROM fog_ops WHERE map_id = ? ORDER BY id",
                        (map_id,)).fetchall()
    active, parties, scribes = _campaign_parties(conn, map_id)
    view = active if view is ACTIVE else view
    sizes = {r["party"]: r["labyrinth_size"] for r in parties if r["labyrinth_size"] is not None}
    freehand = [(r[0], r[1]) for r in conn.execute(
        "SELECT x, y FROM map_freehand_areas WHERE map_id = ? ORDER BY id", (map_id,))]
    return FogOps((FogOp(r["op"], r["x"], r["y"], r["party"], r["source"], r["scribe"], r["stroke"]) for r in rows),
                  labyrinth_size(conn, map_id), sizes, view, scribes, freehand)


def count(conn: sqlite3.Connection, map_id: int) -> int:
    return conn.execute("SELECT COUNT(*) FROM fog_ops WHERE map_id = ?", (map_id,)).fetchone()[0]


def add(conn: sqlite3.Connection, map_id: int, op: str, x: float | None, y: float | None, user_id: int,
        party=ACTIVE, source: int | None = None, scribe: int | None = None, stroke: str | None = None) -> int:
    """``party``: whose fog the step changes; None for everyone, by default the active party (I18)."""
    if party is ACTIVE:
        party = active_party(conn, map_id)
    return conn.execute(
        "INSERT INTO fog_ops (map_id, op, x, y, created_by, party, source, scribe, stroke) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (map_id, op, x, y, user_id, party, source, scribe, stroke)).lastrowid


def undo(conn: sqlite3.Connection, map_id: int) -> bool:
    """Remove the newest step of the active party (or for everyone) since the last split or merge."""
    party = active_party(conn, map_id)
    row = conn.execute(
        "SELECT MAX(id) FROM fog_ops WHERE map_id = ? AND (party IS NULL OR party = ?) AND op NOT IN ('split','merge','scribe') "
        "AND id > COALESCE((SELECT MAX(id) FROM fog_ops WHERE map_id = ? AND op IN ('split','merge')), 0)",
        (map_id, party, map_id)).fetchone()
    if row[0] is None:
        return False
    conn.execute("DELETE FROM fog_ops WHERE id = ?", (row[0],))
    return True


def clear(conn: sqlite3.Connection, map_id: int) -> None:
    conn.execute("DELETE FROM fog_ops WHERE map_id = ?", (map_id,))
