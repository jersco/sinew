#!/usr/bin/env python3
"""Rebuild blood_splat (splat A/B/C) and body_fall (fall A/B/C) from reference/gore_sketch.py with the
Foundry's new squelch and spray exciters. Canonicals are kind C; variants: blood_splat = A, B, B, C;
body_fall = A, B, B, C (B carries mail)."""
import os, sys, json, copy
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_new_sounds import L, strike, modes, thump, noise, partials, grit, pops, bubbles, whoosh, rub, chatter, crack_body, write, PATCHES

def sq(dur, lo, hi, rate, bright=1.0, tail=0.4, drive=3.2, bias=0.1):
    return {"type": "squelch", "dur": round(float(dur), 4), "rate": round(float(rate), 2), "lo": round(float(lo), 1),
            "hi": round(float(hi), 1), "bright": round(float(bright), 3), "tail": round(float(tail), 3),
            "drive": round(float(drive), 3), "bias": round(float(bias), 3)}

def sp(count, dur, lo=1800.0, hi=6000.0, peak=0.05, spread=0.11):
    return {"type": "spray", "count": int(count), "dur": round(float(dur), 4), "lo": float(lo), "hi": float(hi),
            "peak": float(peak), "spread": float(spread)}

def r(x, n=4): return round(float(x), n)

# kind tables from gore_sketch.py; cfg holds Foundry-side calibration
SPLAT = dict(
    A=dict(d=0.62, low=0.62, f=112.0, wet=(0.40, 1), sp=70, l=0, dr=1.3),
    B=dict(d=0.80, low=0.85, f=88.0, wet=(0.58, 2), sp=120, l=2, dr=1.8),
    C=dict(d=0.95, low=1.10, f=70.0, wet=(0.62, 3), sp=160, l=3, dr=2.6),
)
FALL = dict(
    A=dict(f=62.0, mud=0.30, mail=0, dr=1.2, d=1.00),
    B=dict(f=56.0, mud=0.22, mail=26, dr=1.8, d=1.15),
    C=dict(f=47.0, mud=0.42, mail=14, dr=2.8, d=1.35),
)
CFG = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gore_cfg.json')))

def make_splat(name, kind, rng, seed, tag, over=None):
    k = SPLAT[kind]; cf = dict(CFG['splat'][kind])
    if over: cf.update(over)
    layers = []
    d = k['d']; low = k['low'] * cf.get('low_mul', 1.0)
    f = k['f'] * cf.get('f_mul', 1.0) * rng.uniform(0.88, 1.14)
    layers.append(L(0.0, r(low), 0.0, thump(r(f), 1.4, 0.045, 0.003, drop_tau=0.022), dur=r(max(0.3, d))))
    layers.append(L(0.0, r(low * 0.7), 0.0, thump(r(f * 2.1), 0.8, 0.03, 0.003, drop_tau=0.022), dur=r(max(0.25, d * 0.8))))
    layers.append(L(0.0, r(0.6 * cf.get('slap_mul', 1.0)), 0.0, noise(500, 5200, 0.007, 0.0003, 1, 0.035, 0.3), dur=r(0.25)))
    tw = cf.get('wet_mul', 1.0)
    for j in range(k['wet'][1]):
        dur = k['wet'][0] * rng.uniform(0.7, 1.15)
        lo = rng.uniform(280, 430) + cf.get('lo_add', 0.0); hi = rng.uniform(1100, 1700) + cf.get('hi_add', 0.0); rate = rng.uniform(120, 230)
        at = 0.006 + (0.0 if j == 0 else rng.uniform(0.05, 0.2))
        g = (1.25 if j == 0 else rng.uniform(0.4, 0.75)) * tw
        layers.append(L(r(at), r(g), 0.0, sq(dur, lo, hi, rate, 1.1 * cf.get('sq_bright', 1.0), cf.get('sq_tail', 0.27)), dur=r(min(d - at, dur) + 0.04)))
    layers.append(L(0.012, r(0.62 * cf.get('spray_mul', 1.0)), 0.0,
                    sp(int(k['sp'] * rng.uniform(0.8, 1.25)), d - 0.03), dur=r(d - 0.03), raw=True))
    lm = cf.get('lump_mul', 1.0)
    for _ in range(k['l']):
        size = rng.uniform(0.8, 1.5)
        at = rng.uniform(0.14, 0.42)
        g = rng.uniform(0.14, 0.28) * lm
        layers.append(L(r(at), r(0.9 * g), 0.0, thump(r(150.0 / size), 0.6, r(0.022 * size), 0.003, drop_tau=0.022), dur=0.18, raw=True))
        layers.append(L(r(at), r(0.5 * g), 0.0, noise(250, 1400, 0.012, 0.0005, 1), dur=0.14, raw=True))
        layers.append(L(r(at), r(0.55 * g), 0.0, sq(0.14, 300, 1000, 200, 0.4 * cf.get('sq_bright', 1.0), cf.get('lump_tail', 0.4)), dur=0.16, raw=True))
    p = {"name": name, "seconds": r(cf['seconds']), "seed": int(seed), "lufs": -20.0, "set": "fight", "heavy": True,
         "dirt": r(cf['dirt']), "dirt_clean": r(cf['clean']), "layers": layers,
         "space": {"room": r(cf['room']), "room_decay": r(cf['decay']), "width": r(cf.get('width', 1.05))}}
    if cf.get('lowpass', 0): p['lowpass'] = r(cf['lowpass'])
    return p

def heavy_layers(layers, name, t, g, f, q, gnoise, rng, cf=None):
    # heavy(T_(.5), r, f*q, .8): three thumps, a low noise, a mid noise; all scaled by the hit gain
    cf = cf or {}
    tm = cf.get('thump_mul', 1.0)
    layers.append(L(r(t), r(1.0 * g * tm), 0.0, thump(r(f * q), 0.9, 0.075, 0.004, drop_tau=0.022), dur=0.55))
    layers.append(L(r(t), r(0.85 * g * tm), 0.0, thump(r(f * q * 1.9), 0.6, 0.05, 0.003, drop_tau=0.022), dur=0.45))
    layers.append(L(r(t), r(0.5 * g * tm), 0.0, thump(r(f * q * 3.1), 0.5, 0.03, 0.002, drop_tau=0.022), dur=0.35))
    layers.append(L(r(t), r(0.8 * g * cf.get('lo_noise_mul', 1.0)), 0.0, noise(70, 420, 0.05, 0.003, 1), dur=0.4))
    layers.append(L(r(t), r(0.22 * g * cf.get('mid_noise_mul', 1.0)), 0.0, noise(400, 1800, 0.012, 0.0005, 1), dur=0.2))

def make_fall(name, kind, rng, seed, tag, over=None):
    k = FALL[kind]; cf = dict(CFG['fall'][kind])
    if over: cf.update(over)
    layers = []
    d = k['d']
    f = k['f'] * rng.uniform(0.9, 1.12)
    kk = rng.uniform(0.07, 0.15)
    t2 = kk + rng.uniform(0.07, 0.13); g2 = rng.uniform(0.5, 0.75)
    t3 = kk + rng.uniform(0.19, 0.32); g3 = rng.uniform(0.25, 0.42)
    hits = [(0.0, 0.5, 1.5), (kk, 1.0, 1.0), (t2, g2, 1.35), (t3, g3, 1.7)]
    fm = cf.get('f_mul', 1.0); smooth = cf.get('mud_mul', 1.0)
    for (a, g, q) in hits:
        heavy_layers(layers, name, a, g * cf.get('hit_mul', 1.0), f * fm, q, 0.8, rng, cf)
        sd = rng.uniform(0.12, 0.3)
        layers.append(L(r(a + 0.008), r(k['mud'] * g * smooth), 0.0, sq(sd, 220 + cf.get('sq_lo_add', 0.0), 900 + cf.get('sq_hi_add', 0.0), 110, cf.get('sq_bright', 0.35), 0.4), dur=r(sd + 0.05)))
    # cloth swelling under the fall
    cdur = kk + 0.45
    cl = L(0.0, r(0.10 * cf.get('cloth_mul', 1.0)), 0.0, noise(350, 2200, 0.0, 0.02, 1),
           dur=r(cdur))
    cl['gain'] = [[0.0, 0.0], [r(cdur * 0.42), r(0.10 * cf.get('cloth_mul', 1.0))], [r(cdur), 0.0]]
    layers.append(cl)
    # mail after the dirt (raw): rings and buckles on trunk, shoulder, arm
    if k['mail'] > 0:
        mm = cf.get('mail_mul', 1.0)
        for (a, g, q) in hits[1:]:
            cnt = max(3, int(k['mail'] * g))
            nev = max(3, min(8, cnt // 3))
            for e in range(nev):
                at = a + 0.004 + rng.uniform(0.0, 0.05) * (e + 0.3) + rng.gamma(1.2, 0.018)
                ps = []
                for rr in range(2):
                    c = rng.uniform(900.0, 2900.0)
                    for ratio, amp, tau in ((1.0, 1.0, 0.009), (1.47, 0.7, 0.007), (2.13, 0.4, 0.004)):
                        hz = c * ratio * rng.uniform(0.97, 1.03)
                        if hz < 15000:
                            ps.append([r(hz, 1), r(amp * rng.uniform(0.6, 1.0), 3), r(tau * rng.uniform(0.8, 1.25), 4)])
                eg = min(1.0, float(np.exp(rng.normal(-1.0, 0.6))))
                layers.append(L(r(at), r(0.17 * g * eg * mm), r(rng.uniform(-0.15, 0.15)), partials(ps, attack=0.002, detune=0.015), dur=0.08, raw=True))
    # kind C extra wet tail and spray after the dirt
    if kind == 'C':
        layers.append(L(r(kk + 0.12), r(0.2 * cf.get('cwet_mul', 1.0)), 0.0, sq(0.5, 250 + cf.get('cwet_lo_add', 0.0), 900 + cf.get('cwet_hi_add', 0.0), 90, cf.get('cwet_bright', 0.5), 0.5), dur=0.55))
        layers.append(L(r(kk + 0.02), r(0.14 * cf.get('cspray_mul', 1.0)), 0.0, sp(30, 0.4, 1400, 4000), dur=0.4, raw=True))
    p = {"name": name, "seconds": r(cf['seconds']), "seed": int(seed), "lufs": -17.0, "set": "fight", "heavy": True,
         "dirt": r(cf['dirt']), "dirt_clean": r(cf['clean']), "layers": layers,
         "space": {"room": r(cf['room']), "room_decay": r(cf['decay']), "width": r(cf.get('width', 1.05))}}
    if cf.get('lowpass', 0): p['lowpass'] = r(cf['lowpass'])
    return p

def main():
    which = sys.argv[1:] or ['blood_splat', 'body_fall']
    # (kind, seed) for canonical then variants 1..4
    if 'blood_splat' in which:
        plan = [('C', 73, 'canon'), ('A', 201, 'v1'), ('B', 102, 'v2'), ('B', 103, 'v3'), ('C', 104, 'v4')]
        for idx, (kind, seed, vk) in enumerate(plan):
            over = CFG.get('splat_' + vk, {})
            p = make_splat('blood_splat', kind, np.random.default_rng([seed, 11, 2]), seed, 'c' if idx == 0 else f'v{idx}', over)
            write('blood_splat' if idx == 0 else f'blood_splat_v{idx}', p)
        print('blood_splat written')
    if 'body_fall' in which:
        plan = [('C', 79, 'canon'), ('A', 201, 'v1'), ('B', 202, 'v2'), ('B', 303, 'v3'), ('C', 204, 'v4')]
        for idx, (kind, seed, vk) in enumerate(plan):
            over = CFG.get('fall_' + vk, {})
            p = make_fall('body_fall', kind, np.random.default_rng([seed, 13, 4]), seed, 'c' if idx == 0 else f'v{idx}', over)
            write('body_fall' if idx == 0 else f'body_fall_v{idx}', p)
        print('body_fall written')

if __name__ == '__main__':
    main()
