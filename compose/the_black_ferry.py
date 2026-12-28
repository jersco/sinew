"""The Black Ferry: the dead row themselves over. No words: low men hum, open into a dark choir, and grunt at the oars.
B minor with a flat second (written in D: the chord of E flat falls home), eighths in 3+3+2, a limping stroke. python3 the_black_ferry.py OUT.wav CAPTURE_CLI ENS_CLI TMP      (OUT '-' only checks the notes)
The seed: three uneven steps (3 3 2), then a drop of a fourth. The choir sings the same drop higher. (The first tune, in old/, was Row Your Boat in minor.)
Strokes (4 bars) | one man calls, the gang answers (8) | all hum (8) | the choir opens (8) | drums and grunts (4) | the tune, dirty (8) | tune and choir at once (8) | the last chord (4) | one man (4)."""
from tavern import *; from throats import gang,grunts,dirt
rng=np.random.default_rng(13); B=8; DOWN=-3
I0,V1,V2,C1,BR,V3,C2,LAST,OUT,END=[B*b for b in(0,4,12,20,28,32,40,48,52,57)]
at=tempo_map([(0,146),(V2,150),(C1,154),(BR,160),(V3,160),(C2,164),(LAST,150),(LAST+12,128),(OUT,132),(END,118)],.003)
CALL1,ANS1,CALL2,ANS2='D3!:3 F3:3 E3:2 | D3!:3 A2:4.4 -:.6','D3!:3 F3:3 G3:2 | A3!:3 G3:4.4 -:.6','Bb3!:3 A3:3 G3:2 | A3!:3 F3:4.4 -:.6','G3!:3 Eb3:3 C3:2 | D3!:7.2 -:.8'
VERSE=' | '.join((CALL1,ANS1,CALL2,ANS2))
CHOIR='D4!:6 Eb4:2 | D4!:3 A3:4.4 -:.6 | C4!:6 D4:2 | C4!:3 G3:4.4 -:.6 | D4!:3 F4:3 Eb4:2 | D4!:7.4 -:.6 | Bb3!:6 C4:2 | D4!:7.2 -:.8'
UNDER='F3!:8 | F3!:3 E3:4.4 -:.6 | F3!:8 | F3!:3 E3:4.4 -:.6 | F3!:6 G3:2 | F3!:7.4 -:.6 | G3!:8 | A3!:7.2 -:.8'
END1,END2='Eb4!:6 C4:6 | D4!:20','G3!:12 | A3!:20'; T=lambda t,u,v: tune(t,u,v,DOWN)
CH=[(0,8,'D'),(8,3,'D'),(11,5,'A'),(16,8,'F'),(24,3,'F'),(27,5,'C'),(32,3,'Bb'),(35,3,'F'),(38,2,'Eb'),(40,8,'D'),(48,6,'Eb'),(54,2,'C'),(56,8,'D')]; BASS=dict(D=38,A=33,F=41,C=36,Bb=34,Eb=39); ROOT=dict(D=38,A=45,F=41,C=36,Bb=46,Eb=39)
def mouth(line,*pts): b,o=zip(*pts); return [(a,l,p,v,float(np.interp(a,b,o))) for a,l,p,v in line]                # 0 hum, 1 oh, 2 ah
one=mouth(T(CALL1,V1,.8)+T(CALL2,V1+32,.86),(V1,.16),(V1+48,.4))+mouth(T('D3!:3 F3:3 E3:2 | D3!:3 A2:5 | C3:4 Eb3:4 | D3:12',OUT+2,.95),(OUT,.5),(OUT+20,.16))
hum=[(I0+16,7.4,50+DOWN,.55,.15),(I0+24,7.4,50+DOWN,.62,.15)]+mouth(T(ANS1,V1+16,.6)+T(ANS2,V1+48,.66),(V1,.18),(V2,.22))+mouth(T(VERSE,V2,.76),(V2,.22),(V2+24,.35),(V2+44,.95),(V2+64,1.))
tun=mouth(T(VERSE,V3,.84),(V3,.8),(V3+40,1.3),(C2,1.1))+mouth(T(VERSE,C2,.74),(C2,.9),(LAST,.9)); AH=((0,1.),(6,1.),(8,1.7),(24,1.3),(35,1.9),(48,1.4),(63,1.1))
top=[n for s,v in((C1,.84),(C2,.95)) for n in mouth(T(CHOIR,s,v),*[(s+a,o) for a,o in AH])]+mouth(T(END1,LAST,.98),(LAST,1.9),(LAST+26,1.))
und=[n for s,v in((C1,.7),(C2,.8)) for n in mouth(T(UNDER,s,v),(s,1.),(s+64,1.))]+mouth(T(END2,LAST,.85),(LAST,1.3),(LAST+26,1.))
bas=[(s+a,l-.35,ROOT[c]+DOWN,v,.9) for s,v in((C1,.8),(C2,.9)) for a,l,c in CH]+[(LAST,6,39+DOWN,.9,1.),(LAST+6,6,36+DOWN,.9,1.),(LAST+12,20,38+DOWN,.95,1.)]
thr=[(BR,31,38+DOWN,.8,1.)]+[(V3+a,l-.5,p+DOWN,.7,.9) for a,l,p in((0,16,38),(16,16,41),(32,16,38),(48,8,39),(56,8,38))]
HIT=(0,3,6,8,16,19,22,24,27,30); hoh=[(BR+q,(53,53,54,50,53,53,54,50,53,55)[i]+DOWN+2,(1.,.9,1.,1.1,1.,.9,1.,1.05,.95,1.1)[i]) for i,q in enumerate(HIT)]+[(b*B+q,52+DOWN,v) for b in range(32,48) for q,v in((0,.62),(6,.5))]+[(LAST,51+DOWN,1.),(LAST+12,50+DOWN,1.)]
bars=[(s+a,l,c,k) for s,k in((V1,0),(V2,1),(C1,2),(V3,2),(C2,3)) for a,l,c in CH]
low=[(I0,V1,38,.4),(I0,V1,45,.28)]+[(s,l,BASS[c]+d,(.36,.5,.62,.74)[k]-(.1 if d else 0)) for s,l,c,k in bars for d in((0,7) if k else (0,))]+[(BR,32,38,.5),(BR,32,45,.36),(LAST,6,39,.75),(LAST+6,6,36,.75),(LAST+12,28,38,.62),(LAST+12,28,45,.4)]
chord=lambda u,s: next(c for a,l,c in CH if s+a<=u<s+a+l)
ost=[(s+B*b+q,l,BASS[chord(s+B*b+q,s)]+(24 if BASS[chord(s+B*b+q,s)]<36 else 12)+(7 if q==5 else 0),.5+.12*(q in(0,3,6))+.1*(s==C2)+.015*q) for s in(V3,C2) for b in range(8) for q,l in((0,1.6),(2,.8),(3,1.6),(5,.8),(6,.8),(7,.8))]
horn=[(a,l,p-12-DOWN,.55+.3*(a>=C2)) for a,l,p,v,o in top]
full=[b*B for b in range(12,28)]+[b*B for b in range(32,48)]
boom=[(b*B,3,38,.62) for b in range(12)]+[(b*B+3,2,38,.32) for b in range(2,12)]+[(b+q,2,38,v) for b in full for q,v in((0,.88),(3,.58),(6,.68),(7,.4))]+[(BR+q,2,38,.95) for q in HIT]+[(C1-3+k*.5,.5,38,.4+.07*k) for k in range(6)]+[(C2-1.5+k*.5,.5,38,.6+.1*k) for k in range(3)]+[(LAST,3,38,.95),(LAST+6,2,38,.8),(LAST+12,4,38,1.)]
slam=[(b*B,2,2,.55) for b in range(4)]+[(b*B,2,2,.4) for b in range(4,12)]+[(b,2,2,.85 if b<C1 else 1.) for b in full]+[(b+6,1,1,.5) for b in full]+[(BR+q,2,2,1.) for q in(0,6,8,16,22,24,30)]+[(LAST,2,2,1.),(LAST+6,2,2,.8),(LAST+12,2,2,1.1)]
feet=[(b+q,v) for b in full for q,v in((3,.8),(6,.9))]+[(BR+q,1.) for q in(3,11,19,27)]+[(b*B+3,.4) for b in range(4,12)]
bell=[(u,14,50+DOWN,v) for u,v in((I0,.45),(C1,.6),(BR,.4),(C2,.7),(LAST+12,.6),(OUT+24,.35))]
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
