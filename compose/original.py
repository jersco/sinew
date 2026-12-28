"""original.py ABC_FOLDER 'tune' ['tune' ...]: does a tune copy a known one? Looks for its shape in thousands of old tunes and a list of famous ones.
Shape = steps of the scale (so a song hidden in another key, or in minor, is still found) with repeated notes joined. Fewer than 7 steps alike in a row is common to all music.
Tunes as in song.py: 'D3:3 F3:3 E3:2 | ...'. ABC files: music21's corpus (Essen folk songs, O'Neill, Ryan)."""
import sys,re,glob; from fractions import Fraction as F
L='CDEFGAB'
FAMOUS={'Row your boat':'C4:3 C4:3 C4:2 D4:1 E4:3 E4:2 D4:1 E4:2 F4:1 G4:6 C5:3 G4:3 E4:3 C4:3 G4:2 F4:1 E4:2 D4:1 C4:6','Dies irae':'F4:2 E4:2 F4:2 D4:2 E4:2 C4:2 D4:2 D4:4','Dona nobis pacem':'F4:1 C4:1 A4:2 G4:1 C4:1 Bb4:2 A4:2 G4:1 F4:1 F4:2 E4:2 D5:2 C5:1 Bb4:1 A4:1 G4:1 A4:1 Bb4:1 A4:2 G4:2 F4:4','Volga boatmen':'C4:2 A3:2 D4:2 A3:4 C4:2 A3:2 D4:2 A3:4 E4:3 F4:1 G4:2 F4:1 E4:1','Wellerman':'C4:1 F4:2 F4:1 F4:1 F4:2 A4:2 C5:2 C5:2 D5:2 Bb4:2 Bb4:1 D5:2 C5:2','Drunken sailor':'A4:2 A4:1 A4:1 A4:2 A4:1 A4:1 A4:2 D4:2 F4:2 A4:2 G4:2 G4:1 G4:1 G4:2 G4:1 G4:1 G4:2 C4:2 E4:2 G4:2',
 'Greensleeves':'A3:1 C4:2 D4:1 E4:3 F4:1 E4:2 D4:2 B3:1 G3:3 A3:1 B3:2 C4:2 A3:1 A3:3 G3:1 A3:2 B3:3','God rest ye merry':'D4:1 D4:1 A4:1 A4:1 G4:1 F4:1 E4:1 D4:1 C4:1 D4:1 E4:1 F4:1 G4:1 A4:3','Scarborough fair':'D4:2 D4:1 A4:2 A4:1 E4:2 F4:1 E4:1 D4:6 A4:1 C5:2 D5:1 C5:2 A4:1 B4:1 G4:1 A4:6','Frere Jacques':'C4:2 D4:2 E4:2 C4:2 C4:2 D4:2 E4:2 C4:2 E4:2 F4:2 G4:4','Hey ho nobody home':'D4:2 C4:2 D4:1 D4:1 A3:2 D4:1 D4:1 E4:1 E4:1 F4:1 F4:1 E4:2','Wayfaring stranger':'A3:1 D4:2 F4:1 E4:1 D4:2 A3:1 C4:1 D4:3','Coventry carol':'G4:2 G4:2 F#4:2 G4:4 Bb4:2 A4:4 G4:2 F#4:6','Veni Emmanuel':'E4:1 G4:1 B4:1 B4:1 B4:1 A4:1 C5:1 B4:1 A4:1 G4:3 A4:1 B4:1 G4:1 E4:1 G4:1 A4:1 F4:1 E4:1 D4:1 E4:3','House of the rising sun':'A3:1 A3:2 B3:1 C4:2 E4:1 D4:1 A3:3','Carol of the bells':'C5:2 B4:1 C5:1 A4:2','Johnny I hardly knew ye':'E4:1 A4:2 A4:1 A4:2 B4:1 C5:2 B4:1 C5:2 A4:1 G4:2 E4:1 G4:4'}
def ours(t): return [(L.index(m[0])+7*int(m[1]),F(m[2])) for m in re.findall(r'([A-G])[b#n]?(\d)!?:([\d.]+)',t)]
def abc(txt):
    for b in re.split(r'(?m)^X:',txt)[1:]:
        t=re.search(r'(?m)^T:\s*(.*)$',b); body='\n'.join(l for l in b.split('\n')[1:] if not re.match(r'^([A-Za-z]:|%)',l)); body=re.sub(r'"[^"]*"|!\w+!|\{[^}]*\}|\[[A-Za-z]:[^\]]*\]','',body); body=re.sub(r'\[([^\]]*)\]',lambda m:(re.findall(r"[_^=]*[A-Ga-g][,']*\d*/*\d*",m[1]) or [''])[-1],body); N=[]
        for a,o,n,s,d in re.findall(r"[_^=]*([A-Ga-gz])([,']*)(\d*)(/*)(\d*)",body):
            if a=='z': continue
            q=F(int(n or 1))/(int(d) if d else 2**len(s)); N.append((L.index(a.upper())+7*(a.islower())+7*(o.count("'")-o.count(',')),q))
        yield (t[1].strip() if t else '?'),N
def join(N):
    o=[]
    for p,d in N:
        if o and o[-1][0]==p: o[-1][1]+=d
        else: o.append([p,d])
    return o
def longest(a,b):
    """the longest run of equal steps, and how alike its rhythm is (0 to 1)"""
    A=[y[0]-x[0] for x,y in zip(a,a[1:])]; B=[y[0]-x[0] for x,y in zip(b,b[1:])]; best=(0,0.); prev=[0]*(len(B)+1)
    for i,u in enumerate(A):
        cur=[0]*(len(B)+1)
        for j,v in enumerate(B):
            if u==v:
                k=cur[j+1]=prev[j]+1
                if k>=best[0] and k>3:
                    r=[a[i-k+1+h][1]/b[j-k+1+h][1] for h in range(k)]; m=sorted(r)[k//2]; s=sum(1 for q in r if F(2,3)<q/m<F(3,2))/k; best=max(best,(k,s))
        prev=cur
    return best
if __name__=='__main__':
    D=[(n+' (famous)',join(ours(t))) for n,t in FAMOUS.items()]
    for f in glob.glob(sys.argv[1]+'/**/*.abc',recursive=True):
        D+=[(n,join(N)) for n,N in abc(open(f,errors='ignore').read()) if len(N)>7]
    print(len(D),'tunes to compare with')
    for t in sys.argv[2:]:
        a=join(ours(t)); R=sorted(((*longest(a,b),n) for n,b in D),reverse=True); print('\n'+t[:60],f'... {len(a)} notes'); print('  most alike:',' | '.join(f'{n[:34]}: {k} steps, rhythm {s:.0%}' for k,s,n in R[:4])); print('  famous:',' | '.join(f'{n[:-9]} {k}' for k,s,n in [r for r in R if r[2].endswith('(famous)')][:4]))
