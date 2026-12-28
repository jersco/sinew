"""Ash and Candle for piano alone, as a score for the app (sinew/scores/ash_and_candle.json)"""
import sys,os; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H); from ash_and_candle import *
rng=np.random.default_rng(2); v=[n for n in bass+acc if n[0]<end-4]+tuneA+[(x,l,p,q) for x,l,p,q in shape(tune(TB,b0,.6),b0+17)]+again+[(end-4,4,m('D2'),.4),(end-3.5,3.5,m('A2'),.26),(end-3,3,m('F3'),.24),(end-2.5,2.5,m('A3'),.24)]
sc=[]
for name,about,col,x,y,bpm in (('Candle','Two bars alone, then the tune over a falling bass','8fa3c4',0,40,72),('A little light','The middle, in F major','c9a45c',40,72,74),('Ash','The tune comes home, softer','ac3038',72,104,68)):
    n=sorted([round(b-x,3),round(min(l,y-b),3),p,round(float(q),3)] for b,l,p,q in v if x<=b<y)
    sc.append(dict(name=name,about=about,color=col,bpm=bpm,beats_per_bar=4,bars=(y-x)//4,parts=[dict(instrument='piano',gain=.9,pan=0,controls=dict(felt=[[0,.35]],pedal=[[0,.5]]),notes=n)]))
json.dump(dict(title='Ash and Candle',subtitle='Town at dusk, for piano alone',seed=47,room=dict(size=.7,damp=.5,wet=.26),scenes=sc),open(H+'/../sinew/scores/ash_and_candle.json','w'))
