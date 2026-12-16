// A second, smaller animal rolls down behind the first breaker.
const partner=new T.Group(),secondSpine=spine.map(p=>p.clone())
for(const mesh of whale.children){
 const m=mesh.material
 const copy=new T.Mesh(mesh.geometry,new T.ShaderMaterial({
  uniforms:{...m.uniforms,spine:{value:secondSpine}},side:T.DoubleSide,
  vertexShader:m.vertexShader,fragmentShader:m.fragmentShader}))
 copy.frustumCulled=false
 partner.add(copy)
}
partner.scale.setScalar(.83)
scene.add(partner)
function follow(t){
 U.jetScale.value=r.domElement.height*U.pointScale.value/1080
 const pan=ease(4.6,8.7,t),rise=ease(10.3,16.6,t)
 const y=cam.position.y
 cam.position.y=T.MathUtils.lerp(y,-1.87-.33*pan+.24*rise+.075*Math.sin(1.78*t),ease(3.66,5.68,t))
 U.uWet.value+=y-cam.position.y
 cam.position.x+=.52*rise
 cam.position.z+=.38*Math.max(0,t-7.5)
 cam.fov=54+6*ease(3.5,5,t)-10*pan+6*rise
 const pitch=.057+.174*ease(3.4,5.05,t)-.224*pan+.226*rise+.009*Math.sin(1.6*t)
 const yaw=.153-.53*ease(4.6,8.2,t)+1.07*ease(8.2,16.25,t)
 cam.rotation.set(pitch,-yaw,-.038*Math.cos((t-3.35)*1.19),'YXZ')
 cam.updateProjectionMatrix()
 bg.position.copy(cam.position)
 swim(t,whale,spine)
 whale.position.y=-3.59+.94*ease(6.75,11.4,t)-.71*ease(12.,16.,t)+.075*Math.sin(t*1.74)
 whale.rotation.z=.135-.23*ease(10.4,15.,t)+.039*Math.cos(1.74*t)
 swim(t+.97,partner,secondSpine)
 const dt=t-6.6
 partner.position.set(-1.52-1.13*dt,-2.29-1.46*ease(5.,9.,t)+.14*Math.cos(t*1.74),-17.7-.48*dt)
 partner.rotation.set(.24,2.84,-.21+.26*ease(6.7,10.,t),'YZX')
}
