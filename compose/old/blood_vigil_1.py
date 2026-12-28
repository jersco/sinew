"""Blood Vigil: night, and what comes with it. D minor, 66 to the minute. python3 blood_vigil.py OUT.wav CAPTURE_CLI ENS_CLI TMP
The tune of Ash and Candle, sung slowly by a choir (8), then the walls shake (8), then ashes (4). Four bars of heartbeat before."""
import sys,os; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H); from song import *; import ear
rng=np.random.default_rng(11)
S1='A4!:1.5 Bb4:.5 A4:1 F4:1 | G4!:1.5 A4:.5 G4:1 E4:1 | F4!:1.5 G4:.5 F4:1 D4:1 | E4:3.5 -:.5 | Bb4!:1.5 C5:.5 Bb4:1 G4:1 | A4!:1.5 Bb4:.5 A4:1 F4:1 | G4!:1.5 F4:.5 E4:1 C#4:1 | D4:3.5 -:.5'
A1='A3:4 | A3:4 | A3:2 B3:2 | C#4:3.5 -:.5 | D4:4 | D4:4 | Eb4:2 C#4:2 | A3:3.5 -:.5'
T1='F3:4 | E3:4 | F3:2 G3:2 | E3:3.5 -:.5 | G3:4 | A3:4 | Bb3:2 G3:2 | F3:3.5 -:.5'
B1='D3:4 | C#3:4 | C3:2 B2:2 | A2:3.5 -:.5 | G2:4 | F2:4 | G2:2 A2:2 | D3:3.5 -:.5'
S2='A4:3 A4:1 | Bb4:2 D5!:2 | D5:2 Bb4:1 G4:1 | A4:3.5 -:.5 | D5!:3 C5:1 | Bb4:2 G4:2 | A4:2 C#5:2 | D5!:4'
A2='F4:4 | F4:4 | D4:4 | E4:3.5 -:.5 | F4:4 | Eb4:4 | E4:4 | F4:4'
T2='D4:4 | D4:4 | Bb3:4 | C#4:3.5 -:.5 | A3:4 | Bb3:4 | G3:4 | A3:4'
B2='D3:4 | Bb2:4 | G2:4 | A2:3.5 -:.5 | D3:4 | Eb3:4 | A2:4 | D3:4'
a,b,c,end=16,48,80,96; at=clock(66,[(28,32,.10),(44,48,.16),(76,80,.20),(88,96,.35)])
ch={k:shape(tune(x,a,.5),a+17,.10)+shape(tune(y,b,.78),b+20,.10) for k,x,y in(('S',S1,S2),('A',A1,A2),('T',T1,T2),('B',B1,B2))}
ch['T']+=[(8,7.5,m('A2'),.34),(c,14,m('A3'),.36)]; ch['B']+=[(8,7.5,m('D3'),.36),(c,14,m('D3'),.4)]; ch['A']+=[(c,14,m('D4'),.34)]
low=[(0,8,m('D2'),.34),(0,8,m('A2'),.3),(8,8,m('D2'),.42),(8,8,m('A2'),.36)]+[(x,l,p-12 if p>45 else p,.44) for x,l,p,q in tune(B1,a)]+[(c,15,m('D2'),.42),(c,15,m('A2'),.34)]   # the basses, an octave under the choir's
roots=[m(n) for n in ('D2','Bb1','G1','A1','D2','Eb2','A1','D2')]; ost=[(b+4*i+k/2,.42,r+d,.55+.035*i+(.12 if k in(0,3,6) else 0)) for i,r in enumerate(roots) for k,d in enumerate((0,7,12,7,0,7,12,7))]
horn=[(b+4*i,3.7,r+(12 if r<33 else 0),.62+.03*i) for i,r in enumerate(roots)]; call=[(x,l*.96,p-12,q) for x,l,p,q in shape(tune(S2,b,.6),b+20)]
drum=[(4*i+d,1,38,v) for i in range(4) for d,v in((0,.42),(.45,.28))]+[(4*i+d,1,38,v) for i in range(4,12) for d,v in((0,.34),)]+[(b+4*i+d,1.4,38,v+.02*i) for i in range(8) for d,v in((0,.86),(1.5,.6),(2,.72),(3.5,.5+.05*(i%2)))]+[(c,2,38,.95),(c+8,1,38,.4),(c+8.45,1,38,.26)]
bell=[(x,3.4,m('D3'),v) for x,v in((0,.5),(a,.4),(b,.6),(c,.5),(c+8,.36))]
cel=shape(tune('A3!:1.5 Bb3:.5 A3:1 F3:1 | G3:1.5 F3:.5 E3:2 | D3:5',c+3,.55),c+4)
s=lambda v,loose=.008: seconds(v,at,rng,loose); D={k:s(v,.012) for k,v in ch.items()}; P=dict(strings=s(low),ost=s(ost,.005),horn=s(horn),call=s(call),drum=s(drum,.002),bell=s(bell,0),cello=s(cel,.012))
NOTES=sorted([(x,l,p,q,'choir') for k in D for x,l,p,q in D[k]]+[(x,l,p,q,'strings') for k in('strings','ost') for x,l,p,q in P[k]]+[(x,l,p,q,'horns') for k in('horn','call') for x,l,p,q in P[k]]+[(x,l,p,q,'cello') for x,l,p,q in P['cello']]+[(x,l,p,q,'bell') for x,l,p,q in P['bell']])
def section(v,tmp,cc,vowels):
    """four singers on a line: each a little off in pitch and time, and not all in one place"""
    out=None
    for i,(dp,dt) in enumerate(((-.07,.0),(.05,.018),(.0,.03),(.09,.01))):
        x=ens('sing',[(q+dt,l,p+dp,z) for q,l,p,z in v],cc,tmp+str(i),attack=.22,release=.42,pan=(-.5,.4,-.1,.7)[i],args=vowels); mid=x.mean(1,keepdims=True); x=.55*mid+.45*x
        out=x if out is None else out[:min(len(out),len(x))]+x[:min(len(out),len(x))]
    return out
grind=lambda x,k: (lambda y: np.tanh(k*y+.25)-np.tanh(.25))(x/np.abs(x).max())
if __name__=='__main__':
    out,cc,en,tmp=sys.argv[1:5]; C=H+'/../progress/capture/'; json.dump(NOTES,open(out.replace('.wav','-notes.json'),'w')); print(json.dumps(ear.look(NOTES)))
    bow=ens('bow',P['strings'],en,tmp+'/lo',attack=.5,release=.6); o=ens('bow',P['ost'],en,tmp+'/os',attack=.05,release=.10); hn=ens('brass',P['horn'],en,tmp+'/ho',attack=.35,release=.3,args=(0,.6)); cl=ens('brass',P['call'],en,tmp+'/ca',attack=.16,release=.25,args=(0,.25)); dr=ens('drum',P['drum'],en,tmp+'/dr')
    parts=[(bow,-27,0,.35),(grind(bow,5),-36,0,.3),(o,-24.5,.12,.3),(grind(o,6),-33,.12,.2),(hn,-26,-.1,.35),(cl,-25,-.25,.6),(dr,-23,0,.25),(struck(P['bell'],C+'bell.body.json',cc,tmp+'/b'),-35,.25,1.6),(held(P['cello'],C+'cello.body.json',cc,tmp+'/c'),-27,.2,.9)]
    from concurrent.futures import ThreadPoolExecutor as Pool; tb,tc=at(b)-.05,at(c)-.05; jobs=[]
    for k,(db,pan,vw) in dict(S=(-25.5,-.15,'oau'),A=(-28,.2,'oau'),T=(-28,-.3,'uau'),B=(-26.5,.1,'uou')).items():   # one vowel for each part of the song
        for i,(t0,t1) in enumerate(((0,tb),(tb,tc),(tc,999))):
            v=[n for n in D[k] if t0<=n[0]<t1]
            if v: jobs.append((k,db,pan,v,tmp+f'/v{k}{i}',(vw[i],vw[i])))
    with Pool(4) as pool: done=list(pool.map(lambda j: section(j[3],j[4],en,j[5]),jobs))
    for k in 'SATB':
        got=[(x,j) for x,j in zip(done,jobs) if j[0]==k]; y=np.zeros((max(len(x) for x,_ in got),2))
        for x,j in got: y[:len(x)]+=x*(10**(3*(('u'==j[5][0])*-1+('a'==j[5][0])*.6)/20))
        parts.append((y,got[0][1][1],got[0][1][2],1.0))
    mix(parts,out,wet=.42,room=4.6,air=4)
