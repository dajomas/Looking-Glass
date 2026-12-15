# Bug 32: Uvicorn INFO messages are labelled "uvicorn.error" (2026-12-04)

Reported 2026-12-04: on start-up and shutdown, and for every WebSocket
connection, the console shows lines such as
`INFO    uvicorn.error: Started server process [640]`, which read like errors.

## Cause

Uvicorn logs all its general messages (start-up, shutdown, "connection open")
on a logger named `uvicorn.error`, whatever their level. The CLI's log format
prints the logger name (`%(name)s`), so INFO messages carried "error" in the
name. They were never errors; the level column was INFO.

## Fix (version 2.0.1)

- `access_logging.LogFormatter` shows the logger `uvicorn.error` as `uvicorn`.
  The record itself is not changed, so other handlers and filters still see the
  real logger name. Levels are unchanged: real Uvicorn errors still show as
  `ERROR   uvicorn: …`. Other loggers (`looking_glass`, `uvicorn.access`) keep
  their names.
- `access_logging.configure_console_logging()` installs the root handler with
  that formatter; `cli.main` uses it instead of `logging.basicConfig(format=…)`.

Not changed: each of the uvicorn servers still logs its own start-up and
shutdown lines, so those lines appear once per portal.

## Tests

`python/tests/test_console_log_names.py`: the formatter output for
`uvicorn.error` at INFO and ERROR, other logger names unchanged, the record not
modified, and a subprocess check of the CLI console configuration.

## Status

Accepted and closed by the user on 2026-12-15.
