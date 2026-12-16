import assert from 'node:assert/strict'
import {Hull,Break} from './physics.mjs'
import {readFileSync} from 'node:fs'
const boat=new Hull(0,0,0)
function settle(field){
 for(let i=0;i<160;i++)boat.advance((x,z)=>({h:field(x,z)}))
}
const close=(a,b)=>assert.ok(Math.abs(a-b)<.002, [a,b].join(' vs '))
settle(()=>0)
boat.q.forEach(x=>close(x,0))
boat.q=[-.4,.1,-.1]
settle(()=>.6)
close(boat.q[0],.6)
close(boat.q[1],0)
close(boat.q[2],0)
settle((x,z)=>.09*x+.04*z)
close(boat.q[0],.09*boat.cx)
close(boat.q[1],.09)
close(boat.q[2],-.04)
const impact=new Break()
for(const u of [0,-3])impact.advance(()=>({u,h:1.6}))
assert.equal(impact.drops.length,0)
impact.advance(()=>({u:3,h:1.6}))
assert.ok(impact.drops.length>1000)
let foam=0
for(let i=0;i<110;i++){
 impact.advance(()=>({u:0,h:0}))
 foam=Math.max(foam,impact.foam.length)
}
assert.ok(foam>0)
assert.equal(impact.drops.length+impact.foam.length,0)
console.log('Equilibrium, recovery, slope, incoming flow, return and foam decay passed')
if(process.argv.includes('--movie')){
 const frames=JSON.parse(readFileSync(new URL('../out/interactions/motion.json',import.meta.url)))
 assert.equal(frames.length,144)
 frames.forEach((f,i)=>{
  assert.equal(f.frame,i+318)
  assert.ok(Object.values(f).every(Number.isFinite))
  if(i)assert.ok(Math.abs(f.h-frames[i-1].h)<.35)
 })
 for(const key of ['h','p','r','drops','peak']){
  const values=frames.map(f=>f[key])
  console.log(key,Math.min(...values),Math.max(...values),frames[values.indexOf(Math.max(...values))].frame)
 }
 assert.ok(Math.max(...frames.map(f=>f.drops))>10000)
}
