"""The same 20 s of a fight twice: every sound at full level, and the calm set at the levels advised to the game. python3 calm_demo.py OUTDIR"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from gore_sketch import load,save,np,R
H=os.path.dirname(os.path.abspath(__file__))+'/../'; PK=H+'sinew/assets/sounds/'; O=sys.argv[1]; L=20; r=np.random.default_rng(5); db=lambda g:10**(g/20)
KIND=[('sword_clash',10),('shield_block',6),('armor_hit',6),('sword_flesh',5),('bone_break',2),('bow_shot',5),('arrow_hit',5),('body_fall',4)]
ev=sorted((float(r.uniform(.5,L-1.5)),k,int(r.integers(4)),float(r.uniform(-.7,.7)),float(r.normal(0,1.5))) for k,n in KIND for _ in range(n)); great=[(6.,'ram_hit'),(13.5,'wall_fall')]
def put(y,x,t,g,pan=0.): i=int(t*R); x=x[:len(y)-i]; y[i:i+len(x)]+=x*db(g)*np.array([np.cos((pan+1)*np.pi/4),np.sin((pan+1)*np.pi/4)])*2**.5
def bed(f,g,t0=0): x=load(f); x=np.concatenate([x,x])[int(t0*R):int((t0+L)*R)]; return x*db(g)
f_=lambda k,i: PK+k+(f'-{i}' if i else '')+'.wav'
def loop(names,g): return sum(bed(H+f'music/blood-vigil-loops/{n}.wav',g) for n in names)
def before():
    y=loop(['battle-drums','battle-strings','battle-brass','battle-choir'],0)+bed(PK+'horde.wav',0)
    for t,k,i,p,g in ev: put(y,load(f_(k,i)),t,0,p)
    for t,k in great: put(y,load(PK+k+'.wav'),t,0)
    return y
def after():
    y=bed(H+'music/calm/threat_calm.wav',0)+bed(PK+'battle_calm.wav',-6); last=[-9]*3; said={}
    for t,k,i,p,g in ev:                                  # at most 3 at once, the same sound not again within 120 ms
        if t-said.get(k,-9)<.12 or t-last[0]<.35: continue
        last=last[1:]+[t]; said[k]=t; put(y,load(f_(k+'_soft',i)),t,-5+g,p*.7)
    for t,k in great: put(y,load(PK+k+'.wav'),t,-12)
    return y
def ends(x): n=int(.4*R); x=x.copy(); w=np.linspace(0,1,n)[:,None]; x[:n]*=w; x[-n:]*=w[::-1]; return x
b,a=ends(before()),ends(after()); k=.89/np.abs(b).max(); print('scale of both',round(float(k),2)); save(O+'/before.wav',b*k); save(O+'/after.wav',a*k)
for n,t0 in(('town',7),('night',4)): save(f'{O}/{n}.wav',ends(bed(H+f'music/calm/{n}_calm.wav',-3,t0)))
