// Blender east/north/up becomes Three.js east/up/south. Unreal uses north/east/up.
// Give the sun a crisp analytic disk. The panorama remains available for reflections.
bg.material.fragmentShader=bg.material.fragmentShader.replace('gl_FragColor.rgb=pow',`
 float ds=distance(d,normalize(vec3(.46,.043,-1.)));
 gl_FragColor.rgb=mix(gl_FragColor.rgb,vec3(32.,18.,8.),1.-smoothstep(.007,.0084,ds));
 gl_FragColor.rgb=pow`)
const U=water.uniforms
U.uFog.value.x=.004;U.uFog.value.y=.69;U.uSunColor.value.set(1.09,.59,.29);U.uScatter.value.set(.001,.071,.139);U.uSSS.value.x=2.1;U.uFoam.value.y=2.
const poses=/*POSES*/
const cache=new Map(),tasks=new Map(),N=480
function bytes(data){return Uint8Array.fromBase64?Uint8Array.fromBase64(data):Uint8Array.from(atob(data),ch=>ch.charCodeAt(0))}
window.upload=(i,d,n)=>cache.set(i,[bytes(d),bytes(n)])
function request(i){
 if(cache.has(i))return Promise.resolve(cache.get(i))
 if(tasks.has(i))return tasks.get(i)
 const promise=new Promise((resolve,reject)=>{
  const s=document.createElement('script')
  s.src='out/sync/'+i+'.js'
  s.onload=()=>{tasks.delete(i);s.remove();resolve(cache.get(i))}
  s.onerror=()=>{tasks.delete(i);s.remove();reject(Error('Missing data for '+i))}
  document.head.appendChild(s)
 })
 tasks.set(i,promise);return promise
}
function raw(data,w,h,linear){
 let tex=new T.DataTexture(data,w,h,T.RGBAFormat,T.UnsignedByteType)
 if(linear)tex.minFilter=tex.magFilter=T.LinearFilter
 tex.needsUpdate=true;return {value:tex}
}
U.displaced=raw(new Uint8Array(448*448*4),448,448,true)
U.steep=raw(new Uint8Array(448*448*4),448,448,true)
U.sec={value:0};U.num={value:0}
U.coeff={value:waves.map(a=>new T.Vector4(...a))}
const terrain=water.mesh
// World-aligned rest lattice, dense close to camera. UE basis for the analytic field.
let xs=[],ys=[]
for(let j=-1664;j<=1664;j++){
 if(Math.abs(j)<384||j%3===0||Math.abs(j)===1664)xs.push(j*18/256)
 if(j>=-186&&(j<552||j%3===0||j===1664))ys.push(j*18/256)
}
let grid=new T.PlaneGeometry(1,1,xs.length-1,ys.length-1)
let pos=grid.attributes.position
for(let y=0;y<ys.length;y++)for(let x=0;x<xs.length;x++)pos.setXYZ(x+y*xs.length,xs[x],0,-ys[y])
terrain.geometry=grid;terrain.material.side=T.DoubleSide
const vs=`
uniform vec4 coeff[35];
uniform sampler2D displaced;
uniform float sec;
varying vec3 vWorld,farNormal;
varying vec2 vXZ;
varying float vUnresolved,farFoam;
void main(){
 vec2 p=vec2(-position.z,position.x);
 vec3 disp=vec3(0.),J=vec3(1.,1.,0.);
 vec2 slope=vec2(0.);
 float wake=0.,dst=distance(position.xz,cameraPosition.xz);
 vec2 xy=vec2(p.y,p.x)/.068+vec2(224.5,70.5);
 float edge=min(min(xy.x,448.-xy.x),min(xy.y,448.-xy.y));
 float nearWeight=smoothstep(4.,60.,edge);
 if(nearWeight<1.){
 for(int i=0;i<35;i++){
  vec4 w=coeff[i];vec2 d=w.yx;
  float k=w.z,om=sqrt(9.81*k),phase=dot(d,p)*k-om*sec+float(i)*21.759;
  float sn=sin(phase),cs=cos(phase);
  float steepness=w.w*clamp(250./(k*(dst+1.))-.25,0.,1.);
  float q=steepness*1.26;
  disp+=vec3(-q*sn*d,steepness*cs)/k;
  slope-=steepness*sn*d;
  J-=q*cs*vec3(d*d,d.x*d.y);
  wake+=q*(cs*cos(om*.65)-sn*sin(om*.65));
 }
 }
 float det=J.x*J.y-J.z*J.z;
 vec3 ns=normalize(vec3(-slope.x*J.y+slope.y*J.z,-slope.y*J.x+slope.x*J.z,max(det,.075)));
 farNormal=vec3(ns.y,ns.z,-ns.x);
 vec3 recorded=(textureLod(displaced,xy/448.,0.).yxz-.5)*vec3(9.,9.,7.);
 disp=mix(disp*1.04,recorded,nearWeight);
 farFoam=clamp(1.1*(1.-det)+.28*wake+.14,0.,1.)*(.44+.76*smoothstep(.1,1.2,disp.z));
 vWorld=position+vec3(disp.y,disp.z,-disp.x);
 vXZ=position.xz;vUnresolved=.00047;
 gl_Position=projectionMatrix*viewMatrix*vec4(vWorld,1.);
}`
terrain.material.vertexShader=vs
// Macro normals, compression and foam come from the same data. Keep FPS capillaries,
 // slope variance, environmental reflections, GGX sunlight and underwater scattering.
terrain.material.fragmentShader=`
uniform sampler2D displaced,steep;
uniform float sec;
varying vec3 farNormal;
varying float farFoam;
`+terrain.material.fragmentShader
 .replace('vec2 slope = s0.xy + s1.xy + s2.xy + s3.xy;',`
  vec2 tc=(vec2(vXZ.x,-vXZ.y)/.068+vec2(224.5,70.5))/448.;
  float margin=448.*min(min(tc.x,tc.y),min(1.-tc.x,1.-tc.y));
  float weight=smoothstep(4.,60.,margin);
  vec3 n=texture2D(steep,tc).xyz*2.-1.;
  vec3 oceanN=normalize(mix(farNormal,vec3(n.x,n.z,-n.y),weight));
  vec2 slope=-(oceanN.xz/max(.055,oceanN.y))+.55*s3.xy+.17*s2.xy;
  `)
 .replace('slope+=fine*.19','slope+=fine*.31')
 .replace('float foam = clamp( ( uFoam.x - ( t0 + t1 + t2 - 2.0 ) ) * uFoam.y, 0.0, 1.0 );',`
 float memory=mix(farFoam,texture2D(displaced,tc).a,weight);
 float foam=smoothstep(.137,.908,pow(clamp(memory,0.,1.),.84)*mix(.76,1.1,weight));
 `)
 .replace('vec3 col = mix( body, refl, F ) + spec;',`
 vec3 goldDir=normalize(vec3(15.,6.,-38.)-vWorld);
 vec3 blueDir=normalize(vec3(-5.,5.,-27.)-vWorld);
 float gold=exp(-max(0.,1.-dot(R,goldDir))*101.);
 float blue=exp(-max(0.,1.-dot(R,blueDir))*98.);
 vec3 lamps=blue*vec3(.32,1.65,2.55)+gold*vec3(1.2,.39,.12);
 body*=.4+.65*smoothstep(-.6,1.1,vWorld.y);
 vec3 col=mix(body,refl*vec3(.21,.42,.62),F)+spec*(.04+.24*smoothstep(12.,20.,sec))+F*lamps*.88;
 `)
 .replace('vec3(.14,.22,.28)+sun *','vec3(.15,.34,.56)+sun *')
const [high,low,velocity]=window.births.map(v=>raw(bytes(v),4608,496,false))
window.births=null
const spray=new T.BufferGeometry()
spray.setAttribute('position',new T.BufferAttribute(new Float32Array(16*4608*3),3))
const mist=new T.Points(spray,new T.ShaderMaterial({uniforms:{high,low,velocity,num:U.num,scale:{value:1}},transparent:true,depthWrite:false,vertexShader:`
uniform sampler2D high,low,velocity;
uniform float num,scale;
varying float coverage,glint;
void main(){
 int slot=gl_VertexID/4608;
 int born=int(num)+1-slot;
 ivec2 addr=ivec2(gl_VertexID%4608,born+15);
 vec4 hi=texelFetch(high,addr,0),lo=texelFetch(low,addr,0),v=texelFetch(velocity,addr,0);
 float age=(float(slot)-lo.a+.5)/24.;
 if(v.a<.5||age<0.||age>.58){gl_PointSize=1.;gl_Position=vec4(3.,3.,3.,1.);coverage=0.;glint=0.;return;}
 vec3 start=(hi.rgb*256.+lo.rgb)/257.*vec3(40.,40.,4.)-vec3(8.,20.,0.);
 vec3 vel=v.rgb*16.-8.;
 vec3 p=start+age*(vel+age*vec3(-.82,-2.85,-4.905));
 vec3 world=vec3(p.y,p.z,-p.x);
 float d=max(.15,distance(world,cameraPosition));
 float radius=hi.a*.014*.53*(1.-smoothstep(.15,.58,age))*1.20;
 float pixel=d*(36./29.)/2048.;
 float extent=max(pixel*.87,radius*1.13);
 coverage=clamp(1.4*radius/extent,0.,1.)*smoothstep(.65,1.6,d)*smoothstep(0.,.12,radius/pixel);
 coverage*=(1.-smoothstep(18.,23.,start.x))*(1.-smoothstep(11.,14.,abs(start.y)));
 glint=clamp(.35+start.z*.26+.07*vel.z,0.,1.);
 gl_PointSize=clamp(scale*2.*extent/pixel,1.,18.);
 gl_Position=projectionMatrix*viewMatrix*vec4(world,1.);
}`,fragmentShader:`varying float coverage,glint;
void main(){vec2 q=gl_PointCoord*2.-1.;gl_FragColor=vec4(mix(vec3(.45,.63,.76),vec3(.84,.91,1.),glint),coverage*(1.-smoothstep(.24,1.,dot(q,q))));}`}))
mist.frustumCulled=false;scene.add(mist)
function pose(i){
 const [x,y,z,heading,down,bank,lens]=poses[i],rad=Math.PI/180
 cam.position.set(x-11,z,-y)
 cam.rotation.set(-down*rad,-heading*rad,-bank*rad,'YXZ')
 cam.aspect=2048/858;cam.fov=Math.atan(18/lens/cam.aspect)*2/rad;cam.updateProjectionMatrix()
 bg.position.copy(cam.position)
}
function paint(i,data){
 pose(i)
 U.displaced.value.image.data=data[0];U.steep.value.image.data=data[1]
 U.displaced.value.needsUpdate=U.steep.value.needsUpdate=true
 U.num.value=i;U.sec.value=i/24
 water.sim.time=60+i/24;water.update(0,cam.position)
 mist.material.uniforms.scale.value=r.domElement.width/2048
 r.render(scene,cam)
}
const capture=location.search.includes('capture')
r.setPixelRatio(1);r.setSize(2048,858,false)
function fit(){
 let w=Math.min(innerWidth,innerHeight*cam.aspect)
 r.domElement.style.cssText='position:fixed;inset:0;margin:auto;width:'+w+'px;height:'+(w/cam.aspect)+'px;z-index:-1'
}
pose(0);onresize=fit;fit()
function trim(i){for(let k of cache.keys())if((k-i+N)%N>14&&k!==i-1)cache.delete(k)}
function preload(i){for(let j=0;j<7;j++)request((i+j)%N)}
if(capture){
 window.getFrame=async i=>{
  preload(i);paint(i,await request(i));trim(i)
  return [r.domElement.toDataURL('image/jpeg',.99),cam.matrixWorld.elements]
 }
}else{
 const scrub=document.getElementById('scrub'),info=document.getElementById('info')
 let frame=0,playing=true,stamp=0,serial=0
 function toggle(){playing=!playing;play.textContent=playing?'Pause':'Play';stamp=0}
 play.onclick=toggle
 const seek=async i=>{
  const guard=++serial;frame=i;preload(i);const data=await request(i)
  if(guard!==serial)return
  paint(i,data);scrub.value=i;info.textContent='FRAME  '+String(i+1).padStart(3,'0')+'  /  480';trim(i)
 }
 scrub.oninput=()=>{if(playing)toggle();seek(+scrub.value)}
 onkeydown=e=>{
  if(e.code==='Space'){e.preventDefault();toggle()}
  if(['ArrowRight','ArrowLeft'].includes(e.code)){
   e.preventDefault();if(playing)toggle();seek((frame+(e.code==='ArrowRight'?1:-1)+N)%N)
  }
 }
 async function tick(ms){
  if(playing && (!stamp || ms-stamp>=1000/24)){
   if(!stamp)stamp=ms;else stamp=Math.max(ms-50,stamp+1000/24)
   await seek((frame+1)%N)
   if(frame===N-1&&playing)toggle()
  }
  requestAnimationFrame(tick)
 }
 seek(0).then(()=>requestAnimationFrame(tick))
}
}
