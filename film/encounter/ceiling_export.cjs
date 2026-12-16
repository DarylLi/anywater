// Export the shot's simulation fields only. No rendered surface or animal pixels.
const fs=require('node:fs'),path=require('node:path'),{chromium}=require('playwright')
const root=path.resolve(__dirname,'../../out'),dir=path.join(root,'underface','sim')
fs.mkdirSync(dir,{recursive:true})
const hook=`
window.readOcean=async i=>{
 draw(i/24)
 const parts=[]
 function read(target,attachment=0){
  const buffer=new Uint16Array(target.width*target.height*4)
  r.readRenderTargetPixels(target,0,0,target.width,target.height,buffer,undefined,attachment)
  parts.push(buffer)
 }
 for(let j=0;j<4;j++){
  const target=water.sim.out[j][water.sim.parity]
  read(target);read(target,1)
 }
 read(focus)
 if(i===81)read(pano)
 const result=await fetch('/field/'+i,{method:'POST',body:new Blob(parts)})
 if(!result.ok)throw Error('Failed to write '+i)
 // Separate breaker bubbles for the composite, with no baked light shafts.
 r.setRenderTarget(mist)
 const scale=U.jetScale.value
 const zoom=cam.zoom
 cam.zoom=20.6/18
 cam.updateProjectionMatrix()
 U.jetScale.value*=540/r.domElement.height*cam.zoom
 r.render(foamCloud,cam)
 U.jetScale.value=scale
 cam.zoom=zoom
 cam.updateProjectionMatrix()
 r.setRenderTarget(null)
 return [pixels(mist,true),cam.position.toArray(),U.uTime.value]
}
`
const source=fs.readFileSync(path.join(root,'Orca-Pod.html'),'utf8')
 .replace('follow(sec);renderIrradiance();','follow(sec);')
 .replace('  expose()','  cam.updateMatrixWorld()')
 .replace('window.diveFrame=',hook+'window.diveFrame=')
const track=JSON.parse(fs.readFileSync(path.join(root,'orca-pod/frames/track.json')))
;(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true,args:['--use-angle=d3d11']})
 try{
  const p=await b.newPage({viewport:{width:960,height:540}})
  p.on('pageerror',e=>console.error(e.message.slice(0,260)))
  await p.route('http://localhost/**',async route=>{
   if(route.request().url()==='http://localhost/sync/drops.js')return route.fulfill({path:path.join(root,'sync/drops.js')})
   const hit=new URL(route.request().url()).pathname.match(/^\/field\/(\d+)$/)
   if(!hit)return route.fulfill({contentType:'text/html',body:source})
   const data=route.request().postDataBuffer()
   if(+hit[1]===81)fs.writeFileSync(path.join(dir,'sky.bin'),data.subarray(6291456))
   fs.writeFileSync(path.join(dir,hit[1]+'.bin'),data.subarray(0,6291456))
   await route.fulfill({body:'ok'})
  })
  await p.goto('http://localhost/?capture')
  for(let i=81;i<384;i++){
   const [air,eye,t]=await p.evaluate(i=>window.readOcean(i),i)
   if(Math.max(...eye.map((v,j)=>Math.abs(track[i].eye[j]-v)))>.002||Math.abs(t-64.1-i*.78/24)>.001)throw Error('Camera or wave phase mismatch at '+i)
   fs.writeFileSync(path.join(dir,'air'+i+'.jpg'),Buffer.from(air,'base64'))
   if(i%36===0)console.log(i,t)
  }
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
