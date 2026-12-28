"""Calm music for the game: few notes, long rests, no words. Three seamless loops, all from the town tune.
town_calm  72 bpm, 32 bars, 106.7 s: a felted piano and a cello take turns, two bars of nothing but a chord between them
night_calm 60 bpm, 24 bars,  96.0 s: a low hum, a far bell, a cello alone
threat_calm 75 bpm, 16 bars, 51.2 s: Blood Vigil's threat loop with most taken away; same clock and chords, so the game can fade between them
python3 calm.py SINEW_CLI OUTDIR TMP"""
import sys,os; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H); from song import *; import ear
from concurrent.futures import ThreadPoolExecutor
B4=lambda bar: bar*4
def line(*xs,am=.10): return [n for bar,text,v in xs for n in (lambda t: shape(t,t[0][0]+5,am))(tune(text,B4(bar),v))]
# ---- town
TOWN_P=line((2,'A4:3 Bb4:1 | A4:2 F4:2 | G4:2 E4:2 | F4:3',.36),(14,'C5:3 D5:1 | C5:2 A4:2 | Bb4:3 C5:1 | A4:3',.36),(24,'A4:3 Bb4:1 | A4:2 F4:2 | G4:1 F4:1 E4:2 | D4:4',.33))
TOWN_C=line((8,'A3:3 Bb3:1 | A3:2 F3:2 | G3:3 F3:1 | E3:3.5',.5),(20,'D4:3 Eb4:1 | D4:2 Bb3:2 | C4:2 G3:2 | A3:3.5',.5))
# bar, bass, two soft notes over it: one chord, let ring
TOWN_H=[(0,'D2 A2 F3',2),(2,'D2 A2 F3',1),(3,'F2 C3 A3',1),(4,'C2 G2 E3',1),(5,'D2 A2 F3',1),(6,'Bb1 F2 D3',2),(8,'D2 A2 D3',1),(9,'Bb1 F2 D3',1),(10,'G1 D2 Bb2',1),(11,'A1 E2 C#3',1),(12,'D2 A2 F3',2),
 (14,'F2 C3 A3',1),(15,'A1 E2 C3',1),(16,'G2 D3 Bb3',1),(17,'F2 C3 F3',1),(18,'C2 G2 E3',2),(20,'Bb1 F2 D3',1),(21,'G1 D2 G2',1),(22,'C2 G2 E3',1),(23,'A1 E2 C#3',1),(24,'D2 A2 F3',1),(25,'Bb1 F2 D3',1),(26,'A1 E2 C#3',1),(27,'D2 A2 F3',2),(30,'A1 E2 C#3',2)]
def rolled(H_,v): return [(B4(b)+k*(.5 if L>1 else .34),min(4*L,7)-k*.5,m(p),v-.05*(k>0)) for b,ch,L in H_ for k,p in enumerate(ch.split())]
# ---- night
NIGHT_T=line((2,'A3:6 Bb3:2 | A3:4 F3:4 | G3:4 E3:4',.44),(18,'Bb3:4 A3:4 | G3:4 E3:4 | D3:4',.40)); NIGHT_B=line((2,'D3:8 | D3:4 D3:4 | C3:4 C3:4',.42),(18,'G2:4 D3:4 | Bb2:4 A2:4 | D3:4',.38))
NIGHT_C=line((11,'D4:3 Eb4:1 | D4:2 Bb3:2 | C4:3 D4:1 | C4:2 A3:2 | Bb3:2 G3:2 | A3:4',.46)); NIGHT_L=[(0,10,m('D2'),.3),(0,10,m('A2'),.24),(36,7.8,m('D2'),.28),(36,7.8,m('A2'),.22),(44,7.8,m('G2'),.26),(52,7.8,m('F2'),.26),(60,3.8,m('G2'),.24),(64,6,m('A1'),.26),(88,8,m('D2'),.26),(88,8,m('A2'),.2)]
NIGHT_BELL=[(0,8,m('D3'),.34),(36,8,m('D3'),.26)]
# ---- threat: the same chords as Blood Vigil's, only their bones
VIG_L=[(0,16,m('D2'),.34),(0,16,m('A2'),.26)]+[(16+b*4,4*l-.1,m(p),.32) for b,l,p in((0,1,'D2'),(1,1,'C#2'),(2,1,'C2'),(3,1,'A1'),(4,1,'G2'),(5,1,'F2'),(6,1,'A1'),(7,1,'D2'),(8,1,'D2'),(9,1,'Bb1'),(10,1,'G2'),(11,.8,'A1'))]
VIG_H=line((4,'A3:4 | G3:4 | F3:4 | E3:3.4',.40),(8,'Bb3:4 | A3:4 | G3:2 E3:2 | D3:3.4',.40)); VIG_D=[(B4(b)+o,1,38,v) for b in(0,2,4,8,12,14) for o,v in((0,.36),(.45,.22))]
P=lambda ins,v,gain,pan=0,**ct: dict(instrument=ins,gain=gain,pan=pan,controls={k:[[0,q]] for k,q in ct.items()},notes=[[round(b,3),round(l,3),p,round(float(v_),3)] for b,l,p,v_ in sorted(v)])
SONGS=dict(
 town_calm=dict(title='Town, calm',bpm=72,bars=32,color='8fa3c4',about='A few notes, then room',room=(.75,.5,.28),parts=dict(piano=P('piano',rolled(TOWN_H,.32)+TOWN_P,.8,-.05,felt=.85,pedal=.6),cello=P('cello',TOWN_C,.62,.2,bow=.3,vibrato=.45))),
 night_calm=dict(title='Night, calm',bpm=60,bars=24,color='5b6a8f',about='A low hum, a far bell',room=(.95,.5,.36),parts=dict(hum=P('choir',NIGHT_T+NIGHT_B,.75,0,vowel=0,breath=.3),cello=P('cello',NIGHT_C,1.0,.2,bow=.25,vibrato=.45),low=P('strings',NIGHT_L,1.1,0,bridge=.05,pressure=.35,vibrato=.2),bell=P('greatbell',NIGHT_BELL,2.0,-.2,strike=.15,size=.6))),
 threat_calm=dict(title='Threat, calm',bpm=75,bars=16,color='5c3a44',about='Blood Vigil, only its bones',room=(.95,.45,.34),parts=dict(low=P('strings',VIG_L,1.0,0,bridge=.08,pressure=.4,vibrato=.2),hum=P('choir',VIG_H,.6,0,vowel=0,breath=.3),heart=P('taiko',VIG_D,.4,0,size=.45,hit=.3))))
def score(s,parts): z=s['room']; return dict(title=s['title'],subtitle=s['about'],seed=21,room=dict(size=z[0],damp=z[1],wet=z[2]),scenes=[dict(name=s['title'],about=s['about'],color=s['color'],bpm=s['bpm'],beats_per_bar=4,bars=s['bars'],parts=parts)])
def scaled(parts,k): return [dict(p,gain=round(p['gain']*k,4)) for p in parts]
def notes(s): k=60/s['bpm']; return [(b*k,l*k,p,v,n) for n,q in s['parts'].items() for b,l,p,v in q['notes']]
def under(x,ratio=.5):
    """lies under a game: what stands out is held back, slowly and round the loop, so there is still no seam"""
    def round_(e,w): k=np.zeros(len(e)); h=np.hanning(2*w+1); k[:2*w+1]=h/h.sum(); k=np.roll(k,-w); return np.maximum(np.fft.irfft(np.fft.rfft(e)*np.fft.rfft(k),len(e)),0)
    for w,r in((int(.35*R),ratio),(int(.02*R),ratio)): e=np.sqrt(round_((x**2).mean(1),w))+1e-7; m=np.sqrt((x**2).mean()); x=x*round_(np.minimum(1,(m/e)**r),w//2)[:,None]
    return x
def level_of_threat():
    y=sum(load(H+f'/../music/blood-vigil-loops/threat-{k}.wav') for k in('low','choir','drums','strings_brass')); return float(20*np.log10(np.sqrt((y**2).mean())))
if __name__=='__main__':
    cli,out,tmp=sys.argv[1:4]; os.makedirs(out,exist_ok=True)
    for n,s in SONGS.items():
        r=ear.look(notes(s)); on=sorted((b,b+l) for q in s['parts'].values() for b,l,_,_ in q['notes']); print(n,json.dumps(r)); print('   notes a minute',round(len(on)/(s['bars']*4/s['bpm'])))
    for k,v in dict(town_piano=TOWN_P,town_cello=TOWN_C,night_hum=NIGHT_T,night_cello=NIGHT_C).items(): r=ear.look([(b,l,p,q,'t') for b,l,p,q in v]); print('  ',k,{q:r[q] for q in('steps','leaps','motif_again') if q in r})
    def run(j):
        n,part=j; s=SONGS[n]; d=f'{tmp}/{n}-{part}'; os.makedirs(d,exist_ok=True); json.dump(score(s,scaled([p for k,p in s['parts'].items() if part in('all',k)],.25)),open(d+'/s.json','w')); r=subprocess.run([cli,'render',d+'/s.json','-o',d,'--loop','0'],capture_output=True,text=True); assert r.returncode==0,r.stdout+r.stderr; return load(d+'/loop-0.wav')
    jobs=[(n,p) for n,s in SONGS.items() for p in['all',*s['parts']]]; X=dict(zip(jobs,ThreadPoolExecutor(4).map(run,jobs)))
    for n,s in SONGS.items():
        x=X[n,'all']; want=round(s['bars']*4*60/s['bpm']*R); assert len(x)==want,(len(x),want); x=under(x)
        want_db=level_of_threat()-6 if n=='threat_calm' else dict(town_calm=-26,night_calm=-24)[n]; g=10**(want_db/20)/float(np.sqrt((x**2).mean())); x=x*g; assert np.abs(x).max()<.89; save(f'{out}/{n}.wav',x); subprocess.run(['ffmpeg','-v','error','-y','-i',f'{out}/{n}.wav','-c:a','libopus','-b:a','128k','-metadata','title='+s['title'],f'{out}/{n}.opus'],check=True); print(n,round(len(x)/R,2),'s','peak',round(float(np.abs(x).max()),3),'parts dB',{k:round(20*np.log10(level(X[n,k].mean(1))),1) for k in s['parts']})
        st=np.abs(np.diff(x,axis=0)); print('   seam / 99th step',[round(float(abs(x[0,c]-x[-1,c])/np.percentile(st[:,c],99)),2) for c in(0,1)],'level per 8 s',[round(float(20*np.log10(x[i:i+8*R].std()+1e-9)),1) for i in range(0,len(x)-4*R,8*R)])
        json.dump(score(s,list(s['parts'].values())),open(H+f'/../sinew/scores/{n}.json','w'))
