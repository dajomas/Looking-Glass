"""Split party (I18): the DM's party bar in the fog panel."""
import asyncio

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

from ...repositories import fog_ops as fog_repo
from ...repositories import maps as maps_repo
from ...services import labyrinth, parties
from ...services.map_display import checkpoint_if_active
from ..access import fog_inputs, map_for_manage
from ..deps import BadRequest, CsrfUserDep, CtxDep
from . import notify


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SplitIn(_Strict):
    name: str | None = Field(default=None, max_length=parties.NAME_LIMIT)


class MergeIn(_Strict):
    party: int = Field(ge=1)
    into: int = Field(ge=1)


class ActiveIn(_Strict):
    party: int = Field(ge=1)


class PartyIn(_Strict):
    name: str = Field(min_length=1, max_length=parties.NAME_LIMIT)
    labyrinth_size: int | None = Field(default=None, ge=1, le=99)   # None: the map's


class MembersIn(_Strict):
    user_ids: list[int] = Field(max_length=500)
    scribe_ids: list[int] = Field(default_factory=list, max_length=500)   # I18 step 3


class SharedIn(_Strict):
    blank: bool


class MoveIn(_Strict):
    x: float = Field(ge=-1e7, le=1e7)
    y: float = Field(ge=-1e7, le=1e7)


def register_parties(router: APIRouter, map_payload):
    async def _campaign_change(ctx, user, map_id, action):
        with ctx.db.connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            _, campaign = map_for_manage(conn, user, map_id)
            try:
                action(conn, campaign["id"])
            except ValueError as exc:
                raise BadRequest(str(exc)) from None
            maps = [r[0] for r in conn.execute("SELECT id FROM maps WHERE campaign_id=?", (campaign["id"],))]
            for other in maps:
                checkpoint_if_active(conn, other)
            payload = map_payload(ctx, conn, map_id)
        # Every screen of the campaign (shared and per party) fetches what it shows now.
        await notify.campaign_changed(ctx, campaign["id"], "fog")
        return payload

    @router.post("/maps/{map_id}/parties/split")
    async def split_party(ctx: CtxDep, user: CsrfUserDep, map_id: int, body: SplitIn):
        """Split the active party: the new party knows everything it knew."""
        return await _campaign_change(ctx, user, map_id,
                                      lambda conn, cid: parties.split(conn, cid, user["id"], body.name))

    @router.post("/maps/{map_id}/parties/merge")
    async def merge_parties(ctx: CtxDep, user: CsrfUserDep, map_id: int, body: MergeIn):
        """``party`` joins ``into``, which then knows everything both saw."""
        return await _campaign_change(ctx, user, map_id,
                                      lambda conn, cid: parties.merge(conn, cid, body.party, body.into, user["id"]))

    @router.post("/maps/{map_id}/parties/active")
    async def set_active_party(ctx: CtxDep, user: CsrfUserDep, map_id: int, body: ActiveIn):
        """The party fog actions apply to and the shared screen shows."""
        return await _campaign_change(ctx, user, map_id, lambda conn, cid: parties.set_active(conn, cid, body.party))

    @router.post("/maps/{map_id}/parties/shared")
    async def shared_screen(ctx: CtxDep, user: CsrfUserDep, map_id: int, body: SharedIn):
        """While the party is split: the shared screen shows only the campaign background."""
        return await _campaign_change(ctx, user, map_id, lambda conn, cid: parties.set_shared_blank(conn, cid, body.blank))

    @router.post("/maps/{map_id}/parties/{party}/members")
    async def party_members(ctx: CtxDep, user: CsrfUserDep, map_id: int, party: int, body: MembersIn):
        """The players who see this party's screen when they log in."""
        return await _campaign_change(ctx, user, map_id,
                                      lambda conn, cid: parties.set_members(conn, cid, party, body.user_ids,
                                                                            body.scribe_ids, user["id"]))

    @router.post("/maps/{map_id}/parties/{party}")
    async def update_party(ctx: CtxDep, user: CsrfUserDep, map_id: int, party: int, body: PartyIn):
        """Name and labyrinth window of one party (None: the map's setting)."""
        return await _campaign_change(ctx, user, map_id, lambda conn, cid: parties.update(
            conn, cid, party, body.name, body.labyrinth_size))

    @router.post("/maps/{map_id}/parties/{party}/move")
    async def move_party(ctx: CtxDep, user: CsrfUserDep, map_id: int, party: int, body: MoveIn):
        """The party is now in the area at the point: it becomes the party's newest area there."""
        with ctx.db.connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            _, campaign = map_for_manage(conn, user, map_id)
            if not conn.execute("SELECT 1 FROM campaign_parties WHERE campaign_id=? AND party=?",
                                (campaign["id"], party)).fetchone():
                raise BadRequest("No such party.")
            spec, segs, ops = fog_inputs(ctx, conn, map_id, view=party)
            if not (0 <= body.x < spec.width and 0 <= body.y < spec.height):
                raise BadRequest("Point is outside the map.")
            area = await asyncio.to_thread(ctx.fog.area_map, spec, segs)
            if not ctx.fog.label_at(area, body.x, body.y):
                raise BadRequest("No open area at that point (clicked on a wall?).")
            fog_repo.add(conn, map_id, "reveal", body.x, body.y, user["id"], party)
            labyrinth.revert_rooms(conn, ctx.fog, spec, segs, ops)
            maps_repo.bump_fog(conn, map_id)
            checkpoint_if_active(conn, map_id)
            payload = map_payload(ctx, conn, map_id)
        await notify.map_changed(ctx, map_id, "fog")
        return payload
