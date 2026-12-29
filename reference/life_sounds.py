"""Small sounds of life in the castle, mono and dry, cut from the Red Library (USC Cinema, archive.org, CC0 1.0) and made soft.
python3 life_sounds.py FOLDER_WITH_RECORDINGS OUTDIR     (which recordings: life_sounds.txt)"""
import sys,os,wave; IN,OUT=sys.argv[1:3]; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from found_sounds import *
def lvl(x): w=int(.4*R); y=np.concatenate([x,np.zeros(max(0,w-len(x)))]); c=np.cumsum(np.r_[0,y**2]); return np.sqrt((c[w:]-c[:-w]).max()/w)
def out(name,x,db,peak=-8.):
    x=x*db_(db)/lvl(x)
    if np.abs(x).max()>db_(peak): x=press(np.stack([x,x],1),.5)[:,0]; x*=db_(db)/lvl(x); p=db_(peak); x=np.where(abs(x)>.7*p,np.sign(x)*(.7*p+.3*p*np.tanh((abs(x)-.7*p)/(.3*p))),x)
    with wave.open(f'{OUT}/{name}.wav','wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(R); w.writeframes((x*32767).astype('<i2').tobytes())
    F=abs(np.fft.rfft(x))**2; f=np.fft.rfftfreq(len(x),1/R); print(f'{name:14}{len(x)/R:5.2f} s  level {20*np.log10(lvl(x)):6.1f}  peak {20*np.log10(abs(x).max()):6.1f}  bands',[round(100*F[(f>=a)&(f<b)].sum()/F.sum()) for a,b in((20,120),(120,350),(350,1000),(1000,2500),(2500,5000),(5000,12000))])
no=lambda k,i:f'{k}-{i+1}'
def env(x,ms=4): w=int(ms*.001*R); return np.sqrt(np.maximum(np.convolve(x**2,np.hanning(2*w+1)/w,'same'),0))
def gate(x,open_,floor=.12):
    """the room between the sounds goes down, softly"""
    e=env(x,25); g=np.clip((e/e.max()-open_*.5)/(open_*.5),0,1); w=int(.03*R); return x*(floor+(1-floor)*np.convolve(g,np.hanning(2*w+1)/w,'same'))
def pig():
    for i,(f,t,L,k) in enumerate((('R01-70',6.35,1.3,.95),('R01-70',9.05,1.35,.93),('R01-70',16.65,1.25,.95),('R24-07',14.45,1.4,.9))): out(no('pig',i),fade(gate(low_(pitch(cut(rec(f),t,L*k),k),110,6,4200),.10),.03,.15),-28)
def talk():
    """two or three men by a fire: two moments of the same talk laid over each other and heard through the dark: the melody of speech stays, the words go"""
    for i,(f,t,g,u,k) in enumerate((('R07-28',1.4,'R07-28',13.0,.94),('R07-28',5.0,'R08-58',1.0,.92),('R08-58',4.6,'R07-28',9.0,.95),('R07-28',16.6,'R07-28',6.6,.94),('R07-28',11.2,'R08-58',2.6,.93))):
        L=(3.4,3.1,3.5,2.8,3.2)[i]; a,b=(low_(pitch(cut(rec(q),s,L*k),k),95,16,1300,650) for q,s in((f,t),(g,u))); n=min(len(a),len(b)); a,b=a[:n]/a.std(),b[:n]/b.std(); w=np.arange(n)/n; y=a*(1-.55*np.clip((w-.45)/.15,0,1))+b*(.35+.6*np.clip((w-.45)/.15,0,1)); y=press(np.stack([y,y],1),.35,.03)[:,0]; out(no('talk',i),fade(y,.25,.6),-31)
def grunt():
    x=rec('R19-16')
    for i,(t,L,k) in enumerate(((3.50,.30,.86),(7.19,.32,.88),(9.20,.28,.80),(4.48,.36,.82))): out(no('grunt',i),fade(low_(pitch(cut(x,t,L*k),k),75,10,3200,1300),.012,.12),-28)
def gear():
    m,l=rec('R27-43'),rec('R12-62')
    for i,(t,u,k) in enumerate(((.80,2.42,.85),(2.42,7.32,.80),(3.42,12.35,.88))): n=int(.4*R); a=low_(pitch(cut(m,t,.4),k),300,12,3800)[:n]; b=low_(pitch(cut(l,u,.4),.8),90,9,3000)[:n]; n=min(len(a),len(b)); w=np.arange(n)/R; y=.8*a[:n]/a.std()*np.exp(-np.maximum(0,w-.12)/.1)+1.*b[:n]/b.std()*np.exp(-np.maximum(0,w-.18)/.1); out(no('gear',i),fade(y,.02,.12),-32)
def march():
    """eight real steps of a small platoon on a ring, one every .6 s: 4.8 s"""
    x=low_(rec('R16-16'),70,9,3600); e=env(x,60); st=[]; t=6.0
    while len(st)<8: a=int(t*R); k=a+int(e[a:a+int(.545*R)].argmax()); st.append(k); t=k/R+.545*.72
    N=int(4.8*R); y=np.zeros(N)
    for i,k in enumerate(st): q=fade(x[k-int(.17*R):k+int(.36*R)],.06,.16); q/=np.sqrt((q**2).mean()); j=(int(i*.6*R)+np.arange(len(q)))%N; y[j]+=q*db_((0,-1.2)[i%2])
    out('march',np.roll(y,int(.04*R)),-30); print('   steps found at',[round(k/R,2) for k in st])
def tree():
    x=rec('R22-44'); e=env(x,8); a=int(10.4*R); hit=a+int(np.nonzero(e[a:a+2*R]>.35*e[a:a+2*R].max())[0][0]); c=low_(x[hit-int(1.75*R):hit-int(.75*R)],90,5,4200); c=fade(c,.08,.12)
    s=low_(rec('R27-16'),150,8,3600); es=env(s,10); q=[int(np.argmax(es[int(p*R):int((p+4)*R)]))+int(p*R) for p in(8,20)]; h=low_(x[hit-int(.004*R):hit+int(1.36*R)],38,4,4200); y=np.zeros(int(2.3*R)); y[:len(c)]+=c/c.std()*.22*np.linspace(.5,1.3,len(c))
    for p,g,o in zip(q,(.3,.45),(.30,.70)): z=fade(s[p-int(.03*R):p+int(.22*R)],.02,.15); i=int(o*R); y[i:i+len(z)]+=z/z.std()*g*.6
    i=int(.95*R); h=fade(h,.003,.5); y[i:i+len(h)]+=(h/np.sqrt((h[:int(.4*R)]**2).mean()))[:len(y)-i]; out('tree',fade(y,.02,.2),-22,-6.); print('   impact in the recording at',round(hit/R,2))
def saw():
    x=low_(rec('R18-40'),330,7,3800); r=np.random.default_rng(3); y=np.zeros(int(2.7*R))
    for i,p in enumerate((205,265,330,445,565)): q=cut(x,p/92.86-.23,.46); q=pitch(q,(1.06,.94)[i%2]); w=np.arange(len(q))/R; q=q/q.std()*(1+.45*np.sin(2*np.pi*np.cumsum(np.interp(w,[0,.2,.45],[26,52,30]))/R)); q=fade(q,.13,.16)*db_((0,-3)[i%2]); a=int((.04+.52*i+r.normal(0,.012))*R); y[a:a+len(q)]+=q[:len(y)-a]
    out('saw',fade(y,.02,.1),-32)
def sickle():
    w_,s=rec('R26-28'),rec('R18-06')
    for i,(t,u) in enumerate(((2.33,3.12),(4.54,4.02),(14.4,5.28))): e=env(w_,10); a=int(t*R); k=a+int(e[a:a+int(.4*R)].argmax()); b=low_(pitch(w_[k-int(.13*R):k+int(.12*R)],.9),200,8,3000); c=low_(cut(s,u,.24),700,7,5200); y=np.zeros(int(.45*R)); y[:len(b)]+=fade(b/b.std(),.09,.1)*.7; j=int(.15*R); c=fade(c/c.std(),.02,.16); y[j:j+len(c)]+=c[:len(y)-j]*.8; out(no('sickle',i),fade(y,.01,.06),-32)
def millstone():
    x=rec('R10-52'); n=int(3.1*R); w=np.arange(n)/R; a=low_(pitch(cut(x,8.,2.),.55),55,18,900,380)[:n]; b=low_(pitch(cut(x,30.,2.),.62),140,14,1500,700)[:n]; turn=.62+.38*np.sin(2*np.pi*w/1.55-1.2); g=a/a.std()*turn+.4*b/b.std()*(.5+.5*np.sin(2*np.pi*w/1.55+.4))**2; g=press(np.stack([g,g],1),.4,.03)[:,0]; out('millstone',fade(g,.35,.6),-32)
if __name__=='__main__':
    os.makedirs(OUT,exist_ok=True)
    for f in(pig,talk,grunt,gear,march,tree,saw,sickle,millstone): f()
