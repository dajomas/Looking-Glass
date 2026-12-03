"""Which room the battle screen (port 5200) shows: set and cleared only by the DM.

The state is in memory, one entry per campaign, and starts blank. It survives
fog changes while its room stays revealed; a map switch, blank screen, session
checkpoint restore, wall change or hidden room makes it blank again.
"""
from dataclasses import dataclass
import threading

from .viewer_area import revealed_label

CLEARING_REASONS = frozenset({"active-map", "deleted", "session-checkpoint"})


@dataclass(frozen=True)
class Focus:
    map_id: int
    cache_token: str
    walls_version: int
    x: float
    y: float
    label: int


class BattleFocus:
    def __init__(self) -> None:
        self._focus: dict[int, Focus] = {}
        self._lock = threading.Lock()

    def get(self, campaign_id: int) -> Focus | None:
        with self._lock:
            return self._focus.get(campaign_id)

    def clear(self, campaign_id: int, expected: Focus | None = None) -> bool:
        """Clear, optionally only if it is still the expected focus; True when cleared."""
        with self._lock:
            current = self._focus.get(campaign_id)
            if current is None or (expected is not None and current != expected):
                return False
            del self._focus[campaign_id]
            return True

    def toggle(self, campaign_id: int, row, label: int, x: float, y: float) -> str:
        """DM double-click: zoom the battle screen to this room, or zoom out if it already shows it."""
        new = Focus(int(row["id"]), str(row["cache_token"]), int(row["walls_version"]), float(x), float(y), int(label))
        with self._lock:
            current = self._focus.get(campaign_id)
            if current is not None and (current.map_id, current.cache_token, current.walls_version, current.label) == \
                    (new.map_id, new.cache_token, new.walls_version, new.label):
                del self._focus[campaign_id]
                return "cleared"
            self._focus[campaign_id] = new
            return "zoomed"


def current_label(focus_store, engine, campaign_id, row, spec, segments, ops):
    """The focused room's label if still valid for the shown map, else clear it and return None."""
    focus = focus_store.get(campaign_id)
    if focus is None:
        return None
    if row is None or (int(row["id"]), str(row["cache_token"]), int(row["walls_version"])) != \
            (focus.map_id, focus.cache_token, focus.walls_version):
        focus_store.clear(campaign_id, focus)
        return None
    label = revealed_label(engine, spec, segments, ops, focus.x, focus.y)
    if label != focus.label:          # hidden again, or the point now lies in another area
        focus_store.clear(campaign_id, focus)
        return None
    return label
