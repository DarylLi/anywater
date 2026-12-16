// A 4.5 m Innerscene beluga. Body coordinates run from the tail to the melon.
const model=Uint8Array.fromBase64?Uint8Array.fromBase64(asset):Uint8Array.from(atob(asset),c=>c.charCodeAt(0))
const size=new DataView(model.buffer).getUint32(12,true)
const doc=JSON.parse(new TextDecoder().decode(model.subarray(20,20+size)))
function section(i){
 const b=doc.bufferViews[i],off=28+size+(b.byteOffset||0)
 return model.subarray(off,off+b.byteLength)
}
const geo=new T.BufferGeometry()
for(const [slot,prop,dim] of [[0,'position',3],[1,'normal',3],[2,'uv',2],[3,'index',1]]){
 const part=section(slot),data=slot===3?new Uint16Array(part.buffer,part.byteOffset,part.length/2):new Float32Array(part.buffer,part.byteOffset,part.length/4)
 const attr=new T.BufferAttribute(data,dim)
 if(slot===3)geo.setIndex(attr)
 else geo.setAttribute(prop,attr)
}
const skin=new T.Texture()
skin.flipY=false
const ready=createImageBitmap(new Blob([section(4)],{type:'image/png'})).then(bitmap=>{
 skin.image=bitmap;skin.needsUpdate=true
})
const stations=Array.from({length:49},()=>new T.Vector4())
const animal=new T.Mesh(geo,new T.ShaderMaterial({
 uniforms:{...optics,stations:{value:stations},skin:{value:skin}},
 vertexShader:`
 uniform vec4 stations[49];
 uniform float uShot;
 varying vec2 tex;
 varying vec3 W,N,rest;
 void main(){
  tex=uv;rest=position;
  float f=position.x*48./4.5;
  int j=min(int(f),47);
  vec4 mid=mix(stations[j],stations[j+1],f-float(j));
  float a=mid.z;
  // Flippers pivot about the shoulder. Fluke tips follow the peduncle.
  float paddle=smoothstep(.39,.585,abs(position.z))*smoothstep(2.36,2.86,position.x);
  float phase=uShot*2.38;
  float sweep=paddle*(.32*sin(phase*.63+sign(position.z)*.33)-.17);
  float flex=(1.-smoothstep(.06,.6,position.x))*.115*sin(phase-5.7)*abs(position.z);
  vec3 p=position-vec3(0.,.525,0.);
  p.y+=flex+sweep*.29;
  p.z+=paddle*sign(p.z)*sweep*.055;
  p.xy=mid.xy+p.y*vec2(-sin(a),cos(a));
  vec3 n=vec3(normal.x*cos(a)-normal.y*sin(a),normal.x*sin(a)+normal.y*cos(a),normal.z);
  n.z-=sign(p.z)*sweep*n.y;
  N=normalize(mat3(modelMatrix)*n);
  W=(modelMatrix*vec4(p,1.)).xyz;
  gl_Position=projectionMatrix*viewMatrix*vec4(W,1.);
 }`,
 fragmentShader:volume+`
 varying vec2 tex;
 varying vec3 W,N,rest;
 uniform sampler2D skin;
 void main(){
  vec3 v=normalize(cameraPosition-W),n=normalize(N);
  vec3 beam=normalize(-uBeam);
  vec2 hit=W.xz+uBeam.xz*((-2.8-W.y)/uBeam.y);
  vec2 q=hit/32.+.5;
  float flux=textureLod(uLight,q,1.65).r;
  float soft=textureLod(uLight,q,3.2).r;
  float shafts=clamp(.56+.29*soft+.32*flux,.65,1.92);
  float wrap=max(0.,(dot(n,beam)+.28)/1.28);
  float rim=pow(1.-abs(dot(n,v)),3.)*max(0.,n.y+.18);
  vec3 skinRGB=texture2D(skin,tex).rgb;
  float mottling=.96+.025*sin(55.*rest.x+sin(rest.y*83.)+sin(rest.z*55.))+.018*cos(163.*rest.z+sin(rest.y*97.));
  // Two refracting bands project a caustic net from above in world metres.
  vec2 pos=hit*vec2(4.75,6.8)+vec2(.44,-.24)*uShot;
  pos+=.58*sin(pos.yx*1.35+uShot*.44)+.25*cos(pos.yx*2.3-uShot*.64);
  float fold=sin(pos.x+cos(pos.y*1.62))+sin(pos.y+.87*sin(pos.x))+.42*cos(2.6*pos.x-1.6*pos.y+.5*uShot);
  float net=exp(-abs(fold)*5.5);
  float ambient=.045+.122*(n.y+1.)+.06*max(0.,dot(n,v));
  float dapple=max(0.,.43+n.y)*(.2+.8*wrap)*net;
  shafts=clamp(shafts+.14*sin(hit.x*5.4+hit.y*3.5-uShot),.65,1.8);
  vec3 lit=skinRGB*skinRGB*mottling*vec3(1.42,1.02,1.12)*(ambient+(.92*wrap+.36*rim)*shafts+.76*dapple);
  lit+=vec3(.35,.59,.65)*pow(max(0.,dot(n,normalize(beam+v))),31.)*.11;
  float dist=length(W-cameraPosition);
  gl_FragColor=vec4(waterPath(lit*1.28*exp(-.23*max(0.,dist-6.)),-v,dist),1.);
  `+tone+`
 }`
}))
animal.frustumCulled=false
scene.add(animal)
// Integrate tangent angles along an inextensible spine. The travelling
// dorsoventral wave strengthens caudally. Alternate powered beats and glides.
function swim(t){
 animal.visible=t>4.3
 const phase=t*2.38+.37*Math.sin(.84*t)
 const strength=.86+.14*Math.cos(.93*t)-.37*ease(11.9,14.2,t)
 const ds=4.5/48
 let x=0,y=0
 for(let j=0;j<=48;j++){
  const s=1-j/48
  const fluke=ease(.872,.977,s)
  const pitch=strength*(.036*Math.sin(phase-2*s)
    +.59*ease(.33,.924,s)**1.55*Math.sin(phase-4.8*s)
    -.71*fluke*Math.sin(phase-4.8*s-.59))
    +.058*Math.sin(t*.78)*ease(.72,.94,1-s)
  if(j>0){
   const a=.5*(pitch+stations[j-1].z)
   x+=ds*Math.cos(a);y+=ds*Math.sin(a)
  }
  stations[j].set(x,y,pitch,0)
 }
 const ox=stations[27].x,oy=stations[27].y
 for(const v of stations){v.x-=ox;v.y-=oy}
 const dt=t-10.9,turn=ease(10.6,16.8,t)
 animal.position.set(1.44*dt-.93*turn,-5.57+3.45*ease(7.6,16.8,t)+.08*Math.sin(phase),-10.56-.113*(dt-.32)**2)
 animal.rotation.set(.22*Math.sin(.85*t)+.24*turn,Math.atan2(.226*(dt-.32),1.44-.25*turn),
    .052+.26*ease(8.,12.5,t)-.14*turn+.035*Math.cos(phase),'YZX')
}
function follow(t){
 const pan=ease(5.05,8.65,t),rise=ease(9.1,16.5,t)
 cam.position.x+=.5*rise
 const drop=.93*ease(6,11,t)
 cam.position.y-=drop
 U.uWet.value+=drop
 cam.position.z+=.32*Math.max(0,t-7.5)
 cam.fov=54+5*ease(3.5,5,t)-14*pan+6*rise
 const pitch=.057+.32*ease(3.4,5.52,t)-.449*pan+.475*rise+.012*Math.sin(1.4*t)
 const yaw=.153-.51*ease(4.5,7.9,t)+.99*ease(7.9,15.8,t)
 cam.rotation.set(pitch,-yaw,-.041*Math.cos((t-3.35)*1.21),'YXZ')
 cam.updateProjectionMatrix()
 bg.position.copy(cam.position)
 swim(t)
}
window.belugaReady=ready
window.ridePose=()=>({eye:cam.position.toArray(),matrix:cam.matrixWorld.toArray(),fov:cam.fov,depth:U.uWet.value})
