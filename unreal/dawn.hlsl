$DETAIL
float3 r=normalize(-ViewDir);
float t=PhaseSeconds+T*Rate;
float alt=abs(r.z);
float2 uv=float2(atan2(r.y,r.x),r.z*4.8);
float c=aw.cloud(uv*.38+float2(.08+t*.004,.24));
float n=aw.cloud(uv*.92+float2(.79+t*.012,.55));
float d=aw.cloud(uv*2.7+float2(t*.014,.11));
float variation=.46*c+.35*n+.19*d;
float3 ash=lerp(float3(.011,.028,.052),float3(.10,.19,.31),smoothstep(.19,.72,variation));
float slit=1-smoothstep(.011,.105,alt+(variation-.46)*.27);
float3 low=lerp(ash,float3(.14,.246,.358),.66*slit);
float rad=max(0.,2*(1-dot(r,normalize(float3(1,.46,.043)))));
float halo=.038/(.038+rad+4.4*pow(abs(alt-.039),2));
float3 col=lerp(low,float3(.85,.33,.139),halo*(.175+.68*slit));
float light=.004/(rad+.004);
col+=float3(2.9,1.36,.66)*light*light*(.19+.7*slit);
return lerp(col,float3(17.,9.,4.6),1-smoothstep(.000042,.00008,rad));
