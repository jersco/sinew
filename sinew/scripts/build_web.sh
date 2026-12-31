#!/bin/sh
# Builds the web app: first writes the sounds manifest (OGG names + waveform peaks) and the starter songs
# (sinew_cli manifest, sinew_cli starters — Blood, in cli/gen.blood), runs vein build web, then leaves only
# what the Sounds page needs in the build's assets/sounds: the manifest and the OGG files it names. The WAVs
# in assets/sounds stay on disk for the Foundry and for measuring; they are not shipped (the build is much
# smaller than the WAVs would make it).
# Run from sinew/:  sh scripts/build_web.sh
set -e
cd "$(dirname "$0")/.."
export PATH="${VEIN_HOME:-$HOME/Code/vein}:$HOME/.blood/bin:$PATH"
vein blood build sinew_cli.main -o sinew_cli
./sinew_cli manifest >/dev/null
./sinew_cli starters
vein build web
out="build/web/sinew/assets/sounds"
if [ -d "$out" ]; then
  ./sinew_cli web_prune "$out"
fi
echo "web build: $(du -sh build/web/sinew | cut -f1) in build/web/sinew"
