"""throats.py: a gang of real low men without words: closed-mouth humming that can open into a dark OH and AH, grunts, and a throat drone.
Built pulse by pulse from the held notes of six men (VocalSet, CC BY 4.0, see voices/CREDITS.md). `open`: 0 hum, 1 oh, 2 ah."""
from men import *; from men import _read,_f0
_B={}
def bank(man):
    """for every vowel and register: samples at one loudness, pulse marks, periods. The hum is the OO with the mouth shut: little left over 500 Hz."""
    if man in _B: return _B[man]
    D={}
    for v in'uoa':
        for r in('low','high'):
            f=V+f'{man}-{v}-{r}.flac'
            if not os.path.exists(f): continue
            x=_read(f); x-=x.mean(); k,t=_f0(x,60,420); q=k[:,0]; md=np.median(q); q=np.where(abs(np.log2(q/md))>.2,md,q); q=np.array([np.median(q[max(0,i-3):i+4]) for i in range(len(q))]); T=lambda s:float(np.interp(s/R,t,q)); n=1<<int(np.ceil(np.log2(len(x)+2000))); F=np.fft.rfftfreq(n,1/R); X=np.fft.rfft(x,n); y=np.fft.irfft(X*np.exp(-(F/900)**4),n)[:len(x)]; y=y if abs(y.max())>=abs(y.min()) else -y; M=[]; s=900+int(y[900:900+int(R/md)].argmax())
            while s<len(x)-1700:      # the next pulse is where the wave looks most like this one
                p=R/T(s); M.append((s,p)); w=int(p*.8); ref=y[s-w:s+w]; g=int(s+p); d=int(.14*p); C=np.correlate(y[g-d-w:g+d+w],ref,'valid')*np.hanning(2*d+3)[1:-1]**.3; s=g-d+int(C.argmax())
            for name,z in [(v,x)]+([('m',np.fft.irfft(X*(1/(1+(F/430)**5)+.02/(1+((F-2300)/500)**2)),n)[:len(x)])] if v=='u' else []): D[name,r]=(z/np.sqrt((z**2).mean())*.1,np.array(M))
    for v in'muoa':
        for a,b in(('low','high'),('high','low')):
            if (v,a) not in D: D[v,a]=D[v,b]
    _B[man]=D; return D
def voice(length,man,line,rng,size=.9,cents=0.,late=0.,growl=.1,oct=0,gain=1.,vib=14.,attack=.14,release=.22,shake=8.):
    """line: [(start s, length s, midi, loudness, open)], sung on one breath as long as the notes touch."""
    out=np.zeros(int(length*R)); G=200; ph=[]; end=-9; vr=rng.uniform(4.3,5.3); src={}
    for k,(x,M) in bank(man).items():        # the same man, bigger: everything a little slower, the pulses stay his
        z=np.interp(np.arange(int(len(x)/size))*size,np.arange(len(x)),x); src[k]=(z,(M[:,0]/size).astype(int),M[:,1])
    han={}
    for a,l,p,v,o in sorted(line):
        if a-end>.1: ph.append([])
        ph[-1].append((a,l,p,v,o)); end=a+l
    for g in ph:
        q=[(a+late+rng.normal(0,.016),p+oct,v,o) for a,l,p,v,o in g]; t0=q[0][0]; t1=max(t0+.05,g[-1][0]+g[-1][1]+late+rng.normal(0,.035 if g[-1][1]>.3 else .01)); n=int((t1+release-t0+.05)*G)+2; t=t0-.02+np.arange(n)/G
        def glide(k,w):
            u=np.full(n,float(q[0][k]))
            for b,*z in q[1:]: u+=(z[k-1]-u)*(.5-.5*np.cos(np.pi*np.clip((t-b+w*.4)/w,0,1)))
            return u
        P=glide(1,.11); vol=glide(2,.09); op=glide(3,.4); A=np.array([a for a,*_ in q]); since=t-A[np.maximum(0,np.searchsorted(A,t,'right')-1)]
        wob=np.cumsum(rng.normal(0,1.1,n)); wob=wob-np.convolve(np.pad(wob,150,mode='edge'),np.ones(301)/301,'valid')+rng.normal(0,shake)
        c=cents+wob-55*np.exp(-np.maximum(0,t-t0)/.08)+vib*np.clip((since-.5)/.6,0,1)*np.sin(2*np.pi*vr*t+rng.uniform(0,6.28)); freq=440*2**((P-69+c/100)/12)
        env=(.5-.5*np.cos(np.pi*np.clip((t-t0+.02)/attack,0,1)))*(.5+.5*np.cos(np.pi*np.clip((t-t1)/release,0,1)))
        for b in A[1:]: env*=1-.5*np.exp(-((t-b+.025)/.032)**2)                        # the throat leans on every new note
        hi=np.clip((P-53.5)/3,0,1); W={(v,r):wv*wr for v,wv in(('m',np.clip(1-op,0,1)),('o',np.clip(1-abs(op-1),0,1)),('a',np.clip(op-1,0,1))) for r,wr in(('low',1-hi),('high',hi))}
        W={k:(v**.8*env*vol*gain).tolist() for k,v in W.items() if v.max()>.02}; freq=freq.tolist(); pos={k:rng.uniform(src[k][1][3],src[k][1][-4]) for k in W}; way=dict.fromkeys(W,1); s=max(0,t0-.02)*R; alt=1.; e=(t1+release)*R; s0=(t0-.02)*R
        while s<e and s<len(out)-4000:
            i=min(n-1,int((s-s0)*G/R)); step=R/freq[i]; alt=-alt; am=1+growl*(.6*alt+.25*rng.normal()); j=int(s+growl*alt*.03*step)
            for k,w in W.items():
                if w[i]>1e-4:
                    x,M,Pd=src[k]; m=min(max(int(M.searchsorted(pos[k])),1),len(M)-2); h=min(Pd[m],1.15*step); H=int(h/size); 
                    if H not in han: han[H]=np.hanning(2*H+3)[1:-1]
                    c_=M[m]; y=x[c_-H:c_+H+1]
                    if j-H>=0 and len(y)==2*H+1: out[j-H:j+H+1]+=y*han[H]*(w[i]*am*max(1.,step/Pd[m])**.5)
                pos[k]+=way[k]*step
                if not src[k][1][1]<pos[k]<src[k][1][-2]: way[k]*=-1; pos[k]=min(max(pos[k],src[k][1][1]+1),src[k][1][-2]-1)
            s+=step
    return out
def gang(length,line,who,seed=1,width=.9,**kw):
    Y=np.zeros((int(length*R),2))
    for k,w in enumerate(who):
        r=np.random.default_rng(seed*1000+k); w=dict(w); pan=w.pop('pan',r.uniform(-width,width)); a=dict(late=abs(r.normal(0,.025)),cents=r.normal(0,10)); a.update(kw); a.update(w); y=voice(length,a.pop('man'),line,r,**a); q=(pan+1)*np.pi/4; Y[:,0]+=y*np.cos(q); Y[:,1]+=y*np.sin(q)
    return Y
def grunts(length,events,men_,seed=5):
    """HOH: a push of breath, then a short falling OH from the belly. events: (seconds, midi, loudness)"""
    Y=np.zeros((int(length*R),2)); r=np.random.default_rng(seed)
    for w in men_:
        L=[]; w=dict(w); pan=r.uniform(-.9,.9); late=abs(r.normal(0,.022)); y=np.zeros(len(Y))
        for t,p,v in events:
            d=r.uniform(.8,1.25); L+=[(t+.03,.09*d,p,v,1.15),(t+.03+.09*d,.1*d,p-2.5,v*.75,1.),(t+.03+.19*d,.09*d,p-7,v*.3,.8)]
            n=int(.13*R); u=np.arange(n)/R; b=r.normal(size=n); f=np.fft.rfftfreq(n,1/R); b=np.fft.irfft(np.fft.rfft(b)*np.exp(-.5*(np.log2(np.maximum(f,1)/r.uniform(520,760))/.75)**2),n); i=int((t+late-.02)*R); y[i:i+n]+=b/b.std()*.05*v*np.sin(np.pi*np.minimum(1,u/.12))**1.5
        y+=voice(len(Y)/R,w.pop('man'),L,r,late=late,attack=.03,release=.07,vib=0,**w); q=(pan+1)*np.pi/4; Y[:,0]+=y*np.cos(q); Y[:,1]+=y*np.sin(q)
    return Y
def dirt(x,k=5.,top=2600.):
    """a torn throat: the same voices pushed too hard, then the fizz taken off"""
    y=x/np.abs(x).max(); y=np.tanh(k*y+.3)-np.tanh(.3); n=len(y); f=np.fft.rfftfreq(n,1/R); g=1/(1+(f/top)**4)*(1-np.exp(-(f/60)**2)); return np.stack([np.fft.irfft(np.fft.rfft(y[:,c])*g,n) for c in(0,1)],1)
