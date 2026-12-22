"""Viewer JSON/image API and the live-update WebSocket.

The viewer only ever receives the server-composited, fogged image of the
campaign's *active* map - never the raw battle map or wall data.
"""

import asyncio
import logging
import json

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from fastapi.responses import Response, JSONResponse

from ...services.viewer_sync import display_version
from ...services.campaign_background import background_url, blank_version, source_path
from ...services.reveal_bounds import revealed_bounds
from ...services.revealed_regions import revealed_area_signatures
from ...services.viewer_area import revealed_area_bounds
from ...repositories import campaigns as campaigns_repo
from ...repositories import fog_ops as fog_repo
from ...services import parties
from ...repositories import maps as maps_repo
from ...repositories import sessions as sessions_repo
from ...security import token_hash
from ..access import campaign_for_view, fog_inputs
from ..deps import BadRequest, CtxDep, NotFound, UserDep, cookie_name, resolve_user
from ... import rbac

log = logging.getLogger(__name__)
router = APIRouter()


def _version(m, party=None):
    """Display version; a party screen has its own (I18), so its sync status and image differ."""
    return display_version(m) + (f"@p{party}" if party is not None else "")


def _screen(conn, user, campaign_id):
    """(campaign, map row or None, party) of what this player's screen shows (I18)."""
    c = campaign_for_view(conn, user, campaign_id)
    map_id, party = parties.screen(conn, user["id"], c)
    return c, (maps_repo.get(conn, map_id) if map_id else None), party


def _view(party):
    return fog_repo.ACTIVE if party is None else party


@router.get("/api/c/{campaign_id}/state")
def state(ctx: CtxDep, user: UserDep, campaign_id: int):
    with ctx.db.connect() as conn:
        conn.execute("BEGIN")
        c, m, party = _screen(conn, user, campaign_id)
        if m is not None: spec, segments, ops = fog_inputs(ctx, conn, m["id"], _view(party))
        party_name = conn.execute("SELECT name FROM campaign_parties WHERE campaign_id=? AND party=?",
                                  (campaign_id, party)).fetchone() if party is not None else None
    extra = {"party": party_name[0]} if party_name else {}
    if m is None:
        # Blank screen: optional campaign background (I7); no map data at all.
        return {"ok": True, "campaign": c["name"], "map": None, **extra,
                "blank": {"version": blank_version(c), "background_url": background_url(c)}}
    # The fit covers what the players can see, dimmed labyrinth areas included (I16).
    bounds = revealed_bounds(ctx.fog.player_visible(spec, segments, ops), m["width"], m["height"])
    signatures = revealed_area_signatures(ctx.fog, spec, segments, ops)
    version = _version(m, party)
    return {"ok": True, "campaign": c["name"], **extra,
            "map": {"name": m["name"], "width": m["width"], "height": m["height"], "version": version, "revealed_bounds": bounds,
                    "revealed_area_signatures": signatures,
                    "image_url": f"/api/c/{campaign_id}/image?v={version}"}}


def _current(conn, user, campaign_id, expected):
    c, m, party = _screen(conn, user, campaign_id)
    return m is not None and _version(m, party) == expected


def _scene_and_fog(version: str):
    """("map:incarnation-walls@party", fog version) of a display version, or None."""
    base, at, party = version.partition("@")
    scene, dash, fog = base.rpartition("-")
    return (scene + at + party, int(fog)) if dash and fog.isdigit() else None


def _fog_moved_on(old: str, new: str) -> bool:
    """The same scene (map, artwork, walls, party screen) with only newer fog (I22: the
    eraser changes the fog several times a second, faster than a screen loads)."""
    a, b = _scene_and_fog(old), _scene_and_fog(new)
    return a is not None and b is not None and a[0] == b[0] and a[1] <= b[1]


@router.get("/api/c/{campaign_id}/image")
async def image(ctx: CtxDep, user: UserDep, campaign_id: int, v: str | None = None):
    """The player image. Another scene than ``v`` is refused; when only the fog moved on
    since ``v``, the current fog is rendered (never an older one) and sent."""
    with ctx.db.connect() as conn:
        c, m, party = _screen(conn, user, campaign_id)
        if m is None:
            raise NotFound("No map is being shown.")
        expected = _version(m, party)
        if v is not None and v != expected and not _fog_moved_on(v, expected):
            raise BadRequest("Map display changed; refresh the campaign state.")
        spec, segs, ops = fog_inputs(ctx, conn, m["id"], _view(party))
    content = await asyncio.to_thread(ctx.fog.viewer_bytes, spec, segs, ops)
    with ctx.db.connect() as conn:
        c, m, party = _screen(conn, user, campaign_id)
        if m is None or not _fog_moved_on(expected, _version(m, party)):
            raise BadRequest("Map display changed during rendering; refresh the campaign state.")
    return Response(content, media_type=ctx.fog.viewer_media_type,
                    headers={"Cache-Control": "no-store", "X-Display-Version": expected})


@router.get("/api/c/{campaign_id}/background")
async def background(ctx: CtxDep, user: UserDep, campaign_id: int, v: str | None = None):
    """Campaign background for the blank screen, scaled like the player image."""
    with ctx.db.connect() as conn:
        c = campaign_for_view(conn, user, campaign_id)
    if not c["background_file"]:
        raise NotFound("No background image is set.")
    expected = blank_version(c)
    if v is not None and v != expected:
        raise BadRequest("Background changed; refresh the campaign state.")
    try:
        content = await asyncio.to_thread(ctx.fog.background_bytes, campaign_id, expected,
                                          source_path(ctx.settings.maps_dir, c["background_file"]))
    except (OSError, ValueError) as exc:
        raise NotFound("The background image is unavailable.") from exc
    return Response(content, media_type=ctx.fog.viewer_media_type, headers={"Cache-Control": "no-store"})


@router.get("/api/c/{campaign_id}/area-bounds")
async def area_bounds(ctx: CtxDep, user: UserDep, campaign_id: int, x: float, y: float, v: str):
    with ctx.db.connect() as conn:
        conn.execute("BEGIN")
        c, m, party = _screen(conn, user, campaign_id)
        if m is None:
            raise NotFound("No map is being shown.")
        expected = _version(m, party)
        if v != expected:
            raise BadRequest("Map display changed; refresh before zooming.")
        spec, segs, ops = fog_inputs(ctx, conn, m["id"], _view(party))
    bounds = await asyncio.to_thread(revealed_area_bounds, ctx.fog, spec, segs, ops, x, y)
    with ctx.db.connect() as conn:
        if not _current(conn, user, campaign_id, expected):
            raise BadRequest("Map display changed during zoom lookup; refresh the campaign state.")
    return JSONResponse({"ok": True, "version": expected, "bounds": bounds},
                        headers={"Cache-Control": "no-store"})


SESSION_RECHECK_SECONDS = 15


def _session_allowed(ctx, session_hash: str, campaign_id: int) -> bool:
    with ctx.db.connect() as conn:
        user = sessions_repo.lookup_hash(conn, session_hash, "viewer")
        if user is None or user["must_change_password"] or not rbac.can_use_viewer_portal(user):
            return False
        campaign = campaigns_repo.get(conn, campaign_id)
        return campaign is not None and rbac.can_view_campaign(conn, user, campaign)


@router.websocket("/ws/c/{campaign_id}")
async def live(ws: WebSocket, campaign_id: int):
    ctx = ws.app.state.ctx
    user = resolve_user(ctx, "viewer", ws.cookies.get(cookie_name(ws)))
    if user is None:
        await ws.close(code=4401)
        return
    if user["must_change_password"]:
        await ws.close(code=4403)
        return
    with ctx.db.connect() as conn:
        c = campaigns_repo.get(conn, campaign_id)
        allowed = c is not None and rbac.can_view_campaign(conn, user, c)
    if not allowed:
        await ws.close(code=4404)
        return
    session_hash = token_hash(ws.cookies[cookie_name(ws)])
    ws.state.session_hash = session_hash
    ws.state.access_check = lambda: _session_allowed(ctx, session_hash, campaign_id)
    await ws.accept()
    ws.state.user_id = user["id"]
    ws.state.username = user["username"]
    await ctx.hub.subscribe(campaign_id, ws)
    try:
        while await ctx.hub.check_access(campaign_id, ws):
            try:
                msg = await asyncio.wait_for(ws.receive_text(), timeout=SESSION_RECHECK_SECONDS)
            except TimeoutError:
                continue
            if not await ctx.hub.check_access(campaign_id, ws):
                break
            if len(msg) > 2048:
                await ws.close(code=1009)
                break
            if msg == "ping":
                ctx.hub.sync.touch(ws.state.sync_id)
                if not await ctx.hub.send_text(campaign_id, ws, '{"type":"pong"}'):
                    break
            else:
                try:
                    report = json.loads(msg)
                except (ValueError,TypeError):
                    continue
                ctx.hub.sync.report(ws.state.sync_id, report)
    except WebSocketDisconnect:
        pass
    finally:
        await ctx.hub.unsubscribe(campaign_id, ws)
