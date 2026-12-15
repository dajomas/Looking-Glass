"""Campaign background image shown on the player screen while no map is shown (I7).

The image is stored like map artwork (an RGB PNG under maps/<campaign>/) and
sent to players scaled to ``viewer.max_image_dim`` in the player image format.
Replaced and removed files are retired, never deleted directly.
"""
from . import image_retirement


def blank_version(campaign) -> str:
    """Display version of the blank screen; changes whenever the background changes."""
    if campaign is None or not campaign["background_file"]:
        return "blank"
    return f"blank:{int(campaign['background_version'])}"


def background_url(campaign) -> str | None:
    if campaign is None or not campaign["background_file"]:
        return None
    return f"/api/c/{campaign['id']}/background?v={blank_version(campaign)}"


def set_background(conn, campaign_id, stored) -> None:
    """Caller owns the write transaction; ``stored`` is a freshly stored image."""
    image_retirement.retire_campaign_backgrounds(conn, [campaign_id])
    conn.execute("UPDATE campaigns SET background_file=?, background_width=?, background_height=?, "
                 "background_version=background_version+1 WHERE id=?",
                 (stored.relative_path, stored.width, stored.height, campaign_id))


def clear_background(conn, campaign_id) -> bool:
    """Caller owns the write transaction; True when a background was removed."""
    row = conn.execute("SELECT background_file FROM campaigns WHERE id=?", (campaign_id,)).fetchone()
    if row is None or not row["background_file"]:
        return False
    image_retirement.retire_campaign_backgrounds(conn, [campaign_id])
    conn.execute("UPDATE campaigns SET background_file=NULL, background_width=NULL, background_height=NULL, "
                 "background_version=background_version+1 WHERE id=?", (campaign_id,))
    return True


def source_path(maps_dir, relative):
    path = (maps_dir / relative).resolve()
    if maps_dir.resolve() not in path.parents:
        raise ValueError("Invalid stored background path")
    return path
