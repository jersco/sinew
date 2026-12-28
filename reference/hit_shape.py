import sys,glob; import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/../compose'); from song import load,np,R
# hit_shape.py files: envelope 20 ms, bands per time zone, centroid path, pops per second
def band(m,cuts=((40,150),(150,400),(400,1000),(1000,2500),(2500,6000),(6000,16000))):
    F=abs(np.fft.rfft(m*np.hanning(len(m))))**2; f=np.fft.rfftfreq(len(m),1/R); s=F[(f>40)&(f<16000)].sum()+1e-12; return [round(100*F[(f>=a)&(f<b)].sum()/s) for a,b in cuts]
if __name__=='__main__':
    for f in sys.argv[1:]:
        m=load(f).mean(1); m=m/abs(m).max(); n=R//50; e=20*np.log10(np.sqrt((m[:len(m)//n*n].reshape(-1,n)**2).mean(1))+1e-5); p=e.argmax(); a=max(0,(p-2)*n)
        print(f.split('/')[-1][:40],f'{len(m)/R:.2f}s peak {p*20}ms'); print('  env',' '.join(f'{v:.0f}' for v in e[max(0,p-3):p+27]))
        print('  bands',[band(m[a+int(u*R):a+int(v*R)]) for u,v in((0,.06),(.06,.16),(.16,.36)) if a+int(v*R)<=len(m)])
