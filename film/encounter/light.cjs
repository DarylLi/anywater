// An isolated Three.js lighting study. Leave the shared dive and Blender inputs alone.
const fs=require('node:fs'),path=require('node:path')
const read=f=>fs.readFileSync(path.join(__dirname,f),'utf8').replace(/^\uFEFF/,'')
module.exports=function lightStudy(source){
 function swap(start,end,body){
  const i=source.indexOf(start),j=source.indexOf(end,i+start.length)
  if(i<0||j<0)throw Error('Missing dive hook '+start)
  source=source.slice(0,i)+body+'\n'+source.slice(j)
 }
 swap('vec3 waterPath(vec3 radiance','`\n// Keep capillary',read('shafts.glsl'))
 swap('    vec3 reflected=mix(vec3(.0007','    gl_FragColor=vec4(waterPath(underside',read('ceiling.glsl'))
 swap('   vec2 hit=wp.xz','   if(part==2)',read('irradiance.glsl'))
 swap('function follow(t){','window.ridePose=',read('flyby.js')+'\n'+read('whitewater.js')+'\n'+read('shallows.js'))
 return source
 .replace('mat.fragmentShader=volume+mat.fragmentShader', "mat.fragmentShader='uniform vec3 uBreak[5];\\n'+volume+mat.fragmentShader")
 .replace('if(!gl_FrontFacing){','if(!gl_FrontFacing || uWet>.04){')
 .replace('s1.xy+.86*s2.xy+.44*s3.xy+.093*fine','s1.xy+.92*s2.xy+.63*s3.xy+.19*fine')
 .replace('uniform int part;', 'uniform int part;uniform sampler2D uIrradiance;')
 .replace('vec3 ray=-V;', 'if(dist>30.) discard; vec3 ray=-V;')
 .replace('const grid=new T.PlaneGeometry(40,40,320,320)','const grid=new T.PlaneGeometry(40,40,438,438)')
 .replace('r.setRenderTarget(plate);r.render(view,lens)', 'closePass(U.uShot.value);r.setRenderTarget(plate);r.render(view,lens)')
 .replace('function swim(t){','function swim(t,whale,spine){')
 .replace('follow(sec);r.setRenderTarget(focus)','follow(sec);renderIrradiance();r.setRenderTarget(focus)')
 .replace('path-back*.67*(1.-blaze)','path-back*.71*(1.-blaze)')
 .replace('smoothstep(9.,22.,dist)','smoothstep(8.,17.,dist)')

 .replace('const coatFS=volume+',read('photons.js')+'\nconst coatFS=volume+')
}
