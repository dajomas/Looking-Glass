"""Campaign session-checkpoint UI. GETs inspect; CSRF-protected POSTs change state."""
import asyncio
import logging
import sqlite3
from typing import Annotated
from fastapi import APIRouter, Form, Query, Request
from ...services import session_checkpoints as checkpoints
from ...services import scrying_glass_checkpoints as sg_checkpoints
from ...services import scrying_glass_connection as sgc
from ..access import campaign_for_manage
from ..deps import CtxDep, UserDep, CsrfUserDep, NotFound
from ..templating import render
from .campaigns import _back
from . import notify

router=APIRouter()
log=logging.getLogger(__name__)


def _sg_link(ctx,conn,campaign_id):
    """I11: (token, connection row, problem) for the campaign's Scrying Glass connection; token None when unusable."""
    try:token,row=sgc.token_for(conn,ctx.settings.section('scrying_glass'),campaign_id)
    except sgc.ConnectionError_ as exc:return None,sgc.get(conn,campaign_id),str(exc)
    if token is None:return None,None,None
    if not sgc.writable(row):return None,row,'The campaign token is read-only; paired checkpoints need a Read and write token.'
    return token,row,None


def _get(conn,cid,checkpoint_id):
    try:return checkpoints.get(conn,cid,checkpoint_id)
    except LookupError as exc:raise NotFound(str(exc)) from exc


def _page(request,template,**context):
    response=render(request,template,**context)
    response.headers['Cache-Control']='no-store'
    return response


@router.get('/campaigns/{campaign_id}/checkpoints')
def checkpoint_list(request:Request,ctx:CtxDep,user:UserDep,campaign_id:int,
                    page:Annotated[int,Query(ge=1,le=1000000)]=1):
    with ctx.db.connect() as conn:
        conn.execute('PRAGMA query_only=ON');conn.execute('BEGIN')
        campaign=campaign_for_manage(conn,user,campaign_id)
        saved=conn.execute('SELECT id,name,notes,automatic,created_at FROM campaign_checkpoints WHERE campaign_id=? ORDER BY id DESC LIMIT 51 OFFSET ?',(campaign_id,(page-1)*50)).fetchall()
        pairs=sg_checkpoints.pairs_of(conn,[c['id'] for c in saved[:50]])
        sg_connection=sgc.get(conn,campaign_id)
        sg_problem=None
        if sg_connection is not None and not sgc.writable(sg_connection):
            sg_problem='The campaign token is read-only; paired checkpoints need a Read and write token.'
    return _page(request,'admin/session_checkpoints.html',campaign=campaign,checkpoints=saved[:50],has_more=len(saved)>50,page=page,
                 pairs=pairs,sg_connection=sg_connection,sg_problem=sg_problem)


@router.get('/campaigns/{campaign_id}/checkpoints/{checkpoint_id}')
def checkpoint_preview(request:Request,ctx:CtxDep,user:UserDep,campaign_id:int,checkpoint_id:int):
    with ctx.db.connect() as conn:
        conn.execute('PRAGMA query_only=ON');conn.execute('BEGIN')
        campaign=campaign_for_manage(conn,user,campaign_id)
        saved=_get(conn,campaign_id,checkpoint_id)
        view=None;problem=None
        try:view=checkpoints.preview(conn,campaign_id,checkpoint_id,ctx.settings.maps_dir,ctx.settings.section('fog'))
        except OSError:problem='Current map images could not be read. Check storage before previewing or restoring.'
        except (ValueError,KeyError,TypeError):problem='Checkpoint data or current campaign state could not be validated. Restore is blocked.'
        pair=sg_checkpoints.pair_of(conn,checkpoint_id)
        token,row,sg_problem=_sg_link(ctx,conn,campaign_id) if pair else (None,None,None)
        sg_connected=sgc.get(conn,campaign_id) is not None
    # I11: Scrying Glass's own preview of the paired checkpoint, read after the DB connection closed.
    sg_preview=None
    if pair is not None and token is not None:
        if row['sg_campaign_id']!=pair['sg_campaign_id']:
            sg_problem='The campaign is now linked to another Scrying Glass campaign than this checkpoint.'
        else:
            try:
                sg_preview=sg_checkpoints.preview(token,pair['sg_campaign_id'],pair['sg_checkpoint_id'])
                if sg_preview is None:sg_problem='The paired Scrying Glass checkpoint no longer exists (Scrying Glass keeps its 50 newest checkpoints).'
            except sgc.ConnectionError_ as exc:sg_problem=f'Scrying Glass preview unavailable: {exc}'
    elif pair is not None and sg_problem is None:
        sg_problem='This campaign is no longer connected to Scrying Glass with a campaign token.'
    return _page(request,'admin/session_checkpoint_preview.html',campaign=campaign,checkpoint=saved,view=view,problem=problem,
                 pair=pair,sg_preview=sg_preview,sg_problem=sg_problem,sg_connected=sg_connected)


@router.post('/campaigns/{campaign_id}/checkpoints')
def checkpoint_create(ctx:CtxDep,user:CsrfUserDep,campaign_id:int,
                      name:Annotated[str,Form(min_length=1,max_length=120)],
                      notes:Annotated[str,Form(max_length=2000)]='',
                      scrying_glass:Annotated[str,Form(max_length=8)]=''):
    back=f'/campaigns/{campaign_id}/checkpoints'
    try:
        with ctx.db.connect() as conn:
            conn.execute('BEGIN IMMEDIATE');campaign_for_manage(conn,user,campaign_id)
            checkpoint_id=checkpoints.create(conn,campaign_id,name,notes,ctx.settings.maps_dir,ctx.settings.section('fog'),user['id'])
            token,row,sg_problem=_sg_link(ctx,conn,campaign_id) if scrying_glass else (None,None,None)
    except OSError:return _back(back,err='Checkpoint could not read map images. Check storage; nothing was saved.')
    except (ValueError,KeyError,TypeError):return _back(back,err='Checkpoint could not validate campaign state or name. Nothing was saved.')
    ok='Session checkpoint saved. Player display unchanged.'
    if not scrying_glass:return _back(back,ok=ok)
    # I11: the Looking Glass checkpoint is committed; the Scrying Glass side is reported on its own.
    if token is None:return _back(back,ok=ok,err=f'Scrying Glass checkpoint not saved: {sg_problem or "this campaign is not connected with a campaign token."}')
    # A fresh request id: Looking Glass checkpoint ids can repeat after a database restore.
    try:created=sg_checkpoints.create(token,row['sg_campaign_id'],name,notes)
    except sgc.ConnectionError_ as exc:return _back(back,ok=ok,err=sg_checkpoints.explain(exc,'saved'))
    with ctx.db.connect() as conn:
        conn.execute('BEGIN IMMEDIATE')
        if conn.execute('SELECT 1 FROM campaign_checkpoints WHERE id=?',(checkpoint_id,)).fetchone():
            sg_checkpoints.pair(conn,checkpoint_id,row['sg_campaign_id'],created)
    log.info('Campaign %s: checkpoint %s paired with Scrying Glass checkpoint %s by user %s',campaign_id,checkpoint_id,created['checkpoint_id'],user['id'])
    return _back(back,ok=f'Session checkpoint saved with Scrying Glass checkpoint {created["checkpoint_id"]}'
                 +(f' (setup {created["setup"]})' if created['setup'] else '')+'. Player display unchanged.')


@router.post('/campaigns/{campaign_id}/checkpoints/{checkpoint_id}/restore')
async def checkpoint_restore(ctx:CtxDep,user:CsrfUserDep,campaign_id:int,checkpoint_id:int,
                             token:Annotated[str,Form(max_length=64)]='',
                             confirm:Annotated[str,Form(max_length=120)]='',
                             scrying_glass:Annotated[str,Form(max_length=8)]='',
                             sg_revision:Annotated[str,Form(max_length=100)]=''):
    path=f'/campaigns/{campaign_id}/checkpoints/{checkpoint_id}'
    def apply_restore():
        with ctx.db.connect() as conn:
            conn.execute('BEGIN IMMEDIATE')
            campaign=campaign_for_manage(conn,user,campaign_id);_get(conn,campaign_id,checkpoint_id)
            if confirm.strip()!=campaign['name']:
                raise ValueError('Type the current campaign name to confirm restore.')
            return checkpoints.restore(conn,campaign_id,checkpoint_id,ctx.settings.maps_dir,ctx.settings.section('fog'),user['id'],token)
    try:
        safety,mids=await asyncio.to_thread(apply_restore)
    except OSError:return _back(path,err='Map images could not be read. No state was restored.')
    except ValueError as exc:return _back(path,err=str(exc))
    except (KeyError,TypeError,sqlite3.IntegrityError):return _back(path,err='Invalid checkpoint state. Restore and safety save were rolled back.')
    for mid in mids:
        try:await asyncio.to_thread(ctx.fog.invalidate,mid)
        except OSError:pass  # Monotonic versions also prevent old cache reuse.
    await notify.campaign_changed(ctx,campaign_id,'session-checkpoint')
    ok=f'Session state restored. Automatic safety checkpoint #{safety} saved.'
    if not scrying_glass:return _back(f'/campaigns/{campaign_id}/checkpoints',ok=ok)
    # I11: Looking Glass is restored; restore the paired Scrying Glass checkpoint and report it separately.
    def sg_side():
        with ctx.db.connect() as conn:
            pair=sg_checkpoints.pair_of(conn,checkpoint_id)
            token,row,problem=_sg_link(ctx,conn,campaign_id)
        if pair is None:return None,'Scrying Glass checkpoint not restored: this checkpoint has no paired Scrying Glass checkpoint.'
        if token is None:return None,f'Scrying Glass checkpoint not restored: {problem or "this campaign is not connected with a campaign token."}'
        if row['sg_campaign_id']!=pair['sg_campaign_id']:
            return None,'Scrying Glass checkpoint not restored: the campaign is now linked to another Scrying Glass campaign.'
        if not sg_revision:return None,'Scrying Glass checkpoint not restored: open the preview again first.'
        try:sg_checkpoints.restore(token,pair['sg_campaign_id'],pair['sg_checkpoint_id'],sg_revision)
        except sgc.ConnectionError_ as exc:return None,sg_checkpoints.explain(exc,'restored')
        log.info('Campaign %s: Scrying Glass checkpoint %s restored with checkpoint %s by user %s',campaign_id,pair['sg_checkpoint_id'],checkpoint_id,user['id'])
        return pair['sg_checkpoint_id'],None
    restored,sg_err=await asyncio.to_thread(sg_side)
    if restored:ok=ok[:-1]+f', and Scrying Glass checkpoint {restored} restored.'
    return _back(f'/campaigns/{campaign_id}/checkpoints',ok=ok,err=sg_err)


@router.post('/campaigns/{campaign_id}/checkpoints/{checkpoint_id}/delete')
def checkpoint_delete(ctx:CtxDep,user:CsrfUserDep,campaign_id:int,checkpoint_id:int,
                      confirm:Annotated[str,Form(max_length=120)]=''):
    with ctx.db.connect() as conn:
        conn.execute('BEGIN IMMEDIATE');campaign_for_manage(conn,user,campaign_id)
        saved=_get(conn,campaign_id,checkpoint_id)
        if confirm.strip()!=saved['name']:
            return _back(f'/campaigns/{campaign_id}/checkpoints/{checkpoint_id}',err='Type the checkpoint name to confirm deletion.')
        conn.execute('DELETE FROM campaign_checkpoints WHERE campaign_id=? AND id=?',(campaign_id,checkpoint_id))
    return _back(f'/campaigns/{campaign_id}/checkpoints',ok='Checkpoint deleted. Campaign play state unchanged.')
