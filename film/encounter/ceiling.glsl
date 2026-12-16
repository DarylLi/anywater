    float glancing=pow(1.-max(0.,dot(ray,n)),3.);
    float sunward=pow(max(0.,dot(ray,normalize(vec3(-.42,.24,-.87)))),6.);
    vec3 reflected=mix(vec3(.002,.012,.023),vec3(.024,.06,.082),smoothstep(-.97,.14,mirror.y));
    reflected+=vec3(.28,.53,.55)*(glancing+.12)*(.09+.35*sunward);
    vec3 underside=mix(reflected,light*vec3(1.07,1.,.96),pass);
    float facet=pow(max(0.,dot(mirror,normalize(vec3(-.39,-.45,-.83)))),22.);
    underside+=vec3(.28,.4,.42)*facet*(.17+.83*sunward);
    float lace=vnoise(vXZ*6.+.18*fine)+.54*vnoise(vXZ*21.+.1*uTime)+.32*vnoise(vXZ*64.);
    // Aeration above the breaking jets. Follow the displaced wave coordinates
    // instead of attaching a disk to a camera-facing plane.
    float white=0.;
    for(int j=0;j<5;j++){
     vec3 impact=uBreak[j];
     float age=uShot-impact.z;
     vec2 offset=(vXZ-impact.xy+vec2(.14*age,0.))*vec2(1.25,.69);
     float head=1.-smoothstep(.15,1.1,length(offset)+.56*(lace-.91));
     white+=head*smoothstep(.0,.52,age)*(1.-smoothstep(1.12,3.75,age));
    }
    float froth=smoothstep(.26,.82,foam+white+.69*(lace-.91));
    underside=mix(underside,vec3(.61,.84,.91)*(.21+.93*lace),froth);
    float highlights=pow(max(0.,dot(mirror,normalize(vec3(-.38,-.19,-.91)))),85.);
    underside+=vec3(.54,.75,.81)*highlights*(.44+1.3*sunward);
    underside+=vec3(.026,.065,.078)*max(0.,lace-.39)*smoothstep(.15,.58,foam);
