const fs=require('node:fs'), path=require('node:path'),http=require('node:http')
const root=path.resolve(__dirname,'..'),out=path.join(root,'out/interactions')
fs.mkdirSync(out,{recursive:true})
const atlas=fs.readFileSync(path.join(root,'out/fields/Field1.tga'))
if(atlas[2]!==2||atlas[16]!==32||atlas[17]!==8)throw Error('Expected bottom-up BGRA32')
const server=http.createServer((req,res)=>{
 const name=req.url.split('?')[0]
 if(name==='/sea'){
  const rows=448, stride=rows*4
  for(let f=60;f<228;f++){
   const tile=Buffer.allocUnsafe(stride*rows)
   for(let j=0;j<rows;j++){
    const start=18+stride*((6719-j-rows*(f>>4))*16+f%16)
    atlas.copy(tile,j*stride,start,start+stride)
   }
   res.write(tile)
  }
  return res.end()
 }
 const file={'/':'interactions/index.html','/demo.js':'interactions/demo.js','/physics.mjs':'interactions/physics.mjs','/three.js':'node_modules/three/build/three.module.js','/three.core.js':'node_modules/three/build/three.core.js'}[name]
 if(!file){res.writeHead(404);return res.end()}
 res.setHeader('Content-Type',name==='/'?'text/html':'text/javascript')
 fs.createReadStream(path.join(root,file)).pipe(res)
})
server.listen(process.argv[2]?0:8137,'127.0.0.1',async()=>{
 const url='http://127.0.0.1:'+server.address().port
 console.log(url)
 if(!process.argv[2])return
 const browser=await require('playwright').chromium.launch({channel:'chrome',args:['--use-angle=d3d11','--enable-unsafe-swiftshader']})
 try{
 const page=await browser.newPage({viewport:{width:960,height:540}})
 page.on('pageerror',console.error)
 page.on('console',c=>console.log(c.text().slice(0,600)))
 await page.goto(url+'/?capture')
 await page.waitForFunction(()=>window.draw)
 const movie=process.argv[2]==='movie'
 const frames=movie?Array.from({length:144},(_,i)=>i+18):[36,87,109,122,144]
 const log=[]
 for(const i of frames){
  const {jpg,...data}=await page.evaluate(i=>window.draw(i),i)
  fs.writeFileSync(path.join(out,i+'.jpg'),Buffer.from(jpg.split(',')[1],'base64'))
  log.push(data)
  if(!movie||i%24===0)console.log(data)
 }
 fs.writeFileSync(path.join(out,movie?'motion.json':'samples.json'),JSON.stringify(log))
 if(movie)require('node:child_process').execFileSync('ffmpeg',[
  '-loglevel','error','-y','-framerate','24','-start_number','18','-i','%d.jpg',
  '-frames:v','144','-pix_fmt','yuv420p','-c:v','libx264','-threads','3',
  '-crf','16','-movflags','+faststart','Breakwater.mp4'
 ],{cwd:out})
 }finally{await browser.close();server.close()}
})
