import sys, wave, zipfile, json, io, os
import numpy as np

def read_wav_bytes(data):
    w = wave.open(io.BytesIO(data), 'rb')
    n, ch, sw, sr = w.getnframes(), w.getnchannels(), w.getsampwidth(), w.getframerate()
    raw = w.readframes(n); w.close()
    if sw == 3:
        b = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3).astype(np.int32)
        v = b[:, 0] | (b[:, 1] << 8) | (b[:, 2] << 16)
        v = np.where(v >= 0x800000, v - 0x1000000, v).astype(np.float64) / 8388608.0
    elif sw == 2:
        v = np.frombuffer(raw, dtype='<i2').astype(np.float64) / 32768.0
    else:
        raise Exception('width ' + str(sw))
    return v.reshape(-1, ch), sr, sw

def wav_chunks(data):
    tags=[('RIFF', int.from_bytes(data[4:8],'little'))]; i=12
    while i+8 <= len(data):
        tag=data[i:i+4].decode('ascii','replace'); size=int.from_bytes(data[i+4:i+8],'little'); tags.append((tag,size)); i += 8 + size + (size&1)
    return tags

root='/private/var/folders/dd/dycw8nxd101dlvgrrt9ppwz40000gn/T/opencode'
for label in ['after','before']:
    loop_path=os.path.join(root, f'{label}_loop.wav')
    zip_path=os.path.join(root, f'{label}_loop_stems.zip')
    data=open(loop_path,'rb').read()
    loop, sr, sw = read_wav_bytes(data)
    tags=wav_chunks(data)
    print(f'== {label}: loop {loop.shape} sr={sr} bits={sw*8} chunks={[t for t,_ in tags]}')
    with zipfile.ZipFile(zip_path) as z:
        names=z.namelist()
        stems=[]; stem_names=[]; maxframes=None; all_sr=set()
        for n in names:
            if n.endswith('.wav'):
                s, ssr, ssw = read_wav_bytes(z.read(n)); stems.append(s); stem_names.append(n.split('/')[-1]); all_sr.add((ssr,ssw))
                maxframes=s.shape[0] if maxframes is None else maxframes
        print('   stems', len(stems), stem_names, 'frames', maxframes, 'sr/width', all_sr)
        lo_json=json.loads(z.read([n for n in names if n.endswith('loop.json')][0]))
        print('   loop.json frames', lo_json.get('frames'), 'seconds', lo_json.get('loop_end_seconds'))
    if all(s.shape == loop.shape for s in stems):
        total=np.sum(stems, axis=0)
        diff=np.abs(total-loop)
        print(f'   SUM(stems) vs loop: max abs diff {diff.max():.3e} ({20*np.log10(diff.max()+1e-20):.1f} dBFS), rms diff {np.sqrt(np.mean(diff**2)):.3e}, peak loop {np.abs(loop).max():.6f}, peak sum {np.abs(total).max():.6f}')
    else:
        print('   shape mismatch', [s.shape for s in stems], loop.shape)
    # seam check on loop and each stem
    def seam(name, x):
        n=x.shape[0]
        d=np.abs(np.diff(x, axis=0))
        wrap=np.abs(x[0]-x[-1])
        # adjacent diffs in 5 ms around the seam (end + start)
        k=int(0.005*sr)
        near=np.concatenate([d[-k:], d[:k]], axis=0)
        p999=np.percentile(d, 99.9, axis=0)
        print(f'   seam {name:22s} jump L/R {wrap[0]:.6f}/{wrap[1]:.6f} ({20*np.log10(wrap.max()+1e-20):.1f} dBFS) | max adj diff {d.max():.6f} (at frame {int(np.argmax(d.max(axis=1)))}), p99.9 {p999.max():.6f} | max near seam {near.max():.6f} | jump/max_adj {wrap.max()/(d.max()+1e-20):.3f}')
    seam('loop', loop)
    for n,s in zip(stem_names, stems): seam(n, s)
