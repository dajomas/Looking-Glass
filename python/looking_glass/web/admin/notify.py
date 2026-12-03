"""Helpers that push live updates to viewers (and battle screens)."""

import asyncio
import logging

from ...services.battle_focus import CLEARING_REASONS
from ..battle.state import resolve
from ..context import AppContext

log = logging.getLogger(__name__)


async def campaign_changed(ctx: AppContext, campaign_id: int, reason: str) -> None:
    await battle_changed(ctx, campaign_id, reason)
    await ctx.hub.publish(campaign_id, {"type": "refresh", "reason": reason})


async def battle_changed(ctx: AppContext, campaign_id: int, reason: str) -> None:
    """Keep the battle focus valid: clear it on map switch/blank, else re-check its room."""
    if ctx.battle.get(campaign_id) is None:
        return
    if reason in CLEARING_REASONS:
        ctx.battle.clear(campaign_id)
        return
    try:
        await asyncio.to_thread(resolve, ctx, campaign_id)  # clears it when the room is gone or hidden
    except Exception:  # noqa: BLE001 - a broken map must never block the viewer notification
        log.exception("Battle focus check failed; clearing the battle screen")
        ctx.battle.clear(campaign_id)


async def map_changed(ctx: AppContext, map_id: int, reason: str) -> None:
    """Notify only when the map is the one currently shown to the campaign's viewers.

    Call this *after* the transaction is committed so viewers re-fetch fresh data.
    """
    with ctx.db.connect() as conn:
        row = conn.execute("SELECT id FROM campaigns WHERE active_map_id = ?", (map_id,)).fetchone()
    if row:
        await campaign_changed(ctx, row["id"], reason)
