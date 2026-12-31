# Sinew

Music and sounds for games, made from physics. Strings, pipes, plates, drums and voices are computed while you play: nothing in the app
is a sample. Written in [Blood](https://blood-lang.org) with [Vein](https://github.com/jersco/vein). It makes the music and sounds of
[Protect the Blood](https://github.com/jersco/protect-the-blood).

| Folder | What it is |
|---|---|
| `sinew/` | the app: play, edit and export songs, browse the game's sounds, turn any recording into an instrument |
| `sinew/engine` | 23 instruments and the score player, also as `sinew_cli render SCORE -o FOLDER --stems` |
| `sinew/foundry` | game sounds from models of steel, wood, stone, flesh, fire and beasts: `foundry_cli pack` |
| `sinew/capture` | learns the body of a recorded sound and rebuilds it as an instrument, without keeping the recording |
| `sinew/scores` | songs the app plays |
| `sinew/compose` | the songs, written by hand: `songwrite SONG --sound OUT.wav`, and `songwrite ear`, which checks the notes |
| `compose/` | the singers the songs are built from, and `master.sh` for the last gain |
| `music/` | finished music for the game |
| `reference/` | measuring tools, sketches, and where to find the free recordings we measure against |
| `ears/` | measures finished sound |

`SPEC.md`, `SOUNDS.md`, `FOUNDRY.md` and `CAPTURE.md` hold the plans. Sinew is new and changes every day.

## Build

With Blood and Vein installed, in `sinew/`: `vein check`, `vein test`, and `scripts/build_web.sh` for the web app. The sounds are in the
repository as OGG; `foundry_cli pack` makes them again, with WAV.

## Licence

MIT, see `LICENSE`, except the singers in `compose/voices/` (VocalSet, Wilkins, Seetharaman, Wahl and Pardo 2018, CC BY 4.0): `music/the-black-ferry.opus` is built from their voices, so keep that credit when you use it. Sounds and music here are free to use under the same licence. `reference/bloodshot` holds parts of Bloodshot (MIT, see
the licence there). Fonts: SIL Open Font License. Some instruments were fitted to CC0 recordings (`reference/real/SOURCES.json`); no
recording is inside.
