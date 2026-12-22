"""Fog of war engine.

How area reveal works
---------------------
1. All blocking wall segments are transformed into image space (calibration)
   and rasterised as thick lines onto a "work" bitmap (max `work_max_dim` px).
2. The open (non-wall) pixels are split into 4-connected components with
   scipy.ndimage.label - every component is one area / room enclosed by walls.
3. A fog operation stores only the clicked point. Replaying the ordered ops
   (reveal / hide / reveal_all / hide_all) yields the set of revealed labels.
4. The revealed mask is dilated by the wall thickness so the walls bounding a
   revealed room are visible too, then composited over the map for viewers.

Labels are cached per (map, walls_version); masks per (map, fog_version).
The engine is storage-agnostic: callers pass in plain data.
"""

import io
import hashlib
import math
import threading
from collections import OrderedDict
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Mapping

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps
from scipy import ndimage

from . import freehand
from .wall_model import Calibration, FogOp, FogOps, WallSegment

DOOR_KINDS = frozenset({"door", "secret", "locked_door", "unlocked_door", "portal"})


@dataclass(slots=True)
class MapSpec:
    id: int
    width: int
    height: int
    image_path: Path
    calibration: Calibration
    doors_block: bool
    walls_version: int
    fog_version: int
    cache_token: str = ""
    door_arrow_color: str = "#46c0ff"
    door_arrows_enabled: bool = True
    locked_door_arrow_color: str = "#ff9f43"
    viewer_door_arrows_enabled: bool | None = None
    arrow_audience: str = "admin"
    viewer_portal_arrows_enabled: bool = False
    viewer_secret_arrows_enabled: bool = False
    transition_markers: tuple = ()
    viewer_transition_markers: bool = True
    viewer_transition_labels: bool = True
    alternate_image_path: Path | None = None
    double_reveal_rooms: tuple = ()
    labyrinth_explored: bool = False  # I16: players see previously seen areas dimmed

    @property
    def viewer_arrows_enabled(self) -> bool:
        # Old manually-created specs keep shared behavior; DB rows have an explicit viewer flag.
        return self.door_arrows_enabled if self.viewer_door_arrows_enabled is None else self.viewer_door_arrows_enabled


    @property
    def identity(self) -> str:
        # Includes the random DB incarnation token: deleted IDs cannot alias new maps.
        data = (self.cache_token, str(self.image_path), self.width, self.height,
                str(self.alternate_image_path), self.double_reveal_rooms, "labyrinth-v1", self.labyrinth_explored,
                self.calibration, self.doors_block, self.door_arrow_color, self.door_arrows_enabled, self.locked_door_arrow_color, self.viewer_arrows_enabled, "viewer-exceptions-v1", self.arrow_audience, self.viewer_portal_arrows_enabled, self.viewer_secret_arrows_enabled, "transitions-v1", self.transition_markers, self.viewer_transition_markers, self.viewer_transition_labels)
        return hashlib.sha256(repr(data).encode()).hexdigest()[:32]

    @classmethod
    def from_row(cls, row: Mapping[str, Any], maps_dir: Path) -> "MapSpec":
        return cls(
            id=row["id"], width=row["width"], height=row["height"],
            image_path=maps_dir / row["image_file"],
            calibration=Calibration(row["wall_offset_x"], row["wall_offset_y"],
                                    row["wall_scale_x"], row["wall_scale_y"]),
            doors_block=bool(row["doors_block"]),
            walls_version=row["walls_version"], fog_version=row["fog_version"],
            locked_door_arrow_color=row["locked_door_arrow_color"] if "locked_door_arrow_color" in row.keys() else "#ff9f43",
            door_arrow_color=row["door_arrow_color"] if "door_arrow_color" in row.keys() else "#46c0ff",
            door_arrows_enabled=bool(row["door_arrows_enabled"]) if "door_arrows_enabled" in row.keys() else True,
            viewer_door_arrows_enabled=bool(row["viewer_door_arrows_enabled"]) if "viewer_door_arrows_enabled" in row.keys() else bool(row["door_arrows_enabled"]) if "door_arrows_enabled" in row.keys() else True,
            viewer_portal_arrows_enabled=bool(row["viewer_portal_arrows_enabled"]) if "viewer_portal_arrows_enabled" in row.keys() else False,
            viewer_secret_arrows_enabled=bool(row["viewer_secret_arrows_enabled"]) if "viewer_secret_arrows_enabled" in row.keys() else False,
            viewer_transition_markers=bool(row["viewer_transition_markers"]) if "viewer_transition_markers" in row.keys() else True,
            viewer_transition_labels=bool(row["viewer_transition_labels"]) if "viewer_transition_labels" in row.keys() else True,
            cache_token=row["cache_token"] if "cache_token" in row.keys() else "",
            labyrinth_explored=bool(row["labyrinth_enabled"] and row["labyrinth_explored"])
            if "labyrinth_explored" in row.keys() else False,
        )


@dataclass(slots=True)
class AreaMap:
    labels: np.ndarray      # int32 (h, w); 0 = wall pixel
    count: int              # number of areas
    sizes: np.ndarray       # pixel count per label
    scale: float            # work px per image px
    region_slices: list | None = field(default=None, repr=False, compare=False)
    region_signatures: dict = field(default_factory=dict, repr=False, compare=False)

    @property
    def shape(self) -> tuple[int, int]:
        return self.labels.shape  # (h, w)


@dataclass(slots=True)
class LabyrinthState:
    """Replay result in labyrinth mode (I16).

    ``window``: visible areas, oldest first, each with the point that last revealed it
    (None after Reveal all). ``seen``: areas uncovered since the last Hide all;
    ``previously_seen`` are those no longer visible.
    """
    visible: set
    seen: dict
    window: dict
    all_mode: bool

    @property
    def previously_seen(self) -> set:
        return set(self.seen) - self.visible


def freehand_points(text):
    """The points of a stroke (I22)."""
    return freehand._loaded(text)[2]


_ALL = '{"shape":"all","size":4.0,"points":[[0.0,0.0]]}'   # a stroke over the whole map


class _PartyState:
    """Fog of the group or one party during a replay; ``size`` None means no labyrinth."""

    def __init__(self, size):
        self.size = size
        self.window: dict = {}      # label -> (point, time), oldest first (labyrinth) or all revealed
        self.seen: dict = {}        # label -> point, since the last reset (labyrinth)
        self.all_mode = False
        self.hidden_in_all: set = set()
        self.last = None            # (label, point, time) of the newest reveal: the location (I18)
        self.layers = [[]]          # I22: free-hand strokes, each layer an ordered list of (op, stroke)

    def copy(self, size):
        state = _PartyState(size)
        state.window, state.seen = dict(self.window), dict(self.seen)
        state.all_mode, state.hidden_in_all, state.last = self.all_mode, set(self.hidden_in_all), self.last
        state.layers = [list(layer) for layer in self.layers]
        state._trim()
        return state

    def _trim(self):
        if self.size:
            while len(self.window) > self.size:
                del self.window[next(iter(self.window))]

    def stroke(self, op, text):
        """A free-hand stroke (I22): every layer gets it, so it erases or paints for all."""
        for layer in self.layers:
            layer.append((op, text))

    def apply(self, op, lab, point, clock, count):
        if op == "reveal_all":
            self.all_mode, self.hidden_in_all = True, set()
            self.stroke("erase", _ALL)
            if self.size:
                for label in range(1, count + 1):
                    self.seen.setdefault(label, None)
        elif op == "hide_all":
            self.window, self.seen, self.all_mode, self.hidden_in_all, self.last = {}, {}, False, set(), None
            self.layers = [[]]
        elif op == "hide":
            self.window.pop(lab, None)
            if self.all_mode:
                self.hidden_in_all.add(lab)
        elif op == "reveal":
            if self.size:
                self.all_mode = False
            else:
                self.hidden_in_all.discard(lab)
            self.window.pop(lab, None)
            self.window[lab] = (point, clock)
            self.seen[lab] = point
            self.last = (lab, point, clock)
            self._trim()

    def absorb(self, other):
        """Merge (I18): everything both saw; in a labyrinth the newest areas of both, trimmed.

        The joining party comes to this party, so this party's location stays (and stays
        uncovered in a labyrinth); only a party without a location takes the other's."""
        merged = {**self.window, **other.window}
        for label in set(self.window) & set(other.window):
            merged[label] = max(self.window[label], other.window[label], key=lambda entry: entry[1])
        self.window = dict(sorted(merged.items(), key=lambda item: item[1][1]))
        self.seen = {**other.seen, **self.seen}
        self.layers = self.layers + [list(layer) for layer in other.layers]   # what either uncovered (I22)
        self.all_mode = self.all_mode or other.all_mode
        self.hidden_in_all = (self.hidden_in_all & other.hidden_in_all) if self.all_mode else set()
        if not self.last:
            self.last = other.last
        if self.last and self.last[0] in self.window:
            self.window[self.last[0]] = self.window.pop(self.last[0])
        self._trim()

    def visible(self, count):
        if self.all_mode:
            return set(range(1, count + 1)) - self.hidden_in_all
        return set(self.window)


def _take_notes(notes, attached, states, only=None):
    """Scribes write down what the party they are with has seen (I18 step 3)."""
    for user, party in attached.items():
        if (only is None or user == only) and party in states:
            notes.setdefault(user, {}).update(states[party].seen)


class PartyReplay:
    """Result of ``FogEngine.replay``: the group's and each party's fog (I18).

    ``scribes``: (current scribes per party, notes per player), or None when the
    campaign is not split.
    """

    def __init__(self, states, view, scribes=None):
        self.states, self.view, self._count, self.scribes = states, view, None, scribes
        self.freehand = set()   # labels of free-hand areas (I22)

    def layers(self, view=...):
        """The free-hand stroke layers of a view: one party's, or every party's (I22)."""
        view = self.view if view is ... else view
        return [layer for state in self._states(view) for layer in state.layers]

    def bind(self, count):
        self._count = count
        return self

    @property
    def parties(self):
        return sorted(p for p in self.states if p is not None)

    def _states(self, view):
        if view is not None:
            return [self.states.get(view, self.states[None])]
        parties = [s for p, s in self.states.items() if p is not None]
        return parties or [self.states[None]]

    def visible(self, view=...):
        view = self.view if view is ... else view
        out = set()
        for state in self._states(view):
            out |= state.visible(self._count)
        return out

    def state(self, view=..., group=False) -> LabyrinthState:
        """A LabyrinthState for one view (everyone together when None)."""
        view = self.view if view is ... else view
        states = [self.states[None]] if group else self._states(view)
        visible = set()
        seen, window = {}, {}
        for state in states:
            visible |= state.visible(self._count)
            seen.update(state.seen)
            for label, (point, clock) in state.window.items():
                if label not in window or clock > window[label][1]:
                    window[label] = (point, clock)
        window = {label: entry[0] for label, entry in sorted(window.items(), key=lambda item: item[1][1])}
        if view is not None and not group and self.scribes is not None:
            # A party remembers only what its scribes wrote down (I18 step 3).
            current, notes = self.scribes
            seen = {}
            for user in current.get(view, ()):
                seen.update(notes.get(user, {}))
        return LabyrinthState(visible=visible, seen=seen, window=window, all_mode=all(s.all_mode for s in states))

    def location(self, party):
        """(point) of a party's newest reveal on this map, or None."""
        state = self.states.get(party)
        return state.last[1] if state and state.last else None


@dataclass(slots=True)
class RevealResult:
    label: int
    fraction: float         # share of the map covered by the clicked area
    leak_warning: bool


class _LRU[K, V]:
    def __init__(self, size: int):
        self.size = size
        self._d: OrderedDict[K, V] = OrderedDict()
        self._lock = threading.Lock()

    def get(self, key: K) -> V | None:
        with self._lock:
            if key in self._d:
                self._d.move_to_end(key)
                return self._d[key]
            return None

    def put(self, key: K, value: V) -> None:
        with self._lock:
            self._d[key] = value
            self._d.move_to_end(key)
            while len(self._d) > self.size:
                self._d.popitem(last=False)

    def drop_map(self, map_id: int) -> None:
        with self._lock:
            for k in [k for k in self._d if k[0] == map_id]:
                del self._d[k]


def _hex_to_rgb(color: str) -> tuple[int, int, int]:
    c = color.lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)


class FogEngine:
    def __init__(self, fog_cfg: Mapping[str, Any], viewer_cfg: Mapping[str, Any], cache_dir: Path):
        self.work_max_dim = int(fog_cfg["work_max_dim"])
        self.thickness = max(1, int(fog_cfg["wall_thickness"]))
        self.leak_fraction = float(fog_cfg["leak_warn_fraction"])
        self.feather = float(fog_cfg["feather_px"])
        self.fog_rgb = _hex_to_rgb(str(fog_cfg["fog_color"]))
        self.viewer_max_dim = int(viewer_cfg["max_image_dim"])
        self.viewer_format = str(viewer_cfg["image_format"]).lower()
        self.viewer_quality = int(viewer_cfg["image_quality"])
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self._areas: _LRU[tuple, AreaMap] = _LRU(8)
        self._masks: _LRU[tuple, np.ndarray] = _LRU(16)
        self._map_locks: dict[int, threading.RLock] = {}
        self._locks_guard = threading.Lock()

    # ------------------------------------------------------------------ utils
    def _lock(self, map_id: int) -> threading.RLock:
        with self._locks_guard:
            return self._map_locks.setdefault(map_id, threading.RLock())

    def work_scale(self, width: int, height: int) -> float:
        return min(1.0, self.work_max_dim / max(width, height, 1))

    def invalidate(self, map_id: int) -> None:
        with self._lock(map_id):
            self._areas.drop_map(map_id)
            self._masks.drop_map(map_id)
            for f in self.cache_dir.glob(f"viewer_{map_id}_*"):
                f.unlink(missing_ok=True)
            for f in self.cache_dir.glob(f"base_{map_id}_*"):
                f.unlink(missing_ok=True)

    def cache_identity(self, spec: MapSpec) -> str:
        # Bump the tag whenever rendering changes, so images cached on disk by an older
        # version are not served again (v4: dimmed areas keep their walls, 3.7.2).
        config = ("fog-cache-v5-freehand-walls", spec.identity, self.work_max_dim, self.thickness,
                  self.feather, self.fog_rgb, self.viewer_max_dim,
                  self.viewer_format, self.viewer_quality)
        return hashlib.sha256(repr(config).encode()).hexdigest()[:32]

    @staticmethod
    def active_segments(segments: list[WallSegment], doors_block: bool) -> list[WallSegment]:
        return [s for s in segments if s.blocks and (doors_block or s.kind not in DOOR_KINDS)]

    # ------------------------------------------------------------- area map
    def area_map(self, spec: MapSpec, segments: list[WallSegment]) -> AreaMap:
        key = (spec.id, self.cache_identity(spec), spec.walls_version)
        cached = self._areas.get(key)
        if cached is not None:
            return cached
        with self._lock(spec.id):
            cached = self._areas.get(key)
            if cached is None:
                cached = self.build_area_map(spec.width, spec.height, segments, spec.calibration, spec.doors_block)
                self._areas.put(key, cached)
        return cached

    def build_area_map(self, width: int, height: int, segments: list[WallSegment],
                       calibration: Calibration, doors_block: bool) -> AreaMap:
        scale = self.work_scale(width, height)
        ww, wh = max(1, math.ceil(width * scale)), max(1, math.ceil(height * scale))
        wall_img = Image.new("L", (ww, wh), 0)
        draw = ImageDraw.Draw(wall_img)
        r = self.thickness / 2
        for s in self.active_segments(segments, doors_block):
            x1, y1 = calibration.apply(s.x1, s.y1)
            x2, y2 = calibration.apply(s.x2, s.y2)
            p1, p2 = (x1 * scale, y1 * scale), (x2 * scale, y2 * scale)
            draw.line([p1, p2], fill=255, width=self.thickness)
            for px, py in (p1, p2):  # round caps close gaps at corners
                draw.ellipse([px - r, py - r, px + r, py + r], fill=255)
        open_px = np.asarray(wall_img) == 0
        labels, count = ndimage.label(open_px)  # default structure = 4-connectivity
        sizes = np.bincount(labels.ravel(), minlength=count + 1)
        return AreaMap(labels=labels.astype(np.int32), count=int(count), sizes=sizes, scale=scale)

    def label_at(self, area: AreaMap, x: float, y: float) -> int:
        h, w = area.shape
        px = min(max(int(x * area.scale), 0), w - 1)
        py = min(max(int(y * area.scale), 0), h - 1)
        lab = int(area.labels[py, px])
        if lab:
            return lab
        # Clicked on a wall line: pick the nearest open pixel within a small radius.
        radius = self.thickness * 3
        y0, y1 = max(0, py - radius), min(h, py + radius + 1)
        x0, x1 = max(0, px - radius), min(w, px + radius + 1)
        window = area.labels[y0:y1, x0:x1]
        ys, xs = np.nonzero(window)
        if len(ys) == 0:
            return 0
        d = (ys + y0 - py) ** 2 + (xs + x0 - px) ** 2
        i = int(np.argmin(d))
        return int(window[ys[i], xs[i]])

    def describe_click(self, area: AreaMap, x: float, y: float) -> RevealResult:
        lab = self.label_at(area, x, y)
        total = area.labels.size
        frac = float(area.sizes[lab]) / total if lab else 0.0
        return RevealResult(label=lab, fraction=frac, leak_warning=frac >= self.leak_fraction)

    # ------------------------------------------------------------------ masks
    def replay(self, area: AreaMap, ops: list[FogOp]) -> "PartyReplay":
        """Replay the fog history once, keeping one state per party (I18).

        Untagged steps apply to everyone (the group and every party). A split gives
        a party a copy of its source's state (the group's when the source is None);
        a merge unites the source into the party and ends the source. In labyrinth
        mode every state keeps only its own last N areas (I16): a party's own N, or
        the map's.
        """
        map_size = getattr(ops, "labyrinth", None)
        sizes = getattr(ops, "party_sizes", {}) or {}
        size_of = (lambda party: sizes.get(party) or map_size) if map_size else (lambda party: None)
        states: dict = {None: _PartyState(size_of(None))}
        # Scribes (I18 step 3): each player's notes (label -> point) and the party they keep
        # them with. A player without a scribe step on this map has been with their current
        # party from the start; otherwise with the party their first step left.
        scribes = getattr(ops, "scribes", None) or {}
        attached = {user: party for party, users in scribes.items() for user in users}
        first_seen: set = set()
        for op in ops:
            if op.op == "scribe" and op.scribe is not None and op.scribe not in first_seen:
                first_seen.add(op.scribe)
                attached[op.scribe] = op.source
        attached = {user: party for user, party in attached.items() if party is not None}
        notes: dict = {user: {} for user in attached}
        # Free-hand areas (I22): their fog is what strokes uncovered, not the whole area.
        freehand = {self.label_at(area, x, y) for x, y in getattr(ops, "freehand", ())} - {0, None}
        clock = 0
        for op in ops:
            clock += 1
            party = getattr(op, "party", None)
            kind = op.op
            if op.op == "scribe":
                if op.scribe is not None:
                    notes.setdefault(op.scribe, {})
                    if party is None:
                        attached.pop(op.scribe, None)
                    else:
                        attached[op.scribe] = party
                        _take_notes(notes, attached, states, op.scribe)
                continue
            if op.op == "split":
                if party is not None:
                    states[party] = states.get(getattr(op, "source", None), states[None]).copy(size_of(party))
                    _take_notes(notes, attached, states)
                continue
            if op.op == "merge":
                source = getattr(op, "source", None)
                absorbed = states.pop(source, None) if source is not None else None   # never the group
                if party in states and absorbed is not None:
                    states[party].absorb(absorbed)
                    _take_notes(notes, attached, states)
                continue
            lab = None
            if kind in ("erase", "paint"):
                stroke = getattr(op, "stroke", None)
                if not stroke:
                    continue
                targets = states.values() if party is None else [states.setdefault(party, states[None].copy(size_of(party)))]
                for state in targets:
                    state.stroke(kind, stroke)
                # Erasing in a free-hand area enters it: it becomes the party's newest area,
                # one area in a labyrinth window, whatever part of it is uncovered.
                lab = self.label_at(area, op.x, op.y) if kind == "erase" and op.x is not None else None
                if lab not in freehand:
                    continue
                kind = "reveal"
                # The party is where the stroke ended (its last point in that area).
                point = (op.x, op.y)
                for x, y in reversed(freehand_points(stroke)):
                    if self.label_at(area, x, y) == lab:
                        point = (x, y)
                        break
            else:
                point = (op.x, op.y)
            if kind in ("reveal", "hide"):
                if op.x is None or op.y is None:
                    continue
                lab = self.label_at(area, op.x, op.y)
                if not lab:
                    continue
            targets = states.values() if party is None else [states.setdefault(party, states[None].copy(size_of(party)))]
            for state in targets:
                state.apply(kind, lab, point, clock, area.count)
            if attached:
                touched = set(states) if party is None else {party}
                if op.op == "hide_all":   # the party starts over: so do its scribes' notes
                    for user, with_party in attached.items():
                        if with_party in touched:
                            notes[user] = {}
                elif kind == "reveal":
                    for user, with_party in attached.items():
                        if with_party in touched and with_party in states:
                            notes[user][lab] = point
                elif op.op == "reveal_all":
                    _take_notes(notes, attached, states)
        replay = PartyReplay(states, getattr(ops, "view", None),
                             None if getattr(ops, "scribes", None) is None else (ops.scribes, notes)).bind(area.count)
        replay.freehand = freehand
        return replay

    def labyrinth_state(self, area: AreaMap, ops: list[FogOp], size: int) -> LabyrinthState:
        """The labyrinth window of ``ops`` with window ``size`` (I16), for ``ops.view``:
        one party, or every party together (I18)."""
        ops = ops.with_labyrinth(size) if isinstance(ops, FogOps) else FogOps(ops, size)
        return self.replay(area, ops).state()

    @staticmethod
    def dimmed(spec: MapSpec, ops: list[FogOp]) -> bool:
        """Whether a screen shows areas seen before dimmed (labyrinth mode, I16). While the
        party is split a party's screen shows them when the party has a scribe, whatever the
        map's setting (I18 step 3); otherwise the map's setting decides."""
        if not getattr(ops, "labyrinth", None):
            return False
        scribes, view = getattr(ops, "scribes", None), getattr(ops, "view", None)
        if scribes is not None and view is not None:
            return bool(scribes.get(view))
        return spec.labyrinth_explored

    def revealed_labels(self, area: AreaMap, ops: list[FogOp]) -> set[int]:
        """Areas uncovered in ``ops.view``: a party's, or everyone's together (the DM).
        A free-hand area (I22) counts once it is entered (an erase stroke or a reveal in it),
        however little of it the strokes uncovered; ``mask`` draws only what they uncovered."""
        return self.replay(area, ops).visible()

    def _freehand_mask(self, spec: MapSpec, area: AreaMap, replay, labels: set) -> np.ndarray:
        """What strokes uncovered in the free-hand areas among ``labels``, with the walls.

        Each stroke is clipped to the area it starts in together with the whole wall
        around it; the result is then shared out like a reveal of all of ``labels``, so a
        wall between two uncovered areas shows completely and a wall next to a hidden
        area keeps its safe margin (reported 2026-12-22: a fog line along such walls)."""
        if not set(labels) & replay.freehand:
            return np.zeros(area.shape, dtype=bool)
        regions: dict = {}

        def clip(x, y):   # the area a stroke starts in, with the whole wall around it
            label = self.label_at(area, x, y)
            if label not in regions:
                if label:
                    inside = area.labels == label
                    # Generous: only wall pixels are added, and the sharing below decides
                    # which of them show.
                    regions[label] = (ndimage.binary_dilation(inside, np.ones((3, 3), bool),
                                                              iterations=self.thickness + 2)
                                      & (inside | (area.labels == 0)))
                else:
                    regions[label] = None
            return regions[label]
        drawn = freehand.draw(replay.layers(), area.shape, area.shape[1] / max(1, spec.width), clip)
        return drawn & self._labels_mask(area, set(labels)) if drawn.any() else drawn

    def mask(self, spec: MapSpec, segments: list[WallSegment], ops: list[FogOp]) -> np.ndarray:
        """Boolean revealed-mask at work resolution."""
        key = (spec.id, self.cache_identity(spec), spec.walls_version, spec.fog_version,
               ops.view_key() if hasattr(ops, "view_key") else "")
        cached = self._masks.get(key)
        if cached is not None:
            return cached
        area = self.area_map(spec, segments)
        replay = self.replay(area, ops)
        visible = replay.visible()
        m = self._labels_mask(area, visible - replay.freehand)
        if visible & replay.freehand:
            m = m | self._freehand_mask(spec, area, replay, visible)
        self._masks.put(key, m)
        return m

    def _labels_mask(self, area: AreaMap, revealed: set) -> np.ndarray:
        """Areas ``revealed`` with their share of the walls around them (see ``mask``)."""
        if area.count and len(revealed) == area.count:
            m = np.ones(area.shape, dtype=bool)
        elif not revealed:
            m = np.zeros(area.shape, dtype=bool)
        else:
            interiors = np.isin(area.labels, np.fromiter(revealed, dtype=np.int32))
            m = ndimage.binary_dilation(interiors, iterations=self.thickness)
            # Wall coverage must not disclose another hidden open component.
            m &= interiors | (area.labels == 0)
            # A wall stroke straddles its line. Show only stroke pixels at least one
            # work pixel nearer a revealed interior than a hidden one: a work pixel
            # spans several map pixels, so the margin keeps the scaled edge on the
            # revealed side and a door or wall never discloses hidden-side artwork
            # (bug 30).
            hidden = (area.labels > 0) & ~interiors
            if hidden.any():
                m = interiors | self._nearer_revealed(m & ~interiors, interiors, hidden)
        return m

    def dimmed_mask(self, spec: MapSpec, segments: list[WallSegment], ops: list[FogOp]) -> np.ndarray:
        """Areas seen before, with the walls around and between them, outside the uncovered
        mask (labyrinth mode's dimmed view). Walls are shared out as for uncovered areas, so a
        wall between two dimmed areas, or a dimmed and an uncovered one, shows (not as fog)."""
        area = self.area_map(spec, segments)
        size = getattr(ops, "labyrinth", None)
        seen = self.labyrinth_state(area, ops, size).previously_seen if size else set()
        if not seen:
            return np.zeros(area.shape, dtype=bool)
        replay = self.replay(area, ops)
        labels = seen | replay.visible()
        dimmed = self._labels_mask(area, labels - replay.freehand)
        if seen & replay.freehand:   # a free-hand area seen before: only what was uncovered in it (I22)
            dimmed = dimmed | self._freehand_mask(spec, area, replay, labels)
        return dimmed & ~self.mask(spec, segments, ops)

    def _nearer_revealed(self, candidates: np.ndarray, interiors: np.ndarray,
                         hidden: np.ndarray) -> np.ndarray:
        """Candidates at least one pixel nearer revealed interiors than hidden ones.

        Distances are chamfer transforms inside a box around the candidates.
        City-block steps never under-count the Euclidean distance to revealed
        pixels and chessboard steps never over-count it to hidden ones, so the
        test is conservative: an uncertain pixel stays fogged.
        """
        keep = np.zeros_like(candidates)
        ys, xs = np.nonzero(candidates)
        if len(ys) == 0:
            return keep
        limit = self.thickness + 2  # beyond the candidates' reach of any seed
        y0, y1 = max(0, ys.min() - limit), min(candidates.shape[0], ys.max() + limit + 1)
        x0, x1 = max(0, xs.min() - limit), min(candidates.shape[1], xs.max() + limit + 1)
        box = (slice(y0, y1), slice(x0, x1))

        if not hidden[box].any():  # no hidden pixel within reach of any candidate
            return candidates.copy()
        # Chamfer distances to the nearest seed pixel, inside the box only.
        to_revealed = ndimage.distance_transform_cdt(~interiors[box], metric="taxicab")
        to_hidden = ndimage.distance_transform_cdt(~hidden[box], metric="chessboard")
        keep[box] = candidates[box] & (to_revealed + 1 <= to_hidden)
        return keep

    # Admin hue for areas seen before in labyrinth mode (I16); distinct from the
    # named-areas overlay colours (red, green, blue, grey) and the door arrows.
    LABYRINTH_SEEN_RGBA = (168, 85, 247, 150)

    def previously_seen_interiors(self, spec: MapSpec, segments: list[WallSegment], ops: list[FogOp]) -> np.ndarray:
        """Interiors of areas no longer visible in labyrinth mode, at work resolution (empty otherwise)."""
        area = self.area_map(spec, segments)
        size = getattr(ops, "labyrinth", None)
        labels = self.labyrinth_state(area, ops, size).previously_seen if size else set()
        if not labels:
            return np.zeros(area.shape, dtype=bool)
        return np.isin(area.labels, np.fromiter(labels, dtype=np.int32))

    def player_visible(self, spec: MapSpec, segments: list[WallSegment], ops: list[FogOp]) -> np.ndarray:
        """What the players can see at work resolution: the mask, plus dimmed areas seen before
        when the map shows them (labyrinth mode's dimmed option). Used for their automatic fit."""
        visible = self.mask(spec, segments, ops)
        if self.dimmed(spec, ops):
            visible = visible | self.dimmed_mask(spec, segments, ops)
        return visible

    def party_history(self, spec: MapSpec, segments: list[WallSegment], ops: list[FogOp]) -> dict:
        """{party: labels it has seen that no party sees now}: each party's route for the DM
        (I18, labyrinth mode). Empty when the campaign is not split or not a labyrinth."""
        size = getattr(ops, "labyrinth", None)
        if not size:
            return {}
        area = self.area_map(spec, segments)
        replay = self.replay(area, ops.with_view(None) if isinstance(ops, FogOps) else ops)
        visible = replay.visible(None)
        return {party: set(replay.states[party].seen) - visible for party in replay.parties}

    STRIPE_PX = 12

    def labyrinth_png(self, spec: MapSpec, segments: list[WallSegment], ops: list[FogOp],
                      colours: dict | None = None) -> bytes:
        """RGBA PNG at work resolution: previously seen areas tinted, everything else transparent.

        With ``colours`` ({party: "#rrggbb"}) and a split campaign, each party's areas seen
        before are tinted in its colour; areas several parties saw get diagonal stripes of
        their colours (I18)."""
        history = self.party_history(spec, segments, ops) if colours else {}
        if history:
            area = self.area_map(spec, segments)
            rgba = np.zeros(area.shape + (4,), dtype=np.uint8)
            masks = [(party, np.isin(area.labels, np.fromiter(labels, dtype=np.int32)))
                     for party, labels in sorted(history.items()) if labels]
            if masks:
                count = sum(mask.astype(np.int32) for _, mask in masks)
                yy, xx = np.indices(area.shape)
                stripe = (xx + yy) // self.STRIPE_PX
                before = np.zeros(area.shape, dtype=np.int32)
                for party, mask in masks:
                    pick = mask & (stripe % np.maximum(count, 1) == before)
                    rgba[pick] = (*_hex_to_rgb(colours.get(party, "#a855f7")), self.LABYRINTH_SEEN_RGBA[3])
                    before += mask
        else:
            seen = self.previously_seen_interiors(spec, segments, ops)
            rgba = np.zeros(seen.shape + (4,), dtype=np.uint8)
            rgba[seen] = self.LABYRINTH_SEEN_RGBA
        buf = io.BytesIO()
        Image.fromarray(rgba, "RGBA").save(buf, "PNG", optimize=False, compress_level=3)
        return buf.getvalue()

    FREEHAND_RGB = (34, 211, 238)

    def freehand_png(self, spec: MapSpec, segments: list[WallSegment], points) -> bytes:
        """I22: DM-only RGBA PNG at work resolution marking the free-hand areas with a light
        tint and diagonal hatching; transparent elsewhere. The editor also reads its alpha to
        tell whether a point is in a free-hand area."""
        area = self.area_map(spec, segments)
        labels = {self.label_at(area, x, y) for x, y in points} - {0, None}
        rgba = np.zeros(area.shape + (4,), dtype=np.uint8)
        if labels:
            inside = np.isin(area.labels, np.fromiter(labels, dtype=np.int32))
            yy, xx = np.indices(area.shape)
            hatch = ((xx + yy) // 3) % 4 == 0
            rgba[inside] = (*self.FREEHAND_RGB, 28)
            rgba[inside & hatch] = (*self.FREEHAND_RGB, 90)
        buf = io.BytesIO()
        Image.fromarray(rgba, "RGBA").save(buf, "PNG", optimize=False, compress_level=3)
        return buf.getvalue()

    def admin_mask_png(self, spec: MapSpec, segments: list[WallSegment], ops: list[FogOp]) -> bytes:
        """RGBA PNG at work resolution; alpha 255 where revealed."""
        m = self.mask(spec, segments, ops)
        alpha = Image.fromarray((m * 255).astype(np.uint8), "L")
        img = Image.new("RGBA", alpha.size, (255, 255, 255, 0))
        img.putalpha(alpha)
        buf = io.BytesIO()
        img.save(buf, "PNG", optimize=False, compress_level=3)
        return buf.getvalue()

    # -------------------------------------------------------- viewer image
    def _base_image(self, spec: MapSpec) -> Image.Image:
        path = self.cache_dir / f"base_{spec.id}_{self.cache_identity(spec)}_{spec.walls_version}.png"
        if path.exists():
            return Image.open(path).convert("RGB")
        with Image.open(spec.image_path) as src:
            img = src.convert("RGB")
        img.thumbnail((self.viewer_max_dim, self.viewer_max_dim), Image.Resampling.LANCZOS)
        for f in self.cache_dir.glob(f"base_{spec.id}_*.png"):
            f.unlink(missing_ok=True)
        img.save(path, "PNG", compress_level=1)
        return img

    @property
    def viewer_ext(self) -> str:
        return {"jpeg": "jpg", "jpg": "jpg", "png": "png"}.get(self.viewer_format, "webp")

    @property
    def viewer_media_type(self) -> str:
        return {"jpg": "image/jpeg", "png": "image/png"}.get(self.viewer_ext, "image/webp")

    def door_arrow_overlay(self, spec, segments, ops):
        from .door_arrows import overlay
        return overlay(self, spec, segments, ops)

    def door_arrows_png(self, spec, segments, ops) -> bytes:
        buf = io.BytesIO()
        self.door_arrow_overlay(spec, segments, ops).save(buf, "PNG")
        return buf.getvalue()

    def background_bytes(self, campaign_id: int, version: str, source: Path) -> bytes:
        """Campaign blank-screen background scaled and encoded like the player image."""
        safe = "".join(ch for ch in version if ch.isalnum() or ch in "-_") or "0"
        key = -int(campaign_id)  # own lock namespace, never a map id
        with self._lock(key):
            out = self.cache_dir / f"background_{int(campaign_id)}_{safe}.{self.viewer_ext}"
            if out.exists():
                return out.read_bytes()
            with Image.open(source) as opened:
                image = opened.convert("RGB")
            image.thumbnail((self.viewer_max_dim, self.viewer_max_dim), Image.Resampling.LANCZOS)
            for old in self.cache_dir.glob(f"background_{int(campaign_id)}_*"):
                old.unlink(missing_ok=True)
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            tmp = out.with_suffix(".tmp")
            params: dict[str, Any] = {}
            if self.viewer_ext == "webp":
                params = {"quality": self.viewer_quality, "method": 2}
            elif self.viewer_ext == "jpg":
                params = {"quality": self.viewer_quality, "optimize": True}
            image.save(tmp, {"jpg": "JPEG", "png": "PNG"}.get(self.viewer_ext, "WEBP"), **params)
            tmp.replace(out)
            return out.read_bytes()

    def viewer_bytes(self, spec: MapSpec, segments: list[WallSegment], ops: list[FogOp]) -> bytes:
        """Capture a composite before managed cache cleanup can remove its file."""
        with self._lock(spec.id):
            return self.viewer_image(spec, segments, ops).read_bytes()

    def viewer_image(self, spec: MapSpec, segments: list[WallSegment], ops: list[FogOp]) -> Path:
        """Composite the fogged map with viewer-only arrow visibility; never mutate admin state."""
        spec = replace(spec, door_arrows_enabled=spec.viewer_arrows_enabled, arrow_audience="viewer")
        view = ops.view_key() if hasattr(ops, "view_key") else ""
        out = self.cache_dir / f"viewer_{spec.id}_{self.cache_identity(spec)}_{spec.walls_version}_{spec.fog_version}{'_' + hashlib.sha1(view.encode()).hexdigest()[:12] if view else ''}.{self.viewer_ext}"
        if out.exists():
            return out
        with self._lock(spec.id):
            if out.exists():
                return out
            m = self.mask(spec, segments, ops)
            from .double_reveal import composite
            base = composite(self, spec, segments, self._base_image(spec))
            fog = Image.new("RGB", base.size, self.fog_rgb)
            if not m.any():
                composed = fog
            else:
                support = Image.fromarray((m * 255).astype(np.uint8), "L").resize(base.size, Image.Resampling.NEAREST)
                mask_img = support
                if self.feather > 0:
                    # Soften inward only; neither resizing nor blur may expand support.
                    mask_img = ImageChops.darker(support.filter(ImageFilter.GaussianBlur(self.feather)), support)
                composed = Image.composite(base, fog, mask_img)
            if self.dimmed(spec, ops):
                # I16 option: areas seen before show dimmed, as they look now (a reverted
                # double-reveal room shows its initial artwork); never their surroundings.
                seen = self.dimmed_mask(spec, segments, ops)
                if seen.any():
                    dimmed = Image.blend(fog, ImageOps.grayscale(base).convert("RGB"), 0.45)
                    seen_img = Image.fromarray((seen * 255).astype(np.uint8), "L").resize(base.size, Image.Resampling.NEAREST)
                    composed = Image.composite(dimmed, composed, seen_img)
            arrows = self.door_arrow_overlay(spec, segments, ops).resize(base.size, Image.Resampling.NEAREST)
            composed.paste(arrows, (0, 0), arrows)
            if spec.transition_markers:
                from .map_transitions import marker_overlay
                markers=marker_overlay(self,spec,segments,ops,base.size)
                composed.paste(markers,(0,0),markers)
            for f in self.cache_dir.glob(f"viewer_{spec.id}_*"):
                f.unlink(missing_ok=True)
            tmp = out.with_suffix(".tmp")
            params: dict[str, Any] = {}
            if self.viewer_ext == "webp":
                params = {"quality": self.viewer_quality, "method": 2}   # method 2: much faster, near-equal size
            elif self.viewer_ext == "jpg":
                params = {"quality": self.viewer_quality, "optimize": True}
            composed.save(tmp, {"jpg": "JPEG", "png": "PNG"}.get(self.viewer_ext, "WEBP"), **params)
            tmp.replace(out)
        return out
