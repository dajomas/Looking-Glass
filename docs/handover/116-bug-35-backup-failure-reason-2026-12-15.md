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

## Status

Reason reporting done. Bug 35 stays open until the user's 2.2.1 backup has been
inspected again and the reported reason is resolved.
