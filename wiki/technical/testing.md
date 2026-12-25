# Testing

## Test suites

| Suite | Location | What it covers | Needs |
|---|---|---|---|
| Python / HTTP | `python/tests/` (top level) | Services, repositories, migrations, templates and every HTTP route through FastAPI's test client | Python 3.14, `requirements-dev.txt` |
| JavaScript | `python/tests/test_*.js` | Front-end modules run in Node's `vm` with stubbed DOM | Node.js (CI uses 24); no npm packages |
| Browser (mocked HTTP) | `python/tests/browser/` | Real pages in Chromium with mocked API responses | Playwright and Chromium |
| Live | `python/tests/live_e2e/` | A DM and players in separate Chromium contexts against real Uvicorn listeners | Playwright, Chromium; opt-in with `LG_RUN_LIVE_E2E=1` |
| Recovery | `python/tests/recovery/` | Restarts, interrupted schema upgrades and the built container image | Real processes; container tests opt-in with `LG_RUN_CONTAINER_TESTS=1` and Docker or Podman |
| End-to-end | `e2e/` | Full user journeys in Chromium and Firefox against `python/main.py serve` | Playwright, both browsers |

## Running tests locally

Create a test environment once:

```bash
python3.14 -m venv .venv-test
.venv-test/bin/pip install -r requirements-dev.txt
.venv-test/bin/pip install playwright && .venv-test/bin/playwright install chromium   # browser suites
```

Single suites:

```bash
cd python && ../.venv-test/bin/python -m pytest -q            # Python / HTTP (and others found)
PYTHONPATH=python python -m pytest -q python/tests --ignore=python/tests/browser \
  --ignore=python/tests/live_e2e --ignore=python/tests/recovery     # Python / HTTP only
python tools/run_javascript_tests.py                               # all JavaScript tests
node python/tests/test_viewer_area_zoom.js                          # one JavaScript test
python -u python/tests/check_browser_environment.py                # browser preflight
python -m pytest -q python/tests/browser                           # mocked browser tests
LG_RUN_LIVE_E2E=1 python -m pytest -q python/tests/live_e2e        # live suite
LG_RUN_CONTAINER_TESTS=1 python -m pytest -q python/tests/recovery # recovery with container
```

The container tests build and pull images without any stored registry login
(an empty `DOCKER_CONFIG` for Docker, an empty `REGISTRY_AUTH_FILE` for
Podman), so the public base image is fetched anonymously and a machine's own
registry credentials cannot block the build.

Runner scripts in the repository root:

| Script | Runs |
|---|---|
| `runtests.sh` | Python / HTTP, JavaScript and browser suites (live with `LG_RUN_LIVE_E2E=1`), logs in `test-results/` and a packaged copy per commit |
| `runlive.sh` | The live suite only |
| `runlocaltests.sh [--suite all\|python\|javascript\|browser\|live\|recovery] [--no-publish]` | The committed `HEAD` in a clean scratch workspace; results in `local-tests-<commit>/run-<timestamp>/`, by default committed and pushed |

`runtests.sh` and `runlive.sh` activate `.venv-test` when no virtual
environment is active. A skipped browser preflight counts as a failure, not a
pass.

## End-to-end suite

```bash
tools/run_e2e.sh                 # run, store, commit and push the results ([skip ci])
tools/run_e2e.sh --no-push       # run and store only
tools/run_e2e.sh -k wall         # extra arguments go to pytest
E2E_HEADED=1 tools/run_e2e.sh --no-push
```

The script creates `.venv-e2e`, installs `e2e/requirements.txt` and the
browsers, checks that Chromium and Firefox start (on dnf-based systems it lists
missing libraries), then runs every journey in both browsers. Each run starts
servers with a throwaway configuration and data directory on free loopback
ports: one with lossless PNG output and no feathering for exact pixel checks,
plus one per image format.

The journeys cover sign-in rules and forced password changes; importing maps
with Foundry walls; reveal, hide and undo reaching the player; wall endpoint
dragging; account changes, deactivation and revocation; cross-map travel;
server restart; backup, inspect and restore; room notes privacy; admin scope;
WebP, JPEG and PNG player images; locked and plain doors; map switching with
Restore and Reset; checkpoints; two players; DM-controlled zoom; wall editor
round trips through UVTT; Markdown note import; campaign copies; the
synchronization panel; login lockout; the readiness check; search; free-hand fog
areas with the eraser (including live Ctrl strokes); a free-hand wall splitting
a room; and secret
passage approval.

Results go to `e2e-results/<UTC timestamp>/`: `summary.md`, `junit.xml`,
`report.html`, `pytest.log` and the server logs; failed tests add screenshots,
a Playwright trace, browser console output and the server log lines of that
test under `failures/<test>/`. Only the latest result set is kept in the
repository. Variables: `E2E_PYTHON` (default `python3.14`), `E2E_VENV`,
`E2E_BRANCH` (default `features/claude`), `E2E_REMOTE` (default `origin`),
`E2E_HEADED`.

## Continuous integration

`.github/workflows/integration-tests.yml` runs on pushes to `features/claude`,
on pull requests and on demand. Five independent jobs run on Ubuntu 24.04 with
a 30-minute limit each:

| Job | Runs |
|---|---|
| Python / HTTP | `python/tests` without browser, live and recovery |
| JavaScript regressions | every `python/tests/test_*.js` via `tools/run_javascript_tests.py` |
| Browser / mocked HTTP | `python/tests/browser` |
| Live Uvicorn | `python/tests/live_e2e` |
| Recovery | `python/tests/recovery` including the container build |

The browser and live jobs run inside the `mcr.microsoft.com/playwright`
container image, which already contains the browsers and their system
libraries; keep the image tag and the `playwright` package on the same minor
version. Any skipped test fails the job's JUnit audit.

After a run on `features/claude`, `.github/workflows/publish-ci-results.yml`
collects the run metadata, logs and artifacts with `tools/publish_ci_results.sh`
and commits them as `ci-results-<run>-attempt-<n>/` with `[skip ci]`, replacing
older result folders. This workflow and the collector run from `main`.
`tools/chunk_ci_evidence.py` splits a published folder into smaller reading
copies when needed.

## Releasing

`tools/merge.sh` releases what is on `features/claude`. The same script is used
in Scrying Glass: it recognises the project by its version file
(`python/looking_glass/__init__.py` here) and names it in the tag messages. Run it from a clean
checkout of `features/claude`; it shows the version and asks before doing
anything (`-y` skips the question). In order, it:

1. runs `tools/cleanup.sh`, which removes the stored test results
   (`ci-results-*`, `local-tests-*`, `e2e-results/*`), commits and pushes;
2. merges `features/claude` into `features/development` with the message
   "Merge branch 'features/claude' [skip ci]" and pushes it;
3. merges `features/development` into `main` with the message
   "Merge branch 'features/development' [skip ci]" and pushes it;
4. tags that merge commit on `main` with the version in
   `python/looking_glass/__init__.py` (an annotated tag `X.Y.Z`, "Looking Glass
   X.Y.Z") and pushes the tag. When that version is already tagged and only
   documentation, tests or test results changed since the tag (`*.md`, `docs`,
   `wiki`, `python/tests`, `e2e`, stored results), the release goes ahead
   without a new tag; any other change since the tag is refused, before step 1,
   until the version is bumped;
5. moves the `latest` tag to `main` and pushes it;
6. switches back to `features/claude`.

The merges always make a merge commit (`--no-ff`), and each branch is first
brought up to date with the remote (fast-forward only); a branch missing from
the clone is created from the remote. Tags are fetched with `--force`, as
`latest` moves on every release. The script refuses uncommitted changes,
another branch, and code changed since an existing tag of the same version. It stops
at the first step that fails, such as a merge conflict, and says which step;
everything before that step (a merge, for instance) is already pushed. Resolve
the conflict, commit, and finish the remaining steps by hand.

## Writing tests

- Web tests use the fixtures in `python/tests/test_web.py` (`env`, `login`,
  `csrf_of`): an isolated data directory, both applications and signed-in
  clients.
- Services take plain data, so most logic can be tested without HTTP.
- JavaScript modules are loaded into a `vm` context with small DOM stubs; see
  the existing `test_*.js` files for the pattern.
- Mocked browser tests use the shared session-scoped Playwright fixture in
  `python/tests/browser/conftest.py`.
- End-to-end journeys use the `Admin`, `Player` and `Table` helpers in
  `e2e/support.py`.
