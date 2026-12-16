require('fs').mkdirSync('out',{recursive:true})
const {chromium}=require('playwright')
const {pathToFileURL}=require("url")
;(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true})
 try{
 let p=await b.newPage({viewport:{width:1152,height:834}}), errors=[]
 p.on('pageerror',e=>errors.push(e.message))
 await p.goto(pathToFileURL(process.cwd()+'/Compare.html').href)
 await p.waitForFunction(()=>document.querySelector('output').textContent.startsWith('096'),null,{timeout:6000})
 await p.screenshot({path:'out/qa-wipe.png'})
 await p.keyboard.press('ArrowRight')
 await p.waitForFunction(()=>document.querySelector('output').textContent.startsWith('097'))
 await p.locator('#left').selectOption('Unreal Engine')
 let box=await p.locator('canvas').boundingBox()
 await p.mouse.click(box.x+box.width*.65,box.y+box.height/2)
 await p.locator('#toggle').click();await p.waitForTimeout(520);await p.locator('#toggle').click()
 const [n,line]=await p.evaluate(()=>[parseInt(document.querySelector('output').textContent),parseFloat(document.querySelector('#bar').style.left)])
 console.log(n,line,errors)
 if(n<100||Math.abs(line-65)>.2||errors.length)throw Error('Comparison UI check')
 }finally{await b.close()}
})()
