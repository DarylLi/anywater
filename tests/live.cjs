require('fs').mkdirSync('out',{recursive:true})
const {chromium}=require('playwright');
const {pathToFileURL}=require("url");
(async()=>{let browser=await chromium.launch({channel:'chrome',headless:true,args:['--enable-unsafe-swiftshader','--use-angle=d3d11']})
try{
let p=await browser.newPage({viewport:{width:960,height:540}});let errors=[]
p.on('pageerror',e=>errors.push(e.message));p.on('console',c=>{if(c.type()==='error')errors.push(c.text())})
await p.goto(pathToFileURL(process.cwd()+'/index.html').href)
await p.waitForTimeout(800)
console.log(errors.join(' ').slice(0,900))
if(errors.length)throw Error('shader or page error')
await p.screenshot({path:'out/web.png'})
await p.getByText('Harbor',{exact:true}).click({timeout:5000});await p.waitForTimeout(1800)
await p.getByText('Buoyancy on').click();await p.mouse.click(455,350)
await p.waitForTimeout(300);await p.screenshot({path:'out/harbor.png'})
await p.getByText('Windsea',{exact:true}).click()
await p.getByText('Pause',{exact:true}).click()
console.log(await p.locator('button').allTextContents(),errors.length)
await p.setViewportSize({width:390,height:844});await p.getByText('Play',{exact:true}).click();await p.waitForTimeout(420);await p.screenshot({path:'out/mobile.png'});await p.goto(pathToFileURL(process.cwd()+'/index.html').href+'?simple');await p.waitForTimeout(350);await p.getByText('Harbor',{exact:true}).click();console.log(await p.locator('small').textContent());if(errors.length)throw Error(errors.join(' ').slice(0,450))
}finally{await browser.close()}})()
