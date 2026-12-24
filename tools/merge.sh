#!/bin/sh
# Release features/claude: clean up, tag the version, merge into features/development and
# main, and move the `latest` tag to main.
#
# Usage: tools/merge.sh [-y]      (-y: don't ask for confirmation)
#
# Steps:
#   1. tools/cleanup.sh (removes test result folders, commits and pushes)
#   2. tag the current features/claude with its version (python/looking_glass/__init__.py)
#      and push the tag
#   3. merge features/claude into features/development, push
#   4. merge features/development into main, push
#   5. move the `latest` tag to main, push it
#
# It stops at the first step that fails (a merge conflict, a rejected push, a version that is
# already tagged), says where it stopped, and leaves the repository as it is at that point.
set -eu

die() { echo "merge.sh: $*" >&2; exit 1; }

assume_yes=no
case "${1:-}" in
  -y) assume_yes=yes ;;
  "") ;;
  *) die "usage: tools/merge.sh [-y]" ;;
esac

cd "$(git rev-parse --show-toplevel)"

step="checks"
trap 'status=$?; if [ $status -ne 0 ]; then echo "merge.sh: stopped during: $step (now on branch $(git rev-parse --abbrev-ref HEAD 2>/dev/null))" >&2; fi' EXIT

[ "$(git rev-parse --abbrev-ref HEAD)" = "features/claude" ] || die "run this on branch features/claude"
git diff --quiet && git diff --cached --quiet || die "commit or stash your changes first"

version=$(sed -n 's/^__version__ = "\([^"]*\)".*/\1/p' python/looking_glass/__init__.py)
[ -n "$version" ] || die "no __version__ in python/looking_glass/__init__.py"

git fetch --quiet --tags origin
git pull --quiet --ff-only origin features/claude
if git rev-parse --quiet --verify "refs/tags/$version" >/dev/null; then
  die "version $version is already tagged; bump the version first"
fi

echo "Release $version: tag features/claude, merge into features/development and main, move 'latest'."
if [ "$assume_yes" = no ]; then
  printf "Proceed? [y/N] "
  read -r answer
  case "$answer" in y|Y|yes|YES) ;; *) echo "Nothing done."; exit 0 ;; esac
fi

step="cleanup (tools/cleanup.sh)"
sh tools/cleanup.sh
git push --quiet origin features/claude

step="tag $version"
git tag -a "$version" -m "Looking Glass $version"
git push --quiet origin "refs/tags/$version"

step="merge features/claude into features/development"
git checkout --quiet features/development
git pull --quiet --ff-only origin features/development
git merge --no-ff features/claude -m "Merge branch 'features/claude' [skip ci]"
git push --quiet origin features/development

step="merge features/development into main"
git checkout --quiet main
git pull --quiet --ff-only origin main
git merge --no-ff features/development -m "Merge branch 'features/development' [skip ci]"
git push --quiet origin main

step="move tag latest"
git tag -f -a latest -m "Latest release: Looking Glass $version" main >/dev/null
git push --quiet --force origin refs/tags/latest

step="back to features/claude"
git checkout --quiet features/claude
echo "Released $version: tagged, merged into features/development and main; 'latest' is at $(git rev-parse --short main)."
