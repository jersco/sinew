# foundry — wild sounds for the game

Pure Blood package (`caps: []`, no FFI, no engine dependency). Patches are JSON; every sound is
exciter → body → laws → gain/pan, then dirt, space, the dark stage (optional) and a loudness master. Nothing is sampled and there are no wavetables.

## Command line

```sh
foundry_cli render PATCH.json -o FILE.wav [--seed N] [--vary X] [--stats] [--dry]
foundry_cli check PATCH.json
foundry_cli report PATCH.json [PATCH.json ...] [--seed N] [--vary X] [--dry]
foundry_cli pack PACK.json -o OUTDIR [--no-ogg] [--force]
```

- `--seed N` overrides the patch's `seed`; `--vary X` (0..1) scales how much the seed moves the sound
  (detunes, timings, bounce, throat phase, grain rate…). Same patch + seed + vary → same bytes.
- `--dry` renders a spell without its tail (`NAME_dry.wav`); the magic tail rules are waived for it.
- Output is 48 kHz stereo 24-bit PCM WAV.
- `--stats` prints render time, real-time factor and each layer's exciter/body RMS and peak.
- `report` prints one line of JSON per patch: loudness and target, peak, peak time, clicks, bands
  (<60, 60–250, 250–2k, 2–6k, >6k %), centroid, 1–5 kHz share, 2–8 kHz share (`crack`), 80–200 Hz share
  (`earth`), 30–90 Hz share (`sub_body`), crest factor of the first 150 ms (`crest150`), level of the first
  60 ms against the peak (`head_db`), 200 Hz high-pass loss, stereo correlation (whole and tail from
  0.3 s), side level in the first 50 ms and below 120 Hz, end level, DC, time to fall 60 dB, tail level
  0.10–0.25 s after the hit, tail under 180 Hz after 0.15 s, and `violations`; exit status 1 when any
  rule breaks.

- `pack` makes the game's sound folder from `PACK.json` (the Foundry's own is `sinew/foundry/pack.json`):
  every sound's canonical render, its variation renders (the seeds listed in the pack are the ones that passed
  the rules), and `NAME_dry.wav` for spells. Each render is checked against the rules; a break is printed and
  the exit status is 1. WAVs go to `OUTDIR`, an OGG (Vorbis, stereo; libvorbis when ffmpeg has it, otherwise
  ffmpeg's own Vorbis encoder) is written beside every WAV when ffmpeg is on the PATH, and `manifest.json` is
  written in the shape Studio reads (`sinew/assets/sounds/manifest.json`): `version`, `generator`, `sets` in
  SOUNDS.md order and `sounds` sorted by set then name, each with `name`, `title`, `set`, `files`, `length`,
  `loudness` (LUFS), `peak`, `seed`, `source`, `licence`, `dry` for spells and `loop_points` for loops.
  `OUTDIR/.pack-cache.tsv` remembers what each file was rendered from (patch checksum, seed, vary, dry,
  loudness, seconds), so a second run renders only what changed; `--force` renders everything.
  `sinew/assets/sounds` is the pack's output: 52 sounds, 267 WAVs, 267 OGGs, 344 MB.

Build from `sinew/` (once the workspace check is clean):

```sh
export PATH=/Users/jeremysco/Code/vein:/Users/jeremysco/.blood/bin:$PATH
blood build foundry_cli.main -o ../foundry_cli
blood test foundry
```

## Patch

```json
{
  "name": "sword_clash", "seconds": 0.8, "seed": 11, "lufs": -20.0,
  "layers": [
    { "at": 0.0, "gain": 0.95, "pan": -0.28,
      "exciter": { "type": "strike", "hardness": 0.97, "velocity": 2.2, "mass": 0.22, "bounces": 0 },
      "body": { "type": "modes", "shape": "plate", "material": "steel", "hz": 1174.66, "modes": 30, "damp": 3.0 },
      "laws": { "mass": [[0, 1], [0.4, 4]] } }
  ],
  "space": { "distance": 0, "room": 0.24, "width": 1.1 }
}
```

- Every number may be a constant or a curve `[[second, value], ...]` (linear between points).
  Layer values run in layer-local seconds from `at`; `space` runs in patch seconds.
- `seconds` 0.5..30. `lufs` is the loudness target (default −20, range −45..−5).
- Optional top-level fields: `set` (`""` or `fight`, `magic`, `creatures`, `building`, `city`, `nature`,
  `music`; selects which rules apply), `heavy` (true allows weight under 150 Hz in a fight sound), `loop`
  (true: no end fade, the file loops — rendered 1.5 s longer and `loopify` folds the continuation back
  onto the head, `st[i] += st[n+i]`, so the seam matches and the start is not faded; `loop_xfade` uses a
  crossfade instead, `st[i]·sin + st[n+i]·cos` over the first 1.5 s, for steady beds), `class` (`"pass"`:
  a sound that goes by, like `riders`, checked by its own rule), `dirt` and `dirt_clean` (0..4, the dirt
  law on the whole mix, see below), `lowpass` (200..12000 Hz: a steep 4-pole top cut on the whole mix after
  the dirt, before space; 0 or absent leaves it alone), `loop_xfade` (with `loop`: the loop is made by an
  equal-power crossfade of the head with the continuation instead of folding the continuation onto the head
  — for beds that are steady from sample zero), `dark` (the dark stage, see below).
- Unknown fields and ill-typed values are errors that give line, column and the field's name.
- Layers: `at` (seconds, ≥ 0 and < seconds), `gain` (linear, curve allowed), `pan` (−1..1, curve
  allowed, equal-power), `vary_at` (0..1: how far `vary` may move the start, up to 1 s), `raw` (true:
  this layer skips the bus dirt), `exciter` (required), `body` (optional; without it the exciter's own
  signal is heard), `laws` (optional). `laws.dirt` (0..1.5) dirties that layer through the same law.

### Exciters

| type | fields (defaults) | physics |
|---|---|---|
| `strike` | `mass` 1 kg, `velocity` 3 m/s, `hardness` 0..1 = 0.6, `restitution` 0.5, `bounces` 0..12 = 0 | Hertz contact `F = K x^1.5` with K = 1e6·1000^hardness, gravity and restitution: later bounces come closer together. Output is force / (mass·velocity) (impulse area = 1+e). |
| `scrape` | `speed` 0.8 m/s, `pressure` 0.5, `roughness` 0.45, `stiffness` 900 N/m, `mass` 0.002 kg | Stick-slip: a spring drags a mass over a noisy rough surface; static/kinetic friction. Force is low-passed at 1.6 kHz (contact compliance) and zero-mean. |
| `blast` | `power` 0.9, `decay` 0.12 s, `ground` 0.6, `fire` 0.35, `crackle` 0.5 | Friedlander wave `(1−τ)e^−τ`, crack noise, mid roar, five ground modes (31/45/66/98/132 Hz) driven by the pressure lobe squared, sub rumble and turbulent fire. |
| `flow` | `speed` 20 m/s, `size` 0.004 m, `turbulence` 0.4, `tone` 0.5 | Strouhal shedding at f = 0.2·speed/size: band-pass noise at f (Q from `tone`) plus a broader turbulence band and air hiss. |
| `grit` | `density` 200 /s, `size` 0.01 m (grain f0 = 40/size Hz), `spread` 1.0 (octaves), `decay` 0.35 s, `tone` 0.6 | PhISEM-like: Poisson grains whose rate and loudness run down, each a short decaying sine/noise mix. |
| `throat` | `pressure` 0.5, `pitch` 110 Hz, `growl` 0.25 | Two-mass vocal folds (two masses 0.15/0.06 g, springs, coupling, collision damping), driven by lung pressure with Bernoulli-area gate. Output is flow derivative dU/dt. Audible from pressure ≈ 0.35; periodic to ≈ 1.2; `growl` adds half-pitch forcing and asymmetric collision → subharmonics/chaos. |
| `bubbles` | `size` 0.005 m, `density` 60 /s, `decay` 0.6 s, `rise` 0.4, `spread` 1.0 | Minnaert bubbles: radius log-uniform around `size`, f = 3.283/radius at the surface, rising toward it with f = f_s·(1 + depth/10.3)^(5/6); decay in cycles. |

### Bodies

| type | fields (defaults) | physics |
|---|---|---|
| `modes` | `shape` plate (`bar`, `plate`, `bell`, `shell`, `membrane`), `material` wood (`steel`, `bronze`, `wood`, `bone`, `stone`, `glass`, `ice`, `flesh`), `size` 0.5 m, `hz` 0 (overrides f1), `modes` 32 (1..200), `damp` 1, `bend` 0, `bend_fall` 0.06 s | Modal resonator bank. `bend` > 0 bends every mode up at the attack (tension jump) and lets it fall back over `bend_fall`; the attack ramp is ≥ 20 ms so the glide never becomes AM ripple. f1 = k_shape·v_material/size when `hz` is 0 (bar 0.2, plate 0.12, bell 0.1, shell 0.3, membrane 1.2). Material sets wave speed and t60(f) = t60₁ₖ·(1000/f)^p. Gains normalised (Σg² = 16). Modes above 19 kHz are silent. Bell and shell modes are doublets. |
| `plate` | `material` bronze, `size` 0.8, `hz` 0, `modes` 40, `damp` 1, `couple` 0.5 | Modal plate whose lowest modes are squared and fed into the higher modes (`feed = min(nl·lowsum², 1500)`): a hard hit blooms bright after the strike; soft hits barely couple. |
| `string` | `hz` 220, `damp` 0.5, `decay` 2 s, `stiff` 0.15, `bend` 0, `bend_fall` 0.08 s | Waveguide string: linear-interpolated delay tuned by phase delay, one-pole loop lowpass, dispersion allpass, leaky DC block. `bend` jumps the pitch up at the pluck (tension jump, 22 ms attack ramp) and falls back — the funky “bwow” with the `tension` law and a `couple`d wah tube. |
| `tube` | `length` 0.17 m, `open` 0.5, `throat` 0.5, `at` 0.5, `narrow` 0.25, `glottis` 0.85, `lip` 0.82, `wah` 0, `wah_hz` 4 | Kelly-Lochbaum tract, one section per sample (c/(2·48k) = 3.6 mm). Area profile = throat cavity · mouth flare · moving constriction. `wah` (0..1) swings the mouth opening sinusoidally at `wah_hz`, moving the formants like a vowel. Radiation: output is a 2-pole 3 kHz lowpassed lip pressure plus part of its derivative. |
| `crack` | `material` stone, `shape` bar, `size` 0.5, `hz` 0, `modes` 28, `damp` 1, `breaks` 4, `every` 0.25 s, `force` 0.7 | Modal body that breaks: at each break ~55% of modes jump ×1.22..1.97 (damping follows t60 ∝ f^−p) and a short smooth noise burst (low-passed at ~2.3 kHz) re-excites the body. |

Modal bodies (`modes`, `plate`, `crack`) are driven by the exciter's force and output modal velocity
(scaled difference), so a contact pulse's slow push does not radiate as a sub thump. Continuous exciters
(`scrape`, `flow`, `grit`, `throat`, `bubbles`) are normalised to RMS 1 before a body; impulses
(`strike`, `blast`) keep force units. `string`/`tube` scales live in `body_scale`.

### Laws

| key | effect |
|---|---|
| `mass` | mass multiplier: modal f × 1/√mass, damping unchanged; string f × 1/√mass; throat pitch × 1/√mass. |
| `size` | length multiplier: modal/string f × 1/size (ring time follows via material); tube length × size; flow blade size, grit grain size, bubble radius × size. |
| `tension` | tension multiplier: modal/string/throat f × √tension. |
| `time` | time-warp of damping: modal and string damping × time. Negative values are negative damping: the sound swells out of nothing before a blow then rings forward when it turns positive. |
| `morph` | `{ "to": "<material>", "amount": 0..1 }`: modal/plate/crack modes slide (in log-frequency and log-damping) from the body's material to `to`. |
| `couple` | `{ "amount": curve, "body": {...} }`: the layer's body output (normalised) drives a second body; its output is added × amount. |
| `dirt` | 0..1.5: the layer goes through the dirt law (below) before the mix; `0` or absent leaves it clean. |

### Dirt (`dirt.blood`)

A physical cause, not a colour: a lopsided stop — the skin, string or plate hits something on one side
and stops unevenly — plus a loose rivet that rattles when the hit is loud.

- `dirt_curve(u, D, bias)` = `tanh(D·u + bias)` over the peak-normalised signal, with the small-signal
  gain normalised back to 1. With `D = 1 + 7·amount` and `bias = 0.45` it clips the positive side
  early and lets the negative side through: the waveform becomes lopsided.
- `apply_dirt` splits the signal at ~2.6 kHz (4-pole low-pass), saturates the low part as above, blends
  `(1−w)·low + w·sat` (`w = amount/1.5`, capped at 1), blocks DC at 18 Hz, adds a post low-pass at
  6.5 kHz, and rolls the high part off by `1 − 0.5·w` into a 5.2 kHz low-pass. The loose rivet is a
  1.9 kHz / 140 Hz resonator bank rung by `max(0, u − 0.5)`.
- More dirt → more harmonics (odd and even: the bias breaks half-wave symmetry) → energy above 8 kHz
  grows, but by under 3 dB at any amount (the high-rolloff and the 6.5 kHz post low-pass keep it from
  fizzing), and the 48 kHz render has no aliased tones (the law is applied at 48 kHz to band-limited
  material and checked in `dirt.blood`'s tests).
- Layer-level dirt is applied before the mix (so it feeds the space too); bus-level `dirt` is applied to
  the summed dry mix before space; `raw: true` layers skip the bus dirt; `dirt_clean` blends the clean
  mix back in at the bus (`0` = fully dirtied, `4` ≈ clean).
- `dirt.blood`'s tests check: more dirt raises the harmonic count (odd and even), energy above 8 kHz
  grows monotonically, each step by under 3 dB, and a loud tone above the driven band passes almost
  untouched with no fold-back line at 48 kHz.

### Dark stage (`dark.blood`)

For the “Darker” direction: spells keep their shape but are played slower and deeper, pushed through the
dirt curve, and sat on a low D1 (36.71 Hz) body. `dark` is all optional numbers:

| field | default | effect |
|---|---|---|
| `speed` | 1.0 | playback rate at the start (e.g. 0.72 = 28 % slower, a fifth down at 0.667) |
| `sink` | 0.0236 | the rate keeps deepening linearly over 1.2 s from `speed` down to `speed·(1−sink)` — up to 40 cents |
| `drive` | 0 | dirt drive on the low band (45–1300 Hz), `dirt_curve(low, drive, 0.25)`; the low band is 12 Hz DC-blocked |
| `clean` | 0 | blends the clean low band back in before mixing |
| `top` | 0.35 | gain of the high band (1400–7000 Hz) over the driven low band |
| `waver` / `waver_depth` | 0 / 0 | amplitude wobble `1 + depth·sin(2π·waver·t)` |
| `sub` / `sub_fall` | 0 / 0.9 | level and decay of a D1 sine `(1 − e^(−t/0.01))·e^(−t/sub_fall)` under the sound |

Then a 6 kHz low-pass and 30 Hz high-pass. When `speed < 1` the sound is resampled at its new length
(`dark_length` adds the sink time). `DarkCfg.none()` has `waver_depth` 0 so a patch without a `dark`
block never enters the stage. Dry spell renders (`--dry`) skip both the tail and the dark stage: they
are the spell's own body as it was before.

### Space and master

- `distance` (m): delay d/343 s, air lowpass 22k/(1+d/20), one ground reflection (1.55× the direct delay
  + 11 ms, lowpassed 1.1 kHz, gains with distance), 1/(1+0.055 d) attenuation.
- `room` (0..1.5): 4-line feedback delay network (821/997/1151/1297 samples, Hadamard mix, damped loops,
  two allpass diffusers); wet level = room, loop decay = 0.30 + 0.52·room.
- **Spell tail** (`tail.blood`; on when `decay` > 0.05, built for `magic` and `building` tails):
  - `predelay` 0.04 s (the tail starts 30–60 ms after the hit), `decay` seconds to fall 60 dB (2–4 s).
  - Four delay walls (1499/1801/2053/2371 samples, 1.15× loop high-passed at 180 Hz and low-passed at
    3200 Hz) with slow linear drift (`drift` 0..1) for chorus; Hadamard feedback.
  - `shimmer` 0..1: a granular octave-up shifter inside the loop fed by 0.45·input + 0.9·wet (echoes
    climb an octave).
  - `resonance` 0..1: a bank of resonators at `notes[]` (default D4 A4 D5 E5 A5; right channel slightly
    detuned), so the tail sings in D dorian; `mix` scales the wet level.
  - `sour` 0..1 (default 0.6): each resonator is a pair detuned a few cents apart, so the tail beats
    slowly instead of ringing as a straight sine.
  - Output is high-passed 4th-order at 300 Hz (nothing under 180 Hz in the tail); it darkens as it decays
    because the loop low-passes every pass.
- `width` (0..8): mid/side scaling (0 mono … 1 unchanged … >1 wider), evaluated at the patch midpoint.
  The side signal is high-passed at 150 Hz and its envelope is 0 for the first 50 ms of every
  `seconds` period (`apply_space_loop` repeats the envelope for loops) and reaches `width` by 150 ms, so
  the first 50 ms and everything under 120 Hz stay in the middle.
- `vary` on modal bodies moves all modes coherently (one detune of up to ±4 % × vary), so a variation
  stays in tune with itself; `vary_at` lets a layer's start move with the seed.
- Master: 0.35 ms fade-in (none for loops), cubic taper over the last 0.15 s (guarantees end < −60 dBFS),
  then `master_loud` (or `master_loud_loop` with `loopify` for loops): peak-normalise, iterate gain toward
  `lufs` (BS.1770 K-weighted gated integrated loudness, 400 ms blocks/75 % overlap) with a 4 ms look-ahead
  limiter at −1.5 dBFS sample ceiling, then an inter-sample (true) peak guard: a 4× windowed-sinc
  estimate around waveform peaks, and when it passes −1 dBFS the ceiling is tightened and the sound is
  converged again. The rule ceiling is sample peak ≤ −1 dBFS.

### Rules checked by `report`

- Loudness within ±1 LU of the target; sample peak ≤ 0.8915 (−1 dBFS); no clicks (per 10 ms block, the
  largest second difference of the mono mean against 14× the block RMS, the same test as
  `ears/measure.py`, aligned to the same samples); end below −60 dBFS (not for loops); DC ≤ 0.01.
- Lost through a 200 Hz high-pass: at most 12 dB (15 dB for `blast` and `great_blow`).
- Fight, not heavy (not `arrow_volley`, not `class: pass`): ≤ 0.8 s; peak time ≤ 0.05 s (cuts `sword_flesh`, `sword_flesh_heavy` ≤ 0.16 s, `arrow_fly` ≤ 0.28 s); under 60 Hz ≤ 8 % (sub weight is for great blows, blasts and building).
- `arrow_volley`: 2.5..4 s, under 60 Hz ≤ 8 %.
- Fight, `"class": "pass"` (`riders`): 2–3 s, 80–200 Hz (`earth`) ≥ 15 %, under 60 Hz ≤ 10 % (no peak-time
  rule).
- Building: tail correlation 0.42..0.87, first 50 ms side ≤ −40 dB, side below 120 Hz ≤ −28 dB.
- Magic, wet: tail correlation 0.17..0.63, first 50 ms side ≤ −40 dB, side below 120 Hz ≤ −28 dB,
  falls 60 dB in 1.8..5.0 s, tail at 0.10–0.25 s after the hit at least 9 dB under the hit (both waived
  for loops), tail under 180 Hz after 0.15 s ≤ 6 % of the tail's energy (waived for loops and for
  dark-stage spells, where the tail is allowed to be low), centroid 400–1200 Hz, 30–90 Hz (`sub_body`)
  ≥ 6 %.
- Dark stage (`speed < 0.999` or `drive > 0.001`): the tail may fall 60 dB over 1.8–6.0 s (2–5 s
  without) and may sit as little as 1 dB under the hit at 0.10–0.25 s (9 dB without) — the owner's dark
  sketch hangs; and the tail is allowed to carry the low D1 body (the under-180 Hz tail rule is waived).
- Every sound (all sets): crest factor of the first 150 ms ≥ 9 dB; the first 60 ms reach ≥ −12 dB of the
  peak. Build-ups (`summon`, `spell_curse`, `dead_rise`, `build_upgrade`) only need ≥ −30 dB in 60 ms.
  `wolf` (a pure howl swelling out of nothing) is exempt from both; cuts and `arrow_fly` are exempt from
  the first-60-ms rule (a cut has its whoosh before the hit, a flying arrow peaks mid-air).
- Beds (`set` creatures, city or nature, and `loop` true): the loop lasts at least 20 s.
- `spell_lightning` (wet): under 60 Hz ≤ 26 % (mend 2: was 56 %), 2–8 kHz crack ≥ 12 %.
- `gore` ≥ 10 % over 2 kHz; `great_blow` 1–5 kHz ≥ 12 % (mail and leather) and > 6 kHz ≤ 5 % (tamed).
  (The first film's `sword_clash` mends — centroid 3.5–6 kHz, ≥ 35 % over 2 kHz, ≥ 10 % over 6 kHz — were
  removed: the owner's new sketch `clash("B")` is a dark blade with its low body, centroid about 0.9 kHz.)

## Fight from the sketches, the wolf, and places (this turn)

### New building blocks (`blade.blood`)

- **Exciters**: `chatter` (count, spread, width: edge contacts 0.1..8 ms apart as Hanning pulses, area 1),
  `rub` (dur, f0, f1, slip, slip_depth, q, attack: a slip through a moving resonance — a blade or door
  scrape), `whoosh` (center, width, f0, f1, q, am_hz, am_depth: a passing band of air), `noise` (lo, hi,
  order 1..4 biquads, attack, tau, tau2, mix2, gate_hz, gate, norm: filtered noise burst or bed),
  `pops` (count, dur, lo, hi, len_lo/hi, fall_lo/hi, fall_tau, decay, amp_tau: Poisson chirped wet pops),
  `partials` (list of `[hz, amp, tau]`, attack, detune, random_phase, norm: damped partials — clangs,
  wood, bells, hooting), `thump` (hz constant or curve, drop, drop_tau, tau, rise, am_hz/am_depth,
  buzz_hz/buzz_depth, vary_pitch, norm: a damped sine with pitch drop or glide, waver or smooth buzz).
- **Body `blade`** (f1, damp, modes, lo, hi, peak, twist, pair_lo/hi, fast, slow, fast_mix, slow_mix,
  second, second_lo/hi, second_damp, norm): steel bar held at one end — bending modes
  `f1·((k+.5)/1.5)²` and twisting modes `f1·twist·k`, each mode a close pair (f and f·(1+0.0008..0.003)),
  each with a fast decay (0.16·tau, 86 %) and a slow one (tau, 14 %, tau = damp·(1100/f)^.4), a second
  blade at ×1.12..1.24 pitch and ×0.8 damp mixed at `second`, coherent pitch shift with `vary` (±6.6 % at
  vary 0.6), peak-normalised.
- **Layer/space extensions**: per-layer `dur`, `distance`, `send`, `skip_dirt`; a separate room-send bus
  so distant events are softer, duller and have more room; `space.room_decay` for the room T60.

### Fight sounds (10 patches; each has canonical + 8 variations in the pack, seeds
`1137 1274 1411 1548 1685 1822 2096 2370`, vary 0.6)

Every layer is the owner's sketch translated: chatter contacts into the blade, crack noise, rub scrape,
the clang/partials, two thumps, and the dirt stage (`dirt` from the sketch's drive: B 0.136, C 0.371,
clean 0.389; cuts B 0.171 / C 0.343, clean 0.333; bow 0.043; wood 0.114 clean 0.667; body 0.2 clean 0.333).
`great_blow` adds the original great_blow layers at ×0.28 (behind the dirt stage), the C low thumps at
0.65× tau and the gated low layer at gain 0.16, so the heavy landing stays, crest ≥ 9 at −16 LUFS and
`band15` ≥ 12 %. `sword_slide` keeps its four scrape/grit/flow slide layers and gets the clash B blade.
`arrow_volley` schedules 12 bow shots, 12 flies and 14 impacts (1/3 wood, 2/3 flesh, each with a small
84 Hz earth thump) over 3.6 s. `arrow_hit` and `arrow_flesh` carry tiny clean high ticks (`skip_dirt`)
for the 5–10 kHz share.

Measured against the sketch mean over 6 seeds (`progress/foundry/tools/check_fight.py`, bands 20–120,
120–350, 350–1k, 1–2.5k, 2.5–5k, 5–10k):

| patch | sketch | max abs band diff over canon + 8 var | t20 / sketch | canon centroid (Hz) | pitch spread (centroid) | peak dBFS / LUFS |
|---|---|---|---|---|---|---|
| `sword_clash` | clash B | 4.54 dB | 0.83..0.95 | 620 | 23.7 % | 0.77 / −20.0 |
| `great_blow` | clash C (+ landing) | 4.01 dB | 0.69..0.83 | 436 | 16.7 % | 0.84 / −16.0 |
| `sword_flesh` | cut B | 3.19 dB | 0.93..1.17 | 488 | 21.7 % | 0.55 / −20.0 |
| `sword_flesh_heavy` | cut C | 2.83 dB | 0.88..1.12 | 420 | 23.0 % | 0.57 / −20.0 |
| `bow_shot` | bow | 3.64 dB | 0.91..1.10 | 251 | 17.3 % | 0.60 / −20.0 |
| `arrow_fly` | fly | 2.55 dB | 0.94..1.01 | 3613 | 9.1 % | 0.45 / −20.0 |
| `arrow_hit` | wood | 3.74 dB | 0.84..0.95 | 263 | 8.6 % | 0.80 / −20.0 |
| `arrow_flesh` | body | 3.75 dB | 0.87..1.11 | 323 | 13.4 % | 0.71 / −20.0 |
| `arrow_volley` | volley | 3.02 dB | 0.90..0.92 | 388 | 3.7 % | 0.65 / −20.0 |
| `sword_slide` | slide + clash B blade | — | 0.212 s | 396 | — | 0.64 / −20.0 |

All canon + 8 variations pass `report` (0 clicks). The blade body itself is unit-tested for contact
energy and two-stage ring (still ringing at 0.5 s). `great_blow`'s alternative band diffs vs clash C are
canonical `[+1.06,+1.47,+0.66,-3.21,-2.41,+3.27]` dB.

### Wolf

`wolf` is now three pure howl voices (`thump` with Hz curves) — a main F4→A4→B♭4 howl swelling in over
0.38 s, a second sharp voice and a low shadow — holding with slow waver (AM 2.7–4.3 Hz) and falling at the
end; no throat formants, no low sub, no dirt; room 0.16 with T60 1.6 s. Real `wolf-howls.wav` vs ours
(`place.py`): bands `[0,0,99,1,0,0]` vs `[0,1,99,0,0,0]`, loud `[0,0,97,3,0,0]` vs `[0,0,100,0,0,0]`,
tone 1.0 vs 1.0. It is exempt from the crest/head rules (a pure swell has no clicky attack); 6 renders
(canon + 5 variations) pass, 3.8 s, −20 LUFS, peak 0.24.

### Places (11 beds; 28 s, storm 30 s; all `loop`, `loop_xfade`, lowpass 4000, floor + event schedule)

Each bed is a quiet floor plus hundreds of single events, every event with its own `at` (Poisson-ish,
never evenly spaced), `distance` (1..55 m: softer, duller, with a ground reflection), `send`
(0.5 + dist/12: more room when far) and `pan`; `dur` keeps every event short. The schedule is rotated so
an event rings across the loop point (`patchwork anchor-places`), giving head_db −0.9..−8.1
and mono seam steps 0.00001..0.00136. Generated by `patchwork places` from
`sinew/patchwork/layers.blood`; every bed has lowpass 4000.

| bed | content | loud (A) bands 20–120…5–10k | named real: max abs loud diff | events/s per band | move dB per band |
|---|---|---|---|---|---|
| `fire` | burst crackle 1–5 kHz, snaps, flare hiss, low flutter, mid crackles | 0, 1, 13, 65, 20, 0 | fire-heavy-crackle: 4 | 1.4, 1.0, 2.6, 3.6, 3.3, 2.5 | 20, 11, 16, 23, 23, 17 |
| `river` | bubbles 410–2930 Hz (big glugs, mid, small, bubbles in clusters), soft flow + high trickle | 0, 1, 12, 49, 33, 5 | river-gentle 10, stream-gurgling 7 | 1.1, 0.0, 0.6, 1.6, 0.9, 0.0 | 11, 7, 5, 10, 8, 9 |
| `rain` | drops on wood, stone, leaves, big near eave drops, drips, hiss to 9.2 kHz | 0, 2, 27, 30, 34, 7 | rain-kitchen-roof: 8 | 2.4, 1.8, 1.6, 2.1, 0.1, 0.0 | 21, 28, 23, 11, 5, 5 |
| `wind_hill` | low/mid/high gusts (whooshes), gliding whistles, short low/mid puffs | 0, 5, 25, 44, 23, 2 | wind-cold-spooky: 9 | 1.8, 0.9, 0.9, 0.2, 0.0, 0.0 | 32, 32, 25, 15, 10, 10 |
| `storm` | low wind, rain drops, wind gusts/puffs, 16 rolling thunder cells, one sharp near clap at 13.4 s | 2, 14, 78, 5, 0, 0 | thunder-rolling: 10 | 1.2, 0.9, 1.1, 1.3, 0.7, 0.3 | 32, 31, 31, 25, 9, 5 |
| `forest_day` | 4 distant singers (whistled phrases), leaf rustles, low leaf swishes, breeze, a branch giving way at 11.6 s | 0, 3, 40, 38, 18, 2 | — | 1.2, 0.8, 0.8, 2.1, 0.8, 0.3 | 24, 24, 24, 18, 14, 11 |
| `forest_night` | 6 cricket spots in chirp bursts, leaf puffs, owl at 4.1 & 17.7 s, far wolf at 21.4 s | 0, 8, 17, 16, 52, 7 | — | 0.9, 0.5, 0.2, 0.1, 1.1, 0.0 | 12, 23, 24, 6, 10, 9 |
| `swamp` | low & mid frog croaks (pulsed 6–11/s), bubbles, fly passes, low air | 0, 8, 33, 16, 38, 5 | — | 1.0, 1.7, 2.1, 0.6, 0.1, 0.0 | 14, 27, 22, 8, 10, 9 |
| `city_day` | anvil hammer bursts, 16 tube-voice phrases, 11 hoof passers-by, 4 carts, 2 distant D4 bells | 0, 11, 57, 20, 11, 2 | — | 1.9, 2.0, 2.1, 2.0, 0.0, 0.0 | 27, 28, 23, 13, 7, 8 |
| `city_night` | low wind gusts/puffs, 4 uneven step runs, 2 barking fits, door thunk-creak-latch, 2 gallows creaks | 0, 24, 49, 16, 9, 2 | — | 2.3, 2.0, 1.1, 1.1, 0.0, 0.0 | 21, 25, 22, 14, 7, 8 |
| `horde` | 4 waves of irregular low steps and 6 growls each (throat + tube), low rumble floor | 2, 33, 48, 14, 2, 0 | — | 1.5, 2.9, 2.8, 2.1, 0.3, 0.0 | 17, 24, 18, 14, 8, 12 |

All 11 pass `report` (loops, −30 LUFS, 0 clicks, crest ≥ 10, head ≥ −8.1, no violations). Closest loud
profiles are `city_night`/`horde` (max diff 9) and `city_day`/`city_night` and `river`/`wind_hill` (13).

### Pack and tests

`sinew/foundry/pack.json` now lists 56 sounds (adds `sword_flesh_heavy`, `bow_shot`, `arrow_fly`,
`arrow_flesh`; the 10 fight sounds have 8 variation seeds each, 9 renders each). `blood test foundry`:
39 tests pass. `foundry_cli pack`: 56 sounds, 321 WAVs + 321 OGGs + `manifest.json` (380 MB);
`sinew/patchwork` holds the generators, `progress/foundry/tools/` the checkers (`patchwork fight`, `patchwork wolf`,
`sinew/patchwork/layers.blood`, `patchwork places`, `patchwork anchor-places`, `check_fight.py`, `place_check.py`).
Not yet heard by a person: the new fights, wolf and places are verified by the numbers above only.


## Steadier places, wolf and hit variations, new sounds (this turn)

### Places that move too much (all 11 beds rebuilt by `patchwork rebalance-places`)

Each bed is now a **full, steady floor** (two slow-breathing band-noise layers per measure band, depth
0.20, 12 layers) plus the original event schedule and extra short **popper** events per band
(`make_poppers`: home-band whooshes for wind/storm, band thuds for city/horde, band noise drips for
rain/river/forest/swamp; each rendered at the band's peak, calibrated and trimmed by patchwork rebalance-places).
The old thin floors are gone. Base event schedules still come from `patchwork places`; the measure is
`reference/place.py` plus a 50 ms RMS reading (`eval_places.py`). All 11 pass every report rule (0 clicks,
0 violations, −30 LUFS, 28 s / storm 30 s), the loop seams are 0.00004–0.00233, and **move every band ≤ 13**
(limit 20; storm 13, limit 26), **loudest 50 ms level vs median ≤ 8.2 dB** (limit 10; storm 8.2, limit 16).
Event rates per band stay at or above the old ones in every bed (poppers supplied the deficit; band 5 of storm
is 0.4 vs 0.3 from 14 tiny 5.6–9 kHz ticks, and storm's other poppers are limited to bands 0–2 so its loud
profile stays close to the old thunder bed).

| bed | move dB, bands 20–120…5–10k | max 50 ms − median dB | events/s per band (old → new) | bands % | loud (A) % | seams | real loud diff |
|---|---|---|---|---|---|---|---|
| `fire` | 12, 10, 10, 11, 10, 12 | 6.3 | 1.4, 1.0, 2.6, 3.6, 3.3, 2.5 → 2.0, 1.7, 3.0, 4.5, 4.3, 7.0 | 26, 8, 15, 40, 11, 0 | 0, 1, 13, 65, 20, 1 | 0.00004 | fire-heavy-crackle 4 |
| `river` | 12, 9, 6, 7, 7, 3 | 6.6 | 1.1, 0, 0.6, 1.6, 0.9, 0 → 2.4, 0.1, 1.0, 1.6, 1.6, 0 | 4, 7, 19, 37, 27, 5 | 0, 1, 13, 46, 35, 5 | 0.00039 | river-gentle 13, stream-gurgling 4 |
| `rain` | 13, 12, 9, 9, 3, 2 | 7.5 | 2.4, 1.8, 1.6, 2.1, 0.1, 0 → 2.8, 3.2, 2.5, 3.2, 0.2, 0 | 1, 13, 33, 22, 23, 6 | 0, 2, 25, 32, 35, 7 | 0.00033 | rain-kitchen-roof 10 |
| `wind_hill` | 13, 11, 9, 7, 5, 3 | 8.1 | 1.8, 0.9, 0.9, 0.2, 0, 0 → 2.3, 1.0, 1.4, 0.3, 0, 0 | 2, 27, 34, 24, 12, 1 | 0, 5, 30, 42, 22, 1 | 0.00066 | wind-cold-spooky 14 |
| `storm` | 13, 11, 9, 11, 13, 4 | 8.2 | 1.2, 0.9, 1.1, 1.3, 0.7, 0.3 → 1.5, 1.7, 1.3, 2.2, 3.6, 0.4 | 32, 35, 32, 1, 0, 0 | 1, 16, 75, 7, 0, 0 | 0.00114 | thunder-rolling 8 |
| `forest_day` | 12, 9, 7, 8, 5, 3 | 6.3 | 1.2, 0.8, 0.8, 2.1, 0.8, 0.3 → 2.0, 1.3, 1.4, 2.3, 0.9, 0.4 | 1, 11, 51, 25, 10, 1 | 0, 2, 41, 39, 17, 1 | 0.00214 | — |
| `forest_night` | 11, 9, 6, 7, 6, 3 | 4.7 | 0.9, 0.5, 0.2, 0.1, 1.1, 0 → 1.3, 0.9, 0.4, 1.9, 1.7, 0 | 1, 22, 32, 10, 31, 5 | 0, 3, 25, 16, 50, 6 | 0.00021 | — |
| `swamp` | 13, 11, 9, 6, 4, 3 | 7.7 | 1.0, 1.7, 2.1, 0.6, 0.1, 0 → 2.8, 2.1, 2.2, 1.0, 0.2, 0 | 2, 40, 32, 8, 16, 2 | 0, 8, 34, 18, 36, 4 | 0.00196 | — |
| `city_day` | 13, 11, 10, 8, 3, 3 | 6.5 | 1.9, 2.0, 2.1, 2.0, 0, 0 → 2.5, 3.0, 2.7, 2.1, 0, 0 | 1, 33, 49, 10, 5, 1 | 0, 7, 58, 21, 12, 2 | 0.00129 | — |
| `city_night` | 12, 11, 8, 7, 4, 3 | 7.0 | 2.3, 2.0, 1.1, 1.1, 0, 0 → 2.8, 2.5, 1.8, 1.7, 0, 0 | 7, 55, 31, 4, 2, 1 | 0, 19, 56, 15, 8, 2 | 0.00122 | — |
| `horde` | 11, 12, 10, 8, 9, 4 | 6.8 | 1.5, 2.9, 2.8, 2.1, 0.3, 0 → 1.8, 3.2, 3.8, 2.5, 3.0, 0 | 20, 65, 13, 2, 0, 0 | 1, 42, 45, 12, 1, 0 | 0.00233 | — |

(forest_day was rebuilt once more to keep band 3's event rate at 2.3 after a rotation; horde's loud profile
moves about 9 points from 350–1000 Hz into 120–350 Hz (0,33,48,14,2,0 → 1,42,45,12,1,0) and its 1–2.5 kHz
events rise from 0.3 to 3.0/s. `wind_hill` and `rain`
sit 5 / 2 points further from their nearest real place in loud profile than before (floor fuller in 350–1000 Hz,
less in the top band); `fire`, `river` and `storm` moved 0–2.)

### Wolf: eight different animals and calls (`patchwork wolf-variants`)

`wolf.json` (canonical, 3.8 s, F4→B♭4, 3 pure `thump` voices) is untouched. Eight variant patches
`wolf_1..8.json` are listed under `variants` in `pack.json`; each is still only pure sine `thump` voices
(soft swell from 0, waver, room, no dirt, no low shadow voices), −20 LUFS, set creatures, 0 violations.

| variant | seconds | top / range Hz | what it is | bands 20–120…5–10k | tone |
|---|---|---|---|---|---|
| `wolf_1` | 2.4 | 527 (336–527) | yearling, break upward early F4→C5, falls a little | 0, 0, 100, 0, 0, 0 | 1.0 |
| `wolf_2` | 4.8 | 387 (349–392) | old male, long low G4 hold, falls in two steps | 0, 2, 98, 0, 0, 0 | 1.0 |
| `wolf_3` | 2.8 | 586 (372–587) | female, break upward at start to D5, wavering hold | 0, 0, 100, 0, 0, 0 | 1.0 |
| `wolf_4` | 2.2 | 621 (466–620) | pup, short high howl to D♯5, unsteady | 0, 0, 100, 0, 0, 0 | 1.0 |
| `wolf_5` | 5.0 | 445 (354–440) | far lone wolf: distance 48/75/110 m, echoes at +0.31/+0.68 s, room .5/T60 2.6 | 0, 1, 99, 0, 0, 0 | 1.0 |
| `wolf_6` | 3.6 | 445 (338–446) | elder, top A4, falls in two clear steps with a held shelf | 0, 1, 99, 0, 0, 0 | 1.0 |
| `wolf_7` | 4.6 | 574 (328–574) | a pack of three entering at 0.00, 0.55, 1.15 s (tops E4, A4, D5) | 0, 1, 99, 0, 0, 0 | 1.0 |
| `wolf_8` | 3.0 | 609 (404–610) | sharp late break up to D5, then a two-step descent | 0, 0, 100, 0, 0, 0 | 1.0 |

All 8 meet the brief: top pitch 387–621 Hz (about 330–620), length 2.2–5.0 s, soft start (head −33 to
−120 dB, exempt like the canonical), purity 98–100 % of energy in 350–1000 Hz and `tone` 1.0 vs real
`wolf-howls.wav` 99 %/1.0. `wolf_4` tops at 621 Hz (1 Hz over “about 620”), `wolf_7` starts at 328 Hz
(2 Hz under 330). `wolf_2` and `wolf_6` have 2 %/1 % in 120–350 Hz (low fundamentals), still tone 1.0.

### Hit variations widened (`patchwork hit-variants`, `tune_hit_presets.py`, `opt_hit_fast.py`)

Canonical hit patches are untouched. Each of `sword_clash`, `sword_flesh`, `arrow_hit`, `arrow_flesh`
and `build_place_small` now has 8 variant patches (`patches/NAME_v1..v8.json`) listed under `variants` in
`pack.json` (rendered with the canonical seed, `vary: 0.0`); each variant moves three things: strike
place (blade peak/f1/second, partial pitches and upper-mode weights, wood/body pitch, grit pitches),
second-contact length (rub/ring duration, crack tau/tau2, pops count/duration, chatter spread/count,
bone-click and ring gains, landing gap, grit densities) and weight (low thump levels/decay, membrane
weight, low treble trim). Every variant passes `report`; loudness between the 9 renders spreads 0.00–0.10 dB
(≤ 2). Measure: 24 log bands 40 Hz–16 kHz, first 0.3 s, loudness matched (band energies normalised to
the same sum), mean |ΔdB| over pairs (`pairdiff.py`, `check_hit_var.py`).

| sound | before: pairs min / median / max (pairs < 2) | after: pairs min / median / max | pairs < 2 / > 5 | loudness spread |
|---|---|---|---|---|
| `sword_clash` | 0.79 / 1.27 / 2.19 (34/36) | 2.18 / 3.18 / 4.25 | 0 / 0 | 0.06 dB |
| `sword_flesh` | 0.92 / 1.56 / 2.51 (32/36) | 2.08 / 2.91 / 4.28 | 0 / 0 | 0.00 dB |
| `arrow_hit` | 1.19 / 2.01 / 3.58 (18/36) | 2.28 / 3.23 / 4.35 | 0 / 0 | 0.00 dB |
| `arrow_flesh` | 0.56 / 1.22 / 2.24 (35/36) | 2.42 / 3.19 / 4.34 | 0 / 0 | 0.03 dB |
| `build_place_small` (`plop_small`) | 1.29 / 1.81 / 2.02 (20/21, 7 renders) | 1.97 / 2.98 / 4.98 | 1 / 0 | 0.10 dB |

The “before” rows for the four fights are over 9 renders (canon + 8 pack seeds); `build_place_small` had 7
renders before (canon + 6 seeds). **Missed target:** `build_place_small` has one pair at 1.97 dB (0.03
under 2); the other 35 pairs are 2.07–4.98. Four of its variants use parameters slightly outside the
[−1, 1] design box (weight/place up to 1.25, 1.5) to reach 2 dB from the canonical plop; centroids run
170–336 Hz (canonical 250-ish), still the same plop and all pass building rules.

### New sounds (`patchwork new-sounds`, `check_new_sounds.py`; 8 pack seeds each, vary 0.6)

All 13 patches are in `patches/`; 8 variations each (seeds 1137 1274 1411 1548 1685 1822 2096 2370) so
9 renders/sound, **117 renders, all pass `report`** (0 clicks, crest ≥ 9, head 0.0). Heavy/dirty/short,
no ring: THUMPs + dry modal bodies + noise/grit/pops; bus dirt 0.12–0.26 and `dirt_clean` 0.22–0.5.
UI sounds and footsteps carry their whole event in the first 0.10–0.25 s of the 0.50 s file (the patch
minimum length is 0.5 s). `body_fall` and `gate_break` are `heavy: true`; the nine gameplay sounds are set
`fight` (shield_block/armor_hit/bone_break/blood_splat/axe_chop_wood/footsteps non-heavy, so ≤ 0.8 s,
peak ≤ 0.05 s, < 60 Hz ≤ 8 %); the four UI sounds are set `city`, non-loop, quiet at −27 LUFS.

| sound | s | LUFS | peak @ ms | bands <60 / 60–250 / 250–2k / 2–6k / >6k % | centroid | crest150 | head | HP200 loss | real weapon comparison (bands %, centroid, crest) |
|---|---|---|---|---|---|---|---|---|---|
| `shield_block` | 0.72 | −18 | 1 | 0, 19, 73, 7, 0 | 986 | 16.4 | 0.0 | 0.4 | hitting-large-object-with-sword: 0,16,63,22,0; 1233; 12.5 |
| `armor_hit` | 0.68 | −20 | 3 | 0, 31, 57, 12, 0 | 1037 | 18.3 | 0.0 | 0.5 | light-swords-fencing: 0,0,13,84,3; 4064; 10.1 (ours duller) |
| `bone_break` | 0.58 | −20 | 1 | 0, 32, 40, 28, 0 | 1437 | 18.7 | 0.0 | 0.4 | hard-arrow-thud-wood: 3,45,47,5,0; 641; 14.6 (ours crackier) |
| `blood_splat` | 0.74 | −20 | 6 | 0, 37, 52, 11, 0 | 908 | 13.0 | 0.0 | 1.7 | shooting-person-with-arrow: 0,35,57,8,0; 794; 15.6 |
| `body_fall` | 1.05 | −17 | 13 | 0, 31, 62, 7, 0 | 751 | 11.0 | 0.0 | 1.4 | — (heavy, no real match) |
| `axe_chop_wood` | 0.66 | −18 | 1 | 0, 30, 61, 8, 1 | 744 | 16.7 | 0.0 | 0.8 | machete-hits-door: 0,29,54,16,0; 1070; 13.1 |
| `gate_break` | 1.65 | −16 | 14 | 0, 29, 51, 20, 0 | 1099 | 10.0 | 0.0 | 1.1 | arrow-shot-into-hard-wood: 0,31,68,2,0; 507; 9.6 |
| `footstep_mud` | 0.50 | −24 | 11 | 0, 34, 64, 2, 0 | 699 | 14.1 | 0.0 | 1.8 | — |
| `footstep_stone` | 0.50 | −24 | 2 | 0, 27, 41, 32, 0 | 1597 | 19.0 | 0.0 | 0.5 | — |
| `ui_open` | 0.50 | −27 | 11 | 0, 17, 76, 5, 2 | 904 | 13.9 | 0.0 | 1.1 | — |
| `ui_close` | 0.50 | −27 | 13 | 0, 39, 42, 17, 1 | 1223 | 18.8 | 0.0 | 1.1 | — |
| `ui_confirm` | 0.50 | −27 | 7 | 0, 46, 49, 5, 0 | 676 | 18.9 | 0.0 | 0.9 | — |
| `ui_deny` | 0.50 | −27 | 5 | 0, 53, 45, 2, 0 | 499 | 17.8 | 0.0 | 2.6 | — |

Misses vs the real profiles: `shield_block` and `axe_chop_wood` are heavier in 60–250 Hz and carry only
7–8 % in 2–6 kHz vs 22 % / 16 % in the nearest real hits (dirty and heavy, but the iron rim / blade bite
is subdued); `bone_break` and `gate_break` carry more 2–6 kHz than the arrow-wood real hits (28 % / 20 %
vs 5 % / 2 %) because the snap/splinter is the point; `armor_hit` is deliberately nothing like the
bright sword-fencing recording (centroid 1.0 vs 4.1 kHz). `gate_break` variation peak times run 7–163 ms
(heavy, so no peak-time rule; canonical peaks at 14 ms). `blood_splat` has 5 small drop ticks after
0.13–0.42 s. No UI sound uses a tone; `ui_close`'s latch is a 50 ms steel-bar click (damped 4.2).

### Pack and tests

`pack.json` now lists **69 sounds** (56 + 13; `wolf` has 8 variant patches, the 5 hits have 8 variant
patches each, `build_place_small` has 8 instead of 6 seeds). `foundry_cli` accepts an optional
`variants` list per sound: `[{"patch": "patches/x_v1.json", "seed": N, "vary": 0.0}, ...]`, rendered as
`NAME-1.wav`… in place of `seeds` (cache keyed on each variant patch's bytes; manifest shape unchanged,
`seed` is still the canonical seed). `blood check` and `blood test foundry` pass (39 tests). The release
`foundry_cli` is rebuilt at the workspace root; `foundry_cli pack sinew/foundry/pack.json -o
sinew/assets/sounds` now writes 69 sounds, **443 WAVs + 443 OGGs + manifest.json** (all renders pass their
rules; exit 0; `.pack-cache.tsv` updated).

## Loop seams fixed, loop seam rule, and siege sounds (jobs 1–4 of the new list)

### Loop seam: cause, fix, and the rule in `pack`

- **Cause:** the loop width envelope in `space.blood` (`wrap` in `apply_space_split_ex`) dropped the
  side signal to zero at loop time 0 (to keep a loop's first 50 ms mono) while it was open at the loop
  end. That is a hard per-channel step at the wrap (`out[0]` has side 0, `out[n-1]` has full side); the
  mono sum cancels it, so the old mono seam check saw 0.0002–0.0023 while the channels jumped. Measured
  on the packed WAVs in `sinew/assets/sounds`, per channel `|x[0]-x[-1]|` vs the file's own p99 sample
  step: horde L .02244/.00455 = 4.93, R .01778/.00415 = 4.28; forest_night L .04233/.01783 = 2.37,
  R .04274/.01398 = 3.06; swamp L .01155/.01355 = .85, R .01547/.01092 = 1.42; `city_day` L 1.13 / R 1.06
  also breached after the rebuild.
- **Fix:** for `loop_xfade` loops the width is left at its target from sample zero (the crossfade is the
  seam; `wrap=false`), so no side envelope resets at the wrap. For fold loops (`loopify`, portal and
  build_tick) the side now tapers smoothly to zero over the last 0.15 s as well as rising from zero over
  the first 0.05–0.15 s, so both ends are side-free and meet continuously (first 50 ms still mono; the
  magic/building side rules still pass). The audio otherwise is unchanged: all 11 beds keep the same
  `place.py` bands, loud (A), tone, move, ev50 and event rates.
- **Rule (implemented in `foundry.rules.seam_check` and `foundry_cli pack`):** for every loop, per
  channel, `|x[0]-x[n-1]| <= p99(|x[i]-x[i-1]|)` (99th percentile by linear interpolation, numpy
  default). `pack` always re-renders loops (never cache-hits them) and adds a violation → exit 1 if
  either channel fails. Tested with a deliberately ticking loop: pack exited 1 with
  `loop seam L 0.02260 vs p99 0.00456, R 0.01758 vs p99 0.00418` and the same on the decoded OGG.
- **Decoded OGG check (same function, called after encoding every loop):** ffmpeg decodes the written
  OGG back to stereo f32 at 48 kHz; the sample count must equal the WAV's exactly, and each channel must
  pass the same seam <= own-p99 rule. ffmpeg's native Vorbis encoder (`libvorbis` absent here) pulls the
  final decoded sample off on some files (e.g. `city_day` R seam .0155 vs p99 .0084, `river` .0159 vs
  .0148, `portal` R .064 vs .050); when the decoded OGG fails, `pack` re-encodes from a temporary WAV
  copy whose last sample is nudged toward the first until the decoded seam closes (up to 6 tries, factor
  1/0.62), leaving the real WAV untouched. All 22 packed loop files (11 beds + portal, portal-1..3,
  portal_dry, build_tick, build_tick-1..5) pass both checks; decoded frame counts all equal the WAV's
  (1344000 for 28 s beds, 1440000 storm, 960000 portal, 120000 build_tick).
- **All 11 beds, WAV per channel (seam / p99 / ratio) before → after, and decoded-OGG ratios after:**

| bed | before L / R ratio | after WAV L (seam/p99) | after WAV R (seam/p99) | WAV ratio L/R | OGG ratio L/R | OGG frames = WAV |
|---|---|---|---|---|---|---|
| fire | .00165/.01775 = .09; .00158/.01669 = .09 | .00303/.01775 | .00310/.01669 | 0.17 / 0.19 | 0.08 / 0.08 | yes |
| river | R .01485/.01534 = 0.97 | .00572/.01735 | .00650/.01534 | 0.33 / 0.42 | 0.00 / 0.56 | yes |
| rain | .00803/.01757, .00870/.01404 (.46/.62) | .00149/.01758 | .00216/.01404 | 0.08 / 0.15 | 0.32 / 0.01 | yes |
| wind_hill | .00085/.01296, .00046/.01060 (.07/.04) | .00130/.01296 | .00001/.01060 | 0.10 / 0.00 | 0.01 / 0.28 | yes |
| storm | .00161/.00449, .00389/.00464 (.36/.84) | .00110/.00448 | .00118/.00464 | 0.25 / 0.25 | 0.24 / 0.53 | yes |
| forest_day | .00358/.01310, .00071/.01099 (.27/.06) | .00033/.01310 | .00396/.01099 | 0.02 / 0.36 | 0.07 / 0.56 | yes |
| forest_night | .04233/.01783 = 2.37; .04274/.01398 = 3.06 | .00507/.01783 | .00548/.01400 | 0.28 / 0.39 | 0.13 / 0.70 | yes |
| swamp | .01155/.01355 = .85; .01547/.01092 = 1.42 | .00454/.01355 | .00062/.01092 | 0.33 / 0.06 | 0.30 / 0.54 | yes |
| city_day | .01198/.01063 = 1.13; .00941/.00886 = 1.06 | .00014/.01063 | .00271/.00886 | 0.01 / 0.31 | 0.13 / 0.28 | yes |
| city_night | .00086/.00841, .00158/.00670 (.10/.24) | .00300/.00841 | .00055/.00671 | 0.36 / 0.08 | 0.31 / 0.10 | yes |
| horde | .02244/.00455 = 4.93; .01778/.00415 = 4.28 | .00234/.00455 | .00232/.00416 | 0.51 / 0.56 | 0.50 / 0.15 | yes |

  (fire, city_night and wind_hill seams were already under their p99; their numbers moved only because
  the side is no longer zeroed in the first 50 ms. Decoded OGG before the fix: horde L 3.52 / R 2.72.)

### Siege sounds (jobs 1–4; `patchwork siege-sounds`, `check_siege.py`; jobs 5–8 not started)

All seven new patches are in `patches/` and in `pack.json` (set `fight`, `heavy: true`). Six have 8 seed
variations (9 renders each, all pass `report`); `tower_roll` is a 7.0 s loop (1 render, `loop` +
`loop_xfade`, no variations).

| sound | s | LUFS | peak @ ms | bands <60/60–250/250–2k/2–6k/>6k % | centroid | crest | head | HP200 loss | nearest real weapon (bands; cen; crest) |
|---|---|---|---|---|---|---|---|---|---|
| `wall_fall` | 2.75 | −16 | 2 | 2, 32, 55, 10, 0 | 853 | 12.9 | 0.0 | 1.5 | hitting-large-object-with-sword: 0,16,63,22,0; 1233; 12.5 |
| `wall_crack` | 1.00 | −16 | 34 | 0, 49, 41, 9, 0 | 733 | 10.5 | 0.0 | 2.3 | hard-arrow-thud-into-wooden-po: 3,45,47,5,0; 641; 14.6 |
| `ram_hit` | 1.95 | −16 | 36 | 2, 57, 38, 2, 0 | 364 | 10.7 | 0.0 | 2.9 | machete-hits-door: 0,29,54,16,0; 1070; 13.1 |
| `ladder_set` | 1.25 | −18 | 2 | 0, 44, 51, 4, 0 | 576 | 12.9 | 0.0 | 1.5 | hard-arrow-thud-into-wooden-po: 3,45,47,5,0; 641; 14.6 |
| `ladder_fall` | 1.50 | −17 | 134 | 0, 37, 58, 5, 0 | 645 | 13.3 | −2.4 | 1.5 | machete-hits-door: 0,29,54,16,0; 1070; 13.1 |
| `tower_roll` | 7.00 loop | −22 | 2579 | 7, 37, 46, 8, 1 | 703 | 10.6 | −8.1 | 2.2 | — |
| `tower_bridge` | 1.40 | −16.1 | 368 | 3, 32, 59, 6, 0 | 636 | 15.0 | −1.7 | 1.5 | hitting-large-object-with-sword: 0,16,63,22,0; 1233; 12.5 |

- `wall_fall`: initial stone crack, a `crack` stone plate body (7 breaks, every .33 s), six blocks
  landing low and heavy from 0.10 to 1.74 s (stone plates 70–112 Hz + thumps + crunch noise + grit),
  rubble beds and small stone ticks to 2.24 s, dust noise to 2.6 s. Variation peak times 2–703 ms
  (heavy; no peak rule), all 9 pass.
- `wall_crack`: one heavy hit (stone plate 158 Hz, crack, thump 108 Hz + small thump, short partials,
  3-break crack body, chips, dust); head 0, peak 34 ms.
- `ram_hit`: 1.95 s, ends below −60 dB before 2 s at the fade; oak gate plates 124/236 Hz + thump 86 Hz,
  iron head bar 232 Hz + partials, strap rattle (gated noise + grit), gate groans (`rub` 110→66,
  215→125, 124→76 Hz). Miss: heavy 60–250 Hz share 57 % and only 2 % over 2 kHz (the iron straps are
  quieter than the oak thump; nearest real machete-door has 16 % over 2 kHz).
- `ladder_set`: hit at 0 (wood rail bar 246 Hz + partials + noise + thump + stone contact), bounce at
  0.17 s, second bounce at 0.29 s, scrape `rub` 560→250 Hz + grit at 0.3–0.82 s, settle thud at 0.76 s.
- `ladder_fall`: rail slip/crack at 0, first landing at 0.12 s (wood plate 172 Hz + thump 96 Hz + flesh
  membrane 108 Hz + noise), second landing at 0.34 s, third at 0.52 s, wood rail clacks at
  0.24/0.42/0.68 s, grit and dust; head −2.4 dB, peak 134 ms (heavy).
- `tower_roll`: 7.0 s loop; earth/wheel floors (42–190, 170–760, 520–2400, 1800–5600 Hz), 17 alternating
  wheel beats (0.405 s apart), four heavy creaks through wooden bodies (0.28, 1.85, 3.55, 5.25 s), four
  rope strains, five joint knocks (0.02, 1.5, 3.12, 4.78, 6.92 s), grit. Seam WAV L .00857/.02577 = 0.33,
  R .00932/.02807 = 0.33; decoded OGG L 0.21, R 0.10, 336000 = 336000 frames. Miss: sub band 7 % and
  band 60–250 Hz 37 % (heavy low roll).
- `tower_bridge`: chain at 0 (noise, steel bar 360 Hz, partials, grit, 4 link ticks to 0.23 s), air
  whoosh 0.06–0.37 s, slam at 0.36 s (wood plate 96 Hz + stone plate 172 Hz + thump 68 Hz + noise + steel
  bar 246 Hz + grit + dust). Head −1.7 dB (the chain is within 12 dB of the slam); peak at the slam
  (368 ms), variations 3–379 ms (heavy).
- Pack now has **76 sounds, 498 WAVs + 498 OGGs + manifest.json** (all checks pass, exit 0);
  `blood check` and `blood test foundry` pass (40 tests, including the new seam test).

## Patches and deliveries (Milestone 4: “Darker” plops, set (d), the pack)

All 52 patches in `foundry/patches/*.json` (fight, magic, building, and the new creatures, city and nature
sets) are tuned under the “Darker” direction (SOUNDS.md): D minor with a flat 2 (D E♭ F G A B♭ C — E
natural and B natural are gone from every scale and tail note list), dirt on the building and the fights,
slower and deeper spells. Earlier deliverables (the riff-based building patches, the old `build_groove.wav`,
the pre-dark spells) are kept for reference in `progress/foundry/v2/`; nothing there is referenced by the
current manifest.

- **Building** (`chunk(size, r, more=1)`, the dirtiest one; bus `dirt` 0.62, `dirt_clean` 0.25, `lowpass`
  3000 on all six): the plop was re-tuned to the owner's sketch. The two-landing chunk stays; the thick
  body (a 16-mode membrane at 117–135 Hz, slower to die) now carries 120–350 Hz, the weight's pitch fall
  is shorter (large falls to 52 Hz instead of 43 Hz, so the sub stays out of it), and crack, grit, dust and
  chain are 6–10 dB down; the 3 kHz top cut leaves nothing over 4 kHz. A plop's bands are, in % of energy
  in 20–60 / 60–120 / 120–350 / 350–1k / 1–4k / >4k:
  small 1 / 22 / 65 / 9 / 2 / 0 (sketch 0 / 22 / 69 / 8 / 1 / 0), medium 3 / 50 / 39 / 6 / 2 / 0 (4 / 53 /
  39 / 3 / 1 / 0), large 2 / 56 / 33 / 6 / 3 / 0 (5 / 55 / 37 / 3 / 1 / 0); the 20 ms RMS at 0.3 s is
  −28 / −27 / −24 dB under the peak. Every one of the 18 variations is within 8 points of the sketch
  target in every band (seeds chosen for it).
  - `build_place_small` (0.50 s), `build_place_medium` (0.67 s), `build_place_large` (0.84 s): three
    sizes, 6 variations each (`-1..-6`; pitch within 4 %, gap within 15 %, grit differs between them).
  - `build_done` (2.90 s, −16 LUFS): one huge plop, a chain rattle, then a low dark bronze chord (D2, A2,
    F2) humming for 1.5 s (1 / 52 / 38 / 7 / 2 / 0 %, RMS at 0.3 s −13 dB because of the chord hum: −19 dB
    at 0.6 s, −27 at 0.9 s). One of the build-ups.
  - `build_upgrade` (2.10 s, −16 LUFS): stone grinding upward for 0.5 s, then the plop and an iron clang
    (2 / 53 / 39 / 5 / 1 / 0 %, RMS at 0.3 s −22 dB). A build-up (`head_db` −22, needs ≥ −30).
  - `build_tick` (2.5 s loop, −20 LUFS): dull hammers on the same tuned chunk voice, uneven timing, no
    groove (1 / 21 / 77 / 1 / 0 / 0 %, RMS at 0.3 s −61 dB: each hammer is short); loops (`loopify` fold).
- **Magic** (spells keep the character and shape of v2; the dark stage does the darkening, all with a
  D1 sub and a beating tail with `sour`; dry renders are the body before the dark stage):

  | patch | lufs | dark speed / drive / top / waver / sub (fall) | centroid | <60 Hz | 2–8 kHz | sub_body | tail corr | fall 60 dB |
  |---|---|---|---|---|---|---|---|---|
  | `spell_fire` | −23.0 | 0.72 / 3.2 / 0.50 / 5.0 / 0.038 (0.9) | 418 | 4 | 1 | 6.2 | 0.58 | 4.1 s |
  | `spell_ice` | −20.0 | 0.80 / 2.5 / 0.50 / 4.0 / 0.04 (0.9) | 886 | 19 | 3 | 16.8 | 0.53 | 4.5 s |
  | `spell_lightning` | −22.0 | 0.80 / 2.2 / 0.80 / 9.0 / 0.05 (0.12) | 1096 | 19 | 19 | 17.9 | 0.51 | 2.7 s |
  | `spell_heal` | −20.0 | 0.85 / 2.0 / 0.70 / 2.5 / 0.08 (0.4) | 859 | 18 | 12 | 16.1 | 0.59 | 3.7 s |
  | `spell_curse` | −20.0 | 0.62 / 4.5 / 0.35 / 0.8 / 0.21 (0.9) | 486 | 14 | 0 | 12.3 | 0.33 | 5.6 s |
  | `spell_shield` | −20.0 | 0.85 / 0.5 / 1.00 / 1.5 / 0.055 (0.5) | 554 | 14 | 2 | 12.8 | 0.50 | 4.3 s |
  | `vanish` | −20.0 | 0.85 / 1.8 / 0.55 / 2.0 / 0.10 (0.35) | 565 | 9 | 1 | 8.5 | 0.35 | 3.3 s |
  | `summon` | −20.0 | 0.80 / 3.5 / 1.00 / 3.0 / 0.14 (0.35) | 413 | 10 | 2 | 7.8 | 0.38 | 4.0 s |
  | `portal` | −20.0 | none (loop) | 681 | 41 | 3 | 60.5 | 0.53 | loop |

  - `spell_lightning` is rebuilt from the v2 layers: the thunder blast is pushed back (power 0.25,
    decay 0.06, ground 0.05) so under 60 Hz falls from 56 % to 19 %, and a steel-plate crack and a steel
    scrape carry 2–8 kHz (19 %) — mend 2. Its dry body also passes all rules (−22 LUFS).
  - `spell_fire` and `spell_curse` are v2's patches with only a `dark` block added (and the fire target
    eased from −22 to −23 LUFS: at −22 the 150 ms crest is clamped at ≈ 8.2 dB by the limiter).
  - `vanish` lays its layers 1.1 s earlier so its head sits at the start (first 60 ms −4 dB) and gets a
    dark stage; `portal` is new: 12 layers that breathe and swirl (D1 skin, D2 and mid throat drones, two
    swirling flows, a thin whistle, bubbles, grit, an opening breath) instead of 42 strikes, 20 s loop
    folded and enveloped per loop period, 3 variations.
  - Each wet spell has a dry render `NAME_dry.wav` (no tail, no dark stage; 4.0–4.4 s, 20 s for portal).
- **Fight (Milestone 4; superseded for the 10 patches listed in the section above)**: the dirt law was added to every strike/gore/arrow layer (about 0.14–0.24 on wood and steel,
  0.3–0.42 on flesh, gore and the big blows; `great_blow` and `blast` also get bus dirt 0.42/0.45 with
  `dirt_clean` 0.35). `sword_clash`, `sword_slide`, `shield_guard` stay mono on purpose (first 50 ms side
  −120 dB; the first-50 ms rule keeps them in the middle). Mends kept: `sword_clash` centroid 4.5 kHz,
  2–6 kHz 57 %, > 6 kHz 16 %; `gore` ≥ 10 % over 2 kHz (42 %); `great_blow` 1–5 kHz 26 %, > 6 kHz 1 %.
  - `great_blow` layers moved 70 ms earlier and the air layer made to speak at once, so the first 60 ms
    now reach the peak (`head_db` 0, was −17).
  - `riders` is rebuilt as `"class": "pass"`: three horses (233 layers) passing left to right over 2.6 s,
    hooves as membrane thuds at 118/124/131 Hz plus wooden knocks and dirt, so 80–200 Hz earth is 82 %
    and under 60 Hz 2.7 %; the lead hoof is boosted so the first 60 ms are at −9 dB. `blast` (FOUNDRY-only
    extra) passes too (`crest150` 9.2, head 0, −16.4 LUFS).
- **Creatures** (`set: creatures`; growls through big throats and tubes, dirt on the voices, a low D1
  sub under them where the dark stage is on):
  - `wolf` (3.96 s, −20): two throats (D3→D4→A4 then A3→D5) howling, the first sinking to D2 with the growl
    opening at the end — “ends somewhere a wolf cannot go”.
  - `troll` (4.50 s, −16.4): three huge steps (falling flesh skins at 66–73 Hz, stone bars, crunch) and low
    half-word growls through a 0.5 m throat (D2, F2, E♭2→C2).
  - `dead_rise` (7.29 s, −20, build-up): 14 dry throats climbing out of the earth between 0 and 3.3 s
    (growl 0.7–0.9, rattle at each entry), bone cracks 1.9–4.1 s, earth rumble; first 60 ms at −16 dB
    (build-up exemption).
  - `kings_call` (5.29 s, −16): four stacked shouts (D2→E♭2→F2 …) and five bronze bells (D3, A3, F3, B♭3,
    D4) rung with it.
  - `growl` (3.33 s, −20): D2 grinding against E♭2 and F2 over an A1 throat, growl 0.6–0.9.
  - `crow` (2.60 s, −20): five harsh caws (throat 523–622 Hz, growl 0.72–0.9, short tubes), beak clicks.
  - `bats` (2.80 s, −20.1): 20 high squeaks sweeping down (1.6–3.2 kHz, short tubes) in clusters with
    echolocation ticks; 75 % in 2–6 kHz.
  - `horde` (24 s loop, −30, `loop_xfade`): three long low drones and 28 distant groans (D1–C3) through a
    distance of 32 m, lowpassed 2.4 kHz; 27 / 49 / 24 %.
- **City** (`set: city`; stone, iron and bronze, dirt 0.2–0.3):
  - `smith` (3.20 s, −20): four hammer blows on an anvil (steel bars 523–622 Hz over a wooden stump),
    bellows before, quench hiss after.
  - `church_bell` (7.03 s, −16): D2/D3 bronze bell with a cracked, breaking twin (a `crack` body on a bell)
    and a detuned twin beating against it, clapper knock, tail 3.6 s.
  - `crowd_cheer` (5.00 s, −16): 20 throat voices (D3–D5) cheering on “a/o” vowels, two whistles, ten claps.
  - `market` (6.00 s, −20): 22 haggling phrases, five wooden knocks, three clay clinks, a distant cart.
  - `gate` (3.40 s, −20): hinge knock, 1.35 s iron creak with nine chain clinks, low clank at 1.42 s, latch.
  - `chains` (2.80 s, −20): 13 clinks on steel bars in D (293–587 Hz) with a drag over stone.
  - `gallows` (4.20 s, −20): three wooden creaks (0–1.55, 2.05–3.4, 3.38–3.88 s), rope groans, wind.
  - `well` (4.00 s, −20): windlass knock and rope creak, a deep splash at 1.12 s, six dripping bubbles
    echoing up the shaft (tail 3.2 s, resonance 0.62).
  - `city_day` (24 s loop, −30, `loop_xfade`): 24 tube-talk phrases, three long crowd drones, seven hoof
    groups, the smith's tinks at four times, four creaking carts, street air; 7 / 64 / 28 %.
  - `city_night` (24 s loop, −30, `loop_xfade`): wind, embers, eight muffled phrases behind walls, five
    boots, a dog barking twice (5.4 s), the gallows creak (10.2 s), the gate creak-clank-chain (16.7–18 s),
    two last smithy taps (19.4 s), well drops (21.6 s); 11 / 61 / 28 %.
- **Nature** (`set: nature`, all beds, all loops ≥ 20 s with `loop_xfade`, −30 LUFS, dirt 0.14–0.22):
  - `forest_day` (24 s): leaf hush, 21 bird phrases of small flow-blown tubes (2–5 notes each), four distant
    caws; 5 / 54 / 40 %.
  - `forest_night` (24 s): wind in dead trees, two branch creaks, three owl calls (232/220 Hz and a low
    distant one), crickets at four spots, three tiny night-bird whistles, nine bat chirps.
  - `river` (24 s): three bubbling layers (26/34/9 bubbles a second), three water flows, ten heavier
    glugs; 2 / 23 / 73 % in the 5 report bands.
  - `wind_hill` (24 s): four wind layers at different slow rates, a thin tube whistle in gusts, two dead-wood
    creaks; 17 / 56 / 25 %.
  - `rain` (24 s): three grain layers, two washes, 26 heavy drops, seven drips; 1 / 15 / 78 % (6 % over 2 k).
  - `storm` (30 s, heavy): rain driven by three wind layers and four far thunder blasts (2.9, 12.6, 22.4,
    27.9 s; Friedlander waves at distance 22 m, lowpassed 3.6 kHz) with rolling tails; 26 / 47 / 27 %.
  - `swamp` (24 s): mud bubbles, ten frog croaks (110–175 Hz, pulsed 6–9 times a second), crickets, low air.
  - `fire` (22 s, heavy): flame roar and hiss (three flow layers), two crackle layers, 34 resin pops, six
    bigger bursts; 15 / 52 / 33 %.
- **The pack** (`foundry_cli pack sinew/foundry/pack.json -o sinew/assets/sounds`): reads the 52-sound
  `sinew/foundry/pack.json` (patch, title, set, variation seeds, dry), renders what changed (cache in
  `OUTDIR/.pack-cache.tsv`), checks every render against the rules, writes the WAVs, an OGG beside each WAV
  through ffmpeg, and `manifest.json` in the shape Studio reads. A full cold pack takes about 1 min 45 s
  here; a second run with nothing changed takes 0.03 s. `sinew/assets/sounds/` now holds 52 sounds, 267
  WAVs, 267 OGGs, `manifest.json` and `.pack-cache.tsv` (344 MB); the old M2 riff-era `build_place*.wav`
  files were removed. Sets in the manifest: fight, magic, creatures, building, city, nature.
- `progress/foundry/` still holds the working renders of every sound (269 WAVs, 0 issues in `ears/measure.py`,
  no true peak over −1 dBFS), plus `build_wall_row.wav`, `spell_medley.wav`/`.json` (from the Milestone 3
  turn) and the `v2/` backup.
- `progress/foundry/build_wall_row.wav` (3.23 s): nine `build_place_small` variations 0.26 s apart
  (each cut at 0.24 s with a cosine fade 0.085→0.19 s) then one large from `build_place_large-1`; peak
  0.87; the loudest 20 ms between hits is 21.7 dB under the quietest hit's loudest 20 ms.
- `progress/foundry/spell_medley.wav` (64.1 s, −19.1 LUFS, true peak −1.3 dBFS): every spell once in
  order (fire, ice, lightning, heal, curse, shield, vanish, summon, portal), wet, 0.302 s apart, portal
  with 15 ms fades; start times in `progress/foundry/spell_medley.json`.
- `progress/foundry/v2/`: the pre-Darker deliverables as they were (154 files), untouched.
- The older M3 working manifest in `progress/foundry/` was removed; the manifest that matters now is
  the pack's, in `sinew/assets/sounds/manifest.json`.

## Tests

- `patch.blood`, `json.blood`, `math.blood`, `wav.blood`, `space.blood`, `loudness.blood`: reader
  errors with positions, curve interpolation, WAV header/bytes, master fades/DC/end, LUFS and limiter.
- `render_tests.blood`: determinism, `vary` changes the bytes but not the loudness, ends/peak/DC/end
  level, loudness target, speed (5× real time minimum; typically 10–100×).
- `physics_tests.blood`: bigger body lower, harder contact brighter, bone < wood < steel ring length,
  grit energy runs down, blast energy under 150 Hz with a tail, plate brightness blooms with coupling
  and with a harder hit only, room tail; a skin and a string whose tension rises with the swing jump
  in pitch and fall back (bend); a tube's wah opens and closes its mouth and moves its resonances; the
  spell tail waits for its pre-delay, keeps its lows out, sings its resonator notes and climbs with
  shimmer; drifting walls change it; loopify hides the seam; crossfaded loops start on the continuation
  and wrap without a step.
- `dirt.blood`: the dirt law — more dirt gives more harmonics (odd and even), energy above 8 kHz grows
  monotonically by under 3 dB per step, a loud tone above the driven band passes clean with no aliasing.
- `rules.blood`: band shares of a known tone; a click and a hot end are flagged.

## Known weak spots (Milestone 4: plops, set (d), pack)

- Nobody has heard these: every judgement is a number (`foundry_cli report`, `ears/measure.py`). Whether
  the plops sound like dirt, whether the dark spells still read as their old characters, and whether
  `riders` sounds like horses is unverified.
- `spell_fire` misses its old −22 LUFS target on purpose: at −22 the 150 ms crest factor is clamped at
  about 8.2 dB by the limiter (rule needs ≥ 9), so its target is −23.0 (crest 9.2, margin 0.2 dB).
  Its tail correlation (0.58) and `spell_ice` (0.53), `spell_heal` (0.59) sit near the 0.63 limit;
  variations were chosen by seed among those that pass, as before.
- `spell_lightning`'s < 60 Hz share is 19 % (target “about 20”), crack 2–8 kHz 19 %; the dry body is at
  −22.1 LUFS. `spell_ice` still puts 19 % under 60 Hz (its ice body is low) and 78 % in 250 Hz–2 kHz.
- `portal` has no dark stage (it is a loop) and its low body is heavy: 41 % under 60 Hz, 60.5 % in
  30–90 Hz, centroid 681 Hz; the 60 Hz share is far above the spells' and may read as rumble rather than
  air. Its loop seam relies on `loopify` folding and the width envelope repeating each 20 s.
- Building: the three plops now match the sketch's bands within 8 points, but the dust/grit that is left and
  the 3 kHz top cut mean the 350 Hz–4 kHz content is only 2–9 % (the sketch's 350–1000 is 3–8 %); the large
  plop's weight falls to 52 Hz rather than the 46 Hz of the SOUNDS.md sentence, because the owner asked for
  the sub under 10 % (it is 2 %). `build_done`'s hum raises its level at 0.3 s to −13 dB (its chord is the
  point), `build_upgrade`'s first 60 ms only has to be audible (−22 dB, build-up), and `build_tick` is very
  dry (nothing at −60 dB by 0.3 s after a hit). All 18 plop variations were seed-selected to stay within
  8 points of the sketch target, so only some seeds of a given size fit.
- Fights: `riders` earth share is 82 % (rule ≥ 15 %) because its hoof thuds dominate; the tack jingle
  and snorts are very quiet (0.3 / 0.06–0.07 gain). `great_blow` and `blast` carry 14 % and 33 % under
  60 Hz (heavy is allowed). `sword_clash`, `sword_slide`, `shield_guard` are mono on purpose.
- `vanish` and `summon` pass `head_db` as normal sounds (not via the build-up exemption), but their
  `sub_body` margins are the thinnest of the spells (8.5 % and 7.8 % against 6 %).
- Creatures, City, Nature: the voices are the Foundry's two-mass throats and tubes throughout; Capture's
  held `growl` body and Bloodshot's `sing`/`bronze` players (both allowed) were not wired in, so the
  “singing” crowds and the “ringing bronze” are throat-plus-plate models, not captured or bowed voices.
  No rule checks what a bed contains or whether anything “plain returns”; the beds were only checked for
  length (≥ 20 s), loudness (−30 LUFS), crest/head, clicks and seam steps (≤ 0.003 at the wrap for the
  crossfaded loops), and probed for steadiness (per-second RMS spans: forest_day 2.0 dB, rain 1.8, city_day
  2.8, city_night 5.9, storm 6.3 — the last two driven by one-off events). `forest_day`'s birds only carry
  2–4 % of the energy above 1.2 kHz between them and the leaves dominate below; `troll` had to drop its bus
  dirt to 0.1 and shorten the steps to reach crest 9.4 at −16.4 LUFS; `dead_rise` runs 7.3 s after the dark stage; `bats` is all above 1 kHz with 8 % over 6 kHz (no
  lowpass needed); `gallows` puts 22 % under 60 Hz (wood body at 98 Hz).
- Pack: the pack's manifest loudness is the Foundry's own BS.1770 measure (not ffmpeg's), OGGs use
  ffmpeg's built-in experimental Vorbis encoder here (this ffmpeg has no libvorbis), and ffmpeg is run
  one file at a time; `pack.json`'s variation seeds are fixed lists chosen when the sounds were tuned, so a
  changed patch is re-rendered but its variations are not re-selected. `foundry` has no `sheet` or global
  `--report` command yet (only `pack`, `report`, `render`, `check`), and Music is not started.
- Master details from M2 still hold: limiter-bound sounds end 0.3–0.7 dB under −1 dBFS sample peak
  because of the true-peak guard; rendering is about 5–15× real time for long sounds on a loaded
  machine; `ears/measure.py` and `report` agree on clicks, bands and loudness.

## Siege variations fixed, and wet gore rebuilt from the sketches (job 0, then job G)

### Job 0 — the siege variations are no longer alike (`patchwork siege-variants`, `check_siege_var.py`, `sound_metrics.py`)

Canonical siege patches are untouched. Each of the six one-shot siege sounds now has **four variant patches**
(`patches/NAME_v1..v4.json`, listed under `pack.json` `variants` with the patch's own seed and `vary: 0`), so
each sound is 5 files (canonical + `-1..-4`); `-5..-8` were taken out of the pack/manifest and deleted from
`sinew/assets/sounds`. Variants move real things, not just the seed:
- `wall_fall`: 4, 7, 3 and 5 big blocks (canonical 6), different block times/order/pitches/gains; v4 has one
  very late block (2.28 s); lengths 3.15, 3.38, 3.35, 3.40 s (canonical 2.75 s, +3..24 %, within 25 %).
  The 100 ms level curves (dB, floor -60) now correlate at most **0.72** (pad-to-longest; 0.66 over common
  length), median 0.60, min 0.30 — before, all pairs were 0.999–1.00 and canonical vs `-3` differed by at
  most 1.7 dB in any 100 ms bin.
- `wall_crack`: crack body 3–4 breaks with different every/force, 2–6 chips at different times, lengths
  0.82–1.20 s, weight/brightness/dust balance moves.
- `ram_hit`: stays under 2 s (1.80–1.96 s); some blows shake more iron (v1: steel + partials + strap rattle
  + extra high steel partials and a sharp iron crack; v4: iron + splinters), others splinter more wood
  (v2: wood plate/noise/wood-tear bursts, less iron). Weight (plate/thump/low noise) is kept; v1/v4 targets
  are eased to -16.6/-16.35 LUFS so the heavier iron/splinter balance keeps crest ≥ 9.
- `ladder_set`: 1–4 bounces at different gaps/pitches, settle at different times, lengths 1.02–1.50 s.
- `ladder_fall`: 2–4 landings at different times/pans/pitches, 2–5 rail clacks, lengths 1.22–1.82 s.
- `tower_bridge`: slam at 0.24/0.28/0.42/0.50 s (canonical 0.36), 3–6 chain links, different whoosh and
  slam balance, lengths 1.20–1.72 s.

Measured on the 5 packed WAVs per sound (24 log bands 40 Hz–16 kHz, first 0.6 s, level matched, RMS of
the 24 band differences; LUFS from `report`):

| sound | before pairs min / median / max | after pairs min / median / max | pairs < 2 / > 5 | LUFS spread | lengths (canonical; variants) |
|---|---|---|---|---|---|
| `wall_fall` | 0.60 / 0.95 / 1.29 | **2.30 / 3.26 / 4.49** | 0 / 0 | 0.07 dB | 2.75; 3.15, 3.38, 3.35, 3.40 s |
| `wall_crack` | 1.19 / 2.29 / 3.80 | **2.36 / 3.00 / 3.86** | 0 / 0 | 0.03 dB | 1.00; 1.00, 1.18, 0.82, 1.20 s |
| `ram_hit` | 1.14 / 1.39 / 1.94 | **2.10 / 2.66 / 3.80** | 0 / 0 | 0.62 dB | 1.95; 1.90, 1.96, 1.80, 1.94 s |
| `ladder_set` | 0.94 / 1.60 / 2.24 | **2.21 / 2.97 / 4.31** | 0 / 0 | 0.06 dB | 1.25; 1.02, 1.50, 1.32, 1.10 s |
| `ladder_fall` | 0.80 / 1.17 / 1.72 | **2.26 / 2.66 / 3.96** | 0 / 0 | 0.06 dB | 1.50; 1.26, 1.82, 1.62, 1.22 s |
| `tower_bridge` | 0.92 / 1.62 / 3.43 | **2.06 / 2.51 / 3.76** | 0 / 0 | 0.07 dB | 1.40; 1.28, 1.72, 1.55, 1.20 s |

The "before" numbers are our measurement of the old packed WAVs (the owner's were 0.05–0.1 lower on most
pairs: e.g. wall_fall .6/.9/1.3, wall_crack 1.1/2.2/3.6); all after numbers are on the packed WAVs. All 30
siege renders pass `report` (0 clicks, 0 violations). `ram_hit`'s after median 2.66 and `ladder_fall`'s
2.66 / `tower_bridge`'s 2.51 are slightly under "median about 3" (all pairs 2.0–4.5, as asked).

### Job G — `squelch` and `spray` exciters (`blade.blood`, `patch.blood`, `render.blood`)

Two new exciters carry the blocks of `sinew/sketches/gore_sketch.blood`:
- `squelch` (`dur`, `rate`, `lo`, `hi`, `bright`, `tail`, `drive`, `bias`): pulses at uneven exponential
  gaps and widths into three time-varying state-variable resonances that wander log-uniformly between
  `lo..hi`, `hi..hi*2.4` and 2.6–5.2 kHz; a fast-open/uneven 28 Hz breath envelope; then the thick `tanh`
  stop (`drive`/`bias`, mean removed, peak-normalised). A light 3-tap smoothing at the end takes the
  sample edge off the dirtiest spikes (no clicks).
- `spray` (`count`, `dur`, `spread`, `peak`, `lo`, `hi`): `count` tiny filtered-noise drops at Gamma(1.6)
  times, random duration 1.2–6 ms, log-uniform centre between `lo` and `hi`, amplitude random and falling
  with time; no tones, no even spacing; each drop has a 0.4 ms cosine attack.
Both are continuous sources (peak-normalised, take a layer gain) and are unit-tested only through the
existing 40 tests (`blood test foundry` passes).

`patchwork gore` rebuilds `blood_splat` (splat A/B/C) and `body_fall` (fall A/B/C) from the sketch distributions
with `squelch`/`spray` layers, `raw: true` for the after-dirt layers (spray, lumps, mail, C's wet tail and
spray), `gore_cfg.json` holding the per-variant Foundry calibration, and the 24-band distance/band-target
optimisation in `polish_splat.py` / `refine_fall.py` / `polish_slot.py`. File names and loudness targets
stay (`blood_splat` -20 LUFS, `body_fall` -17, both `heavy: true`). Composition (5 files each):
- `blood_splat`: canonical **C**; `-1` kind A (quick, light, one squelch, no lumps); `-2` kind B, `-3`
  kind B (two squelches, two lumps, ~110–150 spray drops); `-4` kind C (three squelches, three lumps, C's
  late wet tail and spray). Event times, durations, counts and sizes differ in every file.
- `body_fall`: canonical **C**; `-1` kind A (no mail, four soft masses: knees/trunk/shoulder/arm at
  0, k, k+..., each with its squelch and the cloth swell); `-2` kind B, `-3` kind B (armor mail rattles on
  trunk/shoulder/arm); `-4` kind C (heavier mud, 14-count mail, late squelch + spray). Hit times, gains,
  squelch lengths, mail counts and lump sizes differ in every file.

Compared with the mean of the three matching sketch renders (hit_shape's three zones: 0–60, 60–160,
160–360 ms from the peak-aligned start; 20 ms level curve over the first 0.3 s):

| sound / variant | kind | s | LUFS | peak @ | worst band diff vs kind mean | env diff (dB) | clicks / violations | 2.5–6 kHz zone % |
|---|---|---|---|---|---|---|---|---|
| `blood_splat` (canon) | C | 0.98 | -20.1 | 0 ms | 10 | 2.6 | 0 / 0 | 8, 23, 35 |
| `blood_splat-1` | A | 0.60 | -20.0 | 0 ms | 10 | 2.3 | 0 / 0 | 18, 25, 43 |
| `blood_splat-2` | B | 0.80 | -20.0 | 0 ms | 10 | 1.5 | 0 / 0 | 4, 31, 40 |
| `blood_splat-3` | B | 0.80 | -20.0 | 0 ms | 9 | 2.8 | 0 / 0 | 2, 30, 48 |
| `blood_splat-4` | C | 0.98 | -20.0 | 0 ms | 9 | 2.7 | 0 / 0 | 7, 26, 38 |
| `body_fall` (canon) | C | 1.38 | -17.0 | 100 ms | 5 | 1.9 | 0 / 0 | 0, 1, 1 |
| `body_fall-1` | A | 1.02 | -17.1 | 100 ms | 9 | 3.1 | 0 / 0 | 1, 0, 1 |
| `body_fall-2` | B | 1.16 | -17.0 | 140 ms | 8 | 2.1 | 0 / 0 | 1, 2, 2 |
| `body_fall-3` | B | 1.16 | -17.0 | 120 ms | 7 | 2.9 | 0 / 0 | 0, 0, 0 |
| `body_fall-4` | C | 1.38 | -17.1 | 140 ms | 12 (at the limit) | 3.4 | 0 / 0 | 1, 3, 2 |

- Band target (every band every zone within 12 points of the sketch kind mean): **met everywhere**; the
  worst is `body_fall-4` at exactly 12 points (zone 0: 38/38/20/3/1/0 against C's 50/39/8/2/1/0).
- 20 ms level target (mean |dB| over first 0.3 s ≤ 4 dB): **met**, worst 3.4 dB (`body_fall-4`), then
  3.1 (`body_fall-1`); `blood_splat` variants 1.5–2.8 dB.
- Pairwise 24-log-band distances (first 0.6 s, level matched, RMS dB, over all 10 pairs of the 5 files):
  `blood_splat` **2.26 / 3.39 / 5.16** (min/median/max), `body_fall` **2.24 / 4.65 / 5.74** — every pair
  within 2–6 dB. LUFS spread 0.07 dB and 0.04 dB.
- The sketch files themselves vary more than the 12-point band target from their kind mean (splat A up to
  25 pts, fall C up to 20 pts); our variants sit closer to the mean than the sketches do. Before this
  rebuild, `blood_splat` held 3/10/10 % at 2.5–6 kHz across zones 0/1/2 (sketch C mean 3/33/31 %) and its
  level at 0.3 s was about -40 dB (sketch C mean about -20 dB); old `body_fall` lacked the fall's weight
  and timing (40–150 Hz 26/24/5 % vs sketch C mean 50/69/66 %, with 34/34/33 % at 400–1000 Hz vs 8/6/5 %,
  and 1/8/9 % at 2.5–6 kHz vs the sketch C mean 1/1/1 % — a single early hit with half its energy above
  400 Hz instead of four low thuds over 0.3 s).

### `sword_flesh_heavy` and `arrow_flesh` — same fault, squelch added (`patchwork squelch-flesh`, `sinew/patchwork/squelch_flesh.blood`)

Measured with `hit_shape`: both had almost no 2.5–6 kHz (the wet-hit signature) and a drum-like decay, so
the same `squelch` layer was added (raw, after the bus dirt); the bus dirt, hit and the rest of each patch
stay. Before → after (canonical, zone 0/1/2 2.5–6 kHz %, and env near 0.3 s):
- `sword_flesh_heavy`: 3/0/0 % → **5/22/36 %**; zone 2 floor before about -41 dB at 0.3 s, now around
  -35..-27 dB (400–1000 Hz in zone 1 43 % → 36 %); peak 121 ms, crest 15.9, clicks 0.
- `arrow_flesh`: 0/0/0 % → **8/37/66 %**; env at 0.3 s before about -45 dB, now about -24..-32 dB; zone 0
  still 3 % (the hit is at t = 0); peak 32 ms (< 0.05 s), head 0, clicks 0.
Both were trimmed to 5 files to honour "at most 5 files a sound": `sword_flesh_heavy` keeps seeds 1137,
1548, 1685, 1822 (the four that pass with the squelch; the other four seeds clicked on the sharp squelch
pulses and were dropped), and `arrow_flesh` keeps variant patches `v1, v3, v5, v8` (pair diffs 2.16 / 2.53
/ 4.22 dB, all 9 patches pass `report` with 0 clicks). All squelch parameters are in `sinew/patchwork/squelch_flesh.blood`.

### Pack and tests

`pack.json` now lists `variants` (4 each) for the six siege sounds, `blood_splat` and `body_fall`;
`sword_flesh_heavy` and `arrow_flesh` also have 5 files each; all other sounds are untouched. `-5..-8`
WAV/OGG files for those ten sounds were deleted from `sinew/assets/sounds`. `blood check` passes,
`blood test foundry` passes (40 tests), and `foundry_cli pack sinew/foundry/pack.json -o sinew/assets/sounds`
**exits 0**, writing **76 sounds, 458 WAVs + 458 OGGs + manifest.json** (24-bit/48 kHz WAVs,
Vorbis beside them). Jobs 5–8 are not started; the next list is `house_fall`, `ice_break`, `horse_neigh`,
`horse_gallop` (loop), `battle_far` (loop) and `body_water` (renamed `water_fall`).

Still not heard by a person: the new siege variants, the rebuilt wet gore, and the squelched flesh hits
are verified by these numbers only (`hit_shape`, `report`, `place.py`, band/time measurements).

## The calm set (S1 soft blows, S2 touches, S3 battle_calm)

### S1 — soft blows: one stage in `pack`, no new patches (`foundry/soft.blood`, `foundry_cli/pack.blood`)

`pack.json` entries may say `"from": "<sound>", "soft": {"attack_ms", "cut", "length", "width", "level"}` instead of a
patch. `pack` finds the source sound's pack entry, renders its canonical + first three variants/seeds in memory, and
runs `foundry.soft_stereo` on each finished stereo buffer, writing `NAME_soft.wav`, `NAME_soft-1..3.wav` (plus OGGs and
cache lines; cache key `soft-v4:…`, so unchanged sources are not repacked). The stage follows `sinew/sketches/soft_sketch.blood`:
a zero-phase FFT tilt (size = next power of two ≥ 2·len; `(1 + 10^(-cut/20)(f/1500)²)/(1+(f/1500)²)` /
`sqrt(1+(f/4200)⁴)` · `(1−e^(−(f/45)²))`), `press` (4 ms hanning envelope, ratio .45), `round_in` (attack over
`attack_ms`), cut to `length` with the sketch's exponential/linear tail, mid/side `width`, then the loudest 0.4 s RMS
levelled to `level` dBFS. Two small safety guards follow the sketch steps (because the sketch's own output can break
the targets on the current sources): (a) if the 2–6 kHz share is over 7.9 %, a zero-phase 2nd-order 2500 Hz low-pass
and re-level; (b) `limit_ceiling` + re-level until the sample peak is ≤ −8 dBFS (0.388 ceiling). Guard (a) is there for any file over
7.9 % at 2–6 kHz (with `bone_break`'s cut raised from 14 to 17 dB as the owner asked, the largest share is now 6.6 %
and the guard does not fire); guard (b) fires on `armor_hit_soft` and `bone_break_soft` (all their peaks end at
−8.22 dBFS). `body_fall_soft` reads the new `body_fall` (with squelch). SOFT values used:
sword_clash 7/8/.30/1, shield_block 6/13/.26/1, armor_hit 6/13/.24/1, sword_flesh 8/8/.26/1, bone_break 5/17/.18/1,
bow_shot 5/6/.24/1, arrow_hit 5/6/.24/1, body_fall 9/6/.50/.9, all level −27.

Every soft file (4 per sound = 32 files), on the packed WAVs (2–6 kHz share = energy 2–6 kHz / 40 Hz–16 kHz;
heard length = last 20 ms window above −40 dB of its loudest):

| sound | length s | 0.4 s RMS dBFS | peak dBFS | 2–6 kHz % | heard s | pairs min/med/max dB | misses |
|---|---|---|---|---|---|---|---|
| `sword_clash_soft` | 0.30 | −27.00 | −11.0..−10.4 | 1.1–1.9 | 0.24–0.26 | 2.27 / 2.43 / 3.29 | — |
| `shield_block_soft` | 0.26 | −27.00 | −10.4..−8.2 | 2.0–3.6 | 0.20–0.21 | 2.62 / 3.18 / 3.31 | — |
| `armor_hit_soft` | 0.24 | −27.00 | −8.2..−8.2 | 3.2–4.1 | 0.15–0.17 | 1.53 / 2.93 / 3.15 | — |
| `sword_flesh_soft` | 0.26 | −27.00 | −10.5..−9.2 | 0.9–2.7 | 0.23–0.25 | 2.10 / 2.64 / 3.32 | — |
| `bone_break_soft` | 0.18 | −27.00 | −8.2..−8.2 | 4.2–6.6 | 0.12–0.14 | 1.96 / 2.50 / 3.06 | — |
| `bow_shot_soft` | 0.24 | −27.00 | −13.7..−12.4 | 0.5–0.8 | 0.22 | **1.41** / 2.65 / 3.90 | pair min 1.41 < 1.5 |
| `arrow_hit_soft` | 0.24 | −27.00 | −12.0..−11.3 | 0.1–0.1 | 0.20–0.23 | 2.12 / 2.36 / 4.21 | — |
| `body_fall_soft` | 0.50 | −27.00 | −14.8..−12.6 | 0.1–0.5 | 0.46–0.49 | 2.44 / 4.31 / 5.77 | — |

All soft files: loudest 0.4 s at −27.00 ±0.01 dBFS, 0 clicks, start/end samples at zero; heard length ≤ 0.49 s
(limit 0.45 s for the seven, 0.6 s for `body_fall_soft`). **Miss:** `bow_shot_soft` has one pair at 1.41 dB
(below 1.5); its source `bow_shot` is already too alike (its first four files have pair min 1.40 dB), so it is
reported, not forced.

### S2 — touches (`patches/touch_wood|stone|cloth|iron.json`, `patchwork calm`; new reference touch)

Rebuilt to the updated `sinew/sketches/soft_sketch.blood` `touch()`: wood = three short thumps (205/430/690 Hz) + noise
350–1700 Hz; stone = soft 170 Hz knock + noise 430–1000 Hz + grit noise (520–1300 Hz) after 26 ms; cloth = slow
noise 260–1500 Hz + low 120 Hz weight + a second slower noise after 45 ms; iron = faint 190 Hz knock + noise 600–2200
Hz + five short partials 521/733/1127/1741/2390 Hz (taus 8–22 ms, random phase, no shared note). Each is 0.22 s,
`city`, patches calibrated so the loudest 0.4 s RMS is −33 dBFS; `lowpass` none (the Foundry noise order 2 gives
the band shape); no note / no ringing: all touches are down 40 dB from their loudest by 0.13 s and 20 dB by 0.10 s
(iron 0.06 s). Each has canonical + 3 seed variations (seeds 601–603; cloth 624, 632, 634 to stay in its centre band).

| touch | s | 0.4 s RMS dBFS | peak dBFS | spectral centre Hz (canonical; 4 files) | 2–6 kHz % | heard (−40 dB) s | pairs min/med/max dB |
|---|---|---|---|---|---|---|---|
| `touch_wood` | 0.22 | −33.00..−32.95 | −12.4..−10.0 | **514**; 503–521 | 0.6–1.3 | 0.08 | 2.30 / 2.67 / 3.50 |
| `touch_stone` | 0.22 | −33.11..−32.97 | −11.6..−9.6 | **780**; 752–856 | 0.5–0.9 | 0.11 | 1.81 / 2.22 / 2.88 |
| `touch_cloth` | 0.22 | −33.06..−33.00 | −13.8..−11.6 | **763**; 763–785 | 1.6–2.8 | 0.13 | 1.58 / 1.81 / 2.35 |
| `touch_iron` | 0.22 | −33.00..−32.98 | −11.7..−9.4 | **898**; 897–904 | 0.9–2.2 | 0.10 | 2.85 / 3.30 / 4.53 |

Targets: wood 400–600, stone 650–1000, cloth 600–800, iron 700–950 Hz — all met by every file. Cross-material
24-band distances: canonical pairs wood–stone 5.83, wood–cloth 6.28, wood–iron 8.19, stone–cloth 7.66,
stone–iron 5.19, cloth–iron 9.89 dB; over all 16×16 cross-material pairs the min is **4.32 dB** (target ≥ 4).
All 16 files pass `report` (0 clicks, 0 violations); LUFS targets −29.9..−30.5. `patch.blood` now allows patches
from 0.06 s (was 0.5 s; previous patches unchanged) and `loudness_lufs` treats a sound under 400 ms as one 400 ms
block padded with zeros, so the short touches master and report correctly (existing tests pass).

### S3 — `battle_calm`, 24 s loop (`patches/battle_calm.json`, `patchwork calm`, new `crowd` exciter in `crowd.blood`)

Rebuilt after the owner rejected the first version as a rumble (36/57/6/0/0/0). New exciter **`crowd`** does what
`men()` in `sinew/sketches/battle_bed_sketch.blood` does: `count` voices, each a short (0.35–1.1 s) rough sign-plus-noise
tone at 95–215 Hz with a swelling/random-walk pitch, through an open-mouth band-pass (formant centre 420–640 Hz,
band `0.72..1.5`×centre), wrapped over the buffer, RMS-normalised per voice and summed; then a 1900/1300 Hz-range
2nd-order low-pass plus 60 Hz high-pass (`cut`, here 1300 Hz) and an optional gentle far tilt (`shelf_hz` 500, `shelf`
0.35) so the mass sits as low as the sketch's hall reverb does. Two `crowd` layers of 620 voices each (left/right,
`pan ±0.85`) carry the voices; they are the loudest layer.
`battle_calm` is one `city` loop, 1288 layers, `loop` + `loop_xfade`, room 0.55 / 1.7 s, width 2.0, `lowpass` 2600:
- voices: 2 × `crowd` 620, cut 1300, shelf 500/0.35, slow wave 5 s / 2.2 dB;
- iron cloud: 16/s very smooth dull clanks (thump 125–185 Hz + noise up to 1300–1750 Hz, 0.45 s, long 8–20 ms
  attacks), slow wave 6 s / 2 dB;
- wood/flesh cloud: 13/s smooth low thuds (thump 112–170 Hz + noise 160–520 Hz), slow wave 4 s / 2 dB;
- feet: two 55–190 Hz noise floors, slow wave 9 s / 2 dB; air: two 250–1100 Hz noise floors, slow wave 3 s / 2 dB.
There is no one-off opening event; every component is a cloud or a periodic wave around the 24 s ring. Raw layer
energies match the sketch weights exactly: voices 0 dB, iron **−4.04 dB**, wood **−6.02 dB**, feet **−11.00 dB**,
air −13.02 dB (energy fractions 0.564 / 0.222 / 0.141 / 0.045 / 0.028 vs the sketch's 0.56 / 0.22 / 0.14 / 0.04 / 0.03).

| measure | target | `battle_calm` |
|---|---|---|
| length / level | 24 s, −30 LUFS | 24.000 s, **−30.00 LUFS**, peak 0.155, 0 violations, 0 clicks |
| bands 20–120 / 120–350 / 350–1000 / 1000–2500 / 2500–5000 / 5000–10000 Hz (`place.py`) | sketch 10 / 54 / 32 / 3 / 0 / 0, each within 6 | **8 / 55 / 33 / 4 / 0 / 0** (diffs −2 / +1 / +1 / +1 / 0 / 0) |
| loud bands (A) | sketch 1 / 17 / 66 / 13 / 2 / 1 | 0 / 16 / 65 / 18 / 0 / 0 |
| `events` per band (`place.py`) | below 1.6 in every band | **1.4 / 0.3 / 0.0 / 0.1 / 0.8 / 0.6** |
| `move` per band | — | 12 / 9 / 6 / 9 / 13 / 13 dB |
| loudest 50 ms over median 50 ms | ≤ 8 dB | **5.01 dB** |
| energy over 2.5 kHz | ≤ 5 % | **0.051 %** |
| seam WAV L / R (step / p99) | ≤ own p99 | .00038/.00393 = **0.10**; .00061/.00405 = **0.15** |
| seam decoded OGG L / R, frames | ≤ own p99, same length | .00180/.00397 = **0.45**; .00098/.00397 = **0.25**; 1152000 = 1152000 |

Planned `battle_far` still not made. `blood test foundry` passes **42 tests** (adds the crowd exciter test); `blood
check` passes; full pack exits 0 with 89 sounds, 507 WAVs + 507 OGGs. Not yet heard by a person: this rebuilt
`battle_calm` is verified by these numbers only.

### Manifest and pack

All 13 new entries carry `"calm": true` in `pack.json` and `manifest.json` (`pack` emits the field only for `calm`
entries; soft entries also carry `from`/`soft`). Checked that Studio's reader tolerates the unknown field: the
`@derive(std.Json)` decoder (`std.json.decode`, `deny_unknown_fields` default false) decodes a manifest containing
`"calm": true` without error (tested in a standalone Blood script). New entries sit in their sets: the eight
`*_soft` blows in `fight`, the four touches and `battle_calm` in `city`. `blood check` passes, `blood test foundry`
passes **42 tests** (adds the soft-stage and crowd-exciter tests), and the release `foundry_cli pack sinew/foundry/pack.json -o
sinew/assets/sounds` **exits 0** with **89 sounds, 507 WAVs + 507 OGGs + manifest.json** (unchanged sounds stayed
cached; only the new files and loops were rendered). Not yet heard by a person: the whole calm set is verified by
these numbers only.
## `house_fall`, kept from the last five calm sounds

Of the five calm sounds made in that pass only `house_fall` is still in the pack: canonical
`patches/house_fall.json` + `patches/house_fall_v1..v4.json`, pack entry with `variants` (each patch seed, `vary:
0.0`) and `calm: true`, generated by `patchwork last5`. The made versions of `ice_break`,
`horse_neigh`, `horse_gallop` and `body_water` did not hold against real recordings (too much sub-bass, three chirps
instead of a neigh); their pack entries and all 20 of their patches were removed by `patchwork update-pack --table found` (checked
first that nothing else in `sinew/` used them) and replaced by the found recordings below.

**Levels.** The brief set levels by the loudest 0.4 s RMS window, not LUFS; each patch's `lufs` was calibrated
until that measure hit the brief (±0.04 dB), then the peak was checked against −6 dBFS. `house_fall` targets:
−22.39, −22.41, −21.29, −21.99, −20.49 LUFS; lengths 2.40 / 2.45 / 2.20 / 2.42 / 1.95 s.

**Design.** Opening wooden snap; the frame giving way as two `rub` grooves slipping down through wood `plate`/`bar`
bodies; 5, 6, 6, 6, 4 beam breaks at uneven times (`crack` body + low thump + two noise bursts + a short damped
partial cluster); 6–9 boards/planks after the breaks (`modes` bar wood + noise + soft thump); dust from two low/mid
noise bands, `grit`, and a faint air noise. After the `hit_shape` comparison the thumps were halved and the groove,
beam and board layers lifted into 150–1000 Hz so the energy sits in timber, not sub-bass. Lowpass 2600.

**Measured on the packed files** (`check_last5.py`, `house_fall` rows):

| sound | lengths (s) | loudest 0.4 s RMS | peak dBFS | >2.5 kHz | variant pairs min / med / max |
| --- | --- | --- | --- | --- | --- |
| `house_fall` | 2.40 / 2.45 / 2.20 / 2.42 / 1.95 | −20.00 all five | −9.04 .. −6.51 | 0.06–0.45% | 3.20 / 3.61 / 5.37 dB |

Every patch passes `foundry_cli report` with no violations and 0 clicks; crest150 11.7–13.7, head −3.8..0.0 dB.

**Real comparison** (`reference/hit_shape.py`): against the three CC0 collapse recordings in
`reference/real/collapse/` (SSE Library DESTRUCTION, CC0 1.0, measuring only). Zone 1/2/3 six-band shares
(40–150, 150–400, 400–1k, 1–2.5k, 2.5–6k, 6–16k Hz):

| file | zone 1 | zone 2 | zone 3 |
| --- | --- | --- | --- |
| `house_fall.wav` | 15, 45, 33, 7, 0, 0 | 4, 57, 32, 7, 0, 0 | 2, 65, 24, 9, 0, 0 |
| wooden building collapses quickly | 3, 83, 9, 5, 1, 0 | 13, 55, 18, 13, 0, 0 | 6, 29, 39, 25, 1, 0 |
| wall falls down | 24, 73, 2, 0, 0, 0 | 53, 40, 5, 3, 0, 0 | 13, 71, 13, 3, 0, 0 |
| mine tunnel, wooden beams | 45, 52, 2, 0, 0, 0 | 126, 7, 3, 3, 0, 0 | 18, 36, 15, 29, 2, 0 |

Whole-file shares: `house_fall` `[9, 64, 21, 5, 0, 0]` (v1 `[18, 55, 20, 6]`, v2 `[7, 40, 38, 14]`, v3
`[19, 42, 29, 10]`, v4 `[9, 45, 31, 14]`) against quick collapse `[9, 51, 16, 20, 4, 0]`, wall falls
`[18, 60, 15, 6, 0, 0]`, mine tunnel `[23, 23, 17, 32, 5, 0]`. Still less 1–2.5 kHz than the closest real take.

## Found sounds

Four sounds are not rendered at all: their five versions are real recordings cut, softened and looped by
`sinew/sketches/found_sounds.blood` and left in `sinew/foundry/found/` with `found/README.md` naming each source (SSE Library
ANIMALS, ICE, WATER on archive.org; USC Cinema / Sunset Editorial; CC0 1.0). Nothing in `found/` is written by the
pack. `pack.json` entries look like:

```json
{"name": "horse_gallop", "title": "Horse gallop (soft earth)", "set": "fight",
 "found": ["found/horse_gallop.wav", "found/horse_gallop-1.wav", "found/horse_gallop-2.wav",
           "found/horse_gallop-3.wav", "found/horse_gallop-4.wav"],
 "loop": true, "calm": true, "source": "SSE Library (USC Cinema, archive.org), cut and softened", "licence": "CC0 1.0"}
```

`ice_break`, `horse_neigh` and `body_water` are the same without `"loop"` (`horse_neigh` keeps `set: creatures`).
Paths in `found` are relative to `pack.json`; the k-th path becomes `NAME.wav`, `NAME-1.wav`, … `NAME-4.wav`.

**What the `found` stage does** (`foundry_cli/pack.blood`, `pack_found`; reader `foundry.read_wav` in
`foundry/wav.blood`):

- The reader accepts PCM WAV, 48 kHz, stereo, 16 or 24 bit. A missing file, a non-PCM file, a wrong sample rate, a
  non-stereo file, another bit depth or a truncated data chunk is a plain error naming the file, exit code 1, and the
  sound gets no manifest entry. Examples:
  `foundry pack: found/rate.wav: sample rate 44100 Hz, need 48000 Hz`, `foundry pack: found/mono.wav: 1 channel(s),
  need stereo`, `foundry pack: found/nope.wav: cannot read found file: ...`.
- The packed WAV is the source file copied byte for byte: no level, no trim, no filter, every sample identical.
- Manifest `length` (frames / 48000, to 3 decimals), `peak` (max |sample|, 2 decimals) and `loudness`
  (`foundry.loudness_lufs`, 1 decimal, the same ITU-R BS.1770 gate the Foundry's own report uses) are measured from
  the file's samples; `source` and `licence` come from the entry; `seed` is 0; `calm` and (for `"loop": true`)
  `loop_points` are emitted as for rendered entries.
- Cache key for each packed file: `found-v1:NAME:index:count:loop:len:h1:h2`, where `len:h1:h2` are a length and two
  rolling hashes over every byte of that source file. A changed file therefore packs again (tested: one flipped
  sample in a copy repacked), an unchanged non-loop file stays cached, and a loop entry is always copied, encoded
  and re-checked.
- OGG is written by the same `to_ogg` as every other sound (ffmpeg libvorbis q5). Non-loop OGGs decode with the
  usual small Vorbis tail padding (0–41 frames here, as for other short sounds). With `"loop": true` the packed file
  must be 4.000 s (192000 frames) and the decoded OGG is held to the same count and to the per-channel seam rule by
  `ensure_ogg_loop_st` (the last sample is nudged in an OGG-only re-encode if Vorbis drifts; the WAV is not touched).

**Measured on the packed files** (`progress/foundry/tools/check_found.py`; all 20 WAVs byte-identical and
sample-identical to their `found/` source):

| sound | WAV frames main, v1..v4 | decoded OGG frames | length | manifest loudness / peak |
| --- | --- | --- | --- | --- |
| `ice_break` | 61981, 64471, 66493, 60251, 70199 | 62016, 64512, 66496, 60288, 70208 | 1.291 / 1.343 / 1.385 / 1.255 / 1.462 s | −25.5 LUFS / 0.36 |
| `horse_neigh` | 94559, 103545, 86562, 92840, 91199 | 94592, 103552, 86592, 92864, 91200 | 1.970 / 2.157 / 1.803 / 1.934 / 1.900 s | −21.8 LUFS / 0.20 |
| `horse_gallop` | 192000 × 5 | 192000 × 5 | 4.000 s × 5 | −26.0 LUFS / 0.33 |
| `body_water` | 52800 × 5 | 52800 × 5 | 1.100 s × 5 | −25.0 LUFS / 0.44 |

`horse_gallop` seams (all five: WAV and decoded OGG 192000 frames = 4.000 s): WAV wrap step L/R in 16-bit counts
4/17, 6/2, 7/9, 7/7, 13/5 against p99 342/374, 356/392, 343/361, 331/362, 362/369; decoded OGG wrap step L/R
0.00083/0.00201, 0.00008/0.00078, 0.00071/0.00140, 0.00131/0.00186, 0.00459/0.00085 against p99 0.0102–0.0120.
`ensure_ogg_loop_st` reported nothing on either pack run.

**Tests and pack.** `blood test foundry` has the new reader test in `wav.blood` (a hand-built 16-bit stereo 48 kHz
WAV reads back sample-exact, including 32767 and −32768; a 44100 Hz copy and a mono copy are refused): **43 tests
pass, 0 fail**. `blood check` passes. `./foundry_cli pack sinew/foundry/pack.json -o sinew/assets/sounds` exits 0
twice: **94 sounds, 532 files** (532 WAV + 532 OGG); the second run leaves the 15 cached non-loop found WAVs alone
and copies, encodes and re-checks `horse_gallop` (loop) again. The manifest keeps 94 sounds with the four found entries carrying `source`, `licence`,
`calm: true`, and `loop_points 0.0–4.0` on `horse_gallop`.
