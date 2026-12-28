#!/usr/bin/env python3
"""Rebalance the place beds so they can loop for minutes under the game without single events sticking out:
  - a full, steady floor (two slow-breathing band-noise layers per measure band),
  - the original event schedule at its own level (softened relative to the floor),
  - extra short "popper" events per band (more numerous and softer) so the event rate stays at or above
    where it was, with every popper peaking 8-11 dB over the floor (never a lone spike),
  - the loudest 50 ms level stays within the limit above the loop's median (10 dB, storm 16).
The base floors and event schedules come from gen_places.py; this script runs it, rebalances, and writes
the final patches to sinew/foundry/patches. Run anchor_places.py afterwards to rotate a loud event onto
the loop start (head_db) as before."""
import os, sys, json, copy, subprocess, importlib.util
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'compose'))
sys.path.insert(0, os.path.join(ROOT, 'reference'))
from song import load, R
BIN = '/private/var/folders/dd/dycw8nxd101dlvgrrt9ppwz40000gn/T/opencode/fw/foundry_cli_bin'
TMP = os.path.join(ROOT, 'progress/foundry/tmp/reb'); os.makedirs(TMP, exist_ok=True)
PATCHES = os.path.join(ROOT, 'sinew', 'foundry', 'patches')
BANDS = [(20, 120), (120, 350), (350, 1000), (1000, 2500), (2500, 5000), (5000, 10000)]
_spec = importlib.util.spec_from_file_location('place', os.path.join(ROOT, 'reference/place.py'))
place = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(place)

# baseline event rates (place.py) and 50 ms loudness limit from the accepted beds; target band shares kept
# from the accepted beds so the character and the match to the real recordings stay.
BASELINE_EVENTS = {
    'fire': [1.4, 1.0, 2.6, 3.6, 3.3, 2.5], 'river': [1.1, 0.0, 0.6, 1.6, 0.9, 0.0],
    'rain': [2.4, 1.8, 1.6, 2.1, 0.1, 0.0], 'wind_hill': [1.8, 0.9, 0.9, 0.2, 0.0, 0.0],
    'storm': [1.2, 0.9, 1.1, 1.3, 0.7, 0.3], 'forest_day': [1.2, 0.8, 0.8, 2.1, 0.8, 0.3],
    'forest_night': [0.9, 0.5, 0.2, 0.1, 1.1, 0.0], 'swamp': [1.0, 1.7, 2.1, 0.6, 0.1, 0.0],
    'city_day': [1.9, 2.0, 2.1, 2.0, 0.0, 0.0], 'city_night': [2.3, 2.0, 1.1, 1.1, 0.0, 0.0],
    'horde': [1.5, 2.9, 2.8, 2.1, 0.3, 0.0],
}
CONFIG = {
    'fire':         dict(target=[28, 8, 14, 38, 11, 0], q=0.50, family='drop', lim_ev=10, lim_move=20),
    'river':        dict(target=[2, 7, 19, 40, 26, 5], q=0.42, family='drop', lim_ev=10, lim_move=20),
    'rain':         dict(target=[0, 14, 37, 21, 23, 6], q=0.42, family='drop', lim_ev=10, lim_move=20),
    'wind_hill':    dict(target=[1, 27, 33, 25, 13, 1], q=0.50, family='air', lim_ev=10, lim_move=20),
    'storm':        dict(target=[33, 34, 32, 1, 0, 0], q=0.52, family='air', lim_ev=16, lim_move=26, rate_mask=[1.2, 1.0, 1.0, 0.3, 0.15, 0.1], pop_rate_mul=2.4),
    'forest_day':   dict(target=[0, 12, 54, 23, 10, 1], q=0.48, family='drop', lim_ev=10, lim_move=20),
    'forest_night': dict(target=[0, 25, 33, 8, 28, 5], q=0.46, family='drop', lim_ev=10, lim_move=20),
    'swamp':        dict(target=[0, 43, 31, 7, 16, 2], q=0.46, family='drop', lim_ev=10, lim_move=20),
    'city_day':     dict(target=[1, 34, 50, 9, 5, 1], q=0.48, family='thud', lim_ev=10, lim_move=20),
    'city_night':   dict(target=[6, 53, 33, 4, 2, 1], q=0.46, family='thud', lim_ev=10, lim_move=20),
    'horde':        dict(target=[23, 62, 13, 2, 0, 0], q=0.48, family='thud', lim_ev=10, lim_move=20, rate_mask=[1.2, 1.1, 1.0, 0.9, 0.3, 0.0]),
}
ORDER = ['fire', 'river', 'rain', 'wind_hill', 'storm', 'forest_day', 'forest_night', 'swamp', 'city_day', 'city_night', 'horde']

def wave_gain(rng, seconds, npoints, base, depth, minv=0.02):
    ts = np.linspace(0, seconds, npoints); vals = []; v = 0.0
    for t in ts:
        v = v * 0.55 + rng.normal(0, 1) * 0.65
        vals.append(max(minv, base * (1.0 + depth * v)))
    vals[-1] = vals[0]
    return [[round(float(t), 3), round(float(x), 6)] for t, x in zip(ts, vals)]

def floor_layers(rng, S, gain_by_band, depth):
    Ls = []
    for b, (lo, hi) in enumerate(BANDS):
        g = gain_by_band[b]
        if g <= 0: continue
        for k, (pan, gp, np_, dep) in enumerate(((-0.42, 0.74, 17, depth), (0.38, 0.58, 23, depth * 0.9))):
            base = max(g * gp, 1e-5)
            curve = wave_gain(rng, S, np_, base, dep)
            exc = {"type": "noise", "lo": max(lo, 22.0), "hi": min(hi, 9500.0), "order": 4, "attack": 0.4, "tau": 0.0}
            Ls.append({"at": 0.0, "gain": curve, "pan": pan, "exciter": exc})
    return Ls

def render_eval(p, tag, want_frames=False):
    path = os.path.join(TMP, tag + '.json'); wav = os.path.join(TMP, tag + '.wav')
    json.dump(p, open(path, 'w'), separators=(',', ':'))
    r = subprocess.run([BIN, 'render', path, '-o', wav, '--stats'], check=True, capture_output=True, text=True)
    raw = 0.0
    for line in r.stderr.splitlines():
        if '-> out rms' in line:
            try:
                v = float(line.split('-> out rms ')[1].split(' peak')[0]); raw += v * v
            except Exception: pass
    y = load(wav); m = y.mean(1); rms_raw = float(np.sqrt(raw)); rms_wav = float(np.sqrt((y ** 2).mean()))
    n = 2048
    F = np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(m, n)[::960] * np.hanning(n), axis=1)) ** 2
    hz = np.fft.rfftfreq(n, 1 / R)
    FE = np.stack([F[:, (hz >= l) & (hz < h)].sum(1) for l, h in BANDS], 1)
    mean = FE.mean(0); b = mean / max(mean.sum(), 1e-20)
    if want_frames:
        return rms_raw, rms_wav, FE
    return rms_raw, b, wav

def ev50(wav):
    y = load(wav).mean(1); w = int(0.05 * R); hop = int(0.025 * R)
    e = np.array([np.sqrt((y[i:i + w] ** 2).mean() + 1e-18) for i in range(0, len(y) - w + 1, hop)])
    db = 20 * np.log10(e + 1e-12); return float(db.max() - np.median(db))

def make_poppers(name, rng, S, family, rates, gains, snr, air_w=1.0):
    Ls = []
    for b, (lo, hi) in enumerate(BANDS):
        rate = rates[b]
        if rate <= 0 or gains[b] <= 0: continue
        n_ev = max(1, int(round(rate * S)))
        ts = np.sort(rng.uniform(0.08, S - 0.25, n_ev))
        for t0 in ts:
            pan = float(rng.uniform(-0.85, 0.85)); d = float(0.5 + 6.0 * (rng.random() ** 2.0))
            g = gains[b] * float(0.4 + 0.6 * (rng.random() ** 0.75))
            f_lo, f_hi = lo * 1.06, max(hi * 0.94, lo * 1.3)
            if family == 'air':
                width = float(rng.uniform(0.007, 0.011)) * air_w
                exc = {"type": "whoosh", "center": round(width * 2.0, 4), "width": round(width, 4),
                       "f0": round(f_lo, 1), "f1": round(f_hi, 1), "q": 0.42}
                dur = round(width * 7.0 + 0.03, 3)
            elif family == 'thud' and b <= 2:
                fc = float(np.sqrt(f_lo * f_hi))
                exc = {"type": "thump", "hz": round(fc, 1), "drop": 0.35, "drop_tau": 0.012,
                       "tau": 0.016 if b <= 1 else 0.012, "rise": 0.0016, "vary_pitch": 0.0}
                dur = 0.075 if b <= 1 else 0.06
            else:
                exc = {"type": "noise", "lo": round(f_lo, 1), "hi": round(f_hi, 1), "order": 2, "attack": 0.0006,
                       "tau": round(float(rng.uniform(0.004, 0.007)) if b >= 2 else float(rng.uniform(0.007, 0.011)), 4)}
                dur = 0.04 if b >= 2 else 0.065
            Ls.append({"at": round(float(t0), 4), "gain": round(g, 7), "pan": round(pan, 3),
                       "distance": round(d, 2), "send": round(0.18 + d / 25.0, 3), "dur": dur, "exciter": exc})
    return Ls

def build(name, cfg, base_patch):
    p = copy.deepcopy(base_patch); S = p['seconds']; seed = cfg.get('seed', 5000 + ORDER.index(name))
    ev = [l for l in p['layers'] if 'dur' in l]
    t = np.array(cfg['target'], float); t = t / t.sum(); q = cfg['q']
    pe = copy.deepcopy(p); pe['layers'] = ev
    rms_e, rms_ew, FE_e = render_eval(pe, name + '_ev', want_frames=True)
    sc_e = (rms_e / max(rms_ew, 1e-12)) ** 2
    E_abs = FE_e.mean(0) * sc_e
    E_tot = rms_e ** 2; bands_e = E_abs / max(E_abs.sum(), 1e-20)
    K = E_tot / q
    F_b = np.maximum(K * t - E_tot * bands_e, cfg.get('fmin', 0.006) * K)
    Ftot = float(F_b.sum()); f = F_b / Ftot
    gains = np.array([0.06 * np.sqrt(max(f[b], 1e-6) * 24000.0 / (BANDS[b][1] - BANDS[b][0])) for b in range(6)])
    gains[gains < 1e-4] = 0.0
    depth = cfg.get('depth', 0.2)
    for it in range(14):
        Ls = floor_layers(np.random.default_rng(seed), S, gains, depth)
        pf = copy.deepcopy(p); pf['layers'] = Ls
        rms_f, bands_f, _ = render_eval(pf, name + '_fl')
        if np.abs(bands_f - f).max() < 0.0025: break
        for b in range(6):
            if gains[b] > 0 and f[b] > 0:
                rr = np.sqrt(f[b] / max(bands_f[b], 1e-9))
                gains[b] *= min(max(rr, 0.6), 1.7)
    scale_f = np.sqrt(Ftot) / max(rms_f, 1e-12)
    floor_gains = gains * scale_f
    # unit poppers, rendered alone to learn each band's peak frame energy per unit gain
    base_rates = np.array(BASELINE_EVENTS[name], float)
    pop_rates = (base_rates * cfg.get('pop_rate_mul', 2.8) + np.array(cfg.get('extra_rates', [0.0] * 6), float)) * np.array(cfg.get('rate_mask', [1.0] * 6), float)
    snr = np.array(cfg.get('snr', 12.0), float); snr = np.array([snr] * 6 if snr.ndim == 0 else snr, float)
    unit = make_poppers(name, np.random.default_rng(seed + 17), S, cfg['family'], pop_rates, np.ones(6), snr)
    pp = copy.deepcopy(p); pp['layers'] = unit
    rms_p, rms_pw, FE_p = render_eval(pp, name + '_pop', want_frames=True)
    sc_p = (rms_p / max(rms_pw, 1e-12)) ** 2
    P_b = np.percentile(FE_p, 99.5, axis=0) * sc_p
    # floor absolute band mean energy
    pf = copy.deepcopy(p); pf['layers'] = floor_layers(np.random.default_rng(seed), S, floor_gains, depth)
    rms_f, rms_fw, FE_f = render_eval(pf, name + '_fl', want_frames=True)
    sc_f = (rms_f / max(rms_fw, 1e-12)) ** 2
    F_abs = FE_f.mean(0) * sc_f
    target_peak = (F_abs + E_abs) * (10.0 ** (snr / 10.0))
    pop_g = np.sqrt(target_peak / np.maximum(P_b, 1e-12))
    pop_g = np.where(pop_rates > 0, pop_g, 0.0)
    # feedback: adjust each band's top popper gain and the floor trims until the measured event rates
    # meet the old ones, move/ev50 stay under their limits and the band shares land on the targets
    tgt = base_rates * cfg.get('count_mul', 1.14) + 0.06
    lim_ev = cfg['lim_ev']; lim_mv = cfg['lim_move']
    best = None
    for it in range(cfg.get('fb_iters', 9)):
        pops = make_poppers(name, np.random.default_rng(seed + 17), S, cfg['family'], pop_rates, pop_g, snr, cfg.get('air_w', 1.0))
        Ls = floor_layers(np.random.default_rng(seed), S, floor_gains, depth)
        out = copy.deepcopy(p); out['layers'] = sorted(Ls + ev + pops, key=lambda l: l['at'])
        path = os.path.join(TMP, name + '_it.json'); wav = os.path.join(TMP, name + '_it.wav')
        json.dump(out, open(path, 'w'), separators=(',', ':'))
        subprocess.run([BIN, 'render', path, '-o', wav], check=True, capture_output=True)
        m = place.look(wav); e50 = ev50(wav)
        evs = np.array(m['events'], float); mv = max(m['move'])
        deficit = sum(max(0.0, base_rates[b] - evs[b]) for b in range(6))
        ok = deficit <= 1e-6 and mv <= lim_mv and e50 <= lim_ev and max(abs(m['bands'][b] / 100.0 - t[b]) for b in range(6)) < 0.04
        score = (0 if ok else 1, deficit * 3 + max(0.0, mv - lim_mv) * 0.5 + max(0.0, e50 - lim_ev) * 2)
        if best is None or score < best[0]:
            best = (score, copy.deepcopy(out), m, round(e50, 1), pop_g.copy(), floor_gains.copy(), it)
        if ok and it >= 1: break
        for b in range(6):
            if pop_rates[b] <= 0: continue
            if evs[b] < tgt[b] * 0.95:
                pop_g[b] *= 1.22
            elif evs[b] > tgt[b] * 1.7 or (evs[b] > tgt[b] * 1.25 and e50 > lim_ev - 0.7):
                pop_g[b] *= 0.88
            if evs[b] == 0 and pop_rates[b] > 0:
                pop_g[b] *= 1.3
        if e50 > lim_ev - 0.3:
            pop_g *= 0.94
        for b in range(6):
            if floor_gains[b] > 0:
                rr = np.sqrt(t[b] / max(m['bands'][b] / 100.0, 1e-9))
                floor_gains[b] *= float(np.clip(rr ** 0.5, 0.78, 1.28))
    score, out, m, e50, pop_g, floor_gains, it = best
    return out, dict(events=m['events'], move=m['move'], ev50=e50, bands=m['bands'], loud=m['loud'], tone=m['tone'],
                     floor_gains=[round(float(x), 5) for x in floor_gains], pop_g=[round(float(x), 6) for x in pop_g],
                     pops=len([l for l in out['layers'] if l['exciter'].get('attack') in (0.0006, 0.0012, 0.0022)]), it=it)

def main():
    names = sys.argv[1:] or ORDER
    import gen_places
    summary = {}
    for n in names:
        getattr(gen_places, 'gen_' + n)()
    for n in names:
        base = json.load(open(os.path.join(PATCHES, n + '.json')))
        out, info = build(n, CONFIG[n], base)
        with open(os.path.join(PATCHES, n + '.json'), 'w') as fh:
            json.dump(out, fh, separators=(',', ':')); fh.write('\n')
        summary[n] = info
        print(n, 'layers', len(out['layers']), info)
    json.dump(summary, open(os.path.join(ROOT, 'progress/foundry/tmp/rebalance.json'), 'w'), indent=1)
if __name__ == '__main__': main()
