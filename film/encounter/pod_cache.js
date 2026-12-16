// Shared simulation caches. No animal or ocean geometry is rendered into either pass.
const field=new T.WebGLRenderTarget(512,512,{depthBuffer:false})
const packField=new T.Mesh(quad,new T.ShaderMaterial({
 uniforms:{density:{value:atlas.texture}},vertexShader:vert,fragmentShader:`
 varying vec2 tex;uniform sampler2D density;
 float plane(float j){
  vec2 tile=vec2(mod(j,3.),floor(j/3.));
  return textureLod(density,(tile+tex)/vec2(3.,2.),1.).r;
 }
 void main(){
  gl_FragColor=vec4(vec3(plane(1.),plane(3.),plane(5.))/6.,1.);
 }`}))
const mist=new T.WebGLRenderTarget(960,540)
const rays=new T.Mesh(quad,new T.ShaderMaterial({
 uniforms:{...optics,rayMatrix:{value:new T.Matrix4()}},vertexShader:vert,
 fragmentShader:volume+`
 uniform mat4 rayMatrix; varying vec2 tex;
 void main(){
  vec3 ray=normalize(mat3(rayMatrix)*vec3(2.*tex-1.,-1.));
  vec3 glow=waterPath(vec3(0.),ray,24.);
  gl_FragColor=vec4(sqrt(glow),1.);
 }`,depthWrite:false}))
rays.frustumCulled=false
function pixels(target,flip){
 const {width:w,height:h}=target
 const canvas=document.createElement('canvas')
 canvas.width=w;canvas.height=h
 const ctx=canvas.getContext('2d'),img=ctx.createImageData(w,h)
 r.readRenderTargetPixels(target,0,0,w,h,new Uint8Array(img.data.buffer))
 if(flip){
  const rows=img.data.slice()
  for(let i=0;i<h;i++)img.data.set(rows.subarray(i*w*4,(i+1)*w*4),(h-1-i)*w*4)
 }
 ctx.putImageData(img,0,0)
 return canvas.toDataURL(flip?'image/jpeg':'image/png',.96).split(',')[1]
}
window.cachePod=t=>{
 foreground(t)
 const pod=[whale,partner,closeAnimal].map((o,j)=>{
  o.updateMatrix()
  return {matrix:o.matrix.toArray(),bones:[spine,secondSpine,closeSpine][j].map(b=>b.toArray()),time:j===2?t*1.21+.54:t}
 })
 r.setRenderTarget(field);r.render(packField,flat)
 const h=Math.tan(cam.fov*Math.PI/360)/1.1444
 rays.material.uniforms.rayMatrix.value.copy(cam.matrixWorld).scale(new T.Vector3(h*cam.aspect,h,1))
 r.setRenderTarget(mist);r.render(rays,cam)
 const scale=U.jetScale.value
 U.jetScale.value*=540/r.domElement.height
 r.autoClear=false;r.render(foamCloud,cam);r.autoClear=true
 U.jetScale.value=scale
 r.setRenderTarget(null)
 return [pod,pixels(field,false),pixels(mist,true)]
}
