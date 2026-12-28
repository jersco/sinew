#!/usr/bin/env python3
"""Siege and collapse sounds (first four jobs): wall_fall, wall_crack, ram_hit, ladder_set, ladder_fall,
tower_roll (loop), tower_bridge. Heavy, dirty, short (or looped), no recordings."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_new_sounds import (L, strike, modes, thump, noise, partials, grit, pops, bubbles, whoosh, rub, chatter,
                            crack_body, patch, write, PATCHES)

def make_wall_fall():
    Ls = []
    # the crack that starts it all: sharp stone snap, a little stone body, the wall's own cracking body
    Ls.append(L(0.0, 0.95, 0.0, strike(0.56, 3.0, 4.0), modes('plate', 'stone', 132, 0.9, 26, 1.9)))
    Ls.append(L(0.0, 1.5, 0.0, noise(480, 4200, 0.014, 0.0007, 2, 0.05, 0.18)))
    Ls.append(L(0.0, 0.55, 0.06, noise(2500, 7200, 0.005, 0.0004, 2)))
    Ls.append(L(0.02, 0.8, -0.05, strike(0.55, 2.8, 4.5), crack_body('stone', 'plate', 104, 0.9, 30, 1.6, 7, 0.33, 0.86), dur=2.5))
    # big blocks landing low and heavy, one after another (pitch, time, gain, pan)
    blocks = [(96, 0.10, 1.0, -0.12), (82, 0.38, 0.80, 0.22), (112, 0.70, 0.94, -0.28),
              (76, 1.02, 0.70, 0.3), (92, 1.38, 0.84, -0.16), (70, 1.74, 0.58, 0.18)]
    for hz, t, g, pan in blocks:
        Ls.append(L(t, round(g * 0.92, 3), pan, strike(0.48, 2.8, 4.6), modes('plate', 'stone', hz, 0.9, 22, 1.45), dur=1.1))
        Ls.append(L(t, round(g * 0.30, 3), pan, thump(round(hz * 0.86, 1), 0.85, 0.09, 0.003), dur=0.8))
        Ls.append(L(t, round(g * 0.86, 3), pan, noise(220, 1500, 0.05, 0.0014, 2, 0.11, 0.16), dur=0.8))
        Ls.append(L(t, round(g * 0.62, 3), pan + 0.1, noise(900, 4200, 0.022, 0.0008, 2), dur=0.3))
        Ls.append(L(t + 0.006, round(g * 0.42, 3), pan, grit(230, 0.008, 0.9, 0.10, 0.5), laws={"dirt": 0.22}, dur=0.7))
    # rubble and small stones running down after
    Ls.append(L(0.18, 0.95, 0.0, grit(300, 0.010, 0.9, 0.48, 0.5), laws={"dirt": 0.25}, dur=2.3))
    Ls.append(L(0.45, 0.68, 0.3, grit(230, 0.016, 1.0, 0.55, 0.45), laws={"dirt": 0.2}, dur=2.1))
    for t, g, pan in ((0.55, 0.22, 0.3), (0.88, 0.27, -0.25), (1.22, 0.2, 0.15), (1.56, 0.25, 0.32), (1.96, 0.17, -0.2), (2.24, 0.14, 0.1)):
        Ls.append(L(t, g, pan, noise(760, 2900, 0.012, 0.0006, 2), dur=0.09))
        Ls.append(L(t, round(g * 0.6, 3), pan, thump(round(180 + 60 * g / 0.25, 1), 0.6, 0.016, 0.0014), dur=0.08))
    # dust rolling out
    Ls.append(L(0.15, 0.36, 0.0, noise(170, 900, 0.55, 0.12, 1), dur=2.4))
    Ls.append(L(0.3, 0.34, 0.12, noise(600, 3000, 0.4, 0.1, 1), dur=2.1))
    patch('wall_fall', 2.75, -16.0, Ls, heavy=True, dirt=0.24, clean=0.3, room=0.3, decay=1.0, seed=211)

def make_wall_crack():
    Ls = [
        L(0.0, 1.0, 0.0, strike(0.58, 3.0, 4.6), modes('plate', 'stone', 158, 0.72, 26, 2.0)),
        L(0.0, 1.65, 0.0, noise(470, 4300, 0.012, 0.0006, 2, 0.055, 0.2)),
        L(0.0, 0.62, 0.05, noise(2400, 7000, 0.006, 0.0004, 2)),
        L(0.0, 0.6, 0.0, thump(108, 0.85, 0.06, 0.0028)),
        L(0.0, 0.38, 0.06, partials([(330, 1.0, .08), (540, .8, .06), (880, .55, .04), (1450, .35, .024)])),
        L(0.012, 0.6, -0.04, strike(0.58, 2.6, 2.6), crack_body('stone', 'plate', 168, 0.5, 24, 2.0, 3, 0.065, 0.72), dur=0.7),
        L(0.014, 0.72, 0.0, grit(270, 0.006, 0.9, 0.11, 0.5), laws={"dirt": 0.22}, dur=0.55),
        L(0.02, 0.46, 0.1, noise(1900, 6400, 0.018, 0.001, 2), dur=0.3),
        L(0.24, 0.42, 0.0, noise(250, 1400, 0.25, 0.045, 1), dur=0.85),
    ]
    for t, g, pan in ((0.15, 0.24, 0.22), (0.27, 0.2, -0.18), (0.4, 0.18, 0.1), (0.56, 0.14, -0.12)):
        Ls.append(L(t, g, pan, noise(800, 3200, 0.012, 0.0006, 2), dur=0.08))
        Ls.append(L(t, round(g * 0.55, 3), pan, thump(round(240 + 240 * g, 1), 0.6, 0.018, 0.0014), dur=0.08))
    patch('wall_crack', 1.0, -16.0, Ls, heavy=True, dirt=0.22, clean=0.32, room=0.28, decay=0.8, seed=223)

def make_ram_hit():
    Ls = [
        # the iron head meets the oak gate: huge wood thump
        L(0.0, 1.0, 0.0, strike(0.5, 3.2, 6.0), modes('plate', 'wood', 124, 0.96, 28, 1.65)),
        L(0.0, 1.0, 0.0, strike(0.5, 2.8, 4.0), modes('plate', 'wood', 236, 0.8, 24, 1.6)),
        L(0.0, 0.18, 0.0, thump(86, 0.82, 0.09, 0.0035)),
        L(0.0, 1.28, 0.0, noise(180, 1300, 0.055, 0.0015, 2, 0.11, 0.18)),
        L(0.0, 1.45, 0.0, noise(520, 3600, 0.018, 0.0007, 2)),
        # iron head and strap rattle: short iron modes, straps and buckle
        L(0.0, 0.5, 0.05, strike(0.82, 2.2, 0.8), modes('bar', 'steel', 232, 0.2, 14, 2.6)),
        L(0.004, 0.98, 0.06, partials([(268, 1.0, .14), (436, .84, .11), (690, .64, .08), (1080, .46, .055), (1720, .32, .036)])),
        L(0.016, 0.66, 0.08, grit(250, 0.007, 0.85, 0.17, 0.52), laws={"dirt": 0.22}, dur=1.1),
        L(0.02, 0.62, -0.06, noise(900, 4600, 0.045, 0.004, 2, gate_hz=29, gate=0.55), dur=0.55),
        # the gate groans and settles
        L(0.15, 0.56, -0.06, rub(0.72, 110, 66, slip=14, slip_depth=0.86, q=0.24, attack=0.07), dur=1.35),
        L(0.15, 0.36, -0.06, rub(0.72, 215, 125, slip=20, slip_depth=0.8, q=0.3, attack=0.05), dur=1.35),
        L(0.42, 0.3, 0.08, rub(0.5, 124, 76, slip=10, slip_depth=0.82, q=0.26, attack=0.06), dur=1.0),
        L(0.2, 0.3, 0.0, noise(210, 1100, 0.36, 0.05, 1), dur=1.4),
        L(0.55, 0.24, 0.0, grit(160, 0.009, 0.8, 0.16, 0.5), laws={"dirt": 0.18}, dur=0.85),
    ]
    patch('ram_hit', 1.95, -16.0, Ls, heavy=True, dirt=0.22, clean=0.3, room=0.26, decay=0.8, seed=227)

def make_ladder_set():
    Ls = [
        # the hit: long wooden rail claps stone
        L(0.0, 0.86, 0.0, strike(0.56, 2.8, 2.2), modes('bar', 'wood', 246, 0.46, 20, 2.1)),
        L(0.0, 0.72, 0.04, partials([(214, 1.0, .075), (368, .86, .058), (620, .62, .042), (990, .42, .028), (1560, .27, .017)])),
        L(0.0, 1.12, 0.0, noise(520, 3400, 0.012, 0.0006, 2, 0.04, 0.14)),
        L(0.0, 0.4, 0.0, thump(122, 0.7, 0.05, 0.0022)),
        L(0.0, 1.12, 0.0, noise(850, 4200, 0.018, 0.0012, 2)),
        L(0.0, 0.7, 0.08, grit(220, 0.0065, 0.85, 0.08, 0.55), laws={"dirt": 0.2}, dur=0.4),
        # the bounce, then a smaller second bounce
        L(0.17, 0.52, 0.05, strike(0.52, 2.0, 1.2), modes('bar', 'wood', 282, 0.38, 16, 2.3), dur=0.35),
        L(0.17, 0.46, 0.05, noise(620, 2800, 0.014, 0.0008, 2), dur=0.18),
        L(0.17, 0.22, 0.05, thump(146, 0.6, 0.04, 0.002)),
        L(0.29, 0.34, 0.02, strike(0.5, 1.6, 0.8), modes('bar', 'wood', 300, 0.34, 14, 2.4), dur=0.25),
        L(0.29, 0.36, 0.02, noise(680, 2800, 0.012, 0.0008, 2), dur=0.15),
        # the rails scrape down the stone and settle
        L(0.3, 0.42, -0.06, rub(0.52, 560, 250, slip=88, slip_depth=0.62, q=0.3, attack=0.035), dur=1.0),
        L(0.32, 0.36, -0.04, grit(150, 0.006, 0.85, 0.2, 0.5), laws={"dirt": 0.2}, dur=0.85),
        L(0.76, 0.24, 0.04, thump(112, 0.6, 0.05, 0.003), dur=0.3),
        L(0.76, 0.24, 0.04, noise(380, 1800, 0.03, 0.002, 2), dur=0.25),
    ]
    patch('ladder_set', 1.25, -18.0, Ls, heavy=True, dirt=0.2, clean=0.34, room=0.22, decay=0.7, seed=229)

def make_ladder_fall():
    Ls = [
        # it goes: a sharp rail crack/slip at once, then the ladder and its men hit the ground
        L(0.0, 0.9, 0.0, noise(430, 3100, 0.02, 0.0008, 2, 0.055, 0.16)),
        L(0.0, 0.56, 0.0, strike(0.52, 2.4, 2.0), modes('bar', 'wood', 228, 0.5, 20, 2.0)),
        L(0.0, 0.48, 0.0, rub(0.28, 460, 190, slip=42, slip_depth=0.82, q=0.3, attack=0.02), dur=0.35),
        L(0.0, 0.34, 0.0, thump(124, 0.7, 0.05, 0.0022)),
        # big first landing of the men+wood, then a second smaller landing and rail slaps
        L(0.12, 1.0, 0.0, strike(0.52, 2.6, 3.0), modes('plate', 'wood', 172, 0.78, 24, 1.75)),
        L(0.12, 0.42, 0.0, thump(96, 0.9, 0.068, 0.003)),
        L(0.12, 0.36, 0.0, strike(0.36, 2.2, 3.6), modes('membrane', 'flesh', 108, 0.55, 10, 1.4)),
        L(0.12, 1.1, 0.0, noise(260, 1900, 0.042, 0.0014, 2, 0.1, 0.18)),
        L(0.12, 0.72, 0.0, noise(760, 3600, 0.02, 0.0008, 2)),
        L(0.34, 0.82, 0.14, strike(0.5, 2.2, 2.4), modes('plate', 'wood', 194, 0.68, 20, 1.9)),
        L(0.34, 0.34, 0.14, thump(108, 0.8, 0.055, 0.0028)),
        L(0.34, 0.9, 0.14, noise(280, 2000, 0.033, 0.0012, 2, 0.07, 0.16)),
        L(0.52, 0.56, -0.12, strike(0.48, 1.8, 1.6), modes('bar', 'wood', 212, 0.5, 16, 2.2), dur=0.4),
        L(0.52, 0.5, -0.12, noise(520, 2400, 0.018, 0.0009, 2), dur=0.2),
        L(0.24, 0.58, 0.1, partials([(286, 1.0, .065), (486, .8, .048), (790, .56, .032), (1280, .38, .02)]), dur=0.3),
        L(0.42, 0.55, 0.2, partials([(318, 1.0, .06), (540, .8, .046), (860, .56, .03)]), dur=0.3),
        L(0.68, 0.46, -0.18, partials([(248, 1.0, .065), (422, .8, .047), (700, .52, .03)]), dur=0.3),
        L(0.14, 0.82, 0.0, grit(240, 0.007, 0.9, 0.2, 0.52), laws={"dirt": 0.22}, dur=1.1),
        L(0.16, 0.34, 0.04, noise(200, 1100, 0.35, 0.045, 1), dur=1.2),
    ]
    patch('ladder_fall', 1.5, -17.0, Ls, heavy=True, dirt=0.21, clean=0.32, room=0.24, decay=0.75, seed=233)

def make_tower_roll():
    S = 7.0
    Ls = []
    # steady earth/wheel bed: low rumble and mid grind
    Ls.append(L(0.0, 0.15, -0.2, noise(42, 190, 0.0, 0.25, 2)))
    Ls.append(L(0.0, 0.27, 0.25, noise(170, 760, 0.0, 0.25, 2)))
    Ls.append(L(0.0, 0.22, 0.0, noise(520, 2400, 0.0, 0.25, 1)))
    Ls.append(L(0.0, 0.12, 0.1, noise(1800, 5600, 0.0, 0.3, 1)))
    # wheel beats: one every ~0.41 s, sides alternating
    for k in range(17):
        t = 0.10 + k * 0.405
        pan = 0.24 if k % 2 else -0.24
        hz = 60 + 6 * ((k * 7) % 5) / 4.0
        Ls.append(L(t, 0.27, pan, thump(round(hz, 1), 0.5, 0.075, 0.004), dur=0.3))
        Ls.append(L(t, 0.48, pan, noise(90, 620, 0.065, 0.004, 2, 0.11, 0.14), dur=0.35))
    # heavy creaking frame: four groans through wooden bodies
    creaks = [(0.28, 0.42, 270, 165, 0.58, -0.15, 'plate', 150), (1.85, 0.5, 320, 185, 0.62, 0.18, 'bar', 190),
              (3.55, 0.46, 250, 150, 0.58, -0.2, 'plate', 142), (5.25, 0.5, 305, 176, 0.62, 0.14, 'bar', 198)]
    for t, dur, f0, f1, g, pan, shape, hz in creaks:
        exc = rub(dur, f0, f1, slip=11, slip_depth=0.86, q=0.26, attack=0.09)
        Ls.append(L(t, g, pan, exc, modes(shape, 'wood', hz, 0.9, 20, 1.45), dur=dur + 0.35))
    # rope strain: thinner, higher creaks
    for t, g, pan in ((1.05, 0.3, 0.3), (2.75, 0.32, -0.3), (4.4, 0.3, 0.26), (6.05, 0.32, -0.26)):
        Ls.append(L(t, g, pan, rub(0.34, 430, 300, slip=26, slip_depth=0.8, q=0.36, attack=0.06), dur=0.5))
        Ls.append(L(t, round(g * 0.8, 3), pan, noise(700, 2400, 0.16, 0.03, 2), dur=0.35))
    # a heavy joint knock now and then, and one right on the loop point
    for t, g, pan in ((0.02, 0.62, 0.05), (1.5, 0.5, -0.1), (3.12, 0.52, 0.12), (4.78, 0.48, -0.08), (6.92, 0.6, 0.04)):
        Ls.append(L(t, g, pan, strike(0.52, 2.2, 2.4), modes('bar', 'wood', 148, 0.5, 18, 2.0), dur=0.42))
        Ls.append(L(t, round(g * 0.8, 3), pan, noise(420, 2400, 0.016, 0.0008, 2), dur=0.2))
        Ls.append(L(t, round(g * 0.34, 3), pan, thump(108, 0.6, 0.048, 0.0025), dur=0.25))
    # grit under the wheels
    Ls.append(L(0.0, 0.24, 0.0, grit(170, 0.007, 0.9, 0.4, 0.48), laws={"dirt": 0.16}, dur=S - 0.1))
    p = {"name": "tower_roll", "seconds": S, "seed": 239, "lufs": -22.0, "set": "fight", "heavy": True,
         "loop": True, "loop_xfade": True, "dirt": 0.16, "dirt_clean": 0.38, "layers": Ls,
         "space": {"room": 0.24, "room_decay": 0.8, "width": 1.2}}
    write('tower_roll', p)

def make_tower_bridge():
    Ls = []
    # chain first: links pay out through a pulley and rattle
    Ls.append(L(0.0, 1.7, 0.0, noise(900, 4800, 0.014, 0.0005, 2)))
    Ls.append(L(0.0, 0.92, 0.04, strike(0.82, 2.2, 0.9), modes('bar', 'steel', 360, 0.2, 14, 2.4), dur=0.4))
    Ls.append(L(0.0, 0.86, 0.04, partials([(288, 1.0, .1), (476, .82, .08), (770, .58, .055), (1220, .42, .035), (1850, .28, .022)]), dur=0.4))
    Ls.append(L(0.0, 0.86, 0.0, grit(270, 0.006, 0.9, 0.11, 0.55), laws={"dirt": 0.22}, dur=0.45))
    for t, g, pan in ((0.055, 0.4, 0.06), (0.11, 0.34, -0.05), (0.17, 0.3, 0.04), (0.23, 0.26, -0.04)):
        Ls.append(L(t, g, pan, noise(1400, 5600, 0.008, 0.0004, 2), dur=0.06))
        Ls.append(L(t, round(g * 0.6, 3), pan, partials([(640 + 90 * (t * 100 % 3), .9, .04), (1080, .6, .03)]), dur=0.1))
    # air as the bridge swings down
    Ls.append(L(0.06, 0.34, 0.0, whoosh(0.31, 0.14, 100, 360, q=0.48), dur=0.55))
    # the slam on the wall: oak and stone, iron chains snapping taut
    ts = 0.36
    Ls.append(L(ts, 1.0, 0.0, strike(0.5, 3.0, 5.6), modes('plate', 'wood', 96, 1.05, 28, 1.65)))
    Ls.append(L(ts, 0.56, 0.0, strike(0.56, 2.8, 4.0), modes('plate', 'stone', 172, 0.8, 22, 1.9)))
    Ls.append(L(ts, 0.5, 0.0, thump(68, 0.9, 0.11, 0.0032)))
    Ls.append(L(ts, 1.25, 0.0, noise(190, 1500, 0.05, 0.0012, 2, 0.11, 0.18)))
    Ls.append(L(ts, 1.35, 0.0, noise(640, 4200, 0.018, 0.0007, 2)))
    Ls.append(L(ts + 0.006, 0.46, 0.05, strike(0.8, 2.0, 0.8), modes('bar', 'steel', 246, 0.2, 12, 2.5), dur=0.5))
    Ls.append(L(ts + 0.01, 0.86, 0.0, grit(250, 0.008, 0.95, 0.24, 0.5), laws={"dirt": 0.24}, dur=0.85))
    Ls.append(L(ts + 0.08, 0.36, 0.0, noise(210, 1200, 0.3, 0.04, 1), dur=0.95))
    patch('tower_bridge', 1.4, -16.0, Ls, heavy=True, dirt=0.22, clean=0.3, room=0.28, decay=0.85, seed=241)

if __name__ == '__main__':
    for fn in (make_wall_fall, make_wall_crack, make_ram_hit, make_ladder_set, make_ladder_fall,
               make_tower_roll, make_tower_bridge):
        fn()
    print('siege sounds written')
