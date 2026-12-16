// Render the same packed Lagrangian patch, foam memory and birth cohorts as L_Drift.
function driftOpening(){
 const track=/*TRACK*/
 const cache=new Map(),tasks=new Map()
 /*LOADER*/
 if(!window.births)throw Error('Extract the matched replay into out/sync before opening Drift / Dive.')
 const [high,low,velocity]=window.births.map(v=>raw(bytes(v),4608,496,false))
 window.births=null
 const U={
  displaced:raw(new Uint8Array(448*448*4),448,448,true),
  steep:raw(new Uint8Array(448*448*4),448,448,true),
  coeff:{value:waves.map(w=>new T.Vector4(...w))},sec:{value:0},num:{value:0},
  viewScale:{value:1},high,low,velocity
 }
 const view=new T.Scene(),lens=new T.PerspectiveCamera(45,16/9,.015,800)
 const terrain=new T.Mesh(new T.BufferGeometry(),new T.ShaderMaterial({uniforms:U}))
 /*GRID*/
 const common=`
 uniform float sec;
 float saturate(float a){return clamp(a,0.,1.);}
 /*DETAIL*/
 vec3 film(vec3 c){
   c=max(c,vec3(0.));
   // Fixed response curve fitted to the dawn exposure of the native renders.
   vec3 x=pow(c/(c+.63),vec3(.55));
   return clamp(((-1.69*x+2.34)*x+.355)*x-.034,0.,1.);
 }`
 terrain.material.vertexShader=vs
 terrain.material.fragmentShader=common+`
 uniform sampler2D displaced,steep;
 varying vec3 vWorld,farNormal;
 varying vec2 vXZ;
 varying float farFoam;
 const float Detail=.196,FoamBias=.015,Cyan=1.,Amber=1.;
 vec3 shade(){
  float t=sec;
  vec2 p=vec2(-vXZ.y,vXZ.x);
  vec3 world=vec3(-vWorld.z,vWorld.x,vWorld.y);
  vec3 disp=world-vec3(p,0.);
  vec3 Cam=100.*vec3(-cameraPosition.z,cameraPosition.x,cameraPosition.y);
  float dst=length(p-Cam.xy*.01);
  vec2 xy=p.yx/.068+vec2(224.5,70.5);
  float edge=min(min(xy.x,448.-xy.x),min(xy.y,448.-xy.y));
  float localMix=smoothstep(4.,60.,edge);
  vec4 dd=texture2D(displaced,xy/448.);
  vec4 ns=texture2D(steep,xy/448.);
  /*WATER*/
 }
 void main(){gl_FragColor=vec4(film(shade()*vec3(.98,1.04,1.08)),1.);}`
 view.add(terrain)
 const sky=new T.Mesh(new T.SphereGeometry(480,48,24),new T.ShaderMaterial({
  side:T.BackSide,depthWrite:false,uniforms:U,
  vertexShader:`varying vec3 ray;void main(){
   ray=vec3(-position.z,position.x,position.y);
   gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
  }`,
  fragmentShader:common+`
   varying vec3 ray;
   vec3 dawn(vec3 r,float t){
    /*SKY*/
   }
   void main(){vec3 d=normalize(ray);
    float rad=1.-dot(d,normalize(vec3(1.,.46,.043)));
    vec3 glow=vec3(.44,.29,.19)*exp(-rad*610.);
    gl_FragColor=vec4(film(dawn(d,sec)+glow),1.);
   }`
 }))
 sky.renderOrder=-50
 view.add(sky)
 // Motion-stretched spray, camera-facing quads in the same 16 birth cohorts
 // as the recorded UE material. Gravity and wind stay in north/east/up metres.
 const sprites=new T.InstancedBufferGeometry()
 sprites.copy(new T.PlaneGeometry(2,2))
 sprites.instanceCount=16*4608
 const mist=new T.Mesh(sprites,new T.ShaderMaterial({
  uniforms:U,transparent:true,depthWrite:false,side:T.DoubleSide,
  vertexShader:`
   uniform sampler2D high,low,velocity;
   uniform float num,viewScale;
   varying vec2 q;
   varying float coverage,glint;
   void main(){
    q=position.xy;
    int slot=gl_InstanceID/4608;
    int born=int(num)+1-slot;
    ivec2 addr=ivec2(gl_InstanceID%4608,born+15);
    vec4 hi=texelFetch(high,addr,0),lo=texelFetch(low,addr,0),v=texelFetch(velocity,addr,0);
    float age=(float(slot)-lo.a+.5)/24.;
    if(v.a<.5||age<0.||age>.58){gl_Position=vec4(3.,3.,3.,1.);coverage=0.;glint=0.;return;}
    vec3 start=(hi.rgb*256.+lo.rgb)/257.*vec3(40.,40.,4.)-vec3(8.,20.,0.);
    vec3 vel=v.rgb*16.-8.,gravity=vec3(-.82,-2.85,-4.905);
    vec3 p=start+age*(vel+age*gravity);
    vec3 toEye=vec3(-cameraPosition.z,cameraPosition.x,cameraPosition.y)-p;
    float d=max(.15,length(toEye));
    vec3 eye=toEye/d,right=normalize(cross(eye,vec3(0,0,1))),up=cross(right,eye);
    float radius=hi.a*.014*.53*(1.-smoothstep(.15,.58,age))*1.20;
    float pixel=d*viewScale/2048.;
    float extent=max(pixel*.87,radius*1.13);
    vec3 current=vel+2.*age*gravity;
    vec2 dir=vec2(dot(current,right),dot(current,up));
    float speed=max(.01,length(dir)),blur=min(1.32*extent,speed*.00028);
    vec2 axis=dir/speed;
    vec2 shift=q.x*vec2(-axis.y,axis.x)*extent+q.y*axis*(extent+blur);
    p+=right*shift.x+up*shift.y;
    coverage=clamp(1.4*radius/extent,0.,1.)*smoothstep(.65,1.6,d)*smoothstep(0.,.12,radius/pixel);
    coverage*=mix(.76,1.,smoothstep(1.2,4.5,d))*extent/(extent+blur);
    coverage*=(1.-smoothstep(18.,23.,start.x))*(1.-smoothstep(11.,14.,abs(start.y)));
    glint=clamp(.35+start.z*.26+.07*vel.z,0.,1.);
    gl_Position=projectionMatrix*viewMatrix*vec4(p.y,p.z,-p.x,1.);
   }`,
  fragmentShader:`varying vec2 q;varying float coverage,glint;
   void main(){
    gl_FragColor=vec4(mix(vec3(.45,.63,.76),vec3(.84,.91,1.),glint),
      clamp(coverage*.335*(1.-smoothstep(.32,1.,dot(q,q))),0.,1.));
   }`
 }))
 mist.frustumCulled=false
 view.add(mist)
 function draw(i,data){
  const [x,y,z,h,down,bank,mm]=track[i],rad=Math.PI/180
  lens.position.set(x-11,z,-y)
  lens.rotation.set(-down*rad,-h*rad,-bank*rad,'YXZ')
  lens.aspect=r.domElement.width/r.domElement.height
  lens.fov=2*Math.atan(18/mm/(16/9))/rad
  lens.updateProjectionMatrix()
  sky.position.copy(lens.position)
  U.displaced.value.image.data=data[0]
  U.steep.value.image.data=data[1]
  U.displaced.value.needsUpdate=U.steep.value.needsUpdate=true
  U.viewScale.value=36/mm
  U.sec.value=i/24
  U.num.value=i
  for(const j of cache.keys())if(Math.abs(j-i)>6)cache.delete(j)
 }
 async function load(i){
  for(let j=i+1;j<Math.min(i+5,track.length);j++)request(j).catch(()=>{})
  const data=await request(i)
  if(!data||data.some(a=>a.length!==448*448*4))throw Error('Invalid replay data '+i)
  return data
 }
 async function capture(i){
  draw(i,await load(i))
  r.render(view,lens)
  return [r.domElement.toDataURL('image/png'),lens.matrixWorld.elements,lens.fov]
 }
 return {load,draw,view,lens,capture}
}
