# Real instruments to measure against

Sinew ships no samples. These recordings teach the numbers and are never copied into `sinew/`.

- `real/`: 92 notes, sorted by our instruments, from the Versilian Community Sample Library and VSCO 2 Community Edition, both
  CC0 1.0 (public domain). `real/SOURCES.json` gives for each its address, licence, the pitch heard (`midi_heard`: trust it over
  the file's name, which is often an octave off) and the time it takes to rise.
- `iowa-*/`: University of Iowa Musical Instrument Samples, free for any project.
- More: `VCSL.json` and `VSCO-2-CE.json` list every file of the two libraries. An address is
  `https://raw.githubusercontent.com/sgossner/LIBRARY/master/PATH` with the path URL-encoded. Take single files as needed, under
  15 MB each, and add them to SOURCES.json. Iowa has the guitar (MISguitar.html) and the bass clarinet (MISbassclarinet.html).
- Not found under a free licence: waterphone, hurdy-gurdy, shawm, lute, taiko. Nearest kin: wine glasses, bowed psaltery, bowed
  vibraphone and ocean drum; bassoon and reeds of the organ; strumstick, harpsichord and folk harp; concert bass drum and tom.

`python3 reference/like.py REAL.wav OURS.wav [--midi N]` tells how a note starts, sounds and dies, and gives one number, `far`:
the mean difference in dB over 8 bands and 5 windows of time. Checked against the owner's ears: the piano A4 they called plinky
is 9.3 from the real one, the one they liked better 7.3, a flute 13.2. **Aim under 6 for every instrument at low, middle and
high, soft and loud, against the nearest real note, and always look at `rise_ms`: a rise that is too quick is what sounded
plinky.** One real player also differs from another by 3 to 6, so do not chase 0. Rooms differ: ignore what only a room explains.
