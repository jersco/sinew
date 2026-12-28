#!/usr/bin/env python3
"""Eight wolf variation patches: different animals and calls. Pure howl voices (thump with Hz curves),
soft swell from nothing, no dirt, no low shadow under the pitch. Top pitch 330..620 Hz, length 2.2..5 s:
breaks upward at the start, falls in two steps, a far one, and a pack of three entering one after another."""
import os, json
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
PATCHES = os.path.join(ROOT, 'sinew', 'foundry', 'patches')

def thump(hz, am_hz=0.0, am_depth=0.0, tau=30.0, rise=0.0006):
    e = {"type": "thump", "hz": hz, "drop": 0.0, "tau": tau, "rise": rise, "vary_pitch": 0.0}
    if am_hz: e["am_hz"] = am_hz; e["am_depth"] = am_depth
    return e

def swell(S, rise=0.45, hold=1.0, fall_start=None, fall=0.55, wob=None):
    """Gain curve that swells from 0 over `rise` seconds, holds with a slight waver, and falls to 0 at S."""
    fs = fall_start if fall_start is not None else S - fall
    pts = [[0.0, 0.0], [rise * 0.12, 0.006], [rise * 0.32, 0.035], [rise * 0.5, 0.12], [rise * 0.68, 0.30],
           [rise * 0.85, 0.62], [rise, 0.88], [min(fs, rise + 0.25), 1.0]]
    return pts, fs, hold, wob

def gcurve(S, pts, fs, end=0.0, wob=None):
    """Linear rise to 1 at fs, hold/wobble until S*0.7, then cosine-ish fall to 0 at S."""
    out = [list(p) for p in pts]
    out.append([round(fs, 3), 1.0])
    if wob:
        for t, v in wob: out.append([round(t, 3), v])
    out.append([round(S - 0.0, 3), 0.0])
    return sorted(out, key=lambda p: p[0])

def clean_gain(pts, S):
    """Ensure starts at 0 and ends at 0, strictly increasing time."""
    d = {}
    for t, v in pts:
        t = max(0.0, min(S, t)); d[round(t, 4)] = v
    ts = sorted(d)
    out = [[0.0, 0.0]] if ts[0] > 0 else []
    for t in ts:
        if t == 0.0: out.append([0.0, 0.0 if d[t] < 0.02 else d[t]])
        else: out.append([t, d[t]])
    if out[-1][0] < S - 1e-6: out.append([round(S, 3), 0.0])
    out[-1][1] = 0.0
    return out

def voice(hz, S, rise, pan, fall_start=None, am_hz=3.4, am_depth=0.12, t_off=0.0, gain_scale=1.0,
          hold=1.0, wob=None, level=1.0):
    """Build one howling voice layer. hz curve times are relative to the voice's own start (shifted by t_off)."""
    end = S - t_off
    ts = [t for t, f in hz]; fs_ = [f for t, f in hz]
    hzc = [[round(t, 3), f] for t, f in hz if t < end - 1e-6]
    if not hzc or hzc[0][0] > 0: hzc.insert(0, [0.0, float(np.interp(0.0, ts, fs_))])
    hzc.append([round(end, 3), float(np.interp(end, ts, fs_))])
    fs = (fall_start if fall_start is not None else end - 0.5)
    pts = [[0.0, 0.0], [rise * 0.12, 0.006 * level], [rise * 0.32, 0.035 * level], [rise * 0.5, 0.12 * level],
           [rise * 0.68, 0.30 * level], [rise * 0.85, 0.62 * level], [rise, 0.88 * level],
           [min(fs, rise + 0.25), 1.0 * level]]
    if wob:
        for t, v in wob: pts.append([t, v * level])
    pts.append([end, 0.0])
    g = clean_gain(pts, end)
    return {"at": round(t_off, 3), "gain": g, "pan": pan, "exciter": thump(hzc, am_hz=am_hz, am_depth=am_depth)}

def make(name, S, voices, room=0.16, room_decay=1.6, width=1.5, lufs=-20.0):
    patch = {"name": "wolf", "seconds": S, "seed": 101 + int(name.split('_')[1]), "lufs": lufs, "set": "creatures",
             "heavy": False, "layers": voices, "space": {"room": room, "room_decay": room_decay, "width": width}}
    with open(os.path.join(PATCHES, name + '.json'), 'w') as f:
        json.dump(patch, f, indent=1); f.write('\n')

# 1: yearling; short, breaks upward early from F4 to C5, ends a little above where it started
S = 2.4
v1 = voice([[0.0, 336.0], [0.16, 344.0], [0.22, 350.0], [0.42, 520.0], [0.62, 523.0], [1.0, 523.0], [1.35, 512.0],
            [1.7, 494.0], [2.05, 466.0], [S, 440.0]], S, rise=0.30, pan=-0.1, fall_start=1.72, am_hz=4.1, am_depth=0.13,
           wob=[[0.95, 0.92], [1.25, 1.0]])
v1b = voice([[0.0, 524.0], [0.5, 527.0], [1.0, 520.0], [1.5, 500.0], [S, 470.0]], S, rise=0.36, pan=0.18, fall_start=1.78,
            am_hz=4.6, am_depth=0.1, t_off=0.05, level=0.28)
make('wolf_1', S, [v1, v1b])

# 2: big old male; long and low, rises gently to G4, holds, falls in two steps near the end
S = 4.8
v2 = voice([[0.0, 350.0], [0.45, 354.0], [0.85, 362.0], [1.35, 378.0], [1.85, 388.0], [2.3, 392.0], [2.9, 392.0],
            [3.25, 364.0], [3.62, 364.0], [3.9, 352.0], [4.25, 350.0], [S, 349.0]], S, rise=0.55, pan=-0.08,
           fall_start=3.95, am_hz=3.0, am_depth=0.13, wob=[[2.4, 0.94], [2.7, 1.0]])
v2b = voice([[0.0, 351.0], [1.0, 355.0], [2.0, 368.0], [2.6, 368.0], [3.2, 354.0], [S, 349.0]], S, rise=0.7, pan=0.2,
            fall_start=3.85, am_hz=2.6, am_depth=0.1, t_off=0.12, level=0.22)
make('wolf_2', S, [v2, v2b])

# 3: stressed female; a break upward right at the start to D5, held with a waver, then falls
S = 2.8
v3 = voice([[0.0, 372.0], [0.14, 380.0], [0.2, 392.0], [0.46, 580.0], [0.7, 587.0], [1.1, 582.0], [1.55, 587.0],
            [1.95, 566.0], [2.3, 523.0], [S, 494.0]], S, rise=0.28, pan=0.1, fall_start=1.95, am_hz=4.4, am_depth=0.15,
           wob=[[1.3, 0.9], [1.6, 1.0]])
v3b = voice([[0.0, 588.0], [0.8, 594.0], [1.6, 588.0], [2.2, 540.0], [S, 500.0]], S, rise=0.4, pan=-0.2, fall_start=2.0,
            am_hz=4.9, am_depth=0.11, t_off=0.06, level=0.3)
make('wolf_3', S, [v3, v3b])

# 4: pup; short and high (top ~620 Hz, D#5), a little unsteady
S = 2.2
v4 = voice([[0.0, 466.0], [0.1, 478.0], [0.34, 610.0], [0.55, 620.0], [0.85, 614.0], [1.1, 620.0], [1.35, 587.0],
            [1.65, 554.0], [1.95, 523.0], [S, 494.0]], S, rise=0.24, pan=-0.14, fall_start=1.55, am_hz=5.4, am_depth=0.16,
           wob=[[0.95, 0.88], [1.2, 1.0]])
v4b = voice([[0.0, 620.0], [0.35, 626.0], [0.7, 616.0], [1.1, 590.0], [1.6, 520.0], [S, 490.0]], S, rise=0.3, pan=0.2,
            fall_start=1.62, am_hz=6.0, am_depth=0.12, t_off=0.04, level=0.26)
make('wolf_4', S, [v4, v4b])

# 5: far away lone wolf; long, slow swell, far distance and big room, faint echoes after the call
S = 5.0
h5 = [[0.0, 354.0], [0.7, 358.0], [1.2, 378.0], [1.9, 415.0], [2.5, 436.0], [3.1, 440.0], [3.5, 430.0], [3.9, 396.0], [S, 368.0]]
v5 = voice(h5, S, rise=0.85, pan=-0.25, fall_start=4.1, am_hz=2.8, am_depth=0.13, hold=1.0,
           wob=[[2.0, 0.95], [2.6, 1.0], [3.2, 0.96]])
v5["distance"] = 48.0; v5["send"] = 4.2
v5e = voice([[t, f * 0.995] for t, f in h5], S, rise=0.9, pan=0.22, fall_start=4.15, am_hz=2.7, am_depth=0.1, t_off=0.31, level=0.36)
v5e["distance"] = 75.0; v5e["send"] = 6.5
v5e2 = voice([[t, f * 1.004] for t, f in h5], S, rise=0.95, pan=0.5, fall_start=4.2, am_hz=2.5, am_depth=0.08, t_off=0.68, level=0.2)
v5e2["distance"] = 110.0; v5e2["send"] = 9.0
make('wolf_5', S, [v5, v5e, v5e2], room=0.5, room_decay=2.6, width=1.7)

# 6: elder; medium length, top ~A4, falls in two clear steps with a held shelf in between
S = 3.6
v6 = voice([[0.0, 350.0], [0.35, 356.0], [0.65, 388.0], [0.95, 428.0], [1.25, 442.0], [1.65, 446.0], [2.0, 442.0],
            [2.22, 402.0], [2.55, 398.0], [2.82, 360.0], [3.15, 344.0], [S, 338.0]], S, rise=0.4, pan=0.12,
           fall_start=3.05, am_hz=3.3, am_depth=0.14, wob=[[1.75, 0.93], [1.92, 1.0]])
v6b = voice([[0.0, 444.0], [0.7, 448.0], [1.4, 404.0], [2.2, 400.0], [2.8, 350.0], [S, 338.0]], S, rise=0.5, pan=-0.16,
            fall_start=3.1, am_hz=3.7, am_depth=0.1, t_off=0.08, level=0.25)
make('wolf_6', S, [v6, v6b])

# 7: a pack of three entering one after another (0.0, 0.55, 1.15 s), tops E4, A4, D5, each soft
S = 4.6
v7a = voice([[0.0, 330.0], [0.5, 334.0], [1.0, 352.0], [1.6, 384.0], [2.2, 398.0], [2.9, 402.0], [3.35, 372.0], [3.9, 344.0], [S, 330.0]],
            S, rise=0.5, pan=-0.42, fall_start=3.75, am_hz=3.2, am_depth=0.13, wob=[[2.4, 0.95], [2.75, 1.0]])
v7b = voice([[0.0, 412.0], [0.55, 420.0], [1.0, 452.0], [1.5, 490.0], [2.0, 496.0], [2.7, 492.0], [3.15, 466.0], [3.6, 424.0], [S, 400.0]],
            S, rise=0.45, pan=0.02, fall_start=2.9, am_hz=3.8, am_depth=0.12, t_off=0.55, level=0.85,
            wob=[[2.3, 0.93], [2.65, 1.0]])
v7c = voice([[0.0, 470.0], [0.5, 480.0], [1.0, 524.0], [1.4, 566.0], [1.8, 572.0], [2.4, 568.0], [2.85, 532.0], [3.3, 488.0], [3.75, 462.0], [S, 450.0]],
            S, rise=0.4, pan=0.44, fall_start=2.3, am_hz=4.3, am_depth=0.13, t_off=1.15, level=0.8,
            wob=[[2.05, 0.92], [2.35, 1.0]])
make('wolf_7', S, [v7a, v7b, v7c])

# 8: sharp break upward late in the start to D5, then a high hold and a two-step descent
S = 3.0
v8 = voice([[0.0, 404.0], [0.22, 412.0], [0.3, 420.0], [0.52, 600.0], [0.75, 606.0], [1.2, 598.0], [1.55, 604.0],
            [1.8, 554.0], [2.05, 550.0], [2.35, 498.0], [2.65, 466.0], [S, 450.0]], S, rise=0.3, pan=-0.06, fall_start=2.25,
           am_hz=4.2, am_depth=0.15, wob=[[1.35, 0.9], [1.62, 1.0]])
v8b = voice([[0.0, 606.0], [0.6, 610.0], [1.2, 600.0], [1.9, 560.0], [2.4, 506.0], [S, 452.0]], S, rise=0.36, pan=0.2,
            fall_start=2.3, am_hz=4.7, am_depth=0.1, t_off=0.05, level=0.25)
make('wolf_8', S, [v8, v8b])

print('wolf variants written')
