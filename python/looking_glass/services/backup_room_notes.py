"""Schema-18 retained-note backup compatibility; never rewrite provenance."""
import math


def normalize_backup(data):
    """Normalize only recognized legacy documents parsed privately from JSON."""
    if (not isinstance(data, dict) or data.get("format") != "looking-glass-campaign"
            or type(data.get("version")) is not int or data["version"] != 1
            or type(data.get("schema")) is not int or data["schema"] not in (15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27)):
        raise ValueError("Unsupported backup format or database schema")
    campaign = data.get("campaign")
    if not isinstance(campaign, dict):
        raise ValueError("Invalid backup campaign")
    if data["schema"] < 19:
        # Campaign backgrounds start at schema 19; older backups never carry one.
        if campaign.setdefault("background", False) is not False:
            raise ValueError("Unexpected background in a legacy backup")
    elif type(campaign.get("background")) is not bool:
        raise ValueError("Invalid backup background flag")
    if data["schema"] < 20:
        # Scrying Glass connection hints start at schema 20 (I14); tokens never travel.
        if campaign.setdefault("scrying_glass_link", None) is not None:
            raise ValueError("Unexpected Scrying Glass link in a legacy backup")
    else:
        from .scrying_glass_connection import validate_hint
        campaign["scrying_glass_link"] = validate_hint(campaign.get("scrying_glass_link", "missing"))
    tables = data.get("tables")
    if not isinstance(tables, dict):
        raise ValueError("Invalid backup tables")
    maps = tables.get("maps")
    if not isinstance(maps, list) or len(maps) > 1000000:
        raise ValueError("Invalid backup maps")
    if data["schema"] in (15, 16, 17):
        if "room_note_archives" in tables:
            raise ValueError("Unexpected retained-note data in a legacy backup")
        for row in maps:
            if not isinstance(row, dict) or "room_notes_version" in row:
                raise ValueError("Unexpected note generation in a legacy backup")
            row["room_notes_version"] = 0
        tables["room_note_archives"] = []
    if data["schema"] in (15, 16):
        for table in ("double_reveal_maps", "double_reveal_rooms", "double_reveal_history"):
            if table in tables:
                raise ValueError("Unexpected double reveal data in a legacy backup")
            tables[table] = []
    if data["schema"] < 23:
        # Labyrinth mode starts at schema 23 (I16): older maps restore with it off.
        for row in maps:
            if not isinstance(row, dict) or {"labyrinth_enabled", "labyrinth_size", "labyrinth_explored"} & set(row):
                raise ValueError("Unexpected labyrinth settings in a legacy backup")
            row.update(labyrinth_enabled=0, labyrinth_size=3, labyrinth_explored=0)
        rooms = tables.get("double_reveal_rooms")
        if isinstance(rooms, list):
            for row in rooms:
                if not isinstance(row, dict) or "labyrinth_revert" in row:
                    raise ValueError("Unexpected labyrinth settings in a legacy backup")
                row["labyrinth_revert"] = 0
    if data["schema"] < 24:
        # Split party starts at schema 24 (I18): older campaigns restore as one group.
        if "parties" in campaign:
            raise ValueError("Unexpected parties in a legacy backup")
        campaign["parties"] = None
        for row in tables.get("fog_ops") or []:
            if not isinstance(row, dict) or {"party", "source"} & set(row) or row.get("op") in ("split", "merge"):
                raise ValueError("Unexpected parties in a legacy backup")
            row.update(party=None, source=None)
    elif "parties" not in campaign:
        raise ValueError("Missing backup parties")
    if data["schema"] < 27:
        # Free-hand fog areas start at schema 27 (I22).
        if "map_freehand_areas" in tables:
            raise ValueError("Unexpected free-hand areas in a legacy backup")
        tables["map_freehand_areas"] = []
        for row in tables.get("fog_ops") or []:
            if not isinstance(row, dict) or "stroke" in row or row.get("op") in ("erase", "paint"):
                raise ValueError("Unexpected stroke in a legacy backup")
            row["stroke"] = None
    if data["schema"] < 26:
        # Scribes start at schema 26 (I18 step 3); backups never hold scribe steps.
        for row in tables.get("fog_ops") or []:
            if not isinstance(row, dict) or "scribe" in row:
                raise ValueError("Unexpected scribe in a legacy backup")
            row["scribe"] = None
    return data


def validate_room_note_rows(tables):
    """Run after exact table/column/row-container checks, before replacement."""
    for row in tables["maps"]:
        if type(row["room_notes_version"]) is not int or row["room_notes_version"] < 0:
            raise ValueError("Invalid room-note generation")
    integer_fields = (
        "id", "map_id", "source_map_id", "source_campaign_id",
        "observed_walls_version", "source_width", "source_height", "source_revision",
    )
    text_fields = (
        "origin_uuid", "source_map_name", "source_campaign_name", "source_map_token",
        "area_key", "name", "markdown", "reason", "archived_at",
    )
    for row in tables["room_note_archives"]:
        if any(type(row[key]) is not int for key in integer_fields):
            raise ValueError("Invalid retained-note integer")
        if any(not isinstance(row[key], str) for key in text_fields):
            raise ValueError("Invalid retained-note text")
        for key in ("x", "y"):
            if type(row[key]) not in (int, float) or not math.isfinite(row[key]):
                raise ValueError("Invalid retained-note coordinate")
        if row["reason"] not in ("geometry_changed", "recovery_replacement"):
            raise ValueError("Invalid retained-note reason")
        # Historical identifiers/anchors need not reference current geometry.
        # Do not trim, truncate, normalize, deduplicate or remap source_* values.
