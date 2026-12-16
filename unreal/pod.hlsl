// Procedural mesh in centimetres, optics in metres. The atlas holds refracted
// energy at 1.31, 2.69 and 4.07 metres beneath the sea.
float3 p=float3(WP.y,WP.z,-WP.x)*.01;
float3 v=normalize(Cam-WP);
float3 n=normalize(NormalWS);
if(dot(v,n)<0.) n=-n;
float3 sun=normalize(float3(.347,-.412,1.));
float3 skin=Texture2DSampleLevel(Skin,SkinSampler,UV,0.).rgb;
float pigment=UV.x<0.?.002:pow(abs(skin.r),2.08);
float2 uv=(p.xz+p.y*float2(.412,.347)+float2(1.,11.4))/14.+.5;
float border=1.-smoothstep(.405,.485,max(abs(uv.x-.5),abs(uv.y-.5)));
float2 tile=float2(fmod(Shot,16.),floor(Shot/16.));
float3 levels=6.*Texture2DSampleLevel(Density,DensitySampler,(tile+clamp(uv,.002,.998))/float2(16.,19.),0.).rgb;
float depth=saturate((-p.y-1.31)/2.76)*2.;
float flux=lerp(lerp(levels.r,levels.g,saturate(depth)),levels.b,saturate(depth-1.));
float key=saturate(dot(n,sun)),hemi=.5+.5*n.z;
float focus=border*smoothstep(-5.1,-1.65,p.y)*smoothstep(-.28,.59,dot(n,sun))*smoothstep(-.11,.74,n.z);
float caustic=focus*max(0.,flux-.63);
float polish=saturate(1.15-skin.g);
float rim=pow(1.-saturate(dot(n,v)),3.);
float shine=pow(saturate(dot(n,normalize(sun+v))),18.+17.*polish);
float3 sheen=float3(.4,.73,.98)*(.002+.012*hemi+.053*key*key+.09*shine+.14*rim*hemi)*polish;
float3 light=pigment*float3(1.26,1.04,1.)*(.29+.33*hemi+.71*key+.54*caustic)
             +sheen+float3(1.,1.,.84)*.104*caustic*(.64+.36*polish);
float dist=length(Cam-WP)*.01;
float3 trans=exp(-dist*float3(.298,.109,.082));
return light*trans*.82+float3(.001,.017,.026)*(1.-trans);
