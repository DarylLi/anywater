// Metres. Independent phases, deep water dispersion. The same field drives the mist at birth.
float2 p=WP.xy*.01;
float t=T*Rate+PhaseSeconds;
#ifdef SPINDRIFT
float2 root=round(p/2)*2;
float3 rnd=frac(float3(37.137,263.13,97.57)*Seed);
float life=.36+rnd.z*.32;
float age=frac(t/life+Seed)*life;
t-=age;
p=root+(rnd.xy-.5)*2.16;
#endif
float3 disp=0;
float2 slope=0;
float3 J=float3(1,1,0);
float wake=0;
float dst=length(p-Cam.xy*.01);
static const float4 seaW[]={$WAVES};
[unroll] for(int i=0;i<$COUNT;i++){
 float4 w=seaW[i];
 float2 d=w.xy;
 float k=w.z;
 float om=sqrt(9.81*k);
 float sn,cs;
 sincos(dot(d,p)*k-om*t+i*21.759,sn,cs);
 float steep=w.w*(i<8?Swell:Chop)*saturate(250/(k*(dst+1))-.25);
 float q=steep*Pinch;
 disp+=float3(-q*sn*d,steep*cs)/k;
 slope-=steep*sn*d;
 J-=q*cs*float3(d*d,d.x*d.y);
 wake+=q*(cs*cos(om*.65)-sn*sin(om*.65));
}
float detJ=J.x*J.y-J.z*J.z;
// The short range is the same Lagrangian patch as the Cycles surface.
// +X forward and +Y right. Rest coords in metres, DCC horizontal axes exchanged.
float2 xy=p.yx/.068+float2(224.5,70.5);
float edge=min(min(xy.x,448-xy.x),min(xy.y,448-xy.y));
float localMix=smoothstep(4,60,edge)*BakedSea;
float frameId=frac(t/20.)*480;
float f=floor(frameId),fn=fmod(f+1,480),a01=frac(frameId);
float2 res=float2(7168,6720);
float2 tc0=(float2(fmod(f,16),floor(fmod(f,240)/16))*448+clamp(xy,.5,447.5))/res;
float2 tc1=(float2(fmod(fn,16),floor(fmod(fn,240)/16))*448+clamp(xy,.5,447.5))/res;
float4 d0=f<240?Texture2DSampleLevel(Field,FieldSampler,tc0,0):Texture2DSampleLevel(FieldB,FieldBSampler,tc0,0);
float4 d1=fn<240?Texture2DSampleLevel(Field,FieldSampler,tc1,0):Texture2DSampleLevel(FieldB,FieldBSampler,tc1,0);
float4 dd=lerp(d0,d1,a01);
float3 offset=(dd.yxz-.5)*float3(9,9,7);
disp=lerp(disp*1.04,offset,localMix);
#ifdef SPINDRIFT
float power=lerp(smoothstep(.49,.88,1-detJ),smoothstep(.48,.95,dd.a),localMix)*smoothstep(.13,.94,disp.z);
float a=age/life;
float3 center=float3(p,0)+disp;
center.xy+=float2(-.46,-1.04)*(1+2.15*age)*age+age*(rnd.xy-.5)*2;
center.z+=(1.38+1.69*rnd.x)*age-4.905*age*age;
float3 right=normalize(cross(float3(0,0,1),center-Cam*.01));
float size=(.067+.44*a)*(.22+rnd.z)*power;
float3 billboard=(right+float3(0,0,.26-a*.63))*(UV.x-.5)*(1.3+2*a)+float3(0,0,.5-UV.y)*.82;
Mist=float3(power*sin(3.14159*a),rnd.x,a);
return (center+size*billboard)*100-WP;
#else
#ifdef SURFACE
float4 n0=f<240?Texture2DSampleLevel(SlopeMap,SlopeMapSampler,tc0,0):Texture2DSampleLevel(SlopeB,SlopeBSampler,tc0,0);
float4 nb=fn<240?Texture2DSampleLevel(SlopeMap,SlopeMapSampler,tc1,0):Texture2DSampleLevel(SlopeB,SlopeBSampler,tc1,0);
float4 ns=lerp(n0,nb,a01);
float2 drift=float2(-.36,-.93);
float2 crosswind=float2(.93,-.36);
float2 uv=float2(dot(p,drift),dot(p,crosswind));
float2 n1=Texture2DSample(Ripples,RipplesSampler,(p-drift*t*.53)/3.9).rg*2-1;
float2 n2=Texture2DSample(Ripples,RipplesSampler,(p.yx-crosswind*t*.26)/1.51).gr*2-1;
float2 cap1=Texture2DSample(Ripples,RipplesSampler,p/.48+float2(.11,.34)*t+n1*.082).rg*2-1;
float2 cap2=Texture2DSample(Ripples,RipplesSampler,p.yx/.191+float2(.79,-.28)*t).gr*2-1;
float2 g=(n1+.67*n2+.95*cap1+.72*cap2)*Detail*saturate(1-dst/87);
// Short ripples fracture the specular lobes on the wind-facing sides.
float2 phase=float2(dot(p,float2(66,41)),dot(p,float2(117,-42)))+4.8*(n2+cap1)+t*float2(3.9,6.6);
g+=Detail*(.22*sin(phase)+.157*cos(phase.yx*2.31+3*cap2))*saturate(1-dst/31);
float3 outside=normalize(float3(-slope.x*J.y+slope.y*J.z,-slope.y*J.x+slope.x*J.z,max(detJ,.075)));
g+=.062*(cap1+.64*cap2)*(1-localMix);
float3 N=normalize(lerp(outside,ns.yxz*2-1,localMix)+float3(g,0));
float3 worldP=float3(p,0)+disp;
float3 eye=normalize(Cam*.01-worldP);
float3 R=reflect(-eye,N);
float fres=.021+.979*pow(1-saturate(dot(N,eye)),5);
float2 st=p-t*drift*.094+.083*n1;
float foam=Texture2DSample(Lace,LaceSampler,st/3.35).r;
float fine=Texture2DSample(Lace,LaceSampler,st.yx/.91+t*.027).r;
float streak=Texture2DSample(Lace,LaceSampler,(uv-float2(t*.16,0))*float2(.076,.38)+.036*n1).r;
float torn=.57*foam+.33*fine+.1*streak;
float distanceCrest=smoothstep(.1,1.2,disp.z);
float distanceFoam=saturate(1.10*(1-detJ)+.28*wake+.14)*(.44+.76*distanceCrest);
float memory=lerp(distanceFoam,dd.a,localMix);
float caps=smoothstep(.20,.80,1.065*pow(saturate(memory),.84)+FoamBias+(torn-.45)*.76);
float white=saturate(caps*(.62+.86*torn)+.06*streak*foam);
float lit=saturate(.58+dot(N,normalize(float3(.72,-.47,.55)))*.5);
float2 strandP=(p+float2(.12,.18)*t+.25*n1+.045*n2+.018*cap1)*float2(6,11);
float2 cell=floor(strandP);
float2 pt=frac(strandP);
float nearest=4,second=4;
[unroll] for(int x=-1;x<=1;x++) [unroll] for(int y=-1;y<=1;y++){
 float2 cellOffset=float2(x,y);
 float2 id=cell+cellOffset;
 float2 site=frac(sin(float2(dot(id,float2(43.1,74.1)),dot(id,float2(18.7,99.3))))*2019.83);
 float2 delta=cellOffset+.15+.7*site-pt;
 float d2=dot(delta,delta);
 second=min(second,max(nearest,d2));nearest=min(nearest,d2);
}
float filaments=(1-smoothstep(.008,.144,second-nearest))*saturate(1-dst/21);
float net=filaments*smoothstep(.045,.295,memory)*(.19+.58*torn);
white=saturate(white*(.89+.11*filaments)+net*(1-white)+.10*filaments*streak);
float3 water=float3(.0013,.0076,.013)+float3(.0004,.043,.073)*smoothstep(-.31,1.15,disp.z)*(.75+.33*lit);
float3 env=lerp(float3(.006,.017,.029),float3(.118,.226,.341),smoothstep(-.06,.19,R.z));
env*=1-.81*smoothstep(.12,.68,R.z);
float3 goldDir=normalize(float3(38,15,6)-worldP);
float3 blueDir=normalize(float3(27,-5,5)-worldP);
float3 rimDir=normalize(float3(42,0,13)-worldP);
float blue=exp(-max(0.,1-dot(R,blueDir))*98);
float gold=exp(-max(0.,1-dot(R,goldDir))*101);
float rim=exp(-max(0.,1-dot(R,rimDir))*42);
env+=Cyan*float3(.48,1.68,2.56)*blue+Amber*float3(1.14,.357,.097)*gold+float3(.33,.58,.84)*rim;
float sol=max(0.,1-dot(R,normalize(float3(1,.46,.043))));
env+=float3(1.18,.45,.155)*(.2+.8*smoothstep(12,20,t))*(.48*exp(-sol*120)+15*exp(-sol*1850));
float3 col=water+fres*env*(.74+.52*saturate(n1.r+.5));
col=lerp(col,float3(.33,.566,.78)*(.43+.45*lit)*(.50+.9*torn+.23*ns.a+.4*blue),white);
return lerp(col,float3( .083,.163,.252)*(.95+.12*disp.z+.10*outside.x),min(.76,1-exp(-max(0.,dst-9)*.0076)));
#else
return disp*100;
#endif
#endif
