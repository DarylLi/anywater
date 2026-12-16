// A separate camera on the live FFT surface. World space is in metres, Y up.
const U=water.uniforms, mat=water.mesh.material
const capture=location.search.includes('capture')
const ease=(a,b,t)=>{let x=T.MathUtils.clamp((t-a)/(b-a),0,1);return x*x*(3-2*x)}
Object.assign(water.params,{windSpeed:7.5,fetchKm:31,swellWindSpeed:6,swellFetchKm:105,
  waveScale:.59,swellScale:.45,choppiness:.82,capillaryFade:.084,foamRecovery:.5})
water.respec()
U.uFoam.value.set(.33,2.05,.84,0)
U.uScatter.value.set(.003,.081,.128)
U.uSSS.value.x=2.2
const optics={uWet:{value:0},uShot:{value:0},uLight:{value:null},
 uBeam:{value:sun.clone().negate().multiplyScalar(1/1.333)}}
optics.uBeam.value.y=-Math.sqrt(1-optics.uBeam.value.x**2-optics.uBeam.value.z**2)
Object.assign(U,optics)

// Project a grid of sun rays through the displaced surface. Their density on
// a receiver plane represents focused light. Folds accumulate additively.
const focus=new T.WebGLRenderTarget(512,512,{depthBuffer:false,type:T.HalfFloatType,
 minFilter:T.LinearMipmapLinearFilter,generateMipmaps:true})
optics.uLight.value=focus.texture
const grid=new T.PlaneGeometry(40,40,320,320)
const gather=new T.Mesh(grid,new T.ShaderMaterial({uniforms:U,side:T.DoubleSide,
 transparent:true,blending:T.AdditiveBlending,depthWrite:false,depthTest:false,
 vertexShader:`
 uniform sampler2D uDisp0,uDisp1,uDisp2,uSlope0,uSlope1,uSlope2;
 uniform vec4 uLength;
 uniform vec3 uSunDir;
 varying vec2 rest;
 varying float power;
 void main(){
    vec2 q=position.xy;
    rest=q;
    vec4 d=textureLod(uDisp0,q/uLength.x,0.)+textureLod(uDisp1,q/uLength.y,0.)+textureLod(uDisp2,q/uLength.z,1.);
    vec2 s=textureLod(uSlope0,q/uLength.x,0.).xy+textureLod(uSlope1,q/uLength.y,1.).xy+textureLod(uSlope2,q/uLength.z,2.).xy;
    vec3 n=normalize(vec3(-s.x,1.,-s.y));
    vec3 ray=refract(-uSunDir,n,1./1.333);
    vec2 projected=q+d.xz+ray.xz*((-2.8-d.y)/min(-.2,ray.y));
    power=smoothstep(.02,.46,dot(n,uSunDir))*smoothstep(1.92,2.55,d.a);
    gl_Position=vec4(projected/16.,0.,1.);
 }`,fragmentShader:`
 varying vec2 rest;
 varying float power;
 void main(){
   vec2 a=dFdx(rest),b=dFdy(rest);
   float gain=abs(a.x*b.y-a.y*b.x)*256.;
   gl_FragColor=vec4(vec3(power*min(3.,gain)),1.);
 }`}))
gather.frustumCulled=false
const volume=`
uniform float uWet,uShot;
uniform sampler2D uLight;
uniform vec3 uBeam;
vec3 waterPath(vec3 radiance,vec3 ray,float dist){
    float path=min(dist,29.);
    vec3 trans=exp(-path*vec3(.365,.112,.074));
    float mu=clamp(dot(ray,-uBeam),0.,1.);
    float forward=pow(mu,9.);
    float light=0.;
    // Integrate along the camera ray through the moving light field.
    float jitter=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711,.005838))));
    for(int i=0;i<14;i++){
        float travel=(float(i)+jitter)*(path/14.);
        vec3 p=cameraPosition+travel*ray;
        vec2 xz=p.xz+uBeam.xz*((-2.8-p.y)/uBeam.y);
        vec2 uv=xz/32.+.5;
        float flux=textureLod(uLight,uv,1.25+travel*.11).r;
        float edge=max(abs(uv.x-.5),abs(uv.y-.5));
        flux=mix(min(flux,4.),.75,smoothstep(.36,.5,edge));
        light+=flux*exp(-.125*travel+.095*min(p.y,0.));
    }
    vec3 deep=mix(vec3(.00055,.012,.026),vec3(.002,.062,.101),smoothstep(-.64,.94,ray.y));
    vec3 haze=vec3(.12,.22,.26)*(.045+2.4*forward*forward)*light*path/112.;
    return radiance*trans*(1.-smoothstep(12.,29.,dist))+deep*(1.-trans)+haze;
}
`
// Keep capillary facets small relative to the swell. Band-limit the finest
// pair as its projected wavelength falls below a pixel.
mat.fragmentShader=mat.fragmentShader.replace('vec3 Nrm = normalize', `
  vec2 chopUV = vXZ*vec2(39.,67.)+uTime*vec2(.62,-2.25)+1.75*fine;
  float resolve = 1.-smoothstep(.25,1.2,length(fwidth(chopUV)));
  vec2 facets = vec2(vnoise(chopUV),vnoise(chopUV.yx*1.64+.6))-.5;
  slope+=(.14*fine+.135*facets*resolve)*(1.-smoothstep(6.,31.,dist));
  vec3 Nrm = normalize`).replace('vec3 col = mix( body, refl, F ) + spec;', `
  vec3 lightDir=normalize(vec3(-.26,.24,-1.));
  vec3 col=mix(body*.85,refl*vec3(.74,.94,1.09),F)+spec*.48;
  col+=F*vec3(.22,1.05,1.55)*exp(-max(0.,1.-dot(R,lightDir))*73.);
  `)
mat.side=T.DoubleSide
mat.fragmentShader=volume+mat.fragmentShader.replace('// the body of the water:',`
  if(!gl_FrontFacing){
    vec3 ray=-V;
    // The local normal sets the edge of Snell's window. Blend over a pixel
    // of slope variation to prevent bright flicker at the critical angle.
    vec2 grad=s0.xy+s1.xy+.86*s2.xy+.44*s3.xy+.093*fine;
    vec3 n=normalize(vec3(-grad.x,1.,-grad.y));
    float ci=clamp(dot(ray,n),0.,1.);
    float eta=1.333;
    float k=1.-eta*eta*(1.-ci*ci);
    float ct=sqrt(max(.00001,k));
    float rs=(eta*ci-ct)/(eta*ci+ct);
    float rp=(ci-eta*ct)/(ci+eta*ct);
    float blur=clamp(.6*fwidth(k),.006,.19);
    float pass=smoothstep(-blur,blur,k)*(1.-.5*(rs*rs+rp*rp));
    vec3 outside=normalize(eta*(ray-ci*n)+ct*n);
    vec3 light=skyLod(outside,1.5);
    float angle=max(0.,1.-dot(outside,uSunDir));
    light=light*vec3(5.6,6.4,5.15)+vec3(2.76,1.29,1.06)*(10.*exp(-angle*515.)+1.35*exp(-angle*75.));
    vec3 mirror=reflect(ray,n);
    vec3 reflected=mix(vec3(.0007,.008,.024),vec3(.002,.027,.044),smoothstep(-1.,.24,mirror.y));
    vec3 underside=mix(reflected,light,pass);
    float froth=smoothstep(.12,.9,foam+.23*(vnoise(vXZ*8.)-.5));
    underside=mix(underside,vec3(.15,.41,.48)*(.53+.58*vnoise(vXZ*4.)),froth);
    gl_FragColor=vec4(waterPath(underside,ray,dist),1.);
    ${tone}
    return;
  }
  // the body of the water:`)
Object.assign(bg.material.uniforms,optics)
bg.material.fragmentShader=volume+bg.material.fragmentShader.replace(tone,`
    float sub=smoothstep(-.018,.018,uWet-.045*d.y);
    if(sub>0.)gl_FragColor.rgb=mix(gl_FragColor.rgb,waterPath(vec3(0.),d,30.),sub);
    ${tone}`)

// Invert horizontal displacement to find the surface over the lens.
const heightTarget=new T.WebGLRenderTarget(1,1,{type:T.FloatType,depthBuffer:false})
U.lens={value:new T.Vector2()}
const probe=new T.Mesh(quad,new T.ShaderMaterial({uniforms:U,vertexShader:vert,fragmentShader:`
uniform sampler2D uDisp0,uDisp1,uDisp2;
uniform vec4 uLength;
uniform vec2 lens;
void main(){
  vec2 q=lens;
  vec3 d=vec3(0.);
  for(int i=0;i<5;i++){
    d=textureLod(uDisp0,q/uLength.x,0.).xyz+textureLod(uDisp1,q/uLength.y,0.).xyz+textureLod(uDisp2,q/uLength.z,0.).xyz;
    q=lens-d.xz;
  }
  gl_FragColor=vec4(d.y,0.,0.,1.);
}`}))
const level=new Float32Array(4)
function surface(){
 U.lens.value.set(cam.position.x,cam.position.z)
 r.setRenderTarget(heightTarget);r.render(probe,flat)
 r.readRenderTargetPixels(heightTarget,0,0,1,1,level)
 r.setRenderTarget(null)
 return level[0]
}

// A plume of entrained air rises from the entry point. Each bubble has a
// different radius, terminal speed and path. Sparse smaller motes give scale.
let seed=751
const rand=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296)
const cloud=new T.BufferGeometry()
cloud.setAttribute('position',new T.BufferAttribute(Float32Array.from({length:32000*3},rand),3))
U.pointScale={value:capture && innerWidth>=1280 ? 2 : 1}
const bubbles=new T.Points(cloud,new T.ShaderMaterial({uniforms:U,transparent:true,depthWrite:false,
 vertexShader:`
 uniform float uShot,uWet,pointScale;
 varying float opacity,size;
 void main(){
   float age=uShot-3.35;
   vec3 p=position;
   float a=p.x*6.283185;
   float k=fract(p.z*179.6+p.x*56.9);
   bool trail=gl_VertexID<13900;
   size=pow(k,4.);
   vec3 x=vec3(p.x*14.-7.,p.y*6.-6.5,p.z*12.-9.);
   if(trail){
     float rad=(.075+1.46*p.y*p.y)*(.85+.21*age);
     x=vec3(cos(a)*rad,-.11-p.z*p.z*1.83,sin(a)*rad-1.75);
     x.y+=age*(.115+size*.33);
     x.xz+=.056*sin(vec2(4.6,2.8)*age+12.*p.zy)+age*vec2(-.08,.11);
   }else{x.xz+=.11*sin(p.yz*12.+uShot*.8);
     x.y+=.065*uShot;
     if(gl_VertexID>27300){
       // Rising pockets of air in the wake of two earlier breakers.
       float side=step(.5,p.x);
       x=vec3(mix(-1.48,1.32,side)+.45*cos(37.*p.x)*p.y,-5.9+5.2*p.z,
              mix(-5.9,-7.7,side)+.47*sin(39.*p.y));
       x.xz+=.19*sin(vec2(1.9,1.3)*x.y+.9*uShot+p.z);
       x.y+=(.11+.24*size)*age;
     }}
   vec4 view=viewMatrix*vec4(x,1.);
   float dist=length(view.xyz);
   opacity=smoothstep(-.048,.055,uWet)*smoothstep(.045,.23,dist)*(1.-smoothstep(3.,10.,dist));
   opacity*=trail ? .68*smoothstep(-.31,.08,age)*(1.-smoothstep(2.6,5.8,age))*(1.-smoothstep(-.45,.05,x.y)) : (gl_VertexID>27300 ? .57*(1.-smoothstep(-.95,-.21,x.y)) : .27);
   gl_PointSize=pointScale*clamp((trail?1.5+6.*size:1.6+5.2*size)/max(.18,-view.z),1.,41.);
   gl_Position=projectionMatrix*view;
 }`,fragmentShader:`
 varying float opacity,size;
 void main(){
   vec2 q=gl_PointCoord*2.-1.;
   float h=length(q);
   float spec=exp(-24.*dot(q+vec2(.22,.48),q+vec2(.22,.48)));
   float rim=smoothstep(.3,.76,h);
   gl_FragColor=vec4(vec3(.46,.84,.94)*(.49+.42*rim+spec),opacity*(.26+.56*rim+spec)*(1.-smoothstep(.72,1.,h)));
 }`}))
bubbles.frustumCulled=false;scene.add(bubbles)
// Lens pass. Integrate highlights along the projected refracted sun axis.
// The foreground plume diffuses contrast for a short time at entry.
const plate=new T.WebGLRenderTarget(innerWidth,innerHeight,{samples:2,
 minFilter:T.LinearMipmapLinearFilter,generateMipmaps:true})
const lensPass=new T.Mesh(quad,new T.ShaderMaterial({
 uniforms:{...optics,screenWidth:{value:1},picture:{value:plate.texture},source:{value:new vec()}},
 vertexShader:vert,fragmentShader:`
 varying vec2 tex;
 uniform vec3 source;
 uniform sampler2D picture; uniform float screenWidth;
 uniform float uWet,uShot;
 float noise(vec2 p){
   vec3 v=fract(p.xyx*vec3(.1031,.11369,.13787));
   v+=dot(v,v.yzx+19.19);
   return fract((v.x+v.y)*v.z);
 }
 void main(){
   float submerged=smoothstep(-.04,.22,uWet);
   float entry=smoothstep(3.15,3.36,uShot)*(1.-smoothstep(3.43,4.24,uShot));
   vec2 pos=tex-.5;
   vec2 uv=.5+pos*(1.+submerged*.55*(dot(pos,pos)-.36))+.009*entry*vec2(sin(tex.y*27.+uShot*12.),sin(19.*tex.x-10.*uShot));
   float lod=max(0.,log2(float(textureSize(picture,0).x)/screenWidth));
   vec3 rgb=textureLod(picture,uv,lod+entry*3.7).rgb;
   vec2 delta=source.xy-uv;
   float grain=noise(floor(gl_FragCoord.xy))-.5;
   float light=0.;
   for(int j=0;j<26;j++){
      float f=(float(j)+grain+.5)/26.;
      vec3 c=textureLod(picture,uv+delta*f*.935,1.45).rgb;
      light+=smoothstep(.58,.88,c.g)*(1.-f*.42);
   }
   vec3 halo=textureLod(picture,uv,4.).rgb;
   vec3 glow=max(vec3(0.),halo-.46);
   float veil=clamp((light-1.25)/12.,0.,1.)*submerged*source.z;
   rgb=clamp((rgb-.24)*1.12+.224,0.,1.);
   rgb+=(vec3(.42,.51,.47)*veil+glow*.49)*(1.-.86*rgb);
   rgb*=mix(vec3(1.),vec3(.85,1.07,1.035),submerged);
   rgb=mix(rgb,vec3(.4,.59,.62)+halo*.14,.54*entry);
   rgb*=1.-(.32+.70*submerged)*dot(uv-.5,uv-.5);
   gl_FragColor=vec4(rgb+.013*grain,1.);
 }`}))
function expose(){
 const aa=capture && innerWidth>=1280 ? 2 : 1
 const px=r.domElement.width*aa,py=r.domElement.height*aa
 lensPass.material.uniforms.screenWidth.value=r.domElement.width
 if(plate.width!==px||plate.height!==py)plate.setSize(px,py)
 const s=lensPass.material.uniforms.source.value
 s.copy(optics.uBeam.value).negate().add(cam.position).project(cam)
 s.set(.5+.5*s.x,.5+.5*s.y,1.-ease(.52,1.25,Math.abs(.5*s.y)))
 r.setRenderTarget(plate);r.render(scene,cam)
 r.setRenderTarget(null);r.render(lensPass,flat)
}

const slider=document.getElementById('time'), info=document.getElementById('info')
let t=0,running=true,last=performance.now(),duration=12
let lastStep=-10
function draw(sec){
  // Deterministic poses for playback, scrubbing and frame export.
  const plunge=ease(1.05,6.15,sec),lift=ease(4.55,10.15,sec)
  const x=.28*Math.sin(sec*.51),z=-.52*sec
  cam.position.set(x,1.38-5.26*plunge+.32*ease(9,12,sec),z)
  // Restore foam history on a seek, otherwise advance it with the shot clock.
  const now=64.1+sec*.78
  let delta=(sec-lastStep)*.78
  if(delta<0||delta>.1){
    water.sim.time=now-3.2
    for(let i=0;i<31;i++)water.update(.1,cam.position)
    delta=.1
  }
  water.sim.time=now-delta
  water.update(delta,cam.position)
  lastStep=sec
  const top=surface()
  const before=1.46-.92*ease(.24,2.65,sec)
  const clearance=before-.98*ease(2.94,3.71,sec)-.87*ease(3.47,4.65,sec)
  cam.position.y=T.MathUtils.lerp(top*(.66+.34*ease(1.85,3.,sec))+clearance,cam.position.y,ease(3.75,5.85,sec))
  const depth=top-cam.position.y
  U.uWet.value=depth;U.uShot.value=sec
  cam.near=.036
  cam.fov=49+37*ease(2,8,sec)+25*lift
  cam.rotation.set(-.082+.16*ease(.5,3.65,sec)+1.486*lift+.115*ease(3.6,5.25,sec)*(1.-lift)+.04*Math.sin(sec*1.06),
    -.13-.31*ease(2.,10.,sec),.044*Math.sin(sec*1.5)-.095*Math.sin(lift*3.14),'YXZ')
  cam.updateProjectionMatrix()
  bg.position.copy(cam.position)
  r.setRenderTarget(focus);r.render(gather,flat);r.setRenderTarget(null)
  expose()
  info.textContent=Math.abs(depth).toFixed(1)+' m '+(depth>0?'below':'above')
  slider.value=sec
  return depth
}
function pause(stop){
  running=!stop
  play.textContent=running?'Pause':t>=duration?'Replay':'Play'
}
play.onclick=()=>{if(t>=duration)t=0;pause(running)}
slider.oninput=()=>{t=+slider.value;pause(true);draw(t)}
addEventListener('resize',()=>{if(!running)draw(t)})
ride.onclick=()=>{t=0;pause(false)}
function animate(ms){
  if(running){
    t=Math.min(duration,t+Math.min(.08,(ms-last)*.001))
    draw(t)
    if(t>=duration)pause(true)
  }
  last=ms
  requestAnimationFrame(animate)
}
if(capture){
  r.setPixelRatio(1);r.setSize(innerWidth,innerHeight)
  window.diveFrame=sec=>{const depth=draw(sec);return [r.domElement.toDataURL('image/jpeg',.973),depth]}
}else requestAnimationFrame(animate)
}
