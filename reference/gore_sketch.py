"""Sketches for blood and bodies, measured against real ones (SSE Library FIGHT, CC0; "8 wet squish, slurp impacts", CC0). The real ones are made in Blood.
python3 gore_sketch.py OUTDIR : splat_{A,B,C}-n, fall_{A,B,C}-n"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from fight_sketch import *
def sweep(x,f,q):
    """noise or pulses through one moving resonance"""
    F=(2*np.sin(np.pi*np.minimum(f,R/7)/R)).tolist(); X=x.tolist(); y=[0.]*len(X); a=b=0.
    for i in range(len(X)): b+=F[i]*a; a+=F[i]*(X[i]-b-q*a); y[i]=a
    return np.array(y)
def wander(t,r,lo,hi,rate):
    """a curve that wanders between lo and hi, about `rate` turns a second (meat never moves evenly)"""
    k=max(3,int(t[-1]*rate)+3); return np.exp(np.interp(t,np.linspace(0,t[-1]+1e-3,k),r.uniform(np.log(lo),np.log(hi),k)))
def squelch(dur,r,lo=350,hi=1500,rate=160,bright=1.,tail=.4):
    """wet flesh pressed and let go: air sucked through slime. Pulses at uneven gaps and sizes, through mouths that open and close"""
    t=T_(dur); n=len(t); x=np.zeros(n); k=0.
    while k<dur-.004:
        i=int(k*R); w=int(r.uniform(.0004,.0022)*R); u=r.normal(size=w)*np.hanning(w+2)[1:-1]; x[i:i+w]+=u[:n-i]*np.exp(r.normal(0,.85)); k+=r.exponential(1/rate)+.0008
    e=np.clip(t/.006,0,1)*np.exp(-t/(dur*tail))*(.25+.75*np.interp(t,np.linspace(0,dur,int(dur*28)+3),r.uniform(0,1,int(dur*28)+3)**1.5))
    o=.8*norm(sweep(x,wander(t,r,lo,hi,11),.24))+1.*norm(sweep(x,wander(t,r,hi,hi*2.4,14),.26))+bright*1.25*norm(sweep(x,wander(t,r,2600,5200,16),.4))
    return dirt(o*e,3.2,.1)      # thick: the loud pops are held back, the slime between them comes up
def spray(dur,r,count,lo=1800,hi=6000,peak=.05,spread=.11):
    """drops thrown out and landing: too many and too small to have a tone"""
    o=np.zeros(int(dur*R))
    for _ in range(count):
        a=peak*.3+r.gamma(1.6,spread/1.6); w=int(r.uniform(.0012,.006)*R); c=np.exp(r.uniform(np.log(lo),np.log(hi))); u=np.arange(w)/R; y=filt(r.normal(size=w),c*.6,c*1.5,1)*np.exp(-u/(w/R*.28)); put(o,y/np.abs(y).max(),a,min(1.,.22*np.exp(r.normal(0,.7)))*np.exp(-a/(spread*3)))
    return norm(o)
def lump(r,size=1.):
    """a piece of meat landing"""
    t=T_(.14); return .9*thump(t,150/size,.6,.022*size)+.5*norm(filt(r.normal(size=len(t)),250,1400)*np.exp(-t/.012))+.55*squelch(.14,r,300,1000,200,.4)
def splat(kind,r):
    p=dict(A=dict(d=.62,low=.62,f=112,wet=(.40,1),sp=70,l=0,dr=1.3),B=dict(d=.80,low=.85,f=88,wet=(.58,2),sp=120,l=2,dr=1.8),C=dict(d=.95,low=1.1,f=70,wet=(.62,3),sp=160,l=3,dr=2.6))[kind]; t=T_(p['d']); n=len(t); o=np.zeros(n)
    f=p['f']*r.uniform(.88,1.14); o+=p['low']*(thump(t,f,1.4,.045)+.7*thump(t,f*2.1,.8,.03)); slap=filt(r.normal(size=n),500,5200)*(np.exp(-t/.007)+.3*np.exp(-t/.035)); o+=.6*norm(slap)
    for j in range(p['wet'][1]): put(o,squelch(p['wet'][0]*r.uniform(.7,1.15),r,r.uniform(280,430),r.uniform(1100,1700),r.uniform(120,230),1.1,.27),.006+(0 if j==0 else r.uniform(.05,.2)),1.25 if j==0 else r.uniform(.4,.75))
    m=o.copy(); m=.7*dirt(m,p['dr'])+.3*norm(m); put(m,spray(p['d']-.03,r,int(p['sp']*r.uniform(.8,1.25))),.012,.62)
    for _ in range(p['l']): put(m,lump(r,r.uniform(.8,1.5)),r.uniform(.14,.42),r.uniform(.14,.28))
    return end(room(filt(m,42,dict(A=8200,B=7600,C=6600)[kind],1),.5,.14),-50)
def cloth(dur,r):
    t=T_(dur); return norm(filt(r.normal(size=len(t)),350,2200,1)*np.interp(t,np.linspace(0,dur,int(dur*40)+3),r.uniform(0,1,int(dur*40)+3)**2)*np.sin(np.pi*np.clip(t/dur,0,1))**.6)
def mail(r,count,spread):
    """rings and buckles, dull: they lie on a man, they do not ring"""
    o=np.zeros(int((spread*4+.1)*R))
    for _ in range(count):
        u=T_(.05); c=r.uniform(900,2900); put(o,sum(a*np.sin(2*np.pi*c*q*u+r.uniform(0,6))*np.exp(-u/d) for q,a,d in((1,1,.009),(1.47,.7,.007),(2.13,.4,.004))),r.exponential(spread),np.exp(r.normal(-1,.6)))
    return norm(o)
def heavy(t,r,f,g):
    """a mass that gives way: low, thick, no ring; the part at 150 to 350 Hz carries it on small speakers"""
    return norm(thump(t,f,.9,.075,.004)+.85*thump(t,f*1.9,.6,.05,.003)+.5*thump(t,f*3.1,.5,.03,.002)+g*norm(filt(r.normal(size=len(t)),70,420)*np.exp(-t/.05)*(1-np.exp(-t/.003)))+.22*norm(filt(r.normal(size=len(t)),400,1800)*np.exp(-t/.012)))
def fall(kind,r):
    p=dict(A=dict(f=62,mud=.30,mail=0,dr=1.2,d=1.0),B=dict(f=56,mud=.22,mail=26,dr=1.8,d=1.15),C=dict(f=47,mud=.42,mail=14,dr=2.8,d=1.35))[kind]; n=int(p['d']*R); t=np.arange(n)/R; o=np.zeros(n); f=p['f']*r.uniform(.9,1.12)
    k=r.uniform(.07,.15); hits=[(0,.5,1.5),(k,1.,1.),(k+r.uniform(.07,.13),r.uniform(.5,.75),1.35),(k+r.uniform(.19,.32),r.uniform(.25,.42),1.7)]                 # knees, trunk, shoulder, arm
    for a,g,q in hits: put(o,heavy(T_(.5),r,f*q,.8),a,g); put(o,squelch(r.uniform(.12,.3),r,220,900,110,.35),a+.008,p['mud']*g)
    put(o,cloth(k+.45,r),0,.10); m=.65*dirt(o,p['dr'])+.35*norm(o)
    if p['mail']:
        for a,g,_ in hits[1:]: put(m,mail(r,int(p['mail']*g),.035),a+.004,.17*g)
    if kind=='C': put(m,squelch(.5,r,250,900,90,.5,.5),k+.12,.2); put(m,spray(.4,r,30,1400,4000),k+.02,.14)
    return end(room(filt(m,36,dict(A=4800,B=6000,C=5200)[kind],1),.6,.16),-50)
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor as P
    O=sys.argv[1]; os.makedirs(O,exist_ok=True)
    def one(a): fn,k,i=a; save(O+f'/{fn}_{k}-{i}.wav',globals()[fn](k,np.random.default_rng([i,ord(k),len(fn)])))
    import multiprocessing as mp
    with P(3,mp_context=mp.get_context('fork')) as p: list(p.map(one,[(fn,k,i) for fn in('splat','fall') for k in 'ABC' for i in(1,2,3)]))
