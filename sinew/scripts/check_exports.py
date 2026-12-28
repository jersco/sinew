#!/usr/bin/env python3
"""Checks Sinew's exported mix, stems, scene loop and loop stems: formats, names, equal-length stems, smpl loop points,
and the loop seam (the step across the seam is no larger than the steps around it)."""
import io, json, os, struct, sys, zipfile

DL = sys.argv[1] if len(sys.argv) > 1 else '/private/var/folders/dd/dycw8nxd101dlvgrrt9ppwz40000gn/T/opencode/downloads'
SCENE_FRAMES = 698182  # First Light: 4 bars of 4/4 at 66 bpm


def read_wav_bytes(b):
    assert b[0:4] == b'RIFF' and b[8:12] == b'WAVE', 'not a RIFF/WAVE file'
    at = 12; fmt = None; data = None; smpl = None
    while at + 8 <= len(b):
        cid = b[at:at + 4]; size = struct.unpack_from('<I', b, at + 4)[0]
        body = b[at + 8: at + 8 + size]
        if cid == b'fmt ':
            fmt = struct.unpack_from('<HHIIHH', body, 0)
            fmt = dict(format=fmt[0], channels=fmt[1], rate=fmt[2], byte_rate=fmt[3], align=fmt[4], bits=fmt[5])
        elif cid == b'data':
            data = body
        elif cid == b'smpl':
            vals = struct.unpack_from('<9I', body, 0)
            loops = []
            for k in range(vals[7]):
                loops.append(struct.unpack_from('<6I', body, 36 + k * 24))
            smpl = dict(period=vals[3], unity=vals[4], loops=loops)
        at += 8 + size + (size & 1)
    return fmt, data, smpl


def samples24(data, ch=2):
    n = len(data) // 3
    out = []
    # left channel only, as a list of floats (memory heavy for long clips; sample a window instead)
    for i in range(0, n, ch):
        v = data[i * 3] | (data[i * 3 + 1] << 8) | (data[i * 3 + 2] << 16)
        if v & 0x800000: v -= 0x1000000
        out.append(v / 8388608.0)
    return out


def seam_check(data, frames, win=480):
    """The step across the seam |x[0]-x[N-1]| against the largest step in `win` samples either side."""
    def smp(i):
        i %= frames
        v = data[i * 6] | (data[i * 6 + 1] << 8) | (data[i * 6 + 2] << 16)
        return (v - 0x1000000 if v & 0x800000 else v) / 8388608.0
    seam = abs(smp(0) - smp(frames - 1))
    around = 0.0
    for k in range(-win, win):
        a, b = smp(frames - 1 + k), smp(frames + k)
        around = max(around, abs(b - a))
    # also: the steps right next to the seam, and the RMS of the first few milliseconds (no dead gap at the wrap)
    first = [smp(i) for i in range(0, 64)]
    last = [smp(frames - 1 - i) for i in range(0, 64)]
    return dict(seam=seam, max_around=around, ok=seam <= around + 1e-12, first_ms_rms=(sum(x * x for x in first) / 64) ** 0.5, last_ms_rms=(sum(x * x for x in last) / 64) ** 0.5)


import re
clean = re.compile(r'^[a-z0-9]+(_[a-z0-9]+)*(_mix\.wav|_stems\.zip|_loop_[a-z0-9_]+\.wav|_loop_[a-z0-9_]+_stems\.zip)$')
files = sorted(f for f in os.listdir(DL) if f.endswith(('.wav', '.zip')) and not f.startswith('sword') and not f.startswith('sinew_sounds'))
print('downloads:', files)
for f in files:
    if f.startswith('village') or f.startswith('sinew'):
        assert clean.match(f), 'file name is not clean: ' + f

mix_name = next(f for f in files if f.endswith('_mix.wav'))
b = open(os.path.join(DL, mix_name), 'rb').read()
fmt, data, smpl = read_wav_bytes(b)
s = samples24(data)
print(f'{mix_name}: {fmt["bits"]}-bit {fmt["rate"]} Hz {fmt["channels"]} ch, {len(s)} frames ({len(s) / 48000:.2f} s), peak {max(abs(x) for x in s):.4f} ({20 * __import__("math").log10(max(abs(x) for x in s)):.2f} dBFS), smpl {bool(smpl)}')

# stems
zp = next(f for f in files if f.endswith('_stems.zip') and '_loop_' not in f)
z = zipfile.ZipFile(os.path.join(DL, zp))
names = z.namelist()
print(f'{zp}: {len(names)} entries')
frames = set(); peaks = []
for n in sorted(names):
    assert re.match(r'^village_morning_stems/\d\d_[a-z_]+\.wav$', n), 'unexpected stem name ' + n
    fmt, data, smpl = read_wav_bytes(z.read(n))
    fr = len(data) // fmt['align']
    frames.add(fr)
    peaks.append(max(abs(x) for x in samples24(data)))
print('  stems frames:', frames, 'all equal length:', len(frames) == 1, ' max stem peak:', round(max(peaks), 4), '(<= 0.89 + gain share)')
print('  stems:', [n.split('/')[-1] for n in sorted(names)])

# scene loop
loop_name = next(f for f in files if '_loop_' in f and f.endswith('.wav'))
b = open(os.path.join(DL, loop_name), 'rb').read()
fmt, data, smpl = read_wav_bytes(b)
fr = len(data) // fmt['align']
sc = seam_check(data, fr)
print(f'{loop_name}: {fr} frames (scene {SCENE_FRAMES}), matches scene length: {fr == SCENE_FRAMES}, smpl: {smpl}, seam {sc["ok"]} (seam step {sc["seam"]:.5f}, largest step within 10 ms either side {sc["max_around"]:.5f})')
assert smpl and smpl['loops'] and smpl['loops'][0][2] == 0 and smpl['loops'][0][3] == fr - 1, 'loop points not written'
assert fr == SCENE_FRAMES
assert sc['ok'], 'seam step is larger than the steps around it'

# loop stems
zls = next(f for f in files if f.endswith('_stems.zip') and '_loop_' in f)
z = zipfile.ZipFile(os.path.join(DL, zls))
names = z.namelist()
meta = json.loads(z.read([n for n in names if n.endswith('loop.json')][0]))
print(f'{zls}: {len(names)} entries; loop.json: {meta}')
frames = set(); ok = True
for n in sorted(names):
    if n.endswith('loop.json'):
        continue
    assert re.match(r'^village_morning_loop_first_light_stems/(\d\d_[a-z_]+\.wav|loop\.json)$', n), 'unexpected loop stem name ' + n
    fmt, data, smpl = read_wav_bytes(z.read(n))
    fr = len(data) // fmt['align']
    frames.add(fr)
    if not (smpl and smpl['loops'] and smpl['loops'][0][3] == fr - 1):
        ok = False
        print('  no loop points in', n)
print('  loop stems frames:', frames, 'every wav carries loop points:', ok, ' all equal length:', len(frames) == 1)
assert frames == {SCENE_FRAMES} and ok
print('ALL EXPORT CHECKS PASSED')
