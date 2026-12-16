const fs=require("node:fs")
const {Resvg}=require("@resvg/resvg-js")
const fonts={loadSystemFonts:false,fontFiles:['BASKVILL.TTF','GOTHIC.TTF','GOTHICB.TTF','segoeui.ttf','segoeuisb.ttf','times.ttf'].map(p=>'C:/Windows/Fonts/'+p),defaultFontFamily:'Segoe UI'}
const ue=fs.readFileSync('Unreal.svg','utf8'),bl=fs.readFileSync('Blender.svg','utf8')
const logo=(s,w,h,x,y)=>'<image x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" href="data:image/svg+xml;base64,'+Buffer.from(s).toString('base64')+'"/>'
const draw=(filename,W,H,body)=>{
 const src='<svg xmlns="http://www.w3.org/2000/svg" width="'+W+'" height="'+H+'" viewBox="0 0 '+W+' '+H+'">'+body+'</svg>'
 const pic=new Resvg(src,{font:fonts})
 fs.writeFileSync(filename+'.png',pic.render().asPng())
}
function text(str,x,y,f,size,tracking=0,fill='#fffcf4',weight=400,anchor='start'){
 return '<text font-family="'+f+'" fill="'+fill+'" font-size="'+size+'" font-weight="'+weight+'" letter-spacing="'+tracking+'" x="'+x+'" y="'+y+'" text-anchor="'+anchor+'">'+str+'</text>'
}
const ease=x=>(x=Math.max(0,Math.min(x,1)),x*x*(3-2*x))
function group(x,y,k,a,content){return '<g transform="translate('+x+' '+y+') scale('+k+')" opacity="'+a+'">'+content+'</g>'}
function line(x,y,w,color,th=1.5){return '<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+th+'" fill="'+color+'"/>'}
function badge(isUE){
 const mark=isUE?logo(ue,76,76,0,0):logo(bl,88,72,-6,1)
 const phrase=text('MADE IN',102,21,'Segoe UI',21,5.4,'#fff4df',600)
 const engine=text(isUE?'Unreal Engine':'Blender',99,66,'Segoe UI',43,0,'#ffffff',600)
 return mark+phrase+engine
}
function labels(tag,w,h,k) {
 const piece='<defs><radialGradient id="v" r="1" cx="0" cy="0"><stop stop-color="#01101c" stop-opacity=".76"/><stop offset=".53" stop-color="#020f1f" stop-opacity=".40"/><stop offset="1" stop-color="#020c1a" stop-opacity="0"/></radialGradient></defs>'
 let layer=piece
 for(let i=0;i<3;i++){
  let x=tag=='full'?64:43,y=h*i+(tag=='full'?53:51)
  let shade='<rect width="920" height="319" fill="url(#v)"/>'
  layer+=group(0,i*h,k,.94,shade)+group(x,y,k,.985,i<2?badge(i===0):webBadge())
 }
 layer+=line(0,h-2,w,'#031017',4)
 draw(tag+'-labels',w,h*3,layer+line(0,2*h-2,w,'#031017',4))
}
function title(tag,w,k,count){
 const H=760
 fs.mkdirSync(tag,{recursive:true})
 for(let i=0;i<count;i++) {
  const t=i/24,q=ease(t/.58),alpha=1-ease((t-1.96)/.86),reveal=ease((t-.14)/.64)
  const gradient='<defs><linearGradient x1="0" y1="0" x2="0" y2="1" id="back"><stop stop-color="#030c14" stop-opacity="0"/><stop offset=".34" stop-color="#040e19" stop-opacity=".62"/><stop offset=".5" stop-color="#030d18" stop-opacity=".84"/><stop offset=".66" stop-color="#040e19" stop-opacity=".60"/><stop offset="1" stop-color="#030c14" stop-opacity="0"/></linearGradient></defs>'
  const veil='<rect width="'+w+'" height="'+H+'" fill="url(#back)" opacity="'+(alpha*(.79+.21*q))+'"/>'
  const ls=33+16*ease(t/2.82)
  const main=text('ANY WATER',ls*.27,29,'Baskerville Old Face',147,ls*.54,'#fffaf1',400,'middle')
  const small=text('UNREAL   /   BLENDER   /   THREE.JS',3,0,'Segoe UI',30,4.1,'#f4debc',600,'middle')
  const width=117*reveal
  const sub=small+line(-355-width,-10,width,'#d9b681')+line(355,-10,width,'#d9b681')
  const design=group(w/2,H/2-17*k+13*(1-q),k,alpha*(.84+.16*q),main)+group(w/2,H/2+96*k+9*(1-reveal),k,alpha*reveal,sub)
  draw(tag+'/'+String(i).padStart(3,'0'),w,H,gradient+veil+design)
 }
}
function webBadge(){
 return '<g stroke="#fff" stroke-width="4" fill="none" stroke-linejoin="round"><path d="M37 1L69 19V56L37 74L5 56V19Z M5 19L37 37L69 19M37 37V74 M37 1V37L5 56M37 37L69 56"/></g>'+text('MADE IN',102,21,'Segoe UI',21,5.4,'#fff4df',600)+text('Three.js',99,66,'Segoe UI',43,0,'#fff',600)
}

title('reveal',1920,1.1,70)
for (let i=0;i<3;i++){
 const tag=['unreal','blender','web'][i],w=[427,314,327][i]
 const logo=i===2?webBadge():badge(i===0)
 draw('reveal/'+tag,w,100,group(10,11,1,1,logo))
}
