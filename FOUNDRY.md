# The Foundry: wild sounds for the game

The twelve instruments obey the real world. The Foundry uses the same kind of physics and then breaks one law at a time:
a bell that gets heavier while it rings, a throat four metres long, a string that tightens as it dies. That is what makes
a sound both believable and like nothing heard before. No samples, no wavetables. Blood, in `sinew/foundry/`.

## Three parts that snap together

A patch is one or more layers of **exciter -> body -> space**, each with numbers that move over the sound's length.

| Exciters: what puts the energy in | Physics |
|---|---|
| `strike` | Nonlinear contact (Hertz): mass, hardness, bounces that come closer together |
| `scrape` | Stick-slip friction with speed and pressure, over a rough surface |
| `blast` | Friedlander pressure wave, then the ground's answer and turbulent fire |
| `flow` | Turbulence shed at speed / size (Strouhal), so a faster or thinner blade whistles higher |
| `grit` | Many small random collisions whose energy runs down (PhISEM): gravel, mail, bones, embers |
| `throat` | Two-mass vocal folds that can go chaotic (subharmonics, growl), driven by lung pressure |
| `bubbles` | Minnaert bubbles of many sizes, rising in pitch as they near the surface: blood, mud, potions |

| Bodies: what rings | Physics |
|---|---|
| `modes` | 20 to 200 modes from a shape (bar, plate, bell, shell, membrane) and a material (steel, bronze, wood, bone, stone, glass, ice, flesh): stiffness, density, and damping that grows with frequency |
| `plate` | A plate whose modes feed each other when hit hard, so that brightness blooms late, as in a gong or thunder sheet |
| `string` | As in the engine, with tension that may change while it sounds |
| `tube` | Kelly-Lochbaum tract with a moving shape: mouths from a wolf's to a troll's |
| `crack` | A body that breaks: modes split into smaller, higher ones at random moments |

| Laws to break | |
|---|---|
| `mass`, `size`, `tension` over time | The thing grows, shrinks or tightens while it sounds |
| `time` | Damping turned negative for a while: it swells out of nothing before the blow |
| `morph` | One material's modes slide into another's: bronze to flesh, bone to glass |
| `couple` | Two bodies driving each other: a throat that rings a bell |

Space: distance (air takes the highs, the ground sends one reflection), room (a small network), and width.

## Patches

A patch is JSON: `{ "name", "seconds", "seed", "layers": [{ "at", "gain", "pan", "exciter": {...}, "body": {...}, "laws": {...} }], "space": {...} }`.
A value is a number, or `[[second, value], ...]`. `vary` 0..1 changes the seed's part of everything a little, so that a
game never plays the same blow twice. Unknown fields are errors that name the field.

## What to make

**SOUNDS.md is now the list, with rules on length, loudness, key and looping, and it wins over the table below**, which says
more about some of the same sounds.

## The first sixteen, for Protect the Blood

| File | What |
|---|---|
| `sword_clash` | Two blades meet and slide off each other |
| `great_blow` | A heavy blow lands: air, mail, flesh, and the ground |
| `gore` | Wet: something is opened that should not be |
| `shield_guard` | A blow stopped dead on wood and iron |
| `knife_throw` | Thin, fast, past the ear, into wood |
| `arrow_volley` | Forty arrows go up, a breath, forty come down |
| `vanish` | A person folds out of the world: sound sucked backwards into a point |
| `kings_call` | A shout too big for a man, that rings the bronze around him |
| `door_barred` | An iron bar drops into its hooks; then one ram against it |
| `blast` | A great explosion: flash, chest, dirt raining down |
| `troll` | A huge throat, half words, half stones |
| `wolf` | A howl that ends somewhere a wolf cannot go |
| `dead_rise` | Many dry throats and bones coming up through earth |
| `horses` | Riders at a gallop go by, left to right |
| `castle_rises` | Stone grows: blocks knock into place and the pitch climbs to a chord |
| `blood_moon` | 12 seconds, a stinger for the night: a bowed plate far too large, a heartbeat, a choir of tubes |

## What counts as right

- Never NaN or infinite, no digital click at either end, no DC, peak at -1 dBFS, the end under -60 dB.
- Same patch and seed, same bytes. `vary` really changes it, and it stays the same thing.
- Physics tests: a bigger body is lower; harder contact is brighter; bone, wood and steel ring in that order of length;
  a faster blade whistles higher; a bigger bubble is lower.
- At least 5x real time, natively.
- No model listens to it. It is judged by numbers from `ears/measure.py` against what the event physically is, and by the
  owner's own ears on the progress videos.
