"""The Black Ferry: the dead row themselves over. No words: low men hum, open into a dark choir, and grunt at the oars.
B flat minor (written in D), 12/8 (a beat here is a third of a stroke), about 82 strokes a minute. python3 the_black_ferry.py OUT.wav CAPTURE_CLI ENS_CLI TMP      (OUT '-' only checks the notes)
Strokes (4 bars) | one man hums (8) | all hum (8) | the choir opens (8) | drums and grunts (4) | the tune, dirty (8) | tune and choir at once (8) | the last chord (3) | one man (4)."""
from tavern import *; from throats import gang,grunts,dirt
rng=np.random.default_rng(13); at=tempo_map([(0,236),(144,244),(336,250),(384,256),(576,262),(600,236),(612,200),(624,206),(660,196)],.003); B=12; DOWN=-4
I0,V1,V2,C1,BR,V3,C2,LAST,OUT,END=[B*b for b in(0,4,12,20,28,32,40,48,51,55)]
VERSE='D3!:6 D3:3 E3:3 | F3!:5 E3:1 D3:5.4 -:.6 | F3!:6 F3:3 G3:3 | G3!:5 F3:1 E3:5.4 -:.6 | A3!:6 A3:3 G3:3 | F3!:5 G3:1 A3:5.4 -:.6 | G3!:4 F3:2 E3:4 C3:2 | D3!:10 -:2'
CHOIR='A3!:12 | Bb3!:6 D4:6 | C4!:9 Bb3:3 | G3!:10.6 -:1.4 | A3!:6 D4:6 | C4!:6 A3:6 | G3!:4 F3:2 E3:6 | D3!:10.6 -:1.4'
UNDER='D3!:12 | F3!:12 | F3!:12 | C3!:10.6 -:1.4 | D3!:6 F3:6 | F3!:12 | C3!:12 | D3!:10.6 -:1.4'
END1,END2='C4!:14 Bb3:6 A3:10 | D3!:22','G3!:14 F3:6 E3:10 | D3!:22'; T=lambda t,u,v: tune(t,u,v,DOWN)
CH='D Bb F C D F C D'.split(); BASS=dict(D=38,Bb=34,F=41,C=36); ROOT=dict(D=38,Bb=46,F=41,C=36)
def mouth(line,*pts): b,o=zip(*pts); return [(a,l,p,v,float(np.interp(a,b,o))) for a,l,p,v in line]                # 0 hum, 1 oh, 2 ah
one=mouth(T(VERSE,V1,.8),(V1,.16),(V1+48,.2),(V1+72,.55),(V2,.2))+mouth(T('G3!:5 F3:2 E3:5 C3:2 D3:20',OUT+1,.66),(OUT,.5),(OUT+14,.16))
hum=[(I0+24,10.6,38+12+DOWN,.55,.15),(I0+36,10.6,38+12+DOWN,.62,.15)]+mouth(T(VERSE,V2,.76),(V2,.22),(V2+40,.35),(V2+72,.95),(V2+96,1.))
tun=mouth(T(VERSE,V3,.84),(V3,.8),(V3+60,1.3),(C2,1.1))+mouth(T(VERSE,C2,.74),(C2,.9),(LAST,.9)); AH=((0,1.),(12,1.),(18,1.7),(36,1.4),(60,1.8),(72,1.5),(95,1.))
top=[n for s,v in((C1,.84),(C2,.95)) for n in mouth(T(CHOIR,s,v),*[(s+a,o) for a,o in AH])]+mouth(T(END1,LAST,.98),(LAST,1.9),(LAST+30,1.))
und=[n for s,v in((C1,.7),(C2,.8)) for n in mouth(T(UNDER,s,v),(s,1.),(s+96,1.))]+mouth(T(END2,LAST,.85),(LAST,1.3),(LAST+30,1.))
bas=[(s+B*i,11.4,ROOT[c]+DOWN,v,.9) for s,v in((C1,.8),(C2,.9)) for i,c in enumerate(CH)]+[(LAST,14,36+DOWN,.9,1.),(LAST+14,30,38+DOWN,.95,1.)]
thr=[(BR,47,38+DOWN,.8,1.)]+[(V3+24*i,23,(38,41,38,36)[i]+DOWN,.7,.9) for i in range(4)]
hoh=[(BR+q,p+DOWN+2,v) for q,p,v in((0,53,1.),(6,53,1.),(12,53,.9),(15,53,.9),(18,50,1.05),(24,53,1.),(30,53,1.),(36,53,.95),(39,53,.95),(42,50,1.1))]+[(b*B+q,52+DOWN,v) for b in range(32,40) for q,v in((0,.62),(6,.5))]+[(LAST,50+DOWN,1.)]
bars=[(s+B*i,c,k) for s,k in((V1,0),(V2,1),(C1,2),(V3,2),(C2,3)) for i,c in enumerate(CH)]
low=[(I0,V1,38,.4),(I0,V1,45,.28)]+[(s,B,BASS[c]+d,(.36,.5,.62,.74)[k]-(.1 if d else 0)) for s,c,k in bars for d in((0,7) if k else (0,))]+[(BR,48,38,.5),(BR,48,45,.36),(LAST,14,36,.75),(LAST+14,36,38,.62),(LAST+14,36,45,.4)]
ost=[(s+3*q+o,l,BASS[c]+12+(7 if (q,o)==(3,2) else 0),.5+.12*(q==0)+.1*(k==3)+.02*q) for s,c,k in bars if s>=V3 for q in range(4) for o,l in((0,1.6),(2,.8))]
horn=[(a,l,p-12-DOWN,.55+.3*(a>=C2)) for a,l,p,v,o in top]
full=[b*B for b in range(12,28)]+[b*B for b in range(32,48)]
boom=[(b*B,3,38,.62) for b in range(12)]+[(b*B+6,2,38,.34) for b in range(2,12)]+[(b+q,2,38,v) for b in full for q,v in((0,.86),(6,.62),(9,.4),(11,.44))]+[(BR+q,2,38,v) for q,v in((0,.95),(6,.95),(12,.9),(15,.85),(18,.95),(24,.95),(30,.95),(36,.9),(39,.9),(42,.95))]+[(C1-3+k*.5,.5,38,.4+.07*k) for k in range(6)]+[(C2-6+k*.5,.5,38,.34+.05*k) for k in range(12)]+[(LAST,3,38,.95),(LAST+6,2,38,.7),(LAST+14,4,38,1.)]
slam=[(b*B,2,2,.55) for b in range(4)]+[(b*B,2,2,.4) for b in range(4,12)]+[(b,2,2,.85 if b<C1 else 1.) for b in full]+[(b+6,1,1,.5) for b in full]+[(BR+q,2,2,1.) for q in(0,6,12,18,24,30,42)]+[(LAST,2,2,1.),(LAST+14,2,2,1.1)]
feet=[(b+q,v) for b in full for q,v in((3,.8),(9,.9))]+[(BR+q,1.) for q in(3,9,21,27,33)]+[(b*B+6,.4) for b in range(4,12)]
bell=[(u,20,50+DOWN,v) for u,v in((I0,.45),(C1,.6),(BR,.4),(C2,.7),(LAST+14,.6),(OUT+30,.35))]
s=lambda v,loose=.006: seconds(v,at,rng,loose); dn=lambda v:[(a,l,p+DOWN,q) for a,l,p,q in v]; four=lambda v:[n[:4] for n in v]
P=dict(one=s(four(one),0),hum=s(four(hum),0),tun=s(four(tun),0),top=s(four(top),0),und=s(four(und),0),bas=s(four(bas),0),low=s(dn(low),0),ost=s(dn(ost),.004),horn=s(dn(horn),0),bell=s(bell,0))
NAMED=dict(strokes=I0,one=V1,all=V2,choir=C1,grunts=BR,dirty=V3,both=C2,last=LAST,alone=OUT,end=END)
sec=lambda L:[(at(a),at(a+l)-at(a),p,v,o) for a,l,p,v,o in L]
def who(men_,sizes,seed,octs=(0,),growl=(0,.15)):
    r=np.random.default_rng(seed); return [dict(man=m_,size=z*r.uniform(.98,1.02),oct=o,growl=r.uniform(*growl),gain=r.uniform(.75,1.1)) for z in sizes for m_ in men_ for o in octs]
def throat(x):                                # bigger chests: more under 250 Hz, less glare over 1.3 kHz
    n=len(x); f=np.fft.rfftfreq(n,1/R); g=(1+.5/(1+(f/230)**4))*(1-.5/(1+(1300/np.maximum(f,1))**3)); return np.stack([np.fft.irfft(np.fft.rfft(x[:,c])*g,n) for c in(0,1)],1)
grind=lambda x,k: (lambda y: np.tanh(k*y+.2)-np.tanh(.2))(x/np.abs(x).max())
A6=['m1','m4','m5','m6','m8','m10']; LOWMEN=['m8','m10','m4']
if __name__=='__main__':
    out,cc,en,tmp=sys.argv[1:5]; N=report(P,P['hum']+P['one'],NAMED,at)
    if out!='-':
        import time; t0=time.time(); json.dump(sorted([(a,l,p,v,dict(low='strings',ost='strings',horn='horns',bell='bell').get(k,'men')) for a,l,p,v,k in N]),open(out.replace('.wav','-notes.json'),'w')); os.makedirs(tmp,exist_ok=True)
        from concurrent.futures import ProcessPoolExecutor; from multiprocessing import get_context; import blood_vigil as BV; BV.P['slam']=s(slam,0); L=at(END)+3
        G=dict(one=(one,[dict(man='m8',size=.86,growl=.12,pan=0,late=0,cents=0,vib=20)]),one8=(one,[dict(man='m10',size=.84,growl=.35,pan=.05,late=.01,cents=-4,oct=-12)]),
            hum=(hum,who(A6,(.92,.86),1,growl=(.05,.25))),hum8=(hum,who(A6,(.84,.9),2,(-12,),(.2,.5))),tun=(tun,who(A6,(.9,.96),3,growl=(.2,.5))),tun8=(tun,who(A6,(.84,.88),4,(-12,),(.4,.8))),
            top=(top,who(A6,(.92,.86),5,growl=(0,.25))),top8=(top,who(A6,(.86,),6,(-12,),(.2,.5))),und=(und,who(A6,(.9,),7,growl=(0,.25))),bas=(bas,who(LOWMEN,(.84,.88),8,growl=(.3,.6))),thr=(thr,who(LOWMEN,(.82,),9,growl=(.8,1.))))
        ex=ProcessPoolExecutor(4,mp_context=get_context('fork')); F={k:ex.submit(gang,L,sec(l),w,11+i) for i,(k,(l,w)) in enumerate(G.items())}; hh=[(at(u),p,v) for u,p,v in hoh]; F['hoh']=ex.submit(grunts,L,hh,who(A6,(.9,.84),10,growl=(.5,.95))); F['hoh8']=ex.submit(grunts,L,hh,who(LOWMEN,(.82,),12,(-12,),(.5,.9)),6)
        X=dict(lo=ens('bow',P['low'],en,tmp+'/lo',attack=.4,release=.5),os=ens('bow',P['ost'],en,tmp+'/os',attack=.04,release=.09),ho=ens('brass',P['horn'],en,tmp+'/ho',attack=.16,release=.3,args=(0,.6)),dr=ens('drum',s(boom,.002),en,tmp+'/dr'),sl=BV.slams(),bo=boots([(at(u),v) for u,v in feet],many=8),ta=tables([(at(u),v) for u,v in feet],many=7),be=stock('greatbell',P['bell'],cc,tmp+'/be',.5,.5))
        X.update({k:throat(f.result()) for k,f in F.items()}); X.update({'d_'+k:dirt(X[k],q) for k,q in dict(hum=4,hum8=6,tun=6,tun8=8,top=4,top8=6,bas=6,hoh=6,thr=8,one8=6,one=4).items()}); np.savez(tmp+'/parts.npz',**{k:np.float32(v) for k,v in X.items()}); print('voices ready',round(time.time()-t0))
        exec(open(H+'/ferry_mix.py').read())
