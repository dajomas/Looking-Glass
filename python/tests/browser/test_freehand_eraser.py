"""I22: the Eraser menu in the real editor scripts: strokes, the other brush, Ctrl live strokes, marking."""
import io
import re

import pytest
from PIL import Image

from test_editor_controls import editor, page  # noqa: F401  (fixture)

pw = pytest.importorskip("playwright.sync_api")


def hatch():
    """Free-hand overlay: the right half (x >= 200) is a free-hand area."""
    image = Image.new("RGBA", (400, 200), (0, 0, 0, 0))
    image.paste((34, 211, 238, 60), (200, 0, 400, 200))
    b = io.BytesIO(); image.save(b, "PNG"); return b.getvalue()


def screen(page, x, y):
    return page.evaluate("""([x,y])=>{const b=document.getElementById('stage').getBoundingClientRect();
        return {x:b.left+x*b.width/400,y:b.top+y*b.height/200};}""", [x, y])


def drag(page, start, end, button="left", pause=0):
    a, b = screen(page, *start), screen(page, *end)
    page.mouse.move(a["x"], a["y"]); page.mouse.down(button=button)
    for i in range(1, 9):
        page.mouse.move(a["x"] + (b["x"] - a["x"]) * i / 8, a["y"] + (b["y"] - a["y"]) * i / 8)
        if pause: page.wait_for_timeout(pause)
    page.mouse.up(button=button)


def strokes(state):
    return [body for path, body in state["posts"] if path == "/api/maps/1/strokes"]


@pytest.fixture
def eraser(page):
    state = editor(page)
    page.route(re.compile(r"/api/maps/1/freehand\.png"), lambda r: r.fulfill(content_type="image/png", body=hatch()))
    state["data"]["freehand"] = [[300, 100]]
    state["data"]["fog_version"] += 1
    page.click("#retry-map-load")
    page.locator("#eraser-panel > summary").click()
    pw.expect(page.locator("#freehand-overlay")).to_be_visible()
    page.wait_for_function("document.getElementById('freehand-overlay').complete")
    page.wait_for_timeout(100)
    return state


def test_left_drag_erases_right_drag_paints_and_a_click_dabs(page, eraser):
    state = eraser
    drag(page, (260, 100), (360, 120))
    page.wait_for_function("document.getElementById('busy').hidden")
    pw.expect(page.locator("#toast")).to_contain_text("NOT shown to players")
    first = strokes(state)[-1]
    assert first["op"] == "erase" and first["shape"] == "circle" and first["size"] == 60 and first["done"] is True
    assert first["points"][0] == [pytest.approx(260, abs=1), pytest.approx(100, abs=1)] and len(first["points"]) >= 2

    page.check('input[name="eraser-shape"][value="square"]', force=True)
    page.fill("#eraser-size", "20"); page.dispatch_event("#eraser-size", "input")
    drag(page, (300, 50), (380, 150), button="right")
    page.wait_for_timeout(300)
    second = strokes(state)[-1]
    assert second["op"] == "paint" and second["shape"] == "square" and second["size"] == 20

    p = screen(page, 320, 60)
    page.mouse.click(p["x"], p["y"])
    page.wait_for_timeout(300)
    assert strokes(state)[-1]["points"] == [[pytest.approx(320, abs=1), pytest.approx(60, abs=1)]] and strokes(state)[-1]["op"] == "erase"
    assert len(strokes(state)) == 3
    assert not state["errors"]


def test_ctrl_drag_sends_while_drawing(page, eraser):
    state = eraser
    page.keyboard.down("Control")
    drag(page, (260, 100), (380, 100), pause=60)
    page.keyboard.up("Control")
    page.wait_for_timeout(400)
    sent = strokes(state)
    assert any(s["done"] is False for s in sent) and sent[-1]["done"] is True
    assert len(sent[-1]["points"]) >= len(sent[0]["points"])


def test_marking_areas_and_covering_again(page, eraser):
    state = eraser
    page.click("#freehand-mark")
    pw.expect(page.locator("#freehand-mark")).to_have_attribute("aria-pressed", "true")
    p = screen(page, 300, 100)
    page.mouse.click(p["x"], p["y"])
    page.wait_for_timeout(300)
    assert state["posts"][-1] == ("/api/maps/1/freehand-areas/toggle", {"x": pytest.approx(300, abs=2), "y": pytest.approx(100, abs=2)})
    assert not strokes(state)
    page.click("#freehand-mark")
    page.click("#freehand-cover")
    page.wait_for_timeout(300)
    assert strokes(state)[-1] == {"op": "paint", "shape": "all", "size": 4, "points": [[0, 0]], "scope": "party"}


def test_the_menu_follows_the_party_and_uncovers_its_whole_area(page, eraser):
    state = eraser
    page.locator("#eraser-panel > summary").click()           # closed by hand
    pw.expect(page.locator("#freehand-uncover")).to_be_hidden()
    data = state["data"]
    data["freehand_state"] = {"active": [300, 100], "any": True}; data["fog_version"] += 1
    page.click("#retry-map-load")
    pw.expect(page.locator("#freehand-uncover")).to_be_visible()   # entered: the menu opens
    pw.expect(page.locator("#freehand-uncover")).to_be_enabled()
    page.click("#freehand-uncover")
    page.wait_for_timeout(300)
    assert strokes(state)[-1] == {"op": "erase", "shape": "area", "size": 4, "points": [[300, 100]], "scope": "party"}
    page.click("#freehand-cover-here")
    page.wait_for_timeout(300)
    assert strokes(state)[-1] == {"op": "paint", "shape": "area", "size": 4, "points": [[300, 100]], "scope": "party"}
    data["freehand_state"] = {"active": None, "any": False}; data["fog_version"] += 1
    page.click("#retry-map-load")
    pw.expect(page.locator("#freehand-uncover")).to_be_hidden()    # every party left: it closes
