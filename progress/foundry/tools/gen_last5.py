#!/usr/bin/env python3
"""Last five calm sounds: house_fall, ice_break, horse_neigh, horse_gallop (4 s loop), body_water.
Patches in sinew/foundry/patches/NAME.json + NAME_v1..v4.json, loudness targets calibrated so the loudest
0.4 s RMS hits the brief's dBFS value, and pack.json entries with 4 variants."""
import os, sys, json, subprocess, copy, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_new_sounds import (L, strike, modes, thump, noise, partials, grit, pops, bubbles, whoosh, rub, chatter,
                            crack_body, patch, write, PATCHES)
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
BIN = os.path.join(ROOT, 'foundry_cli')
TMP = os.path.join(ROOT, 'progress/foundry/tmp/last5'); os.makedirs(TMP, exist_ok=True)
TARGETS = {'house_fall': -20.0, 'ice_break': -24.0, 'horse_neigh': -24.0, 'horse_gallop': -26.0, 'body_water': -24.0}

def r(x, n=4): return round(float(x), n)

def base_patch(name, seconds, seed, set_id='fight', heavy=True, loop=False, lowpass=2600.0, room=0.22, decay=0.7, width=1.05, layers=()):
    p = {"name": name, "seconds": r(seconds), "seed": int(seed), "lufs": -24.0, "set": set_id, "heavy": heavy,
         "dirt": 0.2, "dirt_clean": 0.32, "layers": list(layers),
         "space": {"room": r(room), "room_decay": r(decay), "width": r(width)}}
    if loop: p["loop"] = True; p["loop_xfade"] = True
    if lowpass: p["lowpass"] = r(lowpass)
    return p

# ---------------------------------------------------------------------------
HOUSE_BASE = [
  dict(sec=2.40, beams=[(0.14, 104, 0.60, -0.18), (0.33, 96, 0.50, 0.22), (0.56, 112, 0.52, -0.12), (0.92, 90, 0.42, 0.16), (1.38, 100, 0.38, -0.14)], nb=8, p=1.05, w=0.82, b=0.82, gr=1.28, dust=1.2, seed=701),
  dict(sec=2.45, beams=[(0.12, 100, 0.58, 0.1), (0.30, 92, 0.48, -0.22), (0.52, 108, 0.46, 0.2), (0.86, 88, 0.40, -0.1), (1.24, 102, 0.36, 0.15), (1.62, 94, 0.30, -0.1)], nb=9, p=0.96, w=0.82, b=0.98, gr=1.28, dust=0.75, seed=702),
  dict(sec=2.20, beams=[(0.15, 110, 0.58, -0.2), (0.34, 102, 0.46, 0.22), (0.58, 116, 0.48, 0.08), (0.94, 96, 0.36, 0.26), (1.32, 104, 0.34, -0.14), (1.70, 92, 0.28, 0.1)], nb=7, p=1.08, w=0.98, b=1.22, gr=0.8, dust=1.5, seed=703),
  dict(sec=2.42, beams=[(0.20, 98, 0.62, 0.18), (0.40, 90, 0.48, -0.2), (0.64, 110, 0.50, 0.12), (1.02, 94, 0.42, -0.16), (1.48, 100, 0.36, 0.1), (1.90, 82, 0.30, -0.08)], nb=8, p=0.96, w=1.22, b=0.9, gr=0.92, dust=1.5, seed=704),
  dict(sec=1.95, beams=[(0.13, 116, 0.60, -0.12), (0.28, 104, 0.46, 0.2), (0.48, 120, 0.42, 0.1), (0.84, 108, 0.36, -0.16)], nb=6, p=1.02, w=1.14, b=1.22, gr=1.04, dust=1.35, seed=705),
]

def build_house_fall(v, ov=None):
    # v selects the preset; ov overrides any preset field (used when tuning the set of five)
    import copy as _copy
    P = _copy.deepcopy(HOUSE_BASE[v])
    if ov: P.update(ov)
    sec = P['sec']; p = P['p']; w = P['w']; b = P['b']; gr = P['gr']; dust = P['dust']
    Ls = []
    # 0) the first wooden snap (within the first 60 ms, so the sound starts at its peak)
    Ls.append(L(0.0, r(0.62 * (0.85 + 0.15 * w)), 0.0, strike(0.56, 2.6, 2.8), modes('bar', 'wood', r(172 * p), 0.38, 16, 2.2), dur=min(0.45, sec)))
    Ls.append(L(0.0, r(0.74 * (0.65 + 0.35 * b)), 0.0, noise(r(220 * p), r(1500 * (0.8 + 0.2 * b)), 0.030, 0.003, 2, 0.06, 0.22), dur=min(0.4, sec)))
    Ls.append(L(0.0, r(0.14 * w), 0.0, thump(r(96 * p), 0.65, 0.06, 0.003), dur=min(0.35, sec)))
    # 1) the groan of the frame giving way: low stick-slip through wooden bodies
    Ls.append(L(0.0, r(0.55 * gr), -0.12, rub(0.95, r(215 * p), r(130 * p), slip=9, slip_depth=0.85, q=0.30, attack=0.12),
                modes('plate', 'wood', r(175 * p), 0.40, 18, 2.0), dur=min(sec, 1.25)))
    Ls.append(L(0.03, r(0.40 * gr), 0.16, rub(1.05, r(300 * p), r(165 * p), slip=13, slip_depth=0.8, q=0.35, attack=0.1),
                modes('bar', 'wood', r(265 * p), 0.30, 14, 2.2), dur=min(sec, 1.3)))
    Ls.append(L(0.0, r(0.30 * gr * w), 0.0, noise(r(110 * p), r(520 * p), 0.5, 0.06, 1), dur=min(sec, 1.0)))
    # 2) beams breaking at uneven times
    for j, (t, hz, g, pan) in enumerate(P['beams']):
        hz = hz * p
        Ls.append(L(t, r(g * 0.96), pan, strike(0.52, 2.8, 3.2), crack_body('wood', 'bar', r(hz * 1.5), 0.46, 28, r(1.5 + 0.15 * ((j + v) % 3)), 4 + ((j + v) % 3), r(0.08 + 0.03 * (j % 3)), 0.8), dur=min(sec - t, 1.0)))
        Ls.append(L(t, r(g * 0.16 * w), pan, thump(r(hz * 0.95), 0.75, 0.085, 0.004), dur=0.6))
        Ls.append(L(t, r(g * 0.86 * b), pan + 0.08, noise(r(260 * p), r(1600 * (0.75 + 0.25 * b)), 0.030, 0.004, 2, 0.07, 0.22), dur=0.45))
        Ls.append(L(t + 0.004, r(g * 0.42 * b), pan, noise(r(700 * (0.8 + 0.2 * b)), r(2300 * b), 0.016, 0.0025, 2), dur=0.22))
        Ls.append(L(t + 0.008, r(g * 0.34), pan, partials([(r(hz * 2.4), 1.0, .055), (r(hz * 4.1), .75, .04), (r(hz * 6.4), .55, .028)], attack=0.003), dur=0.18))
    # 3) boards and planks coming down after the first breaks
    nb = P['nb']
    for j in range(nb):
        t = 0.42 + (sec - 1.0) * ((j + 0.31 + 0.17 * v) / nb) + 0.015 * ((j * 7 + v) % 5)
        if t > sec - 0.35: t = sec - 0.35 - 0.03 * (j % 4)
        hz = p * (150 + 55 * ((j * 3 + 2 * v) % 7) / 6.0)
        g = (0.20 + 0.15 * ((j * 5 + v) % 4) / 3.0) * (0.8 + 0.2 * w)
        pan = -0.32 + 0.64 * (((j * 3 + v) % 7) / 6.0)
        Ls.append(L(r(t), r(g * 1.1), r(pan), strike(0.55, 2.0, 1.4), modes('bar', 'wood', r(hz), 0.30, 14, 2.5), dur=0.28))
        Ls.append(L(r(t), r(g * 1.05 * b), r(pan), noise(r(hz * 2.2), r(1500 * (0.8 + 0.2 * b)), 0.016, 0.001, 2), dur=0.18))
        Ls.append(L(r(t), r(g * 0.14 * w), r(pan), thump(r(hz * 0.72), 0.6, 0.045, 0.003), dur=0.24))
    # 4) dust and settling
    Ls.append(L(0.16, r(0.28 * dust * (0.7 + 0.3 * w)), 0.0, noise(r(170 * p), r(1050 * (0.8 + 0.2 * b)), max(0.3, sec * 0.14), 0.12, 1), dur=max(0.5, sec - 0.25)))
    Ls.append(L(0.42, r(0.44 * dust * b), 0.12, noise(r(420 * (0.8 + 0.2 * b)), r(2100 * b), max(0.2, sec * 0.1), 0.1, 1), dur=max(0.4, sec - 0.55)))
    Ls.append(L(0.55, r(0.80 * dust), 0.0, grit(200, 0.009, 0.9, 0.35, 0.5), laws={"dirt": 0.2}, dur=max(0.4, sec - 0.7)))
    Ls.append(L(0.18, 0.15, 0.0, noise(2000, 10000, 0.35, 0.12, 1), dur=max(0.5, sec - 0.28)))
    return base_patch('house_fall', sec, P['seed'], set_id='fight', heavy=True, lowpass=2600.0, room=0.3, decay=1.0, layers=Ls)

def build_ice_break(v):
    P = [
      dict(sec=1.05, hz=205, p=1.0, w=1.0, b=1.0, pieces=[(0.17, 0.26, -0.18, 240), (0.33, 0.20, 0.22, 310), (0.55, 0.16, -0.1, 270), (0.74, 0.12, 0.15, 340)], seed=711),
      dict(sec=1.12, hz=190, p=0.96, w=1.18, b=0.84, pieces=[(0.15, 0.28, 0.2, 220), (0.38, 0.19, -0.2, 285), (0.64, 0.14, 0.12, 250)], seed=712),
      dict(sec=0.95, hz=226, p=1.06, w=0.88, b=1.16, pieces=[(0.14, 0.22, -0.12, 290), (0.29, 0.18, 0.18, 360), (0.47, 0.14, 0.05, 330), (0.66, 0.11, -0.16, 390)], seed=713),
      dict(sec=1.18, hz=196, p=0.995, w=1.04, b=0.96, pieces=[(0.22, 0.30, -0.22, 215), (0.46, 0.22, 0.2, 265), (0.68, 0.17, 0.1, 300), (0.88, 0.13, -0.12, 240), (1.02, 0.10, 0.16, 320)], seed=714),
      dict(sec=0.88, hz=218, p=1.17, w=1.12, b=0.90, pieces=[(0.13, 0.26, 0.15, 300), (0.34, 0.18, -0.18, 360)], seed=715),
    ][v]
    sec = P['sec']; p = P['p']; w = P['w']; b = P['b']
    Ls = []
    # dull thick-ice crack: low ice plate, damped hard, plus a short mid crack and a low body thump
    Ls.append(L(0.0, 0.9, 0.0, strike(0.55, 3.0, 4.4), modes('plate', 'ice', r(P['hz']), 0.62, 18, 3.2), dur=min(0.55, sec)))
    Ls.append(L(0.0, r(1.0 * (0.7 + 0.3 * w)), 0.0, noise(r(300 * p), r(2100 * (0.8 + 0.2 * b)), 0.016, 0.0006, 2, 0.055, 0.22), dur=min(0.45, sec)))
    Ls.append(L(0.0, r(0.52 * b), 0.05, noise(r(900 * (0.85 + 0.15 * b)), r(2900 * b), 0.01, 0.0005, 2), dur=min(0.25, sec)))
    Ls.append(L(0.0, r(0.62 * w), 0.0, thump(r(88 * p), 0.75, 0.075, 0.003), dur=min(0.5, sec)))
    Ls.append(L(0.006, r(0.42 * w), -0.04, thump(r(148 * p), 0.5, 0.045, 0.0025), dur=min(0.35, sec)))
    # a few small chunks after: damped low ice/stone knocks + short noise, no ringing
    for j, (t, g, pan, hz) in enumerate(P['pieces']):
        t = min(t, sec - 0.14)
        Ls.append(L(r(t), r(g), pan, strike(0.5, 1.8, 1.1), modes('bar', 'ice' if j % 2 else 'stone', r(hz * p), 0.2, 10, 3.6), dur=0.16))
        Ls.append(L(r(t), r(g * 0.5 * b), pan, noise(r(350 * p), r(1600 * b), 0.012, 0.0008, 2), dur=0.1))
        Ls.append(L(r(t), r(g * 0.35 * w), pan, thump(r(hz * 0.6 * p), 0.5, 0.03, 0.002), dur=0.12))
    # settling dust / cold air
    Ls.append(L(0.18, r(0.26 * w), 0.0, noise(r(140 * p), r(650 * b), max(0.15, sec * 0.16), 0.07, 1), dur=max(0.25, sec - 0.22)))
    Ls.append(L(0.12, 0.055, 0.0, noise(2200, 12000, 0.25, 0.08, 1), dur=max(0.3, sec - 0.2)))
    return base_patch('ice_break', sec, P['seed'], set_id='fight', heavy=True, lowpass=2700.0, room=0.26, decay=0.75, layers=Ls)

# ---------------------------------------------------------------------------
def build_body_water(v):
    P = [
      dict(sec=1.05, p=1.0, w=1.0, b=1.0, gulp=(0.032, 0.28, 0.55, 0.07, 0.22), drops=[(0.36, 0.22, -0.2, 0.0065), (0.55, 0.18, 0.22, 0.0075), (0.71, 0.15, -0.1, 0.006), (0.86, 0.12, 0.14, 0.008)], seed=721),
      dict(sec=1.16, p=0.97, w=1.13, b=0.89, gulp=(0.038, 0.24, 0.60, 0.09, 0.26), drops=[(0.34, 0.24, 0.2, 0.007), (0.58, 0.19, -0.22, 0.0065), (0.82, 0.14, 0.1, 0.008), (1.0, 0.10, -0.12, 0.007)], seed=722),
      dict(sec=0.94, p=1.04, w=0.92, b=1.10, gulp=(0.028, 0.33, 0.48, 0.05, 0.18), drops=[(0.31, 0.20, -0.15, 0.0075), (0.5, 0.16, 0.24, 0.006), (0.68, 0.13, 0.06, 0.008)], seed=723),
      dict(sec=1.12, p=0.98, w=1.04, b=0.97, gulp=(0.035, 0.30, 0.58, 0.115, 0.20), drops=[(0.41, 0.23, -0.24, 0.006), (0.63, 0.18, 0.18, 0.008), (0.76, 0.14, 0.04, 0.0065), (0.94, 0.11, -0.1, 0.0075), (1.04, 0.09, 0.2, 0.007)], seed=724),
      dict(sec=0.88, p=1.07, w=0.93, b=1.06, gulp=(0.026, 0.35, 0.45, 0.045, 0.16), drops=[(0.29, 0.21, 0.16, 0.008), (0.47, 0.16, -0.18, 0.0065), (0.64, 0.12, 0.08, 0.007)], seed=725),
    ][v]
    sec = P['sec']; p = P['p']; w = P['w']; b = P['b']
    gs, gd, grise, gdly, gdur = P['gulp']
    Ls = []
    # low slap of the body meeting the water, and the hollow gulp under it
    Ls.append(L(0.0, 0.58, 0.0, thump(r(98 * p), 0.6, 0.07, 0.004), dur=min(0.5, sec)))
    Ls.append(L(0.0, r(0.34 * w), 0.0, thump(r(158 * p), 0.45, 0.045, 0.003), dur=min(0.35, sec)))
    Ls.append(L(0.0, r(1.0 * (0.75 + 0.25 * b)), 0.0, noise(r(130 * p), r(950 * (0.8 + 0.2 * b)), 0.038, 0.0015, 2, 0.1, 0.2), dur=min(0.55, sec)))
    Ls.append(L(0.0, r(0.34 * b), 0.06, noise(r(600 * (0.85 + 0.15 * b)), r(2200 * b), 0.022, 0.001, 2), dur=min(0.3, sec)))
    # hollow gulp: big Minnaert bubbles + low swirling water
    Ls.append(L(r(gdly), r(0.75 * (0.8 + 0.2 * w)), -0.04, bubbles(r(gs), r(28 * (0.8 + 0.4 * (1 - b + 0.5))), 0.3, grise, 0.55), dur=min(sec - gdly - 0.05, max(0.35, gdur + 0.28))))
    Ls.append(L(r(gdly), r(0.42 * w), 0.03, noise(r(110 * p), r(520 * p), max(0.12, gdur * 0.7), 0.07, 1), dur=min(sec - gdly - 0.03, 0.75)))
    Ls.append(L(r(gdly + 0.02), r(0.30 * b), -0.08, noise(r(420 * p), r(1300 * (0.85 + 0.15 * b)), 0.11, 0.05, 1), dur=min(0.6, sec - gdly - 0.08)))
    # a few drops afterwards, uneven times
    for j, (t, g, pan, sz) in enumerate(P['drops']):
        t = min(t, sec - 0.1)
        Ls.append(L(r(t), r(g), pan, bubbles(r(sz * p), 55, 0.06, 0.5, 0.35), dur=0.14))
        Ls.append(L(r(t), r(g * 0.36), pan, noise(r(650 * p), r(1700 * b), 0.007, 0.001, 2), dur=0.05))
    return base_patch('body_water', sec, P['seed'], set_id='fight', heavy=True, lowpass=2700.0, room=0.2, decay=0.7, layers=Ls)

# other builders appended below (horse_neigh, horse_gallop)

# ---------------------------------------------------------------------------
def build_horse_neigh(v):
    # one throat, many overlapping phonation bursts: pitch rises fast, then falls in an 8-12 Hz shaking wave,
    # growl grows toward the end, breath after. All frequencies in Hz, times in seconds.
    P = [
      dict(sec=1.07, vd=0.82, fl=9.8, f0=300, fp=760, fmid=480, fend=350, tp=0.075, tmid=0.40, fm=32.0, pt=1.26, g0=0.06, g1=0.78, phi=0.62, plo=0.60, phi_p=0.86, pon=0.018, L=0.30, op=0.42, bw=1.0, bm=1.0, lp=2800.0, seed=731),
      dict(sec=1.18, vd=0.92, fl=8.7, f0=245, fp=650, fmid=405, fend=285, tp=0.090, tmid=0.46, fm=28.0, pt=1.30, g0=0.06, g1=0.86, phi=1.25, plo=0.60, phi_p=0.84, pon=0.018, pk=0.76, pl=0.88, mid=0.76, L=0.36, op=0.50, bw=1.25, bm=0.84, lp=2800.0, seed=732),
      dict(sec=0.97, vd=0.72, fl=11.0, f0=335, fp=820, fmid=520, fend=385, tp=0.060, tmid=0.36, fm=36.0, pt=1.30, g0=0.08, g1=0.66, phi=0.1, plo=0.61, phi_p=0.88, pon=0.018, L=0.27, op=0.40, bw=0.92, bm=1.06, lp=2800.0, seed=733),
      dict(sec=1.20, vd=0.94, fl=10.3, f0=280, fp=720, fmid=455, fend=320, tp=0.090, tmid=0.45, fm=40.0, pt=1.24, g0=0.07, g1=0.92, phi=2.0, plo=0.60, phi_p=0.85, pon=0.018, L=0.31, op=0.44, bw=1.15, bm=0.98, lp=2800.0, seed=734),
      dict(sec=0.90, vd=0.66, fl=8.6, f0=370, fp=930, fmid=595, fend=435, tp=0.048, tmid=0.35, fm=38.0, pt=1.42, g0=0.05, g1=0.52, phi=0.9, plo=0.61, phi_p=0.87, pon=0.018, L=0.215, op=0.33, bw=0.66, bm=1.24, lp=2450.0, seed=735),
    ][v]
    sec = P['sec']; vd = P['vd']; fl = P['fl']
    def base_pitch(t):
        t = min(max(t, 0.0), vd)
        if t < P['tp']:
            return P['f0'] + (P['fp'] - P['f0']) * math.sin(math.pi * 0.5 * t / P['tp'])
        if t < P['tmid']:
            u = (t - P['tp']) / max(1e-4, P['tmid'] - P['tp'])
            return P['fp'] + (P['fmid'] - P['fp']) * (1 - (1 - u) ** 1.8)
        u = (t - P['tmid']) / max(1e-4, vd - P['tmid'])
        return P['fmid'] + (P['fend'] - P['fmid']) * u
    def pitch_at(t):
        w = min(1.0, t / (P['tp'] * 1.15))
        return base_pitch(t) + P['fm'] * w * math.sin(2 * math.pi * fl * t + P['phi'])
    body = {"type": "tube", "length": P['L'], "open": P['op'], "throat": 0.5, "at": 0.45, "narrow": 0.25, "glottis": 0.86, "lip": 0.8}
    Ls = []
    t0 = 0.0; k = 0
    while t0 <= vd - 0.055:
        pd = min(P['pt'] / fl, max(0.07, vd - t0 + 0.02))
        # pitch curve of this burst follows the whole call's curve, with the shake baked in
        step = 1.0 / 160.0
        npts = max(3, int(pd / step) + 1)
        pitch = []; press = []; growl = []
        for i in range(npts):
            u = min(pd, i * step)
            pitch.append([round(u, 4), round(max(80.0, pitch_at(t0 + u)), 2)])
            if u < P['pon']:
                pr = P['phi_p'] + (P['plo'] - P['phi_p']) * (u / P['pon'])
            else:
                pr = P['plo'] - 0.02 * ((u - P['pon']) / max(1e-3, pd - P['pon']))
            press.append([round(u, 4), round(pr, 3)])
            growl.append([round(u, 4), round(P['g0'] + (P['g1'] - P['g0']) * min(1.0, (t0 + u) / vd), 3)])
        gk = 0.88 + 0.12 * math.sin(2 * math.pi * fl * t0 + P['phi'] + 0.9)  # the shake also moves the weight
        pk = P.get('pk', 0.88); pl = P.get('pl', 0.84); mid = P.get('mid', 0.68)
        gn = [[0.0, 0.0], [0.007, round(pk * gk, 4)], [round(0.04, 3), round(pl * gk, 4)],
              [round(pd * 0.55, 3), round(mid * gk, 4)], [round(pd * 0.82, 3), round(0.40 * gk, 4)], [round(pd, 3), 0.0]]
        pan = 0.12 * math.sin(2 * math.pi * 0.6 * t0 + 0.4)
        Ls.append(L(round(t0, 4), gn, round(pan, 3),
                    {"type": "throat", "pressure": press, "pitch": pitch, "growl": growl}, body, dur=round(pd, 3)))
        # a little air at each push of the throat
        Ls.append(L(round(t0 + 0.002, 4), round(0.012 * P['bw'] * (0.8 + 0.2 * gk), 4), round(-pan, 3),
                    noise(360, 1150 * P['bm'], 0.030, 0.005, 1), dur=round(min(0.16, pd), 3)))
        t0 += 1.0 / fl; k += 1
    ba = min(vd + 0.025, sec - 0.20)
    Ls.append(L(round(ba, 3), round(0.040 * P['bw'], 4), 0.05, noise(380, 1250 * P['bm'], 0.13, 0.045, 1), dur=min(0.26, round(sec - ba, 3))))
    Ls.append(L(round(ba + 0.055, 3), round(0.025 * P['bw'], 4), -0.06, noise(520, 1550 * P['bm'], 0.10, 0.04, 1), dur=min(0.20, round(sec - ba - 0.055, 3))))
    return base_patch('horse_neigh', sec, P['seed'], set_id='creatures', heavy=False, lowpass=P['lp'], room=0.2, decay=0.6, width=1.0, layers=Ls)

# ---------------------------------------------------------------------------
def build_horse_gallop(v):
    # a 4.000 s loop of four-beat gallop groups on soft earth: every group has its own stride, beat gaps and weights
    P = [
      dict(seed=741, ng=5, off=0.006, stride=0.800, jit=[0.000, 0.010, -0.008, 0.006, -0.006], hz=1.00, w=1.00, b=1.02, p=1.00, dec=0.98, gt=0.32, air=0.88,
           dts=[[0.108, 0.088, 0.096], [0.101, 0.094, 0.090], [0.113, 0.084, 0.100], [0.104, 0.090, 0.087], [0.110, 0.086, 0.094]],
           wts=[[0.76, 0.95, 0.84, 1.00], [0.92, 0.80, 1.00, 0.86], [0.82, 0.98, 0.88, 0.92], [0.98, 0.84, 0.90, 1.00], [0.80, 0.92, 0.78, 0.96]]),
      dict(seed=742, ng=5, off=0.016, stride=0.780, jit=[0.000, -0.012, 0.008, -0.006, 0.010], hz=1.00, w=1.28, b=0.86, p=1.00, dec=1.12, gt=0.46, air=0.80,
           dts=[[0.112, 0.082, 0.102], [0.096, 0.098, 0.092], [0.116, 0.080, 0.096], [0.106, 0.090, 0.084], [0.102, 0.094, 0.100]],
           wts=[[0.62, 0.98, 0.80, 1.00], [0.95, 0.68, 1.00, 0.82], [0.70, 0.96, 0.86, 0.90], [1.00, 0.74, 0.88, 0.96], [0.66, 0.92, 0.72, 0.98]]),
      dict(seed=743, ng=5, off=0.004, stride=0.840, jit=[0.000, 0.008, -0.012, 0.004, -0.004], hz=1.00, w=0.84, b=1.20, p=1.00, dec=0.88, gt=0.24, air=1.35,
           dts=[[0.104, 0.090, 0.092], [0.110, 0.086, 0.088], [0.100, 0.096, 0.094], [0.108, 0.088, 0.086], [0.102, 0.092, 0.098]],
           wts=[[0.86, 0.96, 0.90, 1.00], [0.94, 0.88, 1.00, 0.92], [0.88, 0.98, 0.92, 0.96], [0.96, 0.90, 0.94, 1.00], [0.90, 0.94, 0.86, 0.98]]),
      dict(seed=744, ng=5, off=0.014, stride=0.760, jit=[0.000, 0.012, -0.010, 0.008, -0.008], hz=1.00, w=1.12, b=0.87, p=1.00, dec=1.28, gt=0.56, air=1.90,
           dts=[[0.116, 0.080, 0.106], [0.100, 0.096, 0.090], [0.120, 0.078, 0.098], [0.108, 0.086, 0.088], [0.098, 0.100, 0.102]],
           wts=[[0.70, 0.92, 0.78, 1.00], [0.96, 0.72, 0.98, 0.84], [0.78, 0.90, 0.84, 0.94], [1.00, 0.76, 0.86, 0.92], [0.74, 0.96, 0.68, 1.00]]),
      dict(seed=745, ng=5, off=0.022, stride=0.820, jit=[0.000, -0.006, 0.012, -0.010, 0.006], hz=1.00, w=0.86, b=1.15, p=1.00, dec=0.74, gt=0.16, air=0.40,
           dts=[[0.106, 0.086, 0.094], [0.114, 0.082, 0.090], [0.102, 0.092, 0.092], [0.108, 0.088, 0.084], [0.100, 0.094, 0.096]],
           wts=[[0.82, 1.00, 0.86, 0.92], [0.98, 0.80, 0.94, 0.88], [0.84, 0.96, 0.90, 1.00], [0.94, 0.82, 0.88, 0.96], [0.86, 0.98, 0.80, 0.94]]),
    ][v]
    Ls = []
    pans = [-0.26, 0.20, -0.17, 0.26]
    tmax = 0.0
    idx = 0
    for g in range(P['ng']):
        tg = P['off'] + g * P['stride'] + P['jit'][g]
        tb = tg
        for b in range(4):
            if b > 0:
                tb += P['dts'][g][b - 1] * (1.0 + 0.02 * math.sin(1.7 * idx + 0.6 * v))
            wgt = 1.0 + (P['wts'][g][b] - 1.0) * P['w']
            fp = P['p'] * (0.94 + 0.10 * (((b * 3 + g * 2 + v) % 5) / 4.0))
            hz = 74.0 * P['hz'] * fp
            pan = pans[b] + 0.03 * math.sin(0.9 * idx + 0.3 * v)
            dur = 0.30 * P['dec']
            # the hoof meets wet soft earth: a low thud, a damped clod of ground, a soft puff and a little crumble
            Ls.append(L(round(tb, 4), round(0.80 * wgt, 4), round(pan, 3), thump(round(hz, 2), 0.74, round(0.066 * P['dec'], 4), 0.0042), dur=round(dur, 3)))
            Ls.append(L(round(tb, 4), round(0.38 * wgt, 4), round(pan, 3), strike(0.44, 2.0, 2.4, 0.15), modes('plate', 'stone', round(hz * 1.55, 2), 0.58, 12, 3.2), dur=round(min(dur, 0.22), 3)))
            Ls.append(L(round(tb, 4), round(0.58 * wgt * P['b'], 4), round(pan + 0.03, 3), noise(round(140 * fp, 1), round(820 * (0.82 + 0.18 * P['b']), 1), 0.026, 0.0032, 1, 0.07, 0.24), dur=round(min(dur, 0.27), 3)))
            Ls.append(L(round(tb + 0.001, 4), round(0.24 * wgt * P['b'], 4), round(pan, 3), noise(round(380 * fp, 1), round(1300 * (0.85 + 0.15 * P['b']), 1), 0.013, 0.0015, 2), dur=round(min(dur, 0.14), 3)))
            Ls.append(L(round(tb + 0.006, 4), round(0.115 * wgt * P['b'], 4), round(pan - 0.02, 3), grit(round(120 * P['gt'] / 0.34, 0), 0.006, 0.8, round(0.05 * P['dec'], 4), 0.34), dur=round(min(0.20, P['gt']), 3)))
            # dry grass and dust lifting round the hoof: a little air so the earth is not sealed in felt
            Ls.append(L(round(tb + 0.008, 4), round(0.055 * wgt * P['b'] * P['air'], 4), round(pan + 0.05, 3), noise(round(1900 * fp, 1), round(6200 * (0.86 + 0.14 * P['b']), 1), 0.022, 0.005, 1, 0.05, 0.2), dur=round(min(0.24, P['gt'] + 0.02), 3)))
            tmax = max(tmax, tb + 0.008 + min(0.24, P['gt'] + 0.02), tb + dur)
            idx += 1
    assert tmax < 3.98, f'gallop layer too close to the loop seam: {tmax:.3f} s'
    # plain fold-back loop: anything ringing over 4.0 s wraps onto the head; the beats are all inside the four
    # seconds and the last tail has died before the seam (see the tmax check)
    q = base_patch('horse_gallop', 4.0, P['seed'], set_id='fight', heavy=True, loop=True, lowpass=0.0, room=0.16, decay=0.45, layers=Ls)
    q['loop_xfade'] = False
    return q

# ---------------------------------------------------------------------------
def measure_wav(path):
    sys.path.insert(0, os.path.join(ROOT, 'compose'))
    from song import load, R
    y = load(path)[:int(6.0 * R)] if False else load(path)
    n = len(y)
    m = float(np.abs(y).max())
    # loudest 0.4 s RMS over both channels (pad with zeros if shorter)
    w = int(0.4 * R); N = max(n, w)
    pad = np.zeros((N, 2)); pad[:n] = y
    cs = np.cumsum(np.concatenate([[0.0], (pad ** 2).sum(1)]))
    hop = 480
    starts = np.arange(0, N - w + 1, hop)
    e = (cs[starts + w] - cs[starts]) / (2.0 * w)
    rms4 = 20 * np.log10(np.sqrt(e.max()) + 1e-12)
    # over 2.5 kHz share (mono, 40 Hz - 16 kHz energy)
    mono = y.mean(1); nf = 1 << int(np.ceil(np.log2(len(mono))))
    F = np.abs(np.fft.rfft(mono, nf)) ** 2; hz = np.fft.rfftfreq(nf, 1 / R)
    tot = F[(hz >= 40) & (hz < 16000)].sum() + 1e-30
    over = 100 * F[hz >= 2500].sum() / tot
    # spectral centroid & max single-bin concentration (pure tone check)
    cen = float((F * hz).sum() / (F.sum() + 1e-30))
    flat = float(np.exp(np.log(F[(hz >= 40) & (hz < 16000)] + 1e-20).mean()) / (F[(hz >= 40) & (hz < 16000)].mean() + 1e-30))
    return dict(seconds=n / R, rms4=rms4, peak=m, peak_db=20 * np.log10(m + 1e-12), over2500=over, cen=cen, flat=flat)

def render_patch(p, path_noext):
    pj = path_noext + '.json'; ww = path_noext + '.wav'
    with open(pj, 'w') as f: json.dump(p, f, separators=(',', ':'))
    subprocess.run([BIN, 'render', pj, '-o', ww], check=True, capture_output=True)
    return ww

def calibrate_patch(p, target, tag, lo=-45.0, hi=-8.0):
    lufs = float(p.get('lufs', target))
    ww = None
    for it in range(5):
        p['lufs'] = round(float(np.clip(lufs, -45.0, -8.0)), 2)
        ww = render_patch(p, os.path.join(TMP, tag))
        m = measure_wav(ww)
        d = target - m['rms4']
        if abs(d) < 0.04: break
        lufs += d
    return p, ww, m

def write_final(p, name, v):
    p['name'] = name
    fn = name if v == 0 else f'{name}_v{v}'
    with open(os.path.join(PATCHES, fn + '.json'), 'w') as f:
        json.dump(p, f, separators=(',', ':')); f.write('\n')

if __name__ == '__main__':
    builders = {'house_fall': build_house_fall, 'ice_break': build_ice_break, 'horse_neigh': build_horse_neigh,
                'horse_gallop': build_horse_gallop, 'body_water': build_body_water}
    args = sys.argv[1:] or list(builders.keys())
    for name in args:
        if name not in builders: continue
        for v in range(5):
            p, ww, m = calibrate_patch(builders[name](v), TARGETS[name], f'{name}_{v}')
            write_final(p, name, v)
            print(f'{name} v{v}: {m["seconds"]:.2f}s rms4 {m["rms4"]:.2f} peak {m["peak_db"]:.2f} dBFS over2.5k {m["over2500"]:.2f}% cen {m["cen"]:.0f} lufs {p["lufs"]}')
