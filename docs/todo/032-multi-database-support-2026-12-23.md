# I25: Support for MySQL/MariaDB and PostgreSQL (2026-12-23)

## Request

GitHub issue [#1](https://github.com/dajomas/Looking-Glass/issues/1), "Request:
Multi database support": add support for other mainstream databases such as
MySQL/MariaDB and PostgreSQL. The user shelved it on 2026-12-23 and closed the
issue as not planned for now.

## How deep SQLite goes (3.13.1)

- 17 modules use `sqlite3` directly, with about 414 hand-written `execute`
  calls and no database layer in between.
- 53 `BEGIN IMMEDIATE` (SQLite's early write lock), 26 triggers, 15 `PRAGMA`
  settings and 19 `INSERT OR …` / `ON CONFLICT` statements in SQLite syntax.
- All 27 migration steps in `db.py` are SQLite syntax; several rebuild a table by
  copying it, a SQLite workaround the others do not need.
- Backups, checkpoints and the test suite assume one SQLite file.

## Options

1. **A database layer** (for example SQLAlchemy Core): hand-written queries stay,
   the library handles the dialects; the migrations are rewritten once per
   database family. Clean, but touches nearly every module, and every test must
   run against all three databases in CI.
2. **SQLite stays the default, with an optional PostgreSQL backend** behind a
   thin adapter: smaller, but two code paths to keep.

## Questions before any design

- What is the need: hosting several groups on one server, using an existing
  database server, or something else?
- Which database first, if only one?
- Must backups stay portable between database types?

## Status

Shelved 2026-12-23 (not planned for now).
