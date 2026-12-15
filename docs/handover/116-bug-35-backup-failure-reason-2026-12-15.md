# Bug 35: failed backup inspection does not say why (2026-12-15)

## Report

The user restored a backup made with Looking Glass 2.2.1 (schema 19) into
2.3.3 and got only "Inspection failed: invalid, incompatible or oversized
backup; nothing changed".

## Investigation

Backups exported with 2.0.0 (schema 18) and 2.2.1 (schema 19), with and
without a campaign background, inspect cleanly with the current code (a git
worktree of each version, exported through its own `export_campaign`, inspected
with the current `inspect_campaign`). The schema normalisation for 15–20 is
consistent with migrations 16–20. The cause therefore lies in the content of
the user's file or the server's state, and the message hid it.

## Fix (2.3.4)

- `campaign_backup.failure_reason(exc)`: one line, at most 200 characters.
  Own check messages and SQLite constraint messages are shown; `BadZipFile`,
  JSON errors and `KeyError` get plain descriptions; `OSError` is shown only by
  type so no server path leaks.
- Inspect and restore routes show the reason and log it at WARNING with the
  traceback (`looking_glass.web.admin.campaigns`).
- Test: `tests/test_backup_failure_reason.py`.

## Follow-up (2.3.5)

With 2.3.4 the user's backup reported "Backup columns do not match this
version". The file (`campaign-3-backup.zip`, schema 19, one map, 99 walls, 28
room notes, 4 retained notes) matches a fresh 2.3.5 database in every row of
every table and inspects cleanly there. The difference is in the columns of the
user's live database. The column check now names the table and the differing
columns (`_column_mismatch`, five names each way, 300-character message bound).

## Cause and fix (2.3.6)

With 2.3.5 the user's server reported: table maps, only in this server's
database: `disabled_wall_types`, `viewer_center_enabled`, `viewer_fit_enabled`.
These are columns of databases created before migration 7 (early builds); the
migrations keep them intact on upgraded databases and fresh databases never
get them (`test_locked_doors.py` covers this; `wall_type_settings` already
treats `disabled_wall_types` as optional). The exact column check made backups
non-portable between upgraded and fresh databases in both directions.

- `campaign_backup.LEGACY_MAP_COLUMNS` with fill values (`"[]"`, 1, 1).
- Export drops them; a non-empty legacy `disabled_wall_types` without a
  `map_wall_type_settings` row becomes such a row (validated against
  `WALL_TYPES`, else ValueError), because `disabled_for_map` still applies it.
- Restore (`align_legacy_map_columns`, before the column check): drops legacy
  columns the database lacks (moving a legacy-only setting the same way) and
  fills those it has, `disabled_wall_types` from the settings row.
- Tests: `tests/test_backup_legacy_map_columns.py` (fresh → legacy, legacy →
  fresh with and without a saved setting, an older-version backup carrying the
  columns, invalid legacy value). The user's own backup
  (`campaign-3-backup.zip`) inspects cleanly against a database with the three
  legacy columns.

## Status

Fixed in 2.3.6 (CI run 49645134767 green). Accepted by the user on 2026-12-15: the
2.2.1 backup restores. Closed.
