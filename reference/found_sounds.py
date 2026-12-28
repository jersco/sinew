"""Horse, ice and water cut from real recordings (SSE Library, USC Cinema, archive.org, CC0 1.0) and made soft for the game.
python3 found_sounds.py FOLDER_WITH_RECORDINGS OUTDIR     recordings: see found_sounds.txt; 1 classic whinny, 3 gallop on dirt, 5 whinny indoors, 6 horse on dirt, 7 slab on ice, 8 ice on cement, 9 swimming"""
import sys,os,subprocess; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from soft_sketch import *
IN,OUT=sys.argv[1:3]
def rec(i): return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f'{IN}/{i}.flac','-ac','1','-ar',str(R),'-f','f32le','-'],capture_output=True,check=True).stdout,np.float32).astype(float)
def cut(x,a,L): return x[int(a*R):int((a+L)*R)].copy()
def fade(x,i,o): n,k=int(i*R),int(o*R); x=x.copy(); x[:n]*=np.sin(np.pi/2*np.linspace(0,1,n))**2; x[-k:]*=np.cos(np.pi/2*np.linspace(0,1,k))**2; return x
def pitch(x,k): u=np.arange(int(len(x)/k)-1)*k; return np.interp(u,np.arange(len(x)),x)
def low_(x,hp,cutdb,top,f0=1500):
    n=2*len(x); f=np.fft.rfftfreq(n,1/R); g=(1+db_(-cutdb)*(f/f0)**2)/(1+(f/f0)**2)/np.sqrt(1+(f/top)**4)/np.sqrt(1+(hp/np.maximum(f,1))**6); return np.fft.irfft(np.fft.rfft(x,n)*g,n)[:len(x)]
def far_(x,wet,secs,tail,seed=3,width=.5):
    """one mono sound into a small space: dry in the middle, a little of the place around it"""
    h=hall(secs,seed=seed,pre=.008); n=len(x)+int(tail*R); Y=[]
    for c in(0,1): w=fft_conv(x,h[c]); w=np.pad(w,(0,max(0,n-len(w))))[:n]; Y.append(np.pad(x,(0,n-len(x)))+wet*w*x.std()/max(w.std(),1e-9))
    y=np.stack(Y,1); m=y.mean(1,keepdims=True); y=m+width*(y-m); return y
def done(y,db,name,peak=-6.):
    y=loud(y,db); lim=db_(peak); a=np.abs(y).max(1)
    if a.max()>lim: y=press(y,.5); y=loud(y,db); y=lim*np.tanh(y/lim) if np.abs(y).max()>lim else y
    k=int(.03*R); y=y.copy(); y[-k:]*=np.linspace(1,0,k)[:,None]; y[0]=0; save(f'{OUT}/{name}.wav',y); print(name,round(len(y)/R,2),'s peak',round(float(20*np.log10(np.abs(y).max())),1))
nm=lambda k,i: k+(f'-{i}' if i else '')
def neigh():
    a,b=rec(1),rec(5); T=[(a,6.95,1.72,1.),(a,3.32,1.85,.97),(a,.42,1.6,1.03),(b,7.18,1.6,.95),(b,2.92,1.65,1.0)]
    for i,(x,t,L,k) in enumerate(T): y=low_(pitch(fade(cut(x,t,L),.06,.25),k),260 if x is a else 420,7,4200,2200); done(far_(y,.35,.9,.25,seed=i+2),-24,nm('horse_neigh',i))
def onsets(x,gap,thr):
    n=240; e=np.sqrt((x[:len(x)//n*n].reshape(-1,n)**2).mean(1)); o=[]; k=2
    while k<len(e)-10:
        if e[k]>thr*e.max() and e[k]==e[max(0,k-2):k+8].max(): o.append((k*n,e[k])); k+=int(gap*R/n)
        else: k+=1
    return o
def gallop():
    """4 s ring: 8 strides of .5 s, four hooves each (three close, the lead hoof, then the air), every hoof another real step"""
    x=low_(rec(3),70,9,3200); hit=[]
    for s,e in onsets(x,.09,.12): q=x[max(0,s-int(.012*R)):s+int(.15*R)]; q=fade(q,.004,.09); hit.append(q/np.sqrt((q[:4800]**2).mean()))
    print('real hoof falls',len(hit)); N=4*R
    for v in range(5):
        r=np.random.default_rng(60+v); y=np.zeros((N,2)); bag=[]
        for s in range(8):
            for j,(o,g) in enumerate(((0,-4),(.095,-2.5),(.20,0),(.325,-1))):
                if not bag: bag=list(r.permutation(len(hit)))
                q=pitch(hit[bag.pop()],2**(r.normal(-1,1.1)/12)); i=int((s*.5+o+r.normal(0,.007))*R); w=np.arange(int(.09*R))/R; th=np.sin(2*np.pi*(62+14*np.exp(-w/.02))*w)*np.exp(-w/.022)*(1-np.exp(-w/.003))*1.6; q=q.copy(); q[:len(th)]+=th[:len(q)]; p=(-.25,.2,-.1,.25)[j]*np.pi/4+np.pi/4; k=(i+np.arange(len(q)))%N; z=q*db_(g+r.normal(0,1.3)); y[k,0]+=z*np.cos(p); y[k,1]+=z*np.sin(p)
        h=hall(.5,seed=9,pre=.006); w=np.stack([np.fft.irfft(np.fft.rfft(y[:,c])*np.fft.rfft(np.pad(h[c],(0,max(0,N-len(h[c]))))[:N]),N) for c in(0,1)],1); y=y+.25*w*y.std()/w.std(); m=np.stack([np.sqrt(np.convolve(np.r_[y[:,c]**2,y[:19200,c]**2],np.ones(19200)/19200,'valid')[:N].max()) for c in(0,1)]).mean(); y*=db_(-26)/m; lim=db_(-8); y=lim*np.tanh(y/lim); save(f'{OUT}/{nm("horse_gallop",v)}.wav',y); print(nm('horse_gallop',v),4.0,'peak',round(float(20*np.log10(np.abs(y).max())),1))
def die(x,hold,tau): t=np.arange(len(x))/R; return x*np.exp(-np.maximum(0,t-hold)/tau)
def ice():
    a,b=rec(7),rec(8); T=[(a,.045,.5,1.35,.92),(b,.395,.62,1.15,.88),(a,.045,1.45,.5,.85),(b,.395,1.05,.7,.95),(a,.5,1.45,.95,.8)]      # crack, then pieces from another place, pitch
    for i,(x,t,t2,_,k) in enumerate(T):
        y=die(cut(x,t,.55),.05,.075); y=np.pad(y,(0,int(.5*R))); z=die(cut(a if x is b else b,t2,.7),.12,.16)*.4; o=int((.13+.03*i)*R); y[o:o+len(z)]+=z[:len(y)-o]*np.clip(np.arange(len(z[:len(y)-o]))/(.05*R),0,1); y=low_(pitch(fade(y,.001,.2),k),80,9,4200,1700); w=np.arange(len(y))/R; y+=.5*np.abs(y).max()*np.sin(2*np.pi*(88-14*i%25+30*np.exp(-w/.02))*w)*np.exp(-w/.05)*(1-np.exp(-w/.003)); done(far_(y,.4,1.0,.15,seed=i+4),-24,nm('ice_break',i))
def water():
    """a slap (weight), the real water thrown up, and a gulp: a bubble whose pitch climbs as the hole closes"""
    x=low_(rec(9),160,8,4200,1800); n=2400; e=np.sqrt((x[:len(x)//n*n].reshape(-1,n)**2).mean(1)); T=[.72,2.62,.98,1.55,4.0]
    for i,t in enumerate(T):
        r=np.random.default_rng(80+i); k=max(range(int(t/.05)-3,int(t/.05)+4),key=lambda q:e[q]); y=die(cut(x,k*.05-.02,1.0),.10,.17); y/=np.sqrt((y[:9600]**2).mean()); w=np.arange(len(y))/R; y*=.35+.65*np.minimum(1,w/.05)
        s=np.sin(2*np.pi*(78+55*np.exp(-w/.025))*w)*np.exp(-w/.055)*(1-np.exp(-w/.003))*2.4; s+=2.2*filt(r.normal(size=len(w)),170,900)*np.exp(-w/.028)*(1-np.exp(-w/.002))
        g=np.zeros(len(w))
        for t0,f0,a in((.15+r.uniform(-.02,.03),r.uniform(120,150),1.5),(.29+r.uniform(-.03,.04),r.uniform(190,240),.8),(.43+r.uniform(-.04,.05),r.uniform(260,340),.45)): u=np.maximum(0,w-t0); f=f0*(1+2.6*u); g+=a*np.sin(2*np.pi*np.cumsum(f)/R)*np.exp(-u/.045)*(1-np.exp(-u/.012))*(w>t0)
        done(far_(fade(1.1*y+s+g,.002,.2),.25,.8,.1,seed=i+5),-24,nm('body_water',i))
if __name__=='__main__':
    os.makedirs(OUT,exist_ok=True)
    for f in(neigh,gallop,ice,water): f()
