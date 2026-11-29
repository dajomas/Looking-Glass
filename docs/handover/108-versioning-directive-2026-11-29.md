# Versioning directive (2026-11-29)

## Decision

On 2026-11-29 the user set the current version to **2.0.0** and directed that,
from now on, **the version number is updated with every code update**.
Documentation-only updates do not change the version. This applies to Claude
sessions on `features/claude` and supersedes nothing else in the handover.

## Rules

- The version lives in `python/looking_glass/__init__.py` (`__version__`). It
  is shown in the admin header after the title and before the DM badge, and is
  returned by `/healthz` on both portals.
- Semantic versioning, `MAJOR.MINOR.PATCH`:
  - **MAJOR** for changes that can break an existing installation, saved data,
    configuration, integration or workflow (for example config that used to be
    accepted is rejected, or an API/backup format changes incompatibly).
  - **MINOR** for new user-visible features that are backward compatible.
  - **PATCH** for everything else that changes code: bug fixes, refactors,
    test, CI, tooling and build changes, dependency updates, style tweaks.
- "Code update" means a commit that changes any file other than documentation.
  Documentation-only means only Markdown documentation (`docs/`, `README.md`,
  `HANDOVER.md`, `TODO.md`, `e2e/README.md`) changes. Automatically generated
  evidence commits (`ci-results-*` by the CI publisher, `e2e-results/` by
  `tools/run_e2e.sh`) are not code updates and are not versioned.
- Bump the version in the same commit as the code change (or the last commit of
  a series pushed together), and in that commit move the change notes from
  "Unreleased" in `docs/release-notes.md` to a new `## X.Y.Z — YYYY-MM-DD`
  section. "Unreleased" may hold notes for documentation changes in between.
- One bump per pushed change, not per intermediate local commit. When a change
  has a follow-up fix before the user accepts it, the fix bumps PATCH again.
- `python/tests/test_app_version.py` checks that the version is semantic and
  that the release notes have a section for it; update its expected value with
  each bump.
- Tags: release tags (`vX.Y.Z`) are for the user to create on `main` after a
  merge; Claude does not tag.

## 2.0.0

Chosen after reviewing all changes since 1.0.0: breaking configuration and
login-origin changes (bugs 21 and 24, the `LG_CONFIG` and fog-colour
validation), 31 bug fixes and features I1–I4. The 2.0.0 commit also added the
version to the admin header.

## CI evidence

Run 46311378826 tested `be6a5a1` (the 2.0.0 commit) and succeeded with no
failures or skips: Python/HTTP 2,012 (includes the 5 `test_app_version.py`
tests), browser 186, JavaScript 37, live 18, recovery 6.

The user checked the admin header on 2026-11-29 and confirmed it ("Yes this
looks good").
