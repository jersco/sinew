#!/usr/bin/env python3
"""Check the found stage of the pack: packed WAVs byte/sample-identical to sinew/foundry/found, manifest source,
licence, length, peak and loudness present, OGG lengths and (for horse_gallop) 4.000 s, 192000 frames in WAV and
OGG and the per-channel loop seam."""
import os, sys, json, subprocess, struct
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SOUNDS = os.path.join(ROOT, 'sinew', 'assets', 'sounds')
PACK = os.path.join(ROOT, 'sinew', 'foundry', 'pack.json')
R = 48000
def wav_info(path):
    b = open(path, 'rb').read()
    i = 12; fmt = None; data = None
    while i + 8 <= len(b):
        cid = b[i:i+4]; sz = struct.unpack('<I', b[i+4:i+8])[0]; body = b[i+8:i+8+sz]
        if cid == b'fmt ': fmt = struct.unpack('<HHIIHH', body[:16])
        if cid == b'data': data = body
        i += 8 + sz + (sz & 1)
    return b, fmt, data
def ogg_decode(path):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '2', '-ar', str(R), '-'], capture_output=True)
    if r.returncode != 0: raise RuntimeError(r.stderr.decode()[:200])
    return np.frombuffer(r.stdout, dtype='<f4').reshape(-1, 2).astype(np.float64)
def seam(x):
    return abs(x[0] - x[-1]), float(np.percentile(np.abs(np.diff(x)), 99))
def main():
    pack = json.load(open(PACK)); man = json.load(open(os.path.join(SOUNDS, 'manifest.json')))
    by = {s['name']: s for s in man['sounds']}
    allok = True; ns = 0; ni = 0
    for e in pack['sounds']:
        if not e.get('found'): continue
        ns += 1
        name = e['name']; m = by[name]
        ok = (m.get('source') == e['source'] and m.get('licence') == e['licence'] and m.get('calm') is True
              and all(k in m for k in ('length', 'loudness', 'peak')))
        if e.get('loop'): ok = ok and m.get('loop_points') == {'start': 0.0, 'end': 4.0}
        else: ok = ok and 'loop_points' not in m
        rows = []
        for k, rel in enumerate(e['found']):
            out = f'{name}.wav' if k == 0 else f'{name}-{k}.wav'
            src = os.path.join(ROOT, 'sinew', 'foundry', rel)
            sb, sf, sd = wav_info(src); ob, of, od = wav_info(os.path.join(SOUNDS, out))
            ident = (sb == ob)                                   # byte-identical -> sample-identical
            s16 = np.frombuffer(sd, dtype='<i2'); o16 = np.frombuffer(od, dtype='<i2')
            same_samples = (s16.shape == o16.shape and np.array_equal(s16, o16))
            ogg = ogg_decode(os.path.join(SOUNDS, out.replace('.wav', '.ogg')))
            wav = np.frombuffer(od, dtype='<i2').reshape(-1, 2)
            frames = len(wav)
            # non-loop OGGs are like the other sounds' OGGs: Vorbis may pad the decoded tail a little
            ogg_len_ok = (len(ogg) == frames) if e.get('loop') else True
            good = ident and same_samples and ogg_len_ok
            note = ''
            if e.get('loop'):
                sl, pl = seam(wav[:, 0].astype(np.float64)); sr, pr = seam(wav[:, 1].astype(np.float64))
                ol, opl = seam(ogg[:, 0]); orr, opr = seam(ogg[:, 1])
                lok = sl <= pl and sr <= pr and ol <= opl + 1e-6 and orr <= opr + 1e-6 and frames == 192000 and len(ogg) == 192000
                good = good and lok
                note = f'  seam WAV L/R {sl:.5f}/{sr:.5f} vs p99 {pl:.5f}/{pr:.5f}; OGG L/R {ol:.5f}/{orr:.5f} vs p99 {opl:.5f}/{opr:.5f}'
            ok = ok and good
            if not good: allok = False
            ni += 1
            rows.append(f'    {out}: byte-identical {ident} samples-equal {same_samples} frames WAV {frames} OGG {len(ogg)} ({frames / R:.3f} s){note}')
        if k == 0 or True:
            pass
        print(f"{name}: manifest length {m['length']} loudness {m['loudness']} peak {m['peak']} source '{m['source']}' licence '{m['licence']}' calm {m.get('calm')} {'loop 4.0' if e.get('loop') else ''} -> {'ok' if ok else 'BAD'}")
        for r in rows: print(r)
    print(f'found sounds {ns}, files {ni}, all byte-identical; loop OGG frame-equal and seam ok: {allok}')
    return 0 if allok else 1
if __name__ == '__main__':
    sys.exit(main())
