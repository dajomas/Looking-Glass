"""Room list battle-setup status and the Markdown export (service level)."""
import pytest
from looking_glass.services import room_note_import, room_overview, scrying_glass as sg, scrying_glass_access as access

RAW = {"enabled": True, "base_url": "https://sg.example", "username": "dm", "password": "secret", "password_env": ""}
CATALOG = {"campaigns": [{"id": "1", "name": "Crypt", "setups": ["guard-room", "hall-1-4", "hall-5-6", "hallway"]}]}
ROOMS = [{"name": "Guard Room", "markdown": "Two guards."}, {"name": "Hall", "markdown": ""},
         {"name": "Vault", "markdown": "## Gold\n\nLots."}]


@pytest.fixture
def catalog(monkeypatch):
    calls = []
    def fetch(config):
        calls.append(1)
        return CATALOG
    monkeypatch.setattr(access, "cache", access.CatalogCache(fetcher=fetch))
    return calls


def test_setups_per_room_from_one_catalog_fetch(catalog):
    result = room_overview.with_setups(RAW, "Crypt", ROOMS)
    assert result["enabled"] and result["verified"] and len(catalog) == 1
    by_name = {room["name"]: room for room in result["rooms"]}
    assert by_name["Guard Room"]["setup_names"] == ["guard-room"] and by_name["Guard Room"]["exact_match"]
    assert by_name["Hall"]["setup_names"] == ["hall-1-4", "hall-5-6"]       # "hallway" is not a hall variant
    assert by_name["Vault"]["setup_names"] == []
    assert [r["has_notes"] for r in result["rooms"]] == [True, False, True]


def test_disabled_lookup_lists_rooms_without_contacting_scrying_glass(monkeypatch):
    monkeypatch.setattr(sg, "fetch_catalog", lambda *_: pytest.fail("must not fetch"))
    result = room_overview.with_setups({"enabled": False}, "Crypt", ROOMS)
    assert not result["enabled"] and not result["verified"]
    assert [r["name"] for r in result["rooms"]] == ["Guard Room", "Hall", "Vault"]
    assert all("setup_names" not in r for r in result["rooms"])


@pytest.mark.parametrize("campaign,fetcher,message", [
    ("Other", lambda _: CATALOG, "No matching campaign"),
    ("Crypt", lambda _: (_ for _ in ()).throw(sg.LookupError("Cannot reach Scrying Glass.")), "Cannot reach"),
])
def test_unverified_access_keeps_rooms_and_explains(monkeypatch, campaign, fetcher, message):
    monkeypatch.setattr(access, "cache", access.CatalogCache(fetcher=fetcher))
    result = room_overview.with_setups(RAW, campaign, ROOMS)
    assert result["enabled"] and not result["verified"] and message in result["message"]
    assert len(result["rooms"]) == 3 and all("setup_names" not in r for r in result["rooms"])


def test_export_round_trips_through_the_room_note_import():
    rooms = [*ROOMS, {"name": "04 - *Silent* [room] #1 a_b \\ end.", "markdown": "### Deep\n- item\n"}]
    text = room_overview.markdown(rooms)
    parsed = room_note_import.parse(text.encode())
    assert parsed["level"] == 1 and not parsed["ignored_preamble"]
    assert [(e["name"], e["markdown"]) for e in parsed["entries"]] == [(r["name"], r["markdown"].strip()) for r in rooms]
    assert room_overview.markdown([]) == ""


def test_named_rooms_sort_case_insensitively():
    class Conn:
        def execute(self, *_):
            class R:
                def fetchall(self_inner):
                    return [{"name": n, "markdown": ""} for n in ("beta", "Alpha", "alpha", "Gamma")]
            return R()
    assert [r["name"] for r in room_overview.named_rooms(Conn(), 1)] == ["Alpha", "alpha", "beta", "Gamma"]


@pytest.mark.parametrize("name,expected", [("Crypt of the Mad Mage / L1", "Crypt-of-the-Mad-Mage-L1-rooms.md"),
                                           ("///", "map-rooms.md"), ("Kéllar's Keep", "K-llar-s-Keep-rooms.md")])
def test_export_filename(name, expected):
    assert room_overview.filename(name) == expected


def test_buttons_are_at_the_top_of_the_room_notes_panel():
    from pathlib import Path
    source = (Path(__file__).resolve().parents[2] / "web_html/admin/map_editor.html").read_text()
    body = source.index('<div id="room-panel-body">')
    first_control = min(source.index(marker, body) for marker in ('<label', '<section', '<p ', '<details'))
    top = source[body:first_control]
    assert 'id="room-list-open"' in top and ">List rooms</button>" in top
    assert 'id="room-export"' in top and ">Export rooms</a>" in top and " download" in top
    assert '<dialog id="room-list-dialog"' in source and "room_overview.js?v=" in source


def test_room_panel_selects_fit_the_panel():
    """Long imported room names must not widen the 'Use imported room notes' dropdown."""
    from pathlib import Path
    css = (Path(__file__).resolve().parents[2] / "static/css/admin.css").read_text()
    assert ".room-panel input:not([type=checkbox]), .room-panel textarea, .room-panel select { width: 100%; box-sizing: border-box; }" in css
    assert ".room-panel select { max-width: 100%; min-width: 0;" in css
