#!/usr/bin/env bash
set -euo pipefail

BIN_DIR="$HOME/.local/bin"
mkdir -p "$BIN_DIR"
export PATH="$BIN_DIR:$PATH"
if command -v ffmpeg >/dev/null 2>&1 && command -v ffprobe >/dev/null 2>&1; then
  ffmpeg -version | head -n 1
  ffprobe -version | head -n 1
  exit 0
fi

ARCH="$(uname -m)"
if [[ "$ARCH" != "x86_64" ]]; then
  echo "Unsupported runner architecture for bundled FFmpeg: $ARCH" >&2
  exit 1
fi

ARCHIVE="$RUNNER_TEMP/ffmpeg-static.tar.xz"
WORK="$RUNNER_TEMP/ffmpeg-static"
mkdir -p "$WORK"
curl -fL --retry 3 --retry-delay 2 --connect-timeout 20 --max-time 300 \
  "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-linux64-gpl.tar.xz" \
  -o "$ARCHIVE"
tar -xJf "$ARCHIVE" -C "$WORK"
FFMPEG_BIN="$(find "$WORK" -type f -name ffmpeg -perm -u+x -print -quit)"
FFPROBE_BIN="$(find "$WORK" -type f -name ffprobe -perm -u+x -print -quit)"
if [[ -z "$FFMPEG_BIN" || -z "$FFPROBE_BIN" ]]; then
  echo "FFmpeg/FFprobe binaries were not found in the downloaded archive" >&2
  exit 1
fi
install -m 0755 "$FFMPEG_BIN" "$BIN_DIR/ffmpeg"
install -m 0755 "$FFPROBE_BIN" "$BIN_DIR/ffprobe"
echo "$BIN_DIR" >> "$GITHUB_PATH"
export PATH="$BIN_DIR:$PATH"
ffmpeg -version | head -n 1
ffprobe -version | head -n 1
