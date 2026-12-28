#!/usr/bin/env python3
"""Generate the place beds: quiet floors plus schedules of single events (own distance, side, time)."""
import sys, os, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from place_lib import *

def gen_fire():
    rng = np.random.default_rng(349); S = 28.0; Ls = []
    # --- floor: low flutter, flame roar, quiet hiss
    Ls.append(L(noise(46, 180, order=1, attack=0.4), 0.0, wave_gain(rng, S, 140, 0.028, 0.75), -0.25, dist=3.0, send=0.7))
    Ls.append(L(noise(48, 200, order=1, attack=0.4), 0.0, wave_gain(rng, S, 120, 0.024, 0.8), 0.3, dist=4.0, send=0.8))
    Ls.append(L(noise(280, 900, order=1, attack=0.3), 0.0, wave_gain(rng, S, 90, 0.014, 0.9), 0.05, dist=4.0, send=0.9))
    for k, pan in enumerate((-0.6, -0.15, 0.35, 0.7)):
        Ls.append(L(noise(1500, 8200, order=1, attack=0.3), 0.0, wave_gain(rng, S, 60, 0.024, 0.75), pan, dist=6.0, send=1.0))
    # --- crackle bursts: each burst is a little knot of 2..7 short clicks in 1..5 kHz
    ts = jitter_times(rng, S - 0.5, 1.9, lo_gap=0.15, hi_gap=2.4)
    for t0 in ts:
        d = dist_spread(rng, 1.0, 26.0); pan = rng.uniform(-0.85, 0.85); nb = int(rng.integers(2, 8)); lvl = rng.uniform(0.50, 1.8) * (12.0 / (8.0 + d))
        tt = t0
        for b in range(nb):
            tt += rng.exponential(0.022) + 0.004
            if tt > S - 0.05: break
            lo = rng.uniform(950, 1650); hi = lo + rng.uniform(1400, 2600)
            g = lvl * rng.uniform(0.35, 1.0)
            Ls.append(L(noise(lo, hi, tau=rng.uniform(0.0007, 0.0024), order=1, attack=0.0002), tt, g, pan, dist=d, dur=0.03))
    # --- snaps: small sharp pops with a low-mid body
    for t0 in jitter_times(rng, S - 0.5, 1.15, lo_gap=0.12, hi_gap=2.4):
        d = dist_spread(rng, 1.0, 26.0); pan = rng.uniform(-0.8, 0.8); g = rng.uniform(0.2, 0.8) * (12.0 / (8.0 + d))
        hz = rng.uniform(150, 480)
        Ls.append(L(thump(hz, drop=rng.uniform(0.5, 1.3), tau=rng.uniform(0.012, 0.03), rise=0.0008), t0, g * 0.22, pan, dist=d, dur=0.25))
        Ls.append(L(noise(rng.uniform(1000, 1500), rng.uniform(2600, 4200), tau=rng.uniform(0.002, 0.006), order=1, attack=0.0002), t0, g * 0.55, pan, dist=d, dur=0.06))
    # --- low pops / small collapses of air
    for t0 in jitter_times(rng, S - 0.5, 0.42, lo_gap=0.25, hi_gap=3.5):
        d = dist_spread(rng, 2.0, 22.0); pan = rng.uniform(-0.7, 0.7); g = rng.uniform(0.2, 0.5) * (12.0 / (8.0 + d))
        Ls.append(L(thump(rng.uniform(58, 112), drop=rng.uniform(0.3, 0.9), tau=rng.uniform(0.05, 0.11), rise=0.004), t0, g * 0.6, pan, dist=d, dur=0.5))
    # --- flare hiss breaths
    for t0 in jitter_times(rng, S - 0.8, 0.42, lo_gap=0.4, hi_gap=4.0):
        d = dist_spread(rng, 1.5, 24.0); pan = rng.uniform(-0.8, 0.8); g = rng.uniform(0.035, 0.10) * (12.0 / (8.0 + d))
        Ls.append(L(noise(rng.uniform(1100, 2000), rng.uniform(5000, 8000), tau=rng.uniform(0.09, 0.24), order=1, attack=rng.uniform(0.015, 0.05)), t0, g, pan, dist=d, dur=0.9))
    # --- mid crackles (bigger burning bits): 350..1500 Hz
    for t0 in jitter_times(rng, S - 0.5, 0.6, lo_gap=0.15, hi_gap=3.0):
        d = dist_spread(rng, 1.5, 24.0); pan = rng.uniform(-0.8, 0.8); g = rng.uniform(0.03, 0.10) * (12.0 / (8.0 + d))
        lo = rng.uniform(500, 800); hi = rng.uniform(1400, 2200)
        Ls.append(L(noise(lo, hi, tau=rng.uniform(0.012, 0.04), order=1, attack=rng.uniform(0.0008, 0.004)), t0, g, pan, dist=d, dur=0.25))
    p = place_patch('fire', 'nature', Ls, seconds=S, seed=349, width=2.4, room=0.3, room_decay=1.0, dirt=0.06, lowpass=4000, heavy=True)
    write_patch('fire', p); print('fire layers', len(Ls))

def gen_rain():
    rng = np.random.default_rng(331); S = 28.0; Ls = []
    # --- floor: high hiss reaching 8 kHz, a low wash of rain on the ground
    for k, pan in enumerate((-0.7, -0.2, 0.3, 0.75)):
        Ls.append(L(noise(2800, 7500, order=1, attack=0.3), 0.0, wave_gain(rng, S, 70, 0.085, 0.5), pan, dist=8.0, send=1.2))
    Ls.append(L(noise(4500, 9200, order=1, attack=0.3), 0.0, wave_gain(rng, S, 70, 0.68, 0.5), -0.45, dist=10.0, send=1.3))
    Ls.append(L(noise(4500, 9200, order=1, attack=0.3), 0.0, wave_gain(rng, S, 70, 0.62, 0.5), 0.5, dist=11.0, send=1.3))
    Ls.append(L(noise(240, 850, order=1, attack=0.3), 0.0, wave_gain(rng, S, 80, 0.012, 0.5), 0.1, dist=6.0, send=1.0))
    Ls.append(L(noise(350, 1100, order=1, attack=0.3), 0.0, wave_gain(rng, S, 90, 0.008, 0.6), -0.15, dist=6.0, send=1.0))
    # --- single drops: wood/roof, stone, leaves, big near drops, drips
    # wood/roof drops: a soft knock with a wet smack, band 400..1000 Hz
    for t0 in jitter_times(rng, S - 0.4, 1.45, lo_gap=0.08, hi_gap=2.0):
        d = dist_spread(rng, 1.0, 26.0); pan = rng.uniform(-0.9, 0.9); lvl = rng.uniform(0.35, 1.0) * (12.0 / (8.0 + d))
        hz = rng.uniform(210, 390)
        Ls.append(L(thump(hz, drop=rng.uniform(0.2, 0.6), tau=rng.uniform(0.018, 0.038), rise=0.0012), t0, lvl * 0.16, pan, dist=d, dur=0.3))
        lo = rng.uniform(420, 680)
        Ls.append(L(noise(lo, lo * rng.uniform(1.15, 1.5), tau=rng.uniform(0.006, 0.016), order=1, attack=0.0005), t0, lvl * 1.05, pan, dist=d, dur=0.12))
    # stone drops: a bright tick in 2.5..5 kHz
    for t0 in jitter_times(rng, S - 0.4, 1.25, lo_gap=0.08, hi_gap=2.2):
        d = dist_spread(rng, 0.8, 24.0); pan = rng.uniform(-0.9, 0.9); lvl = rng.uniform(0.3, 1.0) * (12.0 / (8.0 + d))
        lo_ = rng.uniform(2100, 2900)
        Ls.append(L(noise(lo_, lo_ + rng.uniform(1100, 1900), tau=rng.uniform(0.003, 0.008), order=1, attack=0.0003), t0, lvl * 0.62, pan, dist=d, dur=0.08))
        Ls.append(L(thump(rng.uniform(900, 1400), drop=0.4, tau=rng.uniform(0.004, 0.008), rise=0.0004), t0, lvl * 0.05, pan, dist=d, dur=0.05))
    # leaf drops: a light high pat in 4..9 kHz
    for t0 in jitter_times(rng, S - 0.4, 1.35, lo_gap=0.08, hi_gap=2.0):
        d = dist_spread(rng, 1.2, 28.0); pan = rng.uniform(-0.9, 0.9); lvl = rng.uniform(0.25, 0.95) * (12.0 / (8.0 + d))
        lo_ = rng.uniform(3200, 4100)
        Ls.append(L(noise(lo_, min(lo_ + rng.uniform(1800, 2900), 9500), tau=rng.uniform(0.004, 0.009), order=1, attack=0.0005), t0, lvl * 1.25, pan, dist=d, dur=0.10))
        Ls.append(L(thump(rng.uniform(750, 1200), drop=0.3, tau=rng.uniform(0.005, 0.010), rise=0.0008), t0, lvl * 0.05, pan, dist=d, dur=0.06))
    # big near drops off the eaves
    for t0 in jitter_times(rng, S - 0.5, 0.30, lo_gap=0.5, hi_gap=5.0):
        d = rng.uniform(0.5, 4.0); pan = rng.uniform(-0.8, 0.8); lvl = rng.uniform(0.6, 1.1)
        Ls.append(L(thump(rng.uniform(160, 235), drop=rng.uniform(0.3, 0.6), tau=rng.uniform(0.035, 0.06), rise=0.0015), t0, lvl * 0.22, pan, dist=d, dur=0.4))
        Ls.append(L(noise(rng.uniform(340, 620), rng.uniform(800, 1300), tau=rng.uniform(0.008, 0.016), order=1, attack=0.0005), t0, lvl * 0.45, pan, dist=d, dur=0.16))
    # drips / plips: a pitched drip with a little tick
    for t0 in jitter_times(rng, S - 0.4, 0.55, lo_gap=0.2, hi_gap=4.0):
        d = dist_spread(rng, 1.0, 20.0); pan = rng.uniform(-0.9, 0.9); lvl = rng.uniform(0.25, 0.8) * (12.0 / (8.0 + d))
        Ls.append(L(thump(rng.uniform(620, 1050), drop=rng.uniform(0.5, 1.2), tau=rng.uniform(0.008, 0.016), rise=0.0006), t0, lvl * 0.10, pan, dist=d, dur=0.1))
        Ls.append(L(noise(rng.uniform(2400, 3200), rng.uniform(3600, 4600), tau=rng.uniform(0.0025, 0.005), order=1, attack=0.0003), t0, lvl * 0.32, pan, dist=d, dur=0.06))
    p = place_patch('rain', 'nature', Ls, seconds=S, seed=331, width=2.8, room=0.28, room_decay=1.0, dirt=0.05, lowpass=4000)
    write_patch('rain', p); print('rain layers', len(Ls))

def gen_rain_stub():
    pass

def gen_river():
    rng = np.random.default_rng(313); S = 28.0; Ls = []
    # --- floor: soft flow over stones, a little high trickle; kept quiet so each bubble shows
    for k, pan in enumerate((-0.65, -0.15, 0.3, 0.7)):
        Ls.append(L(noise(380, 1700, order=1, attack=0.3), 0.0, wave_gain(rng, S, 70, 0.0008, 0.6), pan, dist=6.0, send=1.1))
    for pan in (-0.4, 0.45):
        Ls.append(L(noise(2300, 4800, order=1, attack=0.3), 0.0, wave_gain(rng, S, 80, 0.022, 0.7), pan, dist=7.0, send=1.1))
    for pan in (-0.55, 0.6):
        Ls.append(L(noise(4500, 9000, order=1, attack=0.3), 0.0, wave_gain(rng, S, 80, 0.170, 0.7), pan, dist=8.0, send=1.2))
    Ls.append(L(noise(85, 290, order=1, attack=0.3), 0.0, wave_gain(rng, S, 60, 0.004, 0.5), 0.0, dist=5.0, send=1.0))
    # --- bubbles: singles and little gurgles. size r -> f = 3.283 / r (400..3000 Hz)
    def bubble_event(t0, r, dens, dec, dur, gbase, rise=0.35, spread=0.22):
        d = dist_spread(rng, 0.8, 24.0); pan = rng.uniform(-0.9, 0.9); lvl = rng.uniform(0.3, 1.0) * (12.0 / (8.0 + d)) * gbase
        Ls.append(L(bubbles(r, density=dens, decay=dec, rise=rise, spread=spread), t0, lvl, pan, dist=d, dur=dur))
    # big glugs (400..800 Hz)
    for t0 in jitter_times(rng, S - 0.6, 0.55, lo_gap=0.28, hi_gap=4.5):
        r = rng.uniform(0.0050, 0.0080); bubble_event(t0, r, rng.uniform(50, 90), rng.uniform(0.02, 0.04), 0.28, 0.49, rise=rng.uniform(0.1, 0.4))
    # mid bubbles (800..1600 Hz)
    for t0 in jitter_times(rng, S - 0.5, 1.35, lo_gap=0.1, hi_gap=2.6):
        r = rng.uniform(0.0027, 0.0043); bubble_event(t0, r, rng.uniform(55, 110), rng.uniform(0.010, 0.022), 0.18, 0.25, rise=rng.uniform(0.2, 0.6))
    # small bright bubbles (1600..3000 Hz)
    for t0 in jitter_times(rng, S - 0.5, 2.3, lo_gap=0.08, hi_gap=2.0):
        r = rng.uniform(0.00115, 0.00190); bubble_event(t0, r, rng.uniform(65, 130), rng.uniform(0.007, 0.015), 0.14, 0.80, rise=rng.uniform(0.3, 0.7))
    # tiny fizz bubbles (2.5..4.5 kHz)
    for t0 in jitter_times(rng, S - 0.5, 1.2, lo_gap=0.15, hi_gap=3.0):
        r = rng.uniform(0.00112, 0.00148); bubble_event(t0, r, rng.uniform(95, 150), rng.uniform(0.006, 0.012), 0.10, 0.56, rise=rng.uniform(0.3, 0.8))
    # babbling clusters: several bubbles at one spot
    for t0 in jitter_times(rng, S - 0.7, 0.65, lo_gap=0.3, hi_gap=4.0):
        r = rng.uniform(0.0015, 0.0026)
        d = dist_spread(rng, 1.0, 20.0); pan = rng.uniform(-0.8, 0.8); lvl = rng.uniform(0.35, 0.9) * (12.0 / (8.0 + d))
        Ls.append(L(bubbles(r, density=rng.uniform(85, 140), decay=rng.uniform(0.025, 0.05), rise=rng.uniform(0.3, 0.7), spread=rng.uniform(0.15, 0.35)), t0, lvl, pan, dist=d, dur=0.32))
    # a few surface plips
    for t0 in jitter_times(rng, S - 0.5, 0.55, lo_gap=0.25, hi_gap=4.5):
        d = dist_spread(rng, 1.2, 26.0); pan = rng.uniform(-0.9, 0.9); lvl = rng.uniform(0.25, 0.7) * (12.0 / (8.0 + d))
        Ls.append(L(noise(rng.uniform(1500, 2400), rng.uniform(3300, 4800), tau=rng.uniform(0.004, 0.01), order=1, attack=0.0005), t0, lvl * 0.55, pan, dist=d, dur=0.08))
        Ls.append(L(thump(rng.uniform(620, 1150), drop=rng.uniform(0.5, 1.1), tau=rng.uniform(0.008, 0.016), rise=0.0008), t0, lvl * 0.14, pan, dist=d, dur=0.12))
    p = place_patch('river', 'nature', Ls, seconds=S, seed=313, width=2.8, room=0.26, room_decay=1.0, dirt=0.04, lowpass=4000)
    write_patch('river', p); print('river layers', len(Ls))

def gen_wind_hill():
    rng = np.random.default_rng(317); S = 28.0; Ls = []
    # --- floor: a quiet hill wind; everything that carries it is a scheduled gust
    for pan in (-0.55, 0.45):
        Ls.append(L(noise(160, 900, order=1, attack=0.4), 0.0, wave_gain(rng, S, 80, 0.006, 0.7), pan, dist=8.0, send=1.2))
    for pan in (-0.3, 0.35):
        Ls.append(L(noise(1000, 3200, order=1, attack=0.35), 0.0, wave_gain(rng, S, 90, 0.008, 0.7), pan, dist=9.0, send=1.3))
    for pan in (-0.65, 0.1, 0.7):
        Ls.append(L(noise(2600, 5500, order=1, attack=0.3), 0.0, wave_gain(rng, S, 80, 0.19, 0.7), pan, dist=10.0, send=1.3))
    for pan in (-0.4, 0.5):
        Ls.append(L(noise(4600, 9200, order=1, attack=0.3), 0.0, wave_gain(rng, S, 80, 0.62, 0.65), pan, dist=11.0, send=1.3))
    # --- low body gusts (120..350 Hz)
    for t0 in jitter_times(rng, S - 1.4, 0.45, lo_gap=0.6, hi_gap=5.0):
        d = dist_spread(rng, 3.0, 36.0); pan = rng.uniform(-0.7, 0.7); lvl = rng.uniform(0.28, 0.58) * (12.0 / (8.0 + d))
        w = rng.uniform(0.3, 0.65)
        Ls.append(L(whoosh(center=w + rng.uniform(0.2, 0.5), width=w, f0=rng.uniform(95, 160), f1=rng.uniform(220, 420), q=rng.uniform(0.4, 0.65)), t0, lvl, pan, dist=d, dur=min(4.0, 5.5 * w + 0.4)))
    # --- low-mid gusts: broad whooshes in 300..1100 Hz
    for t0 in jitter_times(rng, S - 1.6, 0.85, lo_gap=0.4, hi_gap=4.0):
        d = dist_spread(rng, 1.5, 38.0); pan = rng.uniform(-0.9, 0.9); lvl = rng.uniform(0.13, 0.40) * (12.0 / (8.0 + d))
        w = rng.uniform(0.18, 0.42)
        Ls.append(L(whoosh(center=w + rng.uniform(0.08, 0.35), width=w, f0=rng.uniform(230, 430), f1=rng.uniform(600, 1050), q=rng.uniform(0.35, 0.6)), t0, lvl, pan, dist=d, dur=min(3.5, 6.0 * w + 0.4)))
    # --- main gusts: broad whooshes through the middle (0.7..2.4 kHz)
    for t0 in jitter_times(rng, S - 1.6, 1.15, lo_gap=0.35, hi_gap=3.5):
        d = dist_spread(rng, 1.5, 34.0); pan = rng.uniform(-0.9, 0.9); lvl = rng.uniform(0.22, 0.66) * (12.0 / (8.0 + d))
        w = rng.uniform(0.16, 0.38)
        Ls.append(L(whoosh(center=w + rng.uniform(0.08, 0.35), width=w, f0=rng.uniform(820, 1320), f1=rng.uniform(1750, 2850), q=rng.uniform(0.25, 0.5)), t0, lvl, pan, dist=d, dur=min(3.5, 6.0 * w + 0.4)))
    # --- whistling tones that move: a narrow resonance gliding up and back (1.5..3.4 kHz)
    for t0 in jitter_times(rng, S - 1.6, 0.95, lo_gap=0.45, hi_gap=4.0):
        d = dist_spread(rng, 2.0, 32.0); pan = rng.uniform(-0.85, 0.85); lvl = rng.uniform(0.10, 0.30) * (12.0 / (8.0 + d))
        w = rng.uniform(0.20, 0.44)
        f0 = rng.uniform(1700, 2450); f1 = rng.uniform(2800, 3600)
        Ls.append(L(whoosh(center=w + rng.uniform(0.15, 0.45), width=w, f0=f0, f1=f1, q=rng.uniform(0.07, 0.16)), t0, lvl, pan, dist=d, dur=min(3.5, 6.0 * w + 0.4)))
    # --- higher gust tongues and thin high whistles (2.5..4.5 kHz)
    for t0 in jitter_times(rng, S - 1.2, 1.1, lo_gap=0.35, hi_gap=3.5):
        d = dist_spread(rng, 1.5, 30.0); pan = rng.uniform(-0.85, 0.85); lvl = rng.uniform(0.20, 0.52) * (12.0 / (8.0 + d))
        w = rng.uniform(0.12, 0.28)
        f0 = rng.uniform(2550, 3250); f1 = rng.uniform(3500, 4300)
        Ls.append(L(whoosh(center=w + rng.uniform(0.08, 0.3), width=w, f0=f0, f1=f1, q=rng.uniform(0.1, 0.24)), t0, lvl, pan, dist=d, dur=min(2.6, 6.0 * w + 0.3)))
    # --- short puffing gusts that stand out of the long ones: low body puffs (120..350 Hz) and mid puffs (350..1.3 kHz)
    for t0 in jitter_times(rng, S - 0.5, 0.72, lo_gap=0.35, hi_gap=4.5):
        d = dist_spread(rng, 1.5, 22.0); pan = rng.uniform(-0.85, 0.85); lvl = rng.uniform(0.45, 0.9) * (12.0 / (8.0 + d))
        w = rng.uniform(0.05, 0.09)
        Ls.append(L(whoosh(center=w * 1.6, width=w, f0=rng.uniform(95, 140), f1=rng.uniform(260, 420), q=rng.uniform(0.3, 0.5)), t0, lvl, pan, dist=d, dur=6.0 * w + 0.15))
    for t0 in jitter_times(rng, S - 0.5, 0.9, lo_gap=0.3, hi_gap=4.0):
        d = dist_spread(rng, 1.5, 24.0); pan = rng.uniform(-0.85, 0.85); lvl = rng.uniform(0.38, 0.82) * (12.0 / (8.0 + d))
        w = rng.uniform(0.05, 0.09)
        Ls.append(L(whoosh(center=w * 1.6, width=w, f0=rng.uniform(380, 700), f1=rng.uniform(820, 1300), q=rng.uniform(0.25, 0.45)), t0, lvl, pan, dist=d, dur=6.0 * w + 0.15))
    p = place_patch('wind_hill', 'nature', Ls, seconds=S, seed=317, width=2.8, room=0.28, room_decay=1.0, dirt=0.05, lowpass=4000)
    write_patch('wind_hill', p); print('wind_hill layers', len(Ls))

def gen_storm():
    rng = np.random.default_rng(337); S = 30.0; Ls = []
    # --- floor: low wind, soft rain hiss up high, a low roll under everything (quiet)
    for pan in (-0.6, 0.5):
        Ls.append(L(noise(120, 520, order=2, attack=0.4), 0.0, wave_gain(rng, S, 90, 0.010, 0.7), pan, dist=10.0, send=1.3))
    for pan in (-0.35, 0.4):
        Ls.append(L(noise(430, 980, order=2, attack=0.35), 0.0, wave_gain(rng, S, 90, 0.009, 0.7), pan, dist=10.0, send=1.3))
    for pan in (-0.3, 0.35):
        Ls.append(L(noise(42, 170, order=2, attack=0.5), 0.0, wave_gain(rng, S, 80, 0.022, 0.7), pan, dist=12.0, send=1.3))
    for pan in (-0.5, 0.35):
        Ls.append(L(noise(2500, 6500, order=1, attack=0.3), 0.0, wave_gain(rng, S, 80, 0.007, 0.65), pan, dist=10.0, send=1.3))
    for pan in (-0.7, 0.65):
        Ls.append(L(noise(4600, 9200, order=1, attack=0.3), 0.0, wave_gain(rng, S, 80, 0.016, 0.65), pan, dist=12.0, send=1.4))
    # --- wind gusts from the hill (mid-low whooshes), kept soft beside the thunder
    for t0 in jitter_times(rng, S - 2.0, 0.62, lo_gap=0.5, hi_gap=5.0):
        d = dist_spread(rng, 2.0, 36.0); pan = rng.uniform(-0.85, 0.85); lvl = rng.uniform(0.16, 0.42) * (12.0 / (8.0 + d)) * 0.42
        w = rng.uniform(0.20, 0.45)
        Ls.append(L(whoosh(center=w + rng.uniform(0.1, 0.4), width=w, f0=rng.uniform(260, 430), f1=rng.uniform(600, 920), q=rng.uniform(0.35, 0.6)), t0, lvl, pan, dist=d, dur=min(3.5, 5.5 * w + 0.4)))
    for t0 in jitter_times(rng, S - 0.6, 0.55, lo_gap=0.4, hi_gap=4.5):
        d = dist_spread(rng, 2.0, 28.0); pan = rng.uniform(-0.85, 0.85); lvl = rng.uniform(0.22, 0.48) * (12.0 / (8.0 + d)) * 0.42
        w = rng.uniform(0.055, 0.095)
        Ls.append(L(whoosh(center=w * 1.6, width=w, f0=rng.uniform(300, 480), f1=rng.uniform(650, 980), q=rng.uniform(0.25, 0.45)), t0, lvl, pan, dist=d, dur=6.0 * w + 0.15))
    # --- rain drops on leaves and stone (light, far, high)
    for t0 in jitter_times(rng, S - 0.5, 0.9, lo_gap=0.1, hi_gap=2.2):
        d = dist_spread(rng, 2.0, 28.0); pan = rng.uniform(-0.9, 0.9); lvl = rng.uniform(0.10, 0.26) * (12.0 / (8.0 + d)) * 0.45
        lo_ = rng.uniform(2400, 3200)
        Ls.append(L(noise(lo_, min(lo_ + rng.uniform(1100, 1900), 9500), tau=rng.uniform(0.003, 0.008), order=1, attack=0.0003), t0, lvl, pan, dist=d, dur=0.08))
    for t0 in jitter_times(rng, S - 0.5, 0.8, lo_gap=0.1, hi_gap=2.4):
        d = dist_spread(rng, 2.0, 30.0); pan = rng.uniform(-0.9, 0.9); lvl = rng.uniform(0.09, 0.22) * (12.0 / (8.0 + d)) * 0.45
        lo_ = rng.uniform(3200, 4100)
        Ls.append(L(noise(lo_, min(lo_ + rng.uniform(1400, 2400), 9500), tau=rng.uniform(0.004, 0.009), order=1, attack=0.0004), t0, lvl, pan, dist=d, dur=0.09))
    # --- thunder: rolling low/mid cells, irregular; order-2 bands keep the energy low so the roll is heard, not hiss
    cells = jitter_times(rng, S - 2.2, 0.52, lo_gap=0.9, hi_gap=5.5)
    for k, t0 in enumerate(cells):
        d = dist_spread(rng, 8.0, 55.0); pan = rng.uniform(-0.75, 0.75)
        g = rng.uniform(0.5, 1.0) * (20.0 / (10.0 + d * 0.35))
        tr = rng.uniform(0.55, 1.25)
        Ls.append(L(noise(rng.uniform(34, 66), rng.uniform(140, 210), tau=tr, order=2, attack=rng.uniform(0.04, 0.12)), t0, g * 0.80, pan, dist=d, dur=min(4.0, tr * 3.5 + 0.3)))
        Ls.append(L(noise(rng.uniform(55, 92), rng.uniform(165, 270), tau=tr * rng.uniform(0.5, 0.9), order=2, attack=rng.uniform(0.02, 0.08)), t0 + rng.uniform(0.02, 0.18), g * 0.62, pan + rng.uniform(-0.2, 0.2), dist=d * rng.uniform(0.8, 1.2), dur=min(3.0, tr * 3.0 + 0.3)))
        tb = rng.uniform(0.25, 0.52)
        Ls.append(L(noise(rng.uniform(230, 300), rng.uniform(620, 880), tau=tb, order=2, attack=rng.uniform(0.01, 0.04)), t0 + rng.uniform(0.0, 0.06), g * 1.20, pan, dist=d * 0.9, dur=min(3.0, tb * 4.0 + 0.3)))
        Ls.append(L(noise(rng.uniform(170, 240), rng.uniform(470, 680), tau=tb * rng.uniform(0.6, 1.0), order=2, attack=rng.uniform(0.012, 0.05)), t0 + rng.uniform(0.03, 0.2), g * 0.58, pan + rng.uniform(-0.15, 0.15), dist=d, dur=min(3.0, tb * 4.0 + 0.3)))
        tc = rng.uniform(0.05, 0.14)
        Ls.append(L(noise(rng.uniform(480, 700), rng.uniform(1200, 1700), tau=tc, tau2=tc * 2.0, mix2=0.3, order=2, attack=rng.uniform(0.003, 0.012)), t0 + rng.uniform(0.0, 0.05), g * rng.uniform(0.07, 0.14), pan + rng.uniform(-0.15, 0.15), dist=d * 0.55, dur=min(2.0, tc * 5.0 + 0.2)))
    # --- one sharp near thunderclap: a bright crack on the skin, then its roll
    tc = 13.4 + rng.uniform(-0.3, 0.5)
    Ls.append(L(noise(850, 4600, tau=0.045, tau2=0.20, mix2=0.4, order=1, attack=0.0012), tc, 0.40, -0.22, dist=2.5, send=0.9, dur=1.1))
    Ls.append(L(noise(250, 1100, tau=0.32, tau2=0.7, mix2=0.3, order=2, attack=0.004), tc + 0.004, 0.55, -0.18, dist=5.0, send=1.0, dur=2.4))
    Ls.append(L(noise(55, 190, tau=0.4, order=2, attack=0.006), tc, 0.40, -0.1, dist=6.0, send=1.0, dur=1.8))
    Ls.append(L(thump(60, drop=0.7, tau=0.35, rise=0.004), tc, 0.22, -0.1, dist=6.0, send=1.0, dur=1.6))
    p = place_patch('storm', 'nature', Ls, seconds=S, seed=337, width=2.8, room=0.34, room_decay=1.2, dirt=0.06, lowpass=4000, heavy=True)
    write_patch('storm', p); print('storm layers', len(Ls))

def gen_forest_day():
    rng = np.random.default_rng(307); S = 28.0; Ls = []
    # --- floor: leaves breathing, a little high air; quiet so birds and rustles stand out
    for pan in (-0.6, 0.55):
        Ls.append(L(noise(220, 1300, order=1, attack=0.4), 0.0, wave_gain(rng, S, 80, 0.030, 0.7), pan, dist=8.0, send=1.2))
    for pan in (-0.35, 0.4):
        Ls.append(L(noise(1800, 5200, order=1, attack=0.3), 0.0, wave_gain(rng, S, 80, 0.016, 0.7), pan, dist=9.0, send=1.3))
    for pan in (-0.65, 0.1, 0.7):
        Ls.append(L(noise(2900, 6500, order=1, attack=0.3), 0.0, wave_gain(rng, S, 80, 0.022, 0.65), pan, dist=10.0, send=1.3))
    for pan in (-0.5, 0.5):
        Ls.append(L(noise(4600, 9200, order=1, attack=0.3), 0.0, wave_gain(rng, S, 80, 0.24, 0.65), pan, dist=11.0, send=1.3))
    # --- leaf rustles: short soft high breaths in the canopy
    for t0 in jitter_times(rng, S - 0.9, 1.0, lo_gap=0.25, hi_gap=3.5):
        d = dist_spread(rng, 2.0, 32.0); pan = rng.uniform(-0.9, 0.9); lvl = rng.uniform(0.08, 0.24) * (12.0 / (8.0 + d))
        Ls.append(L(noise(rng.uniform(2400, 3300), rng.uniform(4200, 6000), tau=rng.uniform(0.05, 0.13), order=1, attack=rng.uniform(0.012, 0.03)), t0, lvl * 2.6, pan, dist=d, dur=0.7))
    # --- birds: a few sweet whistled phrases, far off and small (2-4 notes each)
    # four singers at four trees (fixed sides/distances), each sings 2-3 times
    singers = [(-0.55, 16.0, 1250.0, 1850.0), (0.4, 20.0, 1650.0, 2350.0), (-0.15, 27.0, 1000.0, 1550.0), (0.68, 14.0, 2050.0, 2800.0)]
    for si, (pan_s, d_s, flo, fhi) in enumerate(singers):
        for phrase in jitter_times(rng, S - 1.5, 0.24 + 0.03 * si, lo_gap=2.2, hi_gap=8.0):
            nn = int(rng.integers(2, 5)); tn = phrase
            base_g = rng.uniform(0.42, 0.75) * (12.0 / (8.0 + d_s))
            for n in range(nn):
                ln = rng.uniform(0.06, 0.15)
                f0 = rng.uniform(flo, fhi); f1 = clampf(f0 * rng.uniform(0.82, 1.22), 1600, 4400)
                fm = (f0 + f1) * 0.5 + rng.uniform(-200, 200)
                gcurve = [[0.0, 0.0], [0.012, 1.0], [max(0.02, ln * 0.65), 0.85], [max(0.03, ln), 0.0]]
                exc_ = thump([[0.0, f0], [ln * 0.5, fm], [ln, f1]], drop=0.0, tau=8.0, rise=0.004, vary_pitch=0.0)
                ng = base_g * rng.uniform(0.75, 1.0)
                Ls.append(L(exc_, tn, [[t, v * ng] for t, v in gcurve], pan_s + rng.uniform(-0.08, 0.08), dist=d_s + rng.uniform(-2, 3), dur=ln + 0.02))
                tn += ln + rng.uniform(0.035, 0.11)
                if tn > S - 0.5: break
    # --- a branch giving way at about 11.6 s: a creak, a crack, then a light fall through leaves
    tb = 11.55
    Ls.append(L(rub(0.55, 420.0, 760.0, slip=16.0, slip_depth=0.85, q=0.25, attack=0.05), tb, 0.16, 0.30, dist=13.0, send=2.2, dur=0.8))
    Ls.append(L(partials([(310, 1.0, .07), (540, .7, .05), (880, .5, .04)], attack=.002, detune=.04, random_phase=True), tb + 0.42, 0.32, 0.32, dist=12.0, send=2.0, dur=0.3))
    Ls.append(L(noise(900, 3200, tau=0.025, tau2=0.08, mix2=0.3, order=1, attack=0.001), tb + 0.42, 0.30, 0.34, dist=11.0, send=2.0, dur=0.3))
    for k in range(4):
        tt = tb + 0.62 + k * rng.uniform(0.07, 0.16) + rng.uniform(0, 0.03)
        Ls.append(L(noise(rng.uniform(2200, 3000), rng.uniform(4500, 6000), tau=rng.uniform(0.05, 0.1), order=1, attack=0.012), tt, 0.25 * (0.75 ** k), 0.22 + 0.05 * k, dist=13.0 + k, send=2.2, dur=0.5))
    # --- low leaf swishes and soft breeze in the trunks (fills the lower bands with events)
    for t0 in jitter_times(rng, S - 0.9, 0.85, lo_gap=0.3, hi_gap=3.6):
        d = dist_spread(rng, 2.5, 28.0); pan = rng.uniform(-0.85, 0.85); lvl = rng.uniform(0.12, 0.3) * (12.0 / (8.0 + d))
        lo_ = rng.uniform(350, 560)
        Ls.append(L(noise(lo_, lo_ * rng.uniform(1.6, 2.3), tau=rng.uniform(0.07, 0.16), order=1, attack=rng.uniform(0.02, 0.05)), t0, lvl * 1.3, pan, dist=d, dur=0.7))
    for t0 in jitter_times(rng, S - 1.6, 0.42, lo_gap=0.7, hi_gap=5.0):
        d = dist_spread(rng, 3.0, 34.0); pan = rng.uniform(-0.8, 0.8); lvl = rng.uniform(0.16, 0.36) * (12.0 / (8.0 + d))
        w = rng.uniform(0.25, 0.5)
        Ls.append(L(whoosh(center=w + rng.uniform(0.1, 0.4), width=w, f0=rng.uniform(130, 240), f1=rng.uniform(340, 620), q=rng.uniform(0.35, 0.6)), t0, lvl, pan, dist=d, dur=min(3.2, 5.5 * w + 0.4)))
    p = place_patch('forest_day', 'nature', Ls, seconds=S, seed=307, width=2.6, room=0.26, room_decay=1.1, dirt=0.04, lowpass=4000)
    write_patch('forest_day', p); print('forest_day layers', len(Ls))

def gen_forest_night():
    rng = np.random.default_rng(311); S = 28.0; Ls = []
    # --- floor: night air, a little high hiss
    for pan in (-0.55, 0.5):
        Ls.append(L(noise(170, 950, order=1, attack=0.4), 0.0, wave_gain(rng, S, 80, 0.011, 0.7), pan, dist=8.0, send=1.2))
    for pan in (-0.3, 0.35):
        Ls.append(L(noise(900, 2400, order=1, attack=0.35), 0.0, wave_gain(rng, S, 80, 0.022, 0.7), pan, dist=8.0, send=1.2))
    for pan in (-0.65, 0.1, 0.7):
        Ls.append(L(noise(2700, 5600, order=1, attack=0.3), 0.0, wave_gain(rng, S, 80, 0.055, 0.65), pan, dist=9.0, send=1.3))
    for pan in (-0.5, 0.5):
        Ls.append(L(noise(4600, 9200, order=1, attack=0.3), 0.0, wave_gain(rng, S, 80, 0.40, 0.65), pan, dist=10.0, send=1.3))
    # --- crickets: six spots; each bursts of 3-5 quick chirps every so often
    spots = [(-0.62, 7.0, 3500.0), (-0.25, 13.0, 3900.0), (0.1, 9.0, 3250.0), (0.42, 16.0, 4150.0), (0.7, 11.0, 3700.0), (-0.45, 20.0, 4400.0)]
    for si, (pan_s, d_s, hz_s) in enumerate(spots):
        for bt in jitter_times(rng, S - 0.8, 0.34, lo_gap=0.7, hi_gap=5.0):
            nch = int(rng.integers(3, 6)); gc = rng.uniform(0.21, 0.44) * (12.0 / (8.0 + d_s)); tt = bt
            for c in range(nch):
                if tt >= S - 0.1: break
                f = hz_s * rng.uniform(0.94, 1.06)
                Ls.append(L(thump([[0.0, f * 0.96], [0.016, f]], drop=0.0, tau=0.014, rise=0.0025, vary_pitch=0.0), tt, gc * rng.uniform(0.7, 1.0), pan_s, dist=d_s, send=0.5 + d_s / 12.0, dur=0.045))
                tt += rng.uniform(0.030, 0.042)
    # --- leaf puffs for separate high events
    for t0 in jitter_times(rng, S - 0.9, 0.62, lo_gap=0.4, hi_gap=4.5):
        d = dist_spread(rng, 2.0, 26.0); pan = rng.uniform(-0.85, 0.85); lvl = rng.uniform(0.07, 0.2) * (12.0 / (8.0 + d))
        Ls.append(L(noise(rng.uniform(2600, 3400), rng.uniform(4300, 5800), tau=rng.uniform(0.05, 0.11), order=1, attack=rng.uniform(0.015, 0.035)), t0, lvl * 2.2, pan, dist=d, dur=0.6))
    # --- owl: two calls, two or three soft hoots each (sine hoot with a small falling tail)
    for ct, pan_o, d_o, hz_o in ((4.1, -0.42, 19.0, 372.0), (17.7, 0.36, 24.0, 344.0)):
        t0 = ct
        for n, (ln, fl) in enumerate(((0.34, 1.0), (0.14, 0.92), (0.42, 0.86))):
            if n == 1 and rng.random() < 0.4:
                t0 += 0.08; continue
            g = 1.0 * (12.0 / (8.0 + d_o)) * (0.85 if n != 1 else 0.6)
            hz_curve = [[0.0, hz_o * fl * 0.96], [ln * 0.3, hz_o * fl], [ln, hz_o * fl * 0.90]]
            exc_ = thump(hz_curve, drop=0.0, tau=8.0, rise=0.012, vary_pitch=0.0)
            gcurve = [[0.0, 0.0], [0.06, g], [ln * 0.65, g * 0.85], [ln, 0.0]]
            Ls.append(L(exc_, t0, gcurve, pan_o, dist=d_o, send=0.5 + d_o / 10.0, dur=ln + 0.03))
            t0 += ln + (0.16 if n == 0 else 0.11)
    # --- a wolf far off (one long howl: swells in, glides up, holds, falls)
    tw = 21.4; dw = 38.0; ln = 2.5
    hz_w = [[0.0, 349.23], [0.5, 360.0], [0.95, 415.0], [1.25, 440.0], [1.7, 446.0], [2.0, 438.0], [2.3, 392.0], [ln, 370.0]]
    gw = [[0.0, 0.0], [0.25, 0.12], [0.55, 0.6], [0.85, 1.0], [1.5, 0.95], [1.9, 0.72], [2.2, 0.4], [2.42, 0.12], [ln, 0.0]]
    Ls.append(L(thump(hz_w, drop=0.0, tau=8.0, rise=0.01, am_hz=3.6, am_depth=0.12, vary_pitch=0.0), tw, [[t, v * 0.95 * (12.0 / (8.0 + dw))] for t, v in gw], -0.55, dist=dw, send=4.2, dur=ln + 0.03))
    Ls.append(L(thump([[t, f * 1.07] for t, f in hz_w], drop=0.0, tau=8.0, rise=0.01, am_hz=4.1, am_depth=0.1, vary_pitch=0.0), tw + 0.05, [[t, v * 0.34 * (12.0 / (8.0 + dw))] for t, v in gw], -0.5, dist=dw + 2, send=4.4, dur=ln + 0.03))
    p = place_patch('forest_night', 'nature', Ls, seconds=S, seed=311, width=2.6, room=0.3, room_decay=1.1, dirt=0.04, lowpass=4000)
    write_patch('forest_night', p); print('forest_night layers', len(Ls))

def gen_swamp():
    rng = np.random.default_rng(347); S = 28.0; Ls = []
    # --- floor: humid low air, mid marsh air, high insect/reed hiss
    for pan in (-0.55, 0.5):
        Ls.append(L(noise(85, 420, order=1, attack=0.4), 0.0, wave_gain(rng, S, 80, 0.026, 0.7), pan, dist=8.0, send=1.2))
    for pan in (-0.3, 0.35):
        Ls.append(L(noise(350, 1400, order=1, attack=0.35), 0.0, wave_gain(rng, S, 80, 0.008, 0.7), pan, dist=8.0, send=1.2))
    for pan in (-0.65, 0.1, 0.7):
        Ls.append(L(noise(2500, 5500, order=1, attack=0.3), 0.0, wave_gain(rng, S, 80, 0.075, 0.65), pan, dist=9.0, send=1.3))
    for pan in (-0.5, 0.5):
        Ls.append(L(noise(4600, 9200, order=1, attack=0.3), 0.0, wave_gain(rng, S, 80, 0.34, 0.65), pan, dist=10.0, send=1.3))
    # --- frogs: low croaks (140..300 Hz) and higher ones (380..700 Hz), each pulsed 6..10 times a second
    for t0 in jitter_times(rng, S - 0.7, 0.70, lo_gap=0.3, hi_gap=4.0):
        d = dist_spread(rng, 1.5, 26.0); pan = rng.uniform(-0.85, 0.85); lvl = rng.uniform(0.18, 0.42) * (12.0 / (8.0 + d))
        hz = rng.uniform(140, 300); am = rng.uniform(6.0, 10.0); tau = rng.uniform(0.14, 0.28)
        Ls.append(L(thump(hz, drop=rng.uniform(0.05, 0.25), tau=tau, rise=0.01, am_hz=am, am_depth=0.9), t0, lvl, pan, dist=d, dur=tau * 2.4 + 0.05))
        Ls.append(L(noise(hz * 1.2, hz * 3.0, tau=tau * 0.7, order=1, attack=0.015, gate_hz=am, gate=0.9), t0, lvl * 0.28, pan, dist=d, dur=tau * 2.4 + 0.05))
    for t0 in jitter_times(rng, S - 0.6, 0.85, lo_gap=0.25, hi_gap=3.8):
        d = dist_spread(rng, 1.5, 24.0); pan = rng.uniform(-0.85, 0.85); lvl = rng.uniform(0.10, 0.24) * (12.0 / (8.0 + d))
        hz = rng.uniform(380, 720); am = rng.uniform(7.0, 11.0); tau = rng.uniform(0.08, 0.18)
        Ls.append(L(thump(hz, drop=rng.uniform(0.05, 0.2), tau=tau, rise=0.006, am_hz=am, am_depth=0.9), t0, lvl, pan, dist=d, dur=tau * 2.4 + 0.05))
        Ls.append(L(noise(hz * 1.2, hz * 2.6, tau=tau * 0.7, order=1, attack=0.01, gate_hz=am, gate=0.9), t0, lvl * 0.24, pan, dist=d, dur=tau * 2.4 + 0.05))
    # --- marsh bubbles
    for t0 in jitter_times(rng, S - 0.5, 1.85, lo_gap=0.15, hi_gap=2.8):
        d = dist_spread(rng, 1.0, 24.0); pan = rng.uniform(-0.9, 0.9); lvl = rng.uniform(0.35, 0.8) * (12.0 / (8.0 + d))
        r = rng.uniform(0.0015, 0.0034)
        Ls.append(L(bubbles(r, density=rng.uniform(55, 95), decay=rng.uniform(0.014, 0.028), rise=rng.uniform(0.25, 0.6), spread=rng.uniform(0.15, 0.3)), t0, lvl, pan, dist=d, dur=0.22))
    # --- flies: small buzzing passes in 2.5..4.2 kHz
    for t0 in jitter_times(rng, S - 1.0, 0.9, lo_gap=0.3, hi_gap=3.6):
        d = dist_spread(rng, 1.5, 16.0); pan = rng.uniform(-0.9, 0.9); lvl = rng.uniform(0.25, 0.55) * (12.0 / (8.0 + d))
        w = rng.uniform(0.12, 0.24)
        Ls.append(L(whoosh(center=w * 1.7, width=w, f0=rng.uniform(2400, 2900), f1=rng.uniform(3400, 4100), q=rng.uniform(0.15, 0.3), am_hz=rng.uniform(36, 58), am_depth=0.5), t0, lvl, pan, dist=d, dur=6.0 * w + 0.25))
    p = place_patch('swamp', 'nature', Ls, seconds=S, seed=347, width=2.6, room=0.24, room_decay=1.0, dirt=0.05, lowpass=4000)
    write_patch('swamp', p); print('swamp layers', len(Ls))

def gen_city_day():
    rng = np.random.default_rng(211); S = 28.0; Ls = []
    # --- floor: street air, low murmur, high air
    for pan in (-0.55, 0.5):
        Ls.append(L(noise(170, 800, order=1, attack=0.4), 0.0, wave_gain(rng, S, 80, 0.010, 0.7), pan, dist=8.0, send=1.2))
    for pan in (-0.3, 0.35):
        Ls.append(L(noise(700, 2200, order=1, attack=0.35), 0.0, wave_gain(rng, S, 80, 0.007, 0.7), pan, dist=8.0, send=1.2))
    for pan in (-0.65, 0.1, 0.7):
        Ls.append(L(noise(2500, 5500, order=1, attack=0.3), 0.0, wave_gain(rng, S, 80, 0.042, 0.65), pan, dist=9.0, send=1.3))
    for pan in (-0.5, 0.5):
        Ls.append(L(noise(4600, 9200, order=1, attack=0.3), 0.0, wave_gain(rng, S, 80, 0.22, 0.65), pan, dist=10.0, send=1.3))
    # --- the smith's hammer: uneven bursts of anvil strikes
    for bt in jitter_times(rng, S - 2.0, 0.20, lo_gap=1.6, hi_gap=6.0):
        d = dist_spread(rng, 5.0, 20.0); pan = rng.uniform(0.15, 0.55); tt = bt
        nst = int(rng.integers(4, 8)); base = rng.uniform(0.20, 0.40) * (12.0 / (8.0 + d))
        for k in range(nst):
            if tt > S - 0.6: break
            f0 = rng.uniform(560, 720)
            ps = [(f0, 1.0, .15), (f0 * 1.58, .62, .10), (f0 * 2.42, .48, .07), (f0 * 3.65, .30, .045)]
            g = base * rng.uniform(0.7, 1.0) * (0.85 + 0.15 * (1 if k % 2 else 0))
            Ls.append(L(partials(ps, attack=.001, detune=.015, random_phase=True), tt, g, pan, dist=d, dur=0.6))
            Ls.append(L(noise(f0 * 2.2, f0 * 5.5, tau=0.012, order=1, attack=0.0004), tt, g * 0.42, pan, dist=d, dur=0.08))
            tt += rng.uniform(0.21, 0.34)
    # --- voices: short sung/talked phrases, far and near
    for t0 in jitter_times(rng, S - 1.2, 0.58, lo_gap=0.4, hi_gap=3.8):
        d = dist_spread(rng, 5.0, 26.0); pan = rng.uniform(-0.85, 0.85); lvl = rng.uniform(0.15, 0.32) * (12.0 / (8.0 + d))
        dur_ = rng.uniform(0.45, 0.9); p0 = rng.uniform(135, 230); p1 = p0 * rng.uniform(0.85, 1.4)
        pr = [[0.0, 0.0], [0.06, 0.5], [dur_ * 0.5, 0.66], [dur_ * 0.85, 0.5], [dur_, 0.0]]
        pit = [[0.0, p0], [dur_ * 0.4, (p0 + p1) * 0.5], [dur_ * 0.8, p1], [dur_, p0 * 0.92]]
        th = throat(pr, pit, growl=rng.uniform(0.15, 0.35))
        tb = tube(length=rng.uniform(0.15, 0.2), open=rng.uniform(0.4, 0.62), throat_=rng.uniform(0.4, 0.6), at=0.5, narrow=rng.uniform(0.2, 0.35), wah=0.0)
        Ls.append(L(th, t0, lvl, pan, dist=d, body=tb, dur=dur_ + 0.15))
    # --- horses: a few passers-by, each a run of hooves scrolling across the street
    for gt in jitter_times(rng, S - 2.0, 0.36, lo_gap=0.9, hi_gap=5.0):
        d = dist_spread(rng, 5.0, 16.0); dirn = rng.choice([-1.0, 1.0]); pan0 = -0.65 * dirn
        nh = int(rng.integers(5, 10)); tt = gt
        for k in range(nh):
            if tt > S - 0.5: break
            pan = pan0 + dirn * 1.25 * (k / max(1, nh - 1)) + rng.uniform(-0.05, 0.05)
            lvl = rng.uniform(0.14, 0.28) * (12.0 / (8.0 + d))
            hz = rng.uniform(185, 270)
            Ls.append(L(thump(hz, drop=rng.uniform(0.4, 0.8), tau=rng.uniform(0.026, 0.042), rise=0.0015), tt, lvl * 0.72, pan, dist=d, dur=0.3))
            Ls.append(L(noise(hz * 2.8, hz * 6.0, tau=rng.uniform(0.006, 0.013), order=1, attack=0.0005), tt, lvl * 0.62, pan, dist=d, dur=0.08))
            tt += rng.uniform(0.125, 0.165)
    # --- carts: low wooden rumble with a creaking wheel
    for ct in jitter_times(rng, S - 2.5, 0.145, lo_gap=2.6, hi_gap=7.5):
        d = dist_spread(rng, 8.0, 20.0); pan0 = rng.uniform(-0.7, 0.4)
        w = rng.uniform(0.28, 0.45)
        Ls.append(L(whoosh(center=w + 0.25, width=w, f0=rng.uniform(240, 330), f1=rng.uniform(520, 760), q=rng.uniform(0.4, 0.6)), ct, 0.16 * (12.0 / (8.0 + d)), pan0, dist=d, dur=min(3.4, 5.8 * w + 0.5)))
        Ls.append(L(noise(55, 230, tau=w * 1.3, order=1, attack=0.12), ct + 0.1, 0.11 * (12.0 / (8.0 + d)), pan0 + 0.15, dist=d, send=0, dur=min(3.2, 5.8 * w + 0.5)))
        for k in range(4):
            tq = ct + rng.uniform(0.15, 0.85)
            fq = rng.uniform(420, 680)
            gq = 0.06 * (12.0 / (8.0 + d)) * rng.uniform(0.7, 1.0)
            Ls.append(L(rub(rng.uniform(0.18, 0.34), fq, fq * rng.uniform(1.25, 1.7), slip=rng.uniform(22, 38), slip_depth=0.8, q=0.22, attack=0.03), tq, gq * 2.2, pan0 + 0.2, dist=d, dur=0.6))
    # --- a church bell far over the roofs (two tolls: D4)
    for bt, panb, db in ((7.8, 0.38, 30.0), (19.7, 0.3, 32.0)):
        ps = [(293.66, 1.0, 1.7), (587.33, .58, 1.25), (881.0, .38, .85), (1174.7, .28, .62), (1468.3, .2, .48), (1760.0, .12, .38)]
        Ls.append(L(partials(ps, attack=.004, detune=.008, random_phase=True), bt, 0.95 * (12.0 / (8.0 + db)), panb, dist=db, send=2.6, dur=4.2))
    p = place_patch('city_day', 'city', Ls, seconds=S, seed=211, width=2.6, room=0.3, room_decay=1.0, dirt=0.06, lowpass=4000)
    write_patch('city_day', p); print('city_day layers', len(Ls))

def gen_city_night():
    rng = np.random.default_rng(223); S = 28.0; Ls = []
    # --- floor: low night wind, soft mid air, a little high air
    for pan in (-0.55, 0.5):
        Ls.append(L(noise(65, 430, order=1, attack=0.4), 0.0, wave_gain(rng, S, 90, 0.030, 0.7), pan, dist=8.0, send=1.3))
    for pan in (-0.3, 0.35):
        Ls.append(L(noise(340, 1200, order=1, attack=0.35), 0.0, wave_gain(rng, S, 80, 0.008, 0.7), pan, dist=8.0, send=1.3))
    for pan in (-0.65, 0.1, 0.7):
        Ls.append(L(noise(2500, 5500, order=1, attack=0.3), 0.0, wave_gain(rng, S, 80, 0.035, 0.65), pan, dist=9.0, send=1.3))
    for pan in (-0.5, 0.5):
        Ls.append(L(noise(4600, 9200, order=1, attack=0.3), 0.0, wave_gain(rng, S, 80, 0.20, 0.65), pan, dist=10.0, send=1.3))
    # --- low wind gusts around the walls (slow, low)
    for t0 in jitter_times(rng, S - 2.0, 0.44, lo_gap=0.7, hi_gap=5.5):
        d = dist_spread(rng, 3.0, 32.0); pan = rng.uniform(-0.85, 0.85); lvl = rng.uniform(0.20, 0.44) * (12.0 / (8.0 + d))
        w = rng.uniform(0.3, 0.62)
        Ls.append(L(whoosh(center=w + rng.uniform(0.12, 0.4), width=w, f0=rng.uniform(70, 130), f1=rng.uniform(230, 400), q=rng.uniform(0.4, 0.62)), t0, lvl, pan, dist=d, dur=min(4.0, 5.6 * w + 0.4)))
    # short low puffs so the wind reads as separate night sounds
    for t0 in jitter_times(rng, S - 0.8, 0.48, lo_gap=0.5, hi_gap=5.0):
        d = dist_spread(rng, 2.0, 24.0); pan = rng.uniform(-0.85, 0.85); lvl = rng.uniform(0.26, 0.55) * (12.0 / (8.0 + d))
        w = rng.uniform(0.055, 0.10)
        Ls.append(L(whoosh(center=w * 1.6, width=w, f0=rng.uniform(80, 140), f1=rng.uniform(240, 420), q=rng.uniform(0.3, 0.5)), t0, lvl, pan, dist=d, dur=6.0 * w + 0.16))
    # --- footsteps: four passers-by on cobbles, uneven gait
    for gt, pan0, dirn, d_walk, ns in ((2.0, -0.6, 1.0, 7.0, 8), (8.2, 0.65, -1.0, 9.0, 6), (12.9, -0.5, 1.0, 11.0, 8), (21.0, 0.6, -1.0, 6.0, 7)):
        tt = gt
        for k in range(ns):
            if tt > S - 0.5: break
            pan = pan0 + dirn * 0.16 * k + rng.uniform(-0.04, 0.04)
            lvl = rng.uniform(0.20, 0.34) * (12.0 / (8.0 + d_walk)) * rng.uniform(0.85, 1.0)
            hz = rng.uniform(150, 220)
            Ls.append(L(thump(hz, drop=rng.uniform(0.4, 0.7), tau=rng.uniform(0.028, 0.045), rise=0.002), tt, lvl * 0.9, pan, dist=d_walk, dur=0.3))
            Ls.append(L(noise(hz * 2.3, hz * 6.0, tau=rng.uniform(0.009, 0.02), order=1, attack=0.0006), tt, lvl * 0.72, pan, dist=d_walk, dur=0.1))
            tt += rng.uniform(0.46, 0.63)
    # --- the dog: two short barking fits, far down the lane
    for bt, pan_d, d_d, nb in ((5.2, -0.42, 19.0, 3), (17.5, 0.38, 23.0, 2)):
        tt = bt
        for k in range(nb):
            ln = rng.uniform(0.15, 0.22); p0 = rng.uniform(380, 470)
            g = rng.uniform(0.75, 1.0) * (12.0 / (8.0 + d_d))
            pr = [[0.0, 0.0], [0.015, 0.85], [ln * 0.4, 1.0], [ln * 0.8, 0.5], [ln, 0.0]]
            pit = [[0.0, p0 * 1.1], [ln * 0.3, p0], [ln, p0 * 0.74]]
            th = throat(pr, pit, growl=rng.uniform(0.45, 0.65))
            tb = tube(length=rng.uniform(0.10, 0.135), open=rng.uniform(0.35, 0.55), throat_=rng.uniform(0.45, 0.65), at=0.45, narrow=rng.uniform(0.25, 0.4), wah=0.0)
            Ls.append(L(th, tt, g, pan_d, dist=d_d, body=tb, laws={"dirt": 0.15}, dur=ln + 0.12))
            Ls.append(L(noise(rng.uniform(500, 750), rng.uniform(1500, 2400), tau=rng.uniform(0.025, 0.045), order=1, attack=0.003), tt + 0.008, g * 0.45, pan_d, dist=d_d, dur=0.15))
            tt += ln + rng.uniform(0.22, 0.34)
    # --- a heavy door, opened and shut again: wooden thunk, stone-rubbing creak, then the latch
    td = 10.55; dd = 7.0
    Ls.append(L(thump(94, drop=0.5, tau=0.12, rise=0.003), td, 0.32 * (12.0 / (8.0 + dd)), -0.35, dist=dd, dur=0.6))
    Ls.append(L(partials([(185, 1.0, .16), (332, .7, .11), (540, .5, .075), (890, .3, .05)], attack=.002, detune=.025, random_phase=True), td, 0.36 * (12.0 / (8.0 + dd)), -0.35, dist=dd, dur=0.6))
    Ls.append(L(rub(0.55, 260.0, 520.0, slip=9.0, slip_depth=0.85, q=0.3, attack=0.08), td + 0.12, 0.22 * (12.0 / (8.0 + dd)), -0.32, dist=dd, dur=0.8))
    Ls.append(L(thump(210, drop=0.4, tau=0.05, rise=0.0015), td + 0.78, 0.20 * (12.0 / (8.0 + dd)), -0.3, dist=dd, dur=0.3))
    Ls.append(L(partials([(1880, 1.0, .035), (2760, .6, .025)], attack=.0006, detune=.01, random_phase=True), td + 0.80, 0.10 * (12.0 / (8.0 + dd)), -0.3, dist=dd, dur=0.2))
    # --- the gallows: a long dry wooden creak, a rope strain, a settle
    tg = 23.2; dg = 15.0
    Ls.append(L(rub(0.95, 300.0, 640.0, slip=11.0, slip_depth=0.88, q=0.26, attack=0.1), tg, 0.30 * (12.0 / (8.0 + dg)), 0.4, dist=dg, dur=1.5))
    Ls.append(L(rub(0.45, 520.0, 360.0, slip=14.0, slip_depth=0.8, q=0.3, attack=0.06), tg + 1.15, 0.20 * (12.0 / (8.0 + dg)), 0.38, dist=dg, dur=0.8))
    Ls.append(L(thump(86, drop=0.4, tau=0.42, rise=0.02), tg + 0.25, 0.26 * (12.0 / (8.0 + dg)), 0.42, dist=dg, dur=1.4))
    Ls.append(L(partials([(142, .8, .35), (236, 1.0, .28), (390, .55, .2)], attack=.01, detune=.03, random_phase=True), tg + 1.62, 0.24 * (12.0 / (8.0 + dg)), 0.42, dist=dg, dur=1.1))
    p = place_patch('city_night', 'city', Ls, seconds=S, seed=223, width=2.4, room=0.34, room_decay=1.2, dirt=0.05, lowpass=4000)
    write_patch('city_night', p); print('city_night layers', len(Ls))

def gen_horde():
    rng = np.random.default_rng(137); S = 28.0; Ls = []
    # --- floor: low rumble of a far host, low air, a little mid air
    for pan in (-0.5, 0.5):
        Ls.append(L(noise(32, 150, order=1, attack=0.5), 0.0, wave_gain(rng, S, 70, 0.042, 0.55), pan, dist=10.0, send=1.3))
    for pan in (-0.35, 0.4):
        Ls.append(L(noise(95, 420, order=1, attack=0.4), 0.0, wave_gain(rng, S, 80, 0.012, 0.6), pan, dist=9.0, send=1.3))
    for pan in (-0.6, 0.6):
        Ls.append(L(noise(350, 1000, order=1, attack=0.35), 0.0, wave_gain(rng, S, 80, 0.014, 0.6), pan, dist=9.0, send=1.3))
    for pan in (-0.4, 0.45):
        Ls.append(L(noise(2500, 5500, order=1, attack=0.3), 0.0, wave_gain(rng, S, 80, 0.018, 0.6), pan, dist=10.0, send=1.3))
    Ls.append(L(noise(4600, 9200, order=1, attack=0.3), 0.0, wave_gain(rng, S, 80, 0.075, 0.6), 0.0, dist=11.0, send=1.3))
    # --- waves of the horde: each wave has its own swell and fall (never even)
    waves = [(3.1, 1.85, 1.0), (9.7, 1.55, 0.82), (16.3, 2.05, 1.08), (23.0, 1.7, 0.92)]
    def env(t, c, w): return float(np.exp(-0.5 * ((t - c) / w) ** 2))
    for wi, (c, w, amp) in enumerate(waves):
        # footsteps: a crowd coming on, nearest around the crest of the wave
        tt = c - 2.6
        while tt < c + 2.6:
            e = env(tt, c, w) * amp
            if e > 0.10:
                d = dist_spread(rng, 4.0, 28.0); pan = rng.uniform(-0.85, 0.85)
                lvl = rng.uniform(0.28, 0.5) * e * (12.0 / (8.0 + d))
                hz = rng.uniform(86, 188)
                Ls.append(L(thump(hz, drop=rng.uniform(0.4, 0.9), tau=rng.uniform(0.04, 0.075), rise=0.0025), tt, lvl * 0.84, pan, dist=d, dur=0.4))
                Ls.append(L(noise(hz * 2.2, hz * 4.4, tau=rng.uniform(0.02, 0.04), order=1, attack=0.0015), tt, lvl * 0.95, pan, dist=d, dur=0.2))
            # irregular spacing: exponential-ish gaps 0.09..0.34 s, with clusters
            gap = 0.095 + 0.22 * (rng.random() ** 1.7) + (0.0 if rng.random() < 0.35 else 0.05)
            tt += gap
        # growls: several throats in the wave, swelling with it
        ng = 6
        gtimes = c - 1.7 + np.sort(rng.uniform(0.0, 3.4, ng)) + rng.uniform(-0.1, 0.1, ng)
        for gt in gtimes:
            e = env(gt + 0.35, c, w) * amp
            if e < 0.12: continue
            d = dist_spread(rng, 8.0, 30.0); pan = rng.uniform(-0.8, 0.8)
            ln = rng.uniform(0.85, 1.6); p0 = rng.uniform(68, 150)
            g = rng.uniform(0.24, 0.40) * e * (12.0 / (8.0 + d))
            pr = [[0.0, 0.0], [0.12, 0.55], [ln * 0.45, 0.86], [ln * 0.8, 0.62], [ln, 0.0]]
            pit = [[0.0, p0 * 0.92], [ln * 0.4, p0 * 1.06], [ln * 0.75, p0], [ln, p0 * 0.84]]
            th = throat(pr, pit, growl=rng.uniform(0.68, 0.95))
            tb = tube(length=rng.uniform(0.32, 0.52), open=rng.uniform(0.36, 0.58), throat_=rng.uniform(0.45, 0.62), at=0.5, narrow=rng.uniform(0.2, 0.38), glottis=rng.uniform(0.68, 0.9), lip=rng.uniform(0.6, 0.82), wah=0.0)
            Ls.append(L(th, gt, g, pan, dist=d, body=tb, laws={"dirt": 0.14}, dur=ln + 0.2))
    p = place_patch('horde', 'creatures', Ls, seconds=S, seed=137, width=2.2, room=0.36, room_decay=1.2, dirt=0.08, lowpass=4000, heavy=True)
    write_patch('horde', p); print('horde layers', len(Ls))

if __name__ == '__main__':
    which = sys.argv[1:] or ['all']
    if 'all' in which or 'fire' in which: gen_fire()
    if 'all' in which or 'rain' in which: gen_rain()
    if 'all' in which or 'river' in which: gen_river()
    if 'all' in which or 'wind_hill' in which: gen_wind_hill()
    if 'all' in which or 'storm' in which: gen_storm()
    if 'all' in which or 'forest_day' in which: gen_forest_day()
    if 'all' in which or 'forest_night' in which: gen_forest_night()
    if 'all' in which or 'swamp' in which: gen_swamp()
    if 'all' in which or 'city_day' in which: gen_city_day()
    if 'all' in which or 'city_night' in which: gen_city_night()
    if 'all' in which or 'horde' in which: gen_horde()
