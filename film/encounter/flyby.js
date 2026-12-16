// Foreground unit filmed through a finite aperture. Render the geometry at
// distinct shutter times so the edge of the tail uncovers the focused pod.
const passScene=new T.Scene(),closeAnimal=new T.Group()
const closeSpine=spine.map(p=>p.clone()),aperture={value:new T.Vector2()}
const shutterTime={value:0}
passScene.add(closeAnimal)
for(const mesh of whale.children){
 const m=mesh.material
 const copy=new T.Mesh(mesh.geometry,new T.ShaderMaterial({
  uniforms:{...m.uniforms,spine:{value:closeSpine},pupil:aperture,uShot:shutterTime},
  side:T.DoubleSide,fragmentShader:m.fragmentShader,
  vertexShader:'uniform vec2 pupil;\n'+m.vertexShader.replace(
   'gl_Position=projectionMatrix*viewMatrix*vec4(wp,1.);',`
    vec4 eye=viewMatrix*vec4(wp,1.);
    eye.xy-=pupil*(1.+eye.z/8.5);
    gl_Position=projectionMatrix*eye;`)}))
 copy.frustumCulled=false
 closeAnimal.add(copy)
}
closeAnimal.scale.setScalar(tightPass?1.02:.89)
const sliceImage=new T.WebGLRenderTarget(768,432)
const passImage=new T.WebGLRenderTarget(768,432,{type:T.HalfFloatType,depthBuffer:false,
 generateMipmaps:true,minFilter:T.LinearMipmapLinearFilter})
const accumulate=new T.Mesh(quad,new T.ShaderMaterial({
 uniforms:{layer:{value:sliceImage.texture},weight:{value:1}},
 vertexShader:vert,fragmentShader:`
 varying vec2 tex;uniform sampler2D layer;uniform float weight;
 void main(){gl_FragColor=texture2D(layer,tex)*weight;}`,
 transparent:true,depthWrite:false,depthTest:false,blending:T.CustomBlending,
 blendEquation:T.AddEquation,blendSrc:T.OneFactor,blendDst:T.OneFactor}))
lensPass.material.uniforms.closeLayer={value:passImage.texture}
lensPass.material.uniforms.useClose={value:false}
lensPass.material.fragmentShader='uniform sampler2D closeLayer; uniform bool useClose;\n'+
 lensPass.material.fragmentShader.replace('vec2 delta=source.xy-uv;',`
   if(useClose){
    // The aperture pass is premultiplied. Reduce flare behind solid foreground.
    vec4 front=textureLod(closeLayer,uv,1.53);
    rgb=rgb*(1.-front.a)+front.rgb;
   }
   vec2 delta=source.xy-uv;`)
function foreground(sec){
 const dt=sec-7.54,entry=1.-ease(5.,6.79,sec)
 swim(sec*1.21+.54,closeAnimal,closeSpine)
 if(tightPass){
  closeAnimal.position.set(-.76-4.12*dt+4.65*entry,-3.16-.07*dt+.058*Math.sin(sec*2.9),-5.19+.41*dt-.18*dt*dt)
  closeAnimal.rotation.set(.18-.09*dt,Math.PI+Math.atan2(.41-.36*dt,4.12),-.039-.042*Math.cos(2.1*sec),'YZX')
 }else{
  closeAnimal.position.set(-1.03-3.97*dt+4.65*entry,-2.54-.18*dt+.058*Math.sin(sec*2.9),-6.13+1.11*dt-.36*dt*dt+1.1*entry)
  closeAnimal.rotation.set(.31-.16*dt,Math.PI+Math.atan2(1.11-.72*dt,3.97),-.039-.042*Math.cos(2.1*sec),'YZX')
 }
}
function closePass(t){
 const visible=t>4.98&&t<9.81
 lensPass.material.uniforms.useClose.value=visible
 if(!visible)return
 const auto=r.autoClear,alpha=r.getClearAlpha(),color=r.getClearColor(new T.Color())
 const count=capture?24:8
 accumulate.material.uniforms.weight.value=1/count
 r.setClearColor(0,0)
 r.setRenderTarget(passImage)
 r.clear()
 for(let j=0;j<count;j++){
  // Stratified shutter with a golden-angle pupil and a locked distant focus.
  const f=(j+.5)/count,sec=t+(f-.5)*.023
  const angle=j*2.39996323,radius=.044*Math.sqrt(((j*5)%count+.5)/count)
  aperture.value.set(Math.cos(angle)*radius,Math.sin(angle)*radius)
  shutterTime.value=sec
  foreground(sec)
  r.autoClear=true
  r.setRenderTarget(sliceImage);r.render(passScene,cam)
  r.autoClear=false
  r.setRenderTarget(passImage);r.render(accumulate,flat)
 }
 r.setRenderTarget(null)
 r.setClearColor(color,alpha)
 r.autoClear=auto
}
