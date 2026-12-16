// Same lens and horizon across the three live sea states.
const fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url')
const {chromium}=require('playwright')
const root=path.resolve(__dirname,'../..')
const dir=path.join(root,'out/beluga')
const profiles=JSON.parse(fs.readFileSync(path.join(root,'profiles.json')))
const source=fs.readFileSync(path.join(root,'index.html'),'utf8')
 .replace('let target=presets.Squall','let target=presets[new URLSearchParams(location.search).get("state")]')
 .replace('r.setSize(2048,858);cam.aspect=2048/858','r.setSize(1920,1080);cam.aspect=16/9')
 .replace('18/29*858/2048','18/29*9/16')
 .replace('cam.position.set(0,h,0);cam.lookAt(.104,h+tilt-.065,-1);cam.rotateZ(roll)',`
 const t=(window.plateTime||0)/24
 const pitch=-.083-.023*Math.sin(t*1.18)
 cam.position.set(.2*Math.sin(.82*t),1.89+.2*Math.cos(t*1.13),-.31*t)
 cam.rotation.set(pitch,-.105-.02*t,-.026*Math.sin(1.38*t),'YXZ')`)
 .replace('new vec(.213,.102,-.972)','new vec(.30,.051,-1.)')
 .replace('17.*(1.-smoothstep(.011,.015,dist))','10.*(1.-smoothstep(.006,.01,dist))')
if(!source.includes('window.plateTime'))throw Error('Camera template changed')
fs.writeFileSync(path.join(dir,'states.html'),source)
;(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true,args:['--use-angle=d3d11','--enable-unsafe-swiftshader']})
 try{
 const p=await b.newPage({viewport:{width:1920,height:1080}}),errors=[]
 p.on('pageerror',e=>errors.push(e.message))
 p.on('console',m=>{if(m.type()==='error')errors.push(m.text())})
 for(const [index,name] of Object.keys(profiles).entries()){
  const first=[0,41,97][index],end=[72,128,195][index]
  const folder=path.join(dir,name)
  fs.mkdirSync(folder,{recursive:true})
  await p.goto(pathToFileURL(path.join(dir,'states.html')).href+'?capture&state='+name)
  for(let i=0;i<end;i++){
   const data=await p.evaluate(([i,first])=>{window.plateTime=i;const a=window.captureFrame();return i>=first?a[0]:null},[i,first])
   if(errors.length)throw Error(errors.join('\n').slice(0,600))
   if(data)fs.writeFileSync(path.join(folder,String(i).padStart(4,'0')+'.jpg'),Buffer.from(data.split(',')[1],'base64'))
  }
  console.log('Rendered',name)
 }
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
