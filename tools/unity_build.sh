#!/usr/bin/env bash
# unity_build.sh - the ONE build script. A template: fill in the PLACEHOLDERS once, then never build any other way.
#
#   UNITY=<path-to-unity-editor> PROJECT=<your-unity-project> VERSION=0.4.2 tools/unity_build.sh
#
# Steps: lock -> refuse if editor/game open -> compile gate (+ stale-error guard) -> batch build -> error extraction -> journal row.
# Exit 0 = built, 1 = compile or build errors (see build-errors.txt), 2 = setup problem, 3 = another build or the editor is running.
set -uo pipefail

# ---- PLACEHOLDERS: set these (or pass them as environment variables) ------------------------------------------
UNITY="${UNITY:-<path-to-unity-editor>}"            # e.g. the Unity binary for the version in ProjectSettings/ProjectVersion.txt
PROJECT="${PROJECT:-<your-unity-project>}"          # e.g. ~/my-game
BUILD_METHOD="${BUILD_METHOD:-Thyrsa.Gaming.Editor.BuildScript.Build}"   # from the Unity package; or your own static Editor method
BUILD_TARGET="${BUILD_TARGET:-StandaloneLinux64}"   # or StandaloneWindows64, StandaloneOSX
GAME_PROCESS="${GAME_PROCESS:-<your-game-exe-name>}" # the built game's process name, so we never overwrite a running game
VERSION="${VERSION:-dev}"
OUT="${OUT:-$PROJECT/Builds/$VERSION}"
LOCK="${LOCK:-/tmp/unity_build.lock}"
# ---------------------------------------------------------------------------------------------------------------

LOGS="$PROJECT/Logs/build"; ERRS="$PROJECT/build-errors.txt"
case "$UNITY$PROJECT" in *"<"*) echo "unity_build: fill in UNITY and PROJECT first (see the top of this script)"; exit 2;; esac
[ -x "$UNITY" ] || { echo "unity_build: UNITY is not an executable: $UNITY"; exit 2; }
[ -d "$PROJECT/Assets" ] || { echo "unity_build: no Assets folder in $PROJECT"; exit 2; }
mkdir -p "$LOGS"

journal() {  # journal <table> key=value ... ; silent no-op if the journal CLI is not installed
  if command -v thyrsa-journal >/dev/null; then thyrsa-journal add "$@" >/dev/null || true; fi
}

# 1. one build per machine at a time
exec 9>"$LOCK"
flock -n 9 || { echo "unity_build: another build holds $LOCK"; exit 3; }

# 2. never build while the editor or the game is open on this machine
# (the [U] bracket stops pgrep matching its own command line)
editor_open=0
pgrep -f "[U]nity.*-projectPath.*$(basename "$PROJECT")" >/dev/null && editor_open=1
[ -e "$PROJECT/Temp/UnityLockfile" ] && pgrep -f "[U]nity" >/dev/null && editor_open=1   # lock file left by an open editor
[ $editor_open -eq 1 ] && { echo "unity_build: the Unity editor has this project open; close it first"; exit 3; }
case "$GAME_PROCESS" in *"<"*) ;; *) pgrep -x "$GAME_PROCESS" >/dev/null && { echo "unity_build: $GAME_PROCESS is running; close it first"; exit 3; };; esac

extract_errors() {  # the real compiler errors, de-duplicated, into build-errors.txt
  grep -E "error CS[0-9]+" "$@" | sed -E 's/^[[:space:]]+//' | sort -u > "$ERRS" || true
  [ -s "$ERRS" ]
}

compile_gate() {  # open the project in batch mode with no build: Unity imports and compiles, then quits
  "$UNITY" -batchmode -nographics -quit -projectPath "$PROJECT" -logFile "$LOGS/compile.log" >/dev/null 2>&1
  local rc=$?
  if extract_errors "$LOGS/compile.log"; then return 1; fi
  return $rc
}

# 3. compile gate, with the stale-error guard
echo "unity_build: compile gate..."
if ! compile_gate; then
  # Unity can report an error that is already fixed because Library still holds the old compile result.
  # Clear the generated script assemblies (Unity rebuilds them) and try once more before trusting the error.
  echo "unity_build: compile gate failed; clearing Library/ScriptAssemblies and re-checking once (stale-error guard)"
  rm -rf "$PROJECT/Library/ScriptAssemblies"
  if ! compile_gate; then
    n=$(wc -l < "$ERRS" 2>/dev/null || echo 0)
    echo "unity_build: REFUSED - $n compile error(s), see $ERRS:"; head -20 "$ERRS" 2>/dev/null
    [ "$n" -gt 0 ] || echo "unity_build: no 'error CS' lines; read $LOGS/compile.log"
    journal issues title="compile errors before build $VERSION" area=build opened="$VERSION" details="$(head -5 "$ERRS" 2>/dev/null)"
    exit 1
  fi
fi
rm -f "$ERRS"

# 4. the build (BuildStamp in the Unity package writes version + UTC time during this step)
echo "unity_build: building $VERSION -> $OUT"
THYRSA_BUILD_VERSION="$VERSION" THYRSA_BUILD_OUT="$OUT" \
  "$UNITY" -batchmode -nographics -quit -projectPath "$PROJECT" -buildTarget "$BUILD_TARGET" \
  -executeMethod "$BUILD_METHOD" -logFile "$LOGS/build.log" >/dev/null 2>&1
rc=$?

# 5. result: exit code AND the log, because either alone can lie
if [ $rc -ne 0 ] || extract_errors "$LOGS/build.log" || grep -qE "Build Finished, Result: (Failure|Failed|Cancelled)|BuildFailedException" "$LOGS/build.log"; then
  extract_errors "$LOGS/build.log" || grep -E "Error|Exception" "$LOGS/build.log" | head -40 > "$ERRS"
  echo "unity_build: FAILED (exit $rc), see $ERRS:"; head -20 "$ERRS"
  journal builds version="$VERSION" result=failed reported="exit $rc; see build-errors.txt"
  exit 1
fi

# 6. a log said it worked: that is REPORTED evidence. It becomes SEEN only after someone looks at the checks.
echo "unity_build: built $VERSION (reported by the log). Next: check shots, time-lapse, pop test, then tools/studio_after_build.sh."
journal builds version="$VERSION" result=ok reported="unity log: build finished without errors; output $OUT"
exit 0
