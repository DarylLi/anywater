// Breakers inject packets of air. The sub-surface jet keeps travelling
// after the crest has passed. Large bubbles separate and rise first.
const frothGeo=new T.BufferGeometry(),anchor=[],parcel=[],jitter=[]
let salt=52361
const randomJet=()=>((salt=Math.imul(salt,1664525)+1013904223>>>0)/4294967296)
const normalJet=()=>randomJet()+randomJet()+randomJet()+randomJet()-2
U.uBreak={value:[]}
function breaker(x,z,impact,length,drift,count){
 U.uBreak.value.push(new T.Vector3(x,z,impact))
 for(let j=0;j<count;j++){
  const l=normalJet(),side=normalJet(),birth=impact+1.23*randomJet()+l*.34
  const pressure=.61+.69*randomJet(),r=.045+.106*randomJet()
  const depthBias=normalJet()*.18,azimuth=randomJet()*6.283
  for(let k=0;k<188;k++){
   anchor.push(x+.31*side+.18*l,z+.63*l,birth+.21*normalJet(),length*pressure)
   parcel.push(randomJet()**1.72,drift*(1+.19*side),azimuth,depthBias)
   jitter.push(normalJet()*r,normalJet()*r,normalJet()*r,randomJet())
  }
 }
}
breaker(1.2,-12.7,3.19,2.8,-1.22,206)
breaker(-7.2,-15.3,5.25,1.83,.91,74)
breaker(3.38,-13.85,7.05,2.5,-1.52,194)
breaker(-6.7,-14.1,9.14,1.82,.92,91)
breaker(7.05,-14.65,11.7,2.86,-1.06,178)
for(const [name,data] of [['origin',anchor],['parcel',parcel],['jitter',jitter]])
 frothGeo.setAttribute(name,new T.Float32BufferAttribute(data,4))
frothGeo.setDrawRange(0,anchor.length/4)
U.jetScale={value:1}
const foamCloud=new T.Points(frothGeo,new T.ShaderMaterial({
 uniforms:U,transparent:true,depthWrite:false,blending:T.AdditiveBlending,
 vertexShader:`
 uniform float uShot,uWet,jetScale;
 uniform sampler2D uDisp0,uDisp1,uDisp2;
 uniform vec4 uLength;
 attribute vec4 origin,parcel,jitter;
 varying float alpha,bead;
 void main(){
  float t=uShot-origin.z;
  if(t<0.||t>6.3||uWet<.02){gl_Position=vec4(2.,2.,2.,1.);gl_PointSize=1.;return;}
  float f=parcel.x,phase=parcel.z;
  float plunge=(1.-exp(-1.63*t))*origin.w;
  float size=jitter.w*jitter.w;
  float lift=(.054+.147*size)*t*t/(t+.71);
  float depth=(.06+f*plunge+parcel.w)-lift;
  float travel=parcel.y*f*plunge;
  vec2 xz=origin.xy+vec2(travel-.16*t,.24*travel);
  xz+=.24*vec2(cos(phase+.9*t+f*6.4),sin(phase+f*4.));
  vec2 q=origin.xy;
  vec3 surf=textureLod(uDisp0,q/uLength.x,0.).xyz+textureLod(uDisp1,q/uLength.y,0.).xyz+textureLod(uDisp2,q/uLength.z,1.).xyz;
  vec3 p=vec3(xz.x,surf.y*exp(-1.04*max(0.,depth))-depth,xz.y);
  p.xz+=surf.xz*exp(-1.3*max(0.,depth));
  p+=jitter.xyz*(.56+f+.144*t);
  p+=.148*sin(p.yzx*5.8+vec3(.7,.1,.88)*t)+.043*sin(12.6*p.zxy-.83*t);
  float visible=smoothstep(-.16,.075,surf.y-p.y)*smoothstep(0.,.32,t)*(1.-smoothstep(2.1,5.47,t));
  vec4 view=viewMatrix*vec4(p,1.);
  float dist=max(1.,-view.z);
  bead=step(.84,size);
  gl_PointSize=clamp(jetScale*mix(53.+36.*size,6.+14.*size,bead)/dist,1.,44.);
  alpha=visible*mix(.027,.34,bead)*(.46+.54*size)*(.49+.51*exp(-max(0.,depth)))*min(1.,9./dist);
  gl_Position=projectionMatrix*view;
 }`,
 fragmentShader:`
 varying float alpha,bead;
 void main(){
  vec2 q=2.*gl_PointCoord-1.;
  float r2=dot(q,q);
  float light=mix(exp(-4.1*r2),(.38+.9*r2)*(1.-smoothstep(.38,1.,r2)),bead);
  gl_FragColor=vec4(vec3(.84,.92,.94),alpha*light);
 }`}))
foamCloud.frustumCulled=false
scene.add(foamCloud)
