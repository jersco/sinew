#!/bin/sh
# Builds the web app: first writes the sounds manifest (OGG names + waveform peaks) and the starter songs
# (make_starters.py -> starters.blood), runs vein build web, then leaves only what the Sounds page needs in the
# build's assets/sounds: the manifest and the OGG files it names. The WAVs in assets/sounds stay on disk for the
# Foundry and for measuring; they are not shipped (the build is ~25 MB instead of ~430 MB).
# Run from sinew/:  sh scripts/build_web.sh
set -e
cd "$(dirname "$0")/.."
python3 scripts/make_sounds_manifest.py >/dev/null
python3 scripts/make_starters.py
export PATH="/Users/jeremysco/Code/vein:/Users/jeremysco/.blood/bin:$PATH"
vein build web
out="build/web/sinew/assets/sounds"
if [ -d "$out" ]; then
  python3 - "$out" <<'PY'
import json, os, sys
out = sys.argv[1]
m = json.load(open(os.path.join(out, "manifest.json"), encoding="utf-8"))
need = {"manifest.json"}
for s in m.get("sounds", []):
    need.update(s.get("files", []))
    need.update(s.get("dry", []))
removed = 0
for f in os.listdir(out):
    if f not in need:
        p = os.path.join(out, f)
        if os.path.isfile(p):
            os.remove(p); removed += 1
print(f"web sounds: {len(need) - 1} OGG files kept, {removed} other files left out of the build")
PY
fi
echo "web build: $(du -sh build/web/sinew | cut -f1) in build/web/sinew"
