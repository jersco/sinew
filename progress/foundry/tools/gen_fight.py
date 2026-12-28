#!/usr/bin/env python3
"""Generate the fight patches from the owner's sketches (reference/fight_sketch.py) using the
Foundry's new building blocks (chatter, blade, rub, whoosh, noise, pops, partials, thump)."""
import json, os, sys, copy
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
PATCHES = os.path.join(ROOT, 'sinew', 'foundry', 'patches')

def L(at=0.0, gain=1.0, pan=0.0, exc=None, body=None, laws=None, **kw):
    d = {"at": at, "gain": gain, "pan": pan, "exciter": exc}
    if body is not None: d["body"] = body
    if laws: d["laws"] = laws
    d.update(kw)
    return d

def chatter(count, spread, width):
    return {"type": "chatter", "count": count, "spread": spread, "width": width}

def blade(f1, damp, peak, second=0.8, lo=420, hi=9500, modes=60, second_lo=1.12, second_hi=1.24, second_damp=0.8):
    return {"type": "blade", "f1": f1, "damp": damp, "modes": modes, "lo": lo, "hi": hi, "peak": peak,
            "second": second, "second_lo": second_lo, "second_hi": second_hi, "second_damp": second_damp}

def thump(hz, drop, tau, rise=0.003, **kw):
    e = {"type": "thump", "hz": hz, "drop": drop, "tau": tau, "rise": rise}
    e.update(kw); return e

def noise(lo, hi, tau, tau2=0.0, mix2=0.0, attack=0.00002, order=2, **kw):
    e = {"type": "noise", "lo": lo, "hi": hi, "order": order, "attack": attack, "tau": tau}
    if tau2: e["tau2"] = tau2
    if mix2: e["mix2"] = mix2
    e.update(kw); return e

def rub(dur, f0, f1):
    return {"type": "rub", "dur": dur, "f0": f0, "f1": f1, "slip": 170.0, "slip_depth": 0.55, "q": 0.16, "attack": 0.012}

def partials(ps, attack=0.0015, detune=0.0, random_phase=False, **kw):
    e = {"type": "partials", "partials": [list(p) for p in ps], "attack": attack}
    if detune: e["detune"] = detune
    if random_phase: e["random_phase"] = True
    e.update(kw); return e

def whoosh(center, width, f0, f1, **kw):
    e = {"type": "whoosh", "center": center, "width": width, "f0": f0, "f1": f1}
    e.update(kw); return e

def pops(count, dur, lo, hi, **kw):
    e = {"type": "pops", "count": count, "dur": dur, "lo": lo, "hi": hi}
    e.update(kw); return e

def write(name, patch):
    with open(os.path.join(PATCHES, name + '.json'), 'w') as f:
        json.dump(patch, f, indent=1)
        f.write('\n')

VAR_SEEDS = [1137, 1274, 1411, 1548, 1685, 1822, 1959, 2096]

# ---------------------------------------------------------------------------
# clash B: sword_clash

def clash_layers(kind, heavy_landing=False):
    p = dict(A=(27, .26, 6, .004, .00010, .13, .12, .0, 3600, .1, .0),
             B=(17, .32, 8, .006, .00014, .20, .55, .5, 2700, .136, .389),
             C=(13.5, .34, 10, .008, .00018, .26, .80, 1.6, 2100, .3714, .389))[kind]
    f1, damp, cnt, spr, wid, sl, low, dr, pk, dirt_a, clean = p
    Ls = []
    Ls.append(L(0.0, 1.0, 0.0, chatter(cnt, spr, wid), blade(f1, damp, pk)))
    Ls.append(L(0.0, 0.6, 0.0, noise(1100, 7000 if kind == 'B' else 8000, .006, .05, .22)))
    Ls.append(L(0.006, 0.42, 0.0, rub(sl, 900 if kind != 'A' else 1500, 2300 if kind != 'A' else 3600)))
    if kind != 'A':
        clang = [(262, .8, .05), (397, 1.0, .06), (611, .9, .07), (873, .7, .06)]
        Ls.append(L(0.0, low * .45, 0.0, partials(clang, attack=0.0015, detune=0.02, random_phase=True)))
        Ls.append(L(0.0, low * 1.0, 0.0, thump(92 if kind == 'B' else 74, 1.7, .075)))
        Ls.append(L(0.0, low * .7, 0.0, thump(178, .6, .05)))
    if kind == 'C':
        Ls.append(L(0.0, 0.20, 0.0, noise(140, 900, .16, attack=.010, gate_hz=47, gate=1.0), laws={"dirt": 0.30}, skip_dirt=True, dur=1.2))
    return Ls, dirt_a, clean

def make_clash(kind, name, seconds, lufs, seed, heavy=False):
    Ls, dirt_a, clean = clash_layers(kind)
    return {"name": name, "seconds": seconds, "seed": seed, "lufs": lufs, "set": "fight", "heavy": heavy,
            "dirt": dirt_a, "dirt_clean": clean, "layers": Ls,
            "space": {"room": 0.30 if kind == 'B' else 0.36, "room_decay": 0.9, "width": 1.0}}

def make_sword_clash():
    write('sword_clash', make_clash('B', 'sword_clash', 0.8, -20.0, 21))

# ---------------------------------------------------------------------------
# cuts

def cut_layers(kind):
    hit = .085
    if kind == 'A':
        d0, dg, dt = 118, .7, .045; wcnt = 26; wg = .7; bones = 0; ring = 0; dirt_a = 0.0001; clean = 0.0
    elif kind == 'B':
        d0, dg, dt = 94, .65, .06; wcnt = 40; wg = 1.0; bones = 3; ring = .18; dirt_a = (2.2 - 1) / 7; clean = .3333
    else:
        d0, dg, dt = 74, .76, .075; wcnt = 60; wg = 1.25; bones = 5; ring = .18; dirt_a = (3.4 - 1) / 7; clean = .3333
    Ls = []
    Ls.append(L(0.0, .32, 0.0, whoosh(.075, .03, 350, {'A': 1900, 'B': 1300, 'C': 1000}[kind]), dur=.25))
    Ls.append(L(hit, dg, 0.0, thump(d0, 1.5, dt)))
    Ls.append(L(hit, .56 if kind == 'B' else .58, 0.0, thump(d0 * 2.05, .7, dt * .6)))
    Ls.append(L(hit, .8, 0.0, noise(500, 3200, .028, attack=.002)))
    if kind != 'A':
        Ls.append(L(hit, .15 if kind == 'B' else .20, 0.0, noise(4200, 9500, .012, attack=.002), dur=.12))
    Ls.append(L(hit + .01, wg, 0.0, pops(wcnt, .07, 190, 900, len_lo=.008, len_hi=.034, fall_lo=.4, fall_hi=1.6, fall_tau=.006, decay=.012, amp_tau=.14), dur=.35))
    return Ls, hit, bones, ring, dirt_a, clean

def make_cut(kind, name, seed):
    Ls, hit, bones, ring, dirt_a, clean = cut_layers(kind)
    # bone clicks (after the hit)
    import random as _r
    rr = _r.Random(seed)
    for j in range(bones):
        t = hit + .012 + rr.expovariate(1 / .018)
        Ls.append(L(round(t, 4), .185, 0.0, noise(600, 2600, .003, attack=0.00005), dur=.03))
    if ring > 0:
        Ls.append(L(hit, ring, 0.0, partials([(1130, 1, .09), (1710, 1, .09), (2390, 1, .09)], attack=.0003), dur=.5))
    p = {"name": name, "seconds": 0.8, "seed": seed, "lufs": -20.0, "set": "fight", "heavy": False,
         "layers": Ls, "space": {"room": 0.22, "room_decay": 0.7, "width": 1.0}}
    if dirt_a > 0.0005:
        p["dirt"] = round(dirt_a, 5); p["dirt_clean"] = clean
    write(name, p)

# ---------------------------------------------------------------------------
# bow, fly, wood, body, volley

def bow_layers(scale=1.0):
    Ls = []
    Ls.append(L(0.0, .81, 0.0, thump(96, .5, .10, rise=.002)))
    Ls.append(L(0.0, .75, 0.0, thump(171, .35, .13, rise=.0015)))
    Ls.append(L(0.0, .46, 0.0, thump(238, .2, .09, rise=.0015)))
    Ls.append(L(0.0, .395, 0.0, thump(143, .05, .16, rise=.001, drop_tau=.05, am_hz=26.0, am_depth=.4)))
    Ls.append(L(0.0, .9, 0.0, noise(300, 1500, .006, .05, .18, order=1)))
    return Ls

def make_bow_shot():
    Ls = bow_layers()
    Ls.append(L(0.01, .48, 0.0, whoosh(.07, .045, 500, 2300), skip_dirt=True, dur=.4))
    p = {"name": "bow_shot", "seconds": 0.74, "seed": 41, "lufs": -20.0, "set": "fight", "heavy": False,
         "dirt": round((1.3 - 1) / 7, 5), "layers": Ls,
         "space": {"room": 0.24, "room_decay": 0.6, "width": 1.0}}
    write('bow_shot', p)

def fly_layers():
    return [L(0.0, 1.0, 0.0, whoosh(.2, .05, 600, 2600, am_hz=65.0, am_depth=.28), dur=.6),
            L(0.0, .25, 0.0, whoosh(.2, .07, 180, 420), dur=.7)]

def make_arrow_fly():
    p = {"name": "arrow_fly", "seconds": 0.55, "seed": 43, "lufs": -20.0, "set": "fight", "heavy": False,
         "layers": fly_layers(), "space": {"room": 0.2, "room_decay": 0.6, "width": 1.2}}
    write('arrow_fly', p)

def wood_layers():
    modes = [(118, .8, .09), (165, 1.0, .13), (248, .8, .11), (330, .55, .08), (478, .35, .05),
             (640, .4, .035), (910, .4, .03), (1450, .3, .02), (2050, .2, .014)]
    Ls = [L(0.0, 2.15, 0.0, partials(modes, attack=.0015, detune=.03, random_phase=True)),
          L(0.0, .9, 0.0, noise(450, 2400, .004, .05, .12, attack=.0006)),
          L(0.0, .26, 0.0, thump(312, 0.0, .16, rise=.010, buzz_hz=[[0, 27.0], [0.8, 40.5]], buzz_depth=1.0, vary_pitch=0.0), dur=.8),
          L(0.0, .22, 0.0, noise(5200, 9500, .008, attack=.0004), dur=.08, skip_dirt=True)]
    return Ls

def make_arrow_hit():
    p = {"name": "arrow_hit", "seconds": 0.8, "seed": 23, "lufs": -20.0, "set": "fight", "heavy": False,
         "dirt": round((1.8 - 1) / 7, 5), "dirt_clean": .6667, "layers": wood_layers(),
         "space": {"room": 0.22, "room_decay": 0.7, "width": 1.0}}
    write('arrow_hit', p)

def body_layers():
    return [L(0.0, .87, 0.0, thump(120.8, .9, .065, rise=.002, vary_pitch=0.0)),
            L(0.0, .69, 0.0, thump(215, .5, .045, rise=.0015, vary_pitch=0.0)),
            L(0.0, .7, 0.0, noise(350, 2400, .016, attack=.0002)),
            L(.012, .9, 0.0, pops(44, .06, 170, 820, len_lo=.008, len_hi=.034, fall_lo=.4, fall_hi=1.6, fall_tau=.006, decay=.012, amp_tau=.12), dur=.3),
            L(.018, .22, 0.0, noise(700, 2800, .003, attack=.0002), dur=.02),
            L(.010, .14, 0.0, noise(5200, 9500, .008, attack=.0004), dur=.08, skip_dirt=True)]

def make_arrow_flesh():
    p = {"name": "arrow_flesh", "seconds": 0.8, "seed": 47, "lufs": -20.0, "set": "fight", "heavy": False,
         "dirt": round((2.4 - 1) / 7, 5), "dirt_clean": .3333, "layers": body_layers(),
         "space": {"room": 0.2, "room_decay": 0.6, "width": 1.0}}
    write('arrow_flesh', p)

def make_arrow_volley():
    import random as _r
    rr = _r.Random(31)
    Ls = []
    # 12 bows in the first fifth of a second
    for _ in range(12):
        at = abs(rr.normalvariate(0.05, 0.05)); g = rr.uniform(.3, .6); pan = rr.uniform(-.8, .8)
        for l in bow_layers():
            l = copy.deepcopy(l); l['at'] = round(at, 4); l['gain'] = round(l['gain'] * g * .4, 4); l['pan'] = round(pan, 3)
            Ls.append(l)
        w = L(.01, .42 * g * .4, pan, whoosh(.07, .045, 500, 2300), dur=.4); w['at'] = round(at + .01, 4); Ls.append(w)
    # 12 arrows in flight
    for _ in range(12):
        at = rr.uniform(.7, 1.5); g = rr.uniform(.12, .4); pan = rr.uniform(-1, 1)
        for l in fly_layers():
            l = copy.deepcopy(l); l['at'] = round(at, 4); l['gain'] = round(l['gain'] * g * .8, 4); l['pan'] = round(pan, 3)
            Ls.append(l)
    # 14 impacts, 1/3 wood, 2/3 body
    for _ in range(14):
        at = 1.55 + rr.gammavariate(2.2, .16); g = rr.uniform(.25, .8); pan = rr.uniform(-.8, .8)
        lay = wood_layers() if rr.random() < 1/3 else body_layers()
        for l in lay:
            l = copy.deepcopy(l); l['at'] = round(at + l['at'], 4); l['gain'] = round(l['gain'] * g, 4); l['pan'] = round(pan, 3)
            Ls.append(l)
        # a little earth under each impact (keeps the volley's low body steady across variations)
        Ls.append(L(at, round(g * 0.30, 4), pan, thump(84, .3, .07, rise=.003, vary_pitch=0.0), dur=.45))
    p = {"name": "arrow_volley", "seconds": 3.6, "seed": 31, "lufs": -20.0, "set": "fight", "heavy": False,
         "layers": Ls, "space": {"width": 1.4}}
    write('arrow_volley', p)


def scale_gain(g, f):
    if isinstance(g, list): return [[t, v * f] for t, v in g]
    return g * f

def old_layers(name, scale, skip_dirt=True):
    src = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), name + '_old.json')))
    out = []
    for l in src['layers']:
        l = copy.deepcopy(l)
        l['gain'] = scale_gain(l['gain'], scale)
        if skip_dirt: l['skip_dirt'] = True
        out.append(l)
    return out

def make_sword_slide(blade_scale=1.0):
    old = json.load(open(os.path.join(PATCHES, 'sword_slide.json')))
    slide = copy.deepcopy(old['layers'][1:])
    Ls, dirt_a, clean = clash_layers('B')
    for l in Ls: l['skip_dirt'] = l.get('skip_dirt', False)
    # the blade part sits at 0; slide layers follow untouched
    layers = Ls + slide
    p = {"name": "sword_slide", "seconds": 0.8, "seed": 13, "lufs": -20.0, "set": "fight", "heavy": False,
         "layers": layers, "space": {"room": 0.24, "room_decay": 0.8, "width": 1.0}}
    write('sword_slide', p)

def make_great_blow(heavy_scale=0.28, seconds=2.6, seed=23):
    Ls, dirt_a, clean = clash_layers('C')
    # slightly shorter low body in the great blow so the heavy landing keeps its punch (crest >= 9 at -16 LUFS)
    for l in Ls:
        e = l['exciter']
        if e.get('type') == 'thump': e['tau'] = round(e['tau'] * 0.65, 5)
        if e.get('type') == 'noise' and e.get('lo') == 140: l['gain'] = 0.16
    Ls = Ls + old_layers('great_blow', heavy_scale, True)
    p = {"name": "great_blow", "seconds": seconds, "seed": seed, "lufs": -16.0, "set": "fight", "heavy": True,
         "dirt": dirt_a, "dirt_clean": clean, "layers": Ls,
         "space": {"room": 0.34, "room_decay": 0.9, "width": 1.1}}
    write('great_blow', p)

if __name__ == '__main__':
    which = sys.argv[1:] or ['all']
    if 'all' in which or 'clash' in which:
        make_sword_clash()
    if 'all' in which or 'cut' in which:
        make_cut('B', 'sword_flesh', 17)
        make_cut('C', 'sword_flesh_heavy', 19)
    if 'all' in which or 'bow' in which:
        make_bow_shot()
    if 'all' in which or 'fly' in which:
        make_arrow_fly()
    if 'all' in which or 'wood' in which:
        make_arrow_hit()
    if 'all' in which or 'body' in which:
        make_arrow_flesh()
    if 'all' in which or 'volley' in which:
        make_arrow_volley()
    if 'all' in which or 'slide' in which:
        make_sword_slide()
    if 'all' in which or 'great' in which:
        make_great_blow()
    print('patches written')
