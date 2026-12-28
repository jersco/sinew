"""Ash and Candle: town at dusk. D minor, 72 to the minute. python3 ash_and_candle.py OUT.wav SINEW_CLI CAPTURE_CLI TMP
Form: 2 bars of piano, A (8), B (8, a little light: F major), A again (8). One tune, one falling bass (D C# C B A)."""
import sys,os; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H); from song import *; import ear
rng=np.random.default_rng(7)
# bass, chord root, kind, beats
A=[('D2','D',MIN,4),('C#2','A',DOM,4),('C2','D',MIN,2),('B1','G',DOM,2),('A1','A',MAJ,4),('G2','G',MIN,4),('F2','D',MIN,4),('G2','Eb',MAJ,2),('A2','A',DOM,2),('D2','D',MIN,4)]
B=[('F2','F',MAJ,4),('E2','C',DOM,4),('D2','D',MIN,4),('C2','A',MIN,4),('Bb1','Bb',MAJ,4),('A1','F',MAJ,4),('G1','G',MIN,4),('A1','A',MAJ,4)]
I=[('D2','D',MIN,4),('D2','D',MIN,4)]
TA='A4!:1.5 Bb4:.5 A4:1 F4:1 | G4!:1.5 A4:.5 G4:1 E4:1 | F4!:1.5 G4:.5 F4:1 D4:1 | E4:3 -:1 | Bb4!:1.5 C5:.5 Bb4:1 G4:1 | A4!:1.5 Bb4:.5 A4:1 F4:1 | G4!:1.5 F4:.5 E4:1 C#4:1 | D4:3 -:1'
TB='C5!:2 A4:1 C5:1 | Bb4!:2 G4:1 Bb4:1 | A4!:1.5 G4:.5 F4:1 G4:1 | E4:3 -:1 | D5!:2 Bb4:1 D5:1 | C5!:2 A4:1 F4:1 | Bb4!:1 A4:1 G4:1 F4:1 | E4:3 -:1'
CB='A3:4 | G3:4 | F3:4 | E3:3 -:1 | F3:4 | F3:4 | D3:4 | C#3:3 -:1'          # the cello under B
CA='F3:4 | E3:4 | D3:4 | C#3:3 -:1 | D3:4 | D3:4 | Eb3:2 C#3:2 | D3:4'         # and under the last A
seq=I+A+B+A; v=voice([(c[1],c[2]) for c in seq],50,64); acc=[]; bass=[]; b=0; lastA=(len(I)+len(A)+len(B))
for i,((lo,_,_,L),up) in enumerate(zip(seq,v)):
    soft=.30 if i<2 else (.34 if i<lastA else .30); bass.append((b,L,m(lo),soft+.10))
    order=[None,0,1,2,1,2,1,0][:int(L*2)] if L==4 else [None,0,1,2]
    for k,o in enumerate(order):
        if o is not None: acc.append((b+k/2,min(1.0,L-k/2),up[o],soft-.05+(.03 if k==4 else 0)))
    b+=L
end=b; a0,b0,a1=8,40,72
tuneA=shape(tune(TA,a0,.58),a0+17); tuneB=shape(tune(TB,b0,.58),b0+17); again=shape(tune(TA,a1,.5),a1+17)
pno=[n for n in bass+acc if n[0]<end-4]+tuneA+again+[(end-4,4,m('D2'),.4),(end-3.5,3.5,m('A2'),.26),(end-3,3,m('F3'),.24),(end-2.5,2.5,m('A3'),.24)]
cel=shape(tune(TB,b0,.62,-12),b0+17)+tune(CA,a1,.45); rec=shape(tune(TA,a1,.55),a1+17)
pno+=[(x,l,p,q-.2) for x,l,p,q in tuneB]                                       # the piano shadows the cello an octave above
at=clock(72,[(20,24,.10),(36,40,.22),(52,56,.10),(68,72,.28),(84,88,.10),(96,104,.55)])
bell=[(b,3.6,m('D3'),.4) for b in (0,a0,b0+8,a1,end-4)]
S={'bell':seconds(bell,at,rng,0),'piano':seconds(pno,at,rng),'cello':seconds([(x,l*1.02,p,q) for x,l,p,q in cel],at,rng,.012),'recorder':seconds([(x,l*.97,p,q) for x,l,p,q in rec],at,rng,.01)}
if __name__=='__main__':
    out,cs,cc,tmp=sys.argv[1:5]; C=H+'/../progress/capture/'
    alln=sorted((a,l,p,q,k) for k,x in S.items() for a,l,p,q in x); json.dump(alln,open(out.replace('.wav','-notes.json'),'w')); print(json.dumps(ear.look(alln))); [print(k,{q:w for q,w in ear.look([n for n in seconds(t,at,rng,0)]).items() if q in('steps','leaps','leap_back','tune_range','motif_again')}) for k,t in(('tune A',tuneA),('tune B',tuneB))]
    mix([(piano(S['piano'],cs,tmp+'/p',felt=.35,pedal=.45),-22,-.08,.55),(held(S['cello'],C+'cello.body.json',cc,tmp+'/c'),-26,.22,.8),(held(S['recorder'],C+'recorder.body.json',cc,tmp+'/r',skip=.25,attack=.05,release=.09),-29.5,-.2,1),(struck(S['bell'],C+'bell.body.json',cc,tmp+'/b'),-37,.3,1.6)],out,wet=.34,room=3.4)
