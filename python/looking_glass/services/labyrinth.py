"""Labyrinth mode (I16): per map, only the last N uncovered areas stay uncovered.

The replay itself lives in ``FogEngine.labyrinth_state``; this module changes the
setting and keeps related state consistent. Callers own transactions.
"""
import numpy as np

from ..repositories import fog_ops as fog_repo
from .wall_model import FogOps

MIN_SIZE, MAX_SIZE = 1, 99


def label_point(area, label):
    """An image-space point inside ``label`` that ``FogEngine.label_at`` maps back to it."""
    ys, xs = np.nonzero(area.labels == label)
    if len(ys) == 0:
        return None
    i = len(ys) // 2
    return (float(xs[i]) + 0.5) / area.scale, (float(ys[i]) + 0.5) / area.scale


def settings(row):
    return {"enabled": bool(row["labyrinth_enabled"]), "size": int(row["labyrinth_size"]),
            "explored": bool(row["labyrinth_explored"])}


def summary(engine, spec, segments, ops):
    """Counts for the fog panel; None when the map is not in labyrinth mode."""
    size = getattr(ops, "labyrinth", None)
    if not size:
        return None
    state = engine.labyrinth_state(engine.area_map(spec, segments), ops, size)
    return {"visible": len(state.visible), "previously_seen": len(state.previously_seen), "all_revealed": state.all_mode}


def freeze_points(engine, spec, segments, ops, reveal_seen=False):
    """Operations that make a plain replay show what labyrinth mode shows now.

    Returns ``[(op, x, y, party)]``: plain ``hide`` operations for areas the plain
    replay would show but the window does not (never ``hide_all``, which would also
    reset door and passage runtime states). With ``reveal_seen`` the areas seen before
    (the players' dimmed areas) stay uncovered as well: ``reveal`` operations for
    those the plain replay would not show. A split campaign gets them per party (I18).
    """
    size = getattr(ops, "labyrinth", None)
    if not size:
        return []
    area = engine.area_map(spec, segments)
    parties = engine.replay(area, ops).parties or [None]
    result = []
    for party in parties:
        view = ops.with_view(party) if isinstance(ops, FogOps) else FogOps(ops, size)
        state = engine.labyrinth_state(area, view, size)
        plain = engine.revealed_labels(area, view.with_labyrinth(None))
        target = state.visible | (state.previously_seen if reveal_seen else set())
        for op, labels in (("hide", plain - target), ("reveal", target - plain)):
            for label in sorted(labels):
                point = state.seen.get(label) or label_point(area, label)
                if point is not None and engine.label_at(area, *point) == label:
                    result.append((op, *point, party))
    return result


def update(conn, engine, spec, segments, map_id, enabled, size, explored, user_id, reveal_seen=False):
    """Store the setting. Turning the mode off keeps the map as it is: the window stays uncovered.

    ``reveal_seen`` (the DM's choice when the players saw dimmed areas) keeps those
    uncovered too instead of hiding them. Returns the number of double-reveal rooms
    that reverted because they left the window.
    """
    if not (MIN_SIZE <= size <= MAX_SIZE):
        raise ValueError(f"Choose between {MIN_SIZE} and {MAX_SIZE} areas.")
    before = fog_repo.list_for_map(conn, map_id, view=None)
    if before.labyrinth and not enabled:
        for op, x, y, party in freeze_points(engine, spec, segments, before, reveal_seen):
            fog_repo.add(conn, map_id, op, x, y, user_id, party)
    conn.execute("UPDATE maps SET labyrinth_enabled=?, labyrinth_size=?, labyrinth_explored=?, "
                 "fog_version=fog_version+1 WHERE id=?", (int(enabled), size, int(explored), map_id))
    return revert_rooms(conn, engine, spec, segments, before)


def revert_rooms(conn, engine, spec, segments, before_ops):
    """Double-reveal rooms marked to revert return to their initial look when they leave the window.

    Compares the visible areas before a change with those after it (read back from the
    database). Each revert is an ordinary appearance change, so double-reveal Undo
    restores it.
    """
    from . import double_reveal
    if not getattr(before_ops, "labyrinth", None) and not fog_repo.labyrinth_size(conn, spec.id):
        return 0
    # Every party together (I18): a room reverts once no party has it in its window.
    after = fog_repo.list_for_map(conn, spec.id, view=None)
    if isinstance(before_ops, FogOps):
        before_ops = before_ops.with_view(None)
    if not after.labyrinth:
        return 0
    rooms = conn.execute("SELECT * FROM double_reveal_rooms WHERE map_id=? AND labyrinth_revert=1 AND true_active=1",
                         (spec.id,)).fetchall()
    if not rooms:
        return 0
    area = engine.area_map(spec, segments)
    left = engine.revealed_labels(area, before_ops) - engine.revealed_labels(area, after)
    reverted = 0
    for row in rooms:
        label = double_reveal.matches(area, spec, row)
        if label and label in left and double_reveal.change(conn, spec, area, row["area_key"], row["revision"], False):
            reverted += 1
    return reverted
