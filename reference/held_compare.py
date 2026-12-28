"""held_compare.py INSTRUMENT [--ours OUR_SINGLES.wav] [--notes notes.json] [--json]

For held notes (strings, clarinet, flute): compares our synthesized single notes with the University
of Iowa recordings in reference/iowa-winds-strings/ (measuring only; never shipped).

INSTRUMENT: strings | clarinet | flute.  Reference files for that family are cut into notes by silence.

For every note (real and ours) it prints:
  midi dyn   the note's MIDI pitch and dynamic (pp/mf/ff for the recordings; vel 0.3/0.9 for ours)
  atk_ms     attack time to -3 dB: from the envelope first reaching -40 dB of the steady level
             until it reaches -3 dB of it
  rel_ms     release time: from the last moment at -3 dB of steady until the envelope is 20 dB down
  strong     which harmonic is strongest in the steady part
  partials   harmonics 1..12 in dB against the strongest one (steady part, middle of the note)
  noise_db   inter-harmonic energy (spectral bins not on a harmonic, 1.5*f0..16 kHz) against the
             total harmonic energy
  vib_rate   vibrato rate in Hz (3..9 Hz peak of the amplitude and pitch modulations)
  vib_amp    peak-to-peak loudness modulation in dB at that rate
  vib_cents  peak-to-peak pitch modulation in cents at that rate
  cen_hz     spectral centroid of the steady part;  rms  its level in dBFS

notes.json (optional): [[seconds, seconds long, midi, velocity], ...] for our notes in OUR_SINGLES.wav.
Without --notes, OUR_SINGLES.wav is taken as 4 s slots, three MIDI pitches at velocity 0.3 then 0.9, with
the pitches given by --midis (default 48, 60, 72).
"""
import sys, os, json, subprocess, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REFDIR = os.path.join(HERE, 'iowa-winds-strings')
R = 48000
FAMILIES = {
    'strings': ['viola-', 'violin-', 'cello-'],
    'clarinet': ['bassclarinet-'],
    'flute': ['flute-'],
}
HOP = 0.01  # envelope hop, seconds


def load_mono(path):
    b = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '1', '-ar', str(R), '-'],
                       capture_output=True, check=True).stdout
    return np.frombuffer(b, np.float32).astype(np.float64)


def envelope(x, win=0.025, hop=HOP):
    n = int(win * R); h = int(hop * R)
    if len(x) < n:
        return np.zeros(0)
    c = np.cumsum(np.concatenate([[0.0], x * x]))
    starts = np.arange(0, len(x) - n + 1, h)
    return np.sqrt((c[starts + n] - c[starts]) / n)


def midi_of(f):
    return 69 + 12 * math.log2(f / 440.0)


def f0_fft(seg, guess, span=0.06, rel=0.97, hi=1.03):
    """Peak frequency near `guess` by zero-padded FFT with parabolic interpolation."""
    n = len(seg)
    N = 1 << int(math.ceil(math.log2(max(n * 4, 4096))))
    s = np.abs(np.fft.rfft(seg * np.hanning(n), N))
    hz = np.fft.rfftfreq(N, 1 / R)
    lo = np.searchsorted(hz, guess * rel); hi_i = np.searchsorted(hz, guess * hi)
    if hi_i - lo < 3:
        return None
    i = lo + int(np.argmax(s[lo:hi_i]))
    if i <= 0 or i >= len(s) - 1:
        return None
    a, b, c = np.log(s[i - 1:i + 2] + 1e-20)
    d = 0.5 * (a - c) / (a - 2 * b + c)
    return (i + d) * R / N


def find_notes(x, label):
    """Cut a recording into notes by silence. Returns list of dicts with start/end sample, midi, dyn."""
    env = envelope(x)
    if len(env) == 0:
        return []
    pk = env.max()
    if pk < 1e-4:
        return []
    thr = max(pk * 0.012, 1e-4)
    act = env > thr
    # merge gaps up to 0.18 s, drop blips under 0.2 s
    idx = np.where(act)[0]
    if len(idx) == 0:
        return []
    regions = []
    s = idx[0]; p = idx[0]
    for i in idx[1:]:
        if i - p > 18:
            regions.append((s, p)); s = i
        p = i
    regions.append((s, p))
    regions = [(a, b) for a, b in regions if b - a >= 20]
    dyn = 'ff' if '.ff.' in label else ('mf' if '.mf.' in label else ('pp' if '.pp.' in label else '?'))
    out = []
    for a, b in regions:
        e = env[a:b + 1]
        steady = np.median(e[len(e) // 3: max(len(e) // 3 + 1, 2 * len(e) // 3)])
        on = a + int(np.argmax(e > 0.012 * steady)) if (e > 0.012 * steady).any() else a
        off = b - int(np.argmax(e[::-1] > 0.012 * steady)) if (e[::-1] > 0.012 * steady).any() else b
        # steady window: middle 40% of the note, at least 0.25 s
        dur = (off - on) * HOP
        mid = 0.5 * (on + off) * HOP
        w = min(0.9, max(0.25, 0.45 * dur))
        t0 = max(on * HOP + 0.25 * (off - on) * HOP, mid - 0.5 * w)
        t1 = min(t0 + w, off * HOP)
        seg = x[int(t0 * R): int(t1 * R)]
        if len(seg) < int(0.2 * R):
            continue
        # pitch: autocorrelation-ish via FFT peak around strongest low partial
        N = 1 << 16
        sp = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), N))
        hz = np.fft.rfftfreq(N, 1 / R)
        band = (hz > 45) & (hz < 2500)
        fpk = hz[band][int(np.argmax(sp[band]))]
        # refine: search fundamental near fpk/k for k=1..5 where a peak exists (prefer the lowest strong one)
        f0 = None
        for k in range(1, 6):
            g = fpk / k
            if g < 45:
                break
            f = f0_fft(seg, g, rel=0.97, hi=1.03)
            if f is None:
                continue
            # check there is a real peak at f (not just skirt): compare to neighbours 5% away
            f0 = f
            # spectral peak at g itself
            lo = np.searchsorted(hz, g * 0.97); hi_i = np.searchsorted(hz, g * 1.03)
            if hi_i > lo and sp[lo:hi_i].max() > 0.08 * sp[band].max():
                f0 = f
                break
        if f0 is None or f0 < 40:
            continue
        out.append(dict(start=on * HOP, end=off * HOP, midi=int(round(midi_of(f0))), f0=f0, dyn=dyn, label=label))
    return out


def modulation_rate(vals, dt, lo=3.0, hi=9.0):
    """Strongest modulation in [lo, hi] Hz of a series sampled every dt seconds. Returns (rate, amplitude_pp)."""
    v = np.asarray(vals, dtype=np.float64)
    if len(v) < 12:
        return (0.0, 0.0)
    t = np.arange(len(v)) * dt
    # remove linear trend
    p = np.polyfit(t, v, 1)
    r = v - np.polyval(p, t)
    F = 1 << int(math.ceil(math.log2(max(len(r) * 8, 256))))
    s = np.abs(np.fft.rfft(r * np.hanning(len(r)), F)) * 2 / (np.hanning(len(r)).sum())
    fr = np.fft.rfftfreq(F, dt)
    m = (fr >= lo) & (fr <= hi)
    if not m.any():
        return (0.0, 0.0)
    i = int(np.argmax(s * m))
    amp = float(s[i])
    return (float(fr[i]), 2.0 * math.sqrt(2.0) * amp)


def note_metrics(x, t0, t1, f0_guess, midi=None, is_ours=False):
    env = envelope(x)
    a = int(t0 / HOP); b = min(len(env) - 1, int(t1 / HOP))
    e = env[a:b + 1]
    if len(e) < 20:
        return None
    steady = float(np.median(e[len(e) // 3: max(len(e) // 3 + 1, 2 * len(e) // 3)]))
    if steady <= 0:
        return None
    # attack: from first > 1% of steady to first >= 0.707*steady (-3 dB)
    on_rel = np.where(e > 0.012 * steady)[0]
    if len(on_rel) == 0:
        return None
    on = on_rel[0]
    up = np.where(e[on:] >= 0.7079 * steady)[0]
    atk_ms = float(up[0] * HOP * 1000.0) if len(up) else float('nan')
    # release: from last >= 0.7079*steady to first after it < 0.1*steady (-20 dB)
    cand = np.where(e >= 0.7079 * steady)[0]
    rel_ms = float('nan')
    if len(cand):
        lastpk = cand[-1]
        dn = np.where(e[lastpk:] < 0.1 * steady)[0]
        if len(dn):
            rel_ms = float(dn[0] * HOP * 1000.0)
    # steady segment for spectrum
    dur = (b - a) * HOP
    mid = 0.5 * (a + b) * HOP
    w = min(0.9, max(0.25, 0.45 * dur))
    s0 = max(t0 + 0.22 * dur, mid - 0.5 * w)
    s1 = min(s0 + w, t1 - 0.02)
    seg = x[int(s0 * R): int(s1 * R)]
    n = len(seg)
    if n < int(0.15 * R):
        return None
    N = 1 << int(math.ceil(math.log2(n * 2)))
    win = np.hanning(n)
    S = np.abs(np.fft.rfft(seg * win, N))
    hz = np.fft.rfftfreq(N, 1 / R)
    df = R / N
    # refine f0 on the steady part
    f0 = f0_fft(seg, f0_guess, rel=0.94, hi=1.06)
    if f0 is None or abs(1200 * math.log2(f0 / f0_guess)) > 120:
        f0 = f0_guess
    if is_ours and midi is not None:
        f0 = 440.0 * 2 ** ((midi - 69) / 12)
    h = []
    harm_edges = []
    for k in range(1, 13):
        fc = f0 * k
        if fc > 0.44 * R:
            h.append(0.0); harm_edges.append((fc * 0.97, fc * 1.03)); continue
        lo = int(fc * 0.98 / df); hi_i = int(fc * 1.02 / df) + 1
        v = float(S[max(1, lo):hi_i].max()) if hi_i > max(1, lo) else 0.0
        h.append(v); harm_edges.append((fc * 0.975, fc * 1.025))
    h = np.array(h)
    kmax = int(np.argmax(h[:max(1, sum(1 for k in range(1, 13) if f0 * k < 0.44 * R))]))
    hmax = h[kmax] + 1e-20
    hdb = [round(float(20 * np.log10(v / hmax + 1e-12)), 1) if v > 0 else -120.0 for v in h]
    # noise between partials: bins from 1.5*f0 to 16 kHz not within +-2.5% of any harmonic
    P = S * S
    lo_f = 1.5 * f0; hi_f = min(16000.0, 0.44 * R)
    m = (hz >= lo_f) & (hz <= hi_f)
    for k in range(1, 13):
        fc = f0 * k
        m &= ~((hz >= fc * 0.975) & (hz <= fc * 1.025))
    noise = float(P[m].sum())
    harm = float(sum(P[(hz >= e0) & (hz <= e1)].sum() for e0, e1 in harm_edges))
    noise_db = round(10 * math.log10((noise + 1e-30) / (harm + 1e-30)), 1)
    # centroid & rms
    C = S * S
    cm = (hz > 20) & (hz <= 16000)
    cen = float((hz[cm] * C[cm]).sum() / (C[cm].sum() + 1e-30))
    rms = 10 * math.log10(float(np.mean(seg * seg)) + 1e-20)
    # vibrato: from the envelope and the pitch track in the steady part
    dt = HOP
    ea = e[int((s0 - t0) / HOP): int((s1 - t0) / HOP) + 1]
    vib_rate = vib_amp = vib_cents = 0.0
    if len(ea) >= 16:
        edb = 20 * np.log10(ea + 1e-9)
        r_a, a_a = modulation_rate(edb, dt)
        # pitch track: 5 ms hop, 30 ms windows, Harris-ish via FFT peak near f0
        hop = int(0.005 * R); wn = int(0.03 * R)
        pts = []
        for p in range(0, max(1, len(seg) - wn), hop):
            f = f0_fft(seg[p:p + wn], f0, rel=0.90, hi=1.10)
            if f is not None and f > 0:
                pts.append(1200 * math.log2(f / f0))
        if len(pts) >= 16:
            r_p, a_p = modulation_rate(pts, 0.005)
            # pick the rate with the stronger evidence; report pitch and amp at their own peaks if within 2..10 Hz
            if 3.0 <= r_a <= 9.0:
                vib_rate = r_a; vib_amp = a_a
            if 3.0 <= r_p <= 9.0 and (vib_cents == 0.0 or a_p > 0.5 * (vib_amp * 6.0)):
                vib_cents = a_p
                if vib_rate == 0.0:
                    vib_rate = r_p
    return dict(atk_ms=round(atk_ms, 0), rel_ms=round(rel_ms, 0), strong=kmax + 1, partials=hdb,
                noise_db=noise_db, vib_hz=round(vib_rate, 2), vib_amp_db=round(vib_amp, 2),
                vib_cents=round(vib_cents, 1), cen_hz=int(cen), rms=round(rms, 1))


def fmt(tag, midi, dyn, m, partials_n=8):
    if m is None:
        return f'{tag:<6} {midi:>3} {dyn:<3} (no metrics)'
    p = ' '.join(f'{v:6.1f}' for v in m['partials'][:partials_n])
    return (f"{tag:<6} {midi:>3} {dyn:<3} atk {m['atk_ms']:>5.0f} rel {m['rel_ms']:>5.0f} "
            f"strong h{m['strong']:<2} noise {m['noise_db']:>6.1f} vib {m['vib_hz']:>4.1f}Hz {m['vib_amp_db']:>4.1f}dB/{m['vib_cents']:>5.1f}c "
            f"cen {m['cen_hz']:>5} rms {m['rms']:>6.1f} | h1..{partials_n}: {p}")


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__); return 2
    inst = args[0]
    ours = None; notes_path = None; midis = [48, 60, 72]; as_json = '--json' in args
    i = 1
    while i < len(args):
        if args[i] == '--ours': ours = args[i + 1]; i += 2
        elif args[i] == '--notes': notes_path = args[i + 1]; i += 2
        elif args[i] == '--midis': midis = [int(float(v)) for v in args[i + 1].split(',')]; i += 2
        else: i += 1
    res = {'real': [], 'ours': []}
    prefixes = FAMILIES.get(inst, [inst + '-'])
    for fn in sorted(os.listdir(REFDIR)):
        if not fn.endswith('.aiff') or not any(fn.startswith(p) for p in prefixes):
            continue
        x = load_mono(os.path.join(REFDIR, fn))
        for nt in find_notes(x, fn):
            x0 = x[int(nt['start'] * R): int(nt['end'] * R)]
            m = note_metrics(x0, 0.0, len(x0) / R, nt['f0'], is_ours=False)
            if m is None:
                continue
            row = dict(file=fn, midi=nt['midi'], dyn=nt['dyn'], sec=round(nt['end'] - nt['start'], 2), **m)
            res['real'].append(row)
            if not as_json:
                print(fmt('real', row['midi'], row['dyn'], row, 12), '|', fn)
    if ours:
        x = load_mono(ours)
        if notes_path:
            notes = json.load(open(notes_path))
            slots = [(v[0], v[0] + v[1], v[2], v[3]) for v in notes]
        else:
            slots = []
            k = 0
            for m in midis:
                for vel in (0.3, 0.9):
                    slots.append((k * 4.0, (k + 1) * 4.0, m, vel)); k += 1
        for t0, t1, midi, vel in slots:
            seg = x[int(t0 * R): min(len(x), int(t1 * R))]
            if len(seg) < R // 2:
                continue
            f0 = 440.0 * 2 ** ((midi - 69) / 12)
            m = note_metrics(seg, 0.0, len(seg) / R, f0, midi=midi, is_ours=True)
            if m is None:
                continue
            row = dict(midi=midi, vel=vel, **m)
            res['ours'].append(row)
            if not as_json:
                print(fmt('ours', midi, f'{vel:.1f}', row, 12))
    if as_json:
        print(json.dumps(res))
    return 0


if __name__ == '__main__':
    sys.exit(main())
