// Rest-space distances in metres. Keep pigment and relief fixed through the swim.
float hashSkin(vec3 p){
 p=fract(p*vec3(.1031,.1030,.0973));
 p+=dot(p,p.yxz+33.33);
 return fract((p.x+p.y)*p.z);
}
float tissue(vec3 p){
 vec3 i=floor(p),f=fract(p);
 f=f*f*(3.-2.*f);
 vec3 a=vec3(1.,0.,0.);
 return mix(mix(mix(hashSkin(i),hashSkin(i+a),f.x),
                mix(hashSkin(i+a.yxz),hashSkin(i+a.xxy),f.x),f.y),
            mix(mix(hashSkin(i+a.yzx),hashSkin(i+a.xyx),f.x),
                mix(hashSkin(i+a.yxx),hashSkin(i+1.),f.x),f.y),f.z)-.5;
}
float bell(float a){return exp(-a*a);}

// Healed lines are bowed, tapered and filtered at the camera's pixel footprint.
float traceSkin(vec2 p,vec2 a,vec2 b,float bow,float width,float px){
 vec2 axis=b-a;
 float t=clamp(dot(p-a,axis)/dot(axis,axis),0.,1.);
 float fade=4.*t*(1.-t);
 float dist=length(p-a-t*axis-vec2(-axis.y,axis.x)*bow*fade);
 float w=width*sqrt(fade);
 return bell(dist/(w+px*.62))*w/(w+px*.35);
}
float rakes(vec2 p,float px){
 float a=traceSkin(p,vec2(-1.38,.26),vec2(-.65,.53),-.072,.009,px);
 a+=.78*traceSkin(p,vec2(-1.28,.24),vec2(-.73,.46),-.054,.006,px);
 a+=.55*traceSkin(p,vec2(-1.23,.216),vec2(-.85,.37),-.052,.005,px);
 a+=.72*traceSkin(p,vec2(-.41,.08),vec2(.21,.28),.078,.006,px);
 a+=.47*traceSkin(p,vec2(-.37,.061),vec2(.11,.224),.064,.004,px);
 a+=.82*traceSkin(p,vec2(.63,.46),vec2(.95,.135),.077,.006,px);
 a+=.66*traceSkin(p,vec2(1.12,.05),vec2(1.7,.225),.093,.009,px);
 a+=.5*traceSkin(p,vec2(1.29,.073),vec2(1.67,.179),.079,.006,px);
 a+=.63*traceSkin(p,vec2(1.46,.28),vec2(1.88,.105),-.042,.006,px);
 a+=.55*traceSkin(p,vec2(1.87,.5),vec2(1.97,.24),-.035,.005,px);
 a+=.41*traceSkin(p,vec2(1.91,.49),vec2(2.,.265),-.045,.004,px);
 a+=.64*traceSkin(p,vec2(2.23,-.39),vec2(2.52,-.29),-.045,.006,px);
 a+=.6*traceSkin(p,vec2(1.22,-.87),vec2(1.65,-.61),.022,.006,px);
 a+=.45*traceSkin(p,vec2(-2.44,-.02),vec2(-1.94,.17),.09,.005,px);
 return a;
}

// Perturb the already deformed normal along surface tangents.
vec3 skinNormal(vec3 n,float height){
 vec3 dx=dFdx(wp),dy=dFdy(wp);
 vec3 r=cross(dy,n),s=cross(n,dx);
 float det=dot(dx,r);
 vec3 g=(r*dFdx(height)+s*dFdy(height))*sign(det)/max(abs(det),1.e-8);
 return normalize(n-g/max(1.,length(g)*5.));
}
vec3 pigmentation(inout vec3 n,out float polish,out float lid){
 vec3 p=localP;
 float x=p.x,h=p.y,z=abs(p.z);
 float px=max(.0001,max(length(dFdx(p)),length(dFdy(p))));
 float broad=tissue(p*vec3(3.4,5.6,5.1));
 float cloud=tissue(p*vec3(8.,14.,12.)+broad*.88);
 float grain=tissue(p*vec3(25.,46.,42.)+cloud*.82)*(1.-smoothstep(.011,.034,px));
 float fine=tissue(p*vec3(91.,130.,118.))*(1.-smoothstep(.003,.014,px));
 float flecks=smoothstep(.29,.49,grain+.32*cloud+.27*fine);
 float mottle=broad*.54+cloud*.59+grain*.4+fine*.26;
 float jitter=.012*cloud+.011*grain+.013*fine;
 float aa=.005+px*.69;
 // Follow the underside around the pectorals, merging into the chin.
 float flank=smoothstep(-2.08,-1.54,x)*(1.-smoothstep(-1.62,-.3,x));
 float edge=-.41-.153*(x+1.68)+.53*flank-.15*bell((x+1.77)*5.);
 float lip=-.186+.11*(x-2.5)+.051*pow(max(0.,x-2.85),2.);
 float jaw=lip+.071*bell((x-2.25)*5.)-.029*bell((x-2.44)*12.);
 float line=mix(edge,-.654+.04*bell((x+.08)*2.),smoothstep(-.37,.24,x));
 line=mix(line,jaw,smoothstep(1.19,2.33,x));
 line-=.29*(1.-smoothstep(-2.79,-2.09,x));
 // The pectorals turn down from the torso. Keep the white throat inside the join.
 float medial=.427+.221*smoothstep(-.64,-.11,h)*smoothstep(1.37,2.27,x)+.29*smoothstep(2.28,2.5,x);
 float axilla=z-medial-.75*(1.-smoothstep(.09,.81,x));
 float boundary=max(h-line,axilla)+.032*bell((h-line-axilla)/.089);
 float belly=1.-smoothstep(-aa,aa,boundary-jitter*.85);
 // The light patch sweeps aft and ends just above the small, dark eye.
 float u=(x-1.865)/.505;
 float centre=.242-.071*u+.011*sin(3.7*u)-.027*u*u;
 float d=abs(h-centre)-.166*pow(max(0.,1.-u*u),.72);
 float eyePatch=(1.-smoothstep(-aa,aa,d-jitter*1.2))*(1.-smoothstep(.979,1.015,abs(u)));
 float white=max(belly,eyePatch);
 // Grey saddle curves behind the fin, with a dark tongue cutting into it.
 float sx=x+.86+.94*(.56-h),sy=h-.488;
 float saddle=1.-smoothstep(.66,1.13,length(vec2(sx/.56,sy/.30))+.22*mottle);
 saddle*=1.-.9*smoothstep(-.17,.17,sx)*bell((sy-.094+.28*sx)/.084);
 saddle*=1.-smoothstep(.64,.78,h);
 vec2 side=p.xy+vec2(.002,.003)*grain;
 side.y+=.16*(1.-smoothstep(-.5,.1,p.z));
 float scar=rakes(side,px)*smoothstep(.13,.44,z)*clamp(.92+.58*cloud+.64*grain,.25,1.25);
 float scuff=smoothstep(.29,.54,cloud+.41*grain+.31*fine);
 float toneB=.119+.098*mottle+(.036+.084*smoothstep(.01,.32,broad))*flecks+.041*scuff;
 toneB+=saddle*(.365+.145*mottle)+scar*.34;
 float toneW=.933+.139*mottle-.094*flecks-.18*scar-.072*scuff;
 vec3 pigment=mix(vec3(.94,.98,1.)*toneB,vec3(1.,.992,.961)*toneW,white);
 vec2 e=vec2(x-2.31,h-.014);
 float socket=length((e+vec2(0.,e.x*.14))/vec2(.097,.054));
 float orbit=bell((socket-.93)/.35);
 float seam=bell((h-lip)/.017)*smoothstep(2.33,2.48,x);
 lid=clamp(.91*bell(socket*1.65)+.82*seam,0.,1.);
 pigment+=vec3(.12)*orbit;
 float folds=bell((h+.34+.38*(x-1.65))/.03)*bell((x-1.55)/.27);
 float height=.005*broad+.0022*cloud+.00078*grain+.00017*fine
             -.0011*scar+.0028*orbit-.004*seam-.002*folds;
 n=skinNormal(n,height);
 polish=clamp(.93+.53*mottle-.34*scuff-.65*scar,.24,1.33);
 return clamp(pigment,vec3(.025),vec3(1.));
}
