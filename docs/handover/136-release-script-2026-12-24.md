# Release script tools/merge.sh; version tags, version 3.13.2 (2026-12-24)

## Version tags on main

On 2026-12-24 the user asked for a proposed list of version tags for `main`
(a one-time look at `main`). Only `2.0.0` existed, on the merge commit that
brought it in. Two options were proposed: A, one tag per merge into `main` (nine
releases); B, every version (55) on the commit that bumped it. The user tagged
with option B.

## tools/merge.sh

The user asked for a script that releases `features/claude`. `tools/merge.sh`
(POSIX `sh`, `set -eu`), run from `features/claude`:

1. checks: on `features/claude`, a clean working tree, `__version__` read from
   `python/looking_glass/__init__.py`, `git fetch --tags`, `git pull --ff-only`,
   and that the version is not already tagged; then asks to proceed (`-y` skips);
2. `sh tools/cleanup.sh` (removes stored test results, commits, pushes), then
   pushes `features/claude` again (a no-op when cleanup pushed);
3. `git tag -a <version>` on `features/claude`, pushed;
4. `features/development`: pull `--ff-only`, `merge --no-ff features/claude -m
   "Merge branch 'features/claude' [skip ci]"`, push;
5. `main`: pull `--ff-only`, `merge --no-ff features/development -m
   "Merge branch 'features/development' [skip ci]"`, push;
6. `git tag -f -a latest main`, `git push --force` of `refs/tags/latest`;
7. back to `features/claude`.

An EXIT trap names the step it stopped in and the branch it is on. `--no-ff`
because a fast-forward would ignore the requested merge message.

Tested in a scratch repository with a bare remote: a declined prompt does
nothing; a full run tags, cleans up, merges both branches and creates `latest`;
a second run on the same version is refused; a next version moves `latest`; a
merge conflict stops in step 4 with the tag already pushed and the conflict left
for the user.

Claude still never tags: the script is the user's to run.

## 3.13.3: aligned with the Scrying Glass script

The user supplied the `tools/merge.sh` of Scrying Glass and asked for the same
here. Differences from the first version:
- An existing tag for the version is no longer refused outright: when only
  documentation, tests or test results changed since the tag (`git diff
  --name-only <tag> HEAD` excluding `*.md`, `docs`, `wiki`, `python/tests`,
  `e2e`, `e2e-results`, `ci-results-*`, `local-tests-*`), the release goes ahead
  without a new tag; other changes are listed and refused until the version is
  bumped. This matches the rule that documentation-only and test-only commits
  keep the version.
- `checkout_tracking` creates `features/development` or `main` from `origin`
  when the clone lacks them.
- `git fetch --tags --force`, since `latest` moves on every release.

Adapted: `__version__` in `python/looking_glass/__init__.py`, "Looking Glass" in
the tag messages, `python/tests` in the exclusions. Tested in a scratch
repository: a fresh clone with only `features/claude`; a docs-and-tests-only
release (no new tag, the files reach `main`); a code change without a bump
(refused, the file named); a bump with code (tagged).
