// Render the FPS ocean with a dawn panorama shared by the background and reflection pass.
const THREE=T
/*SEA_SOURCE*/
function oceanViewer(){
const play=document.getElementById('play'),ride=document.getElementById('ride')
const vec=T.Vector3, sun=new vec(.213,.102,-.972).normalize()
const pano=new T.WebGLRenderTarget(1536,768,{type:T.HalfFloatType,depthBuffer:false})
const quad=new T.PlaneGeometry(2,2), flat=new T.OrthographicCamera(-1,1,1,-1,0,1)
const vert='varying vec2 tex; void main(){tex=uv;gl_Position=vec4(position.xy,0.,1.);}'
const tone='gl_FragColor.rgb=pow(max(vec3(0.),gl_FragColor.rgb/(gl_FragColor.rgb+.63)),vec3(.54));'
const sky=new T.Mesh(quad,new T.ShaderMaterial({uniforms:{sun:{value:sun}},vertexShader:vert,fragmentShader:`
varying vec2 tex; uniform vec3 sun;
float hash(vec2 p){vec3 q=fract(p.xyx*vec3(.1031,.1030,.0973));q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float noise(vec2 p){vec2 a=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hash(a),hash(a+vec2(1,0)),f.x),mix(hash(a+vec2(0,1)),hash(a+1.),f.x),f.y);}
float cloud(vec2 p){float n=0.,a=.54;for(int i=0;i<7;i++){n+=a*noise(p);p=mat2(1.6,-1.2,1.2,1.6)*p+12.27;a*=.48;}return n;}
void main(){
 vec2 a=(tex-.5)*vec2(6.283185,3.14159);
 vec3 d=vec3(sin(a.x)*cos(a.y),sin(a.y),-cos(a.x)*cos(a.y));
 float h=max(d.y,0.),dist=length(d-sun);
 vec3 atmosphere=mix(vec3(.026,.056,.116),vec3(.139,.265,.413),exp(-4.7*h));
 vec2 p=d.xz*2.7/(h+.125);
 float high=cloud(p*1.47),low=cloud(p*.67+32.+.7*high);
 float c=mix(.53,.27*high+.73*low,smoothstep(.008,.175,h));
 vec3 glow=vec3(1.,.438,.195)*exp(-6.7*dist);
 vec3 col=atmosphere*(.33+.95*smoothstep(.29,.83,c))+glow*(.11+1.9*smoothstep(.26,.77,c));
 col+=vec3(1.,.65,.38)*(1.24*exp(-21.*dist)+17.*(1.-smoothstep(.011,.015,dist)));
 gl_FragColor=vec4(col,1.);
}`}))
r.setRenderTarget(pano);r.render(sky,flat);r.setRenderTarget(null)
let bg=new T.Mesh(new T.SphereGeometry(900,54,30),new T.ShaderMaterial({side:T.BackSide,depthWrite:false,uniforms:{pan:{value:pano.texture}},vertexShader:'varying vec3 dir; void main(){dir=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:`varying vec3 dir;uniform sampler2D pan;void main(){vec3 d=normalize(dir);gl_FragColor=texture2D(pan,vec2(atan(d.x,-d.z)/6.283185+.5,asin(d.y)/3.14159+.5));`+tone+'}'}))
cam.far=18000;cam.updateProjectionMatrix();bg.renderOrder=-50;scene.add(bg)
const water=createSea({renderer:r,skyMap:pano.texture,sunDir:sun,sunCol:[1.14,.758,.48],tone,level:0,fog:{density:.006,cap:.84},q:new URLSearchParams('wind=14&chop=1&seafoam=0.3&searough=0.017')})
water.sim.time=65.1;water.mesh.material.depthWrite=true;scene.add(water.mesh)
// Tear the film up along the rest coordinates of the FPS ocean. Reduce detail at distance.
water.mesh.material.fragmentShader='uniform float uWind;\n'+water.mesh.material.fragmentShader
 .replace('float cover = smoothstep',`
    vec2 pFoam=vXZ*vec2(1.,1.45)+vec2(-.115,.046)*uTime;
    float foamTwist=vnoise(pFoam*2.3)+.4*vnoise(pFoam*6.7);
    float whorl=vnoise(pFoam*8.2+foamTwist*3.3);
    float pores=vnoise(pFoam*33.4+whorl*2.75);
    float lace=1.-smoothstep(.015,.094,abs(whorl-.47+.16*(pores-.5)));
    float scaleFade=1.-smoothstep(9.,53.,dist);
    pat+=scaleFade*(.59*(whorl-.5)+.50*(pores-.5)+.135*lace);
    float cover = smoothstep`)
 .replace('vec3 lit = sun *','albedo*=mix(1.,.49+.72*pores+.28*lace,scaleFade);vec3 lit = vec3(.14,.22,.28)+sun *')
 .replace('vec3 Nrm = normalize',`
    vec2 cap=vXZ*vec2(7.5,11.4)-vec2(.84,1.45)*uTime;
    float q=vnoise(cap*.57);
    vec2 fine=vec2(vnoise(cap+3.*q),vnoise(cap.yx*1.57+2.3*q))-0.5;
    fine+=.57*(vec2(vnoise(cap*4.+fine),vnoise(2.8*cap.yx+q))-.5);
    slope+=fine*.19*smoothstep(4.,12.,uWind)*(1.-smoothstep(4.,33.,dist));
    vec3 Nrm = normalize`)
const U=water.uniforms
U.uScatter.value.set(.003,.072,.125);U.uSSS.value.x=2.1;U.uFoam.value.y=2.02
U.hit={value:new T.Vector4(0,0,0,-100)}
U.direction={value:new vec(0,1,0)}
U.eye={value:new vec(0,2,0)}
U.power={value:1}
water.mesh.material.vertexShader='uniform vec4 hit;uniform float uTime;\n'+water.mesh.material.vertexShader.replace('gl_Position = projectionMatrix',`
 float elapsed=uTime-hit.w,rad=length(vWorld.xz-hit.xz)-elapsed*2.5;
 vWorld.y+=.19*exp(-abs(elapsed)*1.65-rad*rad*3.)*cos(6.*rad)*step(0.,elapsed);
 gl_Position = projectionMatrix`)
const fields=`
uniform sampler2D uDisp0,uDisp1,uDisp2;
uniform vec4 uLength,hit;
uniform float uTime,power;
vec4 at(vec2 p){return textureLod(uDisp0,p/uLength.x,0.)+textureLod(uDisp1,p/uLength.y,0.)+textureLod(uDisp2,p/uLength.z,0.);}
float level(vec2 p){vec2 q=p;for(int i=0;i<3;i++)q=p-at(q).xz;return at(q).y;}
`
// Read one small strip, not the full maps. Nine probes average out unresolved chop.
const probeTarget=new T.WebGLRenderTarget(10,1,{type:T.FloatType,depthBuffer:false})
const reader=new T.Mesh(quad,new T.ShaderMaterial({uniforms:U,vertexShader:vert,fragmentShader:fields+`
uniform vec3 direction,eye;
void main(){
 float i=floor(gl_FragCoord.x);
 if(i<9.){gl_FragColor=vec4(level(vec2(mod(i,3.)-1.,(floor(i/3.)-1.)*2.15)),0.,0.,1.);return;}
 gl_FragColor=vec4(0.);
 if(direction.y<.2)for(int k=1;k<=180;k++){
  float d=float(k)*.135+float(k*k)*.001;vec3 p=eye+direction*d;
  if(p.y<level(p.xz)){gl_FragColor=vec4(p,1.);break;}
 }
}`}))
let frame=new Float32Array(40),busy=false,press=null,initialized=false
function sample(sync=false){
 if(busy)return
 busy=true;let ray=press;press=null
 U.direction.value.copy(ray||new vec(0,1,0));U.eye.value.copy(cam.position)
 r.setRenderTarget(probeTarget);r.render(reader,flat);r.setRenderTarget(null)
 const next=new Float32Array(40)
 if(sync){
  r.readRenderTargetPixels(probeTarget,0,0,10,1,next)
  frame=next;initialized=true;busy=false;return
 }
 r.readRenderTargetPixelsAsync(probeTarget,0,0,10,1,next).then(data=>{
  frame=next;initialized=true
  if(ray&&frame[39]>.5)U.hit.value.set(frame[36],frame[37],frame[38],water.sim.time)
 }).finally(()=>busy=false)
}
let seeds=new Float32Array(34000*3);for(let i=0;i<seeds.length;i++)seeds[i]=Math.random()
const geo=new T.BufferGeometry();geo.setAttribute('position',new T.BufferAttribute(seeds,3))
const particles=new T.Points(geo,new T.ShaderMaterial({uniforms:U,transparent:true,depthWrite:false,vertexShader:fields+`
varying float opacity;
void main(){
 vec3 seed=position;
 float age=fract(seed.z+uTime*1.85)*.54;
 vec2 root=(seed.xy-vec2(.5,.81))*vec2(41.,37.);
 vec4 field=at(root);
 vec3 pos=vec3(root.x,0.,root.y)+field.xyz;
 opacity=(1.-smoothstep(.01,.44,field.w-2.))*smoothstep(.08,.73,field.y)*power*(1.-smoothstep(.18,.51,age));
 pos+=age*vec3(.26+seed.z*1.12,1.56+seed.z*1.32-age*4.905,-.44+seed.y);
 if(seed.x<.068){
  age=uTime-hit.w;
  vec2 off=vec2(sin(seed.z*6.283),cos(seed.z*6.283))*(.6+seed.x*38.);
  pos=hit.xyz+vec3(off.x,1.9+seed.y*3.4-age*5.,off.y)*age;
  opacity=step(0.,age)*(1.-smoothstep(.21,.91,age));
 }
 vec4 mv=viewMatrix*vec4(pos,1.);
 gl_PointSize=clamp(20./max(1.,-mv.z),1.,5.);
 gl_Position=projectionMatrix*mv;
}`,fragmentShader:`varying float opacity;void main(){if(opacity<.01)discard;gl_FragColor=vec4(.87,.96,1.,opacity*.8*(1.-smoothstep(.09,.5,length(gl_PointCoord-.5))));}`}))
particles.frustumCulled=false;scene.add(particles)
let target=presets.Squall,p={...target},run=true,move=true,prev=performance.now(),tilt=0,roll=0,h=2.25,first=true,dirty=true
for(const name in presets){
 const el=document.createElement('button');el.textContent=name;el.className=target===presets[name]?'active':''
 el.onclick=()=>{target=presets[name];dirty=true;if(!run)play.click();for(let b of el.parentNode.children)b.classList.toggle('active',b===el)}
 document.querySelector('#sea').appendChild(el)
}
play.onclick=()=>{run=!run;play.textContent=run?'Pause':'Play'}
ride.onclick=()=>{move=!move;ride.classList.toggle('active',move);ride.textContent='Buoyancy '+(move?'on':'off');if(!run)play.click()}
r.domElement.onpointerdown=e=>{
 let ray=new T.Raycaster();ray.setFromCamera(new T.Vector2(e.clientX/innerWidth*2-1,1-e.clientY/innerHeight*2),cam)
 press=ray.ray.direction.clone();if(!run)play.click()
}
const capture=location.search.includes("capture")
function draw(ms){
 let dt=Math.min(.075,(ms-prev)*.001);prev=ms
 if(run){
 if(dirty){
 for(let k in p)p[k]+=(target[k]-p[k])*(1-Math.exp(-dt*3.4))
 Object.assign(water.params,{foamRecovery:.51,fetchKm:29,swellFetchKm:105,swellWindSpeed:5.8,windSpeed:2.6+7.2*p.chop,waveScale:.12+.715*p.swell,swellScale:.09+.41*p.swell,choppiness:1.0*p.pinch,timeScale:p.rate,capillaryFade:.13-.096*p.ripples})
 U.uFoam.value.x=.07+.26*p.foam;U.power.value=p.spray
 water.respec();dirty=Math.abs(target.swell-p.swell)>.001
 }
 water.update(dt,cam.position);sample(capture)
 if(initialized){
 let a=0,b=0,l=0,rr=0
 for(let j=0;j<3;j++){a+=frame[4*j]/3;b+=frame[4*(j+6)]/3;l+=frame[12*j]/3;rr+=frame[12*j+8]/3}
 let s=first?1:1-Math.exp(-dt*4.5);first=false
 tilt+=((move?Math.max(-.12,Math.min(.12,.092*(a-b))):0)-tilt)*s
 roll+=((move?Math.max(-.095,Math.min(.095,.105*(rr-l))):0)-roll)*s
 h+=((move?1.92+.17*(l+rr+a+b)+.32*frame[16]:3.15)-h)*s
 h=Math.max(h,frame[16]+.78)
 }
 }
 cam.position.set(0,h,0);cam.lookAt(.104,h+tilt-.065,-1);cam.rotateZ(roll)
 bg.position.copy(cam.position);r.render(scene,cam);if(!capture)requestAnimationFrame(draw)
}
if(capture){
 document.querySelector('header').hidden=true;document.querySelector('footer').hidden=true
 r.setPixelRatio(1);r.setSize(2048,858);cam.aspect=2048/858;cam.fov=2*Math.atan(18/29*858/2048)*180/Math.PI;cam.updateProjectionMatrix()
 water.sim.time=64.1
 for(let i=0;i<24;i++)draw(prev+1000/24)
 window.captureFrame=()=>{
  draw(prev+1000/24)
  return [r.domElement.toDataURL("image/jpeg",.984),[water.sim.time,h,tilt,roll,frame[16]]]
 }
}else requestAnimationFrame(draw)
}
