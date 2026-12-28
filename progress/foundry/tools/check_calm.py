#!/usr/bin/env python3
"""Check the calm set: S1 soft blows, S2 touches, S3 battle_calm, and the manifest."""
import os, sys, json, subprocess, itertools
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, 'compose')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from song import load, R
from sound_metrics import bands_db
SND = os.path.join(ROOT, 'sinew/assets/sounds')
SOFT = ['sword_clash_soft', 'shield_block_soft', 'armor_hit_soft', 'sword_flesh_soft', 'bone_break_soft', 'bow_shot_soft', 'arrow_hit_soft', 'body_fall_soft']
TOUCH = ['touch_wood', 'touch_stone', 'touch_cloth', 'touch_iron']

def rms4(y):
    n = len(y)
    yp = np.zeros((max(n, int(0.4 * R)), 2)); yp[:n] = y
    w = int(0.4 * R); best = 0.0
    for s in range(0, len(yp) - w + 1, 480):
        e = np.sqrt((yp[s:s + w] ** 2).mean())
        if e > best: best = e
    return 20 * np.log10(best + 1e-12)

def share26(y):
    m = y.mean(1); nf = 1 << int(np.ceil(np.log2(len(m)))); F = np.abs(np.fft.rfft(m, nf)) ** 2
    hz = np.fft.rfftfreq(nf, 1 / R); tot = F[(hz >= 40) & (hz < 16000)].sum()
    return 100 * F[(hz >= 2000) & (hz < 6000)].sum() / (tot + 1e-30)

def clicks(y):
    m = y.mean(1); blk = 480; q = len(m) // blk; cnt = 0; first = None
    d = np.zeros(len(m)); d[2:] = np.abs(m[2:] - 2 * m[1:-1] + m[:-2])
    for b in range(q):
        seg = d[b * blk:(b + 1) * blk]; mx = seg.max(); rms = np.sqrt((seg ** 2).mean()) + 1e-5
        if mx > 14 * rms:
            cnt += 1
            if first is None: first = b * 0.01
    return cnt, first

def heard_len(y, thr_db=40.0):
    m = y.mean(1); w = int(0.01 * R)
    if len(m) < w: return len(m) / R
    e = np.array([np.sqrt((m[i:i + w] ** 2).mean()) for i in range(0, len(m) - w + 1, w // 2)])
    if e.max() <= 0: return 0.0
    idx = np.where(e > e.max() * 10 ** (-thr_db / 20))[0]
    return (idx[-1] * (w // 2) + w) / R

def pair_stats(wavs):
    sp = [bands_db(w, 0.6) for w in wavs]; ds = []
    for i, j in itertools.combinations(range(len(wavs)), 2):
        ds.append(float(np.sqrt(np.mean((sp[i] - sp[j]) ** 2))))
    return min(ds), float(np.median(ds)), max(ds), ds

def main():
    M = json.load(open(os.path.join(SND, 'manifest.json')))
    by = {s['name']: s for s in M['sounds']}
    print('manifest sounds', len(M['sounds']), 'calm entries', sum(1 for s in M['sounds'] if s.get('calm') is True))
    print('== S1 soft blows (soft transform = soft_sketch: attack/cut/length/width/level -27 dBFS, 0.4 s RMS) ==')
    ok_all = True
    for n in SOFT:
        files = by[n]['files']
        wavs = [os.path.join(SND, f) for f in files]
        ys = [load(w) for w in wavs]
        r4 = [rms4(y) for y in ys]; s26 = [share26(y) for y in ys]
        pks = [20 * np.log10(np.abs(y).max() + 1e-12) for y in ys]
        hl = [heard_len(y) for y in ys]
        cl = [clicks(y)[0] for y in ys]
        startmax = [abs(y[0]).max() for y in ys]; endmax = [abs(y[-1]).max() for y in ys]
        mn, md, mx, ds = pair_stats(wavs)
        lim_len = 0.6 if n == 'body_fall_soft' else 0.45
        fail = []
        for i in range(4):
            if abs(r4[i] + 27.0) > 0.5: fail.append(f'f{i+1} rms4 {r4[i]:.2f}')
            if s26[i] > 8.0: fail.append(f'f{i+1} 2-6k {s26[i]:.1f}%')
            if pks[i] > -8.0: fail.append(f'f{i+1} peak {pks[i]:.1f}')
            if hl[i] > lim_len: fail.append(f'f{i+1} heard {hl[i]:.2f}s')
            if cl[i] > 0: fail.append(f'f{i+1} clicks {cl[i]}')
            if startmax[i] > 1e-3 or endmax[i] > 1e-3: fail.append(f'f{i+1} edge {startmax[i]:.4f}/{endmax[i]:.4f}')
        if mn < 1.5: fail.append(f'pairs min {mn:.2f}<1.5')
        ok_all = ok_all and not fail
        print(f'{n:18} len {by[n]["length"]:.3f}s soft-param {[(k,by[n].get(k)) for k in ()]}')
        print(f'   rms4 {min(r4):.2f}..{max(r4):.2f} peak {min(pks):.1f}..{max(pks):.1f} dBFS  2-6k {min(s26):.1f}..{max(s26):.1f}%  heard {min(hl):.2f}..{max(hl):.2f}s  clicks {sum(cl)}  pair min/med/max {mn:.2f}/{md:.2f}/{mx:.2f}' + (f'  FAIL {fail}' if fail else '  OK'))
    print('== S2 touches ==')
    for n in TOUCH:
        files = by[n]['files']; wavs = [os.path.join(SND, f) for f in files]
        ys = [load(w) for w in wavs]
        r4 = [rms4(y) for y in ys]; s26 = [share26(y) for y in ys]
        pks = [20 * np.log10(np.abs(y).max() + 1e-12) for y in ys]
        hl = [heard_len(y, 40) for y in ys]; hl20 = [heard_len(y, 20) for y in ys]
        cl = [clicks(y)[0] for y in ys]
        mn, md, mx, ds = pair_stats(wavs)
        fail = []
        for i in range(4):
            if len(wavs[i]) / R > 0.25: fail.append(f'f{i+1} len')
            if abs(r4[i] + 33.0) > 0.5: fail.append(f'f{i+1} rms4 {r4[i]:.2f}')
            if s26[i] > 8.0: fail.append(f'f{i+1} 2-6k {s26[i]:.1f}%')
            if cl[i] > 0: fail.append(f'f{i+1} clicks {cl[i]}')
        print(f'{n:12} len {min(len(y) for y in ys)/R:.3f}s rms4 {min(r4):.2f}..{max(r4):.2f} dBFS peak {min(pks):.1f}..{max(pks):.1f} dBFS 2-6k {min(s26):.1f}..{max(s26):.1f}% heard40 {max(hl):.2f}s (-20dB {max(hl20):.2f}s) clicks {sum(cl)} pair min/med/max {mn:.2f}/{md:.2f}/{mx:.2f}' + (f'  FAIL {fail}' if fail else '  OK'))
    print('== S3 battle_calm ==')
    import gen_calm as G
    wav = os.path.join(SND, 'battle_calm.wav'); y = load(wav); m = y.mean(1)
    ml = G.measure_loop(wav)
    n50 = int(0.05 * R); k = len(m) // n50
    r = np.array([np.sqrt((m[i * n50:(i + 1) * n50] ** 2).mean()) for i in range(k)])
    db = 20 * np.log10(r + 1e-12); med = np.median(db)
    # bands and place.py
    nf = 1 << int(np.ceil(np.log2(len(m)))); F = np.abs(np.fft.rfft(m, nf)) ** 2; hz = np.fft.rfftfreq(nf, 1 / R)
    tot = F[(hz >= 40) & (hz < 16000)].sum()
    over25 = 100 * F[hz >= 2500].sum() / (tot + 1e-30)
    # seam WAV
    def seam(x):
        d = np.abs(np.diff(x)); p99 = np.percentile(d, 99); s = abs(x[0] - x[-1]); return s, p99, s / p99
    sl = seam(y[:, 0]); sr = seam(y[:, 1])
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(SND, 'battle_calm.ogg'), '-f', 'f32le', '-ac', '2', '-ar', '48000', '-'], capture_output=True).stdout
    O = np.frombuffer(raw, '<f4').reshape(-1, 2).astype(float)
    ol = seam(O[:, 0]); orr = seam(O[:, 1])
    rp = subprocess.run([os.path.join(ROOT, 'foundry_cli'), 'report', os.path.join(ROOT, 'sinew/foundry/patches/battle_calm.json')], capture_output=True, text=True)
    d = json.loads([x for x in rp.stdout.splitlines() if x.startswith('{')][0])
    print(f'battle_calm len {len(y)/R:.3f}s {d["lufs"]:.2f} LUFS peak {d["peak"]:.3f} ({20*np.log10(d["peak"]):.1f} dBFS) loudest50/median {ml["loudest_over_median"]:.2f} dB over2.5k {over25:.2f}% bands {[round(x,2) for x in d["bands"]]} clicks {d["clicks"]} viol {d["violations"]}')
    print(f'   seam WAV L {sl[0]:.5f}/{sl[1]:.5f}={sl[2]:.2f} R {sr[0]:.5f}/{sr[1]:.5f}={sr[2]:.2f}; OGG L {ol[0]:.5f}/{ol[1]:.5f}={ol[2]:.2f} R {orr[0]:.5f}/{orr[1]:.5f}={orr[2]:.2f} frames {len(O)} vs {len(y)}')
    print('calm fields:', [s['name'] for s in M['sounds'] if s.get('calm') is True])

if __name__ == '__main__':
    main()
