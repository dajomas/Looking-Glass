"""I12/I13: battle history parsing, caching, room matching and cleared state."""
import json

import pytest

from looking_glass.services import scrying_glass_connection as sgc
from looking_glass.services import scrying_glass_history as sgh
from test_scrying_glass_connection import ORIGIN, TOKEN, PostFactory

BATTLE = {"battle_id": 9, "setup": "crypt", "current_setup": "crypt-5", "started_at": "2026-12-16T19:14:00Z",
          "ended_at": "2026-12-16T19:31:00Z", "rounds": 4, "outcome": "cleared", "estimated": False,
          "foes": [{"name": "Ghoul", "species": "ghoul", "state": "dead", "defeated": True, "xp": 200}]}


def battle(battle_id, outcome="cleared", setup="crypt", current=None):
    return {"battle_id": str(battle_id), "setup": setup, "current_setup": current, "started_at": None, "ended_at": None,
            "rounds": None, "outcome": outcome, "estimated": False, "foes": []}


def test_parse_battles():
    battles, cursor, notes = sgh.parse_battles({"battles": [BATTLE, {"battle_id": "x", "outcome": "weird", "rounds": -1,
                                                                    "foes": [{"xp": True}, 3]}],
                                                "next": 12, "notes": "Older battles are estimated."})
    assert cursor == "12" and notes == ["Older battles are estimated."]
    assert battles[0] == {"battle_id": "9", "setup": "crypt", "current_setup": "crypt-5", "setup_display": None,
                          "started_at": "2026-12-16T19:14:00Z", "ended_at": "2026-12-16T19:31:00Z", "rounds": 4,
                          "outcome": "cleared", "estimated": False,
                          "foes": [{"name": "Ghoul", "species": "ghoul", "state": "dead", "defeated": True, "xp": 200}]}
    assert battles[1]["outcome"] == "unknown" and battles[1]["rounds"] is None
    assert battles[1]["foes"] == [{"name": "?", "species": None, "state": None, "defeated": False, "xp": None}]
    assert sgh.parse_battles({"battles": [], "next": None, "notes": ["a", 3]}) == ([], None, ["a"])
    for bad in ([], {"battles": "x"}, {"battles": [{"battle_id": True}]}, {"battles": [{"battle_id": ""}]},
                {"battles": [3]}, {"battles": [], "next": True}):
        with pytest.raises(sgc.ConnectionError_):
            sgh.parse_battles(bad)


def test_campaign_battles_request():
    opener = PostFactory({"battles": [], "next": None})
    sgh.campaign_battles(sgc.Token(ORIGIN, TOKEN), "7/x", "c 1", opener)
    assert opener.requests[0].full_url == f"{ORIGIN}/api/integration/v1/campaigns/7%2Fx/battles?limit=50&cursor=c+1"
    sgh.campaign_battles(sgc.Token(ORIGIN, TOKEN), "7", None, opener)
    assert opener.requests[1].full_url.endswith("/campaigns/7/battles?limit=50")


def test_fetch_history_pages_dedupes_and_limits():
    pages = {None: ([battle(1), battle(2)], "a", ["n1"]), "a": ([battle(2), battle(3)], None, ["n1", "n2"])}
    result = sgh.fetch_history(None, "7", lambda token, sg_id, cursor: pages[cursor])
    assert [b["battle_id"] for b in result["battles"]] == ["1", "2", "3"]
    assert result["complete"] is True and result["notes"] == ["n1", "n2"]
    endless = sgh.fetch_history(None, "7", lambda token, sg_id, cursor: ([battle(cursor or "0")], (cursor or "") + "x", []))
    assert endless["complete"] is False and len(endless["battles"]) == sgh.MAX_PAGES


def test_history_cache_and_forget_campaign(monkeypatch):
    now = [0.0]
    cache = sgh.HistoryCache(clock=lambda: now[0])
    calls = []

    def fetch(token, sg_id, cursor):
        calls.append(cursor)
        return [battle(len(calls))], None, []
    token = sgc.Token(ORIGIN, TOKEN)
    cache.get(1, token, "7", fetch); cache.get(1, token, "7", fetch)
    assert len(calls) == 1
    now[0] += sgh.HISTORY_TTL
    cache.get(1, token, "7", fetch)
    assert len(calls) == 2
    cache.forget(1)
    cache.get(1, token, "7", fetch)
    assert len(calls) == 3

    def failing(token, sg_id, cursor):
        calls.append("x")
        raise sgc.ConnectionError_("Scrying Glass: down", "unreachable")
    for _ in range(2):
        with pytest.raises(sgc.ConnectionError_, match="down"):
            cache.get(2, token, "7", failing)
    assert calls.count("x") == 1
    forgotten = []
    monkeypatch.setattr(sgh.history, "forget", forgotten.append)
    sgc.forget_campaign(5)
    assert forgotten == [5]


def test_room_matching_and_cleared_state():
    battles = [battle(5, "ended", setup="hall"), battle(4, "cleared", setup="old-name", current="crypt-1-4"),
               battle(3, "ended", setup="crypt"), battle(2, "cleared", setup="crypt-x"), battle(1, setup="crypts")]
    state = sgh.room_state(battles, "crypt")
    assert [b["battle_id"] for b in state["battles"]] == ["4", "3", "2"]   # renamed and suffixed setups count
    assert (state["latest_battle_id"], state["cleared"], state["dismissed"], state["running"]) == ("4", True, False, False)
    assert sgh.room_state(battles, "crypt", "4")["cleared"] is False
    assert sgh.room_state(battles, "crypt", "4")["dismissed"] is True
    assert sgh.room_state(battles, "crypt", "3")["cleared"] is True        # an older dismissal does not apply
    assert sgh.room_state(battles, "hall")["cleared"] is False             # latest not cleared
    assert sgh.room_state([battle(6, "running", setup="hall")] + battles, "hall")["running"] is True
    assert sgh.room_state(battles, "vault") == {"battles": [], "latest_battle_id": None, "cleared": False,
                                                "dismissed": False, "running": False}
    assert not sgh.matches("crypt-", "crypt") and not sgh.matches(None, "crypt") and not sgh.matches("crypt", "")


def test_cleared_names():
    data = {"battles": [battle(4, setup="crypt"), battle(3, setup="hall")]}
    assert sgh.cleared_names((data, {"hall": "3"}), ["Crypt", "Hall", "Vault"]) == {"Crypt"}
    assert sgh.cleared_names((None, {}), ["Crypt"]) == frozenset()


def test_change_feed_follows_battle_events():
    assert {"battle-started", "battle-ended", "history-changed", "checkpoint-restored"} <= sgc.SETUP_EVENTS



def test_battle_keeps_the_current_display_name():
    battles, _, _ = sgh.parse_battles({"battles": [{**BATTLE, "current_setup_display_name": "Crypt  (west)"}]})
    assert battles[0]["setup_display"] == "Crypt (west)"
    from looking_glass.services import room_overview
    assert "setup Crypt (west)" in room_overview.battle_line(battles[0])
    assert "setup crypt-5" in room_overview.battle_line({**battles[0], "setup_display": None})
