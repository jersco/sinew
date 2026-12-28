"""Softer blows and small touches, for a game full of men. python3 soft_sketch.py OUTDIR
soft(): what a blow sounds like some way off and under other sounds: the edge of the attack taken off, less over 1.6 kHz, over sooner. Made from the pack's own files.
touch(): the hand on wood, stone, cloth or iron, under .25 s, without a note."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from gore_sketch import *
PACK=os.path.dirname(os.path.abspath(__file__))+'/../sinew/assets/sounds/'
def db_(g): return 10**(g/20)
def tilt(x,f0,cut,top):
    """a slope down by `cut` dB, half of it reached at f0, and a gentle end at `top`"""
    n=2*len(x); f=np.fft.rfftfreq(n,1/R); g=(1+db_(-cut)*(f/f0)**2)/(1+(f/f0)**2)/np.sqrt(1+(f/top)**4)*(1-np.exp(-(f/45)**2)); return np.stack([np.fft.irfft(np.fft.rfft(x[:,c],n)*g,n)[:len(x)] for c in(0,1)],1)
def press(x,ratio=.45,win=.004):
    """peaks held back toward the body of the sound, so nothing sticks out"""
    e=np.abs(x).max(1); w=int(win*R); e=np.sqrt(np.convolve(e**2,np.hanning(2*w+1)/w,'same'))+1e-6; m=np.sqrt((e[:int(.25*R)]**2).mean()); return x*np.minimum(1,(m/e)**ratio)[:,None]
def round_in(x,ms):
    i=int(np.nonzero(np.abs(x).max(1)>np.abs(x).max()*.03)[0][0]); y=x[max(0,i-24):].copy(); k=int(ms*.001*R); y[:k]*=(.5-.5*np.cos(np.pi*np.arange(k)/k))[:,None]**1.3; return y
def loud(x,db): w=int(.4*R); y=np.concatenate([x,np.zeros((max(0,w-len(x)),2))]); m=max(np.sqrt((y[i:i+w]**2).mean()) for i in range(0,len(y)-w+1,480)); return x*db_(db)/m
SOFT=dict(sword_clash=(7,8,.30,1.),shield_block=(6,13,.26,1.),armor_hit=(6,13,.24,1.),sword_flesh=(8,8,.26,1.),bone_break=(5,14,.18,1.),bow_shot=(5,6,.24,1.),arrow_hit=(5,6,.24,1.),body_fall=(9,6,.50,.9))   # attack ms, cut dB, length s, width
def soft(x,ms,cut,length,width=1.):
    x=round_in(press(tilt(x,1500,cut,4200)),ms); n=int(length*R); x=x[:n]; t=np.arange(len(x))/R; x=x*(np.exp(-np.maximum(t-length*.25,0)/(length*.28))*np.clip((length-t)/.04,0,1))[:,None]; m=x.mean(1,keepdims=True); return loud(m+width*(x-m),-27)
def touch(kind,r):
    t=T_(.24); n=len(t); N=lambda lo,hi,tau,rise=.002: norm(filt(r.normal(size=n),lo,hi)*np.exp(-t/tau)*(1-np.exp(-t/rise))); v=r.uniform(.93,1.08)
    if kind=='wood': o=.8*thump(t,205*v,.25,.020,.0016)+.45*thump(t,388*v,.15,.012,.0012)+.30*N(300,1700,.008)
    if kind=='stone': o=.55*thump(t,150*v,.3,.016,.0015)+.55*N(420,2300,.010,.001)+.22*np.r_[np.zeros(int(.028*R)),N(700,2600,.018,.006)][:n]
    if kind=='cloth': o=.9*N(260,1500,.030,.009)+.25*thump(t,120*v,.3,.022,.004)+.35*np.r_[np.zeros(int(.045*R)),N(350,1900,.022,.012)][:n]
    if kind=='iron': o=.6*thump(t,168*v,.25,.018,.0015)+.30*N(500,2400,.006,.001)+.20*sum(a*np.sin(2*np.pi*f*v*t+r.uniform(0,6))*np.exp(-t/q) for f,a,q in((733,1,.016),(1127,.8,.012),(1741,.6,.009),(2390,.35,.007)))*(1-np.exp(-t/.0012))
    y=filt(o,70,3400,1); y=np.stack([y,np.roll(y,int(.0003*R))],1)*np.clip((.22-t)/.05,0,1)[:,None]; return loud(y[:int(.22*R)],-33)
if __name__=='__main__':
    O=sys.argv[1]; os.makedirs(O,exist_ok=True)
    for k,a in SOFT.items():
        for i in range(4): save(f'{O}/{k}_soft{"-%d"%i if i else ""}.wav',soft(load(PACK+k+('-%d'%i if i else '')+'.wav'),*a))
    for k in('wood','stone','cloth','iron'):
        for i in range(4): save(f'{O}/touch_{k}{"-%d"%i if i else ""}.wav',touch(k,np.random.default_rng([i,len(k),7])))
