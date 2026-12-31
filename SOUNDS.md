# The sound of the game

A medieval world seen from above. The owner's words: crazy magic for fighting, swords hitting each other, light medieval
music, nature under the main sounds, cool city sounds, and fun building sounds that may be bassy and electronic.

One idea holds it together: **the land is wood, string and air; the city is stone and bronze; magic and building are the
same world with its physics bent.** So a spell is a bell or a throat gone wrong and never a space laser, and a building
lands with a sub-bass that is a drum far too big to exist.

## Rules for everything

- Seen from above, many things happen at once. A fight sound is under 0.8 s with its point in the first 30 ms, and leaves
  room: weight under 150 Hz only for great blows, blasts and building.
- What is heard often has 5 variations, not copies: `vary` and the seed.
- Everything that has a pitch is in D dorian (D E F G A B C), so that magic and building always fit the music.
- Loudness: -16 LUFS for great moments, -20 for ordinary ones, -23 for music, -30 for beds of nature and city. Peak -1 dBFS.
- Beds and music loop without a seam. Beds are at least 20 s, and nothing in them is so plain that its return is noticed.

## The list

| Set | Sounds |
|---|---|
| **Fight** | `sword_clash` `sword_slide` `sword_flesh` `great_blow` `shield_guard` `knife_throw` `arrow_volley` `arrow_hit` `gore` `riders` |
| **Magic** | `spell_fire` (a roar through a glass throat), `spell_ice` (glass that grows and cracks, rising), `spell_lightning` (a plate torn, then thunder in D), `spell_heal` (bowed bronze and warm tubes, opening upwards), `spell_curse` (a choir breathing in, sinking), `spell_shield` (a bell struck backwards that stays humming), `vanish`, `summon`, `portal` (a loop) |
| **Creatures** | `wolf` `troll` `dead_rise` `kings_call` |
| **Building** | `build_place` (wood knock and a sub drop D2 to D1), `build_stone` (block, grit, bass), `build_tick` (hammers in time, one bar at 96), `build_done` (a rising D chord of blocks turning into bronze, big sub at the end), `build_upgrade`, `build_wrong` (a short dull no), `castle_rises`, `door_barred` |
| **City** | `city_day` (bed: far voices from tubes, hooves, a smith, carts), `city_night` (bed: a few steps, a dog, embers, wind), `smith`, `market`, `church_bell`, `crowd_cheer` |
| **Nature** | `forest_day` (birds as small whistling tubes, leaves), `forest_night`, `river`, `wind_hill`, `rain`, `storm` |
| **Music** | `theme` (light: lute, recorder, dulcimer, frame drum over `forest_day`), `town`, `night`, `battle`, `victory` (6 s), `defeat` (8 s) |

The first to be made, one from each side: `sword_clash`, `spell_fire`, `build_place`, `build_done`.

## From the owner after the first film: funkier building, vibier spells

**Building is funky.** It wins over the plainer words in the list.
- The voice is a rubbery bass: a thick slack string or a big skin whose tension jumps up at the hit and falls back (the
  "bwow"), through a tube whose mouth opens and closes (the "wah"). Wood knocks, stone clicks and a small bronze bell play
  around it like a tiny drum kit.
- It has a groove: 96 beats a minute, sixteenths swung about 58%, ghost notes, and a gap before the last hit.
- `build_place` is one fat plucked bass note with a slide into it and a click on top. Its variations take different notes
  (D, F, G, A, C), so that placing walls quickly plays a riff. `build_tick` is a one-bar loop with a pocket. `build_done` is
  a one-bar bass lick that lands on a bronze chord. `build_upgrade` is the same lick, higher and with one more turn.
- Still heard on a phone: the slide and the wah live between 200 Hz and 2 kHz.

**Spells hang in the air.** Dry and sharp at the front, so that a fight stays readable, then a long dreamy tail.
- The space is physical but impossible: a hall whose walls drift (slow chorus), whose echoes climb an octave (shimmer), or
  that breathes with the spell. Wide, 2 to 4 s to fall 60 dB, darker as it fades, nothing under 180 Hz in it.
- The tail sings: its resonances sit on notes of D dorian, with a ninth or an eleventh for the haze.
- The tail starts 30 to 60 ms after the hit and at least 9 dB under it. The spell's own body still keeps to 0.8 s: only
  the tail is longer. Each spell comes as `NAME.wav` with its tail and `NAME_dry.wav` without, for busy fights.
- Fire: embers that ring. Ice: glass bells drifting apart. Lightning: the sky answers in chords. Heal: the widest and
  warmest. Curse: the tail runs backwards into the hit. Portal: nearly all tail.

## Darker (from the owner, 28 December, and it wins over everything above)

"Those might be too funky for building. I just want very satisfying sounds, like buildings plopping down almost. And make
these sound a bit more distorted, dark, moody, because our game's kind of gory and goth. Make the music fit that vibe."

**Building plops.** No riffs, licks, wah or swing any more. A building lands: one weighty, satisfying PLOP.
- Anatomy: the contact (a dull knock of wood and stone, 0 to 30 ms, that swells in 2 to 5 ms), the plop (a hollow closing,
  its note running up within 70 ms), the weight (a big skin whose pitch falls to 82, 62 or 46 Hz in 20 to 40 ms and is gone
  in 0.2 to 0.4 s), and what settles (grit and a breath of dust, 50 to 250 ms, quiet). Then silence: 0.35 to 0.75 s in all.
- Three sizes, `build_place_small`, `_medium`, `_large`, each with 6 variations a little apart in pitch (within a tone), so
  that a row of walls feels like handfuls of the same earth. The owner chose the
  dark slam, chunkier, with a little plop in it: `chunk` in sinew/sketches/chunk_sketch.blood, in its dirtiest form (`more=1`). It lands twice, corner then weight.
- `build_done`: one huge plop, a rattle of chains, then a low dark bronze chord (D, A, F) that hums for 1.5 s. `build_upgrade`:
  stone grinding upwards for 0.5 s, then the plop and an iron clang. `build_tick`: dull hammers, uneven, no groove.

**Dirt.** Everything gets a grain of distortion, from physics: a skin or string that hits its limit, a loose rivet that
buzzes, a plate that folds, a cone that tears. Low and middle parts are driven and the top stays rolled off, so that it is
dark and thick and never fizzy. Even harmonics as well as odd (lopsided). A little on wood and steel, much on magic. Peaks
stay alive: crest factor at least 9 dB in the first 150 ms.

**Dark.** The center of everything moves down: spells to a centroid of 400 to 1200 Hz, with a low body on D1 to D2, and tails
that sour as they fade (they sink by up to 40 cents and beat). Spaces are crypts and wet stone, not halls of light. Ice cracks
like bone. Healing is a warm wound closing, low voices over a drone, still a relief. Gore is wetter, with sinew and snap.

**The key** becomes D minor with the flat second: D Eb F G A Bb C. Eb is the note of dread: magic, curses and battle lean on it.
Dorian's B natural is gone.

**Music.** Slow and heavy, still medieval. Drones under almost everything, bowed low strings close to the bridge, a detuned
felt piano, a cracked church bell, frame drum and taiko like a heartbeat, a lone recorder or voice high above that never quite
resolves. Fifths, bare octaves, Eb against D. Light music exists only as a memory: one small tune (`theme`) that is whole in
`town` by day, broken at night, and buried under distortion in battle. 56 to 84 beats a minute; battle 100 to 120 in a limping
five or seven.

## Medieval instruments

After the twelve: `lute` (pairs of gut strings), `recorder` (air jet on an open tube, purer than the flute), `dulcimer` (many
steel pairs, small wooden hammers), `hurdygurdy` (a rosined wheel, drones and a buzzing bridge), `shawm` (double reed on a
cone), `bells` (hum, prime, tierce, quint, nominal). They get the next numbers, 12 to 17. The numbers of the first twelve
do not move.

## An agent does the sound design

Everything a person can do in the studio, an agent can do from the command line, without a screen, and sees in numbers what
came of it. This is a rule for every part of Sinew.

- Scores, patches, bodies and packs are plain JSON files with readable errors. No setting lives only in the app.
- `pack.json` names every sound of a game: its patch, score scene or body, variations, loudness, loop or not, and where it
  goes. `sinew pack pack.json -o OUT` makes what has changed since the last time, all cores at work, and writes
  `manifest.json` with each file's length, loudness, peak, loop points, seed, source and licence.
- `--report` prints one line of JSON for each sound: loudness, peak, clicks, bands, attack time, length, and what breaks a rule
  above. The exit status is 1 if any does.
- `sinew sheet pack.json -o sheet.wav` plays them all one after another with a list of times, for a film or a listen.
- The app keeps names for everything on it, so that `vein do see`, `tap` and `type` can work it too, and it opens the same files.

## Music is composed by hand (wins over "Darker" where they differ)

The owner on the three starter songs: "a bit not smooth on the ears ... compose it nicely". Measured against 74 real pieces, they
held notes a semitone apart 30 to 54% of the time (real music 0 to 4%), and hardly ever brought an idea back. The cause was the
rule above that Eb should grind against a D drone. So:
- No held semitones. Eb comes as a chord (Eb major, then A7, then D minor) or as a passing note. In minor, C# before home.
- The conductor composes all songs, by the skill `composing` (~/.agents/skills/composing/SKILL.md). Agents write no music; for tests
  they use compose/ash_and_candle.py's notes. `python3 compose/ear.py SCORE.json` checks any score.
- Dark comes from the harmony, a falling bass, low register, space and the bell; dirt sits on one layer, the tune stays clear.
