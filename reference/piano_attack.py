"""piano_attack.py OUR_SINGLES.wav: the start of each note, a real Steinway beside ours (loud notes; both at the same loudness).
bands: dB of each band against the whole note's loudest 100 ms, in windows of time. between: energy off the partials.
T: dB a second each partial falls in 0.1-0.6 s. cen: centroid over time."""
import sys,os; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H+'/../ears'); from measure import *
B=[(20,100),(100,250),(250,500),(500,1000),(1000,2000),(2000,4000),(4000,8000),(8000,16000)]; WIN=[(0,.01),(.01,.03),(.03,.08),(.08,.2),(.2,.5),(.5,1.2)]
def cut(y):
    e=np.abs(y); on=int(np.argmax(e>e.max()*.03)); y=y[max(0,on-24):]; return np.pad(y,(0,max(0,2*R-len(y))))[:2*R]
def spec(y,a,b):
    s=y[int(a*R):int(b*R)]; n=max(8192,len(s)); return np.fft.rfftfreq(n,1/R),np.abs(np.fft.rfft(s*np.hanning(len(s)),n))**2/ (np.hanning(len(s))**2).sum()
def look(y,m):
    y=cut(y); f0=440*2**((m-69)/12); hz,p=spec(y,0,.1); ref=p[(hz>20)&(hz<16000)].sum()/len(hz); out={}
    for a,b in WIN:
        hz,p=spec(y,a,b); k=p/len(hz); out[f'{int(a*1000)}-{int(b*1000)}ms']=[round(10*np.log10(k[(hz>=l)&(hz<h)].sum()/ref+1e-12)) for l,h in B]
    cen=[int((h*q).sum()/q.sum()) for h,q in (spec(y,a,b) for a,b in WIN)]
    hz,p=spec(y,.0,.25); w=[f0*k*(1+.0004*k*k)**.5 for k in range(1,60)]; near=np.zeros(len(hz),bool)
    for f in w: near|=np.abs(hz-f)<max(14,f*.012)
    g=(hz>40)&(hz<9000); btw=round(10*np.log10(p[g&~near].sum()/p[g].sum()+1e-12),1)
    fall=[]
    for k in range(1,9):
        f=w[k-1]; v=[]
        for t in (.1,.6):
            hz,p=spec(y,t,t+.15); v.append(10*np.log10(p[np.abs(hz-f)<max(10,f*.02)].max()+1e-20))
        fall.append(round((v[1]-v[0])/.5))
    e=np.sqrt(np.convolve(y**2,np.ones(96)/96,'same')); pk=e[:int(.3*R)].argmax()/48; ten=np.argmax(e>e[:int(.3*R)].max()*.7)/48
    cr=np.abs(y[:R//5]).max()/np.sqrt((y[:R//5]**2).mean())
    return out,cen,btw,fall,round(pk),round(ten,1),round(cr,1)
x=load(sys.argv[1]).mean(1); print('bands',B)
for i,m in enumerate((33,45,57,69,81,93)):
    r=look(load(f'{H}/iowa-piano/Piano.ff.A{i+1}.aiff').mean(1),m); o=look(x[(2*i+1)*4*R:(2*i+2)*4*R],m); print(f'== A{i+1}')
    for k in r[0]: print(f'  {k:>10} real {r[0][k]}  ours {o[0][k]}')
    for n,j in (('centroid over time',1),('between partials dB',2),('fall dB/s, partials 1-8',3),('peak ms',4),('to -3 dB ms',5),('crest',6)): print(f'  {n}: real {r[j]}  ours {o[j]}')
