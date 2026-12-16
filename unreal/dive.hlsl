// X forward, Y right, Z up. Atlas rows increase toward the back of the shot.
float2 p=float2(WP.y,-WP.x)*.01;
float idx=clamp(floor(FrameIndex+.5),0.,287.);
float2 tile=float2(fmod(idx,16.),floor(idx/16.))*260.+2.;
float2 dim=float2(4160,4680);
float2 a=(tile+256.*frac(p/600.))/dim;
float2 b=(tile+256.*frac(p/85.))/dim;
float2 c=(tile+256.*frac(p/12.))/dim;
float4 d0=Texture2DSampleLevel(LargeMap,LargeMapSampler,a,0);
float4 d1=Texture2DSampleLevel(MidMap,MidMapSampler,b,0);
float4 d2=Texture2DSampleLevel(SmallMap,SmallMapSampler,c,0);
float3 disp=(d0.rgb-.5)*6.+(d1.rgb-.5)*3.+(d2.rgb-.5)*.5;
float3 delta=float3(-disp.z,disp.x,disp.y);
#ifdef VERTEX_PASS
return delta*100.;
#else
$DETAIL
float2 grad=(Texture2DSampleLevel(SlopeA,SlopeASampler,a,0).xy-.5)*2.5;
grad+=(Texture2DSampleLevel(SlopeA,SlopeASampler,b,0).zw-.5)*2.5;
grad+=(Texture2DSampleLevel(SlopeB,SlopeBSampler,c,0).xy-.5)*2.2;
float2 e=(tile+256.*frac(p/2.1))/dim;
grad+=(Texture2DSampleLevel(SlopeB,SlopeBSampler,e,0).zw-.5)*1.35;
float3 atPoint=WP*.01+delta;
float3 dir=atPoint-Cam*.01;
float dst=length(dir);
float3 ray=dir/max(.001,dst);
float t=idx/24.;
float2 chop=aw.ripple(p*1.33+t*float2(.15,.08))+.56*aw.ripple(p*4.5-.3*t);
grad+=chop*(Wet>0?.062:.16)*(1.-smoothstep(6.,32.,dst));
float3 n=normalize(float3(grad.y,-grad.x,1.));
float3 sun=normalize(float3(1,.27,.62));
float3 reflected=reflect(ray,n);
float ci=saturate(dot(n,ray));
float k=1.-1.333*1.333*(1.-ci*ci);
float ct=sqrt(max(.00001,k));
float3 bent=normalize(1.333*(ray-ci*n)+ct*n);
float3 outside=Wet>0?bent:reflected;
float2 uv=float2(.5+atan2(outside.y,outside.x)/6.283185,.5+asin(saturate(outside.z))/3.14159);
float3 env=20.*pow(abs(Texture2DSampleLevel(Pano,PanoSampler,uv,0).rgb),4.);
float angle=max(0.,1.-dot(outside,sun));
float foam=smoothstep(.03,.77,saturate((2.33-2.*(d0.a+d1.a+d2.a))*2.05)+.28*(aw.lace(p)-.5));
if(Wet<=0){
 float f=.02+.98*pow(1.-saturate(dot(-ray,n)),5.);
 float3 h=normalize(sun-ray);
 float glint=exp(-max(0.,1.-dot(n,h))*155.);
 float cold=exp(-max(0.,1.-dot(outside,normalize(float3(1,-.26,.24))))*73.);
 float3 sea=float3(.002,.026,.043)*(.8+.38*disp.y);
 float3 col=lerp(sea,env*float3(.79,.93,1.05)+cold*float3(.22,1.05,1.55),f);
 col+=glint*float3(.86,.57,.32);
 col=lerp(col,float3(.42,.51,.58),foam);
 return lerp(col,float3(.12,.205,.29),saturate(1.-exp(-dst*.005)));
}
float rs=(1.333*ci-ct)/(1.333*ci+ct);
float rp=(ci-1.333*ct)/(ci+1.333*ct);
float transmission=smoothstep(-.048,.048,k)*(1.-.5*(rs*rs+rp*rp));
float3 sky=env*float3(5.6,6.4,5.15)+float3(2.76,1.29,1.06)*(10.*exp(-angle*515.)+1.35*exp(-angle*75.));
float3 mirror=lerp(float3(.0007,.008,.024),float3(.002,.027,.044),smoothstep(-1.,.24,reflected.z));
float3 col=lerp(mirror,sky,transmission);
col=lerp(col,float3(.15,.4,.47),foam);
float path=min(dst,29.);
float3 trans=exp(-path*float3(.365,.112,.074));
float3 deep=lerp(float3(.00055,.012,.026),float3(.002,.062,.101),smoothstep(-.64,.94,ray.z));
float3 beam=refract(-sun,float3(0,0,1),1./1.333);
float scatter=0.;
[unroll] for(int j=0;j<12;j++){
 float s=path*(j+.5)/12.;
 float3 q=Cam*.01+s*ray;
 float2 xz=q.xy+beam.xy*((-2.8-q.z)/beam.z);
 float2 luv=(tile+256.*saturate(.5+float2(xz.y,-xz.x)/32.))/dim;
 scatter+=4.*Texture2DSampleLevel(Flux,FluxSampler,luv,0).r*exp(-.125*s+.095*min(0.,q.z));
}
float3 haze=float3(.12,.22,.26)*(.045+2.4*pow(saturate(dot(ray,-beam)),18.))*scatter*path/96.;
return (col*trans*(1.-smoothstep(12.,29.,dst))+deep*(1.-trans)+haze)*float3(.85,1.07,1.035);
#endif
