# capture

Learn a sounding body from one recording, then play, mix, tune and compare it.
Everything here is plain synthesis from the learned numbers: no recording is ever played back.

## What it does

* **struck** (`learn` auto or `--kind struck`): finds the modes (frequency, decay, gain, phase, rise
  from the onset), fits an attack/tail noise bed, and learns the attack rise of each strong mode.
  The sound starts at the real attack (quiet pre-roll rumble is skipped; a fast hit after silence is
  learned from its hit, not from sample zero). The heard note (`root`) fits the loud modes to the
  known pitch families (harmonic/string, free-free bar `1:2.756:5.404`, marimba `1:4:10`, tubular
  chime `2:3:4` over a missing fundamental, church bell hum/prime/tierce/quint/nominal, handbell
  `1:3`), weighted by each mode's loudness over the first second; `family` names the winner, or
  `one tone` when one dominant partial cluster is clearly the pitch, and `loudest partial` when
  even that is too uncertain. The noise bed spans the whole analysed sound (up to 240 points: 5 ms steps for short hits, about 25 ms for a 6 s ring);
  each band/frame is kept in proportion to its spectral flatness, so dense clouds of close partials
  (gongs, tam-tams) become a slowly rising/decaying noise bed while clear peaks stay with modes.
* **held** (`--kind held`): finds the pitch line, the harmonic strengths, an all-pole tube (order 72),
  vibrato and roughness, the breath between the harmonics, and the learned attack/release.
* **playing** (`note`): the six laws - size, material, hardness, place, tension, drive - plus the
  learned body. A bigger body is lower and rings longer; harder is brighter, not just louder; every
  note ends in its release. The output is high-passed at 20 Hz, so there is no DC offset. On a
  struck or held body `drive` is a real dirt control: after the note/line is finished it runs through
  the same kind of asymmetric tanh overload as the engine's `dirt` (drive `1 + 40*drive`, bias 0.25,
  parallel dry + wet, wet high-passed at 30 Hz), 16x oversampled with band-limiting before and after
  the clipper, then RMS-matched to the clean note. Drive 0 skips it entirely and is
  sample-for-sample the old clean note. Stock bodies keep their old drive path so the nine stock
  instruments stay unchanged.
* **playing a line** (`tune` on held bodies): the recording's slow swell is not replayed for every
  note. Each phrase gets its own **start** and **end**:
  * `attack` seconds (default: the body's learned attack, but never longer than 30% of the note);
  * `release` seconds (default: from the body) after the last note of a phrase;
  * `legato` (default on): a note that begins within 60 ms of the end of the last does not start
    afresh - the phrase continues under one bow/breath, the pitch glides in 45 ms and the level
    carries on (notes are normalised per pitch through the tube so a leap does not jump in level);
  * `vibrato` depth in cents and `vibrato_hz` rate in Hz (defaults: from the body; if a depth is
    given without a rate, 5.5 Hz). Vibrato starts **after 250 ms** and fades in over 120 ms.
* **mix / tune / diff**: cross-fade two bodies, place a sequence of notes, or print the 64-band
  log-spectrogram difference against a recording.

### More than one sound in a recording, and the learned verdict

`learn` refuses a recording with several separate attacks in words ("this recording has N separate
attacks ..."); a returned body therefore has `hits` 0 or 1 (0 when the attack was too smooth to be
counted as a separate hit, as on a sustained note or a scrape). The verdict on a returned body has
separate fields for the app and for people:

* `hits` (integer, in the body JSON): separate attacks found in the recording. A clean single anvil
  hit is `hits: 1`; a smooth held note or scrape can be `hits: 0` (treat as one sound). Several hits
  are counted (`learn_struck` on a two-hit take gives `hits: 2`) and refused by `learn`.
* `pitch_sure` (0..1, in the body JSON): how sure the heard note is. On a learned **struck** body it
  comes from the pitch-family or single-tone fit: an accepted family gives 0.72..0.95 (> 0.7), while a
  sound whose modes fit none keeps its loudest partial as a guess with 0.25..0.40 (< 0.5; 0.15 when
  there were no modes). Dense inharmonic gongs, tam-tams and anvils fall back this way. **Ring gate:**
  whatever the family, weigh modes as they sound 0.1 s after the hit (`w' = gain^2 *
  exp(-2*sigma*0.1) * (1 - exp(-2*sigma)) / (2*sigma)`), take the loudest by `w'` and all modes within
  0.04 octave, then require both `cycles' >= 275` (`w'`-weighted mean t60 times its hz) and
  `level' >= -20 dB` (`10 log10(cluster w' / all original w)`). Otherwise `pitch_sure` is capped at
  0.40: a note rings, a thud does not, and a loud first knock no longer hides the note behind it.
  `root` and `family` stay as found. On a **held** body it still uses the older partial-family check
  (0.95 clear, 0.45 unclear, 0.30 two families).
  Below 0.55 means the pitch is unclear, which is not the same as several hits.
* `family` (string, in the body JSON when non-empty): which fit supplied the struck note:
  `harmonic`, `bar`, `marimba`, `tubular chime`, `church bell`, `handbell` or `one tone`; `loudest
  partial` when none was accepted, or `none` when there were no modes. It is absent on held and
  stock bodies.
* `sure` (0..1, kept for compatibility): overall confidence in the kind and one-sound verdict,
  still lowered by an unclear partial family and by several attacks.

For the app author: say "several sounds at once" only when `hits > 1`; for a single hit with
`pitch_sure < 0.5` say the pitch is unclear, not that there are several sounds. The CLI and
`capture_learn` notes now print `hits: N, pitch sure: ... (unclear/clear pitch)` instead of treating
every low `sure` as several sounds. When two sounds start together the partial-family check still
marks the body unsure in words; the CLI says `note: unsure - one hit, unclear pitch ...`. Both the CLI and `capture_learn` notes
print `family:` for a struck body (for example `family: tubular chime` or `family: loudest partial`).

## Build and test

From `sinew/` (with the Blood toolchain on PATH):

```
blood check capture
blood test capture
blood check capture_cli
blood test capture_cli
blood build capture_cli.main -o capture_cli
sh scripts/build-capture-wasm.sh          # writes synth/capture.wasm
node scripts/check-capture-wasm.mjs       # renders the recorder tune and checks it against the CLI
```

## Using capture_cli

```
capture_cli learn IN.wav -o body.json [--kind struck|held] [--name N] [--source S] [--licence L]
capture_cli play body.json MIDI VEL SECONDS -o out.wav [--size ... --material ... --hardness ...
                                                    --place ... --tension ... --drive ...]
capture_cli mix A.body.json B.body.json T MIDI -o out.wav [--seconds S ... laws ...]
capture_cli tune body.json notes.json -o out.wav [--laws ...] [--attack S] [--release S]
                                                    [--legato 0|1] [--vibrato CENTS] [--vibrato-hz HZ]
capture_cli diff ORIGINAL.wav REBUILT.wav
```

`notes.json` is a list of `[time_s, length_s, midi, velocity]`; `learn` prints the rebuilt
spectrogram difference and the root note. Held tune example:

```
capture_cli tune progress/capture/cello.body.json progress/capture/cello-tune-notes.json \
  -o progress/capture/cello-tune.wav --vibrato 14 --vibrato-hz 5.2
```

## WebAssembly for Studio (`sinew/synth/capture.wasm`)

Built by `sinew/scripts/build-capture-wasm.sh` (beside `build-engine.sh`) from the `capture_wasm`
package in `sinew/capture/wasm/`. It uses the same memory convention as `sinew_wasm` /
`engine.wasm`: instantiate with no imports, call `__wasm_call_ctors()` once, allocate with
`blood_alloc(bytes, 16)` and release with `blood_free(ptr, bytes)`, pass slices as `(pointer, length)`
pointers into `memory`, and read strings as NUL-terminated UTF-8. **A `[f32]` slice length is a count
of floats, not bytes**; a `[u8]` slice length is bytes.

Exports:

```c
// Learn a body from mono f32 samples at rate Hz (resampled to 48 kHz inside).
// Writes body JSON (pretty, NUL-terminated, including hits and pitch_sure) to out_body and
// human-readable notes (kind, sure, why, hits, pitch sure, warning, family for struck bodies, root,
// rebuilt difference; NUL-terminated) to out_notes.
// Returns the body's sure (0..1), or -1.0 on error (out_notes holds the error text).
float capture_learn(const float *samples, size_t samples_len, float rate,
                    uint8_t *out_body, size_t out_body_len,
                    uint8_t *out_notes, size_t out_notes_len);

// Frames needed to render body JSON with notes JSON [[at, dur, midi, vel], ...] and a change JSON
// object; -1 on bad input.
int32_t capture_frames(const uint8_t *body, size_t body_len,
                       const uint8_t *notes, size_t notes_len,
                       const uint8_t *change, size_t change_len);

// Render the notes into stereo f32 left/right at 48 kHz (tune, held or struck). Returns the frames
// the piece needs, or -1 on bad input. If left/right are shorter than needed, nothing is written and
// the needed frame count is returned; allocate that many and call again.
int32_t capture_render(const uint8_t *body, size_t body_len,
                       const uint8_t *notes, size_t notes_len,
                       const uint8_t *change, size_t change_len,
                       float *left, size_t left_len, float *right, size_t right_len);
```

`change` is `{}` for the plain laws, or an object with any of `size`, `material`, `hardness`,
`place`, `tension`, `drive`, `attack`, `release`, `legato` (bool), `vibrato`, `vibrato_hz`; missing
fields take their defaults. Notes JSON is the same list as the CLI. The body JSON returned by
`capture_learn` is the same `.body.json` format the CLI reads and writes.

Example (JavaScript, in a worker or module):

```js
const { instance } = await WebAssembly.instantiate(bytes, {})
const E = instance.exports
if (E.__wasm_call_ctors) E.__wasm_call_ctors()
const alloc = (n) => E.blood_alloc(Math.max(1, n), 16) >>> 0
const free = (p, n) => E.blood_free(p, Math.max(1, n))
const enc = new TextEncoder(), dec = new TextDecoder()
const putBytes = (u8) => { const p = alloc(u8.length); new Uint8Array(E.memory.buffer, p, u8.length).set(u8); return [p, u8.length] }
const readCString = (p, cap) => { const u = new Uint8Array(E.memory.buffer, p, cap); const e = u.indexOf(0); return dec.decode(u.subarray(0, e < 0 ? cap : e)) }

// 1. learn from a microphone take (mono Float32Array samples, rate in Hz)
const sp = alloc(samples.byteLength)
new Float32Array(E.memory.buffer, sp, samples.length).set(samples)
const ob = alloc(262144), on = alloc(8192)
const sure = E.capture_learn(sp, samples.length, rate, ob, 262144, on, 8192)
const bodyText = readCString(ob, 262144)           // body JSON (empty on error)
const notesText = readCString(on, 8192)            // kind/sure/reason/rebuilt, or the error
if (sure < 0) throw new Error(notesText)
free(sp, samples.byteLength); free(ob, 262144); free(on, 8192)

// 2. render a line on a body
const [bp, bl] = putBytes(enc.encode(bodyText))
const [np, nl] = putBytes(enc.encode(JSON.stringify([[0, 0.8, 65, 0.7], [0.78, 1.2, 67, 0.7]])))
const [cp, cl] = putBytes(enc.encode(JSON.stringify({ attack: 0.08, release: 0.1, legato: true, vibrato: 8, vibrato_hz: 5.2 })))
const frames = E.capture_frames(bp, bl, np, nl, cp, cl)
const lp = alloc(frames * 4), rp = alloc(frames * 4)
const got = E.capture_render(bp, bl, np, nl, cp, cl, lp, frames, rp, frames)
const left = new Float32Array(E.memory.buffer, lp, frames).slice()   // copy before freeing/growing
const right = new Float32Array(E.memory.buffer, rp, frames).slice()
```

`node scripts/check-capture-wasm.mjs` renders `progress/capture/recorder-tune.wav`'s notes through
`capture_render` and compares them with the CLI file: currently error `-141 dB` relative and level
difference `0.0000 dB` (the limit is 0.1 dB); it also runs `capture_learn` on the recorder recording
(held, sure 0.80, root 65.05).

## Measured results (the films in `progress/capture/`)

Mean log-spectrogram difference over the same length and loudness, 64 bands 40 Hz..16 kHz, 60 dB floor:

| sound  | diff dB | rise real -> rebuilt |
|--------|---------|----------------------|
| anvil  | 0.66    | -                    |
| bell   | 1.37    | -                    |
| marimba| 0.71    | -                    |
| cello  | 4.11    | 495.0 -> 493.3 ms    |
| recorder | 4.28  | 81.3 -> 77.9 ms      |
| growl (didgeridoo) | 5.38 | 14.2 -> 9.3 ms |

The films are `-1-original.wav`, `-2-rebuilt.wav` and `-3-tune.wav` (+ `-3-tune-notes.json`, and the
body as `.body.json`). The heard-note work changes `root`/`family`/`pitch_sure` only: rendering at the
body's `root` uses pitch ratio 1, so the ten-file rebuild table below is unchanged (the same ten
bodies repeated with default `learn` give the same diffs). New held tunes: `cello-tune.wav` and `recorder-tune.wav` (+ `-notes.json`,
`-change.json`). A scale of notes 0.4 to 2 s on cello/recorder levels within 0.6 dB (cello) and
0.34 dB (recorder), with no click blocks; the tests check the same on a made-up slow-swell body
(within 2 dB), attack clamped to 30%, legato pitch glide with level carried, and vibrato (off before
250 ms, then 35 cents at 6 Hz).

### Heard note and `pitch_sure` on struck files with the note in the name

Default `learn` was run on 59 auto-struck reference files whose names carry a note (strings, harp,
harpsichord, psaltery, vibes, piano, marimba, vibraphone, bells and chimes; the 17 `Piano.*` files are
Iowa piano captures converted to 48 kHz). **Right** means within 50 cents of the named note with
octave set aside: octave naming is allowed, because a harmonic fit may sit on a subharmonic
(`Piano.ff.A4` heard A3, `EWHarp_Normal_D2` heard D3, `chimes_C4` heard C5, `chimes_D3` heard D4).
Cents are relative to the named note modulo octaves. `family` and `pitch_sure` are straight from the
body JSON.

**58 of 59 (98.3%) are within 50 cents, and no wrong note has `pitch_sure` > 0.7.** The one miss is
`Piano.ff.A6`: heard C#6 (+390.4 cents, `loudest partial`, `pitch_sure` 0.27). Its fast-decay hit
after pre-roll now learns from the hit (120 modes, rebuilt difference improved from 2.82 to 0.21 dB),
but the learned low-frequency modes split the loudness and no family accepts, so the fallback loudly
says it is a guess. Family counts: harmonic 22, one tone 19, handbell 6, marimba 3, tubular chime 3,
loudest partial 6. Accepted families give 0.73..0.95; fallbacks have 0.26..0.36. The ring gate
restores the four rows that a plain 400-cycle count would have lost (`Piano.ff.A3`,
`Strumstick_Finger_Str2_Main_Cs3_vl3_rr1`, `BKCtbss_Pizz_E0_v3_rr1`, `marimba-C4.ff`).

`one tone` is the fallback when no partial family fits: the loudest mode plus every mode within 0.04
octave of it must hold at least 0.85 of the modal loudness `w`, the next mode outside must be at least
10 dB weaker, and the frequency must be below 4.5 kHz. The family needs at least 8 learned modes (a
body that collapsed to four sparse modes, like the dense tam-tam, is not enough modal evidence).
A relaxed form also accepts a still-dominant cluster (share >= 0.42, next mode at least 2 dB weaker,
frequency below 4.5 kHz) when some structural partial-family candidate exists even below its normal
acceptance line; it catches 11 more pitched notes. `pitch_sure` rises linearly from 0.72 to 0.95 with
the cluster's share.

| file | named | heard | cents | family | pitch_sure |
|---|---|---:|---:|---|---:|
| `AltRecorder_Stac_E4_rr1_Main` | E4 | E5 | +7.5 | one tone | 0.94 |
| `BKCtbss_Pizz_B2_v1_rr1` | B2 | B3 | -12.1 | one tone | 0.80 |
| `BKCtbss_Pizz_D1_v1_rr2` | D1 | D2 | +0.3 | one tone | 0.80 |
| `BKCtbss_Pizz_E0_v3_rr1` | E0 | E1 | +4.0 | tubular chime | 0.84 |
| `BKCtbss_Pizz_Fs1_v1_rr1` | Fs1 | F#2 | -5.1 | one tone | 0.77 |
| `BKCtbss_SusVib_A1_v1_rr1` | A1 | A2 | +2.1 | one tone | 0.87 |
| `BowedPsaltery_C4_Main_LongBow_rr1` | C4 | C5 | +1.7 | harmonic | 0.89 |
| `BowedPsaltery_D5_Main_Pluck_rr1` | D5 | D6 | +1.7 | harmonic | 0.90 |
| `BowedPsaltery_E5_Main_Pluck_rr1` | E5 | E6 | -0.1 | harmonic | 0.93 |
| `EWHarp_Normal_D2_v2_RR1` | D2 | D3 | -0.3 | harmonic | 0.78 |
| `EWHarp_Normal_D4_v2_RR1` | D4 | D5 | -0.7 | handbell | 0.82 |
| `HC_Sus_C3` | C3 | C4 | +13.8 | one tone | 0.73 |
| `HC_Sus_D4` | D4 | D5 | +0.1 | one tone | 0.89 |
| `HC_Sus_D5` | D5 | D6 | -2.3 | loudest partial | 0.28 |
| `HC_Sus_Gs3` | Gs3 | G#4 | +2.3 | one tone | 0.87 |
| `Harpsi_E3` | E3 | E4 | +0.1 | harmonic | 0.88 |
| `Harpsi_E4` | E4 | E5 | +0.5 | harmonic | 0.91 |
| `Harpsichord_stop1_B4_1` | B4 | B5 | -1.8 | one tone | 0.81 |
| `Harpsichord_stop1_E2_1` | E2 | E3 | -0.2 | handbell | 0.84 |
| `KSHarp_A2_f1` | A2 | A2 | +2.7 | harmonic | 0.89 |
| `KSHarp_B1_f1` | B1 | B1 | -13.3 | harmonic | 0.91 |
| `KSHarp_B6_f1` | B6 | B6 | -15.3 | one tone | 0.77 |
| `KSHarp_D2_f1` | D2 | D2 | -1.5 | harmonic | 0.92 |
| `KSHarp_D4_mf1` | D4 | D4 | -12.9 | handbell | 0.85 |
| `KSHarp_E3_f1` | E3 | E3 | -1.3 | harmonic | 0.82 |
| `KSHarp_E5_mf1` | E5 | E5 | -12.8 | handbell | 0.83 |
| `KSHarp_F4_f1` | F4 | F4 | -0.6 | one tone | 0.81 |
| `Piano.ff.A1` | A1 | A1 | +0.9 | harmonic | 0.75 |
| `Piano.ff.A2` | A2 | A2 | +4.3 | harmonic | 0.87 |
| `Piano.ff.A3` | A3 | A3 | +6.4 | harmonic | 0.75 |
| `Piano.ff.A4` | A4 | A3 | +4.5 | harmonic | 0.77 |
| `Piano.ff.A5` | A5 | A5 | +12.1 | one tone | 0.80 |
| `Piano.ff.A6` | A6 | C#6 | +390.4 | loudest partial | 0.27 |
| `Piano.ff.C5` | C5 | C5 | +4.4 | handbell | 0.85 |
| `Piano.ff.D3` | D3 | D3 | +1.2 | harmonic | 0.80 |
| `Piano.ff.F4` | F4 | F4 | +5.0 | one tone | 0.80 |
| `Piano.mf.A1` | A1 | A1 | -0.9 | harmonic | 0.79 |
| `Piano.mf.A2` | A2 | A2 | +2.0 | harmonic | 0.91 |
| `Piano.mf.A3` | A3 | A3 | +6.4 | harmonic | 0.89 |
| `Piano.mf.A4` | A4 | A3 | +4.3 | harmonic | 0.81 |
| `Piano.mf.A5` | A5 | A5 | +5.6 | one tone | 0.85 |
| `Piano.mf.A6` | A6 | A6 | +11.0 | loudest partial | 0.27 |
| `Piano.pp.A5` | A5 | A5 | +10.5 | one tone | 0.87 |
| `Piano.pp.A6` | A6 | A6 | +11.3 | one tone | 0.73 |
| `Strumstick_Finger_Str1_Main_E2_vl2_rr1` | E2 | E3 | +1.2 | harmonic | 0.91 |
| `Strumstick_Finger_Str2_Main_Cs3_vl3_rr1` | Cs3 | C#4 | +12.1 | harmonic | 0.82 |
| `Strumstick_Finger_Str3_Main_D4_vl1_rr1` | D4 | D5 | -0.5 | handbell | 0.89 |
| `Vibes_bowed_A2_rr1_Main` | A2 | A3 | -1.0 | marimba | 0.81 |
| `Vibes_hard_A4_v2_rr1_Main` | A4 | A5 | +0.0 | one tone | 0.94 |
| `Vibes_hard_C3_v2_rr1_Main` | C3 | C4 | -1.3 | loudest partial | 0.29 |
| `Vibes_hard_E5_v2_rr1_Main` | E5 | E6 | +0.0 | one tone | 0.87 |
| `Vibes_soft_F2_v1_rr1_Main` | F2 | F3 | -12.4 | harmonic | 0.77 |
| `Vibes_soft_G3_v1_rr1_Main` | G3 | G4 | -0.1 | one tone | 0.95 |
| `bells-brass-C6.ff` | C6 | C6 | +14.1 | loudest partial | 0.26 |
| `bells-plastic-C6.ff` | C6 | C6 | +14.1 | loudest partial | 0.36 |
| `chimes_C4_ff_rr2` | C4 | C5 | -36.9 | tubular chime | 0.77 |
| `chimes_D3_ff_rr1` | D3 | D4 | +25.6 | tubular chime | 0.73 |
| `marimba-C4.ff` | C4 | C4 | +14.4 | marimba | 0.90 |
| `vibraphone-C4.ff` | C4 | C4 | +10.1 | marimba | 0.82 |

On the loud inharmonic references the new certainty stays below 0.5 (one hit each, family
`loudest partial`): Anvil_Hit1 0.26, Anvil_Hit2 0.29, Anvil_Hit3 0.27, gong_f 0.28, gong_2_f 0.27,
tamtam22.pp 0.40, bell_tree_metalscrape1 0.27, HB_1 0.28, HB_3 0.29. The relaxed one-tone rule does
not touch any of them (their cluster share, next-mode gap, frequency or lack of a partial-family
candidate fails). The chimes fit the missing-fundamental family (`chimes_C4` tubular chime 0.77,
`chimes_D3` tubular chime 0.73).

#### Before and after for the 25 formerly uncertain notes

| file | note heard | cents | before | after |
|---|---|---:|---|---|
| `AltRecorder_Stac_E4_rr1_Main` | E4 E5 | +7.5 | loudest partial 0.34 | one tone 0.94 |
| `BKCtbss_Pizz_B2_v1_rr1` | B2 B3 | -12.1 | loudest partial 0.33 | one tone 0.80 |
| `BKCtbss_Pizz_D1_v1_rr2` | D1 D2 | +0.3 | loudest partial 0.38 | one tone 0.80 |
| `BKCtbss_Pizz_Fs1_v1_rr1` | Fs1 F#2 | -5.1 | loudest partial 0.30 | one tone 0.77 |
| `BKCtbss_SusVib_A1_v1_rr1` | A1 A2 | +2.1 | loudest partial 0.33 | one tone 0.87 |
| `HC_Sus_C3` | C3 C4 | +13.8 | loudest partial 0.37 | one tone 0.73 |
| `HC_Sus_D4` | D4 D5 | +0.1 | loudest partial 0.38 | one tone 0.89 |
| `HC_Sus_D5` | D5 D6 | -2.3 | loudest partial 0.28 | loudest partial 0.28 |
| `HC_Sus_Gs3` | Gs3 G#4 | +2.3 | loudest partial 0.31 | one tone 0.87 |
| `Harpsichord_stop1_B4_1` | B4 B5 | -1.8 | loudest partial 0.29 | one tone 0.81 |
| `KSHarp_B6_f1` | B6 B6 | -15.3 | loudest partial 0.29 | one tone 0.77 |
| `KSHarp_F4_f1` | F4 F4 | -0.6 | loudest partial 0.32 | one tone 0.81 |
| `Piano.ff.A5` | A5 A5 | +12.1 | loudest partial 0.29 | one tone 0.80 |
| `Piano.ff.A6` | A6 C#6 | +390.4 | loudest partial 0.27 | loudest partial 0.27 |
| `Piano.ff.F4` | F4 F4 | +5.0 | loudest partial 0.33 | one tone 0.80 |
| `Piano.mf.A5` | A5 A5 | +5.6 | loudest partial 0.29 | one tone 0.85 |
| `Piano.mf.A6` | A6 A6 | +11.0 | loudest partial 0.27 | loudest partial 0.27 |
| `Piano.pp.A5` | A5 A5 | +10.5 | loudest partial 0.31 | one tone 0.87 |
| `Piano.pp.A6` | A6 A6 | +11.3 | loudest partial 0.28 | one tone 0.73 |
| `Vibes_hard_A4_v2_rr1_Main` | A4 A5 | +0.0 | loudest partial 0.39 | one tone 0.94 |
| `Vibes_hard_C3_v2_rr1_Main` | C3 C4 | -1.3 | loudest partial 0.29 | loudest partial 0.29 |
| `Vibes_hard_E5_v2_rr1_Main` | E5 E6 | +0.0 | loudest partial 0.38 | one tone 0.87 |
| `Vibes_soft_G3_v1_rr1_Main` | G3 G4 | -0.1 | loudest partial 0.39 | one tone 0.95 |
| `bells-brass-C6.ff` | C6 C6 | +14.1 | loudest partial 0.26 | loudest partial 0.26 |
| `bells-plastic-C6.ff` | C6 C6 | +14.1 | loudest partial 0.36 | loudest partial 0.36 |

The six still unsure are `HC_Sus_D5` (share 0.28), `Piano.ff.A6` (the miss; share 0.28), `Piano.mf.A6`
(share 0.49, next mode only 1.2 dB down), `Vibes_hard_C3` (share 0.35), `bells-brass-C6` (share 0.11)
and `bells-plastic-C6` (share 0.77 and next 10.8 dB down, but no partial-family candidate exists).
We did not lower thresholds further: lowering the cluster share toward gong_f (0.38), or dropping the
partial-family support or minimum-mode guard, would let gong_f, HB_3 or tam-tam pass, and a per-file
cutoff would be tuning to single files.



Before/after on the no-pitch references (all stay below 0.5, family `loudest partial`):

| file | before pitch_sure | after pitch_sure | after family |
|---|---:|---:|---|
| `Anvil_Hit1_v3_rr1_Mid` | 0.26 | 0.26 | loudest partial |
| `Anvil_Hit2_v3_rr1_Mid` | 0.29 | 0.29 | loudest partial |
| `Anvil_Hit3_v3_rr1_Mid` | 0.27 | 0.27 | loudest partial |
| `gong_f` | 0.28 | 0.28 | loudest partial |
| `gong_2_f` | 0.27 | 0.27 | loudest partial |
| `tamtam22.pp` | 0.40 | 0.40 | loudest partial |
| `bell_tree_metalscrape1` | 0.27 | 0.27 | loudest partial |
| `HB_1` | 0.28 | 0.28 | loudest partial |
| `HB_3` | 0.29 | 0.29 | loudest partial |

### Ring gate for dull hits

Weigh modes 0.1 s after the hit (`w'` above), take the cluster around the loudest `w'` mode, and require
`cycles' >= 275` and `level' >= -20 dB`; otherwise `pitch_sure` is capped at 0.40 (`root` and `family`
unchanged). This replaces the plain 400-cycle count that wrongly capped four ringing notes whose first
knock was louder than the note behind it.

Measured on the 45 key bodies (`cycles'` / `level'`): notes `Pizz_E0` 313.8/-5.9, `marimba-C4`
412.2/-5.6, `KSHarp_A2` 505.6/-5.1, `Pizz_B2` 539.3/-5.1, `KSHarp_B6` 1324.4/-14.7, `Strumstick_Cs3`
1855.6/-13.3, `Piano.ff.A3` 2389.3/-9.2 — all ring. Thuds `build_place_medium` 31.2/-21.9,
`sword_slide` 66.8/-23.3, `HDrumL_Hand` 80.4/-11.3, `HDrumL_Hit_v2` 61.7/-11.6, `sword_clash`
72.1/-23.2, `arrow_hit` 126.6/-13.9, `shield_block` 180.0/-24.5, `wall_crack` 234.2/-17.3,
`bone_break` 288.2/-43.3, `footstep_stone` 827.3/-35.8 — all fail one of the two gates (`wall_crack`
misses cycles, `bone_break`/`footstep_stone` miss level). `spell_shield` 382.4/-8.4 rings and may pass.

One plain-hit variant from the 251-body snapshot passes the gate: **`shield_guard-4`**
(`cycles'` 333.4, `level'` -17.1, tubular chime, `pitch_sure` 0.72). Other accepted variants that pass
are `arrow_volley-2` (343.2/-9.5), `arrow_volley-3` (11479.5/-10.0), `arrow_volley-4` (278.6/-14.0),
`arrow_volley-7` (472.1/-11.3), `build_done-3` (291.4/-9.5) and `chains` (3819.3/-12.6). On the same
snapshot `ram_hit-2` (297.3/-11.6), `ladder_fall-4` (825.6/-19.5) and `ladder_fall-8` (295.7/-9.0)
also passed; the current assets for `ram_hit-2` and `ladder_fall-4` were regenerated mid-run by the
other agent and now return fallback (`0.26`/`0.27`). The borders (275 cycles, -20 dB) stay as measured.

### `reference/real/bells-and-steel` (all ten files, default `learn`)

Mean log-spectrogram difference, same 64-band measure, before the gong work and after it; learning
took 0.96 to 6.87 s per file (at most 10 s, also through `capture.wasm`). Both gongs now learn as
`struck` (the slow-decaying dense gong_2_f used to be taken for `held`, with no modes):

| file | before dB | after dB |
|---|---:|---:|
| Anvil_Hit1_v3_rr1_Mid | 0.66 | 0.34 |
| Anvil_Hit2_v3_rr1_Mid | 1.21 | 0.55 |
| Anvil_Hit3_v3_rr1_Mid | 1.05 | 0.48 |
| bell_tree_metalscrape1 | 2.74 | 2.11 |
| chimes_C4_ff_rr2 | 1.98 | 1.64 |
| chimes_D3_ff_rr1 | 1.70 | 1.43 |
| gong_2_f | 7.66 | 3.42 |
| gong_f | 10.47 | 3.54 |
| HB_1 | 0.64 | 0.27 |
| HB_3 | 1.86 | 0.50 |

The old failure on gongs was threefold: the greedy mode picker spent all 120 modes on the loud
120-1600 Hz cluster and never reached the higher dense partials; the noise bed was cut at 0.48 s and
its 24-biquad renderer leaked/underfilled the dense part; and `gong_2_f` was classified held. The
fix keeps clear modes, learns a full-length flatness-weighted noise bed with slow rise/decay, renders
it with a 24-band STFT noise synthesizer (independent bands, Hann overlap-add), and classifies a
sound that has fallen 20 dB as struck (a decaying body, not a held tone). `tamtam22.pp.wav` likewise
improves from 6.44 to 3.58 dB.

### Drive on a struck body (measured on Anvil_Hit2, notes 69 and 60 at velocity 0.8, first 0.19 s)

| drive | first RMS dB | crest dB (drop) | centroid Hz | >2 kHz dB | whole-note RMS diff | DC | top ms |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | -19.60 | 16.63 (0) | 1140 | -10.76 | 0.00 | 0.00007 | 2.4 |
| 0.5 | -20.36 | 10.15 (-6.48) | 1156 | -10.13 | 0.07 | ~5e-11 | 2.4 |
| 0.9 | -21.14 | 7.84 (-8.79) | 1319 | -9.20 | 0.05 | ~8e-11 | 2.4 |
| 1.0 | -21.30 | 7.48 (-9.15) | 1349 | -9.05 | 0.04 | ~1e-10 | 2.4 |

Drive 0 is byte-identical to the clean render; `drive` is level matched to the clean whole note
(within 0.1 dB on `tune`, and in `note`), the strike peak stays within 10 ms, and energy above 2 kHz
rises cleanly with the control. Held bodies change their band spectrum by 6.5-12.9 dB at the 0->0.5
and 0.5->1 steps (recorder/cello tested, both `play` and `tune`). The same check on a freshly
learned Anvil_Hit2 body gives crest drops 6.31 / 9.05 dB, >2 kHz -11.38 -> -10.63 -> -9.57 dB,
whole-note level diff 0.02 dB and top 2.5 ms.

A held note at 110 Hz played at 220 Hz keeps the peaks of its learned filter at 700 / 1220 / 2550 Hz
(target 700 / 1200 / 2600, within 5%), and the played harmonics follow that filter within 3 dB - so
the vowel test reads the filter, not formants guessed from a sound whose harmonics are 220 Hz apart.

Wild sounds (`wild-1..6.wav`): every one is click-free, ends well down in its release (no full-level
cut) and has no DC offset (high-passed at 20 Hz). `wild-4` (a growl-to-bell "dragon", size 3.5, MIDI
28, mixed 0.18 toward the bell, drive 0.3) puts 66% of its energy under 250 Hz, 6.0 s long.

## Stock instruments for the engine (numbers 12..17 and 20..22)

| no. | id | control 0 | control 1 | range |
|---:|---|---|---|---|
| 12 | `lute` | `pluck`: Round..Plain..Bright | `damp`: Open..Light..Muted | E2–E5 |
| 13 | `recorder` | `air`: Pure..Breath..Breathy | `finger`: Open..Half..Closed | C4–D6 |
| 14 | `dulcimer` | `mallet`: Soft..Medium..Hard | `damp`: Open..Light..Damped | D3–D6 |
| 15 | `hurdygurdy` | `wheel`: Slow..Even..Fast | `buzz`: Quiet..Light..Buzzing | G2–D5 |
| 16 | `shawm` | `reed`: Soft..Plain..Hard | `breath`: Calm..Even..Pressed | D3–D6 |
| 17 | `bells` | `strike`: Soft..Plain..Hard | `size`: Small..Medium..Large | D3–D6 |
| 20 | `cello` | `bow`: Soft..Even..Pressed | `vibrato`: Still..Light..Vibrato | C2–A4 |
| 21 | `greatbell` | `strike`: Soft..Plain..Hard | `size`: Small..Medium..Large | D2–D4 |
| 22 | `growl` | `dirt`: Clean..Plain..Filthy | `throat`: Deep..Plain..Open | D1–D3 |

`sinew/capture/stock.blood` carries these as compact JSON constants in the package (no files read at
run time), 4 bodies per instrument except growl (its one growl/didgeridoo body plays the whole range),
nearest body by pitch cross-faded to its neighbour. Entry point for the engine:

```blood
pub struct StockNote { pub at: f64, pub dur: f64, pub midi: f32, pub vel: f32 }
pub struct StockControls { pub c0: f32, pub c1: f32 }   // 0..1, 0.5 is the plain middle

pub fn stock_frames(instrument: u64, notes: [StockNote], controls: StockControls) -> u64
pub fn stock_render(instrument: u64, notes: [StockNote], controls: StockControls, seed: u64,
                    mut left: [f32], mut right: [f32]) -> u64   // frames written, 48 kHz stereo

// The stock body bank itself (no second copy needed in the engine):
pub fn stock_roots(instrument: u64) -> Vec<f64>          // root notes in body-index order; empty if none
pub fn stock_body_json(instrument: u64, idx: u64) -> str // body JSON text; "" when it does not exist
```

`stock_roots` and `stock_body_json` cover instruments 12–17 and 20–22 (growl 22 has one body;
the others have four each). `stock_body_json` returns the same raw JSON string `stock_render` parses
for that body, so `Body.from_json(stock_body_json(inst, idx))` is the body used in the mix, and
`stock_roots(inst)[idx]` is its root. Out-of-range indexes and unknown instruments give an empty
string / empty list.

Lute, dulcimer, bells and greatbell ring freely after `at`; recorder, hurdy-gurdy, shawm, cello and
growl play a line (legato-joined by `capture.tune`) and chords as separate voices. Same `seed` gives
the same bytes; two equal notes in a row differ slightly (a seeded level difference under 1 dB and
strike place). Defaults `c0 = c1 = 0.5` are neutral to the learned recording.

* Dulcimer notes are swelled by `1 - exp(-(t/tau)^2)` with tau 7 / 4 / 1.5 ms at mallet 0 / 0.5 / 1;
  lute with tau 4 / 2.5 / 1 ms at pluck 0 / 0.5 / 1. For dulcimer at mallet 0..0.5 the first 10 ms
  are a two-pole 2.5 kHz low-passed copy (crossfading to the full note over 10..18 ms), which takes
  the harpsichord quill click out: first-10-ms >6 kHz vs <6 kHz is -32.1 dB at mallet 0 and -21.8 dB
  at 0.5 (then -2.2 dB at mallet 1). First-2-ms RMS at control 0 / 0.5 / 1: dulcimer -55.0 / -42.8 /
  -20.6 dB, lute -48.9 / -38.7 / -28.8 dB.
* Hurdy-gurdy and shawm use a fresh 60 ms attack after a rest (joined notes carry on); ears like rise
  after a rest is 49 ms (hurdy-gurdy) and 32 ms (shawm).
* Greatbell is the VCSL Hand Chimes C3 bell transposed to four bodies (MIDI 38, 45, 54, 62), so its
  hum tone is the written note; it rings freely: at D3 the RMS is -24.7 dB early, -36.6 dB at 6 s,
  -43.3 dB at 8 s (whole note 11.6 s).

Bodies and sources (all CC0, in `reference/real/SOURCES.json`):

| no. | instrument | bodies (MIDI pitch) | source recordings |
|---:|---|---|---|
| 12 | lute | 37.99, 45.03, 61.88, 75.89 | VCSL Concert Harp KSHarp D2, A2, D4, E5 (gut-like plucked strings) |
| 13 | recorder | 62.05, 64.92, 75.98, 86.03 | VCSL Tenor D3, Alto F3, Alto E4, Soprano D5 |
| 14 | dulcimer | 52.13, 64.05, 76.04, 83.04 | VCSL Italian Harpsichord stop1 E2, E3, E4, B4 (plucked/struck strings hidden under the swell) |
| 15 | hurdy-gurdy | 45.02, 53.00, 56.00, 72.00 | VSCO-2-CE Solo Contrabass SusVib A1, Cello susvib F2, Solo Contrabass G#2, Violin susVib C4 |
| 16 | shawm | 47.99, 62.00, 76.00, 82.12 | VSCO-2-CE Bassoon Sus C2, Oboe Sus D3, VCSL Renaissance Organ Full E4, A#4 |
| 17 | bells | 60.12, 68.02, 74.00, 85.97 | VCSL Hand Chimes C3, G#3, D4, D5 |
| 20 | cello | 36.00, 50.02, 60.00, 67.01 | VSCO-2-CE Cello Section susvib C1 (C2), D2 (D3, the cello body), C3 (C4), G3 (G4) |
| 21 | greatbell | 38, 45, 54, 62 | VCSL Hand Chimes C3 transposed down to D2, A2, F#3, D4 |
| 22 | growl | 36.97 | VCSL Didgeridoo Sus2 (the growl film body) |

Measured with CLI `stock`; `ears like far` against each real recording; octave-band differences between
control values 0 / 0.5 / 1 on a middle note:

* **Tuning / level / clicks**: max pitch error lute 1c, recorder 0c, dulcimer 3c, hurdy-gurdy 4c,
  shawm 2c, bells 0c, cello 6c (default light vibrato; 0c still), greatbell 1c, growl 3c.
  Level spread across five pitches: lute 0.98 dB, recorder 1.32, dulcimer 0.41, hurdy-gurdy 0.95,
  shawm 0.32, bells 2.19, cello 0.75, greatbell 0.30, growl 0.45. No clicks, no DC.
* **`ears like far`** (real vs stock): lute 5.2, 5.4, 3.2, 4.6; recorder 3.8, 3.5, 4.0, 2.5;
  dulcimer 3.2, 3.5, 3.1, 3.7; hurdy-gurdy 4.8, 4.5, 5.1, 4.9; shawm 3.2, 4.0, 2.2, 3.0;
  bells 3.0, 2.9, 2.6, 4.2; cello 5.0, 5.1, 4.4, 5.0; greatbell at the source pitch 60.12 vs
  Hand Chimes C3 2.7; growl at 36.97 4.5 — all under 6.
* **Control octave-band differences, 0→0.5 / 0.5→1 dB**: lute c0 5.7/7.8 c1 4.5/14.2;
  recorder c0 25.3/9.8 c1 4.6/4.7; dulcimer c0 9.8/9.1 c1 6.1/19.9; hurdy-gurdy c0 8.3/7.2
  c1 8.1/7.0; shawm c0 5.8/5.9 c1 17.8/10.1; bells c0 4.5/6.3 c1 51.6/6.9; cello c0 8.5/7.0
  c1 5.1/4.3; greatbell c0 7.3/10.5 c1 19.0/58.7; growl c0 18.4/18.6 c1 8.5/10.2.
  Directions: pluck/mallet/strike/reed/wheel/bow/dirt brighten; damp shortens the ring; finger
  closed darkens; buzz/dirt raise upper partials; vibrato moves the pitch (still=0c, light~8c,
  full~32c) and warms the tone; throat opens from deep/dark to bright/open; bell size small→large
  lowers the pitch and lengthens the ring.
* `progress/capture/stock-NAME.wav` (+ `-notes.json`) are the scale-and-chord checks for all nine
  (`capture_cli stock NAME NOTES.json -o OUT.wav [--c0 V --c1 V --seed N]`), click-free, DC-free.
* **Drive on struck stock bodies:** `lute`, `dulcimer`, `bells` and `greatbell` use `drive` at the
  high end of their first control (`pluck`, `mallet`, `strike`). Their bodies keep the old high-mode
  drive path (recognised by the stock body names), and the held stock bodies (`recorder`,
  `hurdy-gurdy`, `shawm`, `cello`, `growl`) keep their old source-side drive, so all nine stock
  renders are unchanged to the byte / within 0.5 dB per band (81 control-grid renders checked);
  learned bodies use the new finished-note dirt waveshaper above.

## Weak and unverified

* **Gongs and tam-tams** are now learned as struck with a dense full-length noise bed: `gong_f.wav`
  3.54 dB, `gong_2_f.wav` 3.42 dB, `tamtam22.pp.wav` 3.58 dB (all under 4 dB, see the table above).
  Their partials still beat/glide somewhat over a long ring; the noise bed follows the band energy
  and swell/decay, not each individual beat.
* The heard-note fitter is tuned on the 59-note table above. It openly misses `Piano.ff.A6` (very
  fast, noisy high-piano hit: low modes dominate the loudness weighting) and anything whose pitch
  class needs a family not listed. `one tone` resolves 19 of the 25 former low-certainty notes; six
  stay `loudest partial` (five right pitch classes, one miss) with low `pitch_sure` (0.26-0.36), which
  is the intended guess signal. Real anvils, gongs, tam-tam, bell tree and HB_1/HB_3 stay under 0.5;
  sparse synthetic anvils can look like a marimba pair unless they carry enough inharmonic partials,
  so the marimba fit needs 65% loudness coverage and a score of 0.65. Held bodies still use the older
  partial-family judge for `pitch_sure` and have no `family` field.
* **Real singing voices were not verified and there is no choir tune.** Item 3 (the voice) was left
  out by the coordinator's message (Bloodshot's formant voice was not touched), and the earlier
  public-domain "voice" files were pure sine test tones, so the held "growl" film uses a CC0 VCSL
  didgeridoo.
* The laws (size/material/hardness/place/tension/drive) are tuned by ear and by the tests here, not
  against a measured physics bench. The held line synthesis is one continuous source + tube per
  phrase; chords of held bodies are treated as separate fresh phrases summed together.
* The `sure` value mixes kind confidence with the one-sound check; treat values below 0.55 as a
  guess, as the CLI says.
