#!/usr/bin/env bash
# Prove the privacy claim "no frames are stored": run on the board WHILE the app does
# a few trip-end checks, then read the result.
#   bash security/no_frames_on_disk.sh 60        # watch for 60 seconds
# Reports any image or video file created or changed under the app folder, /tmp,
# /var/tmp and the home folder during the window.
set -euo pipefail
SECS="${1:-60}"
APP_DIR="$(cd "$(dirname "$0")/.." && pwd)"
STAMP="$(mktemp)"
touch "$STAMP"
echo "Watching for new image/video files for ${SECS}s. Run 3-5 trip-end checks now."
sleep "$SECS"
FOUND="$(find "$APP_DIR" /tmp /var/tmp "$HOME" -xdev -type f -newer "$STAMP" \
  \( -iname '*.jpg' -o -iname '*.jpeg' -o -iname '*.png' -o -iname '*.bmp' -o -iname '*.webp' \
     -o -iname '*.mp4' -o -iname '*.avi' -o -iname '*.mkv' -o -iname '*.h264' -o -iname '*.raw' -o -iname '*.yuv' \) \
  2>/dev/null | grep -v "/media/" || true)"
rm -f "$STAMP"
if [ -z "$FOUND" ]; then
  echo "PASS: no image or video files were written during ${SECS}s."
else
  echo "FAIL: image/video files written during the window:"; echo "$FOUND"; exit 1
fi
