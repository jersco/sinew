// Faithful JS port of engine/body.blood + engine/piano.blood for fast tuning.
import fs from 'node:fs'
import { fft } from './mlib.mjs'
const R=48000, MASK=(1n<<64n)-1n
function mul(a,b){return (a*b)&MASK}
export function mix64(x){ x&=MASK; x^=x>>30n; x=mul(x,0xbf58476d1ce4e5b9n); x^=x>>27n; x=mul(x,0x94d049bb133111ebn); return (x^(x>>31n))&MASK }
export function Rng(seed,scene,part,note,salt){
  let s=mix64(seed ^ 0x9e3779b97f4a7c15n)
  s=mix64((s+mul(scene,0x100000001b3n)+17n)&MASK)
  s=mix64((s+mul(part,0x9e3779b9n)+101n)&MASK)
  s=mix64((s+mul(note,0x85ebca6bn)+1009n)&MASK)
  s=mix64((s+mul(salt,0xc2b2ae35n)+7919n)&MASK)
  if(s===0n) s=0x2545f4914f6cdd1dn
  return { unit(){ let x=s; x^=x>>12n; x^=(x<<25n)&MASK; x^=x>>27n; s=x&MASK; const n=mul(x,0x2545f4914f6cdd1dn); return Number((n>>40n)&0xffffffn)/16777216 }, bipolar(){ return this.unit()*2-1 } }
}
export const T9=[33,45,50,57,65,69,72,81,93]
export const P={
 T60_PROMPT:[2.7,1.35,1.2,1.05,1.3,1.8,1.6,1.5,1.05],
 T60_AFTER:[26,8.5,9.5,13,4.6,11.5,6.5,5.3,16],
 AFTER_COUPLE:[0.016,0.016,0.014,0.0075,0.002,0.0018,0.0018,0.0018,0.00027],
 AFTER_DIRECT:[0.30,0,0.05,0.27,0,0,0,0,0],
 Q_LOSS:[0.3,0.55,0.7,0.88,0.72,0.85,0.92,0.94,0.86],
 CONTACT_MS:[0.55,0.5,0.48,0.36,0.7,0.46,0.95,0.55,0.49],
 EXPO_ADJ:[0,0,0,0.45,0,0,0,-0.6,0],
 DETUNE:[1.1,1.1,1.1,1.1,1.2,1.2,1.5,2,1.1],
 STRIKE_POS:[0.118,0.118,0.118,0.118,0.118,0.118,0.118,0.19,0.118],
 VEL_SENS:[2.2,0.95,0.9,0.02,0.3,0.5,0.4,0.3,0.55],
 NOISE_AMP:[1.2,1.3,1.3,1.7,0.75,1.2,0.6,0.9,0.5],
 STR_NOISE:[0,0,0,0,0,0,0,0,0],
 HISS_ATK_MS:[12,9,8,6,5,4,4,2.5,8],
 HISS_TAU:[0.11,0.09,0.085,0.05,0.04,0.035,0.03,0.026,0.03],
 HISS_LPC:[0.22,0.25,0.28,0.45,0.55,0.65,0.55,0.85,0.9],
 KNOCK_AMP:[2.2,2.6,2.4,3.2,2.0,3.2,2.2,4.5,5.0],
 KNOCK_LP:[0.03,0.032,0.032,0.04,0.045,0.04,0.05,0.055,0.16],
 KNOCK_HP:[0.025,0.025,0.025,0.028,0.03,0.03,0.04,0.035,0.06],
 KNOCK_MS:[8.0,6.0,6.0,5.5,4.5,4.5,4.0,4.0,5.0],
}
export const B={size:1,wood:1.0,shape:-0.25,seed:11,direct:0.05,lowk:6.0,lowfc:300,highfc:4000,lowhp:70,loword:4}
export function table9(t,midi){ if(midi<=T9[0])return t[0]; if(midi>=T9[8])return t[8]; for(let i=0;i<8;i++){ if(midi<=T9[i+1]){ const f=(midi-T9[i])/(T9[i+1]-T9[i]); return t[i]+(t[i+1]-t[i])*f } } return t[8] }
function gauss(r){ return (r.unit()+r.unit()+r.unit()+r.unit()-2)*1.7320508 }
const NI=24000
export function impulse(b,variant){
  const h=new Float64Array(NI); const seed=(BigInt(b.seed)+mul(BigInt(variant),0x9e3779b97f4a7c15n))&MASK; const r=Rng(seed,BigInt(variant),0n,0n,101n)
  let fgen=58
  while(fgen<9000){ const f=fgen/b.size
    if(f<22000){
      const lowd=1+b.lowk/(1+Math.pow(fgen/b.lowfc,2)); const eta=0.022*(1+Math.pow(fgen/2500,1.2))/b.wood*lowd; const tau=1/(Math.PI*f*eta)
      const low=1/(1+Math.pow(b.lowhp/fgen,b.loword||4)); const tilt=Math.pow(fgen/800,b.shape); const high=1/(1+Math.pow(fgen/b.highfc,2));
      const g=gauss(r)*low*tilt*high; const amp=g*Math.sqrt(f); const phi=(r.unit()-0.5)*0.8; const w=2*Math.PI*f/R; const sw=Math.sin(w), cw=Math.cos(w); const rr=Math.exp(-1/(tau*R));
      let s=amp*Math.sin(phi), c=amp*Math.cos(phi);
      for(let i=0;i<NI;i++){ h[i]+=s; const ns=rr*(s*cw+c*sw), nc=rr*(c*cw-s*sw); s=ns; c=nc }
    }
    fgen+=(20+0.012*fgen)*(0.5+r.unit())
  }
  for(let i=0;i<2400;i++){ const k=NI-2400+i; h[k]*=0.5+0.5*Math.cos(Math.PI*i/2400) }
  let e=0; for(let i=0;i<NI;i++) e+=h[i]*h[i]; const inv=0.36/Math.sqrt(e); for(let i=0;i<NI;i++) h[i]*=inv; return h
}
const hcache=new Map()
export function boardH(b){
  const key=JSON.stringify([b.size,b.wood,b.shape,b.seed,b.direct,b.lowk,b.lowfc,b.highfc,b.lowhp,b.loword]); if(hcache.has(key)) return hcache.get(key)
  const hc=impulse(b,0), hl=impulse(b,1), hr=impulse(b,2); const N=262144
  const l_r=new Float64Array(N), l_i=new Float64Array(N), r_r=new Float64Array(N), r_i=new Float64Array(N)
  for(let i=0;i<NI;i++){ l_r[i]=0.88*hc[i]+0.475*hl[i]; r_r[i]=0.88*hc[i]+0.475*hr[i] }
  fft(l_r,l_i); fft(r_r,r_i); const o={l_r,l_i,r_r,r_i}; hcache.set(key,o); return o
}
const FR=211200
function lpMag(a,w){ const r=1-a; return a/Math.sqrt(1-2*r*Math.cos(w)+r*r) }
function apDelay(m,w){ return 1+2*Math.atan2(m*Math.sin(w),1-m*Math.cos(w))/w }
function WaveNew(hz,t60,c,q){
  const w=2*Math.PI*hz/R; const tg=Math.pow(10,-3/(t60*hz)); let lo=0.00005, hi=0.99999;
  for(let i=0;i<28;i++){ const m=0.5*(lo+hi); if(lpMag(m,w)<tg) lo=m; else hi=m }
  const aMin=lo; const flat=Math.min(0.9995,Math.max(0,q)); const a=aMin+flat*(0.99999-aMin); const g=tg/lpMag(a,w);
  const cw=Math.cos(w), sw=Math.sin(w); const dLp=Math.atan2((1-a)*sw,1-(1-a)*cw)/w; const dAp=apDelay(c,w);
  const rem=R/hz-dLp-2*dAp; let n=Math.floor(rem)-1; if(n<2)n=2; let want=Math.min(1.9999,Math.max(0,rem-n));
  let elo=-0.9999, ehi=0.9999; for(let i=0;i<26;i++){ const m=0.5*(elo+ehi); if(apDelay(m,w)<want) elo=m; else ehi=m } const eta=0.5*(elo+ehi);
  const size=n+6, buf=new Float64Array(size); let pos=0,fx1=0,fy1=0,ax1=0,ay1=0,ax2=0,ay2=0,lp=0;
  return { step(input){ const r0=pos+size-n, r=r0>=size?r0-size:r0, xr=buf[r];
    const y0=fx1-eta*xr+eta*fy1; fx1=xr; fy1=y0;
    const y1=ax1-c*y0+c*ay1; ax1=y0; ay1=y1; const y2=ax2-c*y1+c*ay2; ax2=y1; ay2=y2;
    lp+=a*(y2-lp); const wv=g*lp+input; buf[pos]=wv; pos++; if(pos===size)pos=0; return wv } }
}
export function synth(midi,vel=0.9,felt=0.5,pr=P,b=B,opts={}){
  const nPitch=Math.min(1,Math.max(0,(midi-21)/87)); const f0=440*Math.pow(2,(midi-69)/12); const velc=vel;
  const alpha=(0.33+0.27*nPitch)*table9(pr.VEL_SENS,midi);
  const contact=table9(pr.CONTACT_MS,midi)*0.001*(1+1.4*felt)*Math.pow((velc+0.04)/0.94,-alpha);
  const p_len=Math.min(600,Math.max(8,Math.round(contact*R)));
  const expo=(2+2*nPitch)*(0.9+0.25*velc)+0.5*felt+table9(pr.EXPO_ADJ,midi);
  const amp=0.80*Math.pow(velc,1.45)*(0.75+0.45*nPitch); const period=R/f0;
  const shift=Math.min(period*0.45,Math.max(1,Math.round(table9(pr.STRIKE_POS,midi)*period)));
  const plen=p_len+shift+1; const pulse=new Float64Array(plen); for(let i=0;i<p_len;i++){const t=(i+0.5)/p_len; pulse[i]=amp*Math.pow(Math.sin(Math.PI*t),expo)} for(let q=plen-1;q>=shift;q--) pulse[q]-=pulse[q-shift];
  const k_len=Math.max(8,Math.round(table9(pr.KNOCK_MS,midi)*48)); const kamp=table9(pr.KNOCK_AMP,midi)*amp*(1+0.4*(1-velc)); const knock=new Float64Array(k_len); for(let i=0;i<k_len;i++){const t=(i+0.5)/k_len; knock[i]=kamp*Math.pow(Math.sin(Math.PI*t),2)}
  const h_len=16000; const hiss=new Float64Array(h_len); const namp=table9(pr.NOISE_AMP,midi)*amp; const hrg=(()=>{ let sd=mix64(0x51edn); sd=mix64(sd ^ BigInt(Math.trunc(midi*4096))); sd=mix64(sd ^ BigInt(Math.trunc(vel*65536))); sd=mix64(sd ^ BigInt(Math.trunc(felt*256)) ^ (BigInt(Math.trunc(0.85*256))<<17n) ^ (BigInt(Math.trunc(0.3*256))<<33n)); return Rng(sd,0n,0n,0n,77n) })();
  { const atk=table9(pr.HISS_ATK_MS,midi)*48, htau=table9(pr.HISS_TAU,midi)*R, hc=table9(pr.HISS_LPC,midi); let prev=0,hl1=0,hl2=0;
    for(let i=0;i<h_len;i++){ const env=(i+0.5<atk)?Math.pow(Math.sin(Math.PI*(i+0.5)/atk),1.5):Math.exp(-(i-atk)/htau); const w=hrg.bipolar(); const xd=(w-prev)*0.75; prev=w; hl1+=hc*(xd-hl1); hl2+=hc*(hl1-hl2); hiss[i]=namp*env*hl2 } }
  const detune=table9(pr.DETUNE,midi), cdisp=0.045+0.13*nPitch, ql=table9(pr.Q_LOSS,midi), tp=table9(pr.T60_PROMPT,midi), ta=table9(pr.T60_AFTER,midi);
  const prompt=[],after=[]; for(let s=0;s<3;s++){ const cents=detune*(s-1); const fs=f0*Math.pow(2,cents/1200); prompt.push(WaveNew(fs,tp*(1+0.05*(s-1)),cdisp,ql)); after.push(WaveNew(fs,ta,cdisp,ql)) }
  const couple=table9(pr.AFTER_COUPLE,midi), direct=table9(pr.AFTER_DIRECT,midi)*0.3676; const str_noise=table9(pr.STR_NOISE,midi);
  const pk=(nPitch-0.5)*2, offs=[-0.32,0.02,0.30,0.22]; const gl=[], gr=[];
  for(const o of offs){ const p=Math.min(1,Math.max(-1,pk+o)); const a=(p+1)*Math.PI/4; gl.push(Math.cos(a)*Math.SQRT2); gr.push(Math.sin(a)*Math.SQRT2) }
  { const p=Math.min(1,Math.max(-1,pk)); const a=(p+1)*Math.PI/4; var gbl=Math.cos(a)*Math.SQRT2, gbr=Math.sin(a)*Math.SQRT2 }
  const FRN=opts.frames??FR; const dryL=new Float64Array(FRN), dryR=new Float64Array(FRN); let klp=0,khp=0; const knlp=table9(pr.KNOCK_LP,midi), knhp=table9(pr.KNOCK_HP,midi);
  for(let i=0;i<FRN;i++){
    const inp=(i<plen?pulse[i]:0)+(i<h_len?hiss[i]*str_noise:0);
    const p0=prompt[0].step(inp), p1=prompt[1].step(inp), p2=prompt[2].step(inp);
    const din=i<plen?pulse[i]*direct:0; const drive=couple*(p0+p1+p2)+din;
    const q0=after[0].step(drive), q1=after[1].step(drive), q2=after[2].step(drive); const pa=q0*0.86+q1+q2*0.86;
    const ml=0.86*p0*gl[0]+p1*gl[1]+0.86*p2*gl[2]+pa*gl[3];
    const mr=0.86*p0*gr[0]+p1*gr[1]+0.86*p2*gr[2]+pa*gr[3];
    const kn=i<k_len?knock[i]:0; klp+=knlp*(kn-klp); khp+=knhp*(klp-khp); const kx=klp-khp; const hs=i<h_len?hiss[i]*(1-str_noise):0;
    dryL[i]=ml+kx*gbl+hs; dryR[i]=mr+kx*gbr+hs;
  }
  // packed stereo convolution through the board (exactly as engine.body.through)
  const H=boardH(b); const N=262144; const zr=new Float64Array(N), zi=new Float64Array(N); for(let i=0;i<FRN;i++){ zr[i]=dryL[i]; zi[i]=dryR[i] } fft(zr,zi);
  const yr=new Float64Array(N), yi=new Float64Array(N); const mask=N-1
  for(let k=0;k<N;k++){ const k2=(N-k)&mask; const ar=zr[k],ai=zi[k],br=zr[k2],bi=-zi[k2];
    const xlr=0.5*(ar+br), xli=0.5*(ai+bi); const dr=ar-br, di=ai-bi; const xrr=0.5*di, xri=-0.5*dr;
    const cr=H.l_r[k],ci=H.l_i[k],er=H.l_r[k2],ei=-H.l_i[k2]; const hlr=0.5*(cr+er), hli=0.5*(ci+ei); const g1r=cr-er, g1i=ci-ei; const hrr=0.5*g1i, hri=-0.5*g1r;
    const ylr=xlr*hlr-xli*hli, yli=xlr*hli+xli*hlr; const yrr=xrr*hrr-xri*hri, yri=xrr*hri+xri*hrr;
    yr[k]=ylr-yri; yi[k]=yli+yrr }
  // inverse
  for(let i=1,j=0;i<N;i++){ let bit=N>>1; for(;j&bit;bit>>=1) j^=bit; j^=bit; if(i<j){ let t=yr[i]; yr[i]=yr[j]; yr[j]=t; t=yi[i]; yi[i]=yi[j]; yi[j]=t } }
  for(let len=2;len<=N;len<<=1){ const ang=2*Math.PI/len, wr=Math.cos(ang), wi=Math.sin(ang); for(let i=0;i<N;i+=len){ let cr=1,ci=0; for(let k=0;k<len/2;k++){ const a=i+k, b2=a+len/2; const xr=yr[b2]*cr-yi[b2]*ci, xi=yr[b2]*ci+yi[b2]*cr; yr[b2]=yr[a]-xr; yi[b2]=yi[a]-xi; yr[a]+=xr; yi[a]+=xi; const nr=cr*wr-ci*wi; ci=cr*wi+ci*wr; cr=nr } } }
  const d=Math.min(0.05,Math.max(0,b.direct)); const out=new Float64Array(FRN); for(let i=0;i<FRN;i++){ const yl=(1-d)*yr[i]/N+d*dryL[i], yR=(1-d)*yi[i]/N+d*dryR[i]; out[i]=0.5*(yl+yR) } return out
}
// ---------- metrics ----------
function convsq(x, win){ const n=x.length, o=new Float64Array(n); const h=win>>1; let s=0;
  for(let i=0;i<n;i++){ const add=i+h; if(add<n) s+=x[add]*x[add]; const rem=i-h-1; if(rem>=0) s-=x[rem]*x[rem]; o[i]=Math.sqrt(Math.max(0,s)/win) }
  // left edge: pad with zeros is what 'same' does, window covers [0..i+h]; right edge keeps the last window then shrinks
  for(let i=n-1;i>=n-h && i>=0;i--){ let e=0; const a0=Math.max(0,i-h), b0=Math.min(n-1,i+h); for(let j=a0;j<=b0;j++) e+=x[j]*x[j]; o[i]=Math.sqrt(Math.max(0,e)/(b0-a0+1)) }
  return o }
function likeCut(y){ const n=y.length; const k=convsq(y,240); let mx=0; for(let i=0;i<n;i++) if(k[i]>mx)mx=k[i]; let on=0; for(let i=0;i<n;i++){ if(k[i]>mx*0.05){ on=i; break } } const st=Math.max(0,on-48); return y.slice(st) }
function attackCut(y){ const n=y.length; let mx=0; for(let i=0;i<n;i++){ const a=Math.abs(y[i]); if(a>mx)mx=a } let on=0; for(let i=0;i<n;i++){ if(Math.abs(y[i])>mx*0.03){ on=i; break } } const st=Math.max(0,on-24); const o=new Float64Array(2*R); const m=Math.min(n-st,2*R); for(let i=0;i<m;i++) o[i]=y[st+i]; return o }
const BANDS=[40,100,200,400,800,1600,3200,6400,12800]; const WINS=[[0,.02],[.02,.08],[.08,.25],[.25,.8],[.8,2.]]
function rfftPow(s,n){ const re=new Float64Array(n), im=new Float64Array(n); const N=s.length; let w2=0; for(let i=0;i<N;i++){ const w=0.5-0.5*Math.cos(2*Math.PI*i/(N-1)); w2+=w*w; re[i]=s[i]*w } fft(re,im); const p=new Float64Array(n/2); for(let i=0;i<n/2;i++) p[i]=(re[i]*re[i]+im[i]*im[i])/(w2*n); return p }
function hanning(n){ const w=new Float64Array(n); for(let i=0;i<n;i++) w[i]=0.5-0.5*Math.cos(2*Math.PI*i/(n-1)); return w }
function likeBands(y){
  const ref=(()=>{ let mx=0; for(let i=0;i+4800<=y.length && i<R;i+=1200){ let s=0; for(let j=i;j<i+4800;j++) s+=y[j]*y[j]; mx=Math.max(mx,s/4800) } return mx })()
  const out=[]; for(const [a,b] of WINS){ const s0=Math.round(a*R), n=Math.round(b*R); const len=Math.max(0,Math.min(n-s0,y.length-s0)); if(len<64||y.length<(a+0.5*(b-a))*R){ out.push(null); continue } let nf=32768; while(nf<len) nf<<=1; const p=rfftPow(y.subarray(s0,s0+len),nf); const o=[]; for(let k=0;k<BANDS.length-1;k++){ let e=0; const lo=BANDS[k], hi=BANDS[k+1]; for(let j=Math.ceil(lo*nf/R); j<hi*nf/R && j<p.length;j++) e+=p[j]; const v=Math.max(-90,Math.round(10*Math.log10(2*e/ref+1e-12))); o.push(v) } out.push(o) }
  return out
}
function get(y,i){ return i<y.length?y[i]:0 }
export function metrics(y,midi,real){
  const yc=likeCut(y); const e=convsq(yc,96); let top=0; const lim=Math.min(yc.length,28800); for(let i=0;i<lim;i++) if(e[i]>top)top=e[i]; let ri=0; while(ri<yc.length && e[ri]<=top*0.70710678) ri++; const rise=ri/48;
  const bands=likeBands(yc);
  const far = real? (()=>{ let s=0,n=0; for(let w=0;w<5;w++) for(let k=0;k<8;k++){ const p=real.bands[w][k], q=bands[w][k]; if(Math.max(p,q)>-50){ s+=Math.abs(Math.max(p,-55)-Math.max(q,-55)); n++ } } return s/n })() : 0;
  // attack
  const ya=attackCut(y); const ea=convsq(ya,96); let am=0; for(let i=0;i<14400;i++) if(ea[i]>am)am=ea[i]; let pk=0,ten=0; for(let i=0;i<14400;i++) if(ea[i]>pk)pk=i; while(ten<ea.length && ea[ten]<=am*0.70710678) ten++; const atk=ten/48, pkms=pk/48;
  // between partials over 0..0.25s
  const n=16384; const s=ya.subarray(0,12000); const p=rfftPow(s,n); const f0=440*Math.pow(2,(midi-69)/12); const hz=i=>i*R/n; const w=[], near=new Uint8Array(n/2);
  for(let k=1;k<=60;k++){ const fk=f0*k*Math.sqrt(1+0.0004*k*k); const tol=Math.max(14,fk*0.012); for(let i=Math.max(0,Math.floor((fk-tol)*n/R)); i<=Math.min(n/2-1,Math.ceil((fk+tol)*n/R)); i++) near[i]=1 }
  let es=0, et=0; for(let i=0;i<n/2;i++){ const f=hz(i); if(f>40&&f<9000){ et+=p[i]; if(!near[i]) es+=p[i] } } const btw=10*Math.log10(es/et+1e-12);
  return {rise,bands,far,atk,pk:pkms,btw}
}
export function targetEnv(midi){
  const E={33:[-2,-4,-8,-13,-14],45:[-3,-6,-12,-22,-22],57:[-5,-12,-14,-17,-21],69:[-8,-13,-20,-25,-29],81:[-18,-18,-12,-30,-35],93:[-16,-20,-26,-36,-37],50:[-3,-8,-14,-19,-26],65:[-7,-16,-27,-32,-31],72:[-12,-21,-18,-31,-34]}
  return E[midi]
}
export function envDiff(y,midi){ const e=convsq(y,96); const E=(a,b)=>{ let s=0; for(let i=Math.round(a*R);i<Math.round(b*R);i++) s+=y[i]*y[i]; return 10*Math.log10(s/((b-a)*R)+1e-18) }; const z=E(.02,.12); const T=targetEnv(midi); return [.25,.5,1,2,3].map((t,i)=>Math.round(E(t,t+.1)-z-T[i])) }
export const ROWS=[['A1',33],['D3',50],['A2',45],['A3',57],['F4',65],['A4',69],['C5',72],['A5',81],['A6',93]]
export function evaluate(p,b,{only,quiet}={}){
  const real=JSON.parse(fs.readFileSync(new URL('./real.json',import.meta.url))); const res={}
  for(const [nm,midi] of ROWS){ if(only&&!only.includes(nm))continue; const y=synth(midi,0.9,0.5,p,b); const m=metrics(y,midi,real[nm]); m.env=envDiff(y,midi); res[nm]=m }
  if(!quiet){ let s=''; for(const [nm] of ROWS){ if(!res[nm])continue; const m=res[nm]; s+=`${nm} far ${m.far.toFixed(1)} rise ${real[nm].rise}/${m.rise.toFixed(1)} atk ${m.atk.toFixed(1)} btw ${m.btw.toFixed(1)} env ${JSON.stringify(m.env)}\n` } console.log(s) }
  return res
}

// ----- attack bands (ears piano_attack) -----
const AB=[[20,100],[100,250],[250,500],[500,1000],[1000,2000],[2000,4000],[4000,8000],[8000,16000]]
function attackCut2(y){ const n=y.length; let mx=0; for(let i=0;i<n;i++){ const a=Math.abs(y[i]); if(a>mx)mx=a } let on=0; for(let i=0;i<n;i++){ if(Math.abs(y[i])>mx*0.03){ on=i; break } } const st=Math.max(0,on-24); const o=new Float64Array(2*R); const m=Math.min(n-st,2*R); for(let i=0;i<m;i++) o[i]=y[st+i]; return o }
export function attackBands(y){
  const ya=attackCut2(y)
  function specPow(a,b){ const s0=Math.round(a*R), len=Math.round(b*R)-s0; let n=8192; while(n<len)n<<=1; const re=new Float64Array(n), im=new Float64Array(n); let w2=0; for(let i=0;i<len;i++){ const w=0.5-0.5*Math.cos(2*Math.PI*i/(len-1)); w2+=w*w; re[i]=ya[s0+i]*w } fft(re,im); const p=new Float64Array(n/2); for(let i=0;i<n/2;i++) p[i]=(re[i]*re[i]+im[i]*im[i])/w2; return {p,n} }
  const refS=specPow(0,.1); let ref=0; for(let i=0;i<refS.p.length;i++){ const f=i*R/refS.n; if(f>20&&f<16000) ref+=refS.p[i] } ref/=refS.n
  const out={}
  for(const [a,b] of [[0,.01],[.01,.03],[.03,.08],[.08,.2],[.2,.5],[.5,1.2]]){ const {p,n}=specPow(a,b); const arr=[]; for(let k=0;k<AB.length-1;k++){ let e=0; const lo=AB[k][0], hi=AB[k][1]; for(let i=Math.ceil(lo*n/R); i<hi*n/R && i<p.length; i++) e+=p[i]; arr.push(Math.round(10*Math.log10((e/n)/ref+1e-12))) } out[a+'-'+b]=arr }
  return out
}
// ----- partials relative to fundamental (all3.part) -----
const partCache={}
export function partRel(y,midi){
  // y: from onset, at least 1s
  const n=262144; const re=new Float64Array(n), im=new Float64Array(n); let w2=0; const N=R; for(let i=0;i<N;i++){ const w=0.5-0.5*Math.cos(2*Math.PI*i/(N-1)); w2+=w*w; re[i]=y[i]*w } fft(re,im);
  const f0=440*Math.pow(2,(midi-69)/12); const h=[];
  for(let k=1;k<=8;k++){ const fk=f0*k*Math.sqrt(1+0.0004*k*k); const lo=Math.floor(fk*0.98*n/R), hi=Math.floor(fk*1.02*n/R)+2; let m=0; for(let j=lo;j<=hi&&j<n/2;j++){ const v=re[j]*re[j]+im[j]*im[j]; if(v>m)m=v } h.push(10*Math.log10(m+1e-18)) }
  return h.map(v=>v-h[0])
}
export function cutStart(y){ const n=y.length; let mx=0; for(let i=0;i<n;i++){ const a=Math.abs(y[i]); if(a>mx)mx=a } let on=0; for(let i=0;i<n;i++){ if(Math.abs(y[i])>mx*0.05){ on=i; break } } return Math.max(0,on-48) }
export const PART_T={A1:[22,11,20,23,14],A2:[6,11,9,-1,6],A3:[3,2,-2,-20,-4],A4:[-7,-15,-20,-26,-30],A5:[-13,-30,-38,-70,-77],A6:[-29,-66,-64,-74,-70],D3:[1,3,0,-7,9],F4:[-7,-17,-24,-34,-39],C5:[-6,-14,-21,-29,-42]}
