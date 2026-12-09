#!/usr/bin/env bash
# timelapse.sh - turn a folder of frame_000.png, frame_001.png, ... into an mp4 you can watch in a few seconds.
#   tools/timelapse.sh <frames-folder> [out.mp4] [fps]
# Defaults: out = <frames-folder>/day.mp4, fps = 24 (144 frames = 6 seconds). Needs ffmpeg.
set -euo pipefail
DIR="${1:?usage: timelapse.sh <frames-folder> [out.mp4] [fps]}"
OUT="${2:-$DIR/day.mp4}"
FPS="${3:-24}"
command -v ffmpeg >/dev/null || { echo "timelapse: ffmpeg is not installed"; exit 2; }
[ -f "$DIR/frame_000.png" ] || { echo "timelapse: no $DIR/frame_000.png (expected frame_%03d.png)"; exit 2; }
# yuv420p + even dimensions so every player can open it
ffmpeg -hide_banner -loglevel error -y -framerate "$FPS" -i "$DIR/frame_%03d.png" \
  -vf "scale=trunc(iw/2)*2:trunc(ih/2)*2" -c:v libx264 -pix_fmt yuv420p -crf 18 "$OUT"
echo "timelapse: wrote $OUT ($(ls "$DIR"/frame_*.png | wc -l) frames at $FPS fps)"
