"""Battle pages: campaign picker (shared with the viewer port) and the battle display."""
from fastapi import APIRouter, Request

from ..access import campaign_for_view
from ..deps import CtxDep, UserDep
from ..templating import render
from ..viewer.pages import index as viewer_index

router = APIRouter()
router.add_api_route("/", viewer_index, methods=["GET"])


@router.get("/c/{campaign_id}")
def display(request: Request, ctx: CtxDep, user: UserDep, campaign_id: int):
    with ctx.db.connect() as conn:
        campaign = campaign_for_view(conn, user, campaign_id)
    return render(request, "battle/display.html", campaign=campaign)
