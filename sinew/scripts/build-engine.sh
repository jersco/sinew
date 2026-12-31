#!/bin/sh
# Build sinew/synth/engine.wasm from the sinew_wasm package (wasm32-unknown-unknown, cdylib, release).
set -eu
here=$(cd "$(dirname "$0")/.." && pwd)
export PATH="${VEIN_HOME:-$HOME/Code/vein}:$HOME/.blood/bin:$PATH"
# Blood looks for a WebAssembly linker through BLOOD_WASM_LD.
if [ -z "${BLOOD_WASM_LD:-}" ]; then
  for c in "${VEIN_HOME:-$HOME/Code/vein}/.toolchain/web/bin/wasm-ld" "${VEIN_HOME:-$HOME/Code/vein}/.toolchain/web/dev/wasm-ld"; do
    if [ -x "$c" ]; then
      BLOOD_WASM_LD="$c"
      export BLOOD_WASM_LD
      break
    fi
  done
fi
mkdir -p "$here/synth"
cd "$here"
blood build sinew_wasm --target wasm32-unknown-unknown --emit cdylib --release --lto full -o "$here/synth/engine.wasm"
