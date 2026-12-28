"""Sketches for the fight, measured against real weapons (reference/real/weapons, CC0). The real ones are made in Blood.
python3 fight_sketch.py OUTDIR : clash_{A,B,C}, cut_{A,B,C}, bow, fly, wood, body, volley, and rows of each"""
import sys,os; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H+'/../compose'); from song import *
def filt(x,lo,hi,o=2):
    n=2*len(x); f=np.fft.rfftfreq(n,1/R); return np.fft.irfft(np.fft.rfft(x,n)/np.sqrt(1+(lo/np.maximum(f,1e-3))**(2*o))/np.sqrt(1+(f/hi)**(2*o)),n)[:len(x)]
def dirt(x,d,b=.25): x=x/np.abs(x).max(); y=np.tanh(d*x+b)-np.tanh(b); y=y-y.mean(); return y/np.abs(y).max()
def T_(s): return np.arange(int(s*R))/R
def put(o,y,at,g=1.):
    i=int(at*R); k=min(len(y),len(o)-i)
    if k>0: o[i:i+k]+=y[:k]*g
def norm(x): return x/np.abs(x).max()
def thump(t,f0,drop,tau,rise=.003): return np.sin(2*np.pi*np.cumsum(f0*(1+drop*np.exp(-t/.022)))/R)*np.exp(-t/tau)*(1-np.exp(-t/rise))
def blade(t,r,f1,damp,n=60,lo=420,hi=9500,peak=3400):
    """a steel bar held at one end: bending modes go up with the square, twisting modes evenly; the hand kills the low ones"""
    bend=[f1*((k+.5)/1.5)**2 for k in range(1,40)]; twist=[f1*9.3*k for k in range(1,16)]; y=np.zeros(len(t))
    for f in [f*r.uniform(.985,1.015) for f in bend+twist if lo<f<hi][:n]:
        tau=damp*(1100/f)**.4*r.uniform(.6,1.25); a=r.uniform(.35,1)*np.exp(-.5*(np.log(f/peak)/.72)**2)
        for q in (1,1+r.uniform(.0008,.003)): y+=a*.5*np.sin(2*np.pi*f*q*t+r.uniform(0,6.28))*(.86*np.exp(-t/(.16*tau))+.14*np.exp(-t/tau))   # each mode is a close pair: it shimmers
    return y
def contact(n,r,count,spread,width):
    """edges do not meet once: they chatter for some milliseconds"""
    e=np.zeros(n); at=np.sort(np.r_[0,r.exponential(spread,count)]); w=int(width*R); u=np.hanning(2*w+1)[1:-1]
    for i,a in enumerate(at): k=int(a*R); e[k:k+len(u)]+=u[:max(0,n-k)]*r.uniform(.45,1)*(1 if i else .8)
    return e/u.sum()
def scrape(t,r,dur,f0,f1):
    """edge drawn along edge: rough slip through a moving resonance"""
    n=len(t); x=r.normal(size=n)*(np.clip(t/.012,0,1)*np.exp(-np.maximum(t-dur*.5,0)/(dur*.35))); slip=.45+.55*np.abs(np.sin(2*np.pi*np.cumsum(170+260*np.clip(t/dur,0,1))/R))**3; x*=slip; y=np.zeros(n); f=f0*(f1/f0)**np.clip(t/dur,0,1)
    a=b=0.; q=.16
    F=2*np.sin(np.pi*np.minimum(f,R/7)/R)
    for i in range(n): b+=F[i]*a; h=x[i]-b-q*a; a+=F[i]*h; y[i]=a
    return norm(y)
def room(x,s,wet,seed=5):
    h=hall(s,seed=seed,pre=.006); y=np.stack([fft_conv(np.r_[x,np.zeros(int(s*R))],h[c])[:len(x)+int(s*R)] for c in(0,1)],1); d=np.r_[x,np.zeros(int(s*R))][:,None]; y=y*np.sqrt((x**2).sum())/np.sqrt((y**2).sum()/2); return d+wet*y
def end(y,db=-58):
    e=np.abs(y).max(1); k=np.nonzero(e>e.max()*10**(db/20))[0][-1]+1; y=y[:k].copy(); q=min(k//3,int(.08*R)); y[-q:]*=np.linspace(1,0,q)[:,None]**2; return y*.89/np.abs(y).max()
def clash(kind,r):
    """A real steel, B heavy blade, C the dirtiest"""
    p=dict(A=(27,.26,6,.004,.00010,.13,.12,.0,3600),B=(17,.32,8,.006,.00014,.20,.55,.5,2700),C=(13.5,.34,10,.008,.00018,.26,.80,1.6,2100))[kind]; f1,damp,cnt,spr,wid,sl,low,dr,pk=p; n=int(1.6*R); t=np.arange(n)/R
    e=contact(int(.08*R),r,cnt,spr,wid); y=norm(fft_conv(blade(t,r,f1,damp,peak=pk)+.8*blade(t,r,f1*r.uniform(1.12,1.24),damp*.8,peak=pk),e)[:n])
    s=scrape(T_(.5),r,sl,1500 if kind=='A' else 900,3600 if kind=='A' else 2300); crack=filt(r.normal(size=n),1100,8000)*(np.exp(-t/.006)+.22*np.exp(-t/.05)); o=y+.0; put(o,s,.006,.42); o+=.6*norm(crack)
    if kind!='A':
        clang=sum(a*np.sin(2*np.pi*f*r.uniform(.98,1.02)*t+r.uniform(0,6))*np.exp(-t/q) for f,a,q in ((262,.8,.05),(397,1,.06),(611,.9,.07),(873,.7,.06)))*(1-np.exp(-t/.0015)); o+=low*.45*norm(clang); o+=low*1.0*thump(t,92 if kind=='B' else 74,1.7,.075)+low*.7*thump(t,178,.6,.05)
    if dr: o=.72*dirt(o,1.2+1.5*dr)+.28*norm(o)
    if kind=='C': g=filt(r.normal(size=n),140,900)*np.exp(-t/.16)*(1-np.exp(-t/.01))*(.5+.5*np.sign(np.sin(2*np.pi*47*t))); o+=.20*dirt(g,3)
    o=filt(o,40,dict(A=9000,B=7000,C=6200)[kind],1); return end(room(o,dict(A=.7,B=.9,C=1.2)[kind],dict(A=.22,B=.28,C=.36)[kind]))
def whoosh(t,r,at,w,f0,f1):
    n=len(t); a=np.exp(-.5*((t-at)/w)**2); c=f0+(f1-f0)*np.exp(-.5*((t-at)/(w*.8))**2); y=np.zeros(n); x=r.normal(size=n); p=q=0.; F=2*np.sin(np.pi*c/R)
    for i in range(n): q+=F[i]*p; h=x[i]-q-.55*p; p+=F[i]*h; y[i]=p
    return norm(y*a)
def wet(t,r,at,dur,count,lo,hi):
    """flesh: many small sucking pops, dense at first, each falling in pitch"""
    o=np.zeros(len(t))
    for _ in range(count):
        k=at+r.exponential(dur); u=T_(r.uniform(.008,.034)); f=r.uniform(lo,hi)*(1+r.uniform(.4,1.6)*np.exp(-u/.006)); put(o,np.sin(2*np.pi*np.cumsum(f)/R)*np.hanning(len(u))*np.exp(-u/.012),k,r.uniform(.15,1)*np.exp(-(k-at)/(dur*2)))
    return norm(o+1e-9)
def cut(kind,r):
    t=T_(.95); hit=.085; o=np.zeros(len(t)); put(o,whoosh(T_(.24),r,.075,.03,350,dict(A=1900,B=1300,C=1000)[kind]),0,.32); k=np.maximum(t-hit,0); on=t>=hit; d=dict(A=(118,.7,.045),B=(94,.8,.06),C=(74,.9,.075))[kind]
    o+=on*(d[1]*np.interp(t-hit,t,thump(t,d[0],1.5,d[2]))+.75*np.interp(t-hit,t,thump(t,d[0]*2.05,.7,d[2]*.6)))
    slit=filt(r.normal(size=len(t)),500,3200)*on*np.exp(-k/.028)*(1-np.exp(-k/.002)); o+=.8*norm(slit)+dict(A=.7,B=1.0,C=1.25)[kind]*wet(t,r,hit+.01,.07,dict(A=26,B=40,C=60)[kind],190,900)
    if kind!='A':
        for j in range(3 if kind=='B' else 5): u=T_(.02); put(o,filt(r.normal(size=len(u)),600,2600)*np.exp(-u/.003),hit+.012+r.exponential(.018),.30)          # bone
        o+=.18*norm(sum(np.sin(2*np.pi*f*k)*np.exp(-k/.09) for f in(1130,1710,2390))*on)                                                                     # the blade still rings
    if kind!='A': o=.75*dirt(o,2.2 if kind=='B' else 3.4)+.25*norm(o)
    return end(room(filt(o,38,dict(A=7500,B=6000,C=4800)[kind],1),.7,.2))
def bow(r):
    """the string slaps the wood and the limbs shake: nearly all of it under 350 Hz, as the real one"""
    t=T_(.7); o=thump(t,96,.5,.10,.002)*.9+.8*thump(t,171,.35,.13,.0015)+.5*thump(t,238,.2,.09,.0015); v=26; o+=.42*np.sin(2*np.pi*np.cumsum(143*(1+.05*np.exp(-t/.05)))/R)*np.exp(-t/.16)*(.6+.4*np.sin(2*np.pi*v*t)); o+=.8*norm(filt(r.normal(size=len(t)),300,1500)*(np.exp(-t/.006)+.18*np.exp(-t/.05))); w=np.zeros(len(t)); put(w,whoosh(T_(.3),r,.07,.045,500,2300),.01,.42); return end(room(filt(dirt(o,1.3)+w,45,6500,1),.5,.16))
def fly(r,far=1.):
    t=T_(.5); n=whoosh(t,r,.2,.05,600,2600); return end(room(n*(.72+.28*np.sin(2*np.pi*r.uniform(55,75)*t))+.25*whoosh(t,r,.2,.07,180,420),.6,.2))
def wood(r):
    t=T_(1.1); o=sum(a*np.sin(2*np.pi*f*r.uniform(.97,1.03)*t+r.uniform(0,1))*np.exp(-t/q) for f,a,q in((118,.8,.09),(165,1.,.13),(248,.8,.11),(330,.55,.08),(478,.35,.05),(640,.4,.035),(910,.4,.03),(1450,.3,.02),(2050,.2,.014)))*(1-np.exp(-t/.0015)); q=np.exp(-t/.16)*(1-np.exp(-t/.012)); hum=np.sin(2*np.pi*np.cumsum(27*(1+.5*t))/R)
    o+=.9*norm(filt(r.normal(size=len(t)),450,3200)*(np.exp(-t/.004)+.12*np.exp(-t/.05)))+.34*q*np.sign(hum)*np.abs(hum)**.5*np.sin(2*np.pi*312*t); return end(room(filt(.6*dirt(o,1.8)+.4*norm(o),50,6000,1),.7,.18))   # then the shaft shivers in the plank
def body(r):
    t=T_(.8); o=thump(t,122,.9,.065,.002)+.8*thump(t,215,.5,.045,.0015)+.7*norm(filt(r.normal(size=len(t)),350,2400)*np.exp(-t/.016))+.9*wet(t,r,.012,.06,44,170,820); u=T_(.02); put(o,filt(r.normal(size=len(u)),700,2800)*np.exp(-u/.003),.018,.35); return end(room(filt(.75*dirt(o,2.4)+.25*norm(o),42,5200,1),.6,.18))
def volley(r):
    n=int(3.6*R); o=np.zeros((n,2))
    def add(y,at,g,pan): i=int(at*R); k=min(len(y),n-i); a=(pan+1)*np.pi/4; o[i:i+k]+=y[:k]*g*np.array([np.cos(a),np.sin(a)])
    for _ in range(12): add(bow(r),abs(r.normal(.05,.05)),r.uniform(.3,.6),r.uniform(-.8,.8))
    for _ in range(12): add(fly(r),r.uniform(.7,1.5),r.uniform(.12,.4),r.uniform(-1,1))
    for _ in range(14): add(r.choice([wood,body,body])(r),1.55+r.gamma(2.2,.16),r.uniform(.25,.8),r.uniform(-.8,.8))
    return end(o)
if __name__=='__main__':
    O=sys.argv[1]; os.makedirs(O,exist_ok=True); r=np.random.default_rng(21)
    row=lambda ys,gap: np.concatenate([np.concatenate([y[:int(g*R)]*np.minimum(1,np.linspace(12,0,min(len(y),int(g*R))))[:,None],np.zeros((max(0,int(g*R)-len(y)),2))]) for y,g in zip(ys,gap)])
    for k in 'ABC': c=[clash(k,r) for _ in range(5)]; save(O+f'/clash_{k}-1.wav',c[0]); save(O+f'/clash_{k}-2.wav',c[1]); q=[cut(k,r) for _ in range(3)]; save(O+f'/cut_{k}-1.wav',q[0]); save(O+f'/row_{k}.wav',row([c[0],c[1],c[2],q[0],c[3],c[4],q[1],q[2]],(.62,.42,.85,.9,.34,.62,.55,1.3)))
    for nm,fn in dict(bow=bow,fly=fly,wood=wood,body=body).items():
        for i in(1,2): save(O+f'/{nm}-{i}.wav',fn(r))
    save(O+'/volley.wav',volley(r)); b=lambda f,y,h: row([bow(r),y,h],(.32,.28,1.0)); save(O+'/row_arrow.wav',np.concatenate([b(0,fly(r)[int(.08*R):],wood(r)),b(0,fly(r)[int(.08*R):],body(r)),b(0,fly(r)[int(.08*R):],body(r))]))
