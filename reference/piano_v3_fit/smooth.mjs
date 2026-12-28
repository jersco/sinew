// One smooth set of curves over the keyboard: g (global numbers) -> per-note tables + board.
import { Worker, isMainThread, parentPort } from 'node:worker_threads'
import fs from 'node:fs'
import { B, T9, ROWS, synth, metrics, envDiff, attackBands, partRel, cutStart, PART_T, table9 } from './sim.mjs'
const NAMES=['A1','A2','A3','A4','A5','A6','D3','F4','C5']; const MIDI=[33,45,57,69,81,93,50,65,72]
const idxOf={A1:0,A2:1,A3:2,A4:3,A5:4,A6:5,D3:6,F4:7,C5:8}
// control points per curve: name -> [n, init[], lo, hi, mode]
export const CURVES={
 HISS_ATK_MS:[4,[11,8,5,8],1,45,'log'], HISS_TAU:[3,[0.10,0.06,0.045],0.005,0.3,'log'], HISS_LPC:[3,[0.28,0.45,0.8],0.05,0.92,'lin'], NOISE_AMP:[2,[2.5,2.5],0.2,120,'log'],
 KNOCK_AMP:[3,[2.5,3.0,4.0],0.3,60,'log'], KNOCK_MS:[3,[6,5,5],1,25,'log'], KNOCK_LP:[3,[0.03,0.05,0.08],0.008,0.25,'log'], KNOCK_HP:[3,[0.02,0.03,0.04],0.005,0.12,'log'],
 CONTACT_MS:[3,[0.9,0.6,0.45],0.15,2.5,'log'], EXPO_ADJ:[3,[0.0,0.0,0.0],-2,2.5,'lin'], Q_LOSS:[3,[0.75,0.9,0.92],0.2,0.97,'lin'], STRIKE_POS:[3,[0.11,0.118,0.12],0.05,0.25,'lin'],
 T60_PROMPT:[5,[2.2,0.9,0.8,0.6,1.35],0.5,4,'log',[0,0.2,0.4,0.53,1]], T60_AFTER:[6,[13.5,9.0,11.5,8.5,6.0,15.0],2.5,35,'log',[0,0.2,0.4,0.6,0.8,1]], AFTER_COUPLE:[4,[0.016,0.012,0.003,0.0003],0.00005,0.08,'log'], AFTER_DIRECT:[6,[0.30,0.0,0.25,0.03,0.0,0.0],0,0.7,'lin'],
}
export const BOARD={ wood:[1.0,0.4,2.5,'log'], shape:[-0.25,-0.6,0.6,'lin'], lowk:[6,0,12,'log1'], highfc:[4000,1500,9000,'log'], lowhp:[70,30,150,'log'] }
// flat vector order
export const GSPEC=[]; for(const [k,[n,init,lo,hi,mode]] of Object.entries(CURVES)) for(let i=0;i<n;i++) GSPEC.push({curve:k,i,init:init[i],lo,hi,mode,kind:'curve'}); for(const [k,[init,lo,hi,mode]] of Object.entries(BOARD)) GSPEC.push({curve:k,i:0,init,lo,hi,mode,kind:'board'})
export function initG(){ return GSPEC.map(s=>s.init) }
function interp(vals,p,pts){ const n=vals.length; if(n===1) return vals[0]; const pp=Math.min(1,Math.max(0,p)); let i=0; if(pts){ while(i<n-2 && pp>pts[i+1]) i++; const f=(pp-pts[i])/(pts[i+1]-pts[i]); return vals[i]+(vals[i+1]-vals[i])*Math.min(1,Math.max(0,f)) } const x=pp*(n-1); i=Math.min(n-2,Math.floor(x)); const f=x-i; return vals[i]+(vals[i+1]-vals[i])*f }
export function build(g){
  const P=JSON.parse(JSON.stringify({T60_PROMPT:[],T60_AFTER:[],AFTER_COUPLE:[],AFTER_DIRECT:[],Q_LOSS:[],CONTACT_MS:[],EXPO_ADJ:[],DETUNE:[],STRIKE_POS:[],VEL_SENS:[],NOISE_AMP:[],STR_NOISE:[],HISS_ATK_MS:[],HISS_TAU:[],HISS_LPC:[],KNOCK_AMP:[],KNOCK_LP:[],KNOCK_HP:[],KNOCK_MS:[]}))
  const vals={}; let at=0; for(const [k,[n]] of Object.entries(CURVES)){ vals[k]=g.slice(at,at+n); at+=n } const b={...B}
  const bs={}; for(const k of Object.keys(BOARD)){ bs[k]=g[at]; at++ }
  for(let i=0;i<9;i++){ const p=(T9[i]-33)/60; for(const k of Object.keys(CURVES)) P[k].push(interp(vals[k],p,CURVES[k][5])) }
  // fixed shapes from v2 for string spread & velocity sensitivity; VEL_SENS retuned separately
  P.DETUNE=[1.1,1.1,1.1,1.1,1.2,1.2,1.5,2.0,1.1]; P.VEL_SENS=[2.2,0.95,0.9,0.05,0.3,0.5,0.4,0.3,0.55]; P.STR_NOISE=[0,0,0,0,0,0,0,0,0]
  b.wood=bs.wood; b.shape=bs.shape; b.lowk=bs.lowk||0; b.highfc=bs.highfc; b.lowhp=bs.lowhp; b.lowfc=300; b.loword=4; b.seed=46; b.direct=0.05
  return {P,b}
}
export function workerEval(g, names){
  const {P,b}=build(g); const real=JSON.parse(fs.readFileSync(new URL('./real.json',import.meta.url))); const out={}
  for(const nm of names){ const midi=MIDI[NAMES.indexOf(nm)]; const y=synth(midi,0.9,0.5,P,b); const m=metrics(y,midi,real[nm]); const env=envDiff(y,midi); const st=cutStart(y); const yy=new Float64Array(216000); yy.set(y.subarray(Math.min(st,y.length),Math.min(y.length,st+216000))); const pd=partRel(yy,midi).slice(1,6).map((v,k)=>v-PART_T[nm][k]); const ab=attackBands(y); out[nm]={far:m.far,rise:m.rise,atk:m.atk,btw:m.btw,env,pd,ab} }
  return out
}
if(!isMainThread){
  parentPort.on('message', msg => { const out=workerEval(msg.g, msg.names); parentPort.postMessage({id:msg.id, out}) })
} else if(process.argv[1] && process.argv[1].endsWith('smooth.mjs')){
  // CLI: node smooth.mjs [g.json]: print full report for a g vector
  const g=process.argv[2]?JSON.parse(fs.readFileSync(process.argv[2])).g:initG(); const {P,b}=build(g)
  console.log('P='+JSON.stringify(P)); console.log('B='+JSON.stringify(b));
  const r=workerEval(g,NAMES); for(const nm of NAMES) console.log(nm,JSON.stringify(r[nm]))
}
