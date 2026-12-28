#!/usr/bin/env python3
"""Shared measures for variation checks: 24 log bands 40 Hz..16 kHz (level matched, RMS dB difference),
loudness spread, 100 ms level-curve correlation (dB floored at -60)."""
import os, sys, itertools
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, 'compose'))
from song import load, R
EDGES = np.geomspace(40.0, 16000.0, 25)

def bands_db(path, dur=0.6, nf=65536):
    y = load(path)[:int(dur * R)]
    if len(y) == 0:
        return np.full(24, -150.0)
    hz = np.fft.rfftfreq(nf, 1 / R)
    b = np.zeros(24)
    for ch in (0, 1):
        f = np.abs(np.fft.rfft(y[:, ch], nf)) ** 2
        for i in range(24):
            b[i] += f[(hz >= EDGES[i]) & (hz < EDGES[i + 1])].sum()
    return 10 * np.log10(b / (b.sum() + 1e-30) + 1e-15)

def pair_matrix(paths, dur=0.6):
    sp = [bands_db(p, dur) for p in paths]
    k = len(paths)
    M = np.zeros((k, k))
    for i in range(k):
        for j in range(i + 1, k):
            M[i, j] = M[j, i] = float(np.sqrt(np.mean((sp[i] - sp[j]) ** 2)))
    return M

def pair_summary(paths, dur=0.6):
    M = pair_matrix(paths, dur)
    d = M[np.triu_indices(len(paths), 1)]
    return dict(min=float(d.min()), med=float(np.median(d)), max=float(d.max()),
                below2=int((d < 2).sum()), above5=int((d > 5).sum()), M=M, all=d)

def level_curve(path, win=0.1, floor=-60.0, dur=None):
    y = load(path).mean(1)
    if dur is not None:
        y = y[:int(dur * R)]
    n = max(1, int(win * R))
    k = len(y) // n
    if k == 0:
        return np.array([floor])
    e = np.array([np.sqrt((y[i * n:(i + 1) * n] ** 2).mean() + 1e-30) for i in range(k)])
    return np.maximum(20 * np.log10(e + 1e-30), floor)

def curve_corr(a, b, pad=True):
    la, lb = level_curve(a), level_curve(b)
    n = max(len(la), len(lb))
    if pad:
        la = np.concatenate([la, np.full(n - len(la), -60.0)])
        lb = np.concatenate([lb, np.full(n - len(lb), -60.0)])
    else:
        n = min(len(la), len(lb)); la = la[:n]; lb = lb[:n]
    if la.std() < 1e-9 or lb.std() < 1e-9:
        return 0.0
    return float(np.corrcoef(la, lb)[0, 1])

def curve_corr_summary(paths, pad=True):
    cs = [curve_corr(paths[i], paths[j], pad) for i, j in itertools.combinations(range(len(paths)), 2)]
    return dict(min=float(min(cs)), med=float(np.median(cs)), max=float(max(cs)))

def loudness_spread(paths):
    """Report-equivalent loudness via cleared RMS proxy is not used; returns dB spread of 400 ms loudness
    measured with a simple K-weighting from scipy-free biquads."""
    ls = []
    for p in paths:
        ls.append(lufs_est(p))
    return max(ls) - min(ls), ls

def lufs_est(path):
    # BS.1770 integrated loudness (400 ms blocks, 75% overlap, gated), stereo
    y = load(path)
    fs = R
    # K-weighting filters (48 kHz coefficients)
    b1 = [1.53512485958697, -2.69169618940638, 1.19839281085285]
    a1 = [1.0, -1.69065929318241, 0.73248077421585]
    b2 = [1.0, -2.0, 1.0]
    a2 = [1.0, -1.99004745483398, 0.99007225036621]
    def lfilter(b, a, x):
        from numpy import zeros_like
        out = np.zeros_like(x)
        x1 = x2 = y1 = y2 = 0.0
        for i in range(len(x)):
            xi = x[i]
            yi = b[0] * xi + b[1] * x1 + b[2] * x2 - a[1] * y1 - a[2] * y2
            x2, x1 = x1, xi
            y2, y1 = y1, yi
            out[i] = yi
        return out
    z = np.stack([lfilter(b2, a2, lfilter(b1, a1, y[:, ch])) for ch in (0, 1)], 1)
    blk = int(0.4 * fs); hop = int(0.1 * fs)
    p = []
    for s in range(0, len(z) - blk + 1, hop):
        seg = z[s:s + blk]
        p.append(float(np.mean(seg[:, 0] ** 2) + np.mean(seg[:, 1] ** 2)))
    p = np.array(p)
    l = -0.691 + 10 * np.log10(p + 1e-20)
    g = l > -70
    if g.sum() == 0:
        return -70.0
    rel = -0.691 + 10 * np.log10(p[g].mean()) - 10
    g2 = g & (l > rel)
    if g2.sum() == 0:
        return -70.0
    return float(-0.691 + 10 * np.log10(p[g2].mean()))
