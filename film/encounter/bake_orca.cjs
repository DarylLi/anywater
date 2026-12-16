// Bake the live material in UV space and sample the exact Three.js swim for Cycles.
const fs=require('node:fs'), path=require('node:path'), T=require('three')
const {chromium}=require('playwright')
const out=path.resolve(__dirname,'../../out/orca-skin')
fs.mkdirSync(out,{recursive:true})
const read=name=>fs.readFileSync(path.join(__dirname,name),'utf8')
const src=read('orca.js')
const spine=Array.from({length:65},()=>new T.Vector4()),whale=new T.Group()
const ease=(a,b,t)=>{const u=T.MathUtils.clamp((t-a)/(b-a),0,1);return u*u*(3-2*u)}
const swim=new Function('spine','whale','ease',src.slice(src.indexOf('function swim('),src.indexOf('function follow('))+';return swim')(spine,whale,ease)
const poses=Array.from({length:384},(_,i)=>{
 swim(i/24);whale.updateMatrix()
 return {matrix:whale.matrix.toArray(),bones:spine.map(v=>v.toArray())}
})
fs.writeFileSync(path.join(out,'swim.json'),JSON.stringify(poses))
const asset=fs.readFileSync(path.join(__dirname,'orca.glb')).toString('base64')
async function bake(){
 const browser=await chromium.launch({channel:'chrome',headless:true,args:['--use-angle=d3d11']})
 try{
 const p=await browser.newPage()
 const png=await p.evaluate(({asset,skin})=>{
  const canvas=document.createElement('canvas')
  canvas.width=canvas.height=4096
  const gl=canvas.getContext('webgl2',{alpha:false,antialias:false})
  const program=gl.createProgram()
  function compile(type,body){
   const s=gl.createShader(type)
   gl.shaderSource(s,'#version 300 es\nprecision highp float;\n'+body)
   gl.compileShader(s)
   if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s))
   gl.attachShader(program,s)
  }
  compile(gl.VERTEX_SHADER,`in vec3 pos;in vec2 uv;out vec3 localP;uniform vec2 offset;
    void main(){localP=pos;gl_Position=vec4((uv*2.-1.)*vec2(1.,-1.)+offset,0.,1.);}`)
  compile(gl.FRAGMENT_SHADER,`in vec3 localP;out vec4 color;vec3 wp;float relief;
   ${skin.replace('n=skinNormal(n,height);','relief=height;')}
   void main(){
    vec3 n=vec3(0.,0.,1.);float polish,lid;
    vec3 c=pigmentation(n,polish,lid);
    color=vec4(c.g*sqrt(1.-lid),.52-.221*polish,.5+relief*85.,1.);
   }`)
  gl.linkProgram(program)
  if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program))
  gl.useProgram(program)
  const bytes=Uint8Array.fromBase64(asset),h=new DataView(bytes.buffer).getUint32(12,true)
  const model=JSON.parse(new TextDecoder().decode(bytes.slice(20,20+h)))
  const prim=model.meshes[0].primitives[0]
  function upload(i,name,k){
   const a=model.accessors[i],view=model.bufferViews[a.bufferView],start=28+h+(view.byteOffset||0)
   const mode=name?gl.ARRAY_BUFFER:gl.ELEMENT_ARRAY_BUFFER
   gl.bindBuffer(mode,gl.createBuffer())
   gl.bufferData(mode,bytes.subarray(start,start+view.byteLength),gl.STATIC_DRAW)
   if(name){
    const loc=gl.getAttribLocation(program,name)
    gl.enableVertexAttribArray(loc);gl.vertexAttribPointer(loc,k,a.componentType,false,0,a.byteOffset||0)
   }
   return a
  }
  upload(prim.attributes.POSITION,'pos',3);upload(prim.attributes.TEXCOORD_0,'uv',2)
  const indices=upload(prim.indices),offset=gl.getUniformLocation(program,'offset')
  // Expand UV islands into their gutter before drawing the undisturbed texels.
  for(const radius of [6,3,1,0]){
   const count=radius?8:1
   for(let j=0;j<count;j++){
    gl.uniform2f(offset,radius*Math.cos(j*Math.PI/4)/2048,radius*Math.sin(j*Math.PI/4)/2048)
    gl.drawElements(gl.TRIANGLES,indices.count,indices.componentType,indices.byteOffset||0)
   }
  }
  return canvas.toDataURL('image/png').split(',')[1]
 },{asset,skin:read('orca_skin.glsl')})
 fs.writeFileSync(path.join(out,'pigment-roughness-height.png'),Buffer.from(png,'base64'))
 }finally{await browser.close()}
}
bake().catch(e=>{console.error(e);process.exitCode=1})
