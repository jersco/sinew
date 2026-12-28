# Capture: from a recording to an instrument

Give it a sound, such as a pan lid, a gate, a gong or a growl. It works out what rang and what hit it, throws the
recording away, and leaves a physical body that can be played at any pitch, hit harder, made of something else, grown to
the size of a house, or crossed with another. In Blood, in `sinew/capture/`.

## What it learns

| Kind | Found by | Kept as |
|---|---|---|
| `struck` (bells, pans, drums, plucked things, clanks) | Peaks followed through time; a straight line through each one's level in dB gives its decay | up to 120 modes: Hz, seconds to fall 60 dB, gain, phase; close pairs that beat are kept as pairs |
| `held` (voices, wind, bowed, engines) | The pitch over time, the strength of its harmonics, and the noise between | a source (pitch line, roughness, breath) and a body (tube reflections by linear prediction), so that a new pitch keeps the same mouth or box |
| the attack of both | What is left after the modes or harmonics are taken away | noise in 24 bands with an envelope each: the hit, the scrape, the breath |

It chooses the kind itself and says how sure it is; the caller may say otherwise. A `.body.json` holds: `name`, `kind`,
`root` (midi, may be a fraction), these numbers, `source` (where the recording came from) and `licence`. No samples of the
recording are ever in it.

## What can be done with a body

`capture.note(body, midi, velocity, seconds, change) -> stereo`, where `change` has:

- `size`: bigger is lower and rings longer. `material` 0 to 1: flesh, wood, bone, stone, glass, bronze, steel, by how damping
  grows with frequency. `hardness` and `place` of the blow. `tension`: spreads the modes. `drive`: loud modes feed high ones.
- `mix(a, b, t)`: one body turning into another. Modes are paired by order and strength, moved in log frequency and log decay.
- Harder is brighter, not only louder. Pitches far from the root keep the attack's noise nearly where it was.

## Command line

`capture_cli learn IN.wav -o X.body.json [--kind struck|held] [--source TEXT] [--licence TEXT]` prints what it found and how
close the rebuilt sound is; `play X.body.json MIDI VELOCITY SECONDS -o OUT.wav [--size ...]`; `mix A B T MIDI -o OUT.wav`;
`tune X.body.json NOTES.json -o OUT.wav` plays `[[seconds, seconds long, midi, velocity], ...]`.

## What counts as right

- Made-up sounds with known modes come back: frequency within 2 cents, decay within 10%, gain within 1 dB, down to 40 dB
  under the strongest; pairs 1 Hz apart are found as pairs when the sound is long enough; noise at -40 dB does no harm.
- A made-up vowel at 110 Hz, played again at 220 Hz, keeps its formants within 5%.
- Real ones: mean difference of a log spectrogram (64 bands from 40 Hz to 16 kHz, down to -60 dB, both at the same loudness)
  under 5 dB for struck sounds and 7 dB for held ones, printed by `learn`.
- Same input, same bytes. Never NaN. A silent, very short, clipped or stereo file, 16, 24 and 32 bit, gives a sound or an
  error in words. Learning 5 seconds takes under 5 seconds.
- It suits one sound at a time. A whole song or many things at once is refused or marked as unsure, not turned to mush quietly.

## The workbench (Studio, later)

A page beside the score: drop a file or choose a body, see its modes as lines that ring, choose what hits it, turn size,
material and the laws of the Foundry, play it on the keyboard, and keep it. A kept one becomes a thirteenth instrument for
scores, or a sound to export for a game. Where a sound came from and its licence stay with it.
