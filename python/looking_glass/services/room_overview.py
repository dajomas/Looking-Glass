"""Room notes overview for the DM: a listing with battle-setup status, and a Markdown export."""
import re
from . import scrying_glass as sg, scrying_glass_access
from .scrying_glass_matches import expand_matches

# Backslash-escape Markdown punctuation so headings round-trip through the importer.
_SPECIAL = re.compile(r"([\\`*_{}\[\]()#+\-.!|<>~])")


def named_rooms(conn, map_id):
    rows = conn.execute("SELECT name, markdown FROM room_notes WHERE map_id=?", (map_id,)).fetchall()
    return sorted(({"name": r["name"], "markdown": r["markdown"]} for r in rows),
                  key=lambda room: (room["name"].casefold(), room["name"]))


def with_setups(raw, campaign_name, rooms, source=None):
    """Add battle-setup status to each room from one cached catalog fetch.

    ``source``: the campaign connection's catalog function (I14), used instead of
    the server-wide account when the campaign is connected with a token.
    """
    base = [{"name": r["name"], "has_notes": bool(r["markdown"].strip())} for r in rooms]
    try:
        payload, _ = source() if source is not None else scrying_glass_access.cache.catalog(raw)
    except sg.LookupError as exc:
        return {"enabled": True, "verified": False, "message": str(exc), "rooms": base}
    if payload is None:
        return {"enabled": False, "verified": False, "message": "", "rooms": base}
    gate = sg.match_catalog(payload, campaign_name, "")
    if gate["status"] != "invalid_room_name":
        return {"enabled": True, "verified": False, "message": gate["message"], "rooms": base}
    for room in base:
        found = expand_matches(sg.match_catalog(payload, campaign_name, room["name"]), payload)
        room.update(setup_names=found["setup_names"], exact_match=found["exact_match"])
    return {"enabled": True, "verified": True, "message": "", "rooms": base}


def markdown(rooms):
    """One level-1 heading per room with its notes, in the format the room-note import reads."""
    parts = []
    for room in rooms:
        heading = "# " + _SPECIAL.sub(r"\\\1", room["name"])
        parts.append((heading + "\n\n" + room["markdown"].strip()).rstrip())
    return "\n\n".join(parts) + "\n" if parts else ""


def filename(map_name):
    stem = re.sub(r"[^A-Za-z0-9._-]+", "-", map_name).strip("-.") or "map"
    return f"{stem[:80]}-rooms.md"
