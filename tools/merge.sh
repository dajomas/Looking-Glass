#!/bin/sh
# Release features/claude: clean up, merge into features/development and main, tag main's
# merge commit with the version, and move the `latest` tag to main.
#
# Usage: tools/merge.sh [-y]      (-y: don't ask for confirmation)
#
# Steps:
#   1. tools/cleanup.sh (removes test result folders, commits and pushes)
#   2. merge features/claude into features/development, push
#   3. merge features/development into main, push
#   4. tag main's merge commit with the version (__version__ in
#      python/looking_glass/__init__.py) as <version> (no "v") and push the tag. When that tag
#      already exists and only documentation, test results or tests changed since it
#      (documentation-only and test-only commits keep the version), the release goes ahead
#      without a new tag; any other change needs a version bump first (checked before step 1).
#   5. move the `latest` tag to main, push it
#
# It stops at the first step that fails (a merge conflict, a rejected push, code changed without
# a version bump), says where it stopped, and leaves the repository as it is at that point.
set -eu

die() { echo "merge.sh: $*" >&2; exit 1; }

# Switch to a branch that tracks origin, creating it from origin when it is not here yet (also
# when another remote has a branch of the same name), and bring it up to date.
checkout_tracking() {
  if git rev-parse --quiet --verify "refs/heads/$1" >/dev/null; then
    git checkout --quiet "$1"
  else
    git checkout --quiet -b "$1" --track "origin/$1"
  fi
  git pull --quiet --ff-only origin "$1"
}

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

# --force: `latest` moves on every release, so a local copy may be out of date.
git fetch --quiet --tags --force origin
git pull --quiet --ff-only origin features/claude

version=$(sed -n "s/^__version__ = ['\"]\([^'\"]*\)['\"].*/\1/p" python/looking_glass/__init__.py)
[ -n "$version" ] || die "no __version__ in python/looking_glass/__init__.py"
tag="$version"

new_tag=yes
if git rev-parse --quiet --verify "refs/tags/$tag" >/dev/null; then
  # Documentation, tests and test results keep the version; anything else needs a bump.
  changed=$(git diff --name-only "$tag" HEAD -- . \
    ':(exclude)*.md' ':(exclude)docs' ':(exclude)wiki' ':(exclude)python/tests' ':(exclude)e2e' \
    ':(exclude)e2e-results' ':(exclude)ci-results-*' ':(exclude)local-tests-*')
  [ -z "$changed" ] || die "$tag is already tagged and code changed since; bump the version first:
$changed"
  new_tag=no
fi

if [ "$new_tag" = yes ]; then
  echo "Release $tag: merge into features/development and main, tag main with $tag, move 'latest'."
else
  echo "Release without a new tag ($tag exists; only documentation or tests changed): merge into features/development and main, move 'latest'."
fi
if [ "$assume_yes" = no ]; then
  printf "Proceed? [y/N] "
  read -r answer
  case "$answer" in y|Y|yes|YES) ;; *) echo "Nothing done."; exit 0 ;; esac
fi

step="cleanup (tools/cleanup.sh)"
sh tools/cleanup.sh
git push --quiet origin features/claude

step="merge features/claude into features/development"
checkout_tracking features/development
git merge --no-ff features/claude -m "Merge branch 'features/claude' [skip ci]"
git push --quiet origin features/development

step="merge features/development into main"
checkout_tracking main
git merge --no-ff features/development -m "Merge branch 'features/development' [skip ci]"
git push --quiet origin main

if [ "$new_tag" = yes ]; then
  step="tag $tag"
  git tag -a "$tag" -m "Looking Glass $tag" main
  git push --quiet origin "refs/tags/$tag"
fi

step="move tag latest"
git tag -f -a latest -m "Latest release: Looking Glass $tag" main >/dev/null
git push --quiet --force origin refs/tags/latest

step="back to features/claude"
git checkout --quiet features/claude
echo "Released: merged into features/development and main; 'latest' is at $(git rev-parse --short main), $tag at $(git rev-parse --short "$tag^{commit}")."