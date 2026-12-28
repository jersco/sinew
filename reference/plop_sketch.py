"""Sketches only: three kinds of building plop at three sizes, and spells made dark. The real ones are made in Blood."""
import sys; sys.path.insert(0,'/Users/jeremysco/.t3/scratch/2026-12-28-we-re-gonna-build-a-2eec9701/ears'); from measure import *
import subprocess; S,W=sys.argv[1:]; F=S+'/F2/'
def out(n,y,l=-18):
    if y.ndim==1: y=np.stack([y,y],1)
    y=y/np.abs(y).max()*.9; k=int(.03*R); y[-k:]*=np.linspace(1,0,k)[:,None]
    subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar','48000','-ac','2','-i','-','-af',f'volume=0dB','-ac','2',f'{S}/{n}.wav'],input=y.astype('<f4').tobytes())
def filt(x,lo,hi,o=2):
    X=np.fft.rfft(x,axis=0,n=2*len(x)); f=np.fft.rfftfreq(2*len(x),1/R); g=1/np.sqrt(1+(lo/np.maximum(f,1e-3))**(2*o))/np.sqrt(1+(f/hi)**(2*o)); return np.fft.irfft(X*(g if x.ndim==1 else g[:,None]),axis=0)[:len(x)]
def dirt(x,d,bias=.25): y=np.tanh(d*x+bias)-np.tanh(bias); return y-filt(y,1,12,1)
def plop(kind,size,r):
    n=int((.42+.16*size)*R); t=np.arange(n)/R; low=[82,62,46][size]; up=1-np.exp(-t/[.0015,.0025,.004][size])
    fall=low*(1+[1.9,2.6,3.0][size]*np.exp(-t/[.016,.022,.03][size])); drum=np.sin(2*np.pi*np.cumsum(fall)/R)*np.exp(-t/[.075,.11,.17][size])*up
    knock=sum(g*np.sin(2*np.pi*f*[1.5,1,.7][size]*r.uniform(.97,1.03)*t+r.uniform(0,6))*np.exp(-t/T) for f,g,T in ((210,1,.03),(345,.8,.022),(520,.6,.017),(870,.4,.011),(1500,.3,.006)))*up
    grit=np.zeros(n)
    for _ in range(int(14+16*size)):
        a=int(min(n-900,(.035+r.exponential(.07))*R)); m=900; tt=np.arange(m)/R; grit[a:a+m]+=r.uniform(.2,1)*np.exp(-(a/R)/.12)*np.sin(2*np.pi*r.uniform(500,2600)*tt)*np.exp(-tt/r.uniform(.001,.005))
    dust=filt(r.normal(size=n),300,2600)*np.exp(-t/.09)*(1-np.exp(-t/.012))
    if kind=='earth': y=1.0*drum+.42*knock+.16*grit+.35*dust
    if kind=='plop': # a wet hollow closing: its note runs up, then the ground takes the weight
        f=[330,240,170][size]*(1+1.5*np.clip(t/.07,0,1)**1.6); bub=np.sin(2*np.pi*np.cumsum(f)/R)*np.exp(-t/.035)*up; y=.8*drum+.75*bub+.22*knock+.10*grit+.12*dust
    if kind=='dark':
        slam=dirt(drum*1.0+.45*knock,3.2)*.9; chain=sum(.09*np.sin(2*np.pi*f*r.uniform(.99,1.01)*t)*np.exp(-t/T) for f,T in ((734,.12),(1173,.09),(1890,.07),(3010,.04)))*(1-np.exp(-t/.01)); y=slam+chain+.28*grit+.35*dirt(dust,2)
    y=filt(y,28,9000,1); q=int(.12*R); y[-q:]*=np.linspace(1,0,q)**2; return y
r=np.random.default_rng(4)
for k in ('earth','plop','dark'):
    y=np.concatenate([np.concatenate([plop(k,s,r),np.zeros(int(.22*R))]) for s in (0,0,1,1,2)]); out('p_'+k,y)
def dark(f,down,d,rate):
    x=load(F+f+'.wav'); n=len(x); i=np.arange(int(n/down))*down; x=np.stack([np.interp(i,np.arange(n),x[:,c]) for c in (0,1)],1); x=x/np.abs(x).max()
    t=np.arange(len(x))/R; lo=dirt(filt(x,40,1400),d); hi=filt(x,1400,7000)*.35; sag=1+.12*np.sin(2*np.pi*rate*t)[:,None]
    sub=.35*np.sin(2*np.pi*36.7*t)*np.exp(-t/.9)*(1-np.exp(-t/.01)); return filt((lo*.55+hi)*sag+sub[:,None],30,6000,1)[:int(4.6*R)]
for f,a in (('spell_fire',(.72,5,5)),('spell_curse',(.62,6,.8)),('spell_lightning',(.8,3,9))): out('d_'+f,dark(f,*a))
