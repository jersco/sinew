# engine

The sound engine (`engine/`), its WebAssembly exports (`../wasm/wasm.blood`), and the sinew CLI.
48 kHz stereo f32 everywhere. `sinew_loop_raw` below is the loop export for the Studio app.

## engine.wasm memory convention

Instantiate `synth/engine.wasm` with no imports, call `__wasm_call_ctors()` once, allocate with
`blood_alloc(bytes, 16)` and release with `blood_free(ptr, bytes)`. Pass slices as
`(pointer, length)`; a `[f32]` slice length is a count of floats, not bytes. Score arguments are
UTF-8 JSON bytes. A gain of `0.89` is the shared mix peak limit (`engine.PEAK_LIMIT`).

## Loop exports

### `sinew_loop(score, scene, instrument, left, right) -> i32` (unchanged)

- `score` `[u8]`, score JSON; `scene` `i32`, scene index; `instrument` `i32`, instrument id, or
  `-1` for the whole mix.
- `left`, `right` `[f32]` buffers, each exactly the scene's frame count.
- Renders the scene's loop, folds every tail modulo the scene length, and **applies the shared
  loop gain**: `g = 0.89 / peak` if `peak > 0.89`, otherwise `g = 1`, where `peak` is the largest
  absolute sample in the all-instrument folded loop. A stem (`instrument >= 0`) gets the same `g`.
- Returns frames written (the scene length), or `-1` on bad input. This call still renders every
  instrument in the scene to compute the shared gain; Studio currently calls it once per instrument.

### `sinew_loop_raw(score, scene, instrument, left, right) -> i32` (new)

- Same buffers and input rules, but `instrument` must be `0..COUNT-1` (23 instruments; no `-1`).
- Renders **only that instrument's** part, folds it to the scene's exact length, and returns it
  **without the shared gain** (raw linear stereo samples).
- Returns frames written (the scene length), or `-1` on bad input. An instrument with no part in
  the scene writes silence of the scene length.
- **To build the loop and its stems in one pass**: call `sinew_loop_raw` once per instrument that
  has a part in the scene, sum the returned raw loops frame by frame into one raw mix, scan that
  mix (both channels, every frame) for `peak`, compute
  `g = peak > 0.89 ? 0.89 / peak : 1.0`, then multiply every raw stem and the summed mix by `g`.
  This gives the same samples (within floating-point rounding) as `sinew_loop(score, scene, -1)`
  and `sinew_loop(score, scene, instrument)` for each instrument, while rendering each instrument
  once instead of re-rendering all instruments per stem.
