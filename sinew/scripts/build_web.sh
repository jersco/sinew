#!/bin/sh
# Builds the web app: first reads the starter songs from scores/ (make_starters.py -> starters.blood), then
# vein build web, then leaves only what the Sounds page needs in the build's assets/sounds: the OGG files and
# manifest.json. The WAVs in assets/sounds stay on disk for the Foundry and for measuring; they are not shipped.
# Run from sinew/:  sh scripts/build_web.sh
set -e
cd "$(dirname "$0")/.."
python3 scripts/make_sounds_manifest.py >/dev/null
python3 scripts/make_starters.py
export PATH="/Users/jeremysco/Code/vein:/Users/jeremysco/.blood/bin:$PATH"
vein build web
out="build/web/sinew/assets/sounds"
if [ -d "$out" ]; then
  find "$out" -maxdepth 1 -type f ! -name '*.ogg' ! -name 'manifest.json' -delete
fi
echo "web build: $(du -sh build/web/sinew | cut -f1) in build/web/sinew ($(ls "$out"/*.ogg 2>/dev/null | wc -l | tr -d ' ') OGG sound files)"
