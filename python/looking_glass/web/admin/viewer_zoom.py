"""Authorized, ephemeral camera commands for viewers and the battle screen; no fog/door writes.

A DM double-click zooms player screens (viewer port) to the room and toggles the
battle screen (battle port): it shows that room, or goes blank when it already did.
"""
import asyncio
from uuid import uuid4
from fastapi import APIRouter
from pydantic import BaseModel, Field
from ...services.viewer_area import revealed_area_bounds, revealed_label
from ..access import campaign_for_manage, map_for_manage, fog_inputs
from ..deps import CtxDep, CsrfUserDep, BadRequest

router = APIRouter(prefix="/api")


class ViewerZoomIn(BaseModel):
    x: float = Field(ge=0,le=1e7,allow_inf_nan=False)
    y: float = Field(ge=0,le=1e7,allow_inf_nan=False)
    cache_token: str = Field(min_length=1,max_length=128)
    walls_version: int = Field(ge=0)
    fog_version: int = Field(ge=0)


def check_target(row,campaign,body):
    if campaign["active_map_id"] != row["id"]:
        raise BadRequest("This map is not shown to players. Show it first to control viewer zoom.")
    if (row["cache_token"],row["walls_version"],row["fog_version"]) != (body.cache_token,body.walls_version,body.fog_version):
        raise BadRequest("The map changed; refresh and double-click again.")


@router.post("/maps/{map_id}/viewer-zoom")
async def viewer_zoom(ctx: CtxDep,user: CsrfUserDep,map_id: int,body: ViewerZoomIn):
    with ctx.db.connect() as conn:
        conn.execute("BEGIN")
        row,campaign = map_for_manage(conn,user,map_id)
        check_target(row,campaign,body)
        spec,segs,ops = fog_inputs(ctx,conn,map_id)
        campaign_id = row["campaign_id"]
        version = f"{row['id']}:{row['cache_token']}-{row['walls_version']}-{row['fog_version']}"
    def locate():
        return (revealed_area_bounds(ctx.fog,spec,segs,ops,body.x,body.y),
                revealed_label(ctx.fog,spec,segs,ops,body.x,body.y))
    bounds,label = await asyncio.to_thread(locate)
    with ctx.db.connect() as conn:
        row,campaign = map_for_manage(conn,user,map_id)
        check_target(row,campaign,body)
    if bounds is None or label is None:
        return {"ok":True,"sent":False,"reason":"not-revealed","viewers":0,"battle":None,"battle_screens":0}
    viewers = ctx.hub.viewer_count(campaign_id)
    if viewers:
        await ctx.hub.publish(campaign_id,{"type":"viewer-zoom","command_id":uuid4().hex,
            "version":version,"point":{"x":body.x,"y":body.y}})
    battle = ctx.battle.toggle(campaign_id,row,label,body.x,body.y)
    await ctx.hub.publish(campaign_id,{"type":"battle-focus","state":battle})
    return {"ok":True,"sent":bool(viewers),"viewers":viewers,"battle":battle,
            "battle_screens":ctx.hub.viewer_count(campaign_id,"battle")}


@router.post("/campaigns/{campaign_id}/battle/clear")
async def battle_clear(ctx: CtxDep,user: CsrfUserDep,campaign_id: int):
    with ctx.db.connect() as conn:
        campaign_for_manage(conn,user,campaign_id)
    cleared = ctx.battle.clear(campaign_id)
    await ctx.hub.publish(campaign_id,{"type":"battle-focus","state":"cleared"})
    return {"ok":True,"cleared":cleared,"battle_screens":ctx.hub.viewer_count(campaign_id,"battle")}
