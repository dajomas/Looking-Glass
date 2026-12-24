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
