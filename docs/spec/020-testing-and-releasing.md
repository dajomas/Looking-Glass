# SPEC-020: Testing and releasing

Six test suites cover the code from services to full user journeys in two
browsers; CI runs on every push to `features/claude`; `tools/merge.sh` releases.

## Behaviour

- **Suites:** Python / HTTP (`python/tests/`: services, repositories, migrations,
  templates and every HTTP route), JavaScript (`python/tests/test_*.js` in Node's
  `vm`), Browser (`python/tests/browser/`: real pages in Chromium with mocked
  APIs), Live (`python/tests/live_e2e/`, opt-in), Recovery
  (`python/tests/recovery/`: restarts, interrupted upgrades, the container image,
  opt-in) and End-to-end (`e2e/`: full journeys in Chromium and Firefox against
  a real server).
- **Runners:** `runtests.sh`, `runlive.sh`, `runlocaltests.sh` (the committed
  HEAD in a clean workspace, results committed and pushed by default). A skipped
  browser preflight counts as a failure.
- **End-to-end:** `tools/run_e2e.sh` creates its environment, checks both
  browsers start, runs every journey in both with throwaway servers (lossless
  PNG for exact pixel checks, one per image format), and stores `summary.md`,
  `junit.xml`, `report.html`, logs and per-failure screenshots, traces and
  console output in `e2e-results/<timestamp>/`, committed and pushed with
  `[skip ci]` unless `--no-push`.
- **CI:** `.github/workflows/integration-tests.yml` runs on pushes to
  `features/claude`, pull requests and on demand, in independent jobs on Ubuntu
  24.04; results are published back to the branch.
- **Releasing:** `tools/merge.sh` (the same script as Scrying Glass, which
  recognises the project by its version file) runs from a clean
  `features/claude`: it runs `tools/cleanup.sh`, merges into
  `features/development` and then `main` with "[skip ci]" merge messages, tags
  `main`'s merge commit with the version (no "v"), and moves `latest` to `main`.
  A version already tagged releases without a new tag when only documentation,
  tests or test results changed; other changes need a version bump first. It
  stops at the first failing step and says which.
- **Versions** follow semantic versioning in `python/looking_glass/__init__.py`;
  documentation-only and test-only changes keep the version.

## Sources

- [Testing](../../wiki/technical/testing.md)
- [docs/testing.md](../testing.md), [docs/ci-tests.md](../ci-tests.md), [e2e/README.md](../../e2e/README.md)
