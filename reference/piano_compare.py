"""piano_compare.py [OUR_SINGLES.wav]: a real Steinway (University of Iowa) beside ours, note by note.
Ours: 4 s a note, midi 33 45 57 69 81 93, each at velocity 0.3 then 0.9."""
import sys,os; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H+'/../ears'); from measure import *
def look(y,m):
    e=np.abs(y); on=int(np.argmax(e>e.max()*.05)); y=y[max(0,on-48):]; y=np.pad(y,(0,max(0,int(4.2*R)-len(y))))
    f0=440*2**((m-69)/12); n=1<<18; s=np.abs(np.fft.rfft(y[:R]*np.hanning(R),n)); hz=np.fft.rfftfreq(n,1/R)
    w=lambda k:f0*k*(1+.0004*k*k)**.5
    h=[20*np.log10(s[int(w(k)*.98*n/R):int(w(k)*1.02*n/R)+2].max()+1e-9) if w(k)<18000 else -120 for k in range(1,9)]
    E=lambda a,b:20*np.log10(np.sqrt((y[int(a*R):int(b*R)]**2).mean())+1e-9); z=E(.02,.12)
    q=np.abs(np.fft.rfft(y[:R//5]*np.hanning(R//5)[:R//5]))**2; qh=np.fft.rfftfreq(R//5,1/R)
    return dict(env=[round(E(t,t+.1)-z) for t in (.25,.5,1,2,3)],part=[round(v-h[0]) for v in h],cen=int((qh*q).sum()/q.sum()),lev=round(z))
A=(33,45,57,69,81,93); print('env = dB after .25 .5 1 2 3 s; partials 1-8 against the first; centroid of the first 200 ms')
ref=[(m,d,look(load(f'{H}/iowa-piano/Piano.{d}.A{i+1}.aiff').mean(1),m)) for i,m in enumerate(A) for d in ('pp','mf','ff')]
for m,d,v in ref: print('real',m,d,v)
if len(sys.argv)>1:
    x=load(sys.argv[1]).mean(1)
    for i,m in enumerate(A):
        for j,v in enumerate((.3,.9)): print('ours',m,v,look(x[(2*i+j)*4*R:(2*i+j+1)*4*R],m))
