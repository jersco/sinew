"""tavern.py: a room full of drinkers. A gang that sings in octaves, shouts, boots, hands, tables, mugs and cheers. Used by the drinking songs."""
import sys,os; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H); from song import *; import ear; from crooked_saint import stock,soft
def tempo_map(points,drift=.004):
    """beats per minute by beat, straight lines between the points"""
    B=np.arange(0,3000,.05); r=np.interp(B,*zip(*points))*(1+drift*np.sin(B*.37)); T=np.concatenate([[0],np.cumsum(.05*60/r)])[:-1]; return lambda b: float(np.interp(b,B,T))
def said(x,notes,depth=.72,w=.05):           # the tongue: sung syllables dip between notes, also when the pitch stays
    e=np.ones(len(x)); k=int(w*R); u=np.sin(np.linspace(0,np.pi,2*k))**2
    for a,*_ in notes:
        i=int((a-.012)*R)-k; j=max(0,i); q=u[j-i:][:max(0,len(e)-j)]; e[j:j+len(q)]=np.minimum(e[j:j+len(q)],1-depth*q)
    return x*(e[:,None] if x.ndim==2 else e)
def gang(notes,cli,tmp,vowels=('o','a'),men=7,low=5,women=0,third=None,seed=1):
    """notes in seconds at the men's pitch; basses an octave under, women an octave over, `third`: a second line for a few loud ones. No leader: a crowd."""
    L=[('T',notes,men,0.)]+([('B',[(a,l,p-12,v) for a,l,p,v in notes],low,-2.)] if low else [])+([('S',[(a,l,p+12,v) for a,l,p,v in notes],women,-7.)] if women else [])+([('T',third,3,-4.)] if third else []); X=[]
    for i,(p,v,n,db) in enumerate(L): x=choir(p,v,cli,f'{tmp}/{i}',vowels,n=n,attack=.05,release=.12,seed=seed+i*7,width=.95,breath=.34,bright=.86,lead=2.5,vib=(8,22),cents=24); X.append(said(x,v)*10**(db/20)/max(1e-9,level(x.mean(1))))
    y=np.zeros((max(map(len,X)),2)); [y.__setitem__(slice(0,len(x)),y[:len(x)]+x) for x in X]; return y
def shouts(times,cli,tmp,n=11,seed=3,vow='e',long=.2):
    """HEY: everybody at once, each at their own pitch, up and then falling off"""
    os.makedirs(tmp,exist_ok=True); r=np.random.default_rng(seed); L=[]
    for a,v in times:
        for i in range(n):
            t=max(.01,a+r.normal(0,.014)); f=440*2**((r.uniform(55,64)-69)/12); g=-20+24*(v-.6)+r.uniform(-5,0); d=long*r.uniform(.8,1.3)
            L.append(' '.join(map(str,['line','T' if i%3 else 'B',vow,vow,round(r.uniform(-.95,.95),2),int(r.integers(1,1<<30)),0,.6,.95,5.5,6,.025,.09,round(t,4),round(f*.86,2),round(g-3,2),round(t+.05,4),round(f*1.1,2),round(g,2),round(t+.6*d,4),round(f*.95,2),round(g-1,2),round(t+d,4),round(f*.7,2),round(g-8,2),round(t+d+.05,4)])))
    end=max(t for t,_ in times)+1.5; open(tmp+'/e.txt','w').write('\n'.join(L)+'\n'); subprocess.run([cli,tmp+'/e.txt',str(end),tmp+'/e.f32'],check=True,capture_output=True); return np.fromfile(tmp+'/e.f32','<f4').reshape(-1,2).astype(float)
def cheer(a,cli,tmp,n=34,span=2.2,seed=8):
    """the room roars: many long falling calls that start one after another"""
    os.makedirs(tmp,exist_ok=True); r=np.random.default_rng(seed); L=[]
    for i in range(n):
        t=a+abs(r.normal(0,.35))+(r.uniform(0,span*.5) if i%2 else 0); f=440*2**((r.uniform(54,67)-69)/12); d=r.uniform(.5,span*.8); g=-24+r.uniform(-7,3)
        L.append(' '.join(map(str,['line','T' if i%3 else 'B',r.choice(['e','a','o']),r.choice(['a','o','e']),round(r.uniform(-1,1),2),int(r.integers(1,1<<30)),0,.55,.9,5.5,12,.05,.3,round(t,4),round(f*.8,2),round(g-3,2),round(t+.18*d,4),round(f*1.12,2),round(g,2),round(t+.6*d,4),round(f,2),round(g-2,2),round(t+d,4),round(f*.72,2),round(g-9,2),round(t+d+.05,4)])))
    open(tmp+'/e.txt','w').write('\n'.join(L)+'\n'); subprocess.run([cli,tmp+'/e.txt',str(a+span+3),tmp+'/e.f32'],check=True,capture_output=True); return np.fromfile(tmp+'/e.f32','<f4').reshape(-1,2).astype(float)
def band(x,lo,hi): n=len(x); f=np.fft.rfftfreq(n,1/R); return np.fft.irfft(np.fft.rfft(x)*(1/(1+(lo/np.maximum(f,1))**4))*(1/(1+(f/hi)**4)),n)
def _put(events,make,late,seed,many):
    r=np.random.default_rng(seed); y=np.zeros((int((max(t for t,_ in events)+1.5)*R),2))
    for t,v in events:
        for _ in range(many):
            s=make(r)*v**1.3*r.uniform(.6,1)/many**.6; i=max(0,int((t+abs(r.normal(0,late)))*R)); q=(r.uniform(-.8,.8)+1)*np.pi/4; k=min(len(s),len(y)-i); y[i:i+k,0]+=s[:k]*np.cos(q); y[i:i+k,1]+=s[:k]*np.sin(q)
    return y
def boots(ev,seed=1,many=6):                 # on a plank floor: the hall's floor answers low, the soles give a short scuff
    def one(r): n=int(.4*R); t=np.arange(n)/R; return ((1-np.exp(-t/.0025))*sum(a*np.sin(2*np.pi*f*r.uniform(.94,1.06)*t*(1+.25*np.exp(-t/.02)))*np.exp(-t/T) for f,a,T in((66,1,.085),(98,.75,.06),(149,.6,.045),(236,.35,.03),(390,.2,.016)))+.35*band(r.normal(size=n),250,2200)*np.exp(-t/.011))
    return _put(ev,one,.009,seed,many)
def hands(ev,seed=2,many=9):
    def one(r): n=int(.16*R); t=np.arange(n)/R; c=r.uniform(850,1500); return band(r.normal(size=n),c*.62,c*2.1)*(np.exp(-t/.0045)+.35*np.exp(-t/.022))*(1-np.exp(-t/.0006))
    return _put(ev,one,.010,seed,many)
def tables(ev,seed=4,many=5):                # fists and mug bottoms on oak: knock, then the crockery jumps
    def one(r):
        n=int(.35*R); t=np.arange(n)/R; k=(1-np.exp(-t/.0012))*sum(a*np.sin(2*np.pi*f*r.uniform(.93,1.07)*t)*np.exp(-t/T) for f,a,T in((118,.9,.05),(187,1,.045),(301,.7,.03),(476,.45,.02),(760,.25,.012)))
        for _ in range(3): d=r.uniform(.015,.09); f=r.uniform(900,2100); u=np.maximum(t-d,0); k+=.05*np.sin(2*np.pi*f*u)*np.exp(-u/.012)*(t>=d)
        return k+.2*band(r.normal(size=n),300,1800)*np.exp(-t/.007)
    return _put(ev,one,.008,seed,many)
def up3(v,scale,root=0):                     # the same line two steps higher in the scale
    S=sorted(p for o in range(1,9) for p in[12*o+(s+root)%12 for s in scale]); return [(a,l,S[S.index(p)+2] if p in S else p+3,x) for a,l,p,x in v]
def report(P,tune_,named,at): N=sorted((x,l,p,q,k) for k in P for x,l,p,q in P[k]); r=ear.look(N); t=ear.look([(x,l,p,q,'t') for x,l,p,q in tune_]); print(json.dumps(r)); print('tune',{k:t[k] for k in('steps','leaps','motif_again')}); print({k:round(at(v),2) for k,v in named.items()}); return N
