"""One More for the Dead: a drinking song with boots and fists, A minor, 4/4 with a lilt. python3 one_more_for_the_dead.py OUT.wav CAPTURE_CLI ENS_CLI TMP
Boots (4 bars) | riff (8) | one calls, the room answers (8) | chorus (8) | riff (8) | call (8) | chorus (8) | boots and a low hum (8) | chorus a tone up, twice (16) | the last blow and a cheer."""
from tavern import *
rng=np.random.default_rng(21); base=tempo_map([(0,126),(208,130),(239,130),(240,133),(303,140),(310,138)]); at=lambda b: base(np.floor(b)+(lambda f: f*1.16 if f<=.5 else .58+(f-.5)*.84)(b-np.floor(b)))
CALL='E4!:1 E4:.5 D4:.5 C4:.5 D4:.5 E4:1 | D4:1 C4:.5 B3:.5 A3:1.5 -:.5 | -:8 | E4!:1 E4:.5 D4:.5 C4:.5 D4:.5 E4:1 | F4:1 E4:.5 D4:.5 C4:1.5 -:.5 | -:8'
ANSW='-:8 | G3!:1 A3:1 B3:1.7 -:.3 | C4:1 B3:1 A3:1.5 -:.5 | -:8 | D4!:1 C4:1 B3:1.7 -:.3 | B3:1 G#3:1 A3:1.5 -:.5'
CHOR='A3!:1 A3:.5 B3:.5 C4:1 A3:1 | B3!:1 B3:.5 A3:.5 G3:1.5 -:.5 | C4!:1 C4:.5 D4:.5 E4:1 C4:1 | D4!:1 D4:.5 C4:.5 B3:1.5 -:.5 | F4!:1 F4:.5 E4:.5 D4:1 F4:1 | E4!:1 E4:.5 D4:.5 C4:1.5 -:.5 | A3!:1 A3:.5 B3:.5 C4:1 B3:1 | A3!:2 -:2'
RIFF='A4!:.5 B4:.5 C5:.5 A4:.5 B4:.5 G4:.5 E4:1 | A4!:.5 B4:.5 C5:.5 B4:.5 A4:.5 G4:.5 E4:1 | G4!:.5 A4:.5 B4:.5 G4:.5 A4:.5 B4:.5 D5:1 | C5!:.5 B4:.5 A4:.5 G4:.5 A4:1.5 -:.5 | A4!:.5 B4:.5 C5:.5 A4:.5 B4:.5 G4:.5 E4:1 | F4!:.5 G4:.5 A4:.5 B4:.5 C5:.5 A4:.5 F4:1 | G4!:.5 A4:.5 B4:.5 D5:.5 B4:.5 A4:.5 G4:1 | B4!:.5 A4:.5 G#4:.5 B4:.5 A4:1.5 -:.5'
CH=dict(V='Am Am G Am Am F G E/Am',C='Am G C G F C Am/E Am',R='Am Am G Am Am F G E/Am'); CH={k:v.split() for k,v in CH.items()}
T={'Am':('A2','E3',(57,60,64)),'G':('G2','D3',(55,59,62)),'C':('C3','G3',(55,60,64)),'F':('F2','C3',(57,60,65)),'E':('E2','B2',(56,59,64))}
I,R1,V1,C1,R2,V2,C2,H_,C3,C4,END=0,16,48,80,112,144,176,208,240,272,304
def harm(s,kind,up=0):
    o=[]
    for i,c in enumerate(CH[kind]):
        for j,x in enumerate(c.split('/')): L=4/len(c.split('/')); b,f,t=T[x]; o.append((s+4*i+j*L,L,m(b)+up,m(f)+up,tuple(p+up for p in t)))
    return o
songs=[(R1,'R',0,.42),(V1,'V',0,.34),(C1,'C',0,.5),(R2,'R',0,.5),(V2,'V',0,.42),(C2,'C',0,.56),(C3,'C',2,.62),(C4,'C',2,.68)]; lute=[]; bass=[]
for s,k,up,v in songs:
    for b,L,r,f,t in harm(s,k,up):
        lute+=[(b,.9,r,v+.1)]+([(b+2,.9,f,v)] if L==4 else [])+[(b+q,.45,p,v-(.02 if q%1==0 else .12)-.02*i) for q in((1,1.5,3,3.5) if L==4 else (1,1.5)) for i,p in enumerate(t)]
        if k!='V': bass+=[(b,1.45,r,v+.08),(b+1.5,.45,r,v-.06)]+([(b+2,1.45,f if f-12<36 else f-12,v+.02),(b+3.5,.45,r,v-.06)] if L==4 else [])
solo=shape(tune(CALL,V1,.6),V1+16,.1)+shape(tune(CALL,V2,.64),V2+16,.1); answ=tune(ANSW,V1,.66)+tune(ANSW,V2,.7); hum=tune(CHOR,H_,.44)
ch=[tune(CHOR,C1,.72),tune(CHOR,C2,.76),tune(CHOR,C3,.82,2),tune(CHOR,C4,.86,2)]; MINOR=(9,11,0,2,4,5,7); thirds=up3(tune(CHOR,C2,.7),MINOR)+up3(tune(CHOR,C3,.8,2),[(p+2)%12 for p in MINOR])+up3(tune(CHOR,C4,.84,2),[(p+2)%12 for p in MINOR])
riff=tune(RIFF,R1,.6)+tune(RIFF,R2,.7); shawm=tune(RIFF,R2,.6)+[(a,l,p+12,v-.1) for a,l,p,v in tune(CHOR,C3,.62,2)+tune(CHOR,C4,.68,2)]
rec=[(a,l,p,v) for a,l,p,v in up3(tune(RIFF,R2,.5),MINOR)]+[(a,l,p+12,.5) for a,l,p,v in up3(tune(CHOR,C4,.5,2),[(p+2)%12 for p in MINOR])]+tune('-:8 | -:.5 E5:.5 D5:.5 C5:.5 B4:1 -:1 | -:.5 E5:.5 D5:.5 C5:.5 A4:1 -:1 | -:8 | -:.5 B4:.5 C5:.5 D5:.5 G4:1 -:1',V2,.46)
drone=[(8,8,57,.4),(R1,28,57,.5),(R2,28,57,.5)]+[(s+4*i,4,57+u,.42) for s,k,u,_ in songs if k=='C' for i in(0,2,4,5,7)]
bar=lambda a,b: range(a,b,4); full=[*bar(R1,V1),*bar(C1,V2),*bar(C2,H_),*bar(C3,END)]; soft_=[*bar(I,R1),*bar(V1,C1),*bar(V2,C2),*bar(H_,C3-4)]
stomp=[(b+q,v) for b in full for q,v in((0,1),(2,.85),(3.5,.5))]+[(b+q,v*(.6+.4*(b-H_)/32 if b>=H_ else .8)) for b in soft_ for q,v in((0,1),(2,.85))]+[(END,1.2),(END+1,.9),(END+1.5,.9),(END+2,1.3)]
clap=[(b+q,v) for b in full for q,v in((1,.9),(3,1))]+[(b+q,.65) for b in soft_ if b>=8 for q in(1,3)]
table=[(b+q,v) for b in[*bar(C1,R2),*bar(C2,H_),*bar(C3,END)] for q,v in((0,.7),(.5,.35),(1,.5),(2,.7),(2.5,.35),(3,.5))]+[(C3-4+q,.6+.12*i) for i,q in enumerate((0,.5,1,1.5,2,2.5))]+[(END,1),(END+1,.9),(END+1.5,.9),(END+2,1.2)]
boom=[(b+q,2,38,v) for b in full for q,v in((0,.62),(2,.5))]+[(END+2,2,38,.9)]
hey=[(R1-1,.85),(V1-1,.8),(C1+30,.95),(C1+31,.95),(R2+15.0,.8),(R2+31,.85),(C2+30,.95),(C2+31,.95),(C3-1,1.),(C3+30,1.),(C3+31,1.),(C4+30,1.),(C4+31,1.),(END+2,1.05)]
fin=[(END,.9,p,.7) for p in(47,54,62,66)]+[(END+1,.4,47,.6),(END+1.5,.4,47,.6)]+[(END+2,3,p,.8) for p in(47,54,59,62,66)]
s=lambda v,loose=.008: seconds(v,at,rng,loose); P=dict(lute=s(lute+fin),cello=s(bass+[(END,.9,47,.75),(END+1,.4,47,.7),(END+1.5,.4,47,.7),(END+2,2.4,47,.8)],.005),solo=s(solo,.02),answer=s(answ,0),hum=s(hum,0),chorus=s(sum(ch,[]),0),third=s(thirds,0),riff=s(riff,.004),shawm=s(shawm,.008),recorder=s(rec,.008),drone=s(drone,0))
NAMED=dict(boots=0,riff=R1,call=V1,chorus=C1,riff2=R2,call2=V2,chorus2=C2,hum=H_,up=C3,women=C4,end=END)
if __name__=='__main__':
    out,cc,en,tmp=sys.argv[1:5]; N=report(P,[n for n in P['chorus'] if n[0]<at(R2)],NAMED,at)
    if out!='-':
        json.dump(sorted([(a,l,p,v,dict(solo='choir',answer='choir',hum='choir',chorus='choir',third='choir',riff='hurdy-gurdy',drone='hurdy-gurdy').get(k,k)) for a,l,p,v,k in N]),open(out.replace('.wav','-notes.json'),'w'))
        from concurrent.futures import ThreadPoolExecutor as Pool; w4=at(C4); c12=[n for n in P['chorus'] if n[0]<w4-.05]; c4=[n for n in P['chorus'] if n[0]>=w4-.05]; t12=[n for n in P['third'] if n[0]<w4-.05]; t4=[n for n in P['third'] if n[0]>=w4-.05]; hs=lambda ev:[(at(b),v) for b,v in ev]
        J=dict(lute=lambda:stock('lute',P['lute'],cc,tmp+'/lute',.5,.35),cello=lambda:stock('cello',P['cello'],cc,tmp+'/cello',.75,.1),riff=lambda:stock('hurdygurdy',P['riff'],cc,tmp+'/riff',.7,.6),shawm=lambda:stock('shawm',P['shawm'],cc,tmp+'/shawm',.45,.5),rec=lambda:stock('recorder',P['recorder'],cc,tmp+'/rec',.4,.2),drone=lambda:stock('hurdygurdy',P['drone'],cc,tmp+'/drone',.5,.5),
            solo=lambda:said(choir('T',P['solo'],en,tmp+'/solo',('a','o'),n=1,attack=.04,release=.12,breath=.3,bright=.85,vib=(26,26)),P['solo'],.6),answer=lambda:gang(P['answer'],en,tmp+'/an',('a','o')),hum=lambda:gang(P['hum'],en,tmp+'/hum',('u','o'),men=4,low=7),chorus=lambda:gang(c12,en,tmp+'/c12',('o','a'),men=8,low=6,third=t12),last=lambda:gang(c4,en,tmp+'/c4',('a','a'),men=8,low=6,women=5,third=t4,seed=5),
            hey=lambda:shouts(hs(hey),en,tmp+'/hey'),cheer=lambda:cheer(at(END+2)+.12,en,tmp+'/cheer'),boom=lambda:ens('drum',[(a,.35,p,v) for a,l,p,v in s(boom,0)],en,tmp+'/dr'),boots=lambda:boots(hs(stomp)),hands=lambda:hands(hs(clap)),tables=lambda:tables(hs(table)))
        with Pool(3) as pool: X=dict(zip(J,pool.map(lambda k:J[k](),J)))
        mix([(X['lute'],-28,-.3,.3),(X['cello'],-27,.05,.2),(X['riff'],-25,.2,.35),(X['shawm'],-28,-.35,.35),(X['rec'],-30,.45,.5),(X['drone'],-33,.1,.3),(X['solo'],-23,0,.4),(X['answer'],-22.5,0,.4),(X['hum'],-27,0,.6),(X['chorus'],-21,0,.4),(X['last'],-19.5,0,.4),(X['hey'],-24,0,.5),(X['cheer'],-25,0,.6),(X['boom'],-25,0,.2),(X['boots'],-23,0,.25),(X['hands'],-27.5,0,.35),(X['tables'],-28,0,.3)],out,wet=.24,room=1.1,air=3)
