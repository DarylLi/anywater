const {chromium}=require('playwright'),fs=require('node:fs'),{pathToFileURL}=require('node:url')
;(async()=>{
 const all=process.argv.includes('all'),dir=all?(process.argv.includes('stack')?'out/submerge/web/':'out/dive/'):'out/dive-test/'
 fs.mkdirSync(dir,{recursive:true})
 const browser=await chromium.launch({channel:'chrome',headless:true,args:['--use-angle=d3d11','--enable-unsafe-swiftshader']})
 try{
   const page=await browser.newPage({viewport:all?{width:1920,height:1080}:{width:960,height:540}})
   const errors=[]
   page.on('pageerror',e=>errors.push(e.message))
   page.on('console',msg=>{if(msg.type()==='error')errors.push(msg.text())})
   const url=pathToFileURL(process.cwd()+'/Dive.html').href
   await page.goto(url+'?capture')
   const depths=[]
   for(const i of all?Array.from({length:288},(_,i)=>i):[0,60,78,80,81,85,92,108,135,168,210,248,287]){
     if(errors.length)throw Error(errors[0].slice(0,1300))
     let [jpeg,d]=await page.evaluate(t=>window.diveFrame(t),i/24)
     depths.push([i,d])
     fs.writeFileSync(dir+String(i).padStart(4,'0')+'.jpg',Buffer.from(jpeg.split(',')[1],'base64'))
     if(!all||i%48===0)console.log(i,d.toFixed(2))
   }
   if(depths[0][1]>=0||depths.at(-1)[1]<2||depths.filter((p,i)=>i&&p[1]*depths[i-1][1]<0).length!==1)throw Error('Unexpected surface crossing')
   if(all)fs.writeFileSync(dir+'depths.json',JSON.stringify(depths))
   await page.goto(url)
   await page.locator('#time').fill('9')
   await page.getByText(/below/).waitFor({timeout:5000})
   await page.locator('#ride').click()
   await page.getByText(/above/).waitFor({timeout:5000})
   if(errors.length)throw Error(errors[0].slice(0,1100))
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1})
