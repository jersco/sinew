"""One bed that carries a big fight by itself, heard from a hill: a mass of men without words, a cloud of dull iron and wood, feet. No single blow can be picked out.
Everything is laid on a ring of 24 s, rooms and filters too, so the loop has no seam. python3 battle_bed_sketch.py OUT.wav"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from soft_sketch import *
N=24*R; f=np.fft.rfftfreq(N,1/R); r=np.random.default_rng(41); BL=lambda lo,hi,o=2: 1/np.sqrt(1+(lo/np.maximum(f,1e-3))**(2*o))/np.sqrt(1+(f/hi)**(2*o))
ring=lambda x,H: np.fft.irfft(np.fft.rfft(x)*H,N)
def slow(per,depth):
    """a wave that comes and goes, closed on the ring"""
    t=np.arange(N)/N; y=sum(np.sin(2*np.pi*(k*t+r.uniform()))/k**.5 for k in range(1,per+1)); return db_(depth*y/np.abs(y).max())
def men(n):
    """many throats far off: each a short rough tone through an open mouth, too many to follow"""
    o=np.zeros(N)
    for _ in range(n):
        d=r.uniform(.35,1.1); t=T_(d); p=r.uniform(95,215); q=p*(1+.16*np.sin(np.pi*t/d)*r.uniform(.3,1))*(1+.02*np.cumsum(r.normal(size=len(t)))/R**.5*3); x=np.sign(np.sin(2*np.pi*np.cumsum(q)/R))*.5+.5*r.normal(size=len(t)); F1=r.uniform(420,640); x=filt(x,F1*.72,F1*1.5,2)*np.sin(np.pi*t/d)**1.2; i=r.integers(N); g=r.uniform(.4,1); j=(i+np.arange(len(x)))%N; o[j]+=g*x/x.std()
    return norm(o)
def cloud(files,rate,spread):
    o=np.zeros((N,2))
    for _ in range(int(rate*24)):
        x=files[r.integers(len(files))]; k=2**(r.uniform(-3,1)/12); u=np.arange(int(len(x)/k))*k; m=np.interp(u,np.arange(len(x)),x.mean(1)); i=r.integers(N); a=r.uniform(.15,.85)*np.pi/2; j=(i+np.arange(len(m)))%N; m=m/np.sqrt((m**2).mean())*db_(r.normal(0,spread)); o[j,0]+=m*np.cos(a); o[j,1]+=m*np.sin(a)
    return o/o.std()
def far(x,cut,wet=.8):
    h=hall(1.7,seed=17,pre=.02); Y=[]
    for c in(0,1): k=np.zeros(N); k[:len(h[c])]=h[c]; H=np.fft.rfft(k); H/=np.sqrt((abs(H)**2).mean()); y=np.fft.rfft(x[:,c])*BL(60,cut); Y.append(np.fft.irfft(y*(1-wet)+wet*y*H,N))
    y=np.stack(Y,1); return y/y.std()
def bed():
    S=lambda k: [soft(load(PACK+k+('-%d'%i if i else '')+'.wav'),*SOFT[k]) for i in range(4)]
    iron=cloud(S('sword_clash')+S('shield_block')+S('armor_hit'),16,2.5); wood=cloud(S('arrow_hit')+S('body_fall')+S('sword_flesh'),13,2.5); feet=np.stack([ring(r.normal(size=N),BL(55,190))*slow(9,2) for _ in(0,1)],1); feet/=feet.std()
    v=np.stack([men(620),men(620)],1); v=.75*v+.25*v[:,::-1]; v/=v.std(); air=np.stack([ring(r.normal(size=N),BL(250,1100,1)) for _ in(0,1)],1); air/=air.std()
    w=lambda p,d: slow(p,d)[:,None]
    y=db_(-2)*far(v,1300)*w(5,2.2)+db_(-6)*far(iron,1900)*w(6,2)+db_(-8)*far(wood,650)*w(4,2)+db_(-13)*feet+db_(-15)*air*w(3,2); return y/y.std()*db_(-30)
if __name__=='__main__': save(sys.argv[1],bed())
