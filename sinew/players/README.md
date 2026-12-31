Players from Bloodshot (~/Code/bloodshot, commit 8f83c9d, MIT, Copyright (c) 2026 Anomaly; LICENSE beside this; keep the notice
wherever the code goes). `audio/` is pkg/audio unchanged but for paths. `ens/ensemble.blood` is src/audio/ensemble.blood with
one change: a note may stand between crest and release (`hold_s`). `ens/main.blood` is ours:

    blood build ens.main -o ens --release        (in this folder)
    ens EVENTS.txt SECONDS OUT.f32               one line an event: kind start crest hold end hz db pan [a b]

Kinds: bow, sing (vowels a e i o u, from and to), brass (interval, grit), drum, bronze. All in tune within 8 cents (bronze to 26).
Against real notes: the bow at A2 is 5.1 dB from a VSCO cello (ears like).
