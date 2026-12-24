#!/bin/sh
# Release features/claude: clean up, merge into features/development and main, tag main's
# merge commit with the version, and move the `latest` tag to main.
#
# One script for Looking Glass and Scrying Glass: the project is recognised by its version file
#   python/looking_glass/__init__.py   __version__ = "X.Y.Z"   -> Looking Glass
#   python/scrying_glass_version.py    VERSION = "X.Y.Z"       -> Scrying Glass
#
# Usage: tools/merge.sh [-y]      (-y: don't ask for confirmation)
#
# Steps:
#   1. tools/cleanup.sh (removes test result folders, commits and pushes)
#   2. merge features/claude into features/development, push
#   3. merge features/development into main, push
#   4. tag main's merge commit with the version (from the version file above) as <version>
#      (no "v") and push the tag. When that tag already exists and only documentation, test
#      results or tests changed since it (documentation-only and test-only commits keep the
#      version), the release goes ahead without a new tag; any other change needs a version
#      bump first (checked before step 1).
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

# Which project this is, from its version file (on features/claude, now up to date).
if [ -f python/looking_glass/__init__.py ] && [ -f python/scrying_glass_version.py ]; then
  die "both python/looking_glass/__init__.py and python/scrying_glass_version.py exist; which project is this?"
elif [ -f python/looking_glass/__init__.py ]; then
  project="Looking Glass"; version_file=python/looking_glass/__init__.py; version_name=__version__
elif [ -f python/scrying_glass_version.py ]; then
  project="Scrying Glass"; version_file=python/scrying_glass_version.py; version_name=VERSION
else
  die "no version file: expected python/looking_glass/__init__.py or python/scrying_glass_version.py"
fi
version=$(sed -n "s/^$version_name = ['\"]\([^'\"]*\)['\"].*/\1/p" "$version_file")
[ -n "$version" ] || die "no $version_name in $version_file"
tag="$version"

new_tag=yes
if git rev-parse --quiet --verify "refs/tags/$tag" >/dev/null; then
  # Documentation, tests and test results keep the version; anything else needs a bump.
  changed=$(git diff --name-only "$tag" HEAD -- . \
    ':(exclude)*.md' ':(exclude)docs' ':(exclude)wiki' ':(exclude)tests' ':(exclude)python/tests' \
    ':(exclude)e2e' \
    ':(exclude)e2e-results' ':(exclude)ci-results-*' ':(exclude)local-tests-*')
  [ -z "$changed" ] || die "$tag is already tagged and code changed since; bump the version first:
$changed"
  new_tag=no
fi

if [ "$new_tag" = yes ]; then
  echo "$project release $tag: merge into features/development and main, tag main with $tag, move 'latest'."
else
  echo "$project release without a new tag ($tag exists; only documentation or tests changed): merge into features/development and main, move 'latest'."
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
  step="tag $tag on main"
  git tag -a "$tag" -m "$project $tag" main
  git push --quiet origin "refs/tags/$tag"
fi

step="move tag latest"
git tag -f -a latest -m "Latest release: $project $tag" main >/dev/null
git push --quiet --force origin refs/tags/latest

step="back to features/claude"
git checkout --quiet features/claude
if [ "$new_tag" = yes ]; then
  echo "Released $tag: merged into features/development and main; $tag and 'latest' are at $(git rev-parse --short main)."
else
  echo "Released (still $tag): merged into features/development and main; 'latest' is at $(git rev-parse --short main)."
fi
