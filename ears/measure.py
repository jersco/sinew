"""measure.py CLIP... [--notes notes.json] [--json]: what can be counted in a sound. Needs numpy and ffmpeg.
notes.json: [[seconds, seconds long, midi, velocity], ...]; then each note's pitch and start are checked too."""
import sys,json,re,subprocess,math,concurrent.futures as c
import numpy as np
R=48000
def load(f):
    b=subprocess.run(['ffmpeg','-v','error','-i',f,'-f','f32le','-ac','2','-ar',str(R),'-'],capture_output=True,check=True).stdout
    return np.frombuffer(b,np.float32).reshape(-1,2).astype(np.float64)
def loudness(f):
    e=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',f,'-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr.split('Summary:')[-1]
    g=lambda k:(lambda m:float(m[1]) if m else None)(re.search(k+r':\s+(-?[\d.]+)',e))
    return {'lufs':g('I'),'range_lu':g('LRA'),'true_peak_db':g('Peak')}
def frames(x,n,h):
    if len(x)<n: x=np.pad(x,(0,n-len(x)))
    return np.lib.stride_tricks.sliding_window_view(x,n)[::h]
def onsets(x):
    s=np.log1p(200*np.abs(np.fft.rfft(frames(x,1024,480)*np.hanning(1024),axis=1)))
    d=np.maximum(np.diff(s,axis=0),0).mean(1); w=15; p=np.pad(d,w,'edge')
    t=np.array([np.median(p[i:i+2*w+1]) for i in range(len(d))]); m=max(d.max()*.12,1e-6)
    return [i*.01 for i in range(1,len(d)-1) if d[i]>t[i]+m and d[i]>=d[max(0,i-5):i+6].max()]
def pitch_error(x,at,length,midi):
    """Cents between the note asked for and the strongest nearby partials 1 to 4. None when it is not to be found."""
    a=int((at+.06)*R); y=x[a:a+int(min(max(length,.25),1.0)*R)]
    if len(y)<R//8: return None
    n=1<<18; s=np.abs(np.fft.rfft(y*np.hanning(len(y)),n)); f0=440*2**((midi-69)/12); got=[]; top=s.max()
    for k in (1,2,3,4):
        lo,hi=[int(f0*k*2**(q/12)*n/R) for q in (-.6,.6)]
        if hi+2>=len(s): break
        i=lo+int(s[lo:hi+1].argmax())
        if i in (lo,hi) or s[i]<top*.02: continue
        l=np.log(s[i-1:i+2]+1e-20); i+=.5*(l[0]-l[2])/(l[0]-2*l[1]+l[2]); got.append((s[int(i)],1200*math.log2(i*R/n/(f0*k)),k))
    if not got: return None
    return round(got[0][1] if got[0][2]==1 else max(got)[1],1)
def measure(f,notes=None):
    x=load(f); m=x.mean(1); o={'file':f,'seconds':round(len(x)/R,2)}
    if not np.isfinite(x).all(): return {**o,'BROKEN':'NaN or infinite samples'}
    o.update(loudness(f)); pk=np.abs(x).max()
    if pk<1e-5: return {**o,'BROKEN':'silent'}
    o['clipped_samples']=int((np.abs(x)>=.9999).sum()); o['dc']=round(float(np.abs(x.mean(0)).max()),5)
    # A click: a jump far outside what is going on in the 10 ms about it.
    j=np.abs(np.diff(m,2)); w=480; q=len(j)//w; b=j[:q*w].reshape(q,w); rms=np.sqrt((b**2).mean(1))+1e-5
    o['clicks']=[round(i*w/R,2) for i in np.where(b.max(1)>rms*14)[0]][:12]
    e=np.sqrt((frames(m,2400,2400)**2).mean(1)); o['silent_share']=round(float((e<pk*.001).mean()),3); o['end_db']=round(20*math.log10(np.abs(x[-480:]).max()+1e-9),1)
    s=(np.abs(np.fft.rfft(frames(m,4096,2048)*np.hanning(4096),axis=1))**2); hz=np.fft.rfftfreq(4096,1/R); t=s.sum(0)+1e-20
    o['centroid_hz']=int((hz*t).sum()/t.sum()); o['bands_pct']={k:round(100*float(t[(hz>=a)&(hz<z)].sum()/t.sum()),1) for k,a,z in (('sub<60',0,60),('low<250',60,250),('mid<2k',250,2000),('high<6k',2000,6000),('air',6000,24001))}
    l,r=x.T; o['stereo_correlation']=round(float((l*r).sum()/(math.sqrt((l*l).sum()*(r*r).sum())+1e-12)),2)
    on=onsets(m); o['onsets']=len(on); gaps=np.diff(on); o['onsets_per_second']=round(len(on)/o['seconds'],2)
    if notes:
        n=[v for v in notes if v[0]<o['seconds']]; er=[(v,pitch_error(m,*v[:3])) for v in n]; g=[abs(z) for _,z in er if z is not None]
        o['notes']={'asked':len(n),'pitch_found':len(g),'cents_median':round(float(np.median(g)),1) if g else None,'cents_worst':max(g) if g else None,
            'off_over_12_cents':[[v[0],v[2],z] for v,z in er if z is not None and abs(z)>12][:12],
            'starts_heard':sum(any(abs(v[0]-t)<.05 for t in on) for v in n)}
    return o
if __name__=='__main__':
    a=sys.argv[1:]; N=json.load(open(a[a.index('--notes')+1])) if '--notes' in a else None
    fs=[v for i,v in enumerate(a) if not v.startswith('--') and (i==0 or a[i-1]!='--notes')]
    with c.ProcessPoolExecutor(6) as p: r=list(p.map(measure,fs,[N]*len(fs)))
    print('\n'.join(json.dumps(v) for v in r))
