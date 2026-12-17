# Bugs 33 and 34: Scrying Glass config traceback, Python version mismatch (2026-12-15)

Version 2.3.1 (PATCH).

## Bug 33: traceback for Scrying Glass configuration errors

Reported 2026-12-15 by the user with this configuration:

```yaml
scrying_glass:
  enabled: true
  connection_origins:
    - "http://localhost:3000"
```

Start-up ended with a traceback ending in
`LookupError: Scrying Glass base_url must be an HTTP(S) origin …`.

- Cause 1: `config.load_settings` called `scrying_glass.options()` without
  converting its `LookupError` into `ConfigError`, so `cli.main` did not catch
  it. This existed before I14; the wiki already claimed such errors were
  reported without a traceback.
- Cause 2: `enabled` only switches on the server-wide account (`base_url`,
  `username`, password). With per-campaign tokens only it must be `false`; the
  message did not say so.

Fix: both `options()` and `connection_settings()` errors become
`ConfigError("Configuration file <path>: scrying_glass: …")`. An empty
`base_url` with `enabled: true` explains `enabled` and points to
`enabled: false`. The wiki configuration page shows a tokens-only example.

## Bug 34: launcher accepts Python 3.12, main.py requires 3.14

Found while checking the wiki for bug 33: `run.sh` (candidates
3.14/3.13/3.12), `run.ps1`/`run.bat` (`py -3`) and `python/launcher.py` accepted
3.12, but `python/main.py` exits with "requires Python 3.14 or newer". With
3.12 or 3.13 the launcher would build `.venv` and then fail. All now require
3.14 (`py -3.14` on Windows). README and wiki say 3.14.

2.3.2: the launcher's virtual-environment check (`sys.version_info >= (3,12)`)
was missed and now also requires 3.14.

## Follow-up 2.3.2: diagnosing a missing key

The user exported `LG_SECRET_KEY` but the campaign page still reported no key:
the running server did not have the variable (it reads its environment once,
at start). Start-up now logs `Scrying Glass campaign connections: available for …`
or a WARNING with the reason, and the campaign page message says the variable
must be in the running server's environment and the server restarted. Test:
`test_startup_log_reports_availability_without_the_key`.

## Tests

- `python/tests/test_scrying_glass_config_errors.py`: four configuration errors
  as `ConfigError` with path, section and hint; tokens-only configuration with
  `enabled: false` loads; the CLI prints `Configuration error:` without a
  traceback and writes nothing (subprocess, Python 3.14).

## Status

Open until accepted by the user.

## Acceptance (2026-12-15)

The user verified both live:

- Bug 33: `enabled: true` without `base_url` stops with the one-line
  configuration error advising `enabled: false`, no traceback.
- Bug 34: `LG_PYTHON` set to Python 3.12 makes `run.sh` refuse with "Looking
  Glass requires Python 3.14 or newer".
- 2.3.2 start-up log: "Scrying Glass campaign connections: available for
  http://localhost:3000".

Bugs 33 and 34 closed.
