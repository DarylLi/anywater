// Capture simulation inputs rather than composited frames.
const fs=require('node:fs'),path=require('node:path'),{chromium}=require('playwright')
const root=path.resolve(__dirname,'..'),dir=path.join(root,'out/submerge')
fs.mkdirSync(dir,{recursive:true})
const hook=`
window.bake=async (i,poseOnly)=>{
 const depth=draw(i/24),sim=water.sim
 if(poseOnly)return {eye:cam.position.toArray(),angles:cam.rotation.toArray().slice(0,3),fov:cam.fov,depth,matrix:cam.matrixWorld.toArray()}; const parts=[]
 function read(target,attachment=0){
   let buffer=new Uint16Array(target.width*target.height*4)
   r.readRenderTargetPixels(target,0,0,target.width,target.height,buffer,undefined,attachment)
   parts.push(buffer)
 }
 for(let j=0;j<4;j++){
   read(sim.out[j][sim.parity],0)
   read(sim.out[j][sim.parity],1)
 }
 read(focus)
 if(i===0)read(pano)
 const result=await fetch('/field/'+i,{method:'POST',body:new Blob(parts)})
 if(!result.ok)throw Error('Failed to save field')
 return {eye:cam.position.toArray(),angles:cam.rotation.toArray().slice(0,3),fov:cam.fov,depth,matrix:cam.matrixWorld.toArray()}
}
`
const source=fs.readFileSync(path.join(root,'Dive.html'),'utf8').replace('window.diveFrame=',hook+'window.diveFrame=')
;(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true,args:['--use-angle=d3d11']})
 try{
   const p=await b.newPage({viewport:{width:640,height:360}})
   const errors=[]
   p.on('pageerror',e=>errors.push(e.message))
   p.on('console',m=>{if(m.type()==='error')errors.push(m.text())})
   await p.route('http://localhost/**',async route=>{
     let id=new URL(route.request().url()).pathname.match(/^\/field\/(\d+)$/)
     if(!id)return route.fulfill({contentType:'text/html',body:source})
     const data=route.request().postDataBuffer()
     if(+id[1]===0)fs.writeFileSync(path.join(dir,'sky.bin'),data.subarray(6291456))
     fs.writeFileSync(path.join(dir,id[1]+'.bin'),data.subarray(0,6291456))
     await route.fulfill({body:'ok'})
   })
   await p.goto('http://localhost/?capture')
   const poses=[]
   const prev=JSON.parse(fs.readFileSync(path.join(root,'out/dive/depths.json')))
   for(let i=0;i<288;i++){
     const pose=await p.evaluate(([i,skip])=>window.bake(i,skip),[i,process.argv.includes('poses')])
     if(errors.length)throw Error(errors[0])
     if(Math.abs(pose.depth-prev[i][1])>.001)throw Error('Depth mismatch at '+i)
     poses.push(pose)
     if(i%48===0)console.log(i,pose.depth)
     if(i%12===0||i===287)fs.writeFileSync(path.join(dir,'track.json'),JSON.stringify(poses))
   }
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
