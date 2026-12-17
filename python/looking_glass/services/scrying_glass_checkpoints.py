"""Paired checkpoints (I11): a Scrying Glass checkpoint saved and restored with a session checkpoint.

Scrying Glass checkpoints exist only for its active campaign's working encounter
(409 ``campaign_not_active`` otherwise), it keeps the 50 newest per campaign (a
paired one can disappear: 404 ``checkpoint_not_found``), and a restore needs the
revision from a fresh preview (409 ``stale_revision``). Each side's outcome is
reported separately; one side never rolls back the other.
"""
import uuid
from urllib.parse import quote
from urllib.request import build_opener

from . import scrying_glass_connection as sgc

LABEL_LIMIT = 120
NOTE_LIMIT = 1000


def _base(sg_campaign_id):
    return f"{sgc.API}/campaigns/{quote(sg_campaign_id, safe='')}/checkpoints"


def _invalid():
    return sgc.ConnectionError_("Scrying Glass returned an invalid checkpoint answer.", "error")


def _opt_text(value, limit=200):
    return value.strip()[:limit] if isinstance(value, str) and value.strip() else None


def _id(value):
    if isinstance(value, bool) or not isinstance(value, (str, int)) or not str(value).strip() or len(str(value)) > 100:
        raise _invalid()
    return str(value).strip()


def _count(value):
    if isinstance(value, list):
        return len(value)
    if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
        return value
    return None


def create(token, sg_campaign_id, label, note="", request_id=None, opener_factory=build_opener):
    """Create a checkpoint of the linked campaign's working encounter → {checkpoint_id, created_at, setup, battle_running}."""
    body = {"label": label.strip()[:LABEL_LIMIT], "note": (note or "").strip()[:NOTE_LIMIT],
            "request_id": request_id or str(uuid.uuid4())}
    payload = sgc._request(token, _base(sg_campaign_id), opener_factory, body)
    if not isinstance(payload, dict):
        raise _invalid()
    return {"checkpoint_id": _id(payload.get("checkpoint_id")),
            "created_at": _opt_text(payload.get("created_at"), 64),
            "setup": _opt_text(payload.get("setup")),
            "battle_running": payload.get("battle_running") is True}


def preview(token, sg_campaign_id, checkpoint_id, opener_factory=build_opener):
    """Scrying Glass's own preview of a checkpoint, or None when it no longer exists (cleaned up)."""
    try:
        payload = sgc._request(token, f"{_base(sg_campaign_id)}/{quote(checkpoint_id, safe='')}", opener_factory)
    except sgc.ConnectionError_ as exc:
        if exc.code == "checkpoint_not_found":
            return None
        raise
    if not isinstance(payload, dict) or payload.get("exists") is False:
        return None
    revision = payload.get("revision")
    if isinstance(revision, bool) or not isinstance(revision, (int, str)) or len(str(revision)) > 100:
        raise _invalid()
    return {"label": _opt_text(payload.get("label"), LABEL_LIMIT), "setup": _opt_text(payload.get("setup")),
            "created_at": _opt_text(payload.get("created_at"), 64),
            "monsters": _count(payload.get("monsters")), "combatants": _count(payload.get("combatants")),
            "battle_running": payload.get("battle_running") is True, "revision": str(revision)}


def restore(token, sg_campaign_id, checkpoint_id, revision, opener_factory=build_opener):
    """Restore it with the revision from the preview; Scrying Glass refuses a stale one (409)."""
    revision = int(revision) if str(revision).lstrip("-").isdigit() else revision
    payload = sgc._request(token, f"{_base(sg_campaign_id)}/{quote(checkpoint_id, safe='')}/restore", opener_factory,
                           {"confirm": True, "revision": revision})
    if not isinstance(payload, dict) or payload.get("restored") is not True:
        raise _invalid()
    return True


def explain(exc, action):
    """DM-facing text for a failed Scrying Glass side; ``action`` is "saved" or "restored"."""
    if exc.code == "campaign_not_active":
        return (f"Scrying Glass checkpoint not {action}: the linked campaign is not the active campaign in "
                "Scrying Glass. Make it active there and try again.")
    if exc.code == "stale_revision":
        return (f"Scrying Glass checkpoint not {action}: Scrying Glass changed after the preview. "
                "Open the preview again to restore it.")
    if exc.code == "checkpoint_not_found":
        return (f"Scrying Glass checkpoint not {action}: it no longer exists in Scrying Glass "
                "(it keeps its 50 newest checkpoints).")
    return f"Scrying Glass checkpoint not {action}: {exc}"


# --------------------------------------------------------------------- storage

def pair(conn, checkpoint_id, sg_campaign_id, created):
    conn.execute("INSERT OR REPLACE INTO scrying_glass_checkpoint_pairs"
                 "(checkpoint_id,sg_campaign_id,sg_checkpoint_id,sg_created_at,sg_setup,battle_running) "
                 "VALUES(?,?,?,?,?,?)",
                 (checkpoint_id, sg_campaign_id, created["checkpoint_id"], created["created_at"], created["setup"],
                  int(created["battle_running"])))


def pair_of(conn, checkpoint_id):
    return conn.execute("SELECT * FROM scrying_glass_checkpoint_pairs WHERE checkpoint_id=?", (checkpoint_id,)).fetchone()


def pairs_of(conn, checkpoint_ids):
    ids = list(checkpoint_ids)
    if not ids:
        return {}
    marks = ",".join("?" * len(ids))
    return {r["checkpoint_id"]: dict(r) for r in conn.execute(
        f"SELECT * FROM scrying_glass_checkpoint_pairs WHERE checkpoint_id IN ({marks})", ids)}
