"""Resolve the battle screen's current room against the campaign's shown map."""
from ...repositories import campaigns as campaigns_repo
from ...repositories import maps as maps_repo
from ...services.battle_focus import current_label
from ...services.viewer_sync import display_version
from ..access import fog_inputs


def resolve(ctx, campaign_id):
    """(map row, label, spec, segments, ops) for a still-valid focus, else None (clearing a stale one).

    Blocking (database + fog engine): call it in a worker thread.
    """
    if ctx.battle.get(campaign_id) is None:
        return None
    with ctx.db.connect() as conn:
        conn.execute("BEGIN")
        campaign = campaigns_repo.get(conn, campaign_id)
        row = maps_repo.get(conn, campaign["active_map_id"]) if campaign and campaign["active_map_id"] else None
        inputs = fog_inputs(ctx, conn, row["id"]) if row is not None else (None, None, None)
    label = current_label(ctx.battle, ctx.fog, campaign_id, row, *inputs)
    if label is None:
        return None
    return (row, label, *inputs)


def version(row, label) -> str:
    return f"{display_version(row)}~{int(label)}"
