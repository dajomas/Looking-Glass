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


def _cell(value):
    text = "" if value is None else " ".join(str(value).split())
    return text.replace("\\", "\\\\").replace("|", "\\|") or "–"


def hp_text(monster):
    if monster.get("hp") is None:
        return None
    text = f"{monster['hp']}/{monster['max_hp']}" if monster.get("max_hp") is not None else str(monster["hp"])
    return text + (f" (+{monster['temp_hp']})" if monster.get("temp_hp") else "")


def state_text(monster):
    return " · ".join([monster["state"]] + (["ally"] if monster.get("ally") else [])
                      + (["in battle"] if monster.get("in_battle") else []))


def monster_tables(setups):
    """Markdown for a room's battle setups (I10): one level-2 heading and table per setup."""
    parts = []
    for setup in setups:
        heading = f"## Battle setup {_cell(setup['name'])}"
        if setup.get("error"):
            parts.append(f"{heading}\n\nMonsters unavailable: {_cell(setup['error'])}")
            continue
        if setup.get("live"):
            heading += " (loaded in Scrying Glass; live values)"
        rows = ["| Monster | Species | AC | HP | State |", "|---|---|---|---|---|"]
        rows += [f"| {_cell(m['name'])} | {_cell(m['species'])} | {_cell(m['ac'])} | {_cell(hp_text(m))} | {_cell(state_text(m))} |"
                 for m in setup["monsters"]]
        body = "\n".join(rows) if setup["monsters"] else "No monsters."
        if setup.get("truncated"):
            body += "\n\nOnly the first monsters are listed."
        parts.append(f"{heading}\n\n{body}")
    return "\n\n".join(parts)


def markdown(rooms):
    """One level-1 heading per room with its notes, in the format the room-note import reads.

    A room may carry ``setups`` (monster lists, I10): they follow the notes as level-2
    sections, so a re-import keeps them as part of the notes.
    """
    parts = []
    for room in rooms:
        heading = "# " + _SPECIAL.sub(r"\\\1", room["name"])
        body = room["markdown"].strip()
        if room.get("setups"):
            body = (body + "\n\n" + monster_tables(room["setups"])).strip()
        parts.append((heading + "\n\n" + body).rstrip())
    return "\n\n".join(parts) + "\n" if parts else ""


def filename(map_name):
    stem = re.sub(r"[^A-Za-z0-9._-]+", "-", map_name).strip("-.") or "map"
    return f"{stem[:80]}-rooms.md"
