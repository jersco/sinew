"""like.py REAL.wav [OURS.wav] [--midi N]: how one real note starts, sounds and dies, and how near ours comes.
Prints for each: midi heard, ms to -3 dB, level over time, bands (dB, against the note's loudest 100 ms) in five windows,
partials 1-12 against the strongest, energy between partials, vibrato (Hz, cents, dB). With two files, `far` is one number:
the mean band difference in dB over the windows (under 5 is close, over 10 is another instrument).
like.py --pitches  writes the pitch heard into real/SOURCES.json (library names are often an octave off)."""
import sys,os,json; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H+'/../ears'); from measure import *
B=[40,100,200,400,800,1600,3200,6400,12800]; WIN=[(0,.02),(.02,.08),(.08,.25),(.25,.8),(.8,2.)]
def cut(y):
    k=np.sqrt(np.convolve(y**2,np.ones(240)/240,'same')); on=int(np.argmax(k>k.max()*.05)); return y[max(0,on-48):]
def f0(y):
    k=np.sqrt(np.convolve(y**2,np.ones(2400)/2400,'same')); a=int(k.argmax()); s=y[a:a+R//2]
    if len(s)<R//8: return 0,0
    s=s-s.mean(); n=1<<17; c=np.fft.irfft(np.abs(np.fft.rfft(s*np.hanning(len(s)),n))**2)[:R//25]
    w=np.fft.irfft(np.abs(np.fft.rfft(np.hanning(len(s)),n))**2)[:R//25]; c=c/c[0]/(w/w[0]); lo=R//4200; d=np.argmax(c<.3)
    if d==0: return 0,0
    d=max(d,lo); m=c[d:].max(); i=d+int(np.argmax(c[d:]>m*.93))
    while i+1<len(c)-1 and c[i+1]>c[i]: i+=1
    p,q,r=c[i-1:i+2]; return R/(i+(p-r)/(2*(p-2*q+r)+1e-12)),float(m)
def pw(y,a,b):
    s=y[int(a*R):int(b*R)]
    if len(s)<64: return None,None
    w=np.hanning(len(s)); n=max(1<<15,len(s)); return np.fft.rfftfreq(n,1/R),np.abs(np.fft.rfft(s*w,n))**2/(w**2).sum()/n
def look(f,midi=None):
    y=cut(load(f).mean(1)); hz,conf=f0(y)
    if midi: hz,conf=440*2**((midi-69)/12),1
    e=np.sqrt(np.convolve(y**2,np.ones(96)/96,'same')); top=e[:int(.6*R)].max(); rise=round(float(np.argmax(e>top*.707))/48,1)
    ref=max(np.mean(y[i:i+4800]**2) for i in range(0,max(1,min(len(y),R)-4800),1200)); db=lambda v:float(10*np.log10(v/ref+1e-12)); o={'seconds':round(len(y)/R,2)}
    o['midi']=round(69+12*np.log2(hz/440),2) if conf>.6 and hz else None; o['rise_ms']=rise
    o['level']=[round(db(np.mean(y[int(t*R):int(t*R)+4800]**2))) if len(y)>int(t*R)+4800 else None for t in (.1,.25,.5,1,2,3)]
    o['bands']=[]
    for a,b in WIN:
        h,p=pw(y,a,b); o['bands'].append(None if h is None or len(y)<(a+.5*(b-a))*R else [max(-90,round(db(2*p[(h>=l)&(h<u)].sum()))) for l,u in zip(B,B[1:])])
    if o['midi']:
        h,p=pw(y,.12,.72); 
        if h is not None:
            k=np.arange(1,40); near=np.zeros(len(h),bool); lv=[]
            for q in k: 
                m=np.abs(h-hz*q)<max(12,.016*hz*q); near|=m
                if q<=12: lv.append(10*np.log10(p[m].max()+1e-20) if m.any() else -200)
            lv=np.array(lv); o['partials']=[max(-90,round(float(v))) for v in lv-lv.max()]; g=(h>hz*.5)&(h<min(10000,hz*38)); o['between_db']=round(float(10*np.log10(p[g&~near].sum()/p[g].sum()+1e-12)),1)
        if len(y)>1.6*R:
            n=1200; T=[]; L=[]
            for i in range(int(.3*R),min(len(y),int(2.3*R))-4096,n):
                s=y[i:i+4096]; S=np.abs(np.fft.rfft(s*np.hanning(4096),1<<16)); fr=np.fft.rfftfreq(1<<16,1/R); m=np.abs(fr-hz)<hz*.06; j=np.where(m)[0]; b=j[S[j].argmax()]; T.append(1200*np.log2(fr[b]/hz)); L.append(20*np.log10(np.sqrt((s**2).mean())+1e-9))
            for nm,v in (('vibrato_cents',np.array(T)),('vibrato_db',np.array(L))):
                x=np.arange(len(v)); v=v-np.polyval(np.polyfit(x,v,3),x); F=np.abs(np.fft.rfft(v*np.hanning(len(v)),1024)); q=np.fft.rfftfreq(1024,n/R); m=(q>3.5)&(q<8.5); o[nm]=[round(float(q[m][F[m].argmax()]),1),round(float(4*F[m].max()/len(v)),1)]
    return o
def far(a,b):
    d=[abs(max(p,-55)-max(q,-55)) for u,v in zip(a['bands'],b['bands']) if u and v for p,q in zip(u,v) if max(p,q)>-50]; return round(float(np.mean(d)),1)
if __name__=='__main__':
    A=sys.argv[1:]
    if A[0]=='--pitches':
        J=json.load(open(H+'/real/SOURCES.json'))
        for r in J: v=look(f"{H}/real/{r['file']}"); r['midi_heard']=v['midi']; r['rise_ms']=v['rise_ms']; print(r['file'],v['midi'],v['rise_ms'])
        json.dump(J,open(H+'/real/SOURCES.json','w'),indent=1); sys.exit()
    M=None
    if '--midi' in A: i=A.index('--midi'); M=float(A[i+1]); del A[i:i+2]
    v=[look(f,M) for f in A]; print('bands Hz',B)
    for f,o in zip(A,v): print(os.path.basename(f)); [print('  ',k,x) for k,x in o.items()]
    if len(v)>1: print('far',far(*v),'dB')
