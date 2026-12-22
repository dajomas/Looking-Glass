"""JSON API used by the admin map editor (static/js/admin_map_editor.js)."""

import asyncio
import json
import math
from typing import Annotated, Literal

from fastapi import APIRouter, File, Form, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response
from pydantic import BaseModel, Field

from ...services import freehand, labyrinth, parties, room_notes, scrying_glass, scrying_glass_connection, scrying_glass_history
from ...repositories import campaigns as campaigns_repo
from ...repositories import fog_ops as fog_repo
from ...repositories import maps as maps_repo
from ...repositories import walls as walls_repo
from ...services.wall_type_settings import disabled_for_map
from ...services.arrow_visibility import resolve_visibility
from ...services.map_display import activate, checkpoint_if_active
from ...services.foundry_import import WallImportError, parse_wall_file
from ..access import campaign_for_manage, fog_inputs, map_for_manage
from ..deps import BadRequest, CsrfUserDep, CtxDep, UserDep
from . import notify
from .campaigns import _read_upload, apply_walls
from .wall_sources import register_routes

router = APIRouter(prefix="/api")


class Point(BaseModel):
    x: float = Field(ge=-1e7, le=1e7)
    y: float = Field(ge=-1e7, le=1e7)


def _map_payload(ctx, conn, map_id: int) -> dict:
    room_notes.reconcile_map(ctx, conn, map_id)
    m = maps_repo.get(conn, map_id)
    campaign = conn.execute("SELECT active_map_id FROM campaigns WHERE id = ?", (m["campaign_id"],)).fetchone()
    segs = walls_repo.list_for_map(conn, map_id)
    sx, sy, ox, oy = m["wall_scale_x"], m["wall_scale_y"], m["wall_offset_x"], m["wall_offset_y"]
    walls = [[round((s.x1 - ox) * sx, 2), round((s.y1 - oy) * sy, 2),
              round((s.x2 - ox) * sx, 2), round((s.y2 - oy) * sy, 2), s.kind, s.blocks] for s in segs]
    scale = ctx.fog.work_scale(m["width"], m["height"])
    spec, boundary, ops = fog_inputs(ctx, conn, map_id)
    from ...services.door_arrows import arrows as make_arrows
    arrow_objects = make_arrows(ctx.fog, spec, boundary, ops)
    from ...services.passages import entry_kind
    from ...services.portal_presentation import visible_routes
    portal_styles = [{"x1":(s.x1-ox)*sx,"y1":(s.y1-oy)*sy,"x2":(s.x2-ox)*sx,"y2":(s.y2-oy)*sy,
                      "sides":[{"role":v["role"],"kind":entry_kind(s,i)} for i,v in enumerate(s.passage["sides"])]}
                     for s in segs if s.kind == "portal"]
    return {
        "portal_styles": portal_styles,
        "portal_routes": visible_routes(spec, segs, arrow_objects),
        "ok": True,
        "id": m["id"], "cache_token": m["cache_token"], "name": m["name"], "campaign_id": m["campaign_id"],
        "width": m["width"], "height": m["height"],
        "work_scale": scale,
        "work_width": max(1, math.ceil(m["width"] * scale)), "work_height": max(1, math.ceil(m["height"] * scale)),
        "fog_version": m["fog_version"], "walls_version": m["walls_version"],
        "room_notes_version": m["room_notes_version"],
        "walls_source": m["walls_source"],
        "door_arrow_color": m["door_arrow_color"],
        "locked_door_arrow_color": m["locked_door_arrow_color"],
        "door_arrows": [{"wall_id": a.wall_id, "kind": a.kind, "polygon": a.polygon, "side": a.side, "portal": a.portal, "exit_only": a.exit_only, "secret_origin": a.secret_origin} for a in arrow_objects],
        "managed_doors": [{"wall_id": s.id, "kind": s.kind,
            "x1": (s.x1-ox)*sx, "y1": (s.y1-oy)*sy, "x2": (s.x2-ox)*sx, "y2": (s.y2-oy)*sy}
            for s in segs if s.kind in ("locked_door", "unlocked_door")],
        "door_arrows_enabled": bool(m["door_arrows_enabled"]),
        "admin_door_arrows_enabled": bool(m["door_arrows_enabled"]),
        "viewer_door_arrows_enabled": bool(m["viewer_door_arrows_enabled"]),
        "viewer_portal_arrows_enabled": bool(m["viewer_portal_arrows_enabled"]),
        "viewer_secret_arrows_enabled": bool(m["viewer_secret_arrows_enabled"]),
        "image_version": m["image_file"],
        "image_url": f"/api/maps/{map_id}/image",
        "double_reveal_image": bool(spec.alternate_image_path),
        "disabled_wall_types": disabled_for_map(conn, m),
        "calibration": {"offset_x": ox, "offset_y": oy, "scale_x": sx, "scale_y": sy,
                        "doors_block": bool(m["doors_block"])},
        "walls": walls,
        "op_count": fog_repo.count(conn, map_id),
        # I16: the setting and, in labyrinth mode, how many areas are visible / previously seen.
        "labyrinth": {**labyrinth.settings(m), "state": labyrinth.summary(ctx.fog, spec, boundary, ops)},
        "is_active": campaign["active_map_id"] == map_id,
        # I18: the party bar and, for the DM only, where each party is on this map.
        "parties": parties.payload(conn, m["campaign_id"], ctx.fog, ctx.fog.area_map(spec, boundary),
                                   ops.with_view(None), map_id),
        "live_viewers": ctx.hub.viewer_count(m["campaign_id"]),
        # I22: one point in each free-hand area (the areas themselves: freehand.png).
        "freehand": [[x, y] for x, y in freehand.points(conn, map_id)],
        "freehand_state": _freehand_state(ctx, conn, map_id, spec, boundary, ops),
    }


def _freehand_state(ctx, conn, map_id, spec, boundary, ops) -> dict:
    """I22: where the parties on this map are, as far as free-hand areas go. ``active``: the
    active party's point when it is in a free-hand area (else None); ``any``: whether any
    party on this map (the group, when not split) is in one."""
    if not ops.freehand:
        return {"active": None, "any": False}
    area = ctx.fog.area_map(spec, boundary)
    replay = ctx.fog.replay(area, ops.with_view(None))

    def inside(party):
        point = replay.location(party)
        return point if point is not None and ctx.fog.label_at(area, *point) in replay.freehand else None
    if replay.parties:
        present = [row[0] for row in conn.execute(
            "SELECT party FROM campaign_parties WHERE map_id=? ORDER BY party", (map_id,))]
    else:
        present = [None]
    active = fog_repo.active_party(conn, map_id)
    point = inside(active) if active in present else None
    return {"active": list(point) if point else None, "any": any(inside(p) for p in present)}


@router.get("/maps/{map_id}")
def get_map(ctx: CtxDep, user: UserDep, map_id: int):
    with ctx.db.connect() as conn:
        map_for_manage(conn, user, map_id)
        return _map_payload(ctx, conn, map_id)


@router.get("/maps/{map_id}/image")
def map_image(ctx: CtxDep, user: UserDep, map_id: int):
    with ctx.db.connect() as conn:
        m, _ = map_for_manage(conn, user, map_id)
    return FileResponse(ctx.settings.maps_dir / m["image_file"], headers={"Cache-Control": "no-store"})


@router.get("/maps/{map_id}/fog.png")
async def fog_mask(ctx: CtxDep, user: UserDep, map_id: int):
    """What the DM sees uncovered: every party together when the party is split (I18)."""
    with ctx.db.connect() as conn:
        map_for_manage(conn, user, map_id)
        spec, segs, ops = fog_inputs(ctx, conn, map_id, view=None)
    png = await asyncio.to_thread(ctx.fog.admin_mask_png, spec, segs, ops)
    return Response(png, media_type="image/png", headers={"Cache-Control": "no-store"})


@router.get("/maps/{map_id}/labyrinth.png")
async def labyrinth_overlay(ctx: CtxDep, user: UserDep, map_id: int):
    """I16: DM-only tint of areas seen before in labyrinth mode (transparent elsewhere)."""
    with ctx.db.connect() as conn:
        _, campaign = map_for_manage(conn, user, map_id)
        spec, segs, ops = fog_inputs(ctx, conn, map_id, view=None)
        colours = parties.colours(conn, campaign["id"])   # I18: each party's areas in its colour
    png = await asyncio.to_thread(ctx.fog.labyrinth_png, spec, segs, ops, colours)
    return Response(png, media_type="image/png", headers={"Cache-Control": "no-store"})


class LabyrinthIn(BaseModel):
    enabled: bool
    size: int = Field(ge=labyrinth.MIN_SIZE, le=labyrinth.MAX_SIZE)
    explored: bool = False
    # Turning off: the areas seen before (dimmed for players) are hidden (default) or revealed.
    seen: Literal["hide", "reveal"] = "hide"


@router.post("/maps/{map_id}/labyrinth")
async def set_labyrinth(ctx: CtxDep, user: CsrfUserDep, map_id: int, body: LabyrinthIn):
    """I16: labyrinth mode on or off, its size and the dimmed view for players. Off keeps the map as it is."""
    with ctx.db.connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        map_for_manage(conn, user, map_id)
        spec, segs, ops = fog_inputs(ctx, conn, map_id)
        try:
            reverted = labyrinth.update(conn, ctx.fog, spec, segs, map_id, body.enabled, body.size, body.explored,
                                        user["id"], reveal_seen=body.seen == "reveal")
        except ValueError as exc:
            raise BadRequest(str(exc)) from None
        checkpoint_if_active(conn, map_id)
        payload = {**_map_payload(ctx, conn, map_id), "reverted_rooms": reverted}
    await notify.map_changed(ctx, map_id, "fog")
    return payload


@router.get("/maps/{map_id}/viewer-preview")
async def viewer_preview(ctx: CtxDep, user: UserDep, map_id: int, party: int | None = None):
    """Exactly what the players get for this map; ``party``: what that party sees (I18)."""
    with ctx.db.connect() as conn:
        _, campaign = map_for_manage(conn, user, map_id)
        view = fog_repo.ACTIVE
        if party is not None:
            if not conn.execute("SELECT 1 FROM campaign_parties WHERE campaign_id=? AND party=?",
                                (campaign["id"], party)).fetchone():
                raise BadRequest("No such party.")
            view = party
        spec, segs, ops = fog_inputs(ctx, conn, map_id, view)
    content = await asyncio.to_thread(ctx.fog.viewer_bytes, spec, segs, ops)
    return Response(content, media_type=ctx.fog.viewer_media_type, headers={"Cache-Control": "no-store"})


async def _fog_op(ctx, user, map_id: int, op: str, point: Point | None = None, scope: str = "party") -> dict:
    """``scope`` "all": the step is for every party, not only the active one (I18)."""
    info: dict = {}
    with ctx.db.connect() as conn:
        map_for_manage(conn, user, map_id)
        spec, segs, ops = fog_inputs(ctx, conn, map_id)
        if point is not None:
            if not (0 <= point.x < spec.width and 0 <= point.y < spec.height):
                raise BadRequest("Point is outside the map.")
            area = await asyncio.to_thread(ctx.fog.area_map, spec, segs)
            res = ctx.fog.describe_click(area, point.x, point.y)
            if not res.label:
                raise BadRequest("No open area at that point (clicked on a wall?).")
            info = {"area_fraction": round(res.fraction, 4), "leak_warning": res.leak_warning}
            revealed = res.label in ctx.fog.revealed_labels(area, ops)
            if op == "reveal" and revealed and ops.labyrinth:
                # Labyrinth mode (I16): revealing a visible area moves it to the newest place.
                state = ctx.fog.labyrinth_state(area, ops, ops.labyrinth)
                revealed = not state.all_mode and bool(state.window) and next(reversed(state.window)) == res.label
            if (op == "reveal" and revealed) or (op == "hide" and not revealed):
                return {**_map_payload(ctx, conn, map_id), **info, "changed": False}

        if op == "undo":
            if not fog_repo.undo(conn, map_id):
                raise BadRequest("Nothing to undo.")
        else:
            fog_repo.add(conn, map_id, op, point.x if point else None, point.y if point else None, user["id"],
                         None if scope == "all" else fog_repo.ACTIVE)
            labyrinth.revert_rooms(conn, ctx.fog, spec, segs, ops)
        maps_repo.bump_fog(conn, map_id)
        checkpoint_if_active(conn, map_id)
        payload = {**_map_payload(ctx, conn, map_id), **info}
    await notify.map_changed(ctx, map_id, "fog")
    return payload


@router.post("/maps/{map_id}/reveal")
async def reveal(ctx: CtxDep, user: CsrfUserDep, map_id: int, point: Point):
    return await _fog_op(ctx, user, map_id, "reveal", point)


@router.post("/maps/{map_id}/hide")
async def hide(ctx: CtxDep, user: CsrfUserDep, map_id: int, point: Point):
    return await _fog_op(ctx, user, map_id, "hide", point)


@router.post("/maps/{map_id}/reveal-all")
async def reveal_all(ctx: CtxDep, user: CsrfUserDep, map_id: int, scope: Literal["party", "all"] = "party"):
    return await _fog_op(ctx, user, map_id, "reveal_all", scope=scope)


@router.post("/maps/{map_id}/reset")
async def reset(ctx: CtxDep, user: CsrfUserDep, map_id: int, scope: Literal["party", "all"] = "party"):
    """Hide everything for the active party, or with ``scope=all`` for everyone (which also
    resets doors and passages; a party's own reset leaves them as they are)."""
    return await _fog_op(ctx, user, map_id, "hide_all", scope=scope)


@router.post("/maps/{map_id}/undo")
async def undo(ctx: CtxDep, user: CsrfUserDep, map_id: int):
    return await _fog_op(ctx, user, map_id, "undo")


@router.get("/maps/{map_id}/freehand.png")
async def freehand_overlay(ctx: CtxDep, user: UserDep, map_id: int):
    """I22: DM-only hatching of the free-hand areas (transparent elsewhere)."""
    with ctx.db.connect() as conn:
        map_for_manage(conn, user, map_id)
        spec, segs, _ = fog_inputs(ctx, conn, map_id, view=None)
        points = freehand.points(conn, map_id)
    png = await asyncio.to_thread(ctx.fog.freehand_png, spec, segs, points)
    return Response(png, media_type="image/png", headers={"Cache-Control": "no-store"})


@router.post("/maps/{map_id}/freehand-areas/toggle")
async def toggle_freehand_area(ctx: CtxDep, user: CsrfUserDep, map_id: int, point: Point):
    """I22: make the area at the point a free-hand area, or an ordinary one again."""
    with ctx.db.connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        map_for_manage(conn, user, map_id)
        spec, segs, _ = fog_inputs(ctx, conn, map_id)
        if not (0 <= point.x < spec.width and 0 <= point.y < spec.height):
            raise BadRequest("Point is outside the map.")
        try:
            marked = await asyncio.to_thread(freehand.toggle, conn, ctx.fog, spec, segs, map_id, point.x, point.y)
        except ValueError as exc:
            raise BadRequest(str(exc)) from None
        maps_repo.bump_fog(conn, map_id)
        checkpoint_if_active(conn, map_id)
        payload = {**_map_payload(ctx, conn, map_id), "marked": marked}
    await notify.map_changed(ctx, map_id, "fog")
    return payload


class StrokeIn(BaseModel):
    op: Literal["erase", "paint"]
    shape: Literal["circle", "square", "area", "all"]
    size: float = Field(ge=freehand.MIN_SIZE, le=freehand.MAX_SIZE)
    points: list[tuple[float, float]] = Field(min_length=1, max_length=freehand.MAX_POINTS)
    # Ctrl+drag (shown live): the first request makes the step, later ones extend it.
    stroke_id: int | None = None
    done: bool = True
    scope: Literal["party", "all"] = "party"


@router.post("/maps/{map_id}/strokes")
async def stroke(ctx: CtxDep, user: CsrfUserDep, map_id: int, body: StrokeIn):
    """I22: an eraser stroke in a free-hand area; ``erase`` uncovers, ``paint`` covers again.
    Shape ``area`` does the whole area of its point; ``all`` (paint only) covers every
    free-hand area again."""
    with ctx.db.connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        map_for_manage(conn, user, map_id)
        spec, segs, ops = fog_inputs(ctx, conn, map_id)
        if body.shape == "all" and (body.op != "paint" or body.stroke_id is not None):
            raise BadRequest("Only covering again works on every free-hand area.")
        if body.shape == "area" and (body.stroke_id is not None or len(body.points) != 1):
            raise BadRequest("A whole-area stroke has one point.")
        try:
            text = freehand.parse({"shape": body.shape, "size": body.size,
                                   "points": [list(p) for p in body.points]}, spec.width, spec.height)
        except ValueError as exc:
            raise BadRequest(str(exc)) from None
        x, y = json.loads(text)["points"][0]
        if body.shape != "all":
            area = await asyncio.to_thread(ctx.fog.area_map, spec, segs)
            label = ctx.fog.label_at(area, x, y)
            if not label or label not in {ctx.fog.label_at(area, *p) for p in ops.freehand}:
                raise BadRequest("Strokes start in a free-hand area.")
        if body.stroke_id is None:
            stroke_id = fog_repo.add(conn, map_id, body.op, x, y, user["id"],
                                     None if body.scope == "all" else fog_repo.ACTIVE, stroke=text)
        else:
            stroke_id = body.stroke_id
            newest = conn.execute("SELECT id, op, x, y FROM fog_ops WHERE map_id=? ORDER BY id DESC LIMIT 1",
                                  (map_id,)).fetchone()
            if not newest or newest[0] != stroke_id or newest[1] != body.op or (newest[2], newest[3]) != (x, y):
                raise BadRequest("That stroke can no longer be extended.")
            conn.execute("UPDATE fog_ops SET stroke=? WHERE id=?", (text, stroke_id))
        labyrinth.revert_rooms(conn, ctx.fog, spec, segs, ops)
        version = maps_repo.bump_fog(conn, map_id)
        if body.done:
            checkpoint_if_active(conn, map_id)
            payload = {**_map_payload(ctx, conn, map_id), "stroke_id": stroke_id}
        else:
            payload = {"ok": True, "stroke_id": stroke_id, "fog_version": version}
    await notify.map_changed(ctx, map_id, "fog")
    return payload


from .calibration import CalibrationIn, register_calibration

calibration = register_calibration(router, _map_payload)


@router.post("/maps/{map_id}/walls/inspect")
async def inspect_walls(ctx: CtxDep, user: CsrfUserDep, map_id: int, file: Annotated[UploadFile, File()]):
    with ctx.db.connect() as conn:
        m, _ = map_for_manage(conn, user, map_id)
    raw = await _read_upload(ctx, file)
    try:
        from ...services.foundry_import import validated_calibration
        sets = parse_wall_file(raw, file.filename or "")
        calibrations = [validated_calibration(s, m["width"], m["height"]) for s in sets]
    except WallImportError as exc:
        raise BadRequest(str(exc))
    return {"ok": True, "scenes": [
        {"index": i, "name": s.name, "format": s.source_format, "walls": len(s.segments),
         "doors": sum(1 for w in s.segments if w.kind in ("door", "secret", "locked_door", "unlocked_door")),
         "scene_width": s.scene_width, "scene_height": s.scene_height,
         "calibration": vars_cal(calibrations[i])}
        for i, s in enumerate(sets)]}


def vars_cal(c) -> dict:
    return {"offset_x": c.offset_x, "offset_y": c.offset_y, "scale_x": c.scale_x, "scale_y": c.scale_y}


@router.post("/maps/{map_id}/walls")
async def import_walls(ctx: CtxDep, user: CsrfUserDep, map_id: int, file: Annotated[UploadFile, File()],
                       scene_index: Annotated[int, Form()] = 0,
                       use_scene_calibration: Annotated[bool, Form()] = True):
    raw = await _read_upload(ctx, file)
    with ctx.db.connect() as conn:
        m, _ = map_for_manage(conn, user, map_id)
        try:
            count, scene = apply_walls(ctx, conn, m, raw, file.filename or "walls", scene_index, use_scene_calibration)
        except WallImportError as exc:
            raise BadRequest(str(exc))
        payload = {**_map_payload(ctx, conn, map_id), "imported": count, "scene": scene}
    await notify.map_changed(ctx, map_id, "walls")
    return payload


@router.delete("/maps/{map_id}/walls")
async def clear_walls(ctx: CtxDep, user: CsrfUserDep, map_id: int):
    with ctx.db.connect() as conn:
        map_for_manage(conn, user, map_id)
        walls_repo.clear(conn, map_id)
        maps_repo.set_walls_source(conn, map_id, "")
        ctx.fog.invalidate(map_id)
        payload = _map_payload(ctx, conn, map_id)
    await notify.map_changed(ctx, map_id, "walls")
    return payload


class ActiveMapIn(BaseModel):
    map_id: int | None = None
    fog_action: Literal["restore", "reset"] | None = None


@router.post("/campaigns/{campaign_id}/active")
async def api_set_active(ctx: CtxDep, user: CsrfUserDep, campaign_id: int, body: ActiveMapIn):
    mid = body.map_id
    with ctx.db.connect() as conn:
        campaign_for_manage(conn, user, campaign_id)
        if mid is not None:
            m = maps_repo.get(conn, int(mid))
            if m is None or m["campaign_id"] != campaign_id:
                raise BadRequest("Map does not belong to this campaign.")
        try:
            activate(conn, campaign_id, mid, body.fog_action, user["id"])
        except ValueError as exc:
            raise BadRequest(str(exc))
    if mid is not None:
        ctx.fog.invalidate(mid)
    await notify.campaign_changed(ctx, campaign_id, "active-map")
    return JSONResponse({"ok": True, "active_map_id": mid})


register_routes(router, _map_payload)


from .display_options import register_display_options  # noqa: E402

register_display_options(router)


from .wall_types import register_wall_types  # noqa: E402

register_wall_types(router, _map_payload)


class DoorArrowAppearanceIn(BaseModel):
    viewer_portal_enabled: bool | None = Field(default=None, strict=True)
    viewer_secret_enabled: bool | None = Field(default=None, strict=True)
    admin_enabled: bool | None = Field(default=None, strict=True)
    viewer_enabled: bool | None = Field(default=None, strict=True)
    locked_color: str | None = Field(default=None, pattern=r"^#[0-9a-fA-F]{6}$")
    color: str | None = Field(default=None, pattern=r"^#[0-9a-fA-F]{6}$")
    enabled: bool | None = Field(default=None, strict=True)


@router.post("/maps/{map_id}/door-arrows")
async def set_door_arrows(ctx: CtxDep, user: CsrfUserDep, map_id: int, body: DoorArrowAppearanceIn):
    with ctx.db.connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        m, _ = map_for_manage(conn, user, map_id)
        color = body.color.lower() if body.color is not None else m["door_arrow_color"]
        admin_enabled, viewer_enabled = resolve_visibility(m, enabled=body.enabled,
            admin_enabled=getattr(body, "admin_enabled", None), viewer_enabled=getattr(body, "viewer_enabled", None))
        locked_color = body.locked_color.lower() if body.locked_color is not None else m["locked_door_arrow_color"]
        portal_update = getattr(body, "viewer_portal_enabled", None)
        secret_update = getattr(body, "viewer_secret_enabled", None)
        portal_enabled = bool(m["viewer_portal_arrows_enabled"]) if portal_update is None else portal_update
        secret_enabled = bool(m["viewer_secret_arrows_enabled"]) if secret_update is None else secret_update
        conn.execute("UPDATE maps SET viewer_portal_arrows_enabled = ?, viewer_secret_arrows_enabled = ? WHERE id = ?",
                     (int(portal_enabled), int(secret_enabled), map_id))
        conn.execute("UPDATE maps SET door_arrow_color = ?, door_arrows_enabled = ?, viewer_door_arrows_enabled = ?, locked_door_arrow_color = ? WHERE id = ?",
                     (color, int(admin_enabled), int(viewer_enabled), locked_color, map_id))
        viewer_changed = (portal_enabled != bool(m["viewer_portal_arrows_enabled"]) or
                          secret_enabled != bool(m["viewer_secret_arrows_enabled"]) or viewer_enabled != bool(m["viewer_door_arrows_enabled"]) or
                          color != m["door_arrow_color"] or locked_color != m["locked_door_arrow_color"])
        if viewer_changed:
            maps_repo.bump_fog(conn, map_id)
        payload = _map_payload(ctx, conn, map_id)
    if viewer_changed:
        await notify.map_changed(ctx, map_id, "appearance")
    return payload


@router.get("/maps/{map_id}/door-arrows.png")
async def door_arrows(ctx: CtxDep, user: UserDep, map_id: int):
    with ctx.db.connect() as conn:
        map_for_manage(conn, user, map_id)
        spec, segs, ops = fog_inputs(ctx, conn, map_id)
    png = await asyncio.to_thread(ctx.fog.door_arrows_png, spec, segs, ops)
    return Response(png, media_type="image/png", headers={"Cache-Control": "no-store"})


class DoorArrowClickIn(Point):
    cache_token: str = Field(max_length=128)
    walls_version: int = Field(ge=0)
    fog_version: int = Field(ge=0)


@router.post("/maps/{map_id}/door-arrows/reveal")
async def reveal_door_arrow(ctx: CtxDep, user: CsrfUserDep, map_id: int, body: DoorArrowClickIn):
    from ...services.door_arrows import target_at
    with ctx.db.connect() as conn:
        # Serialize validation and mutation so duplicate/stale clicks cannot reveal twice.
        conn.execute("BEGIN IMMEDIATE")
        m, _ = map_for_manage(conn, user, map_id)
        if (m["cache_token"], m["walls_version"], m["fog_version"]) != (
                body.cache_token, body.walls_version, body.fog_version):
            raise BadRequest("The map changed. Refresh and click the arrow again.")
        spec, segs, ops = fog_inputs(ctx, conn, map_id)
        target = target_at(ctx.fog, spec, segs, ops, body.x, body.y)
        if target is None:
            raise BadRequest("No enabled door arrow at that point. Refresh the map.")
        area = ctx.fog.area_map(spec, segs)
        res = ctx.fog.describe_click(area, *target)
        if res.label in ctx.fog.revealed_labels(area, ops):
            return {**_map_payload(ctx, conn, map_id), "area_fraction": round(res.fraction,4), "leak_warning": res.leak_warning}
        fog_repo.add(conn, map_id, "reveal", *target, user["id"])
        labyrinth.revert_rooms(conn, ctx.fog, spec, segs, ops)
        maps_repo.bump_fog(conn, map_id)
        checkpoint_if_active(conn, map_id)
        payload = {**_map_payload(ctx, conn, map_id), "area_fraction": round(res.fraction, 4),
                   "leak_warning": res.leak_warning}
    await notify.map_changed(ctx, map_id, "fog")
    return payload


from .door_states import register_door_states  # noqa: E402
register_door_states(router, _map_payload)

from .parties import register_parties  # noqa: E402
register_parties(router, _map_payload)


from .map_transitions import router as transitions_router
router.include_router(transitions_router)


class RoomPoint(Point):
    pass

class RoomNoteIn(Point):
    area_key: str = Field(min_length=64, max_length=64, strict=True)
    name: str = Field(default="", max_length=200)
    markdown: str = Field(default="", max_length=100000)
    revision: int = Field(ge=0, strict=True)
    cache_token: str = Field(min_length=1, max_length=128, strict=True)
    walls_version: int = Field(ge=0, strict=True)
    room_notes_version: int = Field(ge=0, strict=True)


def _room_at(ctx, conn, map_id, point):
    room_notes.reconcile_map(ctx, conn, map_id)
    spec, segments, ops = fog_inputs(ctx, conn, map_id)
    if not (0 <= point.x < spec.width and 0 <= point.y < spec.height):
        raise BadRequest("Point is outside the map.")
    area = ctx.fog.area_map(spec, segments)
    # Room selection does not snap wall pixels into adjacent rooms.
    label = int(area.labels[int(point.y * area.scale), int(point.x * area.scale)])
    if not label:
        raise BadRequest("Select the interior of a room, not a wall.")
    key = room_notes.area_key(area, label, spec.width, spec.height)
    return room_notes.payload(conn, map_id, key, label in ctx.fog.revealed_labels(area, ops))


@router.post("/maps/{map_id}/room-at")
def room_at(ctx: CtxDep, user: CsrfUserDep, map_id: int, point: RoomPoint):
    with ctx.db.connect() as conn:
        map_for_manage(conn, user, map_id)
        return {"ok": True, **_room_at(ctx, conn, map_id, point)}


def _require_current_room(current, submitted):
    fields = ("cache_token", "walls_version", "room_notes_version", "area_key", "revision")
    if any(current[field] != getattr(submitted, field) for field in fields):
        raise BadRequest(
            "Room geometry or notes changed. Your draft has not been applied. "
            "Copy any draft you want to keep, then select the room again before saving."
        )


@router.post("/maps/{map_id}/room-notes")
def save_room_note(ctx: CtxDep, user: CsrfUserDep, map_id: int, body: RoomNoteIn):
    with ctx.db.connect() as conn:
        # Serialize authorization, reconciliation, validation and mutation.
        conn.execute("BEGIN IMMEDIATE")
        map_for_manage(conn, user, map_id)
        current = _room_at(ctx, conn, map_id, body)
        _require_current_room(current, body)
        result = conn.execute(
            """INSERT INTO room_notes(map_id,area_key,x,y,name,markdown)
            VALUES(?,?,?,?,?,?)
            ON CONFLICT(map_id,area_key) DO UPDATE SET name=excluded.name,
            markdown=excluded.markdown,revision=room_notes.revision+1
            WHERE room_notes.revision=?""",
            (map_id, body.area_key, body.x, body.y, body.name.strip(),
             body.markdown, body.revision),
        )
        if result.rowcount != 1:
            raise BadRequest("Room notes changed while saving. Select the room again before saving.")
        updated = _room_at(ctx, conn, map_id, body)
        return JSONResponse({"ok": True, **updated}, headers={"Cache-Control": "no-store"})


@router.get("/maps/{map_id}/room-notes")
def list_room_notes(ctx: CtxDep, user: UserDep, map_id: int):
    with ctx.db.connect() as conn:
        map_for_manage(conn, user, map_id)
        room_notes.reconcile_map(ctx, conn, map_id)
        result = []
        for row in conn.execute("SELECT * FROM room_notes WHERE map_id=? ORDER BY name", (map_id,)):
            try:
                current = _room_at(ctx, conn, map_id, Point(x=row["x"], y=row["y"]))
            except BadRequest:
                current = None
            active = current is not None and current["area_key"] == row["area_key"]
            result.append({"area_key": row["area_key"], "name": row["name"], "x": row["x"], "y": row["y"],
                           "active": active, "revealed": active and current["revealed"]})
        return {"ok": True, "rooms": result}


@router.get("/maps/{map_id}/room-note-library")
def room_note_library(ctx: CtxDep, user: UserDep, map_id: int):
    from ...services import room_note_import
    with ctx.db.connect() as conn:
        map_for_manage(conn, user, map_id)
        room_notes.reconcile_map(ctx, conn, map_id)
        return {"ok": True, "entries": room_note_import.list_entries(conn, map_id)}


@router.post("/maps/{map_id}/room-list")
def room_list(ctx: CtxDep, user: CsrfUserDep, map_id: int):
    """Named rooms with battle-setup status; POST with CSRF as it may sign in to Scrying Glass."""
    from ...services import room_overview
    with ctx.db.connect() as conn:
        _, campaign = map_for_manage(conn, user, map_id)
        room_notes.reconcile_map(ctx, conn, map_id)
        rooms = room_overview.named_rooms(conn, map_id)
        campaign_name = campaign["name"]
        source = scrying_glass_connection.source_for(conn, ctx.settings.section("scrying_glass"), campaign["id"], campaign_name)
        link = scrying_glass_history.linked(conn, ctx.settings.section("scrying_glass"), campaign["id"])
    # The DB connection is closed before any outbound request.
    result = room_overview.with_setups(ctx.settings.section("scrying_glass"), campaign_name, rooms, source)
    cleared = scrying_glass_history.cleared_names(scrying_glass_history.history_for(campaign["id"], link),
                                                  [r["name"] for r in rooms])
    if link is not None:  # I12: only a campaign-token connection has a battle history
        for room in result["rooms"]:
            room["cleared"] = room["name"] in cleared
    return JSONResponse({"ok": True, **result}, headers={"Cache-Control": "no-store"})


MAX_EXPORT_SETUPS = 100


def _export_response(m, rooms):
    from urllib.parse import quote
    from ...services import room_overview
    name = room_overview.filename(m["name"])
    return Response(room_overview.markdown(rooms), media_type="text/markdown; charset=utf-8",
                    headers={"Cache-Control": "no-store",
                             "Content-Disposition": f"attachment; filename=\"{name}\"; filename*=UTF-8''{quote(name)}"})


@router.get("/maps/{map_id}/room-export.md")
def room_export(ctx: CtxDep, user: UserDep, map_id: int):
    from ...services import room_overview
    with ctx.db.connect() as conn:
        m, _ = map_for_manage(conn, user, map_id)
        room_notes.reconcile_map(ctx, conn, map_id)
        rooms = room_overview.named_rooms(conn, map_id)
    return _export_response(m, rooms)


@router.post("/maps/{map_id}/room-export.md")
def room_export_with_monsters(ctx: CtxDep, user: CsrfUserDep, map_id: int):
    """I10: the export with each room's battle-setup monster tables; POST with CSRF as it calls Scrying Glass."""
    from ...services import room_overview
    raw = ctx.settings.section("scrying_glass")
    with ctx.db.connect() as conn:
        m, campaign = map_for_manage(conn, user, map_id)
        room_notes.reconcile_map(ctx, conn, map_id)
        rooms = room_overview.named_rooms(conn, map_id)
        try:
            token, row = scrying_glass_connection.token_for(conn, raw, campaign["id"])
        except scrying_glass_connection.ConnectionError_ as exc:
            raise BadRequest(str(exc)) from None
        if token is None:
            raise BadRequest("Monster tables need a Scrying Glass connection with a campaign token.")
        source = scrying_glass_connection.source_for(conn, raw, campaign["id"], campaign["name"])
        sg_campaign_id = row["sg_campaign_id"]
        dismissed = scrying_glass_history.dismissals(conn, campaign["id"])
    listed = room_overview.with_setups(raw, campaign["name"], rooms, source)
    try:
        battles = scrying_glass_history.history.get(campaign["id"], token, sg_campaign_id)["battles"]
        history_error = None
    except scrying_glass_connection.ConnectionError_ as exc:
        battles, history_error = [], str(exc)
    if not listed["verified"]:
        raise BadRequest(listed["message"] or "Scrying Glass could not list the battle setups.")
    budget = MAX_EXPORT_SETUPS
    for room, status in zip(rooms, listed["rooms"]):
        names = status.get("setup_names") or []
        room["setups"] = scrying_glass_connection.monsters_for(campaign["id"], token, sg_campaign_id, names[:budget])
        room["setups"] += [{"name": n, "error": "not read (export limit of 100 battle setups)"} for n in names[budget:]]
        budget = max(0, budget - len(names))
        slug = scrying_glass.setup_slug(room["name"])
        state = scrying_glass_history.room_state(battles, slug, dismissed.get(slug))
        if history_error and names:
            room["history"] = {"error": history_error}
        elif state["battles"]:
            room["history"] = state   # rooms never fought in get no section
    return _export_response(m, rooms)


@router.post("/maps/{map_id}/room-note-library/import")
async def import_room_note_library(ctx: CtxDep, user: CsrfUserDep, map_id: int,
                                   file: Annotated[UploadFile, File()]):
    from ...services import room_note_import
    with ctx.db.connect() as conn:
        map_for_manage(conn, user, map_id)
    raw = await file.read(room_note_import.MAX_BYTES + 1)
    try:
        parsed = room_note_import.parse(raw)
    except room_note_import.ImportError as exc:
        raise BadRequest(str(exc))
    with ctx.db.connect() as conn:
        map_for_manage(conn, user, map_id)
        conn.execute("BEGIN IMMEDIATE")
        room_notes.reconcile_map(ctx, conn, map_id)
        added = room_note_import.store(conn, map_id, parsed["entries"])
        return {"ok": True, "added": added, "sections": len(parsed["entries"]),
                "heading_level": parsed["level"], "ignored_preamble": parsed["ignored_preamble"],
                "entries": room_note_import.list_entries(conn, map_id)}


class RoomEditOverlayIn(Point):
    area_key: str = Field(min_length=64, max_length=64)


@router.post("/maps/{map_id}/room-edit-overlay")
def room_edit_overlay(ctx: CtxDep, user: CsrfUserDep, map_id: int, body: RoomEditOverlayIn):
    import base64
    with ctx.db.connect() as conn:
        map_for_manage(conn, user, map_id)
        current = _room_at(ctx, conn, map_id, body)
        if current["area_key"] != body.area_key:
            raise BadRequest("Room geometry changed. Select the room again to restore the edit highlight.")
        spec, segments, _ = fog_inputs(ctx, conn, map_id)
        area = ctx.fog.area_map(spec, segments)
        label = int(area.labels[int(body.y * area.scale), int(body.x * area.scale)])
        png = room_notes.edit_mask_png(area, label)
        return {"ok": True, "area_key": body.area_key, "png": base64.b64encode(png).decode("ascii")}


@router.delete("/maps/{map_id}/room-note-library/{entry_id}")
def delete_imported_room_note(ctx: CtxDep, user: CsrfUserDep, map_id: int, entry_id: int):
    from ...services import room_note_import
    with ctx.db.connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        map_for_manage(conn, user, map_id)
        try:
            room_notes.reconcile_map(ctx, conn, map_id)
            room_note_import.delete_unassigned(conn, map_id, entry_id)
        except room_note_import.ImportError as exc:
            raise BadRequest(str(exc))
        room_notes.reconcile_map(ctx, conn, map_id)
        return {"ok": True, "entries": room_note_import.list_entries(conn, map_id)}


@router.post("/maps/{map_id}/room-name-overlay")
def room_name_overlay(ctx: CtxDep, user: CsrfUserDep, map_id: int):
    """Named / unnamed coverage; POST with CSRF as the battle-setup check may sign in to Scrying Glass."""
    import base64
    from ...services import room_overview
    with ctx.db.connect() as conn:
        _, campaign = map_for_manage(conn, user, map_id)
        spec, segments, _ = fog_inputs(ctx, conn, map_id)
        area = ctx.fog.area_map(spec, segments)
        room_notes.reconcile_map(ctx, conn, map_id)
        rows = [dict(r) for r in conn.execute("SELECT area_key,x,y,name FROM room_notes WHERE map_id=?", (map_id,))]
        rooms = room_overview.named_rooms(conn, map_id)
        campaign_name = campaign["name"]
        source = scrying_glass_connection.source_for(conn, ctx.settings.section("scrying_glass"), campaign["id"], campaign_name)
        link = scrying_glass_history.linked(conn, ctx.settings.section("scrying_glass"), campaign["id"])
    # The DB connection is closed before any outbound request.
    setups = room_overview.with_setups(ctx.settings.section("scrying_glass"), campaign_name, rooms, source)
    battle_names = frozenset(r["name"] for r in setups["rooms"] if r.get("setup_names"))
    cleared_names = scrying_glass_history.cleared_names(scrying_glass_history.history_for(campaign["id"], link),
                                                        [r["name"] for r in rooms])
    png, named, unnamed, battle, cleared = room_notes.name_status_png(area, rows, spec.width, spec.height,
                                                                      battle_names, cleared_names)
    return JSONResponse({"ok": True, "png": base64.b64encode(png).decode("ascii"),
                         "named": named, "unnamed": unnamed, "battle": battle, "cleared": cleared,
                         "scrying_glass": {k: setups[k] for k in ("enabled", "verified", "message")}},
                        headers={"Cache-Control": "no-store"})


@router.post("/maps/{map_id}/room-note-library/{entry_id}/unassign")
def unassign_imported_room_note(ctx: CtxDep, user: CsrfUserDep, map_id: int, entry_id: int):
    from ...services import room_note_import
    with ctx.db.connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        map_for_manage(conn, user, map_id)
        room_notes.reconcile_map(ctx, conn, map_id)
        try:
            keys = room_note_import.unassign(conn, map_id, entry_id)
        except room_note_import.ImportError as exc:
            raise BadRequest(str(exc))
        return {"ok": True, "unassigned": len(keys), "area_keys": keys,
                "entries": room_note_import.list_entries(conn, map_id)}
