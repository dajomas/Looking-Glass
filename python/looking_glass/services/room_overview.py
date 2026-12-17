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
        if found.get("setup_display_names"):
            room["setup_display_names"] = found["setup_display_names"]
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
        heading = f"## Battle setup {_cell(setup.get('display_name') or setup['name'])}"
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


OUTCOME_LABELS = {"cleared": "cleared", "ended": "ended (not cleared)", "interrupted": "interrupted",
                  "running": "in progress", "unknown": "outcome unknown"}


def when(value):
    """An ISO time from Scrying Glass as "YYYY-MM-DD HH:MM UTC"; other text unchanged."""
    from datetime import datetime, timezone
    if not value:
        return None
    try:
        moment = datetime.fromisoformat(value)
    except ValueError:
        return value
    if moment.tzinfo is not None:
        moment = moment.astimezone(timezone.utc)
    return moment.strftime("%Y-%m-%d %H:%M") + (" UTC" if moment.tzinfo is not None else "")


def setup_label(battle):
    """The battle's setup as Scrying Glass shows it now: display name, else setup name."""
    return battle.get("setup_display") or battle.get("current_setup") or battle.get("setup")


def battle_line(battle):
    start, end = when(battle["started_at"]), when(battle["ended_at"])
    if start and end and start[:10] == end[:10]:
        end = end[11:]
    parts = [f"{start or '?'} – {end}" if end else (start or "time unknown"), OUTCOME_LABELS[battle["outcome"]]]
    if setup_label(battle):
        parts.append(f"setup {setup_label(battle)}")
    if battle["rounds"] is not None:
        parts.append(f"{battle['rounds']} round{'' if battle['rounds'] == 1 else 's'}")
    if battle["estimated"]:
        parts.append("estimated from the activity log")
    return " · ".join(parts)


def defeated_text(battle):
    foes = [f for f in battle["foes"] if f["defeated"]]
    return ", ".join(f["name"] + (f" ({f['xp']} XP)" if f["xp"] is not None else "") for f in foes)


def history_section(state):
    """I13: the room's encounter history (and I12 cleared state) as a level-2 section."""
    lines = ["## Encounter history", ""]
    if state.get("error"):
        return "\n".join(lines + [f"Unavailable: {_cell(state['error'])}"])
    if state["cleared"]:
        lines += ["Cleared: the latest battle ended with every hostile foe defeated or captured.", ""]
    if not state["battles"]:
        return "\n".join(lines + ["No battles fought with this room's setups."])
    for battle in state["battles"]:
        lines.append(f"- {_cell(battle_line(battle))}")
        defeated = defeated_text(battle)
        if defeated:
            lines.append(f"  Defeated: {_cell(defeated)}")
    return "\n".join(lines)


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
        if room.get("history"):
            body = (body + "\n\n" + history_section(room["history"])).strip()
        parts.append((heading + "\n\n" + body).rstrip())
    return "\n\n".join(parts) + "\n" if parts else ""


def filename(map_name):
    stem = re.sub(r"[^A-Za-z0-9._-]+", "-", map_name).strip("-.") or "map"
    return f"{stem[:80]}-rooms.md"
