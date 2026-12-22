"""Evaluate saved reveal operations, not merely their count or presence."""
import json

from .wall_model import FogOp, FogOps


def checkpoint_operations(conn, map_id, like=None):
    """The map's last-shown fog steps, with their parties (I18). ``like``: the live
    history whose replay settings (labyrinth, party view) apply to them too."""
    row = conn.execute("SELECT operations FROM map_fog_snapshots WHERE map_id = ?", (map_id,)).fetchone()
    data = [] if row is None else json.loads(row["operations"])
    if not isinstance(data, list):
        raise ValueError("Invalid saved reveal checkpoint.")
    ops = [FogOp(item["op"], item.get("x"), item.get("y"), item.get("party"), item.get("source"),
                 item.get("scribe"), item.get("stroke")) for item in data]
    if isinstance(like, FogOps):
        return FogOps(ops, like.labyrinth, like.party_sizes, like.view, like.scribes, like.freehand)
    return ops


def has_restorable_reveals(engine, spec, segments, operations):
    if not operations:
        return False
    area = engine.area_map(spec, segments)
    return bool(engine.revealed_labels(area, operations))
