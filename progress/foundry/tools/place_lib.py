#!/usr/bin/env python3
"""Shared helpers for generating the place beds: a quiet floor plus a schedule of single events,
each with its own distance (softer, duller, more room), side and time, never evenly spaced."""
import os, json, math
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
PATCHES = os.path.join(ROOT, 'sinew', 'foundry', 'patches')

def clampf(x, lo, hi): return max(lo, min(hi, x))

def L(exc, at, gain=1.0, pan=0.0, dist=0.0, send=None, dur=0.0, body=None, laws=None, skip_dirt=False, raw=False):
    if send is None:
        send = 0.5 + dist / 12.0
    d = {"at": round(float(at), 4), "gain": round(float(gain), 5) if not isinstance(gain, list) else [[round(float(t), 4), round(float(v), 5)] for t, v in gain], "pan": round(float(pan), 3)}
    if dist: d["distance"] = round(float(dist), 2)
    if abs(send - 1.0) > 1e-4: d["send"] = round(float(send), 3)
    if dur: d["dur"] = round(float(dur), 4)
    if body is not None: d["body"] = body
    if laws: d["laws"] = laws
    if skip_dirt: d["skip_dirt"] = True
    if raw: d["raw"] = True
    d["exciter"] = exc
    return d

def noise(lo, hi, tau=0.0, order=2, attack=0.0005, tau2=0.0, mix2=0.0, gate_hz=0.0, gate=0.0, norm=True):
    e = {"type": "noise", "lo": float(lo), "hi": float(hi), "order": int(order), "attack": float(attack), "tau": float(tau)}
    if tau2: e["tau2"] = float(tau2)
    if mix2: e["mix2"] = float(mix2)
    if gate_hz: e["gate_hz"] = float(gate_hz); e["gate"] = float(gate)
    if not norm: e["norm"] = False
    return e

def thump(hz, drop=0.0, tau=0.05, rise=0.002, drop_tau=0.022, am_hz=0.0, am_depth=0.0, buzz_hz=0.0, buzz_depth=0.0, vary_pitch=0.04, norm=True):
    e = {"type": "thump", "hz": hz, "drop": drop, "drop_tau": drop_tau, "tau": tau, "rise": rise, "vary_pitch": vary_pitch, "norm": norm}
    if am_hz: e["am_hz"] = am_hz; e["am_depth"] = am_depth
    if buzz_depth: e["buzz_hz"] = buzz_hz; e["buzz_depth"] = buzz_depth
    return e

def partials(ps, attack=0.001, detune=0.0, random_phase=False, norm=True):
    e = {"type": "partials", "partials": [[round(float(f), 2), round(float(a), 4), round(float(t), 4)] for f, a, t in ps], "attack": attack, "norm": norm}
    if detune: e["detune"] = detune
    if random_phase: e["random_phase"] = True
    return e

def whoosh(center, width, f0, f1, q=0.55, am_hz=0.0, am_depth=0.0):
    e = {"type": "whoosh", "center": center, "width": width, "f0": f0, "f1": f1, "q": q}
    if am_hz: e["am_hz"] = am_hz; e["am_depth"] = am_depth
    return e

def flow(speed, size, turbulence=0.5, tone=0.3):
    return {"type": "flow", "speed": speed, "size": size, "turbulence": turbulence, "tone": tone}

def bubbles(size, density=70.0, decay=0.015, rise=0.35, spread=0.25):
    return {"type": "bubbles", "size": round(size, 6), "density": density, "decay": decay, "rise": rise, "spread": spread}

def rub(dur, f0, f1, slip=170.0, slip_depth=0.55, q=0.16, attack=0.012):
    return {"type": "rub", "dur": dur, "f0": f0, "f1": f1, "slip": slip, "slip_depth": slip_depth, "q": q, "attack": attack}

def pops(count, dur, lo, hi, len_lo=0.008, len_hi=0.03, fall_lo=0.4, fall_hi=1.6, fall_tau=0.006, decay=0.012, amp_tau=0.0):
    e = {"type": "pops", "count": int(count), "dur": dur, "lo": lo, "hi": hi, "len_lo": len_lo, "len_hi": len_hi, "fall_lo": fall_lo, "fall_hi": fall_hi, "fall_tau": fall_tau, "decay": decay}
    if amp_tau: e["amp_tau"] = amp_tau
    return e

def chatter(count=6, spread=0.02, width=0.0005):
    return {"type": "chatter", "count": int(count), "spread": spread, "width": width}

def throat(pressure, pitch, growl=0.3):
    return {"type": "throat", "pressure": pressure, "pitch": pitch, "growl": growl}

def tube(length=0.17, open=0.5, throat_=0.5, at=0.5, narrow=0.25, glottis=0.85, lip=0.82, wah=0.0, wah_hz=3.2):
    return {"type": "tube", "length": length, "open": open, "throat": throat_, "at": at, "narrow": narrow, "glottis": glottis, "lip": lip, "wah": wah, "wah_hz": wah_hz}

def modes(hz, material='wood', shape='bar', size=0.3, modes_=16, damp=2.0, bend=0.0, bend_fall=0.12):
    e = {"type": "modes", "shape": shape, "material": material, "hz": hz, "size": size, "modes": modes_, "damp": damp}
    if bend: e["bend"] = bend; e["bend_fall"] = bend_fall
    return e

def place_patch(name, set_id, layers, seconds=28.0, seed=101, width=2.2, room=0.3, room_decay=1.0, dirt=0.06, lowpass=4000, lufs=-30.0, heavy=False):
    return {"name": name, "seconds": seconds, "seed": seed, "lufs": lufs, "set": set_id, "heavy": heavy,
            "loop": True, "loop_xfade": True, "dirt": dirt, "lowpass": lowpass, "layers": layers,
            "space": {"width": width, "room": room, "room_decay": room_decay}}

def write_patch(name, patch):
    with open(os.path.join(PATCHES, name + '.json'), 'w') as f:
        json.dump(patch, f, separators=(',', ':'))
        f.write('\n')

def jitter_times(rng, end, rate, lo_gap=0.03, hi_gap=3.0, start=0.05):
    """Poisson-ish times, never on an even grid: exponential gaps with jittered bounds."""
    ts = []; t = start + rng.random() * 0.2
    while t < end:
        ts.append(t)
        gap = rng.exponential(1.0 / rate) if rate > 0 else 99
        gap = min(max(gap, lo_gap), hi_gap) + rng.uniform(-0.2, 0.2) * lo_gap
        t += max(gap, lo_gap * 0.5)
    return ts

def dist_spread(rng, near=1.0, far=30.0, p=2.2):
    """Mostly near/mid, with some far things: distance in meters, not uniform in loudness."""
    return float(near + (far - near) * (rng.random() ** p))

def wave_gain(rng, seconds, npoints, base, depth, minv=0.02):
    ts = np.linspace(0, seconds, npoints)
    vals = []
    v = 0.0
    for i, t in enumerate(ts):
        v = v * 0.55 + rng.normal(0, 1) * 0.65
        vals.append(max(minv, base * (1.0 + depth * v)))
    # start and end equal so the loop seam is smooth
    vals[-1] = vals[0]
    return [[round(float(t), 3), round(float(x), 5)] for t, x in zip(ts, vals)]
