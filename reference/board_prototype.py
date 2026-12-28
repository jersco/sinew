"""A made-up soundboard: hundreds of damped wooden modes. Everything the strings do goes through it."""
import sys; sys.path.insert(0,'/Users/jeremysco/.t3/scratch/2026-12-28-we-re-gonna-build-a-2eec9701/ears'); from measure import *
import subprocess
def board(seed,q0=1.0,tilt=0.0):
    r=np.random.default_rng(seed); n=int(.35*R); t=np.arange(n)/R; h=np.zeros(n); f=58.0; k=0
    while f<9000:
        # about one mode each 22 Hz up to 1.1 kHz, thinner after; loss factor about 2%, rising with frequency
        eta=.022*(1+(f/2500)**1.2)/q0; tau=1/(np.pi*f*eta); g=r.normal()*(1/(1+(70/f)**4))*(f/800)**tilt/(1+(f/2600)**2)
        h+=g*f**.5*np.exp(-t/tau)*np.sin(2*np.pi*f*t+r.uniform(-.4,.4)); k+=1
        f+= (20+f*.012)*r.uniform(.5,1.5)
    h/=np.sqrt((h**2).sum()); return h,k
def through(x,q0,direct,tilt=0.0,seed=(3,8)):
    y=np.zeros_like(x); n=len(x)+int(.35*R); N=1<<int(np.ceil(np.log2(n)))
    for c in (0,1):
        a,_=board(11,q0,tilt); b,_=board(seed[c],q0,tilt); h=.8*a+.6*b; h[0]+=0
        y[:,c]=np.fft.irfft(np.fft.rfft(x[:,c],N)*np.fft.rfft(h,N),N)[:len(x)]
    y*=np.sqrt((x**2).mean()/(y**2).mean()); return y*(1-direct)+x*direct
if __name__=='__main__':
    src,out,q0,direct,tilt=sys.argv[1:]; x=load(src); y=through(x,float(q0),float(direct),float(tilt)); y*=.89/np.abs(y).max(); print(board(11)[1],'modes')
    subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar','48000','-ac','2','-i','-','-c:a','pcm_s24le',out],input=y.astype('<f4').tobytes())
