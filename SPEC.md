# Sinew

A web studio that makes music for games out of simulated instruments. No samples, no recorded sound: every note is
calculated from strings, hammers, bars, skins, reeds and air. A score goes in; a mix, separate stems and seamless loops
come out as WAV. Written in Blood with Vein, in `sinew/`.

What it looks like: `reference/opus_65.png` and `reference/opus_110.png`, described in full under "The look".

## Parts and owners

| Folder | What | Owner |
|---|---|---|
| `sinew/engine/` | Pure Blood package `engine`: score, instruments, room, WAV. No UI, no clock, no FFI | Engine |
| `sinew/wasm/` | Package `sinew_wasm`: the `@export` functions, built to `sinew/synth/engine.wasm` | Engine |
| `sinew/cli/` | Package `sinew_cli`: renders a score to WAV files without a browser | Engine |
| `sinew/scores/` | Scores | Engine writes `scores/test.json` only |
| `sinew/scripts/` | `build-engine.sh` (Engine), others as needed | Engine |
| `sinew/synth/` | Vein plugin: worker pool, playback, scopes, downloads (`synth.js`, `worker.js`, `synth.blood`) | Studio |
| `sinew/*.blood` | The app | Studio |

Do not edit the other owner's folders. `workspace.blood` and `package.blood` at `sinew/` are Studio's; Engine's packages
are found by a member line `"engine", "wasm", "cli"`, already agreed: Engine adds that line first thing, once.

## The score (the contract)

JSON, written by people and by agents. Unknown fields are errors that name the field; every error says where.

```json
{
  "title": "Night Watch", "subtitle": "Title screen", "seed": 7,
  "room": { "size": 0.6, "damp": 0.4, "wet": 0.2 },
  "scenes": [
    { "name": "Planning", "about": "Felt piano and rain", "color": "5aa9e6", "bpm": 100, "beats_per_bar": 4, "bars": 8,
      "parts": [
        { "instrument": "piano", "gain": 0.8, "pan": -0.2,
          "controls": { "felt": [[0, 0.9], [16, 0.2]] },
          "notes": [[0, 1.5, 57, 0.6], [1.5, 0.5, 60, 0.5]] }
      ] }
  ]
}
```

- A note is `[beat, beats long, midi pitch, velocity 0..1]`; beats count from the scene's start and may be fractions.
- `controls` are lines of `[beat, value 0..1]` points, straight between them; a missing one has the instrument's default.
- Scenes follow each other. A scene is `bars * beats_per_bar * 60 / bpm` seconds. Notes ring on past its end, over the
  next scene. The piece ends when the last tail falls under -70 dB, at most 8 s after the last scene.

## Instruments

Twelve, always in this order (the index is used everywhere). Each is a physical model, never a wavetable, a sample or
bare sine waves with an envelope. Two or three controls each change the physics, not an EQ afterwards.

| # | id | Name | Model | Controls |
|---|---|---|---|---|
| 0 | `piano` | Concert piano | Stiff strings (2-3 a note, slightly apart) and a nonlinear felt hammer, soundboard modes | `felt` (soft wide hammer to bare), `pedal` |
| 1 | `strings` | Strings | Bowed string with a stick-slip friction curve, body modes, several players apart in tune and time | `bridge` (sul tasto to ponticello), `pressure`, `vibrato` |
| 2 | `clarinet` | Bass clarinet | Reed as a pressure valve on a cylindrical bore (odd harmonics) | `breath`, `growl` |
| 3 | `flute` | Boehm flute | Air jet with a delay on an open bore, with turbulence noise | `air`, `flutter` |
| 4 | `vibes` | Vibraphone | Bar modes (1 : 3.98 : 9.9 ...), mallet contact, spinning resonator discs | `mallet`, `motor` |
| 5 | `harp` | Concert harp | Plucked string, pluck place, body | `place`, `harmonic` |
| 6 | `bass` | Upright bass | Plucked or bowed thick string, fingerboard slap, big body | `mute`, `bow` |
| 7 | `guitar` | Noir guitar | Electric string, magnetic pickup, damped palm, small amp with a spring | `mute`, `drive` |
| 8 | `brushes` | Brushes & rain | Wires dragged and tapped on a skin; drops falling on glass. 36 tap, 38 sweep, 42 rain for its length | `rain`, `stiff` |
| 9 | `frame` | Frame & snare | Circular membrane modes with air; 36 frame drum, 38 snare with wires, 37 rimshot, 76 block | `tension`, `wires` |
| 10 | `taiko` | Taiko & thunder | Big two-headed drum, pitch falls after a hard hit; 36 low, 38 high, 41 rim, 48 thunder | `size`, `hit` |
| 11 | `waterphone` | Waterphone | Bowed rods over a pan of moving water that bends the modes; 49 bowed cymbal | `tilt`, `bow` |

What counts as right, each with a test:

- Pitched notes over their usual range are within 5 cents of the equal-tempered pitch (A4 = 440). Tune by measuring the
  model and correcting its length or tension, with fractional delays where delays are used.
- Harder notes are brighter as well as louder. Notes start without a click and are damped as the real thing is.
- Nothing is ever NaN, infinite or above 4.0 before the gain. Models that feed back stay stable at every control value.
- The same score and seed give the same bytes. Randomness comes only from the seed and the note's place.
- All twelve sound equally loud at velocity 0.7 and gain 1, within 3 dB of -20 LUFS or a simple K-weighted RMS.
- Speed matters: at least 20x real time for each instrument in wasm for a part with 4 notes at once.

`reference/spike/` is a working string in Blood compiled to wasm: about 690x real time for one string.

## Engine API

48,000 Hz, stereo, f32. Pure functions:

- `engine.Score.read(bytes: [u8])`, failing with an error that has words for people
- `engine.render_part(score, scene, instrument) -> engine.Stereo { left, right }`: that part alone, with gain, pan and the
  room, and its whole tail. The room is linear, so the stems added together are exactly the mix.
- `engine.mix(score) -> Stereo`, `engine.stem(score, instrument) -> Stereo`: whole piece, parts laid at their scene's start
- `engine.loop(score, scene, instrument or all) -> Stereo`: exactly the scene's length, with the tail wrapped round onto the
  start, so that it repeats without a seam
- `engine.wav(stereo) -> bytes`: 24-bit PCM with a header; loops carry a `smpl` chunk
- Mixes and loops of all instruments get one gain so that the peak is at most -1 dBFS; no limiter. Stems of one piece
  share the mix's gain.

## Wasm exports (the contract between Engine and Studio)

`scripts/build-engine.sh` builds `synth/engine.wasm` (`wasm32-unknown-unknown`, cdylib, release) in under a minute.
Memory: `blood_alloc(n, 16) >>> 0`, `blood_free(p, n)`; call `__wasm_call_ctors()` once. All return -1 on an error.

- `sinew_check(score, len, out: u8*, out_len) -> i32`: 0, or the length of a UTF-8 error written to `out`
- `sinew_frames(score, len, scene: i32, instrument: i32) -> i32`: frames that the part needs, 0 when it has none
- `sinew_part(score, len, scene, instrument, left: f32*, frames, right: f32*, frames) -> i32`: frames written
- `sinew_note(instrument, midi: f32, velocity: f32, seconds: f32, a: f32, b: f32, c: f32, left*, frames, right*, frames) -> i32`:
  one note for the keyboard; a, b, c are the controls in the order above
- `sinew_loop(score, len, scene, instrument (-1 for all), left*, frames, right*, frames) -> i32`

## Plugin `synth`

Loads `engine.wasm` once (`"web_later"` in `plugin.json`) in a pool of module workers (hardware threads minus two, 1 to 8).
Each job is one scene and instrument. A part whose part of the score has not changed is not rendered again. Playback is
Web Audio: one buffer source for each part, into one gain for each instrument, one analyser each, then the master.

Calls: `Load { score }`, `Play { from }`, `Pause`, `Seek { at }`, `Level { instrument, gain }`, `Mute`, `Solo`,
`Loop { scene }` (-1 is off), `Note { instrument, midi, velocity, a, b, c }`, `Export { what }` with mix, stems, loop
(scene) and loop stems. Events: `Rendering { done, total }`, `Ready { seconds }`, `At { seconds }` about 10 times a second
while playing, `Ended`, `Exported { name }`, `Failed`. Stems download as one uncompressed zip.

Views, drawn on a canvas from the analysers at the screen's own rate, without a message to the app:
`Scope { color }` (the big one) and `Stem { instrument, color }` (a card's line and its meter). They rest when nothing plays.

## The look

A dark score desk, 16:9 first, made for 1280 to 1920 wide, and usable at 390 wide (cards two across, page scrolls).

- Ground #05080f with a faint blue glow; panels #090d16, 1 px edge #1b2331, corners 10. Thin corner brackets on the page.
- Top left: title in heavy geometric capitals, first word in gold #f2c46d, the rest white; under it a line in grey.
  Top right: transport, `01:05.0 / 02:33 · 100 BPM` in small mono, and Export.
- Scope panel, about 40% of the height: a badge `04 // THE TAP`, the scene's sentence in bold, at right in mono
  `ACTIVE STEMS: 04/12 · STEREO 48 kHz`. In it a faint grid, 72 frequency bars mirrored about the middle line with caps
  that fall slowly, and over them two waveforms, left in the scene's color with a glow and right in near white.
- Twelve cards, 6 by 2: name in capitals, two or three words about how it plays now, a small waveform, an 18-step meter
  with a white peak that holds and falls, a lamp at top right. A card is dim while silent; when it sounds it gets its own
  color on the edge, a glow and bright text. Colors: 5aa9e6 e0a03c e8754a 3cc4a4 a07be8 e8d36a e0923c 34c48c 6aa9e8 f08048
  e84a5a e05a9a.
- Bottom: the scenes in proportion to their length, each with its time and name over a colored bar: bright where played,
  dim ahead, a white diamond at the playhead. Click or drag to seek. The scene's color tints the scope, badge and edge.
- What the video does not have, and a tool needs: a click on a card opens the instrument (keyboard to play with mouse and
  computer keys, its controls, level, mute, solo); a click on a scene can loop it; an editor of the score as text with the
  error shown in place; open, save and three starter scores. Export offers mix, stems, and a loop of a scene.
- Everything works from the keyboard, with names for screen readers. Space plays. Motion is quiet with Reduce Motion.

## Its own look (from the owner: "more its own thing a bit", and the first version "looks fire")

The layout, the dark ground, the scene colors and the glow stay. Where this differs from "The look", this wins.

- **The scope is twelve sinews.** Twelve strands are stretched from edge to edge across the panel, one for each instrument
  in order, low instruments thicker and lower down. Each is moved by its own instrument's waveform, still and hair-thin at
  its ends, and is a dim fibre while silent. When it sounds it takes the instrument's color, thickens a little and glows; a
  hard hit sends a short bright flash along it. Strands may swing across each other. The 72 frequency bars stay behind
  them, very faint; the two master waveforms go.
- **Each card shows what is really moving**, in place of the same line for all: piano, strings, harp, bass and guitar a
  string between two pegs, plucked, struck or bowed; clarinet and flute a tube with its standing wave; vibraphone a bent
  bar; frame drum and taiko a skin seen at an angle, with ripples; brushes and rain drops and rings on glass; waterphone
  rods over a tilting water line. Few thin lines, drawn from the analyser, all in one hand. The 18-step meter stays.
- **Color of its own:** the gold becomes ember #ff6a4d for the title's first word, the diamond and the focus ring; plain
  text becomes bone #f1e9de in place of white. Instrument and scene colors stay.
- With Reduce Motion the strands only change color and thickness. Everything holds 60 frames a second at 1600x900.

## Goth, dark and moody (from the owner, and it wins over both sections on the look)

A chapel at night with an instrument in it. The layout, the twelve strands and the drawings on the cards stay. Moody comes
from darkness, a little warm light and fine line work: no skulls, bats, dripping blood or fake parchment, and nothing that
costs legibility.

- **Ground:** black with a breath of violet, #070609, in place of navy. No blue glow. Light comes from below, as from
  candles: a low, wide glow of oxblood #3a0a12 at the foot of the page, about 35% strong, that wavers slowly and never
  regularly. The corners fall to pure black. A very slow drift of thin smoke behind the panels, barely seen.
- **Type:** Grenze Gotisch (reference/fonts/GrenzeGotisch-wght.ttf, OFL, licence beside it: ship both) for the piece's title,
  scene names and the names of the instruments, in upper and lower case as written ("Night Watch", never capitals: a
  blackletter in capitals cannot be read). Weight 600 to 700; the title about 52 px, instruments 19, scenes 18. Small text
  and numbers stay in Inter and the mono.
- **Color:** bone #e2d9cb for text, ash #857d78 for quiet text, blood #c41e2c for the title's first word and the main
  button, candle #f0b66a only for what is alive now: the playhead, a flash on a strand, focus. This replaces ember.
- **Instruments are stained glass:** their colors go deeper and a little dusty: piano moonlight #8fa3c4, strings garnet
  #b23a48, clarinet rust #b5583a, flute verdigris #5f9c86, vibes amethyst #8b6bb8, harp old gold #c2a14d, bass umber
  #a8703c, guitar moss #7f8f4e, brushes rain #6f93a8, frame bone #b9a68c, taiko crimson #9e2233, waterphone drowned teal
  #3f7f86. Scenes take theirs from the same set.
- **Cards are windows:** each has a thin pointed arch with simple tracery drawn inside it, and the instrument's drawing
  stands in the arch. Silent, the window is dark lead and the glass hardly shows. When it sounds, light comes through
  the glass from behind, strongest in the middle, and spills a little on the frame. Edges are hairlines, corners square
  or cut at 45 degrees: no round, bubbly corners anywhere.
- **The scope is the nave:** the strands hang in the dark between two slender pillars, the frequency bars behind them rise
  as faint organ pipes, and a hard hit lights the smoke for a moment.
- **Timeline:** scenes are cut by small pointed marks. The playhead is a small candle flame that wavers with the loudness.
- Everything moves slowly except what the sound moves. Reduce Motion stops smoke and wavering. 60 frames a second at 1600x900.
  Text keeps a contrast of 4.5 to 1.

## The look is settled; function and quality come first

The owner, on 28 December: "Let's just roll with it and focus on functionality and quality". So no more redesign: new
pages use what is in look.blood, and visual work is only for faults (cut text, clipping, poor contrast, dropped frames).
In order of weight: it sounds right; nothing is lost (unsaved work survives a reload and a mistake can be undone); what
is exported drops into a game as it is; every control does what it says at once; errors say what to do.

## Worked by agents

Read "An agent does the sound design" in SOUNDS.md. It holds for every part: what the app can do, files and the command line
can do too.

## How to work

- `export PATH=/Users/jeremysco/Code/vein:/Users/jeremysco/.blood/bin:$PATH`. In `sinew/` use `vein check`, `vein test`,
  `vein build web`, and `vein blood ARGS` for the packages that are no app.
- Blood is new: do not guess its syntax. Read `/Users/jeremysco/.blood/toolchains/v0.0.25/share/skill/SKILL.md` first,
  then `blood guide TOPIC` and `blood show --sig NAME`. Vein's docs are `/Users/jeremysco/Code/vein/docs/` (`start.md`,
  `agents.md`, `styling.md`, `components.md`, `plugins.md`, `testing.md`), its examples `/Users/jeremysco/Code/vein/gallery/`.
- Nothing outside `sinew/` is changed: not Vein, not the other apps. No git commits, no publishing, no new downloads.
- Run slow commands that do not depend on each other at the same time, and keep a script that measures under a minute. Do
  not leave out a test to save time. Leave no server running when you finish.
- Do the work yourself, without subagents. Finish only when check and tests pass; say plainly what is not done.

**The computer is the owner's and in use.** Four agents work on it at once, and the load has been over 100. At most 4 processes
at a time for each agent, no busy loops, no whole re-render or whole test run when one file changed (the whole run once, at the
end), and close browsers and servers you started.
