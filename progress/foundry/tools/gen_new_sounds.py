#!/usr/bin/env python3
"""New game sounds for the Foundry: shield_block, armor_hit, bone_break, blood_splat, body_fall,
axe_chop_wood, gate_break, footstep_mud, footstep_stone, and the four quiet UI sounds (leather, iron latch,
stone, wax seal). Heavy, dirty, short; no ring or plink. Uses the Foundry's exciters and bodies only."""
import os, json
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
PATCHES = os.path.join(ROOT, 'sinew', 'foundry', 'patches')

def L(at=0.0, gain=1.0, pan=0.0, exc=None, body=None, laws=None, **kw):
    d = {"at": round(float(at), 4), "gain": gain, "pan": pan, "exciter": exc}
    if body is not None: d["body"] = body
    if laws: d["laws"] = laws
    d.update(kw)
    return d

def strike(hardness=0.7, velocity=2.2, mass=1.5, restitution=0.25, bounces=0):
    return {"type": "strike", "hardness": hardness, "velocity": velocity, "mass": mass, "restitution": restitution, "bounces": bounces}

def modes(shape, material, hz, size=0.4, n=24, damp=1.6, bend=0.0):
    d = {"type": "modes", "shape": shape, "material": material, "size": size, "hz": hz, "modes": n, "damp": damp}
    if bend: d["bend"] = bend; d["bend_fall"] = 0.06
    return d

def thump(hz, drop=0.8, tau=0.05, rise=0.002, **kw):
    e = {"type": "thump", "hz": hz, "drop": drop, "tau": tau, "rise": rise, "vary_pitch": 0.04}
    e.update(kw); return e

def noise(lo, hi, tau=0.01, attack=0.0004, order=2, tau2=0.0, mix2=0.0, gate_hz=0.0, gate=0.0, norm=True):
    e = {"type": "noise", "lo": lo, "hi": hi, "order": order, "attack": attack, "tau": tau}
    if tau2: e["tau2"] = tau2
    if mix2: e["mix2"] = mix2
    if gate_hz: e["gate_hz"] = gate_hz; e["gate"] = gate
    if not norm: e["norm"] = False
    return e

def partials(ps, attack=0.0008, detune=0.015, random_phase=True, **kw):
    e = {"type": "partials", "partials": [list(map(float, p)) for p in ps], "attack": attack, "detune": detune, "random_phase": random_phase}
    e.update(kw); return e

def grit(density, size, spread=0.8, decay=0.06, tone=0.5):
    return {"type": "grit", "density": density, "size": size, "spread": spread, "decay": decay, "tone": tone}

def pops(count, dur, lo, hi, len_lo=0.006, len_hi=0.028, fall_lo=0.4, fall_hi=1.6, fall_tau=0.006, decay=0.01, amp_tau=0.12):
    return {"type": "pops", "count": int(count), "dur": dur, "lo": lo, "hi": hi, "len_lo": len_lo, "len_hi": len_hi,
            "fall_lo": fall_lo, "fall_hi": fall_hi, "fall_tau": fall_tau, "decay": decay, "amp_tau": amp_tau}

def bubbles(size, density=70.0, decay=0.018, rise=0.3, spread=0.4):
    return {"type": "bubbles", "size": size, "density": density, "decay": decay, "rise": rise, "spread": spread}

def whoosh(center, width, f0, f1, q=0.4, am_hz=0.0, am_depth=0.0):
    e = {"type": "whoosh", "center": center, "width": width, "f0": f0, "f1": f1, "q": q}
    if am_hz: e["am_hz"] = am_hz; e["am_depth"] = am_depth
    return e

def rub(dur, f0, f1, slip=140.0, slip_depth=0.5, q=0.2, attack=0.012):
    return {"type": "rub", "dur": dur, "f0": f0, "f1": f1, "slip": slip, "slip_depth": slip_depth, "q": q, "attack": attack}

def chatter(count, spread, width):
    return {"type": "chatter", "count": count, "spread": spread, "width": width}

def crack_body(material, shape, hz, size=0.5, n=28, damp=1.5, breaks=4, every=0.2, force=0.8):
    return {"type": "crack", "material": material, "shape": shape, "size": size, "hz": hz, "modes": n, "damp": damp,
            "breaks": breaks, "every": every, "force": force}

def write(name, patch):
    with open(os.path.join(PATCHES, name + '.json'), 'w') as f:
        json.dump(patch, f, separators=(',', ':')); f.write('\n')

def patch(name, seconds, lufs, layers, set_id='fight', heavy=False, dirt=0.18, clean=0.3, room=0.24, decay=0.7, width=1.05, seed=31, lowpass=0.0):
    p = {"name": name, "seconds": seconds, "seed": seed, "lufs": lufs, "set": set_id, "heavy": heavy,
         "dirt": round(dirt, 4), "dirt_clean": clean, "layers": layers,
         "space": {"room": room, "room_decay": decay, "width": width}}
    if lowpass: p["lowpass"] = lowpass
    write(name, p)

def make_shield_block():
    Ls = [
        # the board takes the blow: a mid wood thud through a broad plate
        L(0.0, 0.46, 0.0, strike(0.56, 2.6, 2.2), modes('plate', 'wood', 172, 0.6, 26, 2.0)),
        L(0.0, 0.34, 0.0, thump(132, 0.75, 0.048, 0.0022)),
        # iron rim and boss clank (short, damped, no ring)
        L(0.0, 0.95, 0.05, strike(0.86, 2.0, 0.5), modes('bar', 'steel', 1280, 0.1, 14, 2.2)),
        L(0.0, 1.7, 0.05, partials([(640, 1.0, .04), (1080, .85, .032), (1680, .72, .022), (2500, .6, .015), (3600, .45, .010), (4700, .3, .007)])),
        # crack of the contact, leather strap and short second knock
        L(0.0, 1.5, 0.0, noise(480, 5200, 0.011, 0.0004, 2, 0.04, 0.2)),
        L(0.0, 2.4, -0.08, noise(2400, 6800, 0.0055, 0.0003)),
        L(0.0, 0.55, 0.0, chatter(5, 0.005, 0.00045)),
        L(0.032, 0.50, 0.06, noise(340, 1800, 0.02, 0.001, 2), dur=0.18),
        L(0.0, 0.34, 0.0, noise(200, 800, 0.045, 0.003, 1), dur=0.5),
    ]
    patch('shield_block', 0.72, -18.0, Ls, dirt=0.18, clean=0.34, room=0.24, decay=0.7, seed=61)

def make_armor_hit():
    Ls = [
        # plate takes a dull blow, then the mail shifts
        L(0.0, 0.72, 0.0, strike(0.44, 2.4, 3.0), modes('plate', 'steel', 470, 0.46, 26, 1.85)),
        L(0.0, 0.22, 0.0, thump(150, 0.55, 0.04, 0.0025)),
        L(0.0, 1.05, 0.0, noise(300, 1900, 0.02, 0.0012, 2, 0.05, 0.16)),
        L(0.0, 0.58, 0.0, noise(800, 3800, 0.012, 0.0008, 2)),
        # mail rattles under it: gated grit in the upper middle, short
        L(0.008, 0.52, 0.08, grit(260, 0.0055, 0.8, 0.045, 0.45), laws={"dirt": 0.2}),
        L(0.004, 0.44, -0.06, noise(1900, 5200, 0.02, 0.003, 2, gate_hz=73, gate=0.4)),
        L(0.0, 0.42, 0.0, noise(700, 2800, 0.007, 0.0005)),
    ]
    patch('armor_hit', 0.68, -20.0, Ls, dirt=0.24, clean=0.26, room=0.22, decay=0.65, seed=67)

def make_bone_break():
    Ls = [
        # dry snap: high crack then a lower crunch, tiny bone body, low thud for the limb
        L(0.0, 1.3, 0.0, noise(850, 4600, 0.0035, 0.0003, 2, 0.012, 0.22)),
        L(0.0, 0.68, 0.0, strike(0.72, 2.8, 0.6), modes('bar', 'bone', 560, 0.18, 16, 2.3)),
        L(0.022, 1.25, 0.03, noise(760, 3800, 0.006, 0.0004)),
        L(0.012, 0.2, 0.0, thump(144, 0.7, 0.03, 0.0018)),
        L(0.006, 0.55, -0.05, grit(190, 0.0045, 0.9, 0.045, 0.5), laws={"dirt": 0.25}),
        L(0.0, 0.42, 0.0, noise(320, 1800, 0.026, 0.001, 2)),
    ]
    patch('bone_break', 0.58, -20.0, Ls, dirt=0.16, clean=0.4, room=0.2, decay=0.55, seed=71)

def make_blood_splat():
    Ls = [
        # wet burst: low gush, chirped pops, bubbles, then small drops after
        L(0.0, 0.64, 0.0, thump(118, 0.8, 0.05, 0.0022)),
        L(0.0, 1.1, 0.0, noise(340, 2600, 0.026, 0.0015, 2, 0.06, 0.2)),
        L(0.006, 1.15, 0.0, pops(76, 0.075, 190, 1900, 0.005, 0.027, 0.4, 1.6, 0.006, 0.009, 0.11), dur=0.32),
        L(0.012, 0.75, 0.04, bubbles(0.0038, 120, 0.016, 0.35, 0.5), dur=0.28),
        L(0.0, 0.62, 0.0, noise(700, 4200, 0.006, 0.0004)),
    ]
    for k, (t, pan, g, f) in enumerate(((0.13, 0.25, 0.20, 650), (0.19, -0.2, 0.16, 820), (0.26, 0.1, 0.13, 540), (0.33, -0.12, 0.10, 720), (0.42, 0.18, 0.08, 880))):
        Ls.append(L(t, g, pan, thump(f, 0.9, 0.012, 0.0012, vary_pitch=0.06), dur=0.07))
        Ls.append(L(t, g * 1.3, pan, noise(1500, 4500, 0.005, 0.0005), dur=0.04))
    patch('blood_splat', 0.74, -20.0, Ls, dirt=0.26, clean=0.24, room=0.18, decay=0.55, seed=73)

def make_body_fall():
    Ls = [
        # the body lands: muddy slap, heavy thud, squelch, gear settles
        L(0.0, 0.55, 0.0, thump(108, 0.9, 0.07, 0.003)),
        L(0.0, 1.25, 0.0, noise(220, 1100, 0.045, 0.002, 2, 0.11, 0.2)),
        L(0.0, 0.86, 0.0, noise(550, 3200, 0.02, 0.001, 2, 0.06, 0.18)),
        L(0.0, 0.46, 0.0, strike(0.4, 2.2, 4.2), modes('membrane', 'flesh', 118, 0.6, 10, 1.3)),
        L(0.004, 0.72, 0.0, bubbles(0.006, 80, 0.026, 0.25, 0.55), dur=0.34),
        L(0.006, 0.78, -0.1, pops(32, 0.065, 200, 1600, 0.006, 0.028, 0.4, 1.5, 0.007, 0.012, 0.12), dur=0.26),
        # gear: mail and a small iron clasp knock a moment after the body hits
        L(0.035, 0.82, 0.12, grit(210, 0.0065, 0.9, 0.10, 0.55), laws={"dirt": 0.22}),
        L(0.045, 0.52, 0.18, partials([(486, 1.0, .045), (824, .75, .034), (1290, .55, .022), (1920, .3, .014)])),
        L(0.105, 0.40, -0.14, partials([(560, 1.0, .04), (910, .7, .03), (1460, .5, .02), (2100, .28, .012)])),
        L(0.09, 0.62, 0.05, noise(520, 3600, 0.035, 0.006, 2, gate_hz=41, gate=0.45), dur=0.4),
        L(0.15, 0.36, 0.0, noise(360, 1800, 0.11, 0.02, 1), dur=0.6),
    ]
    patch('body_fall', 1.05, -17.0, Ls, heavy=True, dirt=0.20, clean=0.32, room=0.24, decay=0.8, seed=79)

def make_axe_chop_wood():
    Ls = [
        # axe bites the block: hard wood knock, split crack, a little iron bite
        L(0.0, 0.52, 0.0, strike(0.64, 3.0, 2.4), modes('bar', 'wood', 290, 0.32, 20, 2.0)),
        L(0.0, 0.7, 0.0, partials([(330, 1.0, .07), (576, .85, .05), (960, .78, .034), (1520, .7, .022), (2320, .55, .013)])),
        L(0.0, 1.7, 0.0, noise(650, 4800, 0.006, 0.0004, 2, 0.03, 0.2)),
        L(0.0, 0.34, 0.0, thump(126, 0.8, 0.042, 0.0022)),
        L(0.006, 3.2, 0.08, noise(2400, 6600, 0.005, 0.0004)),
        L(0.015, 0.54, -0.06, grit(170, 0.0045, 0.85, 0.045, 0.5), laws={"dirt": 0.22}),
        L(0.0, 0.56, 0.0, noise(320, 1500, 0.03, 0.002, 2), dur=0.3),
    ]
    patch('axe_chop_wood', 0.66, -18.0, Ls, dirt=0.20, clean=0.34, room=0.22, decay=0.65, seed=83)

def make_gate_break():
    Ls = [
        # the gate gives: first slam, then the post and boards tear apart piece by piece
        L(0.0, 0.86, 0.0, strike(0.56, 3.0, 5.4), modes('plate', 'wood', 138, 0.78, 28, 1.9)),
        L(0.0, 0.34, 0.0, thump(110, 0.9, 0.075, 0.003)),
        L(0.0, 1.8, 0.0, noise(420, 3800, 0.02, 0.0007, 2, 0.07, 0.2)),
        L(0.004, 0.60, 0.08, partials([(286, 1.0, .11), (472, .8, .085), (768, .56, .06), (1210, .36, .036)])),
        L(0.006, 0.7, -0.06, strike(0.58, 2.6, 2.8), crack_body('wood', 'bar', 224, 0.52, 30, 1.55, 6, 0.14, 0.82), dur=1.25),
        L(0.16, 0.58, 0.16, noise(1000, 4800, 0.014, 0.001, 2, 0.045, 0.2)),
        L(0.30, 0.48, -0.18, noise(850, 4400, 0.012, 0.001, 2, 0.04, 0.2)),
        L(0.44, 0.42, 0.12, noise(900, 4600, 0.012, 0.001, 2, 0.038, 0.2)),
        L(0.62, 0.32, -0.1, noise(760, 3800, 0.02, 0.001, 2, 0.06, 0.25)),
        L(0.22, 0.56, 0.06, grit(250, 0.008, 0.95, 0.20, 0.45), laws={"dirt": 0.25}),
        L(0.10, 0.36, 0.0, noise(320, 2000, 0.26, 0.02, 1), dur=0.9),
    ]
    patch('gate_break', 1.65, -16.0, Ls, heavy=True, dirt=0.22, clean=0.3, room=0.24, decay=0.9, seed=89)

def make_footstep_mud():
    Ls = [
        L(0.0, 0.62, 0.0, thump(100, 0.8, 0.045, 0.0018)),
        L(0.0, 1.3, 0.0, noise(230, 1900, 0.036, 0.009, 2, 0.055, 0.18)),
        L(0.004, 0.72, 0.0, bubbles(0.0062, 85, 0.02, 0.25, 0.5), dur=0.26),
        L(0.004, 0.62, -0.06, pops(18, 0.06, 190, 1500, 0.005, 0.026, 0.4, 1.5, 0.007, 0.011, 0.1), dur=0.22),
        L(0.075, 0.52, 0.05, noise(300, 1600, 0.028, 0.007, 2), dur=0.2),
    ]
    patch('footstep_mud', 0.5, -24.0, Ls, dirt=0.2, clean=0.34, room=0.14, decay=0.45, seed=97)

def make_footstep_stone():
    Ls = [
        L(0.0, 0.36, 0.0, thump(152, 0.55, 0.03, 0.0018)),
        L(0.0, 1.8, 0.0, noise(700, 3800, 0.010, 0.0005, 2, 0.028, 0.16)),
        L(0.0, 0.6, 0.04, strike(0.58, 1.6, 0.5), modes('bar', 'stone', 760, 0.16, 10, 2.8)),
        L(0.003, 0.85, -0.05, grit(200, 0.0045, 0.8, 0.03, 0.5), laws={"dirt": 0.18}),
        L(0.055, 1.05, 0.06, noise(780, 3400, 0.009, 0.0006, 2), dur=0.08),
        L(0.0, 0.35, 0.05, noise(1700, 4400, 0.006, 0.0006, 2), dur=0.06),
    ]
    patch('footstep_stone', 0.5, -24.0, Ls, dirt=0.14, clean=0.42, room=0.16, decay=0.5, seed=101)

# --- UI: leather, iron latch, stone and wax seal; very short, quiet, no tones
def uipatch(name, seconds, layers, seed):
    patch(name, seconds, -27.0, layers, set_id='city', heavy=False, dirt=0.12, clean=0.5, room=0.08, decay=0.3, width=1.0, seed=seed)

def make_ui_open():
    Ls = [
        L(0.004, 0.85, 0.0, thump(156, 0.6, 0.014, 0.0016)),
        L(0.0, 0.66, -0.05, whoosh(0.062, 0.032, 190, 600, 0.45), dur=0.16),
        L(0.0, 0.72, 0.04, noise(280, 1400, 0.03, 0.010, 2), dur=0.18),
        L(0.012, 0.44, 0.08, grit(150, 0.004, 0.8, 0.03, 0.35), dur=0.16),
        L(0.0, 0.30, 0.0, noise(1200, 3400, 0.006, 0.001, 2), dur=0.05),
    ]
    uipatch('ui_open', 0.5, Ls, 131)

def make_ui_close():
    Ls = [
        L(0.0, 0.56, 0.0, thump(148, 0.5, 0.018, 0.0016)),
        L(0.0, 0.95, 0.0, noise(300, 1600, 0.016, 0.001, 2, 0.04, 0.14)),
        L(0.012, 1.8, 0.06, noise(1600, 5800, 0.0045, 0.0004, 2)),
        L(0.014, 0.62, 0.06, strike(0.8, 1.6, 0.25), modes('bar', 'steel', 1520, 0.05, 8, 4.0), dur=0.05),
        L(0.0, 0.30, -0.04, noise(360, 1700, 0.026, 0.004, 2), dur=0.1),
    ]
    uipatch('ui_close', 0.5, Ls, 137)

def make_ui_confirm():
    Ls = [
        L(0.0, 0.6, 0.0, thump(164, 0.45, 0.018, 0.0016)),
        L(0.0, 1.0, 0.0, noise(280, 1500, 0.02, 0.0016, 2, 0.05, 0.16)),
        L(0.004, 1.55, 0.05, noise(1400, 4800, 0.005, 0.0005, 2)),
        L(0.006, 0.52, -0.05, strike(0.54, 1.4, 0.3), modes('bar', 'stone', 820, 0.08, 9, 3.2), dur=0.05),
        L(0.0, 0.64, 0.0, grit(170, 0.004, 0.7, 0.025, 0.4), dur=0.12),
        L(0.0, 0.55, 0.0, noise(700, 2600, 0.012, 0.001, 2), dur=0.08),
    ]
    uipatch('ui_confirm', 0.5, Ls, 139)

def make_ui_deny():
    Ls = [
        L(0.0, 0.7, 0.0, thump(118, 0.4, 0.028, 0.002)),
        L(0.0, 0.7, 0.0, strike(0.4, 1.8, 1.2), modes('bar', 'stone', 310, 0.16, 10, 3.0), dur=0.14),
        L(0.0, 1.25, 0.0, noise(260, 1700, 0.022, 0.0014, 2, 0.045, 0.14)),
        L(0.006, 0.85, 0.04, noise(950, 3600, 0.008, 0.001, 2), dur=0.06),
        L(0.02, 0.42, -0.05, noise(300, 1400, 0.03, 0.006, 2), dur=0.1),
    ]
    uipatch('ui_deny', 0.5, Ls, 149)

if __name__ == '__main__':
    for fn in (make_shield_block, make_armor_hit, make_bone_break, make_blood_splat, make_body_fall,
               make_axe_chop_wood, make_gate_break, make_footstep_mud, make_footstep_stone,
               make_ui_open, make_ui_close, make_ui_confirm, make_ui_deny):
        fn()
    print('new sounds written')
