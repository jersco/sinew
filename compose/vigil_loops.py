"""Blood Vigil for the game: two loops of 16 bars at 75 bpm (51.2 s = 2457600 samples), in step with each other, in parts that add up.
python3 vigil_loops.py SINEW_CLI OUTDIR TMP"""
import sys,os; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H); import vigil_score as V; from vigil_score import *; import subprocess; from concurrent.futures import ThreadPoolExecutor
BPM,N,K=75,2457600,.12
def loops():
    s={x['name']:x for x in V.build()['scenes']}; out={}
    for loop,names in dict(threat=('Heartbeat','The vigil','Something wakes'),battle=('The walls shake','The tune returns')).items():
        parts=[]; at0=0
        for n in names:
            for p in s[n]['parts']:
                ins,g=p['instrument'],p['gain']; low_=ins=='strings' and abs(g-V.GAIN['low'])<1e-6
                grp='low' if ins=='cello' or low_ else 'drums' if ins in('taiko','greatbell') else {'choir':'choir','horns':'brass','strings':'strings'}[ins]
                if loop=='threat' and grp in('strings','brass'): grp='strings_brass'
                parts.append((grp,dict(p,gain=g*K,controls={k:[[0,v[0][1]]] for k,v in p['controls'].items()},notes=[[round(q+at0,3),l,m_,v] for q,l,m_,v in p['notes']])))
            at0+=s[n]['bars']*4
        assert at0==64; out[loop]=parts
    return out
def score(parts): return dict(title='Blood Vigil loop',subtitle='',seed=11,room=dict(size=.95,damp=.45,wet=.34),scenes=[dict(name='loop',about='',color='5c3a44',bpm=BPM,beats_per_bar=4,bars=16,parts=parts)])
if __name__=='__main__':
    cli,out,tmp=sys.argv[1:4]; L=loops(); jobs={(l,g):[p for h,p in P_ if h==g] for l,P_ in L.items() for g in dict.fromkeys(h for h,_ in P_)}; jobs.update({(l,'_all'):[p for _,p in P_] for l,P_ in L.items()})
    def run(k):
        d=f'{tmp}/{k[0]}-{k[1]}'; os.makedirs(d,exist_ok=True); json.dump(score(jobs[k]),open(d+'/s.json','w')); r=subprocess.run([cli,'render',d+'/s.json','-o',d,'--loop','0'],capture_output=True,text=True); assert r.returncode==0,r.stdout+r.stderr; return k,load(d+'/loop-0.wav')
    X=dict(ThreadPoolExecutor(4).map(run,jobs)); os.makedirs(out,exist_ok=True); peak={l:max(np.abs(X[l,'_all']).max(),np.abs(sum(x for k,x in X.items() if k[0]==l and k[1]!='_all')).max()) for l in L}
    for l in L:
        q=[k for k in X if k[0]==l and k[1]!='_all']; t=sum(X[k] for k in q); e=t-X[l,'_all']; g=.87/peak['battle']*(1 if l=='battle' else 10**(4/20)); assert all(len(X[k])==N for k in q) and np.abs(t).max()*g<=.9
        print(l,[k[1] for k in q],'parts add up within',f'{20*np.log10(e.std()/t.std()+1e-9):.0f} dB','peak',round(float(np.abs(t*g).max()),2),{k[1]:round(20*np.log10((X[k]*g).std()+1e-9),1) for k in q})
        for k in q: x=X[k]*g; jump=np.abs(x[0]-x[-1]).max(); step=np.abs(np.diff(x,axis=0)).max(); print('   seam',k[1],round(float(jump),5),'largest step inside',round(float(step),4)); save(f'{out}/{l}-{k[1]}.wav',x)
