"""The Crooked Saint: a village dance by firelight, D dorian, 6/8 (a beat here is one eighth). python3 crooked_saint.py OUT.wav CAPTURE_CLI ENS_CLI TMP
Drone and lute (4 bars) | the tune, recorder (8) | again, with a dulcimer (8) | the shawm answers (8) | the tune, everyone (8) | the drone alone (3)."""
import sys,os; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H); from song import *; import ear
rng=np.random.default_rng(4); at=clock(258,[(210,216,.10),(222,234,.35)],drift=.006)
A='D5!:2 E5:1 F5:2 E5:1 | D5:2 C5:1 A4:3 | C5!:2 D5:1 E5:2 D5:1 | B4:2 A4:1 G4:2.6 -:.4 | D5!:2 E5:1 F5:2 E5:1 | C5:2 B4:1 A4:2 G4:1 | A4:2 B4:1 C5:2 E5:1 | D5:5 -:1'
A2='F4:2 G4:1 A4:2 G4:1 | F4:2 E4:1 F4:3 | E4:2 F4:1 G4:2 F4:1 | G4:2 F4:1 D4:2.6 -:.4 | F4:2 G4:1 A4:2 G4:1 | E4:2 D4:1 C4:2 E4:1 | C4:2 D4:1 E4:2 G4:1 | F4:5 -:1'       # a second voice, a sixth or a third under
B_='A4!:3 G4:2 F4:1 | G4:2 F4:1 E4:3 | F4!:3 E4:2 D4:1 | E4:2 D4:1 C4:2.6 -:.4 | A4!:3 G4:2 F4:1 | G4:2 F4:1 E4:2 F4:1 | E4:2 D4:1 C4:2 E4:1 | D4:5 -:1'
K=dict(D='D3 A3 D4 F4 D4 A3',C='C3 G3 C4 E4 C4 G3',G='G2 D3 G3 B3 G3 D3',A='A2 E3 A3 C4 A3 E3',F='F2 C3 F3 A3 F3 C3'); ca,cb='D D C G D A A D'.split(),'F C D A F C A D'.split()
i0,a1,a2,b1,a3,o,end=0,24,72,120,168,216,234; bars=[(i0+6*i,'D') for i in range(4)]+[(s+6*i,c) for s,cs in((a1,ca),(a2,ca),(b1,cb),(a3,ca)) for i,c in enumerate(cs)]
lute=[(s+k,2.4 if k==0 else 1.5,m(n),(.62 if k==0 else .46 if k==3 else .36)+(.06 if s>=b1 else 0)) for s,c in bars for k,n in enumerate(K[c].split())]+[(o,6,m('D3'),.6),(o,6,m('A3'),.45),(o+.15,6,m('D4'),.42)]
rec=shape(tune(A,a1,.52),a1+27)+shape(tune(A,a2,.56),a2+27)+shape(tune(A,a3,.64),a3+27)
shawm=shape(tune(B_,b1,.6),b1+25)+shape(tune(A2,a3,.5),a3+27)
dul=[(s+k,2,m(n)+12,.34+(.07 if k in(1,4) else 0)) for s,c in bars if a2<=s<b1 or s>=a3 for k,n in((1,K[c].split()[2]),(2,K[c].split()[3]),(4,K[c].split()[2]),(5,K[c].split()[1]))]
drone=[(0,o+15,m('D3'),.5),(0,o+15,m('A3'),.36)]; pulse=[(s+k,.8,m('D3'),v) for s,c in bars if s>=a1 for k,v in((0,.7),(3,.5),(5,.36))]          # the dog on the wheel buzzes the rhythm
bell=[(x,9,m('D4'),v) for x,v in((0,.4),(a1,.34),(b1,.45),(a3,.5),(o,.45))]
drum=[(s+k,1,p,v) for s,c in bars if s>=a2 for k,p,v in((0,40,.62 if s>=b1 else .5),(3,45,.4),(5,45,.26))]+[(s+k,1,45,.2) for s,c in bars if s>=a3 for k in(1,4)]+[(o,2,38,.6)]
s=lambda v,loose=.007: seconds(v,at,rng,loose); P=dict(lute=s(lute),recorder=s(rec,.01),shawm=s(shawm,.01),dulcimer=s(dul,.008),drone=s(drone,0),pulse=s(pulse,.003),bells=s(bell,0),drum=s(drum,.003))
NOTES=sorted([(x,l,p,q,{'drone':'hurdy-gurdy','pulse':'hurdy-gurdy'}.get(k,k)) for k in P if k!='drum' for x,l,p,q in P[k]])
def stock(name,notes,cli,tmp,c0=.5,c1=.3,seed=5):
    os.makedirs(tmp,exist_ok=True); json.dump([[round(a,4),round(l,4),p,round(v,3)] for a,l,p,v in sorted(notes)],open(tmp+'/n.json','w')); subprocess.run([cli,'stock',name,tmp+'/n.json','-o',tmp+'/h.wav','--c0',str(c0),'--c1',str(c1),'--seed',str(seed)],check=True,capture_output=True); return load(tmp+'/h.wav')
def soft(x,notes,tau):                       # a plucked note that swells in some milliseconds instead of starting at once
    y=x.copy(); n=int(.03*R)
    for a,*_ in notes: i=int(a*R); u=np.arange(n)/R; k=min(n,len(y)-i); y[i:i+k]*=(.35+.65*(1-np.exp(-(u/tau)**2)))[:k,None] if k>0 else 1
    return y
if __name__=='__main__':
    out,cc,en,tmp=sys.argv[1:5]; json.dump(NOTES,open(out.replace('.wav','-notes.json'),'w')); print(json.dumps(ear.look(NOTES))); t=ear.look([(x,l,p,q,'t') for x,l,p,q in P['recorder']]); print('tune',{k:t[k] for k in('steps','leaps','motif_again')}); print({k:round(at(v),2) for k,v in dict(tune=a1,again=a2,shawm=b1,all=a3,out=o).items()})
    from concurrent.futures import ThreadPoolExecutor as Pool; J=dict(lute=('lute',.35,.15),recorder=('recorder',.35,.2),shawm=('shawm',.3,.35),dulcimer=('dulcimer',.12,.3),drone=('hurdygurdy',.35,.1),pulse=('hurdygurdy',.6,.75),bells=('bells',.3,.8))
    with Pool(4) as pool: X=dict(zip(J,pool.map(lambda k: stock(J[k][0],P[k],cc,tmp+'/'+k,*J[k][1:]),J)))
    dr=ens('drum',[(a,.35,p,v) for a,l,p,v in P['drum']],en,tmp+'/dr')
    mix([(X['lute'],-24.5,-.25,.35),(X['recorder'],-23,.1,.6),(X['shawm'],-25,-.12,.5),(soft(X['dulcimer'],P['dulcimer'],.007),-32,.4,.5),(X['drone'],-31,0,.4),(X['pulse'],-31,.15,.3),(X['bells'],-33,-.35,1.2),(dr,-25,0,.3)],out,wet=.26,room=1.9,air=2.5)
