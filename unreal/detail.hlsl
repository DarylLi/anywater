// Shared by the live and recorded water, and the dawn sky.
// Local struct for UE Custom nodes. All coordinates are continuous in world space.
struct AWDetail {
    // Hash without Sine variant, David Hoskins (MIT). See web/vendor/ultra-water.txt.
    float hash(float2 ij) {
        float3 q = frac(ij.xyx * float3(.1031, .11369, .13787));
        q += dot(q, q.yzx + 19.19);
        return frac((q.x + q.y) * q.z);
    }

    // Return the height and its analytic derivatives. Fade unresolved octaves
    // toward their mean, especially where the view grazes the surface.
    float3 sampleSlope(float2 p) {
        float2 i = floor(p), f = frac(p);
        float2 w = f*f*(3.0 - 2.0*f);
        float a = hash(i), b = hash(i + float2(1,0));
        float c = hash(i + float2(0,1)), d = hash(i + 1);
        float k = a - b - c + d;
        float h = a + (b-a)*w.x + (c-a)*w.y + k*w.x*w.y;
        float2 gradient = 6.0*f*(1.0-f) * (float2(b-a,c-a) + k*w.yx);
        float visibility = 1.0 - smoothstep(.35, 1.5, length(fwidth(p)));
        return float3(.5,0,0) + float3(h-.5, gradient)*visibility;
    }

    float2 ripple(float2 p) {
        // Two crossing wavelets with the second gradient rotated back.
        float2 slope = sampleSlope(p * float2(7,12)).yz;
        float2 q = float2(.8*p.x-.6*p.y, .6*p.x+.8*p.y);
        float2 s = sampleSlope(q*21.0).yz;
        return slope*float2(.30,.48) + .27*float2(.8*s.x+.6*s.y, .8*s.y-.6*s.x);
    }

    float lace(float2 p) {
        float3 eddy = sampleSlope(p*4.0);
        float2 q = p + .026*eddy.yz;
        float patch = sampleSlope(q*12.0).x;
        float threads = 1.0 - smoothstep(.02, .17, abs(patch-.5));
        float grain = sampleSlope(q*43.0).x;
        float edge = 1.0 - smoothstep(.12,.8,length(fwidth(q*12.0)));
        return saturate(.52*eddy.x + .36*patch + .35*(grain-.5) + .23*edge*(threads-.35));
    }

    float cloud(float2 p) {
        return .58*sampleSlope(p*6.0).x + .29*sampleSlope(p*13.4).x + .13*sampleSlope(p*31.0).x;
    }
};
AWDetail aw;
