// Match the Waves opener's warm ivory type, brass rules and slow optical push.
const fs=require('node:fs'),path=require('node:path'),{Resvg}=require('@resvg/resvg-js')
const dst=path.resolve(__dirname,'../../out/orca-pod/art')
fs.mkdirSync(dst,{recursive:true})
const font={loadSystemFonts:false,fontFiles:['BASKVILL.TTF','segoeuib.ttf','segoeuisb.ttf'].map(f=>'C:/Windows/Fonts/'+f)}
const marks=['../Unreal.svg','../Blender.svg','Three.svg'].map(f=>fs.readFileSync(path.join(__dirname,f),'utf8')
 .replace('stroke="#000"','stroke="#fff"').replace('stroke-width="4"','stroke-width="6"'))
function symbol(i,x,y,h){
 const w=i===1?h*1.235:h
 const b64=Buffer.from(marks[i]).toString('base64')
 return `<image x="${x-w/2}" y="${y-h/2}" width="${w}" height="${h}" href="data:image/svg+xml;base64,${b64}"/>`
}
function draw(name,w,h,s){
 const svg=`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}">${s}</svg>`
 fs.writeFileSync(path.join(dst,name+'.png'),new Resvg(svg,{font}).render().asPng())
}
draw('title',2048,374,`<text x="1024" y="274" font-family="Baskerville Old Face" font-size="323" letter-spacing="9" text-anchor="middle" stroke="#fffaf2" stroke-width="4.8" fill="#fffaf2">AnyWater</text>`)
draw('across',2048,112,`<text x="1028" y="74" font-family="Segoe UI" font-weight="700" font-size="67" letter-spacing="8" text-anchor="middle" fill="#f7e0be">works across</text>
<path stroke="#d5af77" stroke-width="3" d="M499 55H711M1337 55H1549"/>`)
draw('engines',2048,210,symbol(0,749,105,152)+symbol(1,1024,105,147)+symbol(2,1309,105,184))
for(const [i,name] of ['Unreal Engine','Blender','Three.js'].entries()){
 draw('label'+i,500,118,symbol(i,62,59,[87,81,109][i])+`<text x="137" y="40" fill="#f7e0be" font-family="Segoe UI" font-size="24" font-weight="600" letter-spacing="5.5">MADE IN</text>
 <text x="135" y="95" fill="#fff" font-family="Segoe UI" font-size="49" font-weight="600">${name}</text>`)
}
