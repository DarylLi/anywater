// A ray bundle for each of six depths, packed in light space. The texture
// contains the Jacobian of the refracted wave mesh, never painted lines.
const downSun=new T.Vector3(-.7,1.12,-.59).normalize()
U.uSunDir.value.copy(downSun)
optics.uBeam.value.copy(downSun).multiplyScalar(-1/1.333)
optics.uBeam.value.y=-Math.sqrt(1-optics.uBeam.value.x**2-optics.uBeam.value.z**2)
const atlas=new T.WebGLRenderTarget(3072,2048,{depthBuffer:false,type:T.HalfFloatType,
 minFilter:T.LinearMipmapLinearFilter,generateMipmaps:true})
optics.uIrradiance={value:atlas.texture}
const patchGrid=new T.InstancedBufferGeometry().copy(new T.PlaneGeometry(18,18,602,602))
patchGrid.instanceCount=6
const photons=new T.Mesh(patchGrid,new T.ShaderMaterial({uniforms:U,
 side:T.DoubleSide,transparent:true,depthWrite:false,depthTest:false,blending:T.AdditiveBlending,
 vertexShader:`
 uniform sampler2D uDisp0,uDisp1,uDisp2,uSlope0,uSlope1,uSlope2;
 uniform vec4 uLength;
 uniform vec3 uSunDir,uBeam;
 uniform float uShot;
 varying vec2 uvRest,tileUV;
 varying float strength;
 // Resolve the short cross-waves below the FFT mesh scale with a small
 // dispersive spectrum. Directions, wavelengths and phases are independent.
 vec2 wave(vec2 p,vec2 d,float k,float a,float phase){
  return a*d*cos(dot(p,d)*k-.49*sqrt(9.81*k)*uShot+phase);
 }
 void main(){
  float i=float(gl_InstanceID),y=-.62-.69*i;
  vec2 tile=vec2(mod(i,3.),floor(i/3.));
  vec2 q=position.xy+vec2(-1.,-11.4);
  vec4 d=textureLod(uDisp0,q/uLength.x,0.)+textureLod(uDisp1,q/uLength.y,0.)+textureLod(uDisp2,q/uLength.z,1.);
  vec2 s=textureLod(uSlope0,q/uLength.x,0.).xy+.66*textureLod(uSlope1,q/uLength.y,1.3).xy+.18*textureLod(uSlope2,q/uLength.z,2.7).xy;
  vec2 p=q*1.78+.48*d.xz;
  p+=.088*vec2(sin(p.y*3.7+uShot),sin(p.x*3.15-uShot));
  s+=wave(p,vec2(.97,.24),9.71,.068,.1)+wave(p,vec2(-.54,.84),8.56,.074,3.4)
    +wave(p,vec2(.72,-.69),6.6,.061,4.)+wave(p,vec2(.36,.93),12.3,.044,2.)
    +wave(p,vec2(-.85,-.527),5.4,.058,2.4)+wave(p,vec2(.13,-.99),4.6,.059,1.);
  vec3 n=normalize(vec3(-s.x,1.,-s.y));
  vec3 dir=refract(-uSunDir,n,1./1.333);
  vec2 xz=q+d.xz+dir.xz*((y-d.y)/min(-.27,dir.y));
  vec2 centre=xz-uBeam.xz*y/uBeam.y;
  tileUV=(centre-vec2(-1.,-11.4))/14.+.5;
  uvRest=q;
  strength=smoothstep(.12,.72,dot(n,uSunDir))*(.32+.68*smoothstep(2.08,2.76,d.w));
  gl_Position=vec4(2.*(tile+tileUV)/vec2(3.,2.)-1.,0.,1.);
 }`,
 fragmentShader:`
 varying vec2 uvRest,tileUV;
 varying float strength;
 void main(){
  vec2 a=dFdx(uvRest),b=dFdy(uvRest);
  float gain=abs(a.x*b.y-a.y*b.x)*5350.;
  if(any(greaterThan(abs(tileUV-.5),vec2(.499))))discard;
  gl_FragColor=vec4(vec3(strength*min(gain,12.)),1.);
 }`}))
photons.frustumCulled=false
function renderIrradiance(){
 r.setRenderTarget(atlas)
 r.render(photons,flat)
}
