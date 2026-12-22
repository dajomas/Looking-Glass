"""I23: draw walls free-hand in the wall editor (real editor scripts)."""
import math

import pytest

from test_wall_endpoint_drag import WALLS, point, saved, walls  # noqa: F401  (fixture)

pw = pytest.importorskip("playwright.sync_api")


def stroke(page, points, release=True, steps=4):
    page.mouse.move(*point(page, *points[0])); page.mouse.down()
    for x, y in points[1:]:
        page.mouse.move(*point(page, x, y), steps=steps)
    if release:
        page.mouse.up()


def tool(page, kind="wall"):
    page.select_option("#wall-tool", "freehand")
    if kind != "wall":
        page.select_option("#wall-kind", kind)


def test_a_line_becomes_straight_walls_in_one_undo_step(walls):
    page, writes, data = walls
    tool(page)
    pw.expect(page.locator("#freehand-options")).to_be_visible()
    # Doors and portals can't be drawn free-hand.
    disabled = page.locator("#wall-kind option:disabled").evaluate_all("os => os.map(o => o.value)")
    assert sorted(disabled) == ["door", "locked_door", "portal", "secret", "unlocked_door"]

    # An L-shaped line in the empty lower left: two walls meeting at the corner.
    stroke(page, [(20, 120), (60, 121), (110, 119), (150, 120), (151, 150), (150, 190)], release=False)
    assert page.locator("#wall-overlay .freehand-preview").count() == 2     # previewed while drawing
    pw.expect(page.locator("#wall-status")).to_contain_text("Drawing: 2 walls")
    page.mouse.up()
    pw.expect(page.locator("#wall-status")).to_contain_text("Added 2 walls as one Undo step")
    assert page.locator("#wall-overlay .freehand-preview").count() == 0
    new = saved(page, writes)[len(WALLS):]
    assert len(new) == 2 and all(w[4] == "wall" and w[5] is True for w in new)
    assert new[0][2:4] == new[1][0:2]                       # one shared corner
    assert abs(new[0][2] - 150) < 6 and abs(new[0][3] - 120) < 6

    # One Undo removes the whole line; Redo brings it back.
    stroke(page, [(20, 170), (60, 172), (100, 168)])
    pw.expect(page.locator("#wall-count")).to_contain_text(f"{len(WALLS) + 3} segments")
    page.click("#wall-undo")
    pw.expect(page.locator("#wall-count")).to_contain_text(f"{len(WALLS) + 2} segments")
    page.click("#wall-redo")
    pw.expect(page.locator("#wall-count")).to_contain_text(f"{len(WALLS) + 3} segments")


def test_detail_snapping_closing_and_escape(walls):
    page, writes, data = walls
    tool(page, "window")
    # A drag from an existing endpoint (100, 50) draws from it instead of moving it.
    stroke(page, [(101, 51), (60, 80), (30, 120)])
    new = saved(page, writes)[len(WALLS):]
    assert new and new[0][:2] == [100, 50] and all(w[4] == "window" for w in new)
    assert writes[-1]["walls"][0][:4] == [100, 50, 200, 50]          # the existing wall did not move

    # A rough circle ending near its start closes; a higher detail gives fewer walls.
    circle = [(320 + 40 * math.cos(a / 8), 120 + 40 * math.sin(a / 8)) for a in range(0, 51)]
    counts = {}
    for detail in ("2", "12"):
        page.locator("#freehand-detail").fill(detail)
        page.locator("#freehand-detail").dispatch_event("input")
        before = len(data["walls"])
        stroke(page, circle, steps=1)
        pw.expect(page.locator("#wall-status")).to_contain_text("(closed shape)")
        ring = saved(page, writes)[before:]
        assert ring[0][:2] == ring[-1][2:4]                          # the shape is closed
        counts[detail] = len(ring)
    assert counts["12"] < counts["2"]
    pw.expect(page.locator("#freehand-detail-value")).to_have_text("12 px")

    # Escape cancels a line being drawn.
    before = page.locator("#wall-count").text_content()
    stroke(page, [(20, 180), (80, 182)], release=False)
    page.locator("#wall-viewport").focus()
    page.keyboard.press("Escape")
    page.mouse.up()
    pw.expect(page.locator("#wall-status")).to_contain_text("Free-hand line cancelled")
    assert page.locator("#wall-count").text_content() == before
