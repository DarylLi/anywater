import * as T from './three.js'
import {Ocean,Hull,Break,beam,corner,wall,clamp} from './physics.mjs'
const renderer=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true})
renderer.setSize(960,540,false)
document.body.append(renderer.domElement)
const scene=new T.Scene(),camera=new T.PerspectiveCamera(41,16/9,.08,160)
camera.position.set(-6,4.1,13)
camera.lookAt(2,1.68,1)
scene.background=new T.Color(0xd4dfe1)
scene.fog=new T.FogExp2(0xd4dfe1,.019)
scene.add(new T.HemisphereLight(0xfffaff,0x628699,1.65))
const sun=new T.DirectionalLight(0xffdeb2,2.25)
sun.position.set(6,5,2);scene.add(sun)
const boat=new Hull(-1.25,2,.53),hit=new Break()
const sea=new Ocean(new Uint8Array(await (await fetch('/sea')).arrayBuffer()))
const vessel=new T.Group()
scene.add(vessel)
function mesh(parent,geometry,color){
 const obj=new T.Mesh(geometry,color.isMaterial?color:new T.MeshStandardMaterial({color,side:T.DoubleSide}))
 parent.add(obj);return obj
}
function box(parent,x,y,z,a,b,c,color){
 const obj=mesh(parent,new T.BoxGeometry(a,b,c),color)
 obj.position.set(x,y,z);return obj
}
const iron=0x142431,ivory=0xf3e9ce,paint=0xea4820
function tube(parent,start,end,r,color){
 const a=new T.Vector3(...start),b=new T.Vector3(...end)
 const o=mesh(parent,new T.CylinderGeometry(r,r,a.distanceTo(b),10),color)
 o.position.lerpVectors(a,b,.5);o.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),b.sub(a).normalize())
}
function band(low,high,color){
 const verts=[],idx=[]
 for(let i=0;i<=82;i++){
  const j=i%82,x=(j<=40?j:81-j)*.13-2.6
  for(const h of [low,high]){
   verts.push(x,h+Math.max(x/2.6,0)**3*.32,beam(x)*(j<=40?1:-1)*(.96+Math.min(0,h)*.86+h*.09))
  }
  const k=i*2
  if(i)idx.push(k-2,k-1,k,k,k-1,k+1)
 }
 const geo=new T.BufferGeometry()
 geo.setAttribute('position',new T.Float32BufferAttribute(verts,3))
 geo.setIndex(idx);geo.computeVertexNormals();mesh(vessel,geo,color)
}
band(-.62,.13,iron);band(.13,.62,paint);band(.62,.69,ivory);band(.69,.78,iron)
box(vessel,-.29,.59,0,4.1,.12,1.35,iron)
box(vessel,.05,.95,0,1.94,.68,1.39,ivory)
box(vessel,.05,1.57,0,1.83,.62,1.32,0x183544)
for(const z of [-.69,.69]){
 for(const x of [-.88,-.25,.39,.98])box(vessel,x,1.57,z,.062,.64,.075,ivory)
 for(const x of [-1.85,-1.2,.82]){
  const tire=mesh(vessel,new T.TorusGeometry(.19,.074,10,30),iron)
  tire.position.set(x,.48,z*1.33)
  tube(vessel,[x,.73,z*1.25],[x,.57,z*1.35],.019,ivory)
 }
 for(const x of [1.2,1.8,2.37]){
  const p=[x,1.13+.15*(x-1),z*beam(x)*1.4]
  tube(vessel,[x,.73,p[2]],p,.017,ivory)
  if(x>1.2)tube(vessel,[x-.6,p[1]-.09,z*beam(x-.6)*1.4],p,.018,ivory)
 }
}
box(vessel,.05,1.92,0,2.15,.12,1.64,paint)
box(vessel,.05,1.85,0,2.13,.05,1.63,iron)
tube(vessel,[-.52,1.98,0],[-.52,2.95,0],.04,iron)
tube(vessel,[-.52,2.52,-.42],[-.52,2.52,.42],.035,iron)
tube(vessel,[-.52,2.95,0],[-.52,3.1,0],.088,ivory)
tube(vessel,[.24,1.98,0],[.24,2.17,0],.24,ivory)
box(vessel,-2.59,.45,0,.49,.76,.53,iron)
const noise=`
float hash(vec2 p){vec3 v=fract(p.xyx*.1031);v+=dot(v,v.yzx+33.33);return fract((v.x+v.y)*v.z);}
float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+1.),f.x),f.y);}
float fb(vec2 p){return .52*n(p)+.27*n(p*2.3)+.14*n(p*5.3)+.07*n(p*11.7);}`
const cement=new T.ShaderMaterial({
 vertexShader:`varying vec3 p,N;void main(){p=(modelMatrix*vec4(position,1)).xyz;N=normal;gl_Position=projectionMatrix*viewMatrix*vec4(p,1);}`,
 fragmentShader:noise+`
 varying vec3 p,N;
 void main(){
 vec2 q=vec2(p.x+p.z,p.y+p.z*.18);
 float patina=fb(q*vec2(3.,.28))*.35+fb(q*1.3)*.4+n(q*86.)*.25;
 vec3 col=mix(vec3(.115,.15,.16),vec3(.65,.59,.49),patina)*(.62+.41*N.z+.7*N.y);
 col*=.52+.48*smoothstep(.05,1.9,p.y+.44*patina);
 gl_FragColor=vec4(col,1.);}`})
for(let i=0;i<19;i++)for(let j=0;j<5;j++)
 box(scene,corner+1.24+i*2.5,2.04-j*1.21,wall-2.5,2.483,1.19,5,cement)
for(let i=0;i<10;i++){
 const x=4.42+3.1*i
 box(scene,x,.84,wall+.11,.32,3.67,.3,iron)
 box(scene,x,2.31,wall+.12,.33,.23,.31,0xffac29)
 tube(scene,[x,2.62,wall-.6],[x,3.09,wall-.6],.14,iron)
 tube(scene,[x,3.04,wall-.6],[x,3.14,wall-.6],.22,iron)
}
const grid=new T.PlaneGeometry(1,1,447,447)
grid.attributes.position.array=sea.xyz
const foam=new T.BufferAttribute(new Float32Array(448**2),1)
grid.setAttribute('foam',foam)
const residue=new T.DataTexture(new Uint8Array(256*256),256,256,T.RedFormat)
residue.magFilter=residue.minFilter=T.LinearFilter
const uniforms={residue:{value:residue},time:{value:0},hull:{value:new T.Vector2(boat.x,boat.z)}}
const water=mesh(scene,grid,new T.ShaderMaterial({side:T.DoubleSide,uniforms,
 vertexShader:`varying vec3 p,N;varying float F;attribute float foam;
 void main(){p=position;N=normal;F=foam;gl_Position=projectionMatrix*viewMatrix*vec4(p,1);}`,
 fragmentShader:noise+`
 varying vec3 p,N;varying float F;uniform float time;uniform vec2 hull;uniform sampler2D residue;
 void main(){
 vec2 q=p.xz+vec2(.12,.45)*time;
 vec3 V=normalize(cameraPosition-p);
 vec3 m=normalize(N*sign(N.y)+.19*vec3(fb(q*9.)-.5,0.,fb(q*13.)-.5));
 vec3 R=reflect(-V,m);
 float spec=pow(max(0.,dot(R,normalize(vec3(.86,.32,-.45)))),60.);
 float sky=smoothstep(-.18,.4,R.y);
 vec3 c=mix(vec3(.033,.117,.156),vec3(.08,.39,.405),smoothstep(-.9,1.8,p.y));
 vec2 d=p.xz-hull;
 float dist=length(mat2(.863,.505,-.505,.863)*d/vec2(2.56,.94));
 float pier=length(max(vec2(3.8-p.x,p.z+1.5),0.));
 c=mix(c,vec3(.75,.845,.90),(.13+.82*pow(1.-abs(dot(V,m)),3.))*sky);
 c+=spec*vec3(1.,.89,.67);
 c*=.53+.47*smoothstep(.6,1.52,dist)*smoothstep(0.,1.7,pier);
 float f=fb(q*3.+fb(q*2.)*1.9);
 float wash=texture2D(residue,(p.xz+vec2(0.,3.))/16.+.012*(f-.5)).r;float froth=wash*.87+F*.96+.81*exp(-pier*1.55)+.83*exp(-abs(dist-.97)*6.);
 c=mix(c,vec3(.84,.94,.93)*(.62+.54*f),smoothstep(.65,1.24,froth+f*.94));
 gl_FragColor=vec4(mix(c,vec3(.60,.70,.75),smoothstep(14.,27.,length(cameraPosition-p))),1.);}`}))
water.frustumCulled=false
const sheets=new T.BufferGeometry()
const vertices=new T.BufferAttribute(new Float32Array(138*33*3),3)
sheets.setAttribute('position',vertices)
mesh(scene,sheets,new T.ShaderMaterial({side:T.DoubleSide,transparent:true,depthWrite:false,
 vertexShader:`varying vec3 p;void main(){p=position;gl_Position=projectionMatrix*viewMatrix*vec4(p,1);}`,
 fragmentShader:noise+`varying vec3 p;void main(){
 float a=fb(p.xy*vec2(6.,2.)+p.z);
 gl_FragColor=vec4(mix(vec3(.38,.68,.71),vec3(.96,.99,1.),a),smoothstep(.05,.55,a));}`})).frustumCulled=false
const spray=new T.BufferGeometry(),dots=new T.BufferAttribute(new Float32Array(100000*3),3)
const radii=new T.BufferAttribute(new Float32Array(100000),1)
spray.setAttribute('position',dots);spray.setAttribute('radius',radii)
const cloud=new T.Points(spray,new T.ShaderMaterial({transparent:true,depthWrite:false,
 vertexShader:`attribute float radius;varying float mist;void main(){mist=step(.21,radius);vec4 v=viewMatrix*vec4(position,1);gl_Position=projectionMatrix*v;gl_PointSize=max(1.,radius*1680./-v.z);}`,
 fragmentShader:`varying float mist;void main(){float r=length(gl_PointCoord-.5);gl_FragColor=vec4(.91,.98,1.,mix(.75,.075,mist)*pow(1.-smoothstep(.02,.5,r),1.+mist*2.));}`}))
cloud.frustumCulled=false;scene.add(cloud)
function whitewater(){
 let count=0
  const map=residue.image.data
 map.fill(0)
 for(const p of hit.foam){
  const u=Math.floor(16*p.x),v=Math.floor(16*(p.z+3))
  for(let i=-4;i<=4;i++)for(let j=-4;j<=4;j++){
   const k=u+i+256*(v+j)
   map[k]=Math.min(255,map[k]+Math.max(0,1-(i*i+j*j)/17)*87*(1-p.age/1.75))
  }
 }
 residue.needsUpdate=true
 for(const p of hit.drops){
  dots.setXYZ(count,p.x,p.y,p.z);radii.setX(count++,p.r)
 }
 dots.needsUpdate=radii.needsUpdate=true;spray.setDrawRange(0,count)
 const indices=[]
 hit.rows.forEach((row,i)=>row.forEach((p,j)=>{
  const k=i*138+j
  vertices.setXYZ(k,p.x,p.y,p.z)
  if(i&&j&&p.age<.74&&p.power>.12+i*.028&&Math.abs(row[j-1].y-p.y)<.62&&Math.abs(hit.rows[i-1][j].y-p.y)<.64)
   indices.push(k,k-1,k-138,k-138,k-1,k-139)
 }))
 vertices.needsUpdate=true;sheets.setIndex(indices)
}
let frame=2
const sample=(x,z)=>sea.sample(x,z)
function draw(f){
 while(frame<f){
  sea.update(++frame)
  if(frame===3)for(let i=0;i<56;i++)boat.advance(sample)
  boat.advance(sample);hit.advance(sample)
 }
 uniforms.time.value=f/24
 for(let i=0;i<448**2;i++)foam.array[i]=sea.b[(448**2*f+i)*4+3]/255
 foam.needsUpdate=grid.attributes.position.needsUpdate=true
 grid.computeVertexNormals()
 const [h,p,r]=boat.q
 vessel.position.set(boat.x,h-boat.cx*p,boat.z)
 vessel.rotation.set(r,boat.yaw,p,'YZX')
 whitewater()
 renderer.render(scene,camera)
 if(location.search)return {frame:f+300,h,p,r,drops:hit.drops.length,peak:hit.drops.reduce((a,b)=>Math.max(a,b.y),0),jpg:renderer.domElement.toDataURL('image/jpeg',.94)}
}
window.draw=draw
if(!location.search){
 let paused=false,last=0
 window.onkeydown=e=>{if(e.code==='Space')paused=!paused}
 function loop(t){
  if(paused)last=t
  if(!paused&&t-last>=1000/24){
   if(frame===161){frame=2;Object.assign(hit,new Break());Object.assign(boat,new Hull(boat.x,boat.z,boat.yaw))}
   const steps=Math.min(4,Math.floor((t-last)*24/1000))
   draw(frame===2?18:Math.min(161,frame+steps))
   last=Math.max(t-166,last+steps*1000/24)
  }
  requestAnimationFrame(loop)
 }
 requestAnimationFrame(loop)
}

const backdrop=mesh(scene,new T.SphereGeometry(90,48,32),new T.ShaderMaterial({
 side:T.BackSide,vertexShader:`varying vec3 v;void main(){v=position-cameraPosition;gl_Position=projectionMatrix*viewMatrix*vec4(position,1);}`,
 fragmentShader:noise+`
 varying vec3 v;void main(){
 vec3 d=normalize(v);
 vec2 p=vec2(atan(d.x,-d.z),d.y);
 float cloud=fb(p*vec2(5.,18.)+fb(p*6.)*.7);
 vec3 sky=mix(vec3(.43,.56,.65),vec3(.98,.90,.77),smoothstep(.22,.84,cloud-.3*p.x));
 float h=.12*fb(vec2(p.x*7.,.4))+.028*fb(vec2(p.x*52.,2.))-.04+.1*p.x;
 sky=mix(sky,vec3(.34,.45,.53),smoothstep(h-.008,h,h*2.-d.y)*.81);
 sky=mix(sky,vec3(.60,.70,.75),1.-smoothstep(-.15,.06,d.y));
 gl_FragColor=vec4(sky,1.);}`}))
box(vessel,-.943,1.21,.21,.04,1.19,.64,iron)
box(vessel,-.968,1.21,.21,.03,1.12,.57,0x9eaaab)
box(vessel,-.99,1.49,.21,.025,.46,.43,0x193648)
box(vessel,-1,1.15,.39,.04,.038,.12,iron)
const ring=mesh(vessel,new T.TorusGeometry(.22,.068,10,36),0xff5923)
ring.position.set(-1,.99,-.355);ring.rotation.y=Math.PI/2
for(const z of [-.7,.7]){
 for(const x of [-2.42,-1.66,-1.04])tube(vessel,[x,.72,z],[x,1.05,z],.021,ivory)
 tube(vessel,[-2.42,1.05,z],[-1.04,1.05,z],.021,ivory)
 tube(vessel,[-2.42,.91,z],[-1.04,.91,z],.014,iron)
 box(vessel,-.61,2.02,z,.21,.09,.11,z>0?0xef2923:0x178744)
}
for(let j=0;j<4;j++)box(vessel,-2.848,.57-j*.055,0,.025,.02,.32,0x627077)
for(let i=0;i<6;i++){
 const x=5.4+i*5
 tube(scene,[x,2.62,-3],[x,3.61,-3],.04,0x5f6467)
 if(i<5)for(const y of [3.24,3.61])tube(scene,[x,y,-3],[x+5,y,-3],.026,0x535c63)
}
