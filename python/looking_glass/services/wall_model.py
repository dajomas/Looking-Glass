"""Plain data structures shared by the importer, repositories and fog engine."""

from dataclasses import dataclass, field


@dataclass(slots=True, frozen=True)
class WallSegment:
    x1: float
    y1: float
    x2: float
    y2: float
    kind: str = "wall"     # wall | door | locked_door | unlocked_door | secret | window | invisible | ethereal
    id: int = field(default=0, compare=False, kw_only=True)
    passage: dict = field(default_factory=dict, compare=False, kw_only=True)
    runtime: dict = field(default_factory=dict, compare=False, kw_only=True)
    designed_kind: str = field(default="", compare=False, kw_only=True)
    blocks: bool = True    # whether it separates areas


@dataclass(slots=True, frozen=True)
class Calibration:
    """Transforms source (scene) coordinates into map image pixels:
    image = (source - offset) * scale
    """
    offset_x: float = 0.0
    offset_y: float = 0.0
    scale_x: float = 1.0
    scale_y: float = 1.0

    def apply(self, x: float, y: float) -> tuple[float, float]:
        return (x - self.offset_x) * self.scale_x, (y - self.offset_y) * self.scale_y


@dataclass(slots=True, frozen=True)
class FogOp:
    op: str                 # reveal | hide | reveal_all | hide_all | split | merge | scribe | erase | paint
    x: float | None = None  # image coordinates
    y: float | None = None
    party: int | None = None   # I18: the party it belongs to; None: everyone
    source: int | None = None  # split: the party it copies (None: the group); merge: the party it absorbs;
                               # scribe: the party the scribe was with before (None: none)
    scribe: int | None = None  # scribe (I18 step 3): the player (user id) who now keeps notes with ``party``
    stroke: str | None = None  # erase/paint (I22): the stroke as JSON (services.freehand)


class FogOps(list):
    """A map's ordered fog operations with how to replay them.

    ``labyrinth``: N in labyrinth mode (I16), else None. ``party_sizes``: per-party
    N overriding the map's (I18). ``view``: whose fog to show: None for everyone
    together (the DM), or a party (what that party's players see). ``scribes``: the
    current scribes per party (step 3), or None when the campaign is not split; a
    party's dimmed areas are then what its scribes know. A plain list replays as one
    group, as before parties existed.
    """

    def __init__(self, ops=(), labyrinth=None, party_sizes=None, view=None, scribes=None, freehand=()):
        super().__init__(ops)
        self.freehand = tuple(freehand)   # I22: a point in each free-hand area
        self.labyrinth = labyrinth
        self.party_sizes = dict(party_sizes or {})
        self.view = view
        self.scribes = None if scribes is None else {p: tuple(sorted(u)) for p, u in scribes.items()}

    def with_view(self, view):
        """The same history replayed for another view."""
        return FogOps(self, self.labyrinth, self.party_sizes, view, self.scribes, self.freehand)

    def with_labyrinth(self, size):
        """The same history and view with another labyrinth window (None: a plain replay)."""
        return FogOps(self, size, self.party_sizes, self.view, self.scribes, self.freehand)

    def view_key(self) -> str:
        """Part of every fog cache key: two views of the same history differ."""
        if self.view is None and not self.party_sizes:
            return ""
        sizes = ",".join(f"{p}:{n}" for p, n in sorted(self.party_sizes.items()))
        scribes = "none" if self.scribes is None else ",".join(map(str, self.scribes.get(self.view, ())))
        return f"v{self.view}-{sizes}-s{scribes}"


@dataclass(slots=True)
class WallSet:
    """One importable set of walls (usually one Foundry scene)."""
    name: str
    segments: list[WallSegment] = field(default_factory=list)
    source_format: str = ""
    scene_width: float | None = None
    scene_height: float | None = None
    # Suggested calibration, before scaling to the actual image size
    origin_x: float = 0.0
    origin_y: float = 0.0
    image_data: str = ""
    image_reference: str = ""
    image_is_thumbnail: bool = False

    def suggested_calibration(self, image_w: int, image_h: int) -> Calibration:
        sx = image_w / self.scene_width if self.scene_width else 1.0
        sy = image_h / self.scene_height if self.scene_height else 1.0
        return Calibration(self.origin_x, self.origin_y, sx, sy)
