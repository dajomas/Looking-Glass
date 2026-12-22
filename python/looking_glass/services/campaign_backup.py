"""Campaign-only ZIP backups; archive SQL and filesystem paths are never trusted."""
import hashlib
import hmac
import secrets
import time
import os
import sqlite3
import tempfile
from pathlib import Path

import base64
import io
import json
import uuid
import zipfile
from . import images, parties, scrying_glass_connection
from .backup_room_notes import normalize_backup, validate_room_note_rows
from ..db import MIGRATIONS

MAP_TABLES = ("walls", "fog_ops", "map_fog_snapshots", "map_wall_type_settings", "room_notes", "imported_room_notes", "room_note_archives", "map_transitions", "double_reveal_maps", "double_reveal_rooms", "double_reveal_history", "map_freehand_areas")
WALL_TABLES = ("door_runtime_states", "passage_runtime_states")
TABLES = ("maps", "wall_sources") + MAP_TABLES + WALL_TABLES


# Unused maps columns kept on databases created before migration 7; fresh databases never
# had them. Backups leave them out, so they move between old and fresh databases (bug 35).
LEGACY_MAP_COLUMNS = {"disabled_wall_types": "[]", "viewer_center_enabled": 1, "viewer_fit_enabled": 1}


def _legacy_wall_types(value):
    """A legacy disabled_wall_types value, validated; None when it disables nothing."""
    from .wall_type_settings import WALL_TYPES
    if value in (None, "", "[]"):
        return None
    try:
        kinds = json.loads(value) if isinstance(value, str) else None
    except ValueError:
        kinds = None
    if not isinstance(kinds, list) or any(k not in WALL_TYPES for k in kinds):
        raise ValueError("Invalid legacy wall-type setting in table maps")
    return json.dumps(sorted(set(kinds))) if kinds else None


def _move_legacy_wall_types(tables):
    """Carry a legacy-only wall-type setting into map_wall_type_settings (it still applies, see
    wall_type_settings.disabled_for_map); return {map id: disabled_types}."""
    settings = tables.get("map_wall_type_settings")
    if not isinstance(settings, list):
        return {}
    known = {r.get("map_id"): r.get("disabled_types") for r in settings if isinstance(r, dict)}
    for row in tables.get("maps", []):
        if isinstance(row, dict) and "disabled_wall_types" in row and row.get("id") not in known:
            value = _legacy_wall_types(row["disabled_wall_types"])
            if value is not None:
                settings.append({"map_id": row["id"], "disabled_types": value})
                known[row["id"]] = value
    return known


def align_legacy_map_columns(conn, tables):
    """Fit backup map rows to this database's legacy columns before the exact column check."""
    columns = {r[1] for r in conn.execute("PRAGMA table_info(maps)")}
    settings = _move_legacy_wall_types(tables)
    for row in tables.get("maps", []):
        if not isinstance(row, dict):
            continue
        for name, default in LEGACY_MAP_COLUMNS.items():
            if name in row and name not in columns:
                del row[name]
            elif name in columns and name not in row:
                row[name] = (settings.get(row.get("id")) or default) if name == "disabled_wall_types" else default


def campaign_payload(conn, campaign_id):
    """Serialize campaign rows without writes; caller owns the read transaction."""
    campaign = dict(conn.execute("SELECT * FROM campaigns WHERE id=?", (campaign_id,)).fetchone())
    data = {"format": "looking-glass-campaign", "version": 1, "schema": len(MIGRATIONS),
            "campaign": {**{k: campaign[k] for k in ("name", "description", "active_map_id")},
                         "background": bool(campaign["background_file"]),
                         # Where the campaign was linked, never the token (I14).
                         "scrying_glass_link": scrying_glass_connection.hint_of(conn, campaign_id),
                         # I18: party definitions; fog steps carry their party in fog_ops.
                         "parties": parties.export(conn, campaign_id)}, "tables": {}}
    for table in TABLES:
        if table in ("maps", "wall_sources"):
            where = "campaign_id=?"
        elif table in WALL_TABLES:
            where = "wall_id IN (SELECT id FROM walls WHERE map_id IN (SELECT id FROM maps WHERE campaign_id=?))"
        else:
            where = "map_id IN (SELECT id FROM maps WHERE campaign_id=?)"
        rows = [dict(r) for r in conn.execute(f"SELECT * FROM {table} WHERE {where} ORDER BY rowid", (campaign_id,))]
        for row in rows:
            if table == "wall_sources":
                row["raw"] = base64.b64encode(row["raw"]).decode("ascii")
            if "created_by" in row:
                row["created_by"] = None
        data["tables"][table] = rows
    # Scribe steps name players (I18 step 3); players are not part of a backup.
    data["tables"]["fog_ops"] = [r for r in data["tables"]["fog_ops"] if r["op"] != "scribe"]
    for row in data["tables"]["map_fog_snapshots"]:
        try:
            ops = json.loads(row["operations"])
        except (TypeError, ValueError):
            continue
        if isinstance(ops, list):
            row["operations"] = json.dumps([op for op in ops if not (isinstance(op, dict) and op.get("op") == "scribe")])
    _move_legacy_wall_types(data["tables"])
    for row in data["tables"]["maps"]:
        for name in LEGACY_MAP_COLUMNS:
            row.pop(name, None)
    return data


def export_campaign(conn, campaign_id, maps_dir):
    if not conn.in_transaction:
        conn.execute("BEGIN")
    data = campaign_payload(conn, campaign_id)
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
        for row in data["tables"]["maps"]:
            path = (maps_dir / row["image_file"]).resolve()
            if maps_dir.resolve() not in path.parents:
                raise ValueError("Invalid stored image path")
            archive.write(path, f'images/{row["id"]}.png')
        for row in data["tables"]["double_reveal_maps"]:
            path = (maps_dir / row["image_file"]).resolve()
            if maps_dir.resolve() not in path.parents:
                raise ValueError("Invalid alternate image path")
            archive.write(path, f'alternate/{row["map_id"]}.png')
        if data["campaign"]["background"]:
            background = conn.execute("SELECT background_file FROM campaigns WHERE id=?", (campaign_id,)).fetchone()[0]
            path = (maps_dir / background).resolve()
            if maps_dir.resolve() not in path.parents:
                raise ValueError("Invalid background image path")
            archive.write(path, "background.png")
        archive.writestr("campaign.json", json.dumps(data, allow_nan=False))
    return out.getvalue()


def restore_campaign(conn, campaign_id, maps_dir, raw, limit, created_files):
    """Caller owns the transaction and removes created_files after rollback."""
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        entries = archive.infolist()
        if len(entries) > 10001 or len({e.filename for e in entries}) != len(entries):
            raise ValueError("Invalid archive entries")
        if sum(e.file_size for e in entries) > limit:
            raise ValueError("Expanded backup exceeds the upload limit")
        if len(raw) > limit:
            raise ValueError("Compressed backup exceeds the upload limit")
        data = normalize_backup(json.loads(archive.read("campaign.json")))
        tables = data["tables"]
        if set(tables) != set(TABLES):
            raise ValueError("Incomplete backup")
        align_legacy_map_columns(conn, tables)
        for table, rows in tables.items():
            if not isinstance(rows, list) or len(rows) > 1000000:
                raise ValueError("Invalid backup rows")
            columns = {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}
            for row in rows:
                if not isinstance(row, dict):
                    raise ValueError(f"Invalid backup row in table {table}")
                if set(row) != columns:
                    raise ValueError(_column_mismatch(table, set(row), columns))
        validate_room_note_rows(tables)
        for table, rows in tables.items():
            ids = [r["id"] for r in rows if "id" in r]
            if len(ids) != len(set(ids)):
                raise ValueError("Duplicate identity")
        map_ids = {r["id"] for r in tables["maps"]}
        expected = {"campaign.json"} | {f"images/{mid}.png" for mid in map_ids}
        expected |= {f"alternate/{r['map_id']}.png" for r in tables["double_reveal_maps"]}
        if data["campaign"]["background"]:
            expected.add("background.png")
        if {e.filename for e in entries} != expected:
            raise ValueError("Missing or unexpected archive entries")
        wall_ids = {r["id"] for r in tables["walls"]}
        transition_ids = {r["id"] for r in tables["map_transitions"]}
        for table, rows in tables.items():
            for row in rows:
                if table in MAP_TABLES and row["map_id"] not in map_ids:
                    raise ValueError("Invalid map reference")
                if table in WALL_TABLES and row["wall_id"] not in wall_ids:
                    raise ValueError("Invalid wall reference")
        image_maps = {r["map_id"] for r in tables["double_reveal_maps"]}
        for row in tables["double_reveal_rooms"]:
            if row["map_id"] not in image_maps:
                raise ValueError("Double reveal room has no alternate image")
            if row["destination_map_id"] is not None and (row["destination_map_id"] not in map_ids or row["destination_map_id"] == row["map_id"]):
                raise ValueError("Invalid double reveal destination")
        for row in tables["map_freehand_areas"]:   # I22
            if any(type(row[k]) not in (int, float) or not -1e7 <= row[k] <= 1e7 for k in ("x", "y")):
                raise ValueError("Invalid free-hand area")
        active = data["campaign"]["active_map_id"]
        if active is not None and active not in map_ids:
            raise ValueError("Invalid active map")
        party_state = parties.validate_backup(data["campaign"]["parties"], tables["fog_ops"])  # I18
        conn.execute("UPDATE campaigns SET active_map_id=NULL WHERE id=?", (campaign_id,))
        conn.execute("DELETE FROM map_transition_travel WHERE campaign_id=?", (campaign_id,))
        conn.execute("DELETE FROM maps WHERE campaign_id=?", (campaign_id,))
        conn.execute("DELETE FROM wall_sources WHERE campaign_id=?", (campaign_id,))
        mapping = {}; wall_mapping = {}; transition_mapping = {tid: uuid.uuid4().hex for tid in transition_ids}
        links = []
        for table in TABLES:
            seen = set()
            for original in tables[table]:
                row = dict(original)
                old_id = row.get("id")
                if old_id is not None:
                    if old_id in seen:
                        raise ValueError("Duplicate identity")
                    seen.add(old_id)
                    del row["id"]
                if "campaign_id" in row:
                    row["campaign_id"] = campaign_id
                if "map_id" in row:
                    row["map_id"] = mapping[row["map_id"]]
                if "wall_id" in row:
                    row["wall_id"] = wall_mapping[row["wall_id"]]
                if table == "maps":
                    stored = images.store_map_image(archive.read(f"images/{old_id}.png"), maps_dir, campaign_id)
                    created_files.append(stored.relative_path)
                    if (stored.width, stored.height) != (row["width"], row["height"]):
                        raise ValueError("Map image dimensions do not match")
                    row["image_file"] = stored.relative_path
                    row["cache_token"] = uuid.uuid4().hex
                if table == "double_reveal_maps":
                    stored = images.store_map_image(archive.read(f"alternate/{original['map_id']}.png"), maps_dir, campaign_id)
                    created_files.append(stored.relative_path)
                    dimensions = conn.execute("SELECT width,height FROM maps WHERE id=?", (row["map_id"],)).fetchone()
                    if (stored.width, stored.height) != tuple(dimensions):
                        raise ValueError("Alternate image dimensions do not match")
                    row["image_file"] = stored.relative_path
                if table == "double_reveal_rooms":
                    row["destination_map_id"] = mapping.get(row["destination_map_id"])
                if table == "wall_sources":
                    row["raw"] = base64.b64decode(row["raw"], validate=True)
                if "created_by" in row:
                    row["created_by"] = None
                if table == "map_transitions":
                    row["id"] = transition_mapping[old_id]
                    destination = row["destination_id"]
                    if destination is not None and destination not in transition_ids:
                        raise ValueError("Invalid transition destination")
                    links.append((row["id"], destination))
                    row["destination_id"] = None
                keys = list(row)
                result = conn.execute(f'INSERT INTO {table} ({",".join(keys)}) VALUES ({",".join("?" for _ in keys)})', [row[k] for k in keys])
                if table == "maps":
                    mapping[old_id] = result.lastrowid
                elif table == "walls":
                    wall_mapping[old_id] = result.lastrowid
        for tid, destination in links:
            conn.execute("UPDATE map_transitions SET destination_id=? WHERE id=?", (transition_mapping.get(destination), tid))
        campaign = data["campaign"]
        if not isinstance(campaign["name"], str) or not 1 <= len(campaign["name"]) <= 120 or not isinstance(campaign["description"], str) or len(campaign["description"]) > 2000:
            raise ValueError("Invalid campaign details")
        conn.execute("UPDATE campaigns SET name=?,description=?,active_map_id=? WHERE id=?", (campaign["name"], campaign["description"], mapping.get(active), campaign_id))
        # A connected target keeps its own connection and token; others get the hint (I14).
        scrying_glass_connection.set_hint(conn, campaign_id, campaign["scrying_glass_link"])
        parties.replace(conn, campaign_id, party_state, mapping.get)
        # The caller retires the previous background file; this only replaces the reference.
        if campaign["background"]:
            stored = images.store_map_image(archive.read("background.png"), maps_dir, campaign_id)
            created_files.append(stored.relative_path)
            conn.execute("UPDATE campaigns SET background_file=?,background_width=?,background_height=?,"
                         "background_version=background_version+1 WHERE id=?",
                         (stored.relative_path, stored.width, stored.height, campaign_id))
        else:
            conn.execute("UPDATE campaigns SET background_file=NULL,background_width=NULL,background_height=NULL,"
                         "background_version=background_version+1 WHERE id=?", (campaign_id,))


# A restart deliberately invalidates outstanding previews.
_PREVIEW_KEY = secrets.token_bytes(32)
PREVIEW_TTL = 900


def target_digest(conn, campaign_id):
    payload = campaign_payload(conn, campaign_id)
    payload["target"] = dict(conn.execute("SELECT * FROM campaigns WHERE id=?", (campaign_id,)).fetchone())
    return hashlib.sha256(json.dumps(payload, sort_keys=True, allow_nan=False).encode()).hexdigest()


def preview_token(conn, campaign_id, user_id, raw):
    body = json.dumps([campaign_id, user_id, hashlib.sha256(raw).hexdigest(),
                       target_digest(conn, campaign_id), int(time.time())], separators=(",", ":"))
    return body + "." + hmac.new(_PREVIEW_KEY, body.encode(), hashlib.sha256).hexdigest()


def verify_preview(conn, campaign_id, user_id, raw, token):
    try:
        body, signature = token.rsplit(".", 1)
        expected = hmac.new(_PREVIEW_KEY, body.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, expected):
            raise ValueError("Invalid preview")
        cid, uid, digest, target, issued = json.loads(body)
        if (cid != campaign_id or uid != user_id or digest != hashlib.sha256(raw).hexdigest()
                or target != target_digest(conn, campaign_id) or not 0 <= time.time() - issued <= PREVIEW_TTL):
            raise ValueError("Preview expired or campaign/archive changed; inspect again")
    except (TypeError, KeyError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid preview") from exc


def _column_mismatch(table, backup, database):
    """Name the table and up to five differing columns each way (names only, bounded)."""
    def names(cols):
        cols = sorted(str(c)[:40] for c in cols)
        return ", ".join(cols[:5]) + (f" and {len(cols) - 5} more" if len(cols) > 5 else "")
    parts = []
    if backup - database:
        parts.append(f"only in the backup: {names(backup - database)}")
    if database - backup:
        parts.append(f"only in this server's database: {names(database - backup)}")
    return f"Backup columns do not match this version in table {table} ({'; '.join(parts)})"


def failure_reason(exc):
    """One-line, bounded (300 characters) reason for a failed inspection or restore, safe to show to the DM.

    Messages of our own checks and of SQLite constraints are shown; file-system errors
    only by type, so no server paths leak.
    """
    import sqlite3
    if isinstance(exc, zipfile.BadZipFile):
        text = "the file is not a valid ZIP archive"
    elif isinstance(exc, json.JSONDecodeError):
        text = "campaign.json is not valid JSON"
    elif isinstance(exc, KeyError):
        text = f"missing entry or field {exc.args[0]!r}" if exc.args else "missing entry or field"
    elif isinstance(exc, OSError):
        text = f"file error ({type(exc).__name__})"
    elif isinstance(exc, sqlite3.DatabaseError):
        text = f"database check failed: {exc}"
    else:
        text = str(exc) or type(exc).__name__
    text = " ".join(text.split())
    return text[:300] + ("…" if len(text) > 300 else "")


def inspect_campaign(conn, campaign_id, raw, limit):
    """Trial-import into a private snapshot; never change application rows/files."""
    with tempfile.TemporaryDirectory(prefix="lg-backup-inspect-") as work:
        # File-backed snapshot preserves serialized WAL-mode databases correctly.
        snapshot = Path(work) / "inspection.sqlite3"
        snapshot.write_bytes(conn.serialize())
        clone = sqlite3.connect(snapshot)
        try:
            clone.row_factory = sqlite3.Row
            clone.execute("PRAGMA foreign_keys=ON")
            clone.execute("BEGIN IMMEDIATE")
            restore_campaign(clone, campaign_id, Path(work) / "maps", raw, limit, [])
            if clone.execute("PRAGMA foreign_key_check").fetchone():
                raise ValueError("Invalid backup references")
        finally:
            clone.close()
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        data = normalize_backup(json.loads(archive.read("campaign.json")))
        return {"name": data["campaign"]["name"], "description": data["campaign"]["description"],
                "schema": data["schema"], "current_schema": len(MIGRATIONS),
                "maps": [{"name": m["name"], "width": m["width"], "height": m["height"]}
                         for m in data["tables"]["maps"]],
                "counts": {table: len(rows) for table, rows in data["tables"].items()},
                "compressed_bytes": len(raw), "expanded_bytes": sum(e.file_size for e in archive.infolist())}


def save_recovery(conn, campaign_id, maps_dir, recovery_dir, limit):
    """Save and validate a durable portable ZIP before allowing replacement."""
    raw = export_campaign(conn, campaign_id, maps_dir)
    inspect_campaign(conn, campaign_id, raw, limit)
    recovery_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    name = f"campaign-{campaign_id}-{uuid.uuid4().hex}.zip"
    path = recovery_dir / name
    try:
        with path.open("xb") as stream:
            os.chmod(path, 0o600)
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        if os.name != "nt":
            directory = os.open(recovery_dir, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
    except BaseException:
        path.unlink(missing_ok=True)
        raise
    return name
