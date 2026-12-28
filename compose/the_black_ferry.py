"""The Black Ferry: the dead row themselves over. C minor (written in D, sung a tone lower), 12/8 (a beat here is a third of a stroke), about 82 strokes a minute.
python3 the_black_ferry.py OUT.wav CAPTURE_CLI ENS_CLI TMP      (OUT '-' only checks the notes)
Strokes (4 bars) | one man (8) | all of them (8) | Dona nobis pacem (8) | only drums and shouts (4) | the tune, driven (8) | both songs at once (8) | the last line held (3) | one man (4)."""
from tavern import *; from men import men
rng=np.random.default_rng(13); at=tempo_map([(0,236),(144,244),(336,250),(384,256),(576,262),(600,236),(612,200),(624,206),(660,196)],.003); B=12
I0,V1,V2,C1,BR,V3,C2,LAST,OUT,END=[B*b for b in(0,4,12,20,28,32,40,48,51,55)]
VERSE='row1 6 D3 | row2 3 D3 | row3 3 E3 | down 5 F3 | the 1 E3 | stream 5.4 D3 | - .6 | row1 6 F3 | row2 3 F3 | row3 3 G3 | down 5 G3 | the 1 F3 | stream 5.4 E3 | - .6 | row1 6 A3 | row2 3 A3 | row3 3 G3 | down 5 F3 | the 1 G3 | stream 5.4 A3 | - .6 | life 4 G3 | is 2 F3 | but 4 E3 | a 2 C3 | dream 10 D3 | - 2'
DONA='do 6 A3 | na 6 A3 | no 6 Bb3 | bis 6 D4 | pa 12 C4 9 Bb3 | cem 10.6 G3 | - 1.4 | do 6 A3 | na 6 D4 | no 6 C4 | bis 6 A3 | pa 12 G3 4 F3 6 E3 | cem 10.6 D3 | - 1.4'
UNDER='do 6 D3 | na 6 D3 | no 6 F3 | bis 6 F3 | pa 12 F3 | cem 10.6 C3 | - 1.4 | do 6 D3 | na 6 F3 | no 6 F3 | bis 6 F3 | pa 12 C3 | cem 10.6 D3 | - 1.4'
DOWN=-2
def lay(text,u,v,up=0):
    """words on beats: (word, start, length, [(offset, midi)...], how loud)"""
    o=[]
    for a in text.split('|'):
        w,l,*p=a.split(); l=float(l)
        if w!='-': o.append((w,u,l,[(0. if i==0 else float(p[2*i-1]),m(p[2*i])+up+DOWN) for i in range((len(p)+1)//2)],v*(1.06 if (u%B)<.1 else 1)))
        u+=l
    return o
sung=lambda L:[dict(w=w,pts=[(at(u+d),p) for d,p in P_],end=at(u+l)-.02,v=v) for w,u,l,P_,v in L]
notes=lambda L:[(u+d,(P_[i+1][0] if i+1<len(P_) else l)-d,p,v) for w,u,l,P_,v in L for i,(d,p) in enumerate(P_)]
one=lay(VERSE,V1,.8)+lay('life 5 G3 | is 2 F3 | but 5 E3 | a 2 C3 | dream 16 D3',OUT+1,.62)
calls=lay('row1 6 D3 | - 6 | row1 6 D3 | - 6',I0+2*B,.6)
allv=calls+lay(VERSE,V2,.74)+lay(VERSE,V3,.82)+lay(VERSE,C2,.74)
don=lay(DONA,C1,.84)+lay(DONA,C2,.95)+lay('pa 14 C4 6 Bb3 10 A3 | cem 20 D3',LAST,.98); und=lay(UNDER,C1,.6)+lay(UNDER,C2,.68)+lay('pa 14 G3 6 F3 10 E3 | cem 20 D3',LAST,.75)
cry=[(w,BR+u,l,[(0,p+DOWN),(.5,p+DOWN-2),(1.4,p+DOWN-6)],v) for w,u,l,p,v in(('row1',0,2.6,55,1.),('row1',6,2.6,55,1.),('down',12,1.8,53,1.),('down',15,1.8,53,.95),('down',18,2.6,53,1.05),('row1',24,2.6,55,1.),('row1',30,2.6,55,1.05))]+lay('life 3 F3 | is 1 F3 | but 2 E3 | a 1 E3 | dream 4.4 D3',BR+36,1.05)
CH='D Bb F C D F C D'.split(); BASS=dict(D=38,Bb=34,F=41,C=36); bars=[(s+B*i,c,k) for s,k in((V1,0),(V2,1),(C1,2),(V3,2),(C2,3)) for i,c in enumerate(CH)]
low=[(I0,V1,38,.4),(I0,V1,45,.28)]+[(s,B,BASS[c]+d,(.36,.5,.62,.74)[k]-(.1 if d else 0)) for s,c,k in bars for d in((0,7) if k else (0,))]+[(BR,48,38,.5),(BR,48,45,.36),(LAST,14,36,.75),(LAST+14,36,38,.62),(LAST+14,36,45,.4)]
ost=[(s+3*q+o,l,BASS[c]+12+(7 if (q,o)==(3,2) else 0),.5+.12*(q==0)+.1*(k==3)+.02*q) for s,c,k in bars if s>=V3 for q in range(4) for o,l in((0,1.6),(2,.8))]
horn=[(u,l,p-12,.55+.3*(u>=C2)) for u,l,p,v in notes(don)]
full=[b*B for b in range(12,28)]+[b*B for b in range(32,48)]
boom=[(b*B,3,38,.62) for b in range(12)]+[(b*B+6,2,38,.34) for b in range(2,12)]+[(b+q,2,38,v) for b in full for q,v in((0,.86),(6,.62),(9,.4),(11,.44))]+[(BR+q,2,38,v) for q,v in((0,.95),(6,.95),(12,.9),(15,.85),(18,.95),(24,.95),(30,.95),(36,.9),(42,.95))]+[(C1-3+k*.5,.5,38,.4+.07*k) for k in range(6)]+[(C2-6+k*.5,.5,38,.34+.05*k) for k in range(12)]+[(LAST,3,38,.95),(LAST+6,2,38,.7),(LAST+14,4,38,1.)]
slam=[(b*B,2,2,.55) for b in range(4)]+[(b*B,2,2,.4) for b in range(4,12)]+[(b,2,2,.85 if b<C1 else 1.) for b in full]+[(b+6,1,1,.5) for b in full]+[(BR+q,2,2,1.) for q in(0,6,12,18,24,30,42)]+[(LAST,2,2,1.),(LAST+14,2,2,1.1)]
feet=[(b+q,v) for b in full for q,v in((3,.8),(9,.9))]+[(BR+q,1.) for q in(3,9,21,27,33)]+[(b*B+6,.4) for b in range(4,12)]
bell=[(u,20,m('C3'),v) for u,v in((I0,.45),(C1,.6),(BR,.4),(C2,.7),(LAST+14,.6),(OUT+30,.35))]
s=lambda v,loose=.006: seconds(v,at,rng,loose); P=dict(one=s(notes(one),0),men=s(notes(allv+cry),0),dona=s(notes(don),0),under=s(notes(und),0),low=s([(a,l,p+DOWN,v) for a,l,p,v in low],0),ost=s([(a,l,p+DOWN,v) for a,l,p,v in ost],.004),horn=s(horn,0),bell=s(bell,0))
NAMED=dict(strokes=I0,one=V1,all=V2,dona=C1,shouts=BR,driven=V3,both=C2,last=LAST,alone=OUT,end=END)
def who(takes,sizes,seed,octs=(0,),growl=(0,.15),g=1.):
    r=np.random.default_rng(seed); return [dict(take=t,size=z*r.uniform(.98,1.02),oct=o,growl=r.uniform(*growl),gain=g*r.uniform(.75,1.1)) for z in sizes for t in takes for o in octs]
def throat(x):                                # bigger chests: more under 250 Hz, less glare over 1.3 kHz
    n=len(x); f=np.fft.rfftfreq(n,1/R); g=(1+.5/(1+(f/230)**4))*(1-.46/(1+(1400/np.maximum(f,1))**3)); return np.stack([np.fft.irfft(np.fft.rfft(x[:,c])*g,n) for c in(0,1)],1)
grind=lambda x,k: (lambda y: np.tanh(k*y+.2)-np.tanh(.2))(x/np.abs(x).max())
if __name__=='__main__':
    out,cc,en,tmp=sys.argv[1:5]; N=report(P,P['men']+P['one'],NAMED,at)
    if out!='-':
        W=[(at(u),(P_[0][1]),w.rstrip('123')) for w,u,l,P_,v in one+allv+don+cry]; json.dump(sorted([(a,l,p,v,dict(one='men',men='men',dona='men',under='men',low='strings',ost='strings',horn='horns').get(k,k)) for a,l,p,v,k in N]),open(out.replace('.wav','-notes.json'),'w')); json.dump(W,open(out.replace('.wav','-words.json'),'w'))
        from concurrent.futures import ProcessPoolExecutor; from multiprocessing import get_context; import blood_vigil as BV; BV.P['slam']=s(slam,0); Lr=['m4-row','m5-row','m6-row','m8-row','m10-row']; Ld=['m1-dona','m4-dona','m5-dona','m6-dona','m8-dona','m10-dona']; T=at(END)+3
        G=dict(one=(sung(one),[dict(take='m8-row',size=.87,growl=.12,pan=0,late=0,cents=0,vib=22)]),one8=(sung(one),[dict(take='m10-row',size=.85,growl=.3,pan=.05,late=.01,cents=-4,oct=-12)]),
            men=(sung(allv),who(Lr,(.94,.88,.99),1)),deep=(sung(allv),who(['m8-row','m10-row','m4-row'],(.84,.9),2,(-12,),(.15,.45))),cry=(sung(cry),who(Lr,(.9,.97,.84),3,growl=(.5,.95))+who(Lr[2:],(.85,),4,(-12,),(.5,.9))),
            don=(sung(don),who(Ld,(.92,.86),5,growl=(0,.25))),don8=(sung(don),who(Ld,(.88,.94),6,(-12,),(.1,.4))),und=(sung(und),who(Ld[1:],(.9,),7)))
        ex=ProcessPoolExecutor(3,mp_context=get_context('fork')); F={k:ex.submit(men,w,T,q,11+i) for i,(k,(w,q)) in enumerate(G.items())}
        X=dict(lo=ens('bow',P['low'],en,tmp+'/lo',attack=.4,release=.5),os=ens('bow',P['ost'],en,tmp+'/os',attack=.04,release=.09),ho=ens('brass',P['horn'],en,tmp+'/ho',attack=.16,release=.3,args=(0,.6)),dr=ens('drum',s(boom,.002),en,tmp+'/dr'),sl=BV.slams(),bo=boots([(at(u),v) for u,v in feet],many=8),ta=tables([(at(u),v) for u,v in feet],many=7),be=stock('greatbell',P['bell'],cc,tmp+'/be',.5,.5))
        X.update({k:throat(f.result()) for k,f in F.items()}); np.savez(tmp+'/parts.npz',**{k:np.float32(v) for k,v in X.items()})
        gang=[(X['one'],-23,0,.55),(X['one8'],-31,0,.5),(X['men'],-20,0,.42),(X['deep'],-22,0,.38),(X['cry'],-18.5,0,.4),(X['don'],-19.5,0,.5),(X['don8'],-20.5,0,.42),(X['und'],-26,0,.45)]
        gang+=[(grind(X[k],5),db,0,.3) for k,db in(('men',-31),('deep',-32),('cry',-28),('don8',-31))]
        mix(gang+[(X['lo'],-24,0,.3),(grind(X['lo'],6),-30,0,.25),(X['os'],-24,.15,.25),(grind(X['os'],6),-29.5,.1,.2),(X['ho'],-24,-.1,.4),(X['dr'],-19.5,0,.25),(X['sl'],-19,0,.22),(X['bo'],-25,0,.3),(X['ta'],-27,0,.3),(X['be'],-31,.15,1.2)],out,wet=.36,room=3.8,air=1.5)
