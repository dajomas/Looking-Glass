"""Battle screen (port 5200): focus toggling/validation and the room-only image."""
from dataclasses import replace
from io import BytesIO
from types import SimpleNamespace

import numpy as np
from PIL import Image, ImageDraw

from test_fog import engine, _setup  # noqa: F401 - fixture
from looking_glass.services.battle_focus import BattleFocus, current_label, CLEARING_REASONS
from looking_glass.services.viewer_area import revealed_label
from looking_glass.services.wall_model import FogOp

BOTH = [FogOp("reveal", 100, 100), FogOp("reveal", 300, 100)]


def two_colour_map(tmp_path):
    spec, segs = _setup(tmp_path, door=True)
    image = Image.new("RGB", (400, 200), (250, 0, 0))
    ImageDraw.Draw(image).rectangle((206, 0, 399, 199), fill=(0, 0, 250))  # right room is blue
    image.save(spec.image_path)
    return spec, segs


def row(map_id=1, token="t", walls=1):
    return {"id": map_id, "cache_token": token, "walls_version": walls}


def colours(data):
    pixels = np.asarray(Image.open(BytesIO(data)).convert("RGB")).reshape(-1, 3).astype(int)
    red = ((pixels[:, 0] > 200) & (pixels[:, 2] < 60)).mean()
    blue = ((pixels[:, 2] > 200) & (pixels[:, 0] < 60)).mean()
    return red, blue


def test_toggle_same_room_clears_and_other_room_switches():
    store = BattleFocus()
    assert store.get(7) is None
    assert store.toggle(7, row(), 3, 10, 10) == "zoomed"
    assert store.toggle(7, row(), 3, 12, 11) == "cleared" and store.get(7) is None
    assert store.toggle(7, row(), 3, 10, 10) == "zoomed"
    assert store.toggle(7, row(), 4, 300, 10) == "zoomed" and store.get(7).label == 4
    assert store.toggle(7, row(walls=2), 4, 300, 10) == "zoomed"  # walls changed: a new focus, not a toggle
    assert store.get(8) is None  # per campaign
    assert store.clear(7) is True and store.clear(7) is False
    assert {"active-map", "deleted", "session-checkpoint"} <= CLEARING_REASONS


def test_clear_only_the_expected_focus():
    store = BattleFocus()
    store.toggle(1, row(), 3, 10, 10)
    stale = store.get(1)
    store.toggle(1, row(), 4, 300, 10)
    assert store.clear(1, stale) is False and store.get(1).label == 4


def test_current_label_follows_reveal_hide_and_map_changes(engine, tmp_path):
    spec, segs = _setup(tmp_path, door=True)
    label = revealed_label(engine, spec, segs, BOTH, 100, 100)
    assert label and label != revealed_label(engine, spec, segs, BOTH, 300, 100)
    store = BattleFocus()
    store.toggle(1, row(), label, 100, 100)
    assert current_label(store, engine, 1, row(), spec, segs, BOTH) == label
    hidden = BOTH + [FogOp("hide", 100, 100)]  # masks are cached per fog version
    assert current_label(store, engine, 1, row(), replace(spec, fog_version=2), segs, hidden) is None
    assert store.get(1) is None
    for other in (row(map_id=2), row(token="u"), row(walls=2), None):
        store.toggle(1, row(), label, 100, 100)
        assert current_label(store, engine, 1, other, spec, segs, BOTH) is None and store.get(1) is None


def test_battle_image_shows_only_the_focused_room(engine, tmp_path):
    spec, segs = two_colour_map(tmp_path)
    left = revealed_label(engine, spec, segs, BOTH, 100, 100)
    right = revealed_label(engine, spec, segs, BOTH, 300, 100)
    data, width, height = engine.battle_bytes(spec, segs, BOTH, left)
    assert width < 260 and height <= 200
    red, blue = colours(data)
    assert red > .5 and blue == 0  # the revealed neighbour stays fogged
    data, width, _ = engine.battle_bytes(spec, segs, BOTH, right)
    red, blue = colours(data)
    assert width < 260 and blue > .5 and red < .05
    fog = np.asarray(Image.open(BytesIO(data)).convert("RGB"))[0, 0]
    assert tuple(fog) == tuple(engine.fog_rgb)  # crop margin is fog colour


def test_battle_image_is_cached_and_invalidated(engine, tmp_path):
    spec, segs = two_colour_map(tmp_path)
    label = revealed_label(engine, spec, segs, BOTH, 100, 100)
    first = engine.battle_bytes(spec, segs, BOTH, label)
    files = list(engine.cache_dir.glob("battle_1_*"))
    assert len(files) == 1 and engine.battle_bytes(spec, segs, BOTH, label) == first
    engine.invalidate(1)
    assert not list(engine.cache_dir.glob("battle_1_*"))


def test_hidden_room_cannot_be_rendered(engine, tmp_path):
    spec, segs = two_colour_map(tmp_path)
    label = revealed_label(engine, spec, segs, BOTH, 300, 100)
    try:
        engine.battle_bytes(replace(spec, fog_version=2), segs, [FogOp("reveal", 100, 100)], label)
    except ValueError:
        return
    raise AssertionError("a hidden room must not render")
