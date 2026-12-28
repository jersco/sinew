"""ear.py: what a piece asks of the ear, as numbers, from its notes alone (no sound).
  python3 ear.py SCORE.json|FILE.mid ...        a Sinew score or a MIDI file
Notes are (start, length, midi, velocity, voice), in seconds. Compare with TARGETS in the skill `composing`."""
import sys,json,math
import numpy as np
PLUCKED={'frame','taiko','brushes'}   # no pitch
def from_score(p):
    d=json.load(open(p)); out=[]; t0=0
    for s in d['scenes']:
        b=60/s['bpm']
        for q in s['parts']:
            if q['instrument'] in PLUCKED: continue
            out+=[(t0+n[0]*b,n[1]*b,n[2],n[3],q['instrument']) for n in q['notes']]
        t0+=s['bars']*s['beats_per_bar']*b
    return sorted(out)
def from_midi(p):
    import mido; m=mido.MidiFile(p); out=[]; t=0; on={}
    for e in m:
        t+=e.time
        if e.type=='note_on' and e.velocity: on[(e.channel,e.note)]=(t,e.velocity)
        elif e.type in('note_off','note_on') and (e.channel,e.note) in on:
            a,v=on.pop((e.channel,e.note)); out.append((a,max(t-a,.02),e.note,v/127,e.channel))
    return sorted(out)
def rough_pair(f1,f2,a1,a2):          # Plomp-Levelt, Sethares' fit
    if f1>f2: f1,f2,a1,a2=f2,f1,a2,a1
    s=.24/(.021*f1+19); d=(f2-f1)*s; return min(a1,a2)*(math.exp(-3.5*d)-math.exp(-5.75*d))
_c={}
def rough(a,b):
    k=(a,b)
    if k not in _c:
        fa,fb=(440*2**((x-69)/12) for x in k); _c[k]=sum(rough_pair(fa*i,fb*j,.8**i,.8**j) for i in range(1,7) for j in range(1,7))
    return _c[k]
def top(notes):
    """the tune as heard: the highest sounding note at each new start, ties left out"""
    out=[]; g={}
    for n in notes: g.setdefault(round(n[0],2),[]).append(n)
    for t in sorted(g):
        n=max(g[t],key=lambda n:n[2])
        if any(m[0]<t-.02 and m[0]+m[1]>t+.05 and m[2]>n[2] for m in notes if m[0]>t-8 and m[0]<=t): continue
        out.append(n)
    return out
def look(notes):
    end=max(n[0]+n[1] for n in notes); st=np.arange(.05,end,.1); r=[];clash=[];low=[];poly=[]; quiet=0
    for t in st:
        s=sorted({n[2] for n in notes if n[0]<=t<n[0]+n[1]})
        poly.append(len(s)); quiet+=not s
        if len(s)<2: r.append(0); clash.append(0); low.append(0); continue
        r.append(sum(rough(a,b) for i,a in enumerate(s) for b in s[i+1:])); clash.append(any((b-a) in(1,13) for i,a in enumerate(s) for b in s[i+1:]))
        low.append(s[0]<48 and s[1]-s[0]<7 and s[1]<55)
    tune=top(notes); iv=[b[2]-a[2] for a,b in zip(tune,tune[1:]) if b[0]-a[0]<2.5]; mv=[abs(i) for i in iv if i]
    leaps=[(a,b) for a,b in zip(iv,iv[1:]) if abs(a)>=5]; back=np.mean([a*b<=0 and abs(b)<=4 for a,b in leaps]) if leaps else 1
    pat=[(iv[i],iv[i+1],iv[i+2]) for i in range(len(iv)-2)]; rep=1-len(set(pat))/len(pat) if pat else 0
    pc=np.zeros(12); 
    for n in notes: pc[n[2]%12]+=n[1]
    best=max((np.sum([pc[(k+i)%12] for i in (0,2,3,5,7,8,10)])/pc.sum()) for k in range(12))
    on=sorted({round(n[0],2) for n in notes}); gap=np.diff(on)
    return dict(seconds=round(end),rough=round(float(np.mean(r)),3),rough_p95=round(float(np.percentile(r,95)),2),semitone_time=round(float(np.mean(clash)),3),mud_time=round(float(np.mean(low)),3),voices=round(float(np.mean(poly)),1),
      starts_per_s=round(len(on)/end,2),longest_gap=round(float(gap.max()),1) if len(gap) else 0,steps=round(float(np.mean([m<=2 for m in mv])),2) if mv else 0,leaps=round(float(np.mean([m>=7 for m in mv])),2) if mv else 0,leap_back=round(float(back),2),
      tune_range=int(max(n[2] for n in tune)-min(n[2] for n in tune)),tune_mid=int(np.median([n[2] for n in tune])),motif_again=round(float(rep),2),in_scale=round(float(best),2),tune_notes=len(tune))
def load(p): return from_score(p) if p.endswith('.json') else from_midi(p)
if __name__=='__main__':
    for p in sys.argv[1:]: print(p.split('/')[-1],json.dumps(look(load(p))))
