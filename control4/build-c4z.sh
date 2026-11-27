#!/usr/bin/env bash
# Build sonor_artnet_dmx.c4z (a .c4z is just a zip with driver.xml at the root).
# Runs the offline harness first and refuses to build if it cannot run (luajit / lua5.1 / lua).
set -euo pipefail
cd "$(dirname "$0")"
python3 tools/stamp_version.py .   # version.lua is the one version source (writes driver.lua / driver.xml)
OUT="sonor_artnet_dmx.c4z"
LUA="$(command -v luajit || command -v lua5.1 || command -v lua5.3 || command -v lua || true)"  # luajit/5.1 first: Control4 runs Lua 5.1
if [ -n "$LUA" ]; then "$LUA" test/harness.lua >/dev/null && echo "harness: all passed" || { echo "harness FAILED — not building"; exit 1; }
else echo "harness: NOT RUN (no lua on PATH — brew install luajit or lua) — not building"; exit 1; fi
rm -f "$OUT"
zip -q -X -r "$OUT" driver.xml driver.lua www
echo "built $OUT ($(du -h "$OUT" | cut -f1)) — Composer › Driver › Add or Update Driver, then File › Add Driver › search 'Sonor Art-Net'"
