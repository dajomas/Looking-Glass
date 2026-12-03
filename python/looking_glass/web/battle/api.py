"""Battle screen JSON/image API and its live-update WebSocket.

Like the viewer port it only ever sends a server-composited, fogged image: the
player image cropped to the one room the DM zoomed to, every other area fogged.
"""
import asyncio

from fastapi import APIRouter, WebSocket
from fastapi.responses import JSONResponse, Response

from ..access import campaign_for_view
from ..deps import BadRequest, CtxDep, NotFound, UserDep
from ..viewer.api import live_socket
from .state import resolve, version

router = APIRouter()
NO_STORE = {"Cache-Control": "no-store"}


@router.get("/api/c/{campaign_id}/battle")
async def battle_state(ctx: CtxDep, user: UserDep, campaign_id: int):
    with ctx.db.connect() as conn:
        c = campaign_for_view(conn, user, campaign_id)
    found = await asyncio.to_thread(resolve, ctx, campaign_id)
    if found is None:
        return JSONResponse({"ok": True, "campaign": c["name"], "focus": None}, headers=NO_STORE)
    row, label = found[:2]
    v = version(row, label)
    return JSONResponse({"ok": True, "campaign": c["name"],
                         "focus": {"version": v, "map": row["name"],
                                   "image_url": f"/api/c/{campaign_id}/battle-image?v={v}"}}, headers=NO_STORE)


@router.get("/api/c/{campaign_id}/battle-image")
async def battle_image(ctx: CtxDep, user: UserDep, campaign_id: int, v: str):
    with ctx.db.connect() as conn:
        campaign_for_view(conn, user, campaign_id)
    found = await asyncio.to_thread(resolve, ctx, campaign_id)
    if found is None:
        raise NotFound("The battle screen is blank.")
    row, label, spec, segs, ops = found
    if version(row, label) != v:
        raise BadRequest("The battle screen changed; refresh its state.")
    try:
        content, _, _ = await asyncio.to_thread(ctx.fog.battle_bytes, spec, segs, ops, label)
    except ValueError as exc:
        raise NotFound("The battle screen is blank.") from exc
    return Response(content, media_type=ctx.fog.viewer_media_type, headers=NO_STORE)


@router.websocket("/ws/c/{campaign_id}")
async def live(ws: WebSocket, campaign_id: int):
    await live_socket(ws, campaign_id, "battle")
