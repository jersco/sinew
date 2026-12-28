"""place.py FILE...: what a bed of sound is made of. bands: % of energy; loud: the same as the ear weighs it (A); events: pops or calls a second that stand 6 dB
out of their own band in 20 ms; tone: 0 noise to 1 pure tones; move: how much each band breathes, dB. Compare ours with reference/real/ambience."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/../compose'); from song import *
B=[(20,120),(120,350),(350,1000),(1000,2500),(2500,5000),(5000,10000)]
def look(f):
    y=load(f).mean(1)[:int(30*R)]; n=2048; F=np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(y,n)[::960]*np.hanning(n),axis=1))**2; hz=np.fft.rfftfreq(n,1/R); a=(12194**2*hz**4/((hz**2+20.6**2)*np.sqrt((hz**2+107.7**2)*(hz**2+737.9**2))*(hz**2+12194**2)))**2; P=F.mean(0); o={}
    for nm,Q in (('bands',P),('loud',P*a)): o[nm]=[int(round(100*Q[(hz>=l)&(hz<h)].sum()/Q[hz>20].sum())) for l,h in B]
    ev=[];mv=[]
    for l,h in B:
        e=10*np.log10(F[:,(hz>=l)&(hz<h)].sum(1)+1e-12); m=np.array([np.median(e[max(0,i-25):i+26]) for i in range(len(e))]); u=e>m+6; ev.append(round(float((u[1:]&~u[:-1]).sum()/(len(y)/R)),1)); mv.append(round(float(np.percentile(e,95)-np.percentile(e,5))))
    o['events']=ev; o['move']=mv; Z=F[:,(hz>150)&(hz<6000)]; o['tone']=round(1-float(np.median(np.exp(np.log(Z+1e-14).mean(1))/(Z.mean(1)+1e-14))/.56),2); return o
if __name__=='__main__':
    print('bands Hz',B)
    for f in sys.argv[1:]: print(f'{os.path.basename(f):26}',look(f))
