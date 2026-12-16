// Build a separate viewer and render real WebGL frames. Keep Dive.html intact.
const {chromium}=require('playwright'),fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url')
const pod=process.argv.includes('--pod'),lighting=pod||process.argv.includes('--light'),orca=lighting||process.argv.includes('--orca')
const species=orca?'orca':'beluga',viewer=pod?'Orca-Pod.html':lighting?'Orca-Light.html':orca?'Orca-Skin.html':'Encounter.html'
const root=path.resolve(__dirname,'../..'),out=path.join(root,'out'),dst=path.join(out,pod?'orca-pod':lighting?'orca-light':orca?'orca-skin':species)
const read=p=>fs.readFileSync(p,'utf8'),put=(p,s)=>fs.writeFileSync(p,s)
const setup="const asset='"+fs.readFileSync(path.join(__dirname,species+'.glb')).toString('base64')+"'\n"+read(path.join(__dirname,orca?'orca.js':'swim.js'))
 .replace('/* ORCA_SKIN */',orca?read(path.join(__dirname,'orca_skin.glsl')):'')
let movie=read(path.join(out,'Dive-Matched.html')).replaceAll('\r\n','\n').replace('function draw(sec){',setup.replace('window.belugaReady','window.animalReady')+'\nfunction draw(sec){')
 .replace('r.setRenderTarget(focus);r.render(gather,flat)','follow(sec);r.setRenderTarget(focus);r.render(gather,flat)')
 .replace('duration=12','duration=16').replace('max="12"','max="16"').replace('DRIFT / DIVE',orca?'ORCA':'ENCOUNTER')
if(lighting)movie=require('./light.cjs')(movie.replaceAll('\r\n','\n'))
if(lighting)movie=movie.replace('const passScene=', 'const tightPass='+pod+'; const passScene=')
if(pod)movie=movie.replace('window.ridePose=',read(path.join(__dirname,'pod_cache.js'))+'\nwindow.ridePose=')
if(!movie.includes('follow(sec)')||!movie.includes('window.animalReady'))throw Error('Unexpected dive template')
const url=pathToFileURL(path.join(out,viewer)).href
put(path.join(out,viewer),movie)
const all=process.argv.includes('all')
const dir=path.join(dst,all?'frames':'proof')
fs.mkdirSync(dir,{recursive:true})
;(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true,args:['--use-angle=d3d11','--enable-unsafe-swiftshader']})
 try{
 const p=await b.newPage({viewport:all||process.argv.includes('--hd')?{width:1920,height:1080}:{width:1024,height:576}})
 const errors=[]
 p.on('pageerror',e=>errors.push(e.message))
 p.on('console',m=>{if(m.type()==='error')errors.push(m.text())})
 await p.goto(url+'?capture')
 await p.evaluate(()=>window.animalReady)
 const track=JSON.parse(read(path.join(out,'submerge/track.json'))).slice(0,81)
 const list=all?Array.from({length:303},(_,j)=>81+j):lighting?[88,118,120,122,127,131,135,139,142,145,152,159,166,173,180,187,194,201,208,215,222,233,255,258,286,308,334,359,383]:[88,127,152,166,187,210,233,255,258,286,308,334,359,383]
 for(const i of list){
   const [data,pose]=await p.evaluate(i=>[window.diveFrame(i/24)[0],window.ridePose()],i)
   if(errors.length)throw Error(errors.join('\n').slice(0,1600))
   put(path.join(dir,String(i).padStart(4,'0')+'.jpg'),Buffer.from(data.split(',')[1],'base64'))
   if(pod){
    const [animals,field,mist]=await p.evaluate(i=>window.cachePod(i/24),i)
    pose.animals=animals
    const id=String(i).padStart(4,'0')
    put(path.join(dir,'field'+id+'.png'),Buffer.from(field,'base64'))
    put(path.join(dir,'mist'+id+'.jpg'),Buffer.from(mist,'base64'))
   }
   track[i]=pose
   if(i%24===0||!all)console.log(i,pose.depth.toFixed(2))
 }
 put(path.join(dir,'track.json'),JSON.stringify(track))
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
