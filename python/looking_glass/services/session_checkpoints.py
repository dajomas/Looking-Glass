"""Named, campaign-scoped play-state snapshots. Callers own access and transactions."""
import hashlib
import json
import math
from . import parties
from .campaign_readiness import image_path

MAX_BYTES = 64 * 1024 * 1024
FORMAT = 1


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value):
    return hashlib.sha256(encode(value).encode()).hexdigest()


def get(conn,cid,checkpoint_id):
    row=conn.execute("SELECT * FROM campaign_checkpoints WHERE campaign_id=? AND id=?",(cid,checkpoint_id)).fetchone()
    if row is None:raise LookupError("Checkpoint not found in this campaign.")
    return row


def rows(conn,sql,args):
    return [dict(r) for r in conn.execute(sql,args)]


def capture(conn,cid,maps_dir,fog_config):
    campaign=conn.execute("SELECT active_map_id,session_version FROM campaigns WHERE id=?",(cid,)).fetchone()
    if campaign is None:raise LookupError("Campaign not found.")
    data=dict(version=FORMAT,campaign_id=cid,config=dict(fog_config),active_map_id=campaign[0],generation=campaign[1],maps=[],
              parties=parties.export(conn,cid))
    for m in conn.execute("SELECT * FROM maps WHERE campaign_id=? ORDER BY id",(cid,)):
        path=image_path(maps_dir,m['image_file'])
        with path.open('rb') as image: image_hash=hashlib.file_digest(image,'sha256').hexdigest()
        authored={k:m[k] for k in ('id','cache_token','image_file','width','height','wall_offset_x','wall_offset_y','wall_scale_x','wall_scale_y','doors_block')}
        authored['image_sha256']=image_hash
        alternate=conn.execute('SELECT image_file FROM double_reveal_maps WHERE map_id=?',(m['id'],)).fetchone()
        double_rooms=rows(conn,'SELECT area_key,x,y,destination_map_id FROM double_reveal_rooms WHERE map_id=? ORDER BY area_key',(m['id'],))
        if alternate or double_rooms:
            alternate_hash=None
            if alternate:
                with image_path(maps_dir,alternate[0]).open('rb') as image:
                    alternate_hash=hashlib.file_digest(image,'sha256').hexdigest()
            authored['double_reveal']=dict(image_sha256=alternate_hash,rooms=double_rooms)
        authored['walls']=rows(conn,"SELECT id,x1,y1,x2,y2,kind,blocks,passage FROM walls WHERE map_id=? ORDER BY id",(m['id'],))
        authored['boundary_settings']=rows(conn,"SELECT disabled_types FROM map_wall_type_settings WHERE map_id=?",(m['id'],))
        authored['transitions']=rows(conn,"SELECT id,kind,x,y,visibility,availability,destination_id,link_defined,arrival FROM map_transitions WHERE map_id=? ORDER BY id",(m['id'],))
        snapshot=conn.execute("SELECT operations FROM map_fog_snapshots WHERE map_id=?",(m['id'],)).fetchone()
        runtime_double=rows(conn,'SELECT area_key,true_active FROM double_reveal_rooms WHERE map_id=? ORDER BY area_key',(m['id'],))
        history_double=rows(conn,'SELECT area_key,before_state,after_state FROM double_reveal_history WHERE map_id=? ORDER BY id',(m['id'],))
        data['maps'].append(dict(double_reveal=runtime_double,double_reveal_history=history_double,id=m['id'],name=m['name'],fingerprint=digest(authored),
            versions=[m['walls_version'],m['fog_version']],
            fog=rows(conn,"SELECT op,x,y,party,source,scribe,stroke FROM fog_ops WHERE map_id=? ORDER BY id",(m['id'],)),
            displayed=json.loads(snapshot[0]) if snapshot else None,
            doors=rows(conn,"SELECT r.wall_id,r.kind FROM door_runtime_states r JOIN walls w ON w.id=r.wall_id WHERE w.map_id=? ORDER BY r.wall_id",(m['id'],)),
            passages=rows(conn,"SELECT r.wall_id,r.side,r.kind FROM passage_runtime_states r JOIN walls w ON w.id=r.wall_id WHERE w.map_id=? ORDER BY r.wall_id,r.side",(m['id'],)),
            transitions=rows(conn,"SELECT id,runtime_visibility,runtime_availability,revision FROM map_transitions WHERE map_id=? ORDER BY id",(m['id'],))))
    if data['active_map_id'] is not None and data['active_map_id'] not in {m['id'] for m in data['maps']}:
        raise ValueError("Active map does not belong to this campaign.")
    for saved_map in data['maps']:
        validate_ops(saved_map['fog'])
        if saved_map['displayed'] is not None:validate_ops(saved_map['displayed'])
    if len(encode(data).encode())>MAX_BYTES:raise ValueError("Checkpoint exceeds the 64 MiB payload limit.")
    return data


def store(conn,cid,name,notes,data,user_id,automatic=False):
    name=name.strip()
    if not 1<=len(name)<=120 or len(notes)>2000:raise ValueError("Use a name of 1–120 characters and notes up to 2000 characters.")
    payload=encode(data)
    if len(payload.encode())>MAX_BYTES:raise ValueError("Checkpoint exceeds the 64 MiB payload limit.")
    return conn.execute("INSERT INTO campaign_checkpoints(campaign_id,name,notes,payload,created_by,automatic) VALUES(?,?,?,?,?,?)",(cid,name,notes,payload,user_id,int(automatic))).lastrowid


def create(conn,cid,name,notes,maps_dir,fog_config,user_id):
    return store(conn,cid,name,notes,capture(conn,cid,maps_dir,fog_config),user_id)


def decode(row):
    try:
        if len(row['payload'].encode())>MAX_BYTES:raise ValueError()
        data=json.loads(row['payload'])
        if data['version']!=FORMAT or data['campaign_id']!=row['campaign_id'] or not isinstance(data['maps'],list):raise ValueError()
        return data
    except (ValueError,KeyError,TypeError) as exc:raise ValueError("Checkpoint data is invalid or unsupported.") from exc


FOG_OPS=('reveal','hide','reveal_all','hide_all','split','merge','scribe','erase','paint')


def validate_ops(ops):
    if not isinstance(ops,list):raise ValueError("Invalid checkpoint fog operations.")
    for op in ops:
        # Checkpoints from before split party (I18) have no party/source keys, before scribes no scribe key.
        if not isinstance(op,dict) or set(op) not in ({'op','x','y'},{'op','x','y','party','source'},
                                                      {'op','x','y','party','source','scribe'},
                                                      {'op','x','y','party','source','scribe','stroke'}) or op['op'] not in FOG_OPS:
            raise ValueError("Invalid checkpoint fog operation.")
        if not parties.valid_step(op):
            raise ValueError("Invalid checkpoint party step.")
        for key in ('x','y'):
            value=op[key]
            if value is not None and (not isinstance(value,(int,float)) or not math.isfinite(value)):
                raise ValueError("Invalid checkpoint coordinate.")
            if value is None and op['op'] in ('reveal','hide'):raise ValueError("Missing checkpoint coordinate.")


def conflicts(target,current):
    problems=[]
    if target['config']!=current['config']:problems.append('Fog engine configuration has changed.')
    old={m['id']:m for m in target['maps']};now={m['id']:m for m in current['maps']}
    if len(old)!=len(target['maps']):raise ValueError('Duplicate checkpoint map identity.')
    if set(old)!=set(now):problems.append('Campaign map set has changed (added or removed maps).')
    for mid in sorted(set(old)&set(now)):
        if old[mid]['fingerprint']!=now[mid]['fingerprint']:
            problems.append(f"Map '{now[mid]['name']}' has changed image, geometry, boundary settings or authored passage configuration.")
    return problems


def preview(conn,cid,checkpoint_id,maps_dir,fog_config):
    row=get(conn,cid,checkpoint_id);target=decode(row);current=capture(conn,cid,maps_dir,fog_config)
    try:
        problems=conflicts(target,current)
        for m in target['maps']:
            validate_ops(m['fog'])
            if m['displayed'] is not None:validate_ops(m['displayed'])
        if target['active_map_id'] is not None and target['active_map_id'] not in {m['id'] for m in target['maps']}:
            raise ValueError('Invalid saved active map.')
    except (KeyError,TypeError) as exc:raise ValueError('Invalid checkpoint structure.') from exc
    token=digest(dict(target=row['payload'],current=current))
    return dict(checkpoint=row,target=target,current=current,conflicts=problems,token=token)


def restore(conn,cid,checkpoint_id,maps_dir,fog_config,user_id,expected_token):
    """Must run under BEGIN IMMEDIATE. Safety save and state changes are one savepoint."""
    view=preview(conn,cid,checkpoint_id,maps_dir,fog_config)
    if view['conflicts']:raise ValueError('Checkpoint is incompatible: '+ ' '.join(view['conflicts']))
    if not expected_token or expected_token!=view['token']:raise ValueError('Campaign state changed after preview. Review the checkpoint again.')
    target=view['target']
    conn.execute('SAVEPOINT restore_session_checkpoint')
    try:
        safety=store(conn,cid,('Automatic before restore: '+view['checkpoint']['name'])[:120],f"Safety checkpoint before restoring checkpoint {checkpoint_id}.",view['current'],user_id,True)
        for m in target['maps']:
            mid=m['id']
            conn.execute('DELETE FROM fog_ops WHERE map_id=?',(mid,))
            for op in m['fog']:
                conn.execute('INSERT INTO fog_ops(map_id,op,x,y,created_by,party,source,scribe,stroke) VALUES(?,?,?,?,?,?,?,?,?)',
                             (mid,op['op'],op['x'],op['y'],user_id,op.get('party'),op.get('source'),op.get('scribe'),op.get('stroke')))
            conn.execute('DELETE FROM map_fog_snapshots WHERE map_id=?',(mid,))
            if m['displayed'] is not None:
                conn.execute('INSERT INTO map_fog_snapshots(map_id,operations) VALUES(?,?)',(mid,encode(m['displayed'])))
            # Fog hide_all triggers run before restoring runtime overrides.
            wall_ids={r[0] for r in conn.execute('SELECT id FROM walls WHERE map_id=?',(mid,))}
            conn.execute('DELETE FROM door_runtime_states WHERE wall_id IN (SELECT id FROM walls WHERE map_id=?)',(mid,))
            conn.execute('DELETE FROM passage_runtime_states WHERE wall_id IN (SELECT id FROM walls WHERE map_id=?)',(mid,))
            for r in m['doors']:
                if r['wall_id'] not in wall_ids:raise ValueError('Checkpoint door belongs to a different map.')
                conn.execute('INSERT INTO door_runtime_states(wall_id,kind) VALUES(?,?)',(r['wall_id'],r['kind']))
            for r in m['passages']:
                if r['wall_id'] not in wall_ids:raise ValueError('Checkpoint passage belongs to a different map.')
                conn.execute('INSERT INTO passage_runtime_states(wall_id,side,kind) VALUES(?,?,?)',(r['wall_id'],r['side'],r['kind']))
            ids={r[0] for r in conn.execute('SELECT id FROM map_transitions WHERE map_id=?',(mid,))}
            if {r['id'] for r in m['transitions']}!=ids or len(m['transitions'])!=len(ids):raise ValueError('Checkpoint transition identities do not match.')
            for r in m['transitions']:
                conn.execute('UPDATE map_transitions SET runtime_visibility=?,runtime_availability=?,revision=revision+1 WHERE map_id=? AND id=?',(r['runtime_visibility'],r['runtime_availability'],mid,r['id']))
            current_keys={r[0] for r in conn.execute('SELECT area_key FROM double_reveal_rooms WHERE map_id=?',(mid,))}
            saved_rooms=m.get('double_reveal',[])
            if {r['area_key'] for r in saved_rooms}!=current_keys or len(saved_rooms)!=len(current_keys):
                raise ValueError('Checkpoint double reveal identities do not match.')
            conn.execute('DELETE FROM double_reveal_history WHERE map_id=?',(mid,))
            for r in saved_rooms:
                if type(r['true_active']) is not int or r['true_active'] not in (0,1):
                    raise ValueError('Invalid double reveal state.')
                conn.execute('UPDATE double_reveal_rooms SET true_active=?,revision=revision+1 WHERE map_id=? AND area_key=?',(r['true_active'],mid,r['area_key']))
            for r in m.get('double_reveal_history',[]):
                if r['area_key'] not in current_keys:raise ValueError('Invalid double reveal history.')
                conn.execute('INSERT INTO double_reveal_history(map_id,area_key,before_state,after_state) VALUES(?,?,?,?)',(mid,r['area_key'],r['before_state'],r['after_state']))
            conn.execute('UPDATE maps SET walls_version=walls_version+1,fog_version=fog_version+1 WHERE id=?',(mid,))
        conn.execute('UPDATE campaigns SET active_map_id=?,session_version=session_version+1 WHERE id=?',(target['active_map_id'],cid))
        # I18: checkpoints from before split party restore the campaign as one group.
        parties.replace(conn,cid,parties.validate_backup(target.get('parties'),[op for m in target['maps'] for op in m['fog']],True))
        # Players keep their parties and scribe roles: the restored history learns them again.
        parties.record_scribes(conn,cid,user_id)
        conn.execute('DELETE FROM map_transition_travel WHERE campaign_id=?',(cid,))
        conn.execute('RELEASE restore_session_checkpoint')
    except BaseException:
        conn.execute('ROLLBACK TO restore_session_checkpoint');conn.execute('RELEASE restore_session_checkpoint');raise
    return safety,[m['id'] for m in target['maps']]
