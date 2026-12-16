// Integrate in metres along the *visible* part of each camera ray. The surface
// grid's focused light casts elongated shadows through the suspended water.
vec3 waterPath(vec3 radiance,vec3 ray,float dist){
 float path=min(dist,29.);
 vec3 trans=exp(-path*vec3(.298,.109,.082));
 float facing=max(0.,dot(ray,normalize(vec3(-.56,.34,-.87))));
 float forward=pow(facing,5.);
 vec3 rand3=fract(gl_FragCoord.xyx*vec3(.1031,.11369,.13787));
 rand3+=dot(rand3,rand3.yzx+19.19);
 float offset=.5+.8*(fract((rand3.x+rand3.y)*rand3.z)-.5);
 float sum=0.,lit=0.;
 for(int i=0;i<32;i++){
  float travel=(float(i)+offset)*path/32.;
  vec3 p=cameraPosition+travel*ray;
  vec2 xz=p.xz+uBeam.xz*((-2.8-p.y)/uBeam.y);
  vec2 uv=xz/32.+.5;
  float flux=textureLod(uLight,uv,1.07+.046*travel).r;
  float edge=max(abs(uv.x-.5),abs(uv.y-.5));
  float visibility=mix(clamp(flux,.01,5.),.63,smoothstep(.38,.5,edge));
  float scatter=exp(-.118*travel+.89*min(p.y,0.));
  sum+=scatter;
  // A wave shadow stays aligned down the sun path. The broad pattern
  // is sampled more softly in the distance than the fine refraction.
  vec2 lane=vec2(xz.x+.12*xz.y,xz.y*.19);
  vec2 gate=(lane+vec2(0.,-6.))/32.+.5;
  float windowLight=textureLod(uLight,gate,.88+.042*travel).r;
  float streak=mix(.24,1.43,smoothstep(.18,1.42,windowLight));
  lit+=visibility*scatter*streak;
 }
 float angle=smoothstep(-.51,.31,ray.y);
 vec3 deep=mix(vec3(.0004,.004,.011),vec3(.005,.036,.077),angle);
 vec3 haze=vec3(.51,.73,.84)*(.015+.174*forward)*(.08*sum+lit)*path/32.;
 return radiance*trans*(1.-smoothstep(14.,29.,dist))+deep*(1.-trans)+haze;
}
