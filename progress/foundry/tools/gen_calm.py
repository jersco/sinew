#!/usr/bin/env python3
"""Calm set: touches (patches) and battle_calm (loop patch). Soft blows are a pack stage (from + soft)."""
import os, sys, json, copy, subprocess
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_new_sounds import L, strike, modes, thump, noise, partials, grit, write, PATCHES
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
BIN = os.path.join(ROOT, 'foundry_cli')
TMP = os.path.join(ROOT, 'progress/foundry/tmp/calm'); os.makedirs(TMP, exist_ok=True)

def r(x, n=4): return round(float(x), n)

def touch_layers(kind):
    # second version of reference/soft_sketch.py touch(): more mid colour, no note
    if kind == 'wood':
        return [
            L(0.0, 0.55, 0.0, thump(205.0, 0.25, 0.018, 0.0016)),
            L(0.0, 0.75, 0.0, thump(430.0, 0.12, 0.013, 0.0012)),
            L(0.0, 0.35, 0.0, thump(690.0, 0.10, 0.008, 0.001)),
            L(0.0, 0.90, 0.0, noise(350, 1700, 0.007, 0.002, 2)),
        ]
    if kind == 'stone':
        return [
            L(0.0, 0.16, 0.0, thump(170.0, 0.30, 0.012, 0.0015)),
            L(0.0, 1.00, 0.0, noise(430, 1000, 0.009, 0.001, 2)),
            L(0.026, 0.45, 0.0, noise(520, 1300, 0.022, 0.006, 2), dur=0.19),
        ]
    if kind == 'cloth':
        return [
            L(0.0, 0.90, 0.0, noise(260, 1500, 0.030, 0.009, 2)),
            L(0.0, 0.25, 0.0, thump(120.0, 0.30, 0.022, 0.004)),
            L(0.045, 0.35, 0.0, noise(350, 1900, 0.022, 0.012, 2), dur=0.17),
        ]
    # iron: five short partials that agree on no note, dead in about 25 ms
    return [
        L(0.0, 0.14, 0.0, thump(190.0, 0.25, 0.012, 0.0015)),
        L(0.0, 0.45, 0.0, noise(600, 2200, 0.005, 0.001, 2)),
        L(0.0, 1.10, 0.0, partials([[521.0, 0.7, 0.018], [733.0, 1.0, 0.022], [1127.0, 0.9, 0.017], [1741.0, 0.6, 0.012], [2390.0, 0.25, 0.008]], attack=0.0012, detune=0.015, random_phase=True)),
    ]

def make_touch(kind, lufs, idx=None, lp=0.0):
    p = {
        "name": f"touch_{kind}", "seconds": 0.22, "seed": 401 + ['wood', 'stone', 'cloth', 'iron'].index(kind) + (0 if idx is None else 10 * idx),
        "lufs": round(float(lufs), 2), "set": "city", "heavy": False, "dirt": 0.04, "dirt_clean": 0.4,
        "layers": touch_layers(kind),
        "space": {"room": 0.025, "room_decay": 0.25, "width": 1.0},
    }
    if lp: p["lowpass"] = float(lp)
    return p

def render(out_path, patch_path):
    subprocess.run([BIN, 'render', patch_path, '-o', out_path], check=True, capture_output=True)

def measure(wav):
    import wave
    y = None
    # use compose song loader
    sys.path.insert(0, os.path.join(ROOT, 'compose'))
    from song import load, R
    a = load(wav); n = len(a)
    # 0.4 s padded RMS over both channels
    m = max(n, int(0.4 * R))
    pad = np.zeros((m, 2)); pad[:n] = a
    win = int(0.4 * R); best = 0.0
    for s in range(0, m - win + 1, 480):
        seg = pad[s:s + win]; e = np.sqrt((seg ** 2).mean())
        if e > best: best = e
    rms_db = 20 * np.log10(best + 1e-12)
    peak = float(np.abs(a).max())
    # 2-6 kHz energy share (FFT, 40 Hz - 16 kHz)
    mono = a.mean(1); nf = 1 << int(np.ceil(np.log2(len(mono)))); F = np.abs(np.fft.rfft(mono, nf)) ** 2
    hz = np.fft.rfftfreq(nf, 1 / R); tot = F[(hz >= 40) & (hz < 16000)].sum()
    share26 = 100 * F[(hz >= 2000) & (hz < 6000)].sum() / (tot + 1e-30)
    return dict(seconds=len(a) / R, rms=rms_db, peak=peak, share26=share56 if False else share26)

def calibrate_touches():
    for kind in ('wood', 'stone', 'cloth', 'iron'):
        lufs = -33.0
        for it in range(3):
            p = make_touch(kind, lufs); pj = os.path.join(TMP, f'touch_{kind}.json'); json.dump(p, open(pj, 'w'))
            wav = os.path.join(TMP, f'touch_{kind}.wav'); render(wav, pj)
            m = measure(wav)
            d = -33.0 - m['rms']
            if abs(d) < 0.05: break
            lufs += d
        # check report
        rr = subprocess.run([BIN, 'report', pj], capture_output=True, text=True)
        d = json.loads([x for x in rr.stdout.splitlines() if x.startswith('{')][0])
        print(f'touch_{kind}: lufs target {lufs:.2f} -> report lufs {d["lufs"]:.2f} rms.4 {m["rms"]:.2f} dBFS peak {m["peak"]:.3f} ({20*np.log10(m["peak"]+1e-12):.1f} dBFS) 2-6k {m["share26"]:.1f}% sec {m["seconds"]:.2f} crest {d["crest150"]:.1f} head {d["head_db"]:.1f} clicks {d["clicks"]} viol {d["violations"]}')
        write(f'touch_{kind}', p)

def build_battle_calm(seed=501, voice_gain=1.0, iron_gain=0.70, wood_gain=0.51, feet_gain=0.284, air_gain=0.238,
                      room=0.55, lp=2600.0, iron_rate=16.0, wood_rate=13.0, ev_dur=0.45, ev_attack=1.0,
                      slave=0.8, iron_th=0.34, iron_nz=0.86, wood_th=0.50, wood_nz=0.64,
                      voice_shelf_hz=500.0, voice_shelf=0.35):
    """Crowd bed after reference/battle_bed_sketch.py: two 620-voice crowd exciter layers (men), smoothed low
    iron and wood clouds, low feet and air, periodic slow waves on a 24 s ring (+1.5 s loop crossfade), room."""
    rng = np.random.default_rng(seed)
    S = 24.0
    Ls = []
    def wave_fn(per, depth, phase):
        tt = np.linspace(0, S, 481)
        yy = sum(np.sin(2 * np.pi * (k * tt / S) + phase * k) / np.sqrt(k) for k in range(1, per + 1))
        amp = np.abs(yy).max()
        def f(t):
            y = sum(np.sin(2 * np.pi * (k * t / S) + phase * k) / np.sqrt(k) for k in range(1, per + 1))
            return 10.0 ** (depth * y / amp / 20.0)
        return f
    def curve(fn, gain, step=0.5):
        ts = np.arange(0.0, S + 1e-6, step)
        pts = [[round(float(t), 3), round(float(gain * fn(t)), 5)] for t in ts]
        pts[-1][1] = pts[0][1]
        return pts
    # voices: 620 throats each side (sketch men(620)); loudest layer
    wv = wave_fn(5, 2.2 * slave, 0.4)
    for side in (-0.85, 0.85):
        layer = L(0.0, 1.0, side, {"type": "crowd", "count": 620, "dur_lo": 0.35, "dur_hi": 1.1,
                                   "pitch_lo": 95.0, "pitch_hi": 215.0, "form_lo": 420.0, "form_hi": 640.0,
                                   "bw_lo": 0.72, "bw_hi": 1.5, "bend": 0.16, "walk": 0.02, "cut": 1300.0,
                                   "shelf_hz": voice_shelf_hz, "shelf": voice_shelf})
        layer["gain"] = curve(wv, voice_gain)
        Ls.append(layer)
    def cloud_times(rate):
        ts = []
        t = rng.uniform(0.0, 1.0 / rate)
        while t < S - 0.01:
            ts.append(t)
            t += rng.exponential(1.0 / rate) + 0.005
        return ts
    # iron cloud: dull low clanks, smooth attacks/tails so no single blow stands out
    wi = wave_fn(6, 2.0 * slave, 1.7)
    for t0 in cloud_times(iron_rate):
        g = rng.uniform(0.5, 1.0) * wi(t0)
        pan = rng.uniform(-0.9, 0.9)
        hz = rng.uniform(125.0, 185.0)
        dur = ev_dur * rng.uniform(0.85, 1.15)
        att = ev_attack * rng.uniform(0.008, 0.02)
        Ls.append(L(round(t0, 3), round(iron_gain * g * iron_th, 4), round(pan, 2),
                    thump(round(hz, 1), round(rng.uniform(0.35, 0.6), 2), round(rng.uniform(0.05, 0.085), 3), round(att, 4)), dur=round(dur, 3)))
        Ls.append(L(round(t0, 3), round(iron_gain * g * iron_nz, 4), round(pan * 0.85, 2),
                    noise(round(hz * 2.6, 0), round(rng.uniform(1300, 1750), 0), round(rng.uniform(0.045, 0.085), 3), round(att * 1.3, 4), 1), dur=round(dur, 3)))
    # wood / flesh cloud
    ww = wave_fn(4, 2.0 * slave, 2.6)
    for t0 in cloud_times(wood_rate):
        g = rng.uniform(0.5, 1.0) * ww(t0)
        pan = rng.uniform(-0.9, 0.9)
        hz = rng.uniform(112.0, 170.0)
        dur = ev_dur * rng.uniform(0.85, 1.15)
        att = ev_attack * rng.uniform(0.012, 0.028)
        Ls.append(L(round(t0, 3), round(wood_gain * g * wood_th, 4), round(pan, 2),
                    thump(round(hz, 1), round(rng.uniform(0.35, 0.6), 2), round(rng.uniform(0.06, 0.10), 3), round(att, 4)), dur=round(dur, 3)))
        Ls.append(L(round(t0, 3), round(wood_gain * g * wood_nz, 4), round(pan * 0.85, 2),
                    noise(round(hz * 1.5, 0), round(rng.uniform(380, 520), 0), round(rng.uniform(0.045, 0.085), 3), round(att * 1.3, 4), 1), dur=round(dur, 3)))
    # feet: low earth wave, breathing (slow 9 s, 2 dB)
    wf = wave_fn(9, 2.0 * slave, 0.8)
    for side in (-0.55, 0.55):
        layer = L(0.0, 1.0, side, noise(55, 190, 0.0, 0.2, 1), laws={"dirt": 0.04})
        layer["gain"] = curve(wf, feet_gain)
        Ls.append(layer)
    # air: low murmur of distance
    wa = wave_fn(3, 2.0 * slave, 1.3)
    for side in (-0.6, 0.6):
        layer = L(0.0, 1.0, side, noise(250, 1100, 0.0, 0.2, 1), laws={"dirt": 0.04})
        layer["gain"] = curve(wa, air_gain)
        Ls.append(layer)
    p = {"name": "battle_calm", "seconds": S, "seed": int(seed), "lufs": -30.0, "set": "city", "heavy": False,
         "loop": True, "loop_xfade": True, "dirt": 0.05, "dirt_clean": 0.35, "layers": Ls,
         "space": {"room": room, "room_decay": 1.7, "width": 2.0}}
    if lp > 0.0: p["lowpass"] = float(lp)
    return p

def write_battle():
    p = build_battle_calm()
    write('battle_calm', p)
    print('battle_calm written:', len(p['layers']), 'layers')

if __name__ == '__main__':
    args = sys.argv[1:]
    if 'touches' in args or not args:
        calibrate_touches()
    if 'battle' in args or not args:
        write_battle()

# ---------------------------------------------------------------------------
# battle_calm: a distant fight as one soft mass, 24 s ring (modelled on battle_bed_sketch.py)
def build_battle_calm_rumble(seed=501, ev_scale=1.0, lp=1750.0, room=0.55, verb_decay=1.7, floor_mul=0.85, g0=1.6):
    rng = np.random.default_rng(seed)
    S = 24.0
    Ls = []
    def wave_fn(per, depth, phase):
        def f(t):
            y = 0.0
            for k in range(1, per + 1):
                y += np.sin(2 * np.pi * (k * t / S) + phase * k) / np.sqrt(k)
            # normalise roughly by its own max for this phase
            tt = np.linspace(0, S, 481); yy = sum(np.sin(2 * np.pi * (k * tt / S) + phase * k) / np.sqrt(k) for k in range(1, per + 1))
            return 10.0 ** (depth * y / np.abs(yy).max() / 20.0)
        return f
    def curve(fn, step=0.5, scale=1.0):
        ts = np.arange(0.0, S + 1e-6, step)
        pts = [[round(float(t), 3), round(float(scale * fn(t)), 4)] for t in ts]
        pts[-1][1] = pts[0][1]
        return pts
    # steady breathing floors (two sides each, so the mass has width)
    floors = [
        (55, 190, 2, 0.9, wave_fn(9, 2.0, 0.3), 0.65, 0.25),
        (100, 360, 2, 0.32, wave_fn(6, 1.6, 1.1), 0.5, 0.22),
        (180, 760, 1, 0.30, wave_fn(5, 2.2, 2.0), 0.3, 0.2),
        (250, 1100, 1, 0.24, wave_fn(3, 2.0, 0.7), 0.15, 0.2),
    ]
    for lo, hi, order, g, wf, pan, att in floors:
        g = g * floor_mul
        for side in (-1, 1):
            Ls.append(L(0.0, round(g / 2.0, 3), pan * side, noise(lo, hi, 0.0, att, order), laws={"dirt": 0.05}, dur=S - 0.05))
            Ls[-1]["gain"] = curve(wf, 0.5, 1.0)
            # the gain curve is on top of the layer gain: encode both
            Ls[-1]["gain"] = [[t, round(v * (g / 2.0), 4)] for t, v in curve(wf, 0.5, 1.0)]
            Ls[-1]["gain"][-1][1] = Ls[-1]["gain"][0][1]
    # voices: many throats far off, short rough calls without words
    wv = wave_fn(5, 2.2, 0.4)
    for i in range(76):
        t0 = rng.uniform(0.0, S)
        dur = rng.uniform(0.38, 1.05)
        p0 = rng.uniform(92.0, 215.0)
        bend = rng.uniform(-0.08, 0.10)
        g = rng.uniform(0.10, 0.24) * wv(t0) * ev_scale
        pan = rng.uniform(-0.85, 0.85)
        # ensure it fits inside the loop (events near the end ring over in the loop render)
        pr = rng.uniform(0.52, 0.82)
        pitch = [[0.0, round(p0 * (1.0 - bend), 2)], [round(dur * 0.45, 3), round(p0 * (1.0 + 0.5 * bend), 2)], [round(dur, 3), round(p0 * (1.0 - 0.3 * bend), 2)]]
        gainc = [[0.0, 0.0], [round(dur * 0.22, 3), round(0.55 * g, 4)], [round(dur * 0.55, 3), round(g, 4)], [round(dur * 0.85, 3), round(0.6 * g, 4)], [round(dur, 3), 0.0]]
        Ls.append(L(round(t0, 3), 1.0, round(pan, 2),
                    {"type": "throat", "pressure": round(pr, 2), "pitch": pitch, "growl": round(rng.uniform(0.28, 0.55), 2)},
                    {"type": "tube", "length": round(rng.uniform(0.17, 0.25), 3), "open": round(rng.uniform(0.55, 0.8), 2),
                     "throat": 0.5, "at": 0.45, "narrow": 0.25, "glottis": 0.85, "lip": 0.8},
                    dur=round(dur - 0.0001, 3)))
        Ls[-1]["gain"] = gainc
    # soft iron cloud: dull low clanks, no bright edges
    wi = wave_fn(6, 2.0, 1.7)
    def cloud_times(rate):
        ts = []
        t = rng.uniform(0.0, 0.8)
        while t < S - 0.05:
            ts.append(t)
            t += rng.exponential(1.0 / rate) + 0.02
        return ts
    for t0 in cloud_times(8.2):
        g = rng.uniform(0.55, 1.0) * wi(t0) * ev_scale
        pan = rng.uniform(-0.9, 0.9)
        hz = rng.uniform(135.0, 255.0)
        tau = rng.uniform(0.035, 0.075)
        dur = rng.uniform(0.14, 0.26)
        Ls.append(L(round(t0, 3), round(0.46 * g, 3), round(pan, 2), thump(round(hz, 1), round(rng.uniform(0.35, 0.7), 2), round(tau, 3), 0.003), dur=round(dur, 3)))
        Ls.append(L(round(t0, 3), round(0.38 * g, 3), round(pan * 0.8, 2), noise(round(hz * 1.6, 0), round(rng.uniform(850, 1500), 0), round(rng.uniform(0.018, 0.034), 3), 0.0015, 1), dur=round(dur, 3)))
        # occasional dull short iron body (very damped, quiet)
        if rng.random() < 0.22:
            Ls.append(L(round(t0, 3), round(0.2 * g, 3), round(pan * 0.6, 2), strike(0.5, 1.7, 0.5), modes('bar', 'steel', round(rng.uniform(160, 260), 1), 0.3, 8, 3.2), dur=round(min(dur, 0.12), 3)))
    # wood / flesh cloud: soft low thuds
    ww = wave_fn(4, 2.0, 2.6)
    for t0 in cloud_times(7.0):
        g = rng.uniform(0.55, 1.0) * ww(t0) * ev_scale
        pan = rng.uniform(-0.9, 0.9)
        hz = rng.uniform(68.0, 128.0)
        dur = rng.uniform(0.16, 0.3)
        Ls.append(L(round(t0, 3), round(0.42 * g, 3), round(pan, 2), thump(round(hz, 1), round(rng.uniform(0.35, 0.7), 2), round(rng.uniform(0.05, 0.095), 3), 0.004), dur=round(dur, 3)))
        Ls.append(L(round(t0, 3), round(0.36 * g, 3), round(pan * 0.8, 2), noise(round(hz * 1.4, 0), round(rng.uniform(420, 700), 0), round(rng.uniform(0.025, 0.05), 3), 0.003, 1), dur=round(dur, 3)))
    if g0 > 0.0:
        Ls.append(L(0.012, round(g0, 3), -0.1, thump(96.0, 0.42, 0.075, 0.004), dur=0.32))
        Ls.append(L(0.012, round(g0 * 0.7, 3), 0.12, noise(150, 700, 0.045, 0.003, 1), dur=0.3))
    p = {"name": "battle_calm", "seconds": S, "seed": int(seed), "lufs": -30.0, "set": "city", "heavy": False,
         "loop": True, "loop_xfade": True, "dirt": 0.05, "dirt_clean": 0.35, "lowpass": lp, "layers": Ls,
         "space": {"room": room, "room_decay": verb_decay, "width": 2.0}}
    return p

def measure_loop(wav):
    sys.path.insert(0, os.path.join(ROOT, 'compose'))
    from song import load, R
    y = load(wav); m = y.mean(1)
    n50 = int(0.05 * R); k = len(m) // n50
    r = np.array([np.sqrt((m[i * n50:(i + 1) * n50] ** 2).mean()) for i in range(k)])
    db = 20 * np.log10(r + 1e-12)
    med = np.median(db); mx = db.max()
    # >2.5 kHz share 40-16000
    nf = 1 << int(np.ceil(np.log2(len(m)))); F = np.abs(np.fft.rfft(m[:len(m) // nf * nf] if len(m) >= nf else m, nf)) ** 2
    hz = np.fft.rfftfreq(nf, 1 / R)
    tot = F[(hz >= 40) & (hz < 16000)].sum()
    hi = F[hz >= 2500].sum() / (tot + 1e-30) * 100
    return dict(loudest_over_median=mx - med, med_db=med, max_db=mx, over2500=hi, rms_db=20 * np.log10(np.sqrt((y ** 2).mean()) + 1e-12))
