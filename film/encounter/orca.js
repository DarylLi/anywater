// Innerscene 7.16 m orca. The six parts share a single curved centreline.
const raw=Uint8Array.fromBase64?Uint8Array.fromBase64(asset):Uint8Array.from(atob(asset),c=>c.charCodeAt(0))
const header=new DataView(raw.buffer).getUint32(12,true)
const doc=JSON.parse(new TextDecoder().decode(raw.subarray(20,20+header)))
function section(i){
 const b=doc.bufferViews[i],off=28+header+(b.byteOffset||0)
 return raw.subarray(off,off+b.byteLength)
}
function attribute(i){
 const a=doc.accessors[i],data=section(a.bufferView)
 const type={5123:Uint16Array,5126:Float32Array}[a.componentType]
 const stride={VEC2:2,VEC3:3,SCALAR:1}[a.type]
 return new T.BufferAttribute(new type(data.buffer,data.byteOffset+(a.byteOffset||0),stride*a.count),stride)
}
const spine=Array.from({length:65},()=>new T.Vector4())
const whale=new T.Group()
scene.add(whale)
const finVS=`
 uniform vec4 spine[65];
 uniform float uShot;
 varying vec2 tc;
 varying vec3 wp,norm,localP;
 void main(){
   tc=uv;localP=position;
   float u=clamp((position.x+3.64249)/7.16146,0.,1.);
   int k=min(int(u*64.),63);
   vec4 bone=mix(spine[k],spine[k+1],u*64.-float(k));
   float stroke=uShot*1.74;
   float blade=smoothstep(.72,1.26,abs(position.z))*smoothstep(.55,.72,u);
   float swing=blade*(-.18+.21*sin(.62*stroke+.32*sign(position.z)));
   float flex=(1.-smoothstep(.035,.119,u))*abs(position.z)*.129*sin(stroke-4.7);
   float r=bone.z,lat=position.z;
   float taper=1.-.35*exp(-pow(abs((position.x+2.51)*1.54),2.));
   float h=position.y*taper+swing*.59+flex;
   lat*=mix(taper,1.16,1.-smoothstep(-3.18,-2.92,position.x));
   vec3 p=vec3(bone.x-h*sin(r),bone.y+h*cos(r),lat+bone.w);
   p.x-=.31*(1.-smoothstep(-3.3,-1.35,position.x));
   float dorsal=smoothstep(.73,1.97,position.y);
   p.x-=.12*dorsal*dorsal;
   p.z+=.127*dorsal*dorsal;
   vec3 n=vec3(normal.x*cos(r)-normal.y*sin(r),normal.x*sin(r)+normal.y*cos(r),normal.z);
   n.z-=sign(position.z)*swing*n.y;
   wp=(modelMatrix*vec4(p,1.)).xyz;
   norm=normalize(mat3(modelMatrix)*n);
   gl_Position=projectionMatrix*viewMatrix*vec4(wp,1.);
 }`
const coatFS=volume+`
 uniform sampler2D coat;
 uniform float gloss;
 varying vec2 tc;
 varying vec3 wp,norm,localP;
 void main(){
   vec3 n=normalize(norm),v=normalize(cameraPosition-wp),sun=-uBeam;
   if(!gl_FrontFacing)n=-n;
   float dist=length(cameraPosition-wp);
   vec3 albedo=texture2D(coat,tc).rgb;
   // Taper the cheek and flank markings along the animal's own skin.
   float x=localP.x,h=localP.y;
   if(x<.10 && x>-2.45 && h<.35){
    float b=smoothstep(-2.08,-1.62,x)*(1.-smoothstep(-1.59,-.39,x));
    float edge=-.41-.153*(x+1.68)+.528*b-.16*exp(-pow(abs((x+1.77)*5.),2.));
    float field=1.-smoothstep(edge-.017,edge+.017,h);
    albedo=mix(albedo,mix(vec3(.076,.081,.088),vec3(.89,.92,.95),field),
      smoothstep(-2.41,-2.08,x)*(1.-smoothstep(-.28,.095,x))*(1.-smoothstep(.23,.35,h)));
   }
   float saddle=exp(-pow(abs((x+.61+.52*(.65-h))/.35),2.)-pow(abs((h-.56)/.158),2.));
   albedo+=vec3(.33,.34,.36)*saddle;
   if(x>1.63 && h>.035){
    float u=(x-2.28)/.465;
    float v2=(h-.267+.081*u+.052*u*u)/.158;
    float mark=1.-smoothstep(.94,1.08,u*u+v2*v2*(1.+.49*u));
    albedo=mix(vec3(.072,.079,.087),vec3(.96,.98,1.),mark);
   }
   float blaze=smoothstep(.15,.84,albedo.g);
   vec2 hit=wp.xz+uBeam.xz*((-2.8-wp.y)/uBeam.y);
   vec2 q=hit/32.+.5;
   float flux=clamp(textureLod(uLight,q,1.75).r,0.,3.);
   float soft=clamp(textureLod(uLight,q,3.2).r,0.,2.);
   vec2 p=hit*vec2(4.3,5.6)+vec2(.46,-.25)*uShot;
   p+=.65*sin(p.yx*1.23+uShot*.48)+.21*cos(p.yx*2.5-uShot*.51);
   float fold=sin(p.x+cos(p.y*1.62))+sin(p.y+.87*sin(p.x))+.42*cos(2.6*p.x-1.6*p.y+.5*uShot);
   float net=exp(-abs(fold)*6.5);
   float key=max(0.,dot(n,sun));
   float hemi=.5+.5*n.y;
   float rim=pow(1.-clamp(dot(n,v),0.,1.),3.);
   float wrap=max(0.,(dot(n,sun)+.24)/1.24);
   float shine=pow(max(0.,dot(n,normalize(sun+v))),gloss);
   float caustic=(.57+.31*soft+.22*flux+.59*net);
   vec3 diffuse=pow(albedo,vec3(2.16))*vec3(1.25,1.02,1.)*(.32+.32*hemi+.82*wrap*caustic);
   vec3 sheen=vec3(.41,.78,1.)*(.002+.014*hemi+.109*key*key+.145*shine+.17*rim*hemi+.033*net*hemi*hemi)*caustic;
   vec3 light=diffuse+sheen;
   // Preserve the dark silhouette against the bright surface while allowing
   // blue-green attenuation and in-scattering along the entire camera ray.
   vec3 ray=-v;
   vec3 path=waterPath(light,ray,dist);
   vec3 back=waterPath(vec3(0.),ray,dist);
   path=mix(path-back*.67*(1.-blaze),back,smoothstep(9.,22.,dist));
   gl_FragColor=vec4(max(path,vec3(.0001)),1.);
   `+tone+`
 }`
window.animalReady=Promise.all(doc.nodes.filter(n=>n.mesh!==undefined).map(async node=>{
 const prim=doc.meshes[node.mesh].primitives[0],a=prim.attributes
 const geometry=new T.BufferGeometry()
 for(const [n,idx] of [['position',a.POSITION],['normal',a.NORMAL],['uv',a.TEXCOORD_0]])geometry.setAttribute(n,attribute(idx))
 geometry.setIndex(attribute(prim.indices))
 if(node.translation)geometry.translate(...node.translation)
 const material=doc.materials[prim.material],map=material.pbrMetallicRoughness.baseColorTexture.index
 const image=doc.images[doc.textures[map].source]
 const bitmap=await createImageBitmap(new Blob([section(image.bufferView)],{type:image.mimeType}))
 const coat=new T.Texture(bitmap)
 coat.flipY=false;coat.needsUpdate=true
 const mesh=new T.Mesh(geometry,new T.ShaderMaterial({
  uniforms:{...optics,spine:{value:spine},coat:{value:coat},gloss:{value:prim.material===2?120:31}},
  side:T.DoubleSide,vertexShader:finVS,fragmentShader:coatFS
 }))
 mesh.frustumCulled=false;whale.add(mesh)
}))
function swim(t){
 const phase=t*1.74+.19*Math.sin(t*1.03)
 const amplitude=.87-.35*ease(9.6,11.6,t)+.37*ease(12.1,14.1,t)
 const ds=7.16146/64
 let x=0,y=0
 for(let j=0;j<=64;j++){
  const s=1-j/64
  const pitch=amplitude*(.027*Math.sin(phase-1.45*s)+
    .49*ease(.43,.93,s)**1.45*Math.sin(phase-4.18*s)
    -.63*ease(.879,.969,s)*Math.sin(phase-4.18*s-.64))
  if(j){
   const a=(pitch+spine[j-1].z)/2
   x+=ds*Math.cos(a);y+=ds*Math.sin(a)
  }
  spine[j].set(x,y,pitch,-.13*s*s*Math.sin(.67*t-.8*s))
 }
 const mid=spine[35].clone()
 for(const p of spine){p.x-=mid.x;p.y-=mid.y;p.w-=mid.w}
 const dt=t-10.86,turn=ease(11.6,16.4,t)
 whale.position.set(2.03*dt-1.55*turn,-6.62+3.41*ease(8.25,16.3,t)+.074*Math.sin(phase),-12.12-.174*(dt-.15)**2)
 const yaw=Math.atan2(.348*(dt-.15),2.03-.44*turn)
 const bank=.158*Math.sin(.87*t)-.402*ease(8.2,10.35,t)+.647*ease(10.4,13.2,t)-.60*turn
 whale.rotation.set(bank,yaw,.03+.216*ease(8.,12.6,t)-.095*turn+.028*Math.cos(phase),'YZX')
}
function follow(t){
 const pan=ease(5.05,8.99,t),rise=ease(9.1,16.5,t)
 const drop=1.67*ease(5.8,10.98,t)
 cam.position.y-=drop;U.uWet.value+=drop
 cam.position.x+=.52*rise
 cam.position.z+=.38*Math.max(0,t-7.5)
 cam.fov=54+6*ease(3.5,5,t)-12*pan+5*rise
 const pitch=.057+.39*ease(3.4,5.54,t)-.586*pan+.445*rise+.009*Math.sin(1.6*t)
 const yaw=.153-.53*ease(4.6,8.2,t)+1.07*ease(8.2,16.25,t)
 cam.rotation.set(pitch,-yaw,-.038*Math.cos((t-3.35)*1.19),'YXZ')
 cam.updateProjectionMatrix()
 bg.position.copy(cam.position)
 swim(t)
}
window.ridePose=()=>({eye:cam.position.toArray(),matrix:cam.matrixWorld.toArray(),fov:cam.fov,depth:U.uWet.value})
