import fs from 'node:fs'
const {instance:{exports:e}}=await WebAssembly.instantiate(fs.readFileSync(process.argv[2]),{})
console.log(Object.keys(e)); e.__wasm_call_ctors?.()
const n=480000,p=e.blood_alloc(n*4,16)>>>0
const t=performance.now(); const r=e.render(110,p,n); const ms=performance.now()-t
const o=new Float32Array(e.memory.buffer,p,n); let pk=0; for(const x of o) pk=Math.max(pk,Math.abs(x))
let z=0; for(let i=1;i<n;i++) if(o[i-1]<0&&o[i]>=0) z++
console.log({r,ms,xRealtime:10000/ms,peak:pk,crossingsPerSec:z/10,end:o[n-1]})
