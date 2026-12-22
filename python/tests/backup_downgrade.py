"""Make a current backup look like one from an older schema (for legacy-restore tests)."""


def strip_newer(data, schema):
    """Remove what schema steps after ``schema`` added, in place; returns ``data``."""
    tables = data["tables"]
    if schema < 27:   # I22 free-hand fog areas
        tables.pop("map_freehand_areas", None)
        tables["fog_ops"] = [r for r in tables.get("fog_ops", []) if r.get("op") not in ("erase", "paint")]
        for row in tables["fog_ops"]:
            row.pop("stroke", None)
    if schema < 23:   # I16 labyrinth mode
        for row in tables["maps"]:
            for key in ("labyrinth_enabled", "labyrinth_size", "labyrinth_explored"):
                row.pop(key, None)
        for row in tables.get("double_reveal_rooms", []):
            row.pop("labyrinth_revert", None)
    if schema < 26:   # I18 step 3 scribes
        for row in tables.get("fog_ops", []):
            row.pop("scribe", None)
    if schema < 24:   # I18 split party
        data["campaign"].pop("parties", None)
        tables["fog_ops"] = [r for r in tables.get("fog_ops", []) if r.get("op") not in ("split", "merge")]
        for row in tables["fog_ops"]:
            row.pop("party", None)
            row.pop("source", None)
    return data
