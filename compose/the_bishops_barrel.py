"""The Bishop's Barrel: a jig in D with a flat seventh, 6/8 (a beat here is one eighth). python3 the_bishops_barrel.py OUT.wav CAPTURE_CLI ENS_CLI TMP
One drunk and a lute, swaying (8 bars) | two bars of fists | the whole room, tune twice (16) | the lift (8) | the pipes' jig (16) | faster: tune, lift (16) |
a tone up and faster still: tune, lift, lift (24) | it falls over, one last chord, a cheer."""
from tavern import *
rng=np.random.default_rng(33); J0=60; at=tempo_map([(0,196),(40,190),(47.5,96),(48,366),(60,372),(204,378),(300,392),(396,410),(504,452),(540,456),(546,380),(552,210),(556,300)],.003)
TUNE='A3!:2 D4:1 D4:2 E4:1 | F#4!:2 G4:1 F#4:2 D4:1 | E4!:2 D4:1 C4:2 E4:1 | D4!:2 B3:1 A3:2.5 -:.5 | A3!:2 D4:1 D4:2 E4:1 | F#4!:2 G4:1 F#4:2 D4:1 | E4!:2 D4:1 C4:2 E4:1 | D4!:3 -:3'
LIFT='G4!:3 F#4:2 E4:1 | D4!:2 E4:1 F#4:2.5 -:.5 | E4!:3 D4:2 C4:1 | B3!:2 C4:1 D4:2.5 -:.5 | G4!:3 F#4:2 E4:1 | D4!:2 E4:1 F#4:2.5 -:.5 | E4!:2 D4:1 C4:2 E4:1 | D4!:3 -:3'
JIG='A4!:1 B4:1 C5:1 D5:2 A4:1 | F#4!:1 G4:1 A4:1 D4:2.6 -:.4 | E4!:1 F#4:1 G4:1 C5:2 G4:1 | E4!:1 F#4:1 G4:1 A4:2.6 -:.4 | A4!:1 B4:1 C5:1 D5:2 A4:1 | F#4!:1 G4:1 A4:1 D4:2.6 -:.4 | G4!:1 A4:1 B4:1 C5:1 B4:1 G4:1 | A4!:1 F#4:1 E4:1 D4:2.6 -:.4'
CH=dict(A='D D C G/A D D C D',B='G D C G G D C D',J='D D C Am D D G D'); CH={k:v.split() for k,v in CH.items()}
T={'D':('D3','A2',(57,62,66)),'C':('C3','G2',(55,60,64)),'G':('G2','D3',(55,59,62)),'A':('A2','E3',(57,61,64)),'Am':('A2','E3',(57,60,64))}
A1,A2,B1,J1,J2,A3,B2,A4,B3,B4,END=60,108,156,204,252,300,348,396,444,492,540
SEC=[(A1,'A',0,.42),(A2,'A',0,.48),(B1,'B',0,.52),(J1,'J',0,.46),(J2,'J',0,.52),(A3,'A',0,.52),(B2,'B',0,.56),(A4,'A',2,.58),(B3,'B',2,.62),(B4,'B',2,.66)]; lute=[]; bass=[]
for i,c in enumerate(CH['A']):               # the lute alone: a slow rocking boat
    for j,x in enumerate(c.split('/')):
        b,f,t=T[x]; h=6/len(c.split('/')); q=6*i+3*j; lute+=[(q,2.6,m(b),.5)]+[(q+1+k*.12,1.6,p,.34) for k,p in enumerate(t)]+([(q+3,2.6,m(f),.42)]+[(q+4+k*.12,1.6,p,.3) for k,p in enumerate(t)] if h==6 else [])
for s,k,up,v in SEC:
    for i,c in enumerate(CH[k]):
        X=c.split('/')
        for h in(0,1):
            b,f,t=T[X[min(h,len(X)-1)]]; r=m(b) if h==0 or len(X)>1 else m(f); q=s+6*i+3*h; lute+=[(q,1.6,r+up,v+.1)]+[(q+2,.8,p+up,v-.02*n_) for n_,p in enumerate(t)]+([(q+1,.6,t[1]+up,v-.16)] if k=='J' else []); bass+=[(q,1.7,r+up,v+.12),(q+2,.7,r+up,v-.08)]
solo=shape(tune(TUNE.replace('A3:2.5 -:.5','A3:2.2 -:.8'),0,.56),14,.16)
ch=[tune(TUNE,A1,.74),tune(TUNE,A2,.78),tune(LIFT,B1,.82),tune(TUNE,A3,.8),tune(LIFT,B2,.85),tune(TUNE,A4,.84,2),tune(LIFT,B3,.88,2),tune(LIFT,B4,.9,2)]; MIXO=(2,4,6,7,9,11,0); hi=[(p+2)%12 for p in MIXO]
thirds=up3(tune(LIFT,B1,.76),MIXO)+up3(tune(LIFT,B2,.8),MIXO)+up3(tune(LIFT,B3,.84,2),hi)+up3(tune(LIFT,B4,.86,2),hi)
jig=tune(JIG,J1,.64)+tune(JIG,J2,.7); pipe=tune(JIG,J2,.62)+[(a,l,p+12,v-.14) for a,l,p,v in ch[4]+ch[6]+ch[7]]; rec=[(a,l,p+12,v-.1) for a,l,p,v in tune(JIG,J1,.6) if p+12<=86]+[(a,l,p+12,.5) for a,l,p,v in up3(tune(JIG,J2,.5),MIXO) if p+12<=86]+tune(JIG,A4,.5,2)+tune(JIG,A3,.46)
drone=[(J1,96,50,.5),(J1,96,57,.4)]
B_=lambda a,b: range(a,b,6); full=[*B_(A1,END)]
stomp=[(48,1),(51,1.05),(54,1),(56,.9),(57,1.1)]+[(b+q,v) for b in full for q,v in((0,1),(3,.72))]+[(END,1.2),(END+3,1.),(END+6,1.),(END+12,1.4)]
clap=[(b+3,.9) for b in full if not J1<=b<J1+24]+[(b+5,.5) for b in[*B_(B1,J1),*B_(B2,A4),*B_(B3,END)]]
table=[(48,1.),(51,1.),(54,.9),(56,.8),(57,1.1)]+[(b+q,v) for b in[*B_(A1,J1),*B_(J2,END)] for q,v in((0,.6),(2,.4),(3,.6),(5,.4))]+[(A4-6+q,.6+.1*q) for q in range(5)]+[(END,1.),(END+3,.9),(END+6,.9),(END+12,1.3)]
boom=[(b+q,2,38,v) for b in full for q,v in((0,.6),(3,.42))]+[(48,2,38,.7),(51,2,38,.7),(END+12,2,38,.95)]
hey=[(57.1,.95),(A1+45,.9),(A2+45,.95),(B1+45,1.),(J1+22.7,.7),(J2-2.9,.85),(J2+45,.9),(A3+45,.95),(B2+45,1.),(A4-1.2,1.),(A4+45,1.),(B3+45,1.),(B4+45,1.05),(END+12,1.1)]
fin=[(END+k,2,p,.75) for k in(0,3,6) for p in(52,59,64)]+[(END+12,8,p,.85) for p in(40,52,59,64,68)]; final=[(END,2.6,64,.85),(END+3,2.6,66,.85),(END+6,5.4,63,.88),(END+12,9,64,.95)]
s=lambda v,loose=.007: seconds(v,at,rng,loose); P=dict(lute=s(lute+fin),cello=s(bass+[(END,2.4,40,.8),(END+3,2.4,42,.8),(END+6,5.2,47,.8),(END+12,8,40,.9)],.004),solo=s(solo,.03),chorus=s(sum(ch,[])+final,0),third=s(thirds,0),riff=s(jig,.004),shawm=s(pipe,.007),recorder=s(rec,.007),drone=s(drone,0))
NAMED=dict(alone=0,fists=48,room=A1,lift=B1,jig=J1,faster=A3,up=A4,last=B4,falls=END,chord=END+12)
if __name__=='__main__':
    out,cc,en,tmp=sys.argv[1:5]; N=report(P,[n for n in P['chorus'] if n[0]<at(J1)-.05],NAMED,at)
    if out!='-':
        json.dump(sorted([(a,l,p,v,dict(solo='choir',chorus='choir',third='choir',riff='hurdy-gurdy',drone='hurdy-gurdy').get(k,k)) for a,l,p,v,k in N]),open(out.replace('.wav','-notes.json'),'w'))
        from concurrent.futures import ThreadPoolExecutor as Pool; wu=at(A4)-.05; cut=lambda v,f:[n for n in v if f(n[0]>=wu)]; early,late=lambda x:not x,lambda x:x; hs=lambda ev:[(at(b),v) for b,v in ev]
        J=dict(lute=lambda:stock('lute',P['lute'],cc,tmp+'/lute',.5,.25),cello=lambda:stock('cello',P['cello'],cc,tmp+'/cello',.75,.1),riff=lambda:stock('hurdygurdy',P['riff'],cc,tmp+'/riff',.7,.55),shawm=lambda:stock('shawm',P['shawm'],cc,tmp+'/shawm',.45,.5),rec=lambda:stock('recorder',P['recorder'],cc,tmp+'/rec',.4,.2),drone=lambda:stock('hurdygurdy',P['drone'],cc,tmp+'/drone',.5,.5),
            solo=lambda:said(choir('T',P['solo'],en,tmp+'/solo',('o','a'),n=1,attack=.09,release=.2,breath=.32,bright=.75,vib=(38,38)),P['solo'],.5,.07),chorus=lambda:gang(cut(P['chorus'],early),en,tmp+'/c1',('a','o'),men=8,low=6,third=cut(P['third'],early)),last=lambda:gang(cut(P['chorus'],late),en,tmp+'/c2',('a','a'),men=8,low=6,women=5,third=cut(P['third'],late),seed=5),
            hey=lambda:shouts(hs(hey),en,tmp+'/hey'),cheer=lambda:cheer(at(END+12)+.25,en,tmp+'/cheer',n=44,span=2.8),boom=lambda:ens('drum',[(a,.35,p,v) for a,l,p,v in s(boom,0)],en,tmp+'/dr'),boots=lambda:boots(hs(stomp)),hands=lambda:hands(hs(clap)),tables=lambda:tables(hs(table)))
        with Pool(3) as pool: X=dict(zip(J,pool.map(lambda k:J[k](),J)))
        mix([(X['lute'],-27.5,-.3,.3),(X['cello'],-27,.05,.2),(X['riff'],-25,.2,.35),(X['shawm'],-28,-.35,.35),(X['rec'],-30,.45,.5),(X['drone'],-33,.1,.3),(X['solo'],-24,.05,.45),(X['chorus'],-21,0,.4),(X['last'],-19.5,0,.4),(X['hey'],-24,0,.5),(X['cheer'],-24,0,.6),(X['boom'],-26,0,.2),(X['boots'],-23.5,0,.25),(X['hands'],-28,0,.35),(X['tables'],-27.5,0,.3)],out,wet=.24,room=1.1,air=3)
