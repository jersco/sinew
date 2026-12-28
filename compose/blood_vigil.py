"""Blood Vigil: night, and what comes with it. D minor. python3 blood_vigil.py OUT.wav CAPTURE_CLI ENS_CLI TMP
Heartbeat (4 bars) | the tune, choir (8) | something wakes: the tune's head climbs, drums gather, a breath of silence (4) |
the walls shake: the tune's rhythm turned upwards (8) | the tune itself with everything, a second soprano over it (8) | ashes (5)."""
import sys,os; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H); from song import *; import ear
rng=np.random.default_rng(11)
S1='A4!:1.5 Bb4:.5 A4:1 F4:1 | G4!:1.5 A4:.5 G4:1 E4:1 | F4!:1.5 G4:.5 F4:1 D4:1 | E4:3.5 -:.5 | Bb4!:1.5 C5:.5 Bb4:1 G4:1 | A4!:1.5 Bb4:.5 A4:1 F4:1 | G4!:1.5 F4:.5 E4:1 C#4:1 | D4:3.5 -:.5'
A1='A3:4 | A3:4 | A3:2 B3:2 | C#4:3.5 -:.5 | D4:4 | D4:4 | Eb4:2 C#4:2 | A3:3.5 -:.5'
T1='F3:4 | E3:4 | F3:2 G3:2 | E3:3.5 -:.5 | G3:4 | A3:4 | Bb3:2 G3:2 | F3:3.5 -:.5'
B1='D3:4 | C#3:4 | C3:2 B2:2 | A2:3.5 -:.5 | G2:4 | F2:4 | G2:2 A2:2 | D3:3.5 -:.5'
C1='-:16 | D4:2 C4:1 Bb3:1 | A3:2 D4:2 | Bb3:2 A3:1 G3:1 | F3:3.5'                                   # a cello answers the second half
HB='A3!:1.5 Bb3:.5 A3:1 F3:1 | Bb3!:1.5 C4:.5 Bb3:1 F3:1 | D4!:1.5 Eb4:.5 D4:1 Bb3:1 | E4!:1.5 F4:.5 E4:.8 -:1.2'   # the head of the tune, climbing
SB,AB,TB,BB='F4:4 | F4:4 | G4:4 | A4:2.8','D4:4 | D4:4 | D4:4 | E4:2.8','F3:4 | Bb3:4 | Bb3:4 | C#4:2.8','D3:4 | Bb2:4 | G2:4 | A2:2.8'
S2='D5!:1.5 E5:.5 F5:1 D5:1 | F5!:1.5 Eb5:.5 D5:1 Bb4:1 | D5!:1.5 C5:.5 Bb4:1 G4:1 | A4:3.5 -:.5 | D5!:1.5 E5:.5 F5:1 E5:1 | G5!:1.5 F5:.5 Eb5:1 Bb4:1 | A4:1 C#5:1 E5:2 | D5:3.5 -:.5'
A2='A4:4 | Bb4:2 F4:2 | G4:2 D4:2 | E4:3.5 -:.5 | A4:4 | Bb4:2 G4:2 | E4:2 G4:2 | F4:3.5 -:.5'
T2='F4:4 | D4:4 | Bb3:4 | C#4:3.5 -:.5 | F4:2 D4:2 | Eb4:4 | C#4:4 | D4:3.5 -:.5'
B2='D3:4 | Bb2:4 | G2:4 | A2:3.5 -:.5 | D3:4 | Eb3:4 | A2:4 | D3:3.5 -:.5'
B3='D3:4 | C#3:4 | C3:2 B2:2 | A2:3.5 -:.5 | G2:4 | D3:4 | Eb3:2 A2:2 | D3:3.5 -:.5'
D3_='D5:4 | E5:4 | F5:2 D5:2 | E5:3.5 -:.5 | G5:4 | A5!:4 | G5:2 E5:2 | D5:3.5 -:.5'                  # the second soprano over the return
a,b,f,g,c,end=16,48,64,96,128,148
def clock2(pts):
    B=np.arange(0,400,.05); r=np.interp(B,*zip(*pts))*(1+.010*np.sin(B*.37)); T=np.concatenate([[0],np.cumsum(.05*60/r)])[:-1]; return lambda q: float(np.interp(q,B,T))
at=clock2([(0,64),(28,66),(31.5,60),(32.5,66),(44,66),(47.5,57),(48.5,67),(62,75),(63,68),(64,76),(94,77),(95.8,66),(96.2,75),(122,75),(127.8,54),(128.5,60),(140,58),(148,44)])
def lines(**kw): return {k:shape(tune(x,s,v),s+pk,am) for k,(x,s,v,pk,am) in kw.items()}
CH=dict(verse=lines(S=(S1,a,.5,17,.10),A=(A1,a,.5,17,.1),T=(T1,a,.5,17,.1),B=(B1,a,.5,17,.1)),wake=lines(S=(SB,b,.46,14,.26),A=(AB,b,.46,14,.26),T=(TB,b,.46,14,.26),B=(BB,b,.46,14,.26)),
    fight=lines(S=(S2,f,.74,21,.10),A=(A2,f,.72,21,.1),T=(T2,f,.72,21,.1),B=(B2,f,.74,21,.1)),back=lines(S=(S1,g,.86,21,.08),D=(D3_,g,.80,21,.12),A=(A1,g,.80,21,.08),T=(T1,g,.80,21,.08),B=(B3,g,.84,21,.08)),
    hum=dict(T=[(8,7.5,m('A2'),.34)],B=[(8,7.5,m('D3'),.36)]),ash=dict(A=[(c,17,m('D4'),.34)],T=[(c,17,m('A3'),.36)],B=[(c,17,m('D3'),.4)]))
VOW=dict(hum='u',verse='o',wake='u',fight='a',back='a',ash='u'); LOUD=dict(hum=-2,verse=0,wake=0,fight=2.5,back=4,ash=-3)
low=[(0,8,m('D2'),.34),(0,8,m('A2'),.3),(8,8,m('D2'),.42),(8,8,m('A2'),.36)]+[(x,l,p-12 if p>45 else p,.44) for x,l,p,q in tune(B1,a)]+[(x,l,p-12 if p>45 else p,.4+.03*i) for i,(x,l,p,q) in enumerate(tune(BB,b))]+[(c,18,m('D2'),.42),(c,18,m('A2'),.34)]
K={'D':('D2','A2','D3'),'Bb':('Bb1','F2','Bb2'),'G':('G1','D2','G2'),'A':('A1','E2','A2'),'Eb':('Eb2','Bb2','Eb3'),'F':('F1','C2','F2')}; Q=lambda names,s,step: [(s+step*i,step,[m(x) for x in K[n]]) for i,n in enumerate(names.split())]
wake,fight,back=Q('D Bb G A',b,4),Q('D Bb G A D Eb A D',f,4),Q('D D A A F G A A G G D D Eb A D D',g,2)
ost=[(s+k/2,.42,ch[d],.30+.045*(s-b)/2+(.08 if k in(0,3,6) else 0)) for s,L,ch in wake for k,d in enumerate((0,1,2,1,0,1,2,1)) if s+k/2<63]+[(s+k/2,.42,ch[d],.58+.02*(s-f)/4+(.12 if k in(0,3,6) else 0)) for s,L,ch in fight for k,d in enumerate((0,1,2,1,0,1,2,1))]
ost+=[(s+k+o,l,ch[d],.70+(.14 if o==0 else 0)) for s,L,ch in back for k in(0,1) for o,l,d in((0,.44,0),(.5,.21,0),(.75,.21,2)) if s+k+o<127]          # the gallop
up=lambda p: p+12 if p<33 else p
horn=[(s,3.7,up(ch[0]),.6+.02*i) for i,(s,L,ch) in enumerate(fight)]+[(s,1.95,up(ch[0]),.72) for s,L,ch in back]; call=[(x,l*.96,p-12,q) for x,l,p,q in shape(tune(S2,f,.6),f+20)]+[(x,l*.96,p-12,min(.95,q)) for x,l,p,q in shape(tune(S1,g,.78),g+21)]
lead=shape(tune(HB,b,.46),b+14,.34)                                                                    # horn and cello together, waking
drum=[(4*i+d,1,38,v) for i in range(4) for d,v in((0,.42),(.45,.28))]+[(4*i,1,38,.34) for i in range(4,12)]+[(b+4*i+d,1,38,v+.07*i) for i in range(2) for d,v in((0,.44),(.45,.3),(2,.34))]+[(56+k*.5,.5,38,.34+.035*k) for k in range(8)]+[(60+k*.25,.3,38,.44+.035*k) for k in range(12)]
drum+=[(f+4*i+d,1.4,38,v+.02*i) for i in range(8) for d,v in((0,.86),(1.5,.6),(2,.72),(3.5,.5+.05*(i%2)))]+[(g+4*i+d,1.4,38,v) for i in range(8) for d,v in((0,.95),(.75,.5),(1.5,.7),(2,.85),(2.75,.5),(3.5,.62),(3.75,.55))]+[(c,2,38,.95),(c+8,1,38,.4),(c+8.45,1,38,.26),(c+12,1,38,.32),(c+12.45,1,38,.2)]
slam=[(f+4*i,2,2,.8) for i in range(8)]+[(f+4*i+2,1,1,.45) for i in range(4,8)]+[(g+4*i,2,2,1.) for i in range(8)]+[(g+4*i+2,1,1,.6) for i in range(8)]+[(c,2,2,1.)]   # the building slam, as the great drum's teeth
bell=[(x,3.4,m('D3'),v) for x,v in((0,.5),(a,.4),(f,.6),(g,.66),(c,.5),(c+8,.36),(c+16,.3))]
ans=shape(tune(C1,a,.44),a+22)+list(lead); cel=shape(tune('A3!:1.5 Bb3:.5 A3:1 F3:1 | G3:1.5 F3:.5 E3:2 | D3:6',c+4,.55),c+5)
s=lambda v,loose=.008: seconds(v,at,rng,loose); D={sec:{k:s(v,0) for k,v in d.items()} for sec,d in CH.items()}; P=dict(strings=s(low),ost=s(ost,.004),horn=s(horn),call=s(call),lead=s(lead,.01),drum=s(drum,.002),slam=s(slam,0),bell=s(bell,0),cello=s(cel,.012),answer=s(ans,.012))
NOTES=sorted([(x,l,p,q,'choir') for d in D.values() for k in d for x,l,p,q in d[k]]+[(x,l,p,q,'strings') for k in('strings','ost') for x,l,p,q in P[k]]+[(x,l,p,q,'horns') for k in('horn','call') for x,l,p,q in P[k]]+[(x,l,p,q,'cello') for k in('cello','answer') for x,l,p,q in P[k]]+[(x,l,p,q,'bell') for x,l,p,q in P['bell']])
grind=lambda x,k: (lambda y: np.tanh(k*y+.25)-np.tanh(.25))(x/np.abs(x).max())
def slams():
    """chunk(size,r,1) from reference/chunk_sketch.py, the owner's pick, placed on the beats"""
    G={'__name__':'x'}; W=H+'/..'; src=open(W+'/reference/chunk_sketch.py').read().split('r=np.random.default_rng(9)')[0]; keep=sys.argv; sys.argv=['x','/tmp',W]; exec(src,G); sys.argv=keep; r=np.random.default_rng(9); x=np.zeros((int((P['slam'][-1][0]+4)*R),))
    for t,l,z,v in P['slam']: y=G['chunk'](z,r,1)*v; i=max(0,int(t*R)); x[i:i+len(y)]+=y
    return x
def reverse(x,to,length):
    """a sound breathed in: the hall's own answer to a blow, backwards, ending at `to`"""
    h=hall(length*1.1,seed=8); n=int(length*R); y=np.stack([fft_conv(x[:R],h[i])[:n] for i in(0,1)],1)[::-1]; y=y/np.abs(y).max()*(np.arange(n)/n)[:,None]**1.4; o=np.zeros((int(to*R),2)); o[-n:]=y; k=int(.012*R); o[-k:]*=np.linspace(1,0,k)[:,None]; return o
if __name__=='__main__':
    out,cc,en,tmp=sys.argv[1:5]; C=H+'/../progress/capture/'; json.dump(NOTES,open(out.replace('.wav','-notes.json'),'w')); from concurrent.futures import ThreadPoolExecutor as Pool
    print(json.dumps(ear.look(NOTES))); print({k:round(at(v),2) for k,v in dict(verse=a,wake=b,fight=f,back=g,ash=c).items()})
    jobs=dict(lo=lambda:ens('bow',P['strings'],en,tmp+'/lo',attack=.5,release=.6),os=lambda:ens('bow',P['ost'],en,tmp+'/os',attack=.05,release=.10),ho=lambda:ens('brass',P['horn'],en,tmp+'/ho',attack=.35,release=.3,args=(0,.6)),ca=lambda:ens('brass',P['call'],en,tmp+'/ca',attack=.14,release=.25,args=(0,.3)),le=lambda:ens('brass',P['lead'],en,tmp+'/le',attack=.2,release=.3,args=(0,.15)),dr=lambda:ens('drum',P['drum'],en,tmp+'/dr'),be=lambda:struck(P['bell'],C+'bell.body.json',cc,tmp+'/b'),ce=lambda:held(P['cello'],C+'cello.body.json',cc,tmp+'/c'),an=lambda:held(P['answer'],C+'cello.body.json',cc,tmp+'/an'),sl=slams)
    for sec,d in D.items():
        for k,v in d.items(): jobs[(sec,k)]=lambda sec=sec,k=k,v=v: choir('S' if k=='D' else k,v,en,tmp+f'/v{sec}{k}',(VOW[sec],)*2,seed=3+ord(k),bright=.66 if sec in('fight','back') else .6)
    with Pool(4) as pool: X=dict(zip(jobs,pool.map(lambda j:j(),jobs.values())))
    parts=[(X['lo'],-27,0,.35),(grind(X['lo'],5),-36,0,.3),(X['os'],-24,.12,.3),(grind(X['os'],6),-31.5,.12,.2),(X['ho'],-26,-.1,.35),(X['ca'],-24.5,-.25,.6),(X['le'],-30,-.2,.8),(X['dr'],-23,0,.25),(X['sl'],-24.5,0,.22),(X['be'],-35,.25,1.6),(X['ce'],-27,.2,.9),(X['an'],-31.5,.25,.9),(reverse(X['sl'][int(at(f)*R):],at(63),3.4),-29,0,.3),(reverse(X['sl'][int(at(f)*R):],at(g)-.02,2.0),-31,0,.3)]
    # the choir keeps its own balance: every line was evened to one level, so sections differ only by what is written here
    for k,(db,pan) in dict(S=(0,-.12),D=(-2,.3),A=(-2.5,.2),T=(-2.5,-.3),B=(-.5,.1)).items():
        got=[(x,sec) for (sec,q),x in ((j,X[j]) for j in X if isinstance(j,tuple)) if q==k]
        y=np.zeros((max(len(x) for x,_ in got),2))
        for x,sec in got: y[:len(x)]+=x*10**(LOUD[sec]/20)
        parts.append((y,('S',db),pan,1.0))
    ref=level(next(y for y,db,pan,_ in parts if isinstance(db,tuple) and db[1]==0).mean(1))
    parts=[(x*10**(db[1]/20)/ref*level(x.mean(1))/level(x.mean(1)),20*np.log10(level(x.mean(1))/ref)+db[1]-23.5,pan,sd) if isinstance(db,tuple) else (x,db,pan,sd) for x,db,pan,sd in parts]
    # is the tune in front? the sung and blown tune against all the rest, 250 to 2500 Hz, in each part of the song
    def band(x,t0,t1): y=x.mean(1) if x.ndim>1 else x; y=y[int(t0*R):int(t1*R)]; y=y if len(y)>99 else np.zeros(100); Pw=np.abs(np.fft.rfft(y))**2; h=np.fft.rfftfreq(max(1,len(y)),1/R); return Pw[(h>250)&(h<2500)].sum()/R
    names=['lo','lo+','os','os+','ho','call','lead','dr','sl','be','ce','an','rv','rv','S','D','A','T','B']
    for nm,t0,t1,tn in(('verse',at(a),at(b),'S'),('fight',at(f),at(g),'S call'),('return',at(g),at(c),'S call')):
        E={}
        for q,(x,db,pan,_) in zip(names,parts): E[q]=E.get(q,0)+band(x,t0,t1)*10**(db/10)/level(x.mean(1) if x.ndim>1 else x)**2
        tu=sum(E[q] for q in tn.split()); print(nm,'tune over the rest, dB',round(float(10*np.log10(tu/(sum(E.values())-tu))),1),{q:round(float(10*np.log10(v/sum(E.values())+1e-9))) for q,v in E.items()})
    mix(parts,out,wet=.40,room=4.6,air=5)
