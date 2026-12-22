"""Free-hand fog areas (I22): mark an area, erase and paint with the mouse, live Ctrl
strokes, undo, and uncovering or covering the whole area, as the player sees it."""
from urllib.parse import urlsplit

import pytest
from playwright.sync_api import expect

from support import BLACK, HEIGHT, RED, WIDTH, Table, settle_map

pytestmark = pytest.mark.e2e


class Eraser:
    """The DM's Eraser menu and mouse strokes on the map (all through the real UI)."""

    def __init__(self, dm):
        self.dm, self.page = dm, dm.page

    def open(self):
        panel = self.page.locator("#eraser-panel")
        if not panel.evaluate("el => el.open"):
            self.page.locator("#eraser-panel > summary").click()
            settle_map(self.page)          # the map refits beside the panel
        expect(self.page.locator("#freehand-mark")).to_be_visible()

    def at(self, x, y):
        """Screen point of image (x, y); it must be on the map, not under the menu panel."""
        box = self.page.locator("#map-img").bounding_box()
        point = (box["x"] + box["width"] * x / WIDTH, box["y"] + box["height"] * y / HEIGHT)
        on_map = self.page.evaluate("([x, y]) => !!document.elementFromPoint(x, y)?.closest('#viewport')", list(point))
        assert on_map, f"image point {(x, y)} is covered by the menu panel"
        return point

    def post(self, path, act, done=True):
        """Do ``act`` and wait for the POST to ``path`` (for strokes: the one with ``done``)."""
        def wanted(response):
            if urlsplit(response.url).path != f"/api/maps/{self.dm.mid}/{path}" or response.request.method != "POST":
                return False
            return path != "strokes" or response.request.post_data_json.get("done", True) is done
        with self.page.expect_response(wanted, timeout=15_000) as pending:
            act()
        assert pending.value.status == 200, pending.value.text()
        expect(self.page.locator("#busy")).to_be_hidden()
        return pending.value.json()

    def mark(self, x, y):
        self.open()
        self.page.locator("#freehand-mark").click()
        expect(self.page.locator("#freehand-mark")).to_have_attribute("aria-pressed", "true")
        result = self.post("freehand-areas/toggle", lambda: self.page.mouse.click(*self.at(x, y)))
        self.page.locator("#freehand-mark").click()
        expect(self.page.locator("#freehand-mark")).to_have_attribute("aria-pressed", "false")
        self.ready()
        return result

    def ready(self):
        """The hatching is loaded: the editor knows where the free-hand areas are."""
        self.page.wait_for_function("""() => { const o = document.querySelector('#freehand-overlay');
            return o && !o.hidden && o.complete && o.naturalWidth > 0; }""")
        self.page.wait_for_timeout(300)

    def size(self, pixels):
        self.page.locator("#eraser-size").fill(str(pixels))
        self.page.locator("#eraser-size").dispatch_event("input")
        expect(self.page.locator("#eraser-size-value")).to_have_text(f"{pixels} px")

    def drag(self, points, button="left", ctrl=False, while_drawing=None):
        """A stroke through image ``points``; ``while_drawing`` runs before the button goes up."""
        self.open()
        self.ready()
        screen = [self.at(x, y) for x, y in points]

        def act():
            if ctrl:
                self.page.keyboard.down("Control")
            self.page.mouse.move(*screen[0])
            self.page.mouse.down(button=button)
            for (ax, ay), (bx, by) in zip(screen, screen[1:]):
                for i in range(1, 7):
                    self.page.mouse.move(ax + (bx - ax) * i / 6, ay + (by - ay) * i / 6)
                    self.page.wait_for_timeout(120 if ctrl else 15)
            if while_drawing:
                while_drawing()
            self.page.mouse.up(button=button)
            if ctrl:
                self.page.keyboard.up("Control")
        return self.post("strokes", act)

    def button(self, selector):
        self.open()
        expect(self.page.locator(selector)).to_be_enabled()
        return self.post("strokes", lambda: self.page.locator(selector).click())


def test_free_hand_area_with_the_eraser(server, actors):
    table = Table(server, actors)
    dm, player, name = table.dm, table.player, table.map_name
    eraser = Eraser(dm)
    dm.fog("reveal", 100)                                     # the party is in the left room
    player.expect_pixels(name, [((100, 100), RED), ((300, 100), BLACK)])

    # Mark the right room: it stays covered, and the party is not in it.
    result = eraser.mark(300, 100)
    assert result["marked"] is True and result["freehand_state"]["any"] is False
    player.expect_pixels(name, [((100, 100), RED), ((300, 100), BLACK)])

    # Entering it opens the Eraser menu by itself; a plain reveal uncovers nothing there.
    dm.fog("reveal", 300)
    expect(dm.page.locator("#eraser-panel")).to_have_js_property("open", True)
    settle_map(dm.page)                    # it opened by itself: the map refits beside it
    player.expect_pixels(name, [((300, 100), BLACK), ((255, 60), BLACK)])

    # A left drag erases along its path only (it starts near the wall at x=200).
    eraser.size(40)
    result = eraser.drag([(215, 60), (290, 60)])
    assert result["freehand_state"]["active"] is not None
    player.expect_pixels(name, [((255, 60), RED), ((300, 60), RED), ((255, 140), BLACK), ((360, 160), BLACK)])

    # A right drag uses the other brush: paint the fog back; Undo takes back that one stroke.
    # (The paint covers x 220-290; the erased part reaches x=310: check well inside both.)
    eraser.drag([(240, 60), (270, 60)], button="right")
    player.expect_pixels(name, [((255, 60), BLACK), ((300, 60), RED)])
    dm.undo()
    player.expect_pixels(name, [((255, 60), RED), ((300, 60), RED)])

    # Ctrl+drag: the player sees the stroke while the DM is still drawing.
    def seen_while_drawing():
        player.expect_pixels(name, [((310, 150), RED)])
    eraser.drag([(300, 150), (340, 150), (370, 150)], ctrl=True, while_drawing=seen_while_drawing)
    player.expect_pixels(name, [((310, 150), RED), ((360, 150), RED), ((255, 100), BLACK)])

    # Uncover entire area, then Cover current area.
    eraser.button("#freehand-uncover")
    player.expect_pixels(name, [((210, 20), RED), ((380, 180), RED), ((100, 100), RED)])
    eraser.button("#freehand-cover-here")
    player.expect_pixels(name, [((210, 20), BLACK), ((310, 150), BLACK), ((100, 100), RED)])
