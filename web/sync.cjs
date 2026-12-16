require('fs').mkdirSync('out',{recursive:true})
const {chromium}=require('playwright')
const {pathToFileURL}=require("url"),fs=require('fs')
;(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true,args:['--use-angle=d3d11','--enable-unsafe-swiftshader']})
 try{
 let p=await b.newPage({viewport:{width:2048,height:858}}),errors=[]
 p.on('pageerror',e=>{console.log(e.message);errors.push(e.message)})
 p.on('console',e=>{if(e.type()==='error'){console.log(e.text().slice(0,1300));errors.push(e.text())}})
 let url=pathToFileURL(process.cwd()+'/Matched.html').href
 await p.goto(url+'?capture')
 const path='out/locked/'
 fs.mkdirSync(path,{recursive:true})
 let mats=[],all=process.argv.includes('all')
 for(let i of all?Array.from({length:480},(_,j)=>j):[0,95,240,382,479]){
  let [jpg,mat]=await p.evaluate(async f=>await window.getFrame(f),i)
  if(errors.length)throw Error('Rendering failed')
  fs.writeFileSync(path+String(i).padStart(4,'0')+'.jpg',Buffer.from(jpg.split(',')[1],'base64'))
  mats.push(mat)
  if(!(i%60))console.log('frame',i)
 }
 if(all)fs.writeFileSync('out/web_camera.json',JSON.stringify(mats))
 await p.goto(url)
 await p.getByText('Pause',{exact:true}).click({timeout:5000})
 await p.locator('#scrub').fill('238')
 await p.keyboard.press('ArrowRight')
 await p.waitForTimeout(500)
 console.log(await p.locator('#info').textContent(),errors.length)
 if(errors.length||!(await p.locator('#info').textContent()).includes('240'))throw Error('Playback check failed')
 }finally{await b.close()}
})()
