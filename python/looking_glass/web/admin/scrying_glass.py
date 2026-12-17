"""Admin-only, CSRF-protected lookup of a saved room name; no remote activation."""
import logging

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from ...services import room_notes, scrying_glass, scrying_glass_access, scrying_glass_connection
from ..access import map_for_manage, fog_inputs
from ..deps import CtxDep, CsrfUserDep, BadRequest

log = logging.getLogger(__name__)
router = APIRouter(prefix="/api/maps/{map_id}/scrying-glass")

class RoomLookup(BaseModel):
    model_config = ConfigDict(extra="forbid")
    x: float = Field(ge=0, allow_inf_nan=False)
    y: float = Field(ge=0, allow_inf_nan=False)
    area_key: str = Field(min_length=64, max_length=64)
    revision: int = Field(ge=0)

@router.post("/access")
def access(ctx: CtxDep, user: CsrfUserDep, map_id: int):
    with ctx.db.connect() as conn:
        _, campaign = map_for_manage(conn, user, map_id)
        campaign_name = campaign["name"]
        source = scrying_glass_connection.source_for(conn, ctx.settings.section("scrying_glass"), campaign["id"], campaign_name)
    try:
        result = scrying_glass_access.access(ctx.settings.section("scrying_glass"), campaign_name, source)
    except scrying_glass.LookupError as exc:
        return JSONResponse({"ok": False, "enabled": True, "verified": False, "error": str(exc)}, status_code=502, headers={"Cache-Control": "no-store"})
    return JSONResponse({"ok": True, **result}, headers={"Cache-Control": "no-store"})

def _room_name(ctx, conn, map_id, body):
    """Saved name of the selected room, after checking that geometry and name did not change."""
    spec, segments, _ = fog_inputs(ctx, conn, map_id)
    if not (body.x < spec.width and body.y < spec.height):
        raise BadRequest("Point is outside the map.")
    area = ctx.fog.area_map(spec, segments)
    label = int(area.labels[int(body.y * area.scale), int(body.x * area.scale)])
    if not label:
        raise BadRequest("Select the interior of a room, not a wall.")
    key = room_notes.area_key(area, label, spec.width, spec.height)
    row = conn.execute("SELECT name,revision FROM room_notes WHERE map_id=? AND area_key=?", (map_id, key)).fetchone()
    revision = row["revision"] if row else 0
    if key != body.area_key or revision != body.revision:
        raise BadRequest("Room geometry or saved name changed. Select the room again.")
    return row["name"] if row else ""

@router.post("/check")
def check(ctx: CtxDep, user: CsrfUserDep, map_id: int, body: RoomLookup):
    with ctx.db.connect() as conn:
        conn.execute("BEGIN")
        _, campaign = map_for_manage(conn, user, map_id)
        name = _room_name(ctx, conn, map_id, body)
        campaign_name = campaign["name"]
        source = scrying_glass_connection.source_for(conn, ctx.settings.section("scrying_glass"), campaign["id"], campaign_name)
        writable = scrying_glass_connection.writable(scrying_glass_connection.get(conn, campaign["id"]))
    # Sync route runs in FastAPI's thread pool; never hold a DB transaction across HTTP.
    try:
        result = scrying_glass_access.lookup(ctx.settings.section("scrying_glass"), campaign_name, name, source)
    except scrying_glass.LookupError as exc:
        return JSONResponse({"ok": False, "error": str(exc)}, status_code=502, headers={"Cache-Control": "no-store"})
    # I9: offer to create the missing setup through a campaign token with write permission.
    result["can_create"] = bool(writable and result.get("status") == "setup_not_found" and result.get("setup_name"))
    return JSONResponse({"ok": True, **result}, headers={"Cache-Control": "no-store"})

@router.post("/create-setup")
def create_setup(ctx: CtxDep, user: CsrfUserDep, map_id: int, body: RoomLookup):
    """I9: create an empty battle setup named after the room in the linked campaign."""
    raw = ctx.settings.section("scrying_glass")
    with ctx.db.connect() as conn:
        conn.execute("BEGIN")
        _, campaign = map_for_manage(conn, user, map_id)
        room_name = _room_name(ctx, conn, map_id, body)
        slug = scrying_glass.setup_slug(room_name)
        if not slug:  # Scrying Glass would answer 422; say it before asking
            raise BadRequest("Save a room name that produces a valid Scrying Glass setup name first.")
        try:
            token, row = scrying_glass_connection.token_for(conn, raw, campaign["id"])
        except scrying_glass_connection.ConnectionError_ as exc:
            return JSONResponse({"ok": False, "error": str(exc)}, status_code=502, headers={"Cache-Control": "no-store"})
        if token is None:
            raise BadRequest("Connect this campaign to Scrying Glass with a campaign token first "
                             "(campaign page, Scrying Glass connection).")
        if not scrying_glass_connection.writable(row):
            raise BadRequest("The campaign token is read-only. Create a Read and write token in Scrying Glass "
                             "and replace it on the campaign page.")
        sg_campaign_id = row["sg_campaign_id"]
    try:
        # The room's own name: Scrying Glass derives the same setup name and keeps this as the display name.
        created, setup, display = scrying_glass_connection.create_setup(token, sg_campaign_id, " ".join(room_name.split()))
    except scrying_glass_connection.ConnectionError_ as exc:
        if exc.status in ("rejected", "forbidden"):
            with ctx.db.connect() as conn:
                scrying_glass_connection.record_check(conn, campaign["id"], exc.status, str(exc))
        return JSONResponse({"ok": False, "error": str(exc)}, status_code=502, headers={"Cache-Control": "no-store"})
    finally:
        # The setup list changed (or may have): room matches, List rooms and the overlay reload.
        scrying_glass_connection.forget_campaign(campaign["id"])
    log.info("Campaign %s: battle setup %s %s in Scrying Glass campaign %s by user %s", campaign["id"], setup,
             "created" if created else "already existed", sg_campaign_id, user["id"])
    message = (f"Created battle setup {display} in Scrying Glass." if created
               else f"Battle setup {display} already exists in Scrying Glass.")
    if setup != slug and not setup.startswith(slug + "-"):
        message += f" Scrying Glass named it differently from this room ({slug}), so it does not match."
    return JSONResponse({"ok": True, "created": created, "setup_name": setup, "display_name": display,
                         "message": message},
                        headers={"Cache-Control": "no-store"})

@router.post("/changes")
def changes(ctx: CtxDep, user: CsrfUserDep, map_id: int):
    """Setup-change version of the linked campaign, from Scrying Glass's event feed (polled by the editor)."""
    raw = ctx.settings.section("scrying_glass")
    with ctx.db.connect() as conn:
        _, campaign = map_for_manage(conn, user, map_id)
        try:
            token, row = scrying_glass_connection.token_for(conn, raw, campaign["id"])
        except scrying_glass_connection.ConnectionError_ as exc:
            token, row, error = None, None, str(exc)
        else:
            error = None
        sg_campaign_id = row["sg_campaign_id"] if row is not None else None
    headers = {"Cache-Control": "no-store"}
    if token is None:
        # Not connected (or the key changed): nothing to follow; the server-wide account has no event feed.
        return JSONResponse({"ok": True, "enabled": False, "error": error}, headers=headers)
    try:
        version = scrying_glass_connection.watcher.poll(campaign["id"], token, sg_campaign_id)
    except scrying_glass_connection.ConnectionError_ as exc:
        return JSONResponse({"ok": True, "enabled": True, "version": None, "error": str(exc),
                             "retry_after_seconds": scrying_glass_connection.POLL_SECONDS}, headers=headers)
    return JSONResponse({"ok": True, "enabled": True, "version": version,
                         "retry_after_seconds": scrying_glass_connection.POLL_SECONDS}, headers=headers)


MAX_PANEL_SETUPS = 8


@router.post("/monsters")
def monsters(ctx: CtxDep, user: CsrfUserDep, map_id: int, body: RoomLookup):
    """I10: read-only monster lists of the selected room's matching setups (campaign-token connections only)."""
    raw = ctx.settings.section("scrying_glass")
    headers = {"Cache-Control": "no-store"}
    with ctx.db.connect() as conn:
        conn.execute("BEGIN")
        _, campaign = map_for_manage(conn, user, map_id)
        name = _room_name(ctx, conn, map_id, body)
        try:
            token, row = scrying_glass_connection.token_for(conn, raw, campaign["id"])
        except scrying_glass_connection.ConnectionError_ as exc:
            return JSONResponse({"ok": False, "error": str(exc)}, status_code=502, headers=headers)
        if token is None:
            # The server-wide account has no monster API: nothing to show.
            return JSONResponse({"ok": True, "enabled": False, "setups": []}, headers=headers)
        source = scrying_glass_connection.source_for(conn, raw, campaign["id"], campaign["name"])
        sg_campaign_id = row["sg_campaign_id"]
    try:
        found = scrying_glass_access.lookup(raw, campaign["name"], name, source)
    except scrying_glass.LookupError as exc:
        return JSONResponse({"ok": False, "error": str(exc)}, status_code=502, headers=headers)
    names = found.get("setup_names") or []
    setups = scrying_glass_connection.monsters_for(campaign["id"], token, sg_campaign_id, names[:MAX_PANEL_SETUPS])
    live = any(s.get("live") for s in setups)
    return JSONResponse({"ok": True, "enabled": True, "setups": setups, "more": max(0, len(names) - MAX_PANEL_SETUPS),
                         "refresh_seconds": scrying_glass_connection.LIVE_TTL if live else None}, headers=headers)


MAX_PANEL_BATTLES = 20


@router.post("/history")
def history(ctx: CtxDep, user: CsrfUserDep, map_id: int, body: RoomLookup):
    """I12/I13: cleared marker and encounter history of the selected named room (campaign-token connections)."""
    from ...services import scrying_glass_history as sgh
    raw = ctx.settings.section("scrying_glass")
    headers = {"Cache-Control": "no-store"}
    with ctx.db.connect() as conn:
        conn.execute("BEGIN")
        _, campaign = map_for_manage(conn, user, map_id)
        slug = scrying_glass.setup_slug(_room_name(ctx, conn, map_id, body))
        link = sgh.linked(conn, raw, campaign["id"]) if slug else None
    if link is None:
        return JSONResponse({"ok": True, "enabled": False}, headers=headers)
    token, sg_campaign_id, dismissed = link
    try:
        data = sgh.history.get(campaign["id"], token, sg_campaign_id)
    except scrying_glass_connection.ConnectionError_ as exc:
        return JSONResponse({"ok": True, "enabled": True, "error": str(exc)}, headers=headers)
    state = sgh.room_state(data["battles"], slug, dismissed.get(slug))
    battles = state.pop("battles")
    return JSONResponse({"ok": True, "enabled": True, "slug": slug, **state,
                         "battles": battles[:MAX_PANEL_BATTLES], "total": len(battles),
                         "complete": data["complete"], "notes": data["notes"]}, headers=headers)


class ClearedMarker(RoomLookup):
    battle_id: str = Field(min_length=1, max_length=100)
    show: bool


@router.post("/cleared")
def cleared_marker(ctx: CtxDep, user: CsrfUserDep, map_id: int, body: ClearedMarker):
    """I12: the DM removes a room's cleared marker for its latest battle (``show: false``) or shows it again."""
    from ...services import scrying_glass_history as sgh
    raw = ctx.settings.section("scrying_glass")
    with ctx.db.connect() as conn:
        conn.execute("BEGIN")
        _, campaign = map_for_manage(conn, user, map_id)
        slug = scrying_glass.setup_slug(_room_name(ctx, conn, map_id, body))
        link = sgh.linked(conn, raw, campaign["id"]) if slug else None
    if link is None:
        raise BadRequest("Cleared markers need a Scrying Glass connection with a campaign token.")
    token, sg_campaign_id, _ = link
    try:
        data = sgh.history.get(campaign["id"], token, sg_campaign_id)
    except scrying_glass_connection.ConnectionError_ as exc:
        return JSONResponse({"ok": False, "error": str(exc)}, status_code=502, headers={"Cache-Control": "no-store"})
    state = sgh.room_state(data["battles"], slug)
    if state["latest_battle_id"] != body.battle_id or not (state["cleared"] or state["dismissed"]):
        raise BadRequest("The room's latest battle changed. Select the room again.")
    with ctx.db.connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        if body.show:
            sgh.undismiss(conn, campaign["id"], slug)
        else:
            sgh.dismiss(conn, campaign["id"], slug, body.battle_id, user["id"])
    log.info("Campaign %s: cleared marker of %s %s for battle %s by user %s", campaign["id"], slug,
             "shown" if body.show else "removed", body.battle_id, user["id"])
    return JSONResponse({"ok": True, "cleared": body.show}, headers={"Cache-Control": "no-store"})
