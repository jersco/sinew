"""film_song.py WAV NOTES.json OUT.mp4 TITLE SUBTITLE 'seconds:Section|...' : a scrolling score of the whole piece, lit as it plays"""
import sys,json,subprocess,os; import numpy as np
from PIL import Image,ImageDraw,ImageFont
H0=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H0); from song import load,R
wav,nf,out,title,sub,sec=sys.argv[1:7]; N=json.load(open(nf)); x=load(wav); L=len(x)/R; sec=[(float(a.split(':')[0]),a.split(':')[1]) for a in sec.split('|')]
COL=dict(men=(214,206,196),piano=(143,163,196),cello=(172,48,56),recorder=(201,164,92),bell=(126,106,160),strings=(172,48,56),flute=(201,164,92),bass=(96,122,104),drum=(150,96,72),choir=(188,190,206),horns=(196,112,48),lute=(194,161,77),dulcimer=(143,163,196),shawm=(127,143,78),bells=(126,106,160),**{'hurdy-gurdy':(168,82,60)}); G=H0+'/../reference/fonts/'; g=[f for f in sorted(os.listdir(G)) if 'renze' in f and f.endswith('.ttf')][0]
F=lambda s:ImageFont.truetype(G+g,s); A=lambda s:ImageFont.truetype('/System/Library/Fonts/Avenir Next.ttc',s,index=5)
Wd,Ht,FPS,S,X=1280,720,30,120,400; Y0,Y1=170,610; lo,hi=min(n[2] for n in N)-2,max(n[2] for n in N)+2; y=lambda p:Y1-(p-lo)/(hi-lo)*(Y1-Y0); bh=(Y1-Y0)/(hi-lo)
RW=int(L*S)+Wd+800; dim=Image.new('RGB',(RW,Ht),(9,7,10)); d=ImageDraw.Draw(dim)
for p in range(lo,hi+1):
    if p%12==2: d.line((0,y(p),RW,y(p)),fill=(34,20,26))
lit=dim.copy(); e=ImageDraw.Draw(lit)
for a,l,p,v,k in sorted(N,key=lambda n:n[4]!='piano'):
    c=COL.get(k,(150,150,150)); q=(X+a*S,y(p)-bh*.42,X+(a+l)*S-3,y(p)+bh*.42); f=.28+.3*v; d.rounded_rectangle(q,3,fill=tuple(int(i*f) for i in c)); e.rounded_rectangle(q,3,fill=tuple(min(255,int(i*(1+.25*v))) for i in c))
for a,t in sec: d.text((X+a*S+8,128),t,font=F(28),fill=(190,176,160)); d.line((X+a*S,130,X+a*S,Y1),fill=(74,28,36))
WORDS=json.load(open(nf.replace('-notes','-words'))) if os.path.exists(nf.replace('-notes','-words')) else []
WY=lambda p,w: y(p)+4 if w in('do','na','no','bis','pa','cem') else y(p)-34
for a,p,w in WORDS: d.text((X+a*S+2,WY(p,w)),w,font=F(24),fill=(120,96,92)); e.text((X+a*S+2,WY(p,w)),w,font=F(24),fill=(240,226,206))
D,E_=np.asarray(dim).copy(),np.asarray(lit); used=[k for k in COL if any(n[4]==k for n in N)]; top=Image.new('RGB',(Wd,Ht)); t=ImageDraw.Draw(top); t.text((48,26),title,font=F(56),fill=(226,214,196)); t.text((52,92),sub,font=A(17),fill=(140,124,128)); xx=52
for k in used: t.rectangle((xx,660,xx+14,674),fill=COL[k]); t.text((xx+22,655),k.capitalize(),font=A(17),fill=(170,158,150)); xx+=50+int(t.textlength(k,font=A(17)))+16
T=np.asarray(top); mask=T.any(2); en=np.abs(x).max(1)
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{Wd}x{Ht}','-r',str(FPS),'-i','-','-i',wav,'-af',os.environ.get('AF','loudnorm=I=-16:TP=-1.5:LRA=11'),'-ar','48000','-c:v','libx264','-preset','veryfast','-crf','20','-pix_fmt','yuv420p','-c:a','aac','-b:a','256k','-movflags','+faststart','-shortest',out],stdin=subprocess.PIPE)
S_=sorted(N); act=lambda s:[n for n in N if n[0]<=s<n[0]+n[1]]
for f in range(int(L*FPS)):
    s=f/FPS; o=int(s*S); im=D[:,o:o+Wd].copy()
    for a,l,q,v,k in act(s):
        x0,x1=max(0,int(X+a*S-o)),min(Wd,int(X+(a+l)*S-o)); y0,y1=int(y(q)-bh*.42),int(y(q)+bh*.42)+1; im[y0:y1,x0:x1]=E_[y0:y1,x0+o:x1+o]
    for a,q,w_ in WORDS:
        if a<=s<a+1.6: x0,x1=max(0,int(X+a*S-o)),min(Wd,int(X+a*S-o)+26+13*len(w_)); y0=int(WY(q,w_))-1; x1>x0 and im.__setitem__((slice(y0,y0+32),slice(x0,x1)),E_[y0:y0+32,x0+o:x1+o])
    i=int(s*R); w=float(en[i:i+1600].max()) if i<len(en) else 0; im[Y0:Y1,X-1:X+1]=(200,int(40+120*w),int(50+90*w)); im[mask]=T[mask]; p.stdin.write(im.tobytes())
p.stdin.close(); p.wait()
