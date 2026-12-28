"""song.py: small tools to write music by hand: names to numbers, smooth chord voicing, a flowing accompaniment, rubato, and a mix.
Beats in, seconds out. A voice is a list of (beat, beats, midi, velocity)."""
import json,subprocess,os,wave
import numpy as np
R=48000; PC=dict(C=0,D=2,E=4,F=5,G=7,A=9,B=11)
def m(s):                                   # 'C#4' 'Bb1' -> midi
    p=PC[s[0]]; i=1
    while s[i] in '#b': p+=1 if s[i]=='#' else -1; i+=1
    return p+12*(int(s[i:])+1)
def tune(text,start=0,vel=.6,up=0):
    """'A4:1.5 Bb4:.5 | -:1' note:beats; '-' is a rest, '|' only for reading; '!' after a note leans on it"""
    out=[]; b=start
    for w in text.replace('|',' ').split():
        n,l=w.split(':'); l=float(l); a=.08 if n.endswith('!') else 0; n=n.rstrip('!')
        if n!='-': out.append((b,l,m(n)+up,vel+a))
        b+=l
    return out
def shape(v,peak,amount=.14):
    """louder towards the top of the line and the peak beat, softer to the ends of the phrase"""
    lo=min(n[2] for n in v); hi=max(n[2] for n in v); L=max(n[0]+n[1] for n in v)-v[0][0]
    return [(b,l,p,float(np.clip(x+amount*((p-lo)/max(1,hi-lo)-.5)+amount*(.5-min(1,abs(b-peak)/(L*.6))),.12,.95))) for b,l,p,x in v]
def voice(chords,lo,hi,n=3):
    """n upper notes for each chord, each chord as near to the last as it can be; the third is always there"""
    from itertools import combinations; out=[]; last=None
    for root,kind in chords:
        r=PC[root[0]]+root.count('#')-root[1:].count('b'); tones=[(r+i)%12 for i in kind]; pool=[p for p in range(lo,hi+1) if p%12 in tones]; best=None
        for c in combinations(pool,n):
            if min(b-a for a,b in zip(c,c[1:]))<3 or tones[1] not in [p%12 for p in c]: continue
            cost=(sum(abs(a-b) for a,b in zip(c,last)) if last else abs(np.mean(c)-(lo+hi)/2))+.4*(3-len({p%12 for p in c}))*3
            if best is None or cost<best[0]: best=(cost,c)
        out.append(best[1]); last=best[1]
    return out
MIN,MAJ,DOM,DIM=(0,3,7),(0,4,7),(0,4,7,10),(0,3,6)
def clock(bpm,slow,rng=None,drift=.012):
    """beat -> second. `slow`: list of (from_beat, to_beat, how much slower at the end): a breath at a phrase's end"""
    B=np.arange(0,2000,.05); r=np.ones(len(B))
    for a,b,k in slow: q=(B>=a)&(B<b); r[q]*=1+k*((B[q]-a)/(b-a))**1.5
    r*=1+drift*np.sin(B*.37)+drift*.6*np.sin(B*.91+1); T=np.concatenate([[0],np.cumsum(r*.05*60/bpm)])[:-1]; return lambda b: float(np.interp(b,B,T))
def seconds(v,at,rng,loose=.007): return [(max(0,at(b)+float(rng.normal(0,loose))),at(b+l)-at(b),p,x) for b,l,p,x in v]
def load(p):
    with wave.open(p) as w: n,c,k=w.getnframes(),w.getnchannels(),w.getsampwidth(); d=w.readframes(n)
    a=np.frombuffer(d,np.uint8).reshape(-1,k); q=np.zeros((len(a),4),np.uint8); q[:,4-k:]=a; return (q.view('<i4')[:,0]/2**31).reshape(-1,c)
def save(p,x):
    with wave.open(p,'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(R); w.writeframes((np.clip(x,-1,1)*32767).astype('<i2').tobytes())
def fft_conv(x,h): n=1<<int(np.ceil(np.log2(len(x)+len(h)))); return np.fft.irfft(np.fft.rfft(x,n)*np.fft.rfft(h,n),n)[:len(x)+len(h)-1]
def hall(seconds_=3.2,seed=5,pre=.022):
    """a stone room: early echoes, then a tail whose top dies first"""
    r=np.random.default_rng(seed); n=int(seconds_*1.25*R); t=np.arange(n)/R; out=[]; f=np.fft.rfftfreq(n,1/R)
    for ch in range(2):
        h=np.zeros(n)
        for lo,hi,T in ((90,300,1.0),(300,1200,.95),(1200,3500,.6),(3500,9000,.3)):
            s=np.fft.rfft(r.normal(size=n)); s*=np.exp(-.5*((np.log(f+1)-np.log((lo*hi)**.5))/(np.log(hi/lo)*.55))**2); b=np.fft.irfft(s,n); h+=b/np.sqrt((b**2).mean())*np.exp(-6.9*t/(seconds_*T))*(1-np.exp(-t/.02))*{90:.7,300:1,1200:.6,3500:.25}[lo]
        for _ in range(9): h[int(r.uniform(.006,.06)*R)]+=r.choice([-1,1])*r.uniform(8,20)
        out.append(np.concatenate([np.zeros(int(pre*R)),h/np.sqrt((h**2).sum())]))
    return out
def level(x):                                # loudness of the parts that sound
    f=R//10; e=np.sqrt((x[:len(x)//f*f].reshape(-1,f)**2).mean(1)); e=e[e>e.max()*.1]; return float(np.sqrt((e**2).mean()))
def mix(parts,out,wet=.3,room=3.2,peak=.89,air=3.5):
    """parts: (samples, loudness dB, pan -1..1, send to the room 0..1)"""
    n=max(len(p[0]) for p in parts)+int(room*R); dry=np.zeros((n,2)); send=np.zeros((n,2))
    for x,db,pan,s in parts:
        if x.ndim==1: x=np.stack([x,x],1)
        if x.shape[1]==1: x=np.repeat(x,2,1)
        g=10**(db/20)/level(x.mean(1)); a=(pan+1)*np.pi/4; y=x*g*np.array([np.cos(a),np.sin(a)])*2**.5; dry[:len(y)]+=y; send[:len(y)]+=y*s
    h=hall(room); w=np.stack([fft_conv(send[:,c],h[c])[:n] for c in(0,1)],1); y=dry+w*wet; f=np.fft.rfftfreq(n,1/R); y=np.stack([np.fft.irfft(np.fft.rfft(y[:,c])*(1+(10**(air/20)-1)/(1+(1300/np.maximum(f,1))**2))*np.clip((f-12)/14,0,1),n) for c in(0,1)],1); e=np.abs(y).max(1); last=np.nonzero(e>e.max()*10**(-62/20))[0][-1]+1; y=y[:last]; k=min(R//2,last); y[-k:]*=np.linspace(1,0,k)[:,None]**2; save(out,y*peak/np.abs(y).max())
def piano(notes,cli,tmp,felt=.6,pedal=.6,seed=3):
    end=max(n[0]+n[1] for n in notes); s=dict(title='x',subtitle='',seed=seed,room=dict(size=.3,damp=.5,wet=0),scenes=[dict(name='a',about='',color='8fa3c4',bpm=60,beats_per_bar=4,bars=int(end//4)+2,parts=[dict(instrument='piano',gain=1,pan=0,controls=dict(felt=[[0,felt]],pedal=[[0,pedal]]),notes=[[round(a,4),round(l,4),p,round(v,3)] for a,l,p,v in sorted(notes)])])])
    os.makedirs(tmp,exist_ok=True); json.dump(s,open(tmp+'/s.json','w')); subprocess.run([cli,'render',tmp+'/s.json','-o',tmp],check=True,capture_output=True); return load(tmp+'/mix.wav')
def held(notes,body,cli,tmp,flags=(),skip=1.0,attack=.09,release=.14,swell=.12):
    """a bowed or blown line, joined: each note is played long, its slow recorded swell is skipped, and our own soft start,
    gentle belly and release are put on; neighbours cross over, as under one bow. `attack` in seconds."""
    os.makedirs(tmp,exist_ok=True); notes=sorted(notes); at=[]; t=.05
    for a,l,p,v in notes: at.append(t); t+=skip+l+release+.3
    json.dump([[round(q,4),round(skip+l+release+.1,4),p,round(v,3)] for q,(a,l,p,v) in zip(at,notes)],open(tmp+'/n.json','w')); subprocess.run([cli,'tune',body,tmp+'/n.json','-o',tmp+'/h.wav',*flags],check=True,capture_output=True); x=load(tmp+'/h.wav').mean(1)
    out=np.zeros(int((notes[-1][0]+notes[-1][1]+release+.2)*R)); before=-9
    for q,(a,l,p,v) in zip(at,notes):
        joined=a-before<.12; before=a+l; k=attack*(.6 if joined else 1.25); n=int((l+release)*R); s=x[int((q+skip)*R):][:n]; n=len(s); u=np.arange(n)/R
        e=np.sin(np.pi/2*np.clip(u/k,0,1))**2*np.cos(np.pi/2*np.clip((u-l)/release,0,1))**2*(1-swell+swell*np.sin(np.pi*np.clip(u/l,0,1))); i=int(a*R); out[i:i+n]+=s*e
    return out
def struck(notes,body,cli,tmp,flags=()):
    os.makedirs(tmp,exist_ok=True); json.dump([[round(a,4),round(l,4),p,round(v,3)] for a,l,p,v in sorted(notes)],open(tmp+'/n.json','w')); subprocess.run([cli,'tune',body,tmp+'/n.json','-o',tmp+'/h.wav',*flags],check=True,capture_output=True); return load(tmp+'/h.wav')
def ens(kind,notes,cli,tmp,attack=.25,release=.35,pan=0.,args=(),spread=0.):
    """Bloodshot's players (MIT, Anomaly): bow, sing (args: vowel, vowel), brass (args: interval, grit), drum. Notes in seconds."""
    os.makedirs(tmp,exist_ok=True); L=[]; mid=np.mean([n[2] for n in notes])
    for a,l,p,v in sorted(notes):
        k=min(attack,l*.5); L.append(' '.join(map(str,[kind,round(a,4),round(a+k,4),round(a+max(l,k+.01),4),round(a+l+release,4),round(440*2**((p-69)/12),4),round(-20+24*(v-.6),2),round(float(np.clip(pan+spread*(p-mid)/12,-1,1)),2),*args])))
    open(tmp+'/e.txt','w').write('\n'.join(L)+'\n'); end=max(n[0]+n[1] for n in notes)+release+1
    subprocess.run([cli,tmp+'/e.txt',str(end),tmp+'/e.f32'],check=True,capture_output=True); return np.fromfile(tmp+'/e.f32','<f4').reshape(-1,2).astype(float)
_EVEN={}
def even(part,vowels,pitches,cli,tmp,bright=.6):
    """dB to add at each pitch so that a line stays level: a note on the vowel's own resonance jumps out, and a singer would not let it"""
    new=[p for p in sorted(set(pitches)) if (part,vowels[0],p) not in _EVEN]
    if new:
        os.makedirs(tmp,exist_ok=True); open(tmp+'/v.txt','w').write('\n'.join(f'line {part} {vowels[0]} {vowels[0]} 0 {900+p} 0 .27 {bright} 5.2 14 .1 .1 {i*1.2+.05:.3f} {440*2**((p-69)/12):.3f} -20 {i*1.2+1.05:.3f}' for i,p in enumerate(new))+'\n'); subprocess.run([cli,tmp+'/v.txt',str(len(new)*1.2+1),tmp+'/v.f32'],check=True,capture_output=True); x=np.fromfile(tmp+'/v.f32','<f4').reshape(-1,2).mean(1).astype(float)
        for i,p in enumerate(new): _EVEN[(part,vowels[0],p)]=20*np.log10(np.sqrt((x[int((i*1.2+.3)*R):int((i*1.2+.95)*R)]**2).mean()))
    return {p:float(np.clip(-41-_EVEN[(part,vowels[0],p)],-14,14)) for p in set(pitches)}
def choir(part,notes,cli,tmp,vowels=('o','o'),n=7,attack=.28,release=.55,seed=1,width=.8,breath=.27,bright=.6,lead=11.,vib=(16,34),cents=11):
    """a section (part S A T B): each singer carries every phrase on one breath, gliding from note to note (Bloodshot's voice, our
    `line`). One singer leads from the middle, `lead` dB over each of the others, who stand to the sides with their own pitch, vibrato
    and timing: equal voices on a pure vowel would beat like a wobble. Notes in seconds; a rest over .12 s is a new breath."""
    os.makedirs(tmp,exist_ok=True); rng=np.random.default_rng(seed*97+ord(part)); ph=[]; end=-9
    for a,l,p,v in sorted(notes):
        if a-end>.12: ph.append([])
        ph[-1].append((a,l,p,v)); end=a+l
    who=[dict(c=0 if i==0 else c,pan=0 if i==0 else q,g=0 if i==0 else -lead,vh=rng.uniform(4.7,6.),vc=vib[0] if i==0 else rng.uniform(*vib),sd=int(rng.integers(1,1<<30)),late=0 if i==0 else abs(rng.normal(0,.016)),br=bright+rng.uniform(-.07,.07)) for i,(c,q) in enumerate(zip([0,*rng.permutation(np.linspace(-cents,cents,n-1))],[0,*np.linspace(-width,width,n-1)]))]; L=[]; ev=even(part,vowels,[n[2] for n in notes],cli,tmp,bright)
    for g in ph:
        for w in who:
            t=[max(0,a+w['late']+(rng.normal(0,.010) if i else 0)) for i,(a,l,p,v) in enumerate(g)]; e=g[-1][0]+g[-1][1]+rng.normal(0,.03)
            L.append(' '.join(map(str,['line',part,vowels[0],vowels[1],round(w['pan'],2),w['sd']+int(g[0][0]*1000),round(w['c'],1),breath,round(w['br'],2),round(w['vh'],2),round(w['vc'],1),attack,release]+[y for q,(a,l,p,v) in zip(t,g) for y in (round(q,4),round(440*2**((p-69)/12),3),round(-20+24*(v-.6)+w['g']+ev[p],2))]+[round(max(e,t[-1]+.1),4)])))
    open(tmp+'/e.txt','w').write('\n'.join(L)+'\n'); subprocess.run([cli,tmp+'/e.txt',str(end+release+1),tmp+'/e.f32'],check=True,capture_output=True); return np.fromfile(tmp+'/e.f32','<f4').reshape(-1,2).astype(float)
