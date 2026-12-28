#!/usr/bin/env python3
"""Measure the packed five last-calm sounds: loudest 0.4 s RMS, peak, energy over 2.5 kHz, 24-band pair distances,
and (for horse_gallop) exact 4.000 s, frame equality and per-channel seam in WAV and OGG."""
import os, sys, json, subprocess, itertools
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, 'compose'))
from song import load, R
from sound_metrics import bands_db, pair_matrix
SOUNDS = os.path.join(ROOT, 'sinew', 'assets', 'sounds')
NAMES = ['house_fall', 'ice_break', 'horse_neigh', 'horse_gallop', 'body_water']
TARGETS = {'house_fall': -20.0, 'ice_break': -24.0, 'horse_neigh': -24.0, 'horse_gallop': -26.0, 'body_water': -24.0}
MAXLEN = {'house_fall': 2.5, 'ice_break': 1.2, 'horse_neigh': 1.2, 'horse_gallop': 4.0, 'body_water': 1.2}
OVERLIM = {'house_fall': 10.0, 'ice_break': 15.0, 'horse_neigh': 10.0, 'horse_gallop': 10.0, 'body_water': 15.0}
def measure(path):
    y = load(path); n = len(y); w = int(0.4 * R); N = max(n, w)
    pad = np.zeros((N, 2)); pad[:n] = y
    cs = np.cumsum(np.concatenate([[0.0], (pad ** 2).sum(1)]))
    starts = np.arange(0, N - w + 1, 480)
    rms4 = 20 * np.log10(np.sqrt(((cs[starts + w] - cs[starts]) / (2.0 * w)).max()) + 1e-12)
    peak_db = 20 * np.log10(np.abs(y).max() + 1e-12)
    mono = y.mean(1); nf = 1 << int(np.ceil(np.log2(len(mono))))
    F = np.abs(np.fft.rfft(mono, nf)) ** 2; hz = np.fft.rfftfreq(nf, 1 / R)
    over = 100 * F[hz >= 2500].sum() / (F[(hz >= 40) & (hz < 16000)].sum() + 1e-30)
    return dict(seconds=n / R, frames=n, rms4=rms4, peak_db=peak_db, over=over)
def ogg_decode(path):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '2', '-ar', str(R), '-'], capture_output=True)
    if r.returncode != 0: raise RuntimeError(r.stderr.decode()[:200])
    return np.frombuffer(r.stdout, dtype='<f4').reshape(-1, 2).astype(np.float64)
def seam(x):
    d = np.abs(np.diff(x)); return abs(x[0] - x[-1]), float(np.percentile(d, 99))
def main():
    allok = True
    for name in NAMES:
        files = [os.path.join(SOUNDS, name + '.wav')] + [os.path.join(SOUNDS, f'{name}-{k}.wav') for k in range(1, 5)]
        ms = [measure(f) for f in files]
        M = pair_matrix(files); d = M[np.triu_indices(5, 1)]
        secs = [m['seconds'] for m in ms]; r4 = [m['rms4'] for m in ms]; pk = [m['peak_db'] for m in ms]; ov = [m['over'] for m in ms]
        target = TARGETS[name]
        ok = (max(secs) <= MAXLEN[name] + 1e-9 and abs(max(r4) - target) <= 0.05 and max(pk) <= -6.0
              and max(ov) <= OVERLIM[name] and d.min() >= 2.0 and d.max() <= 6.0)
        if name == 'horse_gallop':
            ok = ok and all(abs(s - 4.0) < 1e-9 and m['frames'] == 192000 for s, m in zip(secs, ms))
        allok = allok and ok
        print(f"{name}: len {min(secs):.3f}-{max(secs):.3f}s  rms4 {min(r4):.2f}..{max(r4):.2f} (target {target:.0f})  peak {min(pk):.2f}..{max(pk):.2f} dBFS  over2.5k {min(ov):.2f}..{max(ov):.2f}%  pairs {d.min():.2f}/{np.median(d):.2f}/{d.max():.2f}  -> {'PASS' if ok else 'FAIL'}")
        if name == 'horse_gallop':
            for k, f in enumerate(files):
                w = load(f); o = ogg_decode(f.replace('.wav', '.ogg'))
                sl, pl = seam(w[:, 0]); sr, pr = seam(w[:, 1]); ol, opl = seam(o[:, 0]); orr, opr = seam(o[:, 1])
                eq = len(w) == len(o); good = eq and sl <= pl + 1e-9 and sr <= pr + 1e-9 and ol <= opl + 1e-6 and orr <= opr + 1e-6
                allok = allok and good
                print(f"   gallop {k}: wav {len(w)} ogg {len(o)} frames equal {eq}; seam WAV L {sl:.5f}<={pl:.5f} R {sr:.5f}<={pr:.5f}; OGG L {ol:.5f}<={opl:.5f} R {orr:.5f}<={opr:.5f} -> {'ok' if good else 'BAD'}")
    print('ALL PASS' if allok else 'SOME FAILED')
    return 0 if allok else 1
if __name__ == '__main__':
    sys.exit(main())
