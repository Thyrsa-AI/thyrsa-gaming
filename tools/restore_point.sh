#!/usr/bin/env bash
# restore_point.sh - a named restore point before every build, and a way back.
#   tools/restore_point.sh save <version> "<what changed>"   commit the listed paths and tag them rp/<version>
#   tools/restore_point.sh list                              show restore points, newest first
#   tools/restore_point.sh revert <version>                  put the listed paths back as they were at rp/<version>
#
# Paths come from $RESTORE_PATHS (space-separated) or the file .restore-paths (one per line), default "Assets ProjectSettings Packages brain".
# Nothing is ever lost: revert first saves the current state as rp/pre-revert-<version>-<time>, then writes a NEW commit
# with the old files. History is never rewritten and nothing is force-pushed.
set -euo pipefail
cd "$(git rev-parse --show-toplevel 2>/dev/null || { echo "restore_point: not inside a git repo"; exit 2; })"

if [ -n "${RESTORE_PATHS:-}" ]; then read -r -a PATHS <<< "$RESTORE_PATHS"
elif [ -f .restore-paths ]; then mapfile -t PATHS < <(grep -v '^\s*#' .restore-paths | sed '/^\s*$/d')
else PATHS=(Assets ProjectSettings Packages brain); fi
EXIST=(); for p in "${PATHS[@]}"; do [ -e "$p" ] && EXIST+=("$p"); done
[ ${#EXIST[@]} -gt 0 ] || { echo "restore_point: none of these paths exist: ${PATHS[*]}"; exit 2; }

save() {
  local ver="$1" what="$2" tag="rp/$1"
  git rev-parse -q --verify "refs/tags/$tag" >/dev/null && { echo "restore_point: $tag already exists; pick a new version"; exit 1; }
  git add -A -- "${EXIST[@]}"
  if git diff --cached --quiet; then git commit -q --allow-empty -m "restore point $ver: $what (no changes)"
  else git commit -q -m "restore point $ver: $what"; fi
  git tag -a "$tag" -m "$what"
  echo "restore_point: saved $tag ($(git rev-parse --short HEAD)) over: ${EXIST[*]}"
}

case "${1:-}" in
  save)
    [ $# -ge 3 ] || { echo 'usage: restore_point.sh save <version> "<what changed>"'; exit 2; }
    save "$2" "$3" ;;
  list)
    git for-each-ref --sort=-creatordate --format='%(refname:short)  %(creatordate:short)  %(contents:subject)' refs/tags/rp/ ;;
  revert)
    [ $# -ge 2 ] || { echo "usage: restore_point.sh revert <version>"; exit 2; }
    tag="rp/$2"
    git rev-parse -q --verify "refs/tags/$tag" >/dev/null || { echo "restore_point: no $tag (see: restore_point.sh list)"; exit 1; }
    save "pre-revert-$2-$(date -u +%Y%m%dT%H%M%SZ)" "state before reverting to $2"
    git checkout "$tag" -- "${EXIST[@]}"
    # files added after the restore point are left in place on purpose (nothing is deleted); list them for a human to decide
    added=$(git diff --name-only --diff-filter=A "$tag" HEAD -- "${EXIST[@]}" || true)
    git add -A -- "${EXIST[@]}"
    git commit -q -m "revert to restore point $2" || true
    echo "restore_point: files now match $tag. Undo this with: restore_point.sh revert pre-revert-$2-..."
    [ -n "$added" ] && { echo "restore_point: these files were added after $tag and were NOT removed:"; echo "$added"; }
    ;;
  *) sed -n '2,9p' "$0"; exit 2 ;;
esac
