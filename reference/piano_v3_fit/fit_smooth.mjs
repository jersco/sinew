import { Worker } from 'node:worker_threads'
import fs from 'node:fs'
import { GSPEC, initG, workerEval, build, CURVES, BOARD } from './smooth.mjs'
const NAMES=['A1','A2','A3','A4','A5','A6','D3','F4','C5']; const TRAIN=['A1','A2','A3','A4','A5','A6']; const REQ=new Set(['A1','A2','A3','A4','A5','D3','F4','C5'])
const real=JSON.parse(fs.readFileSync(new URL('./real.json',import.meta.url)))
const ATK_T={A1:11.2,A2:8.0,A3:7.6,A4:6.0,A5:2.3,A6:8.9}; const BT={A1:-6.7,A2:-12.5,A3:-20.6,A4:-22.8,A5:-21.4,A6:-5.8}
function penalty(nm,r){
  const isA=nm[0]==='A'; let sc=0; const pen={far:0,rise:0,atk:0,btw:0,env:0,part:0,ab:0}
  pen.far+=r.far; if(REQ.has(nm)) pen.far+=4*Math.max(0,r.far-5.6)
  if(isA){ const dr=Math.abs(r.rise-real[nm].rise), da=Math.abs(r.atk-ATK_T[nm]); pen.rise+=16*Math.max(0,dr-2.4); pen.atk+=16*Math.max(0,da-2.4) }
  else { const dr=Math.abs(r.rise-real[nm].rise); pen.rise+=0.6*Math.max(0,dr-4.5) }
  const lo=(nm==='A3'||nm==='A4'||nm==='A5')?-27.0:-99, hi=(nm==='A3'||nm==='A4'||nm==='A5')?-15.0:99
  let pb=Math.max(0,lo-r.btw,r.btw-hi); if(pb===0&&isA){ pb=Math.max(0,Math.abs(r.btw-BT[nm])-4.5) } pen.btw+=4*pb
  const elim=nm==='A6'?5.9:4.6; for(const v of r.env){ const d=Math.max(0,Math.abs(v)-elim); pen.env+=2.2*d*d }
  // partials only for the six A notes (D3/F4/C5 held out): held to +-6 dB, mild extra beyond
  if(isA) for(const v of r.pd){ const d=Math.max(0,Math.abs(v)-6.0); pen.part+=1.2*d }
  for(const [wk,rk] of [['0.01-0.03','10-30'],['0.03-0.08','30-80'],['0.08-0.2','80-200']]) for(let k=1;k<=5;k++){ const d=Math.abs(r.ab[wk][k]-real[nm].attack[rk][k]); pen.ab+=0.8*Math.max(0,d-6.5) }
  for(const k of Object.keys(pen)) sc+=pen[k]; return {sc,pen}
}
function clampP(v,lo,hi){ return Math.min(hi,Math.max(lo,v)) }
// persistent worker pool of 4
const NICE=Number(process.env.NW||4); const workers=[]; let nextId=1; const waiting=new Map()
for(let i=0;i<NICE;i++){ const w=new Worker(new URL('./smooth.mjs',import.meta.url)); w.on('message',m=>{ const cb=waiting.get(m.id); waiting.delete(m.id); cb(m.out) }); workers.push(w) }
let rr=0
export async function evalG(g, names=TRAIN){
  // split names across workers
  const chunks=Array.from({length:NICE},()=>[]); names.forEach((n,i)=>chunks[i%NICE].push(n)); const out={}
  await Promise.all(chunks.filter(c=>c.length).map(c=>new Promise(res=>{ const id=nextId++; waiting.set(id,o=>{ Object.assign(out,o); res() }); workers[rr++%NICE].postMessage({id,g,names:c}) })))
  return out
}
export async function total(g, names=TRAIN, detail=false){
  const r=await evalG(g,names); let sc=0; const pen={}; const per={}
  for(const nm of names){ const p=penalty(nm,r[nm]); sc+=p.sc; pen[nm]=p.sc; per[nm]={...r[nm],sc:p.sc,pen:p.pen} }
  return detail?{sc,pen,per}:sc
}
export async function descend(g, sweeps=2, names=TRAIN, log=console.error){
  let cur=await total(g,names); log('start',cur.toFixed(2))
  for(let sw=0;sw<sweeps;sw++){
    let improved=false
    for(let pi=0;pi<GSPEC.length;pi++){
      const sp=GSPEC[pi]; const curVal=g[pi]; let bestVal=curVal, bestSc=cur; const frac=[0.35,0.18,0.08,-0.08,-0.18,-0.35]
      const cands=frac.map(f=> sp.mode==='log'? curVal*Math.exp(f*1.6) : sp.mode==='log1'? curVal + (curVal>0? f*Math.max(curVal,1.5) : f*1.5) : curVal + f*(sp.hi-sp.lo)*0.5)
      const gs=[]; for(const nv of cands){ const c=clampP(nv,sp.lo,sp.hi); if(Math.abs(c-curVal)>1e-9){ const gg=Array.from(g); gg[pi]=c; gs.push([c,gg]) } }
      // evaluate all candidates at once (parallel across workers, 4 at a time)
      for(let b0=0;b0<gs.length;b0+=4){
        const batch=gs.slice(b0,b0+4); const scores=await Promise.all(batch.map(([c,gg])=>total(gg,names)))
        for(let j=0;j<batch.length;j++){ if(scores[j]<bestSc-1e-4){ bestSc=scores[j]; bestVal=batch[j][0] } }
      }
      if(bestVal!==curVal){ g[pi]=bestVal; cur=bestSc; improved=true }
      if(pi%6===5) log(` sweep ${sw} param ${pi}/${GSPEC.length} cur ${cur.toFixed(2)}`)
    }
    log('sweep',sw,cur.toFixed(2)); if(!improved) break
  }
  return {g,score:cur}
}
export async function report(g){ const r=await evalG(g,NAMES); for(const nm of NAMES){ const p=penalty(nm,r[nm]); console.log(nm,'sc',p.sc.toFixed(1),'far',r[nm].far.toFixed(1),'rise',real[nm].rise.toFixed(1)+'/'+r[nm].rise.toFixed(1),'atk',r[nm].atk.toFixed(1),'btw',r[nm].btw.toFixed(1),'env',JSON.stringify(r[nm].env),'pd',JSON.stringify(r[nm].pd.map(v=>Math.round(v))),'pen',JSON.stringify(Object.fromEntries(Object.entries(p.pen).map(([k,v])=>[k,+v.toFixed(1)])))) } }
export function close(){ workers.forEach(w=>w.terminate()) }
