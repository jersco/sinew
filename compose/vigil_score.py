"""Blood Vigil as a score for the app. python3 vigil_score.py OUT.json"""
import sys,os; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H); from blood_vigil import *
PTS=[(0,64),(28,66),(31.5,60),(32.5,66),(44,66),(47.5,57),(48.5,67),(62,75),(63,68),(64,76),(94,77),(95.8,66),(96.2,75),(122,75),(127.8,54),(128.5,60),(140,58),(148,44)]
bp=lambda q: float(np.interp(q,*zip(*PTS)))
NAMES=[('Heartbeat','A drum like a slow heart, a hum in the dark',0,16,'5c3a44'),('The vigil','The town tune, sung low by a choir',a,b,'8f93b8'),('Something wakes','The head of the tune climbs, the drums gather, a breath of silence',b,f,'6a4a6e'),('The walls shake','The rhythm of the tune turned upwards, with horns and dirt',f,g,'ac3038'),('The tune returns','Everything at once, a second soprano above',g,c,'d8743a'),('Ashes','A hum, a line for strings alone, the heart again',c,end,'6f6a72')]
SEC=dict(zip([n[0] for n in NAMES],('hum','verse','wake','fight','back','ash')))
GAIN=dict(choir=dict(hum=.8,verse=.6,wake=.72,fight=.85,back=1.05,ash=.75),low=.95,ost=1.1,horn=.95,call=1.2,lead=.95,drum=.58,slam=.62,cello=1.5,bell=2.2)
def sl(v,x,y,k=1.,cut=True): return sorted([round(q-x,3),round(min(l,y-q),3),p,round(float(np.clip(z*k,.05,1)),3)] for q,l,p,z in v if x<=q<y)
def build():
    sc=[]
    for name,about,x,y,col in NAMES:
        sec=SEC[name]; P_=[]; ch=[n for k in CH[sec] for n in CH[sec][k]]; part=lambda ins,v,gain,pan=0,dirt=0,**ct: P_.append(dict(instrument=ins,gain=gain,pan=pan,**(dict(dirt=dirt) if dirt else {}),controls={k:[[0,q]] for k,q in ct.items()},notes=v)) if v else None
        part('choir',sl(ch,x,y),GAIN['choir'][sec],vowel={'u':0,'o':.5,'a':1}[VOW[sec]],breath=.35)
        part('strings',sl(low,x,y),GAIN['low'],0,.35,bridge=.2,pressure=.5,vibrato=.3); part('strings',sl(ost,x,y),GAIN['ost'],.12,.45,bridge=.6,pressure=.7,vibrato=.1)
        part('cello',sl(cel,x,y)+sl([n for n in ans if n[0]<b],x,y)+sl(lead,x,y,.8),GAIN['cello'],.25,0,bow=.45,vibrato=.6); part('greatbell',sl(bell,x,y),GAIN['bell'],-.15,0,strike=.35,size=.5)
        part('horns',sl(horn,x,y),GAIN['horn'],-.1,.3,grit=.5,bell=.4); part('horns',sl(call,x,y),GAIN['call'],-.25,0,grit=.25,bell=.6); part('horns',sl(lead,x,y),GAIN['lead'],-.2,0,grit=.15,bell=.4)
        part('taiko',[[q,l,p,round(min(1,v**1.8*1.1),3)] for q,l,p,v in sl(drum,x,y)],GAIN['drum'],0,.2,size=.45,hit=.55); part('taiko',[[q,l,36,v] for q,l,_,v in sl(slam,x,y)],GAIN['slam'],0,.9,size=.25,hit=.9)
        t=[[0,round(bp(x+.001),2)]]+[[round(q-x,3),v] for q,v in PTS if x<q<y]; sc.append(dict(name=name,about=about,color=col,bpm=t[0][1],tempo=t,beats_per_bar=4,bars=(y-x)//4,parts=P_))
    return dict(title='Blood Vigil',subtitle='Night, and what comes with it',seed=11,room=dict(size=.95,damp=.45,wet=.34),scenes=sc)
if __name__=='__main__': json.dump(build(),open(sys.argv[1],'w'))
