// All optics use ocean coordinates in metres, +Y up, -Z forward.
float frame=clamp(floor(Shot+.5),0.,302.);
float2 tile=float2(fmod(frame,16.),floor(frame/16.))*260.+2.;
float2 dim=float2(4160.,4940.);
float2 p=float2(WP.y,-WP.x)*.01;
float2 a=(tile+256.*frac(p/600.))/dim;
float2 b=(tile+256.*frac(p/85.))/dim;
float2 c=(tile+256.*frac(p/12.))/dim;
float4 d0=Texture2DSampleLevel(LongSea,LongSeaSampler,a,0);
float4 d1=Texture2DSampleLevel(Swell,SwellSampler,b,0);
float4 d2=Texture2DSampleLevel(Chop,ChopSampler,c,0);
float3 disp=(d0.rgb-.5)*6.+(d1.rgb-.5)*3.+(d2.rgb-.5)*.5;
#if VERTEX
return float3(-disp.z,disp.x,disp.y)*100.;
#else
struct Noise {
 float hash(float2 pointUV){
  float3 h=frac(pointUV.xyx*.1031);
  h+=dot(h,h.yzx+33.33);
  return frac((h.x+h.y)*h.z);
 }
 float sample2(float2 q){
  float2 i=floor(q),u=frac(q);
  u=u*u*(3.-2.*u);
  return lerp(lerp(hash(i),hash(i+float2(1,0)),u.x),lerp(hash(i+float2(0,1)),hash(i+1.),u.x),u.y);
 }
};
Noise aw;
float3 origin=float3(Cam.y,Cam.z,-Cam.x)*.01;
float3 delta=float3(p.x,WP.z*.01,p.y)-origin;
#if !DOME
delta+=disp;
#endif
float dist=length(delta);
float3 ray=delta/max(dist,.0001);
float3 underside=0.;
#if !DOME
float sec=(frame+81.)/24.;
float time=64.1+.78*sec;
float2 e=(tile+256.*frac(p/2.1))/dim;
float2 s0=Texture2DSampleLevel(First,FirstSampler,a,0).rg-.5;
float2 s1=Texture2DSampleLevel(First,FirstSampler,b,0).ba-.5;
float2 s2=Texture2DSampleLevel(Last,LastSampler,c,0).rg-.5;
float2 s3=Texture2DSampleLevel(Last,LastSampler,e,0).ba-.5;
float2 cap=p*float2(7.5,11.4)-float2(.84,1.45)*time;
float q=aw.sample2(cap*.57);
float2 fine=float2(aw.sample2(cap+3.*q),aw.sample2(cap.yx*1.57+2.3*q))-.5;
fine+=.57*(float2(aw.sample2(cap*4.+fine),aw.sample2(2.8*cap.yx+q))-.5);
float slick=smoothstep(.3,.7,aw.sample2(p*.006+time*.01));
float2 grad=2.5*(s0+s1+.92*lerp(.75,1.,slick)*s2)+.126*lerp(.4,1.,slick)*s3+.19*fine;
float3 n=normalize(float3(-grad.x,1.,-grad.y));
float ci=saturate(dot(ray,n)),eta=1.333;
float k=1.-eta*eta*(1.-ci*ci),ct=sqrt(max(.00001,k));
float rs=(eta*ci-ct)/(eta*ci+ct);
float rp=(ci-eta*ct)/(ci+eta*ct);
float blur=clamp(.6*fwidth(k),.006,.19);
float passLight=smoothstep(-blur,blur,k)*(1.-.5*(rs*rs+rp*rp));
float3 outside=normalize(eta*(ray-ci*n)+ct*n);
float2 uv=float2(.5+atan2(outside.x,-outside.z)/6.283185,.5+asin(saturate(outside.y))/3.14159);
float3 env=20.*pow(abs(Texture2DSampleLevel(Pano,PanoSampler,uv,0).rgb),4.);
float angle=max(0.,1.-dot(outside,normalize(float3(-.7,1.12,-.59))));
float3 light=env*float3(5.6,6.4,5.15)+float3(2.76,1.29,1.06)*(10.*exp(-angle*515.)+1.35*exp(-angle*75.));
float3 mirror=reflect(ray,n);
float glancing=pow(1.-ci,3.);
float sunward=pow(saturate(dot(ray,normalize(float3(-.42,.24,-.87)))),6.);
float3 reflected=lerp(float3(.002,.012,.023),float3(.024,.06,.082),smoothstep(-.97,.14,mirror.y));
reflected+=float3(.28,.53,.55)*(glancing+.12)*(.09+.35*sunward);
underside=lerp(reflected,light*float3(1.07,1.,.96),passLight);
float facet=pow(saturate(dot(mirror,normalize(float3(-.39,-.45,-.83)))),22.);
underside+=float3(.28,.4,.42)*facet*(.17+.83*sunward);
float foam=saturate((2.33-2.*(d0.a+d1.a+d2.a))*2.05);
float lace=aw.sample2(p*6.+.18*fine)+.54*aw.sample2(p*21.+.1*time)+.32*aw.sample2(p*64.);
float white=0.;
const float3 impact[5]={float3(1.2,-12.7,3.19),float3(-7.2,-15.3,5.25),float3(3.38,-13.85,7.05),float3(-6.7,-14.1,9.14),float3(7.05,-14.65,11.7)};
[unroll] for(int j=0;j<5;j++){
 float age=sec-impact[j].z;
 float2 offset=(p-impact[j].xy+float2(.14*age,0.))*float2(1.25,.69);
 float head=1.-smoothstep(.15,1.1,length(offset)+.56*(lace-.91));
 white+=head*smoothstep(0.,.52,age)*(1.-smoothstep(1.12,3.75,age));
}
float froth=smoothstep(.26,.82,foam+white+.69*(lace-.91));
underside=lerp(underside,float3(.61,.84,.91)*(.21+.93*lace),froth);
float hi=pow(saturate(dot(mirror,normalize(float3(-.38,-.19,-.91)))),85.);
underside+=float3(.54,.75,.81)*hi*(.44+1.3*sunward);
underside+=float3(.026,.065,.078)*max(0.,lace-.39)*smoothstep(.15,.58,foam);
#endif
float path=min(dist,29.);
float3 trans=exp(-path*float3(.298,.109,.082));
float forward=pow(saturate(dot(ray,normalize(float3(-.56,.34,-.87)))),5.);
float3 beam=refract(-normalize(float3(-.7,1.12,-.59)),float3(0.,1.,0.),1./1.333);
float scatter=0.;
[loop] for(int i=0;i<32;i++){
 float t=path*(i+.5)/32.;
 float3 pointWS=origin+t*ray;
 float2 xz=pointWS.xz+beam.xz*((-2.8-pointWS.y)/beam.y);
 float2 st=xz/32.+.5;
 float3 energy=Texture2DSampleLevel(Flux,FluxSampler,(tile+256.*saturate(st))/dim,0).rgb*5.;
 float lod=.07+.046*t;
 float flux=lerp(lerp(energy.r,energy.g,saturate(lod)),energy.b,saturate(lod-1.));
 float edge=max(abs(st.x-.5),abs(st.y-.5));
 float visibility=lerp(max(.01,flux),.63,smoothstep(.38,.5,edge));
 float2 gate=(float2(xz.x+.12*xz.y,xz.y*.19-6.))/32.+.5;
 energy=Texture2DSampleLevel(Flux,FluxSampler,(tile+256.*frac(gate))/dim,0).rgb*5.;
 float windowLight=lerp(energy.r,energy.g,saturate(-.12+.042*t));
 float streak=lerp(.24,1.43,smoothstep(.18,1.42,windowLight));
 scatter+=exp(-.118*t+.89*min(pointWS.y,0.))*(.08+visibility*streak);
}
float3 haze=float3(.51,.73,.84)*(.015+.174*forward)*scatter*path/32.;
float3 deep=lerp(float3(.0004,.004,.011),float3(.005,.036,.077),smoothstep(-.51,.31,ray.y));
float3 rgb=underside*trans*(1.-smoothstep(14.,29.,dist))+deep*(1.-trans)+haze;
return pow(max(0.,rgb/(rgb+.63)),1.188);
#endif
