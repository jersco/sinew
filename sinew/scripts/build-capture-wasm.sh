#!/bin/sh
# Build sinew/synth/capture.wasm from the capture_wasm package (wasm32-unknown-unknown, cdylib, release).
set -eu
here=$(cd "$(dirname "$0")/.." && pwd)
# BLOOD=PATH names another compiler than the one on PATH.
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
"${BLOOD:-blood}" build capture_wasm --target wasm32-unknown-unknown --emit cdylib --release -o "$here/synth/capture.wasm"
