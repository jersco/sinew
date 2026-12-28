"""men.py: a gang of real low men that sings any tune with real words.
The voices are six men (bass, bass-baritone, baritones) from VocalSet (Wilkins, Seetharaman, Wahl, Pardo 2018, CC BY 4.0), who sing "Dona nobis pacem"
and "Row, row, row your boat". Each word is cut out, and rebuilt pulse by pulse of the voice at a new pitch and length: consonants keep their speed, only the
vowel stretches. `size` under 1 makes a bigger man. `growl` makes every other pulse of the folds weak, as in a rough throat."""
import sys,os,json,subprocess; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H); from song import *
V=H+'/voices/'; SEG=json.load(open(V+'words.json')); _C={}
LEAD=dict(row1=.03,row2=.05,row3=.05,down=.075,the=.05,stream=.26,life=.07,but=.075,a=.02,dream=.11,do=.06,na=.075,no=.075,bis=.075,pa=.07,cem=.13,**{'is':.03})
CODA=dict(row1=.05,row2=.05,row3=.05,down=.17,the=.02,stream=.2,life=.17,but=.09,a=.03,dream=.2,do=.05,na=.05,no=.05,bis=.2,pa=.04,cem=.2,**{'is':.1})
def _read(f): return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-ac','1','-ar',str(R),'-f','f32le','-'],capture_output=True,check=True).stdout,np.float32).astype(float)
def _f0(x,lo=60,hi=420,hop=240):
    W=3072; n=max(1,(len(x)-W)//hop); a,b=int(R/hi),int(R/lo); w=np.hanning(W); wa=np.fft.irfft(abs(np.fft.rfft(w,2*W))**2)[:b+2]; O=[]
    for k in range(0,n,1500):
        f=x[np.arange(W)[None]+hop*np.arange(k,min(n,k+1500))[:,None]]; f=(f-f.mean(1,keepdims=True))*w; r=np.fft.irfft(abs(np.fft.rfft(f,2*W))**2)[:,:b+2]/wa; r/=np.maximum(r[:,:1],1e-12); q=r[:,a:b]-.00025*np.arange(b-a); mx=q.max(1)
        pk=(q[:,1:-1]>q[:,:-2])&(q[:,1:-1]>=q[:,2:])&(q[:,1:-1]>.88*mx[:,None]); j=np.where(pk.any(1),pk.argmax(1)+1,q.argmax(1))+a; O.append(np.stack([R/j,r[np.arange(len(j)),j]],1))
    return np.concatenate(O),(np.arange(n)*hop+W/2)/R
def take(name):
    """a recording with its pulse marks: samples, mark times (samples), period at each mark, voiced or not"""
    if name in _C: return _C[name]
    x=_read(V+name+'.flac'); x-=x.mean(); f,t=_f0(x); T=lambda s:float(np.interp(s/R,t,f[:,0])); C=lambda s:float(np.interp(s/R,t,f[:,1])); n=1<<int(np.ceil(np.log2(len(x)))); F=np.fft.rfftfreq(n,1/R); y=np.fft.irfft(np.fft.rfft(x,n)*np.exp(-(F/700)**4),n)[:len(x)]
    if abs(y.min())>abs(y.max()): y=-y
    M=[]; s=200.
    while s<len(x)-1200:
        if C(s)>.7:
            p=R/T(s); M.append((s,p,1)); g=s+p; a=int(g-.18*p); w=y[a:a+int(.36*p)]; s=g if not len(w) else .5*g+.5*(a+w.argmax()) if M[-1][2] and len(M)>2 and M[-2][2] else a+w.argmax()
        else: M.append((s,240.,0)); s+=240
    M=np.array(M); env=np.sqrt(np.convolve(x*x,np.ones(960)/960,'same')); _C[name]=(x,M,env); return _C[name]
def span(name,word):
    """start, vowel start, vowel end, end (seconds) of a word"""
    s=SEG[name]; a,b=s[word]; ks=sorted(s,key=lambda k:s[k][0]); i=ks.index(word); base=word.rstrip('12') if word[:3] in('cem','pa2') else word; base={'pa2':'pa','cem2':'cem'}.get(word,word); st=max(0,a-LEAD.get(base,.05)); nx=[k for k in ks[i+1:]]; env=take(name)[2]
    e=b+.12
    if nx: k=nx[0]; e=min(e,s[k][0]-LEAD.get({'pa2':'pa','cem2':'cem'}.get(k,k),.05)*.9); 
    if base in('do','no','pa'): e=b-.03
    e=max(e,b-.05); c=min(CODA.get(base,.06),(e-a)*.4); return st,a+.05,max(a+.09,e-c),e
def sing(out,name,words,at0,rng,size=1.,cents=0.,late=0.,gain=1.,growl=0.,vib=18.,oct=0,shake=9.):
    """words: list of dict(w, pts=[(seconds, midi)...], end, v). Adds to `out` (mono)."""
    x,M,env=take(name); mt,mp,mv=M.T; vr=rng.uniform(4.3,5.2); ph=rng.uniform(0,6.28); tilt=rng.uniform(0,6.28)
    for q in words:
        st,v0,v1,e=span(name,q['w']); t0=q['pts'][0][0]+late+rng.normal(0,.013); end=q['end']+late+rng.normal(0,.02); a=st-(v0-.05)+t0      # the vowel falls on the beat
        lead=v0-st; coda=e-v1; body=max(.05,end-(a+lead)-coda); K=np.array([a,a+lead,a+lead+body,a+lead+body+coda]); Q=np.array([st,v0,v1,e])
        lv=np.sqrt((x[int(v0*R):int(v1*R)]**2).mean())+1e-6; g0=gain*q['v']/lv*.1; sm=[(p_t+late,p) for p_t,p in q['pts']]; s=a*R; n=0; wob=rng.normal(0,shake); alt=1.
        while s<K[-1]*R:
            t=s/R; u=float(np.interp(t,K,Q))*R; i=int(np.searchsorted(mt,u)); i=min(max(i,1),len(mt)-1); i-= (u-mt[i-1])<(mt[i]-u); voiced=mv[i]>0; p=mp[i]
            if voiced:
                m_=sm[0][1]
                for (ta,pa) in sm[1:]: m_+=(pa-m_)*(0. if t<ta-.05 else 1. if t>ta+.05 else .5-.5*np.cos(np.pi*(t-ta+.05)/.1))
                since=t-t0; wob+=rng.normal(0,.9)-.02*wob; c=cents+wob-70*np.exp(-max(0,since+.05)/.055)*(q['v']>.5)+vib*min(1,max(0,since-.45)/.5)*np.sin(2*np.pi*vr*t+ph); f=440*2**((m_+oct-69+c/100)/12); step=R/f
            else: step=p
            h=int(min(p,step*1.15) if voiced and step<p else p); h=max(h,40); k=int(mt[i]); W=int(h/size); r=np.arange(-W,W+1); g=np.interp(k+r*size,np.arange(max(0,k-h-2),min(len(x),k+h+3)),x[max(0,k-h-2):k+h+3])*(.5+.5*np.cos(np.pi*r/W)); alt=-alt
            am=1.
            if voiced and growl: am=1+growl*(.55*alt+rng.normal(0,.22)); s_=s+growl*alt*.03*step
            else: s_=s
            # pulses set farther apart than in the recording lose loudness: give it back
            am*=(max(1.,step/p)**.5 if voiced else 1.); j=int(s_)-W; fade=1.
            if j>=0 and j+2*W+1<=len(out): out[j:j+2*W+1]+=g*g0*am
            s+=step
    return out
def men(words,length,who,seed=1,vib=16.,width=.9):
    """who: list of dict(take=, size=, oct=, growl=, gain=, pan=, late=). Returns stereo."""
    Y=np.zeros((int(length*R),2))
    def one(k):
        w=who[k]; rng=np.random.default_rng(seed*1000+k); o=np.zeros(len(Y)); sing(o,w['take'],[q for q in words if q['w'] in SEG[w['take']]],0,rng,size=w.get('size',1.),cents=w.get('cents',rng.normal(0,9)),late=w.get('late',abs(rng.normal(0,.022))),gain=w.get('gain',1.),growl=w.get('growl',0.),vib=w.get('vib',vib),oct=w.get('oct',0)); q=(np.clip(w.get('pan',rng.uniform(-width,width)),-1,1)+1)*np.pi/4; return o,q
    for k in range(len(who)): o,q=one(k); Y[:,0]+=o*np.cos(q); Y[:,1]+=o*np.sin(q)
    return Y
