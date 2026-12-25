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

## 3.13.4: version tags on main's merge commits

The user changed the tagging scheme: one version tag per merge into `main`,
on that merge commit, instead of on each version's bump commit (option B).
Claude provided `retag-main-merges.sh` (a one-time read of `main`): it deletes
every `X.Y.Z` tag locally and on GitHub (leaving `latest`) and tags the first
merge into `main` carrying each version: 1.0.0 `fe357602` (the first of six
merges from before versioning began, all at 1.0.0), 2.0.0 `d3501bd5`, 2.1.0
`27d75c26`, 2.2.1 `f373b9f1`, 3.0.0 `04146a49`, 3.2.1 `1563aa9f`, 3.3.0
`7d5142ef`, 3.8.0 `6b25654c`, 3.13.1 `0ea87a92`. The user runs it.

`tools/merge.sh` now tags after both merges, on `main` (`git tag -a <version>
main`). The check for code changes since an existing tag still runs before any
step, comparing the tag (now a merge on `main`) with `features/claude`. Tested in
a scratch repository: a first release tags the merge on `main`; a docs-only
release keeps the tag where it was and moves only `latest`; a code change
without a bump is refused; a bump tags the new merge on `main`.

## 3.13.5: one script for Looking Glass and Scrying Glass

The user supplied both projects' `tools/merge.sh` and asked for one that works in
both. The project is recognised by its version file, read after `features/claude`
is brought up to date: `python/looking_glass/__init__.py` (`__version__`) is
Looking Glass, `python/scrying_glass_version.py` (`VERSION`, single or double
quotes) is Scrying Glass; both or neither present stops the script. `$project`
names the project in the prompt and the tag messages ("<project> X.Y.Z",
"Latest release: <project> X.Y.Z"). The docs-or-tests-only check excludes both
`tests` (Scrying Glass) and `python/tests` (Looking Glass). The base was the
user's Looking Glass copy, which has the two-way closing message.

Checked: Scrying Glass `features/claude` has only `python/scrying_glass_version.py`
(`VERSION = '3.1.1'`) and a top-level `tests`; Looking Glass has only its own
file. Tested in scratch repositories for each layout (a release, a
docs-and-tests-only release, a code change without a bump) and with neither
version file. The Scrying Glass copy is the user's to commit there.
