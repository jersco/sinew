"""chunk(size, more): the owner's pick. The dark slam, chunkier (a double landing, weight at 90-350 Hz), with a little plop."""
import sys; S,W=sys.argv[1:3]; src=open(W+'/reference/plop_sketch.py').read().split("r=np.random.default_rng(4)")[0]; exec(src)
def chunk(size,r,more=0):
    n=int((.5+.17*size)*R); t=np.arange(n)/R; low=[78,58,43][size]*r.uniform(.96,1.04); rise=[.0018,.003,.0045][size]
    def land(at,g,drop):
        k=int(at*R); tt=np.maximum(t-at,0); up=(1-np.exp(-tt/rise))*(t>=at)
        f=low*(1+drop*np.exp(-tt/[.018,.026,.034][size])); drum=np.sin(2*np.pi*np.cumsum(f*(t>=at))/R)*np.exp(-tt/[.085,.125,.19][size])
        body=sum(a*np.sin(2*np.pi*fr*[1.35,1,.74][size]*r.uniform(.97,1.03)*tt+r.uniform(0,.6))*np.exp(-tt/T) for fr,a,T in ((108,1.0,.075),(163,.95,.06),(231,.8,.045),(318,.6,.032),(455,.4,.02),(690,.25,.012)))
        crack=filt(r.normal(size=n),500,3200)*np.exp(-tt/.006)*(t>=at)
        return g*up*(drum+(.62+.25*more)*body)+g*.30*crack
    gap=[.034,.048,.066][size]; two=land(0,.62,1.6)+land(gap,1,2.4)
    f=[300,215,150][size]*(1+1.3*np.clip((t-gap)/.075,0,1)**1.6); plop_=np.sin(2*np.pi*np.cumsum(f)/R)*np.exp(-np.maximum(t-gap,0)/.04)*(1-np.exp(-np.maximum(t-gap,0)/.003))
    g=np.zeros(n)
    for _ in range(int(18+20*size)):
        a=int(min(n-1500,(gap+.03+r.exponential(.075))*R)); m=1500; u=np.arange(m)/R; g[a:a+m]+=r.uniform(.2,1)*np.exp(-(a/R)/.13)*np.sin(2*np.pi*r.uniform(260,1700)*u)*np.exp(-u/r.uniform(.002,.008))
    chain=sum(.07*np.sin(2*np.pi*q*r.uniform(.985,1.015)*t)*np.exp(-t/T) for q,T in ((734,.14),(1108,.1),(1890,.07)))*(1-np.exp(-t/.012))
    x=two+.34*plop_; x=x/np.abs(x).max(); y=dirt(x,2.3+.9*more)*.9+.25*x+.26*g+chain+.22*dirt(filt(r.normal(size=n),180,1700)*np.exp(-t/.1)*(1-np.exp(-t/.02)),2)
    y=filt(y,30,6500,1); q=int(.14*R); y[-q:]*=np.linspace(1,0,q)**2; return y
r=np.random.default_rng(9)
def row(p,m): return np.concatenate([np.concatenate([chunk(s,r,m)*g,np.zeros(int(w*R))]) for s,g,w in p])
a=((0,.75,.2),(0,.75,.2),(1,.87,.25),(1,.87,.25),(2,1,.3)); out('k_main',row(a,0)); out('k_more',row(a,1))
out('k_wall',np.concatenate([np.concatenate([chunk(0,r)[:int(.24*R)]*np.r_[np.ones(int(.18*R)),np.linspace(1,0,int(.24*R)-int(.18*R))],np.zeros(int(.02*R))]) for _ in range(9)]+[chunk(2,r)*1.15]))
