#!/usr/bin/env bash
# studio_after_build.sh - "everything plugs in by itself": after a build and its check shots, send the studio backend
#   the build row -> the check run -> the map snapshot(s) -> the asset catalogue
# Every step is NON-FATAL: a refusal or a network error is one printed line and the script still exits 0, so a studio that is
# down can never fail a build. Call it as the last line of your build job:
#
#   tools/studio_after_build.sh <build-id> <check-run-dir> [asset-dir]
#   e.g. tools/studio_after_build.sh 0.4.2 checks/0.4.2 Assets/Resources/DuneRunner/bld
#
# Needs THYRSA_STUDIO_URL and THYRSA_STUDIO_KEY in the environment (see tools/studio_push.py). Without them it says so and exits 0.
# Map snapshots: your game writes <check-run-dir>/snapshot-<map>.json during the check-shot run (the contract is in
# docs/studio/assets-and-world.md); every one found is sent. Optional: RESULT="walk PASS; pop test PASS" for the build row.
set -u
BUILD="${1:-}"; RUN="${2:-}"; ASSETS="${3:-}"
HERE="$(cd "$(dirname "$0")" && pwd)"
[ -n "$BUILD" ] && [ -d "$RUN" ] || { echo "usage: studio_after_build.sh <build-id> <check-run-dir> [asset-dir]"; exit 0; }
if [ -z "${THYRSA_STUDIO_URL:-}" ] || [ -z "${THYRSA_STUDIO_KEY:-}" ]; then echo "[studio] THYRSA_STUDIO_URL / THYRSA_STUDIO_KEY not set; nothing sent"; exit 0; fi

push() {  # one line per push, never a non-zero exit, never longer than 5 minutes
  echo "[studio] $(timeout 300 python3 "$HERE/studio_push.py" "$@" 2>&1 | tail -1 | cut -c1-200)"
}

push build-row --build "$BUILD" ${VERSION:+--version "$VERSION"} ${RESULT:+--result "$RESULT"}
push checks "$RUN" --build "$BUILD"
for snap in "$RUN"/snapshot-*.json; do [ -f "$snap" ] && push snapshot "$snap" --build "$BUILD"; done
[ -n "$ASSETS" ] && [ -d "$ASSETS" ] && push assets "$ASSETS"
exit 0
