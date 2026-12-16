"""I11: Scrying Glass checkpoint client, explanations and pair storage."""
import io
import json
import sqlite3
from urllib.error import HTTPError

import pytest

from looking_glass.services import scrying_glass_checkpoints as sgcp
from looking_glass.services import scrying_glass_connection as sgc
from test_scrying_glass_connection import ORIGIN, TOKEN, PostFactory

T = sgc.Token(ORIGIN, TOKEN)


def test_create_posts_label_note_and_request_id():
    opener = PostFactory({"checkpoint_id": 41, "created_at": "2026-12-16T20:00:00Z", "setup": "crypt",
                          "battle_running": True, "extra": "x"})
    assert sgcp.create(T, "7/x", "  Before session 12  ", "n" * 1500, "req-1", opener) == \
        {"checkpoint_id": "41", "created_at": "2026-12-16T20:00:00Z", "setup": "crypt", "battle_running": True}
    request = opener.requests[0]
    assert request.full_url == f"{ORIGIN}/api/integration/v1/campaigns/7%2Fx/checkpoints" and request.get_method() == "POST"
    body = json.loads(request.data)
    assert body == {"label": "Before session 12", "note": "n" * sgcp.NOTE_LIMIT, "request_id": "req-1"}
    fresh = PostFactory({"checkpoint_id": "a"})
    sgcp.create(T, "7", "x", opener_factory=fresh); sgcp.create(T, "7", "x", opener_factory=fresh)
    ids = [json.loads(r.data)["request_id"] for r in fresh.requests]
    assert ids[0] != ids[1] and len(ids[0]) == 36                       # a new UUID each time
    for bad in ({}, {"checkpoint_id": True}, {"checkpoint_id": ""}, []):
        with pytest.raises(sgc.ConnectionError_, match="invalid checkpoint"):
            sgcp.create(T, "7", "x", opener_factory=PostFactory(bad))


def test_preview_and_cleaned_up_checkpoints():
    opener = PostFactory({"exists": True, "label": "Before", "setup": "crypt", "monsters": [{}, {}], "combatants": 3,
                          "battle_running": False, "revision": 17, "created_at": "2026-12-16T20:00:00Z"})
    assert sgcp.preview(T, "7", "41/a", opener) == {"label": "Before", "setup": "crypt", "created_at": "2026-12-16T20:00:00Z",
                                                    "monsters": 2, "combatants": 3, "battle_running": False, "revision": "17"}
    assert opener.requests[0].full_url.endswith("/campaigns/7/checkpoints/41%2Fa") and opener.requests[0].get_method() == "GET"
    gone = PostFactory(status=404, error={"error": "checkpoint_not_found", "message": "Checkpoint not found."})
    assert sgcp.preview(T, "7", "41", gone) is None
    assert sgcp.preview(T, "7", "41", PostFactory({"exists": False})) is None
    other = PostFactory(status=404, error={"error": "campaign_not_found", "message": "Unknown campaign."})
    with pytest.raises(sgc.ConnectionError_, match="Unknown campaign"):
        sgcp.preview(T, "7", "41", other)
    with pytest.raises(sgc.ConnectionError_, match="invalid checkpoint"):
        sgcp.preview(T, "7", "41", PostFactory({"exists": True, "revision": None}))


def test_restore_sends_confirm_and_numeric_revision():
    opener = PostFactory({"restored": True, "checkpoint_id": "41"})
    assert sgcp.restore(T, "7", "41", "17", opener) is True
    assert opener.requests[0].full_url.endswith("/campaigns/7/checkpoints/41/restore")
    assert json.loads(opener.requests[0].data) == {"confirm": True, "revision": 17}
    sgcp.restore(T, "7", "41", "r-9", opener)
    assert json.loads(opener.requests[1].data)["revision"] == "r-9"
    with pytest.raises(sgc.ConnectionError_, match="invalid checkpoint"):
        sgcp.restore(T, "7", "41", "17", PostFactory({"restored": False}))
    stale = PostFactory(status=409, error={"error": "stale_revision", "message": "Preview again."})
    with pytest.raises(sgc.ConnectionError_) as exc:
        sgcp.restore(T, "7", "41", "17", stale)
    assert exc.value.code == "stale_revision"


@pytest.mark.parametrize("code,expected", [
    ("campaign_not_active", "not the active campaign in Scrying Glass"),
    ("stale_revision", "changed after the preview"),
    ("checkpoint_not_found", "keeps its 50 newest"),
    ("other", "Scrying Glass: boom")])
def test_explain(code, expected):
    text = sgcp.explain(sgc.ConnectionError_("Scrying Glass: boom", "error", code), "restored")
    assert text.startswith("Scrying Glass checkpoint not restored: ") and expected in text


def test_pair_storage_cascades(tmp_path):
    from looking_glass.db import Database
    db = Database(tmp_path / "t.db"); db.migrate()
    with db.connect() as c:
        c.execute("INSERT INTO users(id,username,password_hash,role) VALUES(1,'dm','x','admin')")
        c.execute("INSERT INTO campaigns(id,name,owner_id) VALUES(1,'A',1)")
        cp = c.execute("INSERT INTO campaign_checkpoints(campaign_id,name,notes,payload,created_by) VALUES(1,'x','','{}',1)").lastrowid
        sgcp.pair(c, cp, "7", {"checkpoint_id": "41", "created_at": None, "setup": "crypt", "battle_running": True})
        assert dict(sgcp.pair_of(c, cp)) | {"paired_at": None} == {
            "checkpoint_id": cp, "sg_campaign_id": "7", "sg_checkpoint_id": "41", "sg_created_at": None,
            "sg_setup": "crypt", "battle_running": 1, "paired_at": None}
        assert set(sgcp.pairs_of(c, [cp, 999])) == {cp} and sgcp.pairs_of(c, []) == {}
        c.execute("DELETE FROM campaign_checkpoints WHERE id=?", (cp,))
        assert sgcp.pair_of(c, cp) is None
