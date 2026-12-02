#!/usr/bin/env bash
# Fetch and build the League of Robot Runners Start-Kit at the pinned release.
# Needs cmake, boost and pybind11 (macOS: brew install boost pybind11).
set -euo pipefail
TAG=v3.1.0
COMMIT=9bc75d9dd9883de049294ab2981bf325bbe19d49
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DEST="$ROOT/external/Start-Kit"
if [ ! -d "$DEST/.git" ]; then
  mkdir -p "$ROOT/external"
  git clone --branch "$TAG" --depth 1 https://github.com/MAPF-Competition/Start-Kit.git "$DEST"
fi
[ "$(git -C "$DEST" rev-parse HEAD)" = "$COMMIT" ] || { echo "Start-Kit is not at $COMMIT" >&2; exit 1; }
# Our event layer: hidden blocked cells (see patches/startkit_events.patch). Applied once.
if git -C "$DEST" apply --check "$ROOT/patches/startkit_events.patch" 2>/dev/null; then
  git -C "$DEST" apply "$ROOT/patches/startkit_events.patch"
fi
FLAGS=""
if [ "$(uname)" = "Darwin" ]; then
  # Some Command Line Tools installs leave an incomplete libc++ header directory that hides
  # the one in the SDK ('cstddef' file not found). Point the compiler at the SDK headers.
  SDK="$(xcrun --show-sdk-path)"
  FLAGS="-nostdinc++ -isystem $SDK/usr/include/c++/v1"
fi
cmake -S "$DEST" -B "$DEST/build" -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_FLAGS="$FLAGS"
make -C "$DEST/build" -j"$(getconf _NPROCESSORS_ONLN)" lifelong
echo "built $DEST/build/lifelong"
