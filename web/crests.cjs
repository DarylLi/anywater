const {chromium}=require('playwright')
const {pathToFileURL}=require('node:url'),fs=require('node:fs'),path=require('node:path')
const root=path.resolve(__dirname,'..')
const url=pathToFileURL(path.join(root,'out/Dive-Matched.html')).href
const dir=path.join(root,'out/submerge/crest/web')
fs.mkdirSync(dir,{recursive:true})
;(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true,args:['--use-angle=d3d11','--enable-unsafe-swiftshader']})
 try{
  const page=await browser.newPage({viewport:{width:2304,height:1296}})
  const errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error')errors.push(m.text())})
  function check(){if(errors.length)throw Error(errors.join('\n').slice(0,2500))}
  await page.goto(url+'?capture')
  check()
  const all=process.argv.includes('all'),poses=[]
  for(const i of process.argv.includes('playback')?[]:all?Array.from({length:81},(_,i)=>i):[0,12,24,38,53,70,80]){
   const [data,matrix,fov]=await page.evaluate(f=>window.crestFrame(f),i)
   check()
   fs.writeFileSync(path.join(dir,String(i).padStart(4,'0')+'.png'),Buffer.from(data.split(',')[1],'base64'))
   poses.push({matrix,fov})
   if(!all||i%10===0)console.log('Drift frame',i)
  }
  if(all&&poses.length===81)fs.writeFileSync(path.join(dir,'poses.json'),JSON.stringify(poses))
  await page.setViewportSize({width:960,height:540})
  await page.goto(url)
  await page.getByText(/above/).waitFor({timeout:15000})
  check()
  await page.getByText(/below/).waitFor({timeout:30000})
  await page.locator('#time').fill('9')
  await page.getByText(/below/).waitFor({timeout:10000})
  await page.locator('#ride').click()
  await page.getByText(/above/).waitFor({timeout:10000})
  check()
  console.log('Playback and restart passed')
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
