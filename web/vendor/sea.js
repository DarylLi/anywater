// The sea round the rig: a simulated ocean (waves from a wind spectrum, worked out on the graphics card every frame)
// drawn on a mesh that follows the camera.
//
// The wave simulation and the way the surface is meshed and shaded are ported from Ultra Water by Humpalumps
// (https://github.com/Humpalumps/Ultra-Water, MIT licence, copyright (c) 2026 Humpalumps); the licence text is in
// web/public/licenses/ultra-water.txt. From it: the four-cascade FFT in one atlas (OceanSim), the camera-centred
// polar grid with band-limited displacement, slope-variance roughness, roughness-aware Fresnel, the GGX sun, foam
// from the folding of the surface and the crest glow. Left out, because the rig stands in deep open water and the
// camera never goes under: shore breakers, refraction and seabed, caustics, the underwater view, floating bodies,
// spray, and the planar reflection (the sea mirrors the sky panorama only). hash12 is Dave Hoskins' "Hash without
// Sine" (MIT, https://www.shadertoy.com/view/4djSRW).
//
//   const sea = createSea({ renderer, skyMap, skyGain, defines, tone, sunDir, sunCol, night, level, fog, q });
//   sea.mesh                       add to the scene
//   sea.update(dt, cameraPosition) once a frame, before the world is drawn
//   sea.dispose()
// Returns null where the graphics card cannot draw into floating-point textures.
//
// URL: ?wind=m/s (11)  ?winddir=deg  ?chop=0..1  ?seafoam=n  ?seasun=n  ?searough=n  ?seafog=n
import * as THREE from 'three';

const N = 256, LOG_N = 8;
// the last cascade is the fine ripple band: only its slopes are used. 12 / 2.1 is not a whole number, so tiles never line up
const LENGTHS = [600, 85, 12, 2.1];
const G = 9.81, SIGMA_RHO = 7.4e-5;      // surface tension over density: w^2 = g k + (sigma / rho) k^3
const LOOP = 300;                        // wave frequencies are whole multiples of 2 pi / LOOP, so the sea repeats exactly

const tri = new THREE.BufferGeometry();
tri.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3));
const flatCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
const PASS_VERT = `in vec3 position; out vec2 vUv; void main() { vUv = position.xy * 0.5 + 0.5; gl_Position = vec4( position.xy, 0.0, 1.0 ); }`;
const pass = (fragmentShader, uniforms = {}) => new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: PASS_VERT, fragmentShader, uniforms, depthTest: false, depthWrite: false });

const COMMON = `
precision highp float;
precision highp int;
#define N ${N}
#define PI 3.14159265359
#define G ${G.toFixed(2)}
#define ST ${SIGMA_RHO.toExponential()}
vec2 cmul( vec2 a, vec2 b ) { return vec2( a.x * b.x - a.y * b.y, a.x * b.y + a.y * b.x ); }
float omega( float k ) { return sqrt( G * k + ST * k * k * k ); }
`;

// the starting spectrum: JONSWAP wind sea plus a swell, each with its own spread of directions
const INIT_FRAG = COMMON + `
uniform vec4 uSpecA[2]; // scale, angle, spreadBlend, swell
uniform vec4 uSpecB[2]; // alpha, peakOmega, gamma, shortWavesFade
uniform vec4 uLength;
uniform vec4 uCut;
uniform float uCapFade;
uniform uint uSeed;
out vec4 outColor;
uvec2 pcg2d( uvec2 v ) {
  v = v * 1664525u + 1013904223u;
  v.x += v.y * 1664525u; v.y += v.x * 1664525u; v ^= v >> 16u;
  v.x += v.y * 1664525u; v.y += v.x * 1664525u; v ^= v >> 16u;
  return v;
}
vec2 gauss( ivec2 id, int c ) {
  uvec2 h = pcg2d( uvec2( id ) + uvec2( uint( c ) * 7919u, uint( c ) * 104729u ) + uSeed );
  float u1 = ( float( h.x ) + 1.0 ) / 4294967296.0, u2 = float( h.y ) / 4294967296.0;
  return sqrt( - 2.0 * log( u1 ) ) * vec2( cos( 2.0 * PI * u2 ), sin( 2.0 * PI * u2 ) );
}
float jonswap( float w, vec4 a, vec4 b ) {
  float wp = b.y, sigma = w <= wp ? 0.07 : 0.09;
  float r = exp( - ( w - wp ) * ( w - wp ) / ( 2.0 * sigma * sigma * wp * wp ) );
  float iw = 1.0 / w, q = wp * iw;
  return a.x * b.x * G * G * iw * iw * iw * iw * iw * exp( - 1.25 * q * q * q * q ) * pow( b.z, r );
}
float normalisation( float s ) {
  float s2 = s * s, s3 = s2 * s, s4 = s3 * s;
  if ( s < 5.0 ) return - 0.000564 * s4 + 0.00776 * s3 - 0.044 * s2 + 0.192 * s + 0.163;
  return - 4.80e-08 * s4 + 1.07e-05 * s3 - 9.53e-04 * s2 + 5.90e-02 * s + 3.93e-01;
}
float directional( float theta, float w, vec4 a, vec4 b ) {
  float x = w / b.y;
  float s = x > 1.0 ? 9.77 * pow( x, - 2.5 ) : 6.97 * pow( x, 5.0 );
  s += 16.0 * tanh( min( x, 20.0 ) ) * a.w * a.w;
  float t = theta - a.y;
  float cosine2s = normalisation( s ) * pow( abs( cos( 0.5 * t ) ), 2.0 * s );
  return mix( 2.0 / PI * cos( t ) * cos( t ), cosine2s, a.z );
}
vec2 h0( ivec2 id, int c ) {
  float L = uLength[ c ], dk = 2.0 * PI / L;
  vec2 k = vec2( id - N / 2 ) * dk;
  float kl = length( k );
  float lo = c == 0 ? 1e-4 : uCut[ c - 1 ], hi = c == 3 ? 1e4 : uCut[ c ];
  if ( kl < lo || kl > hi ) return vec2( 0.0 );
  float w = omega( kl ), dwdk = ( G + 3.0 * ST * kl * kl ) / ( 2.0 * w ), theta = atan( k.y, k.x ), S = 0.0;
  for ( int i = 0; i < 2; i ++ ) {
    if ( uSpecA[ i ].x <= 0.0 ) continue;
    float fade = c == 3 ? uCapFade : uSpecB[ i ].w;
    S += jonswap( w, uSpecA[ i ], uSpecB[ i ] ) * directional( theta, w, uSpecA[ i ], uSpecB[ i ] ) * exp( - fade * fade * kl * kl );
  }
  return gauss( id, c ) * sqrt( 2.0 * S * dwdk / kl * dk * dk );
}
void main() {
  ivec2 p = ivec2( gl_FragCoord.xy );
  int c = p.y / N;
  ivec2 id = ivec2( p.x, p.y - c * N );
  vec2 a = h0( id, c ), b = h0( ( N - id ) % N, c );
  outColor = vec4( a, b.x, - b.y );
}`;

// the spectrum at this moment, and from it everything the surface needs, packed two real fields to one complex one
const EVOLVE_FRAG = COMMON + `
uniform highp sampler2D uH0;
uniform vec4 uLength;
uniform float uTime;
layout( location = 0 ) out vec4 out0;
layout( location = 1 ) out vec4 out1;
vec2 pack2( vec2 a, vec2 b ) { return vec2( a.x - b.y, a.y + b.x ); }
void main() {
  ivec2 p = ivec2( gl_FragCoord.xy );
  int c = p.y / N;
  vec2 k = vec2( ivec2( p.x, p.y - c * N ) - N / 2 ) * ( 2.0 * PI / uLength[ c ] );
  float kl = length( k ), ik = kl > 1e-6 ? 1.0 / kl : 0.0;
  const float W0 = 2.0 * PI / ${LOOP.toFixed(1)};
  float ph = 2.0 * PI * fract( floor( omega( kl ) / W0 ) * ( uTime / ${LOOP.toFixed(1)} ) );
  vec2 e = vec2( cos( ph ), sin( ph ) );
  vec4 h0 = texelFetch( uH0, p, 0 );
  vec2 h = cmul( h0.xy, e ) + cmul( h0.zw, vec2( e.x, - e.y ) ), ih = vec2( - h.y, h.x );
  vec2 dx = ih * k.x * ik, dz = ih * k.y * ik;
  vec2 dxdx = - h * k.x * k.x * ik, dzdz = - h * k.y * k.y * ik, dxdz = - h * k.x * k.y * ik;
  vec2 dydx = ih * k.x, dydz = ih * k.y;
  out0 = vec4( pack2( dx, dz ), pack2( h, dxdz ) );
  out1 = vec4( pack2( dydx, dydz ), pack2( dxdx, dzdz ) );
}`;

// one stage of the inverse transform (Stockham radix-2)
const FFT_FRAG = COMMON + `
uniform highp sampler2D uIn0;
uniform highp sampler2D uIn1;
uniform int uSub;
uniform int uVertical;
layout( location = 0 ) out vec4 out0;
layout( location = 1 ) out vec4 out1;
void main() {
  ivec2 p = ivec2( gl_FragCoord.xy );
  int i = uVertical == 1 ? p.y % N : p.x;
  int hs = uSub >> 1;
  int e = ( i / uSub ) * hs + ( i & ( hs - 1 ) );
  ivec2 pe, po;
  if ( uVertical == 1 ) { int base = p.y - i; pe = ivec2( p.x, base + e ); po = ivec2( p.x, base + e + N / 2 ); }
  else { pe = ivec2( e, p.y ); po = ivec2( e + N / 2, p.y ); }
  float a = 2.0 * PI * float( i & ( uSub - 1 ) ) / float( uSub );
  vec2 tw = vec2( cos( a ), sin( a ) );
  vec4 e0 = texelFetch( uIn0, pe, 0 ), o0 = texelFetch( uIn0, po, 0 );
  vec4 e1 = texelFetch( uIn1, pe, 0 ), o1 = texelFetch( uIn1, po, 0 );
  out0 = vec4( e0.xy + cmul( tw, o0.xy ), e0.zw + cmul( tw, o0.zw ) );
  out1 = vec4( e1.xy + cmul( tw, o1.xy ), e1.zw + cmul( tw, o1.zw ) );
}`;

// per cascade: displacement (x, y, z) with how folded the surface is in w, and slopes with their squares, whose
// smaller copies (mips) then hold the mean slope and its spread: that spread is the roughness of far water
const ASSEMBLE_FRAG = COMMON + `
uniform highp sampler2D uIn0;
uniform highp sampler2D uIn1;
uniform sampler2D uPrev;
uniform int uCascade;
uniform float uLambda;
uniform float uDt;
uniform float uFoamRecovery;
layout( location = 0 ) out vec4 outDisp;
layout( location = 1 ) out vec4 outSlope;
void main() {
  ivec2 id = ivec2( gl_FragCoord.xy );
  ivec2 p = id + ivec2( 0, uCascade * N );
  float s = ( ( id.x + id.y ) & 1 ) == 0 ? 1.0 : - 1.0;
  vec4 a = texelFetch( uIn0, p, 0 ) * s;
  vec4 b = texelFetch( uIn1, p, 0 ) * s;
  float dxx = uLambda * b.z, dzz = uLambda * b.w, dxz = uLambda * a.w;
  float jac = ( 1.0 + dxx ) * ( 1.0 + dzz ) - dxz * dxz;
  vec2 slope = b.xy / max( vec2( 1.0 + dxx, 1.0 + dzz ), vec2( 0.2 ) );
  float prev = texelFetch( uPrev, id, 0 ).w;
  float turb = min( jac, prev + uDt * uFoamRecovery / max( jac, 0.5 ) );
  outDisp = vec4( uLambda * a.x, a.z, uLambda * a.y, turb );
  outSlope = vec4( slope, slope * slope );
}`;

function jonswap(windSpeed, fetchKm) {
  const fetch = fetchKm * 1000;
  return { alpha: 0.076 * Math.pow((G * fetch) / (windSpeed * windSpeed), -0.22), peakOmega: 22 * Math.pow((windSpeed * fetch) / (G * G), -0.33) };
}

class OceanSim {
  constructor(renderer, params) {
    this.renderer = renderer; this.params = params; this.time = Math.random() * LOOP; this.dirty = true; this.parity = 0;
    const fft = { type: THREE.FloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: false, generateMipmaps: false };
    const H = N * LENGTHS.length;
    this.h0RT = new THREE.WebGLRenderTarget(N, H, fft);
    const half = { ...fft, type: THREE.HalfFloatType, count: 2 };
    this.ping = new THREE.WebGLRenderTarget(N, H, half);
    this.pong = new THREE.WebGLRenderTarget(N, H, half);
    const out = { type: THREE.HalfFloatType, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping,
      generateMipmaps: true, anisotropy: Math.min(4, renderer.capabilities.getMaxAnisotropy()), depthBuffer: false, count: 2 };
    this.out = LENGTHS.map(() => [new THREE.WebGLRenderTarget(N, N, out), new THREE.WebGLRenderTarget(N, N, out)]);
    // the fold value starts at 1 (no foam)
    const prevTarget = renderer.getRenderTarget(), prevColor = renderer.getClearColor(new THREE.Color()), prevAlpha = renderer.getClearAlpha();
    renderer.setClearColor(0x000000, 1);
    for (const pair of this.out) for (const rt of pair) { renderer.setRenderTarget(rt); renderer.clear(true, false, false); }
    renderer.setClearColor(prevColor, prevAlpha); renderer.setRenderTarget(prevTarget);

    const lengths = new THREE.Vector4(...LENGTHS);
    this.initMat = pass(INIT_FRAG, { uSpecA: { value: [new THREE.Vector4(), new THREE.Vector4()] }, uSpecB: { value: [new THREE.Vector4(), new THREE.Vector4()] }, uLength: { value: lengths },
      uCut: { value: new THREE.Vector4(...LENGTHS.slice(1).map((L) => (2 * Math.PI / L) * 6), 0) }, uCapFade: { value: 0 }, uSeed: { value: 1337 } });
    this.evolveMat = pass(EVOLVE_FRAG, { uH0: { value: this.h0RT.texture }, uLength: { value: lengths }, uTime: { value: 0 } });
    this.fftMat = pass(FFT_FRAG, { uIn0: { value: null }, uIn1: { value: null }, uSub: { value: 2 }, uVertical: { value: 0 } });
    this.assembleMat = pass(ASSEMBLE_FRAG, { uIn0: { value: null }, uIn1: { value: null }, uPrev: { value: null }, uCascade: { value: 0 }, uLambda: { value: 1 }, uDt: { value: 0 }, uFoamRecovery: { value: 0.45 } });
    this.quad = new THREE.Mesh(tri, this.initMat); this.quad.frustumCulled = false;
    this.displacement = this.out.map((p) => p[0].textures[0]);
    this.slope = this.out.map((p) => p[0].textures[1]);
  }

  draw(mat, target) { this.quad.material = mat; this.renderer.setRenderTarget(target); this.renderer.render(this.quad, flatCam); }

  updateSpectrum() {
    const p = this.params, u = this.initMat.uniforms, rad = THREE.MathUtils.degToRad;
    const wind = jonswap(p.windSpeed, p.fetchKm), swell = jonswap(p.swellWindSpeed, p.swellFetchKm);
    u.uSpecA.value[0].set(p.waveScale, rad(p.windDirection), p.spreadBlend, p.windSwell);
    u.uSpecB.value[0].set(wind.alpha, wind.peakOmega, p.gamma, p.shortWavesFade);
    u.uSpecA.value[1].set(p.swellScale * p.waveScale, rad(p.swellDirection), 1, p.swellSwell);
    u.uSpecB.value[1].set(swell.alpha, swell.peakOmega, p.gamma, p.shortWavesFade);
    u.uCapFade.value = p.capillaryFade;
    this.draw(this.initMat, this.h0RT);
    this.dirty = false;
  }

  // 22 small draws: the spectrum now, 16 transform stages, and one per cascade to write what the surface reads
  update(dt) {
    const p = this.params, r = this.renderer, prevTarget = r.getRenderTarget();
    if (this.dirty) this.updateSpectrum();
    dt *= p.timeScale;
    this.time = (this.time + dt) % LOOP;
    this.evolveMat.uniforms.uTime.value = this.time;
    this.draw(this.evolveMat, this.ping);
    let src = this.ping, dst = this.pong;
    const fu = this.fftMat.uniforms;
    for (let dir = 0; dir < 2; dir++) {
      fu.uVertical.value = dir;
      for (let s = 1; s <= LOG_N; s++) {
        fu.uSub.value = 1 << s; fu.uIn0.value = src.textures[0]; fu.uIn1.value = src.textures[1];
        this.draw(this.fftMat, dst);
        [src, dst] = [dst, src];
      }
    }
    const au = this.assembleMat.uniforms;
    au.uIn0.value = src.textures[0]; au.uIn1.value = src.textures[1]; au.uLambda.value = p.choppiness; au.uDt.value = dt; au.uFoamRecovery.value = p.foamRecovery;
    const next = this.parity ^ 1;
    for (let c = 0; c < this.out.length; c++) {
      au.uCascade.value = c; au.uPrev.value = this.out[c][this.parity].textures[0];
      this.draw(this.assembleMat, this.out[c][next]);
      this.displacement[c] = this.out[c][next].textures[0];
      this.slope[c] = this.out[c][next].textures[1];
    }
    this.parity = next;
    r.setRenderTarget(prevTarget);
  }

  dispose() {
    for (const rt of [this.h0RT, this.ping, this.pong, ...this.out.flat()]) rt.dispose();
    for (const m of [this.initMat, this.evolveMat, this.fftMat, this.assembleMat]) m.dispose();
  }
}

// ------------------------------------------------------------------ the surface
// A disc of rings round the camera whose radii grow by a fixed ratio, so cells stay square and about the same size
// on screen at any distance. Each vertex reads the waves no finer than its own spacing, which is what stops the
// mesh shimmering as the camera moves.
const ANGULAR = 256, OUTER = 1500, SKIRT = 250000;
function buildGrid(angular) {
  const ratio = 1 + (2 * Math.PI) / angular, radii = [];
  for (let r = 1 / 16; r < 0.99; r *= 1.12) radii.push(r);
  for (let r = 1; r < OUTER; r *= ratio) radii.push(r);
  radii.push(SKIRT);
  const verts = new Float32Array((1 + radii.length * angular) * 3);
  let v = 3;
  for (const r of radii) for (let a = 0; a < angular; a++) { const t = (a / angular) * Math.PI * 2; verts[v++] = Math.cos(t) * r; verts[v++] = 0; verts[v++] = Math.sin(t) * r; }
  // Drawn from the outside in. The sea does not write depth (see the material), so nearer water has to be drawn
  // after the water behind it for a crest to cover the trough beyond.
  const idx = [];
  for (let ring = radii.length - 2; ring >= 0; ring--) {
    const i0 = 1 + ring * angular, i1 = i0 + angular;
    for (let a = 0; a < angular; a++) { const b = (a + 1) % angular; idx.push(i0 + a, i0 + b, i1 + a, i0 + b, i1 + b, i1 + a); }
  }
  for (let a = 0; a < angular; a++) idx.push(0, 1 + ((a + 1) % angular), 1 + a);
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(verts, 3));
  geo.setIndex(new THREE.BufferAttribute(new Uint32Array(idx), 1));
  return geo;
}

const VERT = `
uniform sampler2D uDisp0, uDisp1, uDisp2;
uniform sampler2D uSlope0, uSlope1, uSlope2, uSlope3;
uniform vec4 uLength;
uniform float uGridScale, uCellStep, uWind, uSea;
varying vec3 vWorld;
varying vec2 vXZ;
varying float vUnresolved;
void main() {
  vec2 local = position.xz;
  float r = length( local );
  float scale = r > ${(OUTER * 2).toFixed(1)} ? 1.0 : uGridScale;
  vec2 xz = cameraPosition.xz + local * scale;
  float cell = max( r, 1.0 ) * uCellStep * scale;
  // one step coarser than the spacing asks for: the smaller copies still let a little too-fine detail through
  vec3 lod = max( log2( cell * ${N.toFixed(1)} / uLength.xyz ) + 1.0, 0.0 );
  vec3 d = textureLod( uDisp0, xz / uLength.x, lod.x ).xyz + textureLod( uDisp1, xz / uLength.y, lod.y ).xyz + textureLod( uDisp2, xz / uLength.z, lod.z ).xyz;
  // how rough a sea in this wind is in all (Cox and Munk), less what the four wave layers already carry: the rest
  // is ripples too small for any of them, and goes in as extra roughness
  vec4 m0 = textureLod( uSlope0, vec2( 0.5 ), 8.0 ), m1 = textureLod( uSlope1, vec2( 0.5 ), 8.0 ), m2 = textureLod( uSlope2, vec2( 0.5 ), 8.0 ), m3 = textureLod( uSlope3, vec2( 0.5 ), 8.0 );
  vUnresolved = max( 0.003 + 0.00512 * uWind - ( m0.z + m0.w + m1.z + m1.w + m2.z + m2.w + m3.z + m3.w ), 0.0 );
  vXZ = xz;
  vWorld = vec3( xz.x + d.x, uSea + d.y, xz.y + d.z );
  gl_Position = projectionMatrix * viewMatrix * vec4( vWorld, 1.0 );
  // the camera's far distance is short (the rig is small): water beyond it is held just inside instead of cut off,
  // while near water is tested at its true depth, so the legs go INTO the sea rather than showing through it
  gl_Position.z = min( gl_Position.z, gl_Position.w * 0.999995 );
}`;

const frag = (tone) => `
#define PI 3.14159265359
uniform sampler2D uDisp0, uDisp1, uDisp2;
uniform sampler2D uSlope0, uSlope1, uSlope2, uSlope3;
uniform sampler2D uSky;
uniform vec4 uLength;
uniform float uTime, uSea, uSkyMaxLod, uRough, uSpecCap;
uniform vec3 uSunDir, uSunColor, uScatter, uFoamTint;
uniform vec4 uSSS;      // crest glow, view glow, lit glow, -
uniform vec4 uFoam;     // threshold, gain, brightness, -
uniform vec3 uFog;      // density near, most it may cover near, density far
varying vec3 vWorld;
varying vec2 vXZ;
varying float vUnresolved;

float hash12( vec2 p ) { vec3 p3 = fract( vec3( p.xyx ) * 0.1031 ); p3 += dot( p3, p3.yzx + 33.33 ); return fract( ( p3.x + p3.y ) * p3.z ); }
float vnoise( vec2 p ) {
  vec2 i = floor( p ), f = fract( p ), u = f * f * ( 3.0 - 2.0 * f );
  return mix( mix( hash12( i ), hash12( i + vec2( 1, 0 ) ), u.x ), mix( hash12( i + vec2( 0, 1 ) ), hash12( i + 1.0 ), u.x ), u.y );
}
// the sky panorama, already brightened and with smaller, blurrier copies: rough water reads a blurrier one.
// Always asked for by level, so the seam where the panorama wraps cannot pick the wrong copy.
vec3 skyLod( vec3 d, float lod ) {
  d.y = max( d.y, 0.0 );
  return textureLod( uSky, vec2( atan( d.x, - d.z ) * 0.15915494309 + 0.5, asin( clamp( d.y, - 1.0, 1.0 ) ) * 0.31830988618 + 0.5 ), lod ).rgb;
}

void main() {
  vec3 toCam = cameraPosition - vWorld;
  float dist = length( toCam );
  vec3 V = toCam / dist;

  // slopes and how much they vary inside this pixel, from the four wave layers
  vec4 s0 = texture2D( uSlope0, vXZ / uLength.x ), s1 = texture2D( uSlope1, vXZ / uLength.y );
  vec4 s2 = texture2D( uSlope2, vXZ / uLength.z ), s3 = texture2D( uSlope3, vXZ / uLength.w );
  // slicks: calm and rough streaks, so far water is not one even speckle
  float slick = smoothstep( 0.3, 0.7, vnoise( vXZ * 0.006 + uTime * 0.01 ) );
  float sl2 = mix( 0.75, 1.0, slick ), sl3 = mix( 0.4, 1.0, slick );
  s2.xy *= sl2; s2.zw *= sl2 * sl2; s3.xy *= sl3; s3.zw *= sl3 * sl3;
  vec2 slope = s0.xy + s1.xy + s2.xy + s3.xy;
  vec2 variance = max( s0.zw - s0.xy * s0.xy, 0.0 ) + max( s1.zw - s1.xy * s1.xy, 0.0 ) + max( s2.zw - s2.xy * s2.xy, 0.0 ) + max( s3.zw - s3.xy * s3.xy, 0.0 );
  vec3 Nrm = normalize( vec3( - slope.x, 1.0, - slope.y ) );
  // a normal that turns a lot across one pixel is more roughness too
  vec3 dndx = dFdx( Nrm ), dndy = dFdy( Nrm );
  float geoVar = min( 0.25 * ( dot( dndx, dndx ) + dot( dndy, dndy ) ), 0.18 );
  float alpha2 = uRough * uRough + vUnresolved * sl3 * sl3 + variance.x + variance.y + geoVar;
  float alpha = sqrt( alpha2 );
  float NoV = max( dot( Nrm, V ), 1e-4 ), NoL = dot( Nrm, uSunDir );

  // foam where the surface folds over itself
  float t0 = texture2D( uDisp0, vXZ / uLength.x ).w, t1 = texture2D( uDisp1, vXZ / uLength.y ).w, t2 = texture2D( uDisp2, vXZ / uLength.z ).w;
  float foam = clamp( ( uFoam.x - ( t0 + t1 + t2 - 2.0 ) ) * uFoam.y, 0.0, 1.0 );

  // the body of the water: light scattered back out of it, brighter through the crests against the sun
  vec3 ambient = 0.5 * ( skyLod( vec3( 0.6, 0.8, 0.0 ), uSkyMaxLod - 2.0 ) + skyLod( vec3( - 0.6, 0.8, 0.0 ), uSkyMaxLod - 2.0 ) );
  vec3 sun = uSunColor;
  vec3 inscatter = uScatter * ( ambient + sun * max( uSunDir.y, 0.0 ) );
  float h = max( vWorld.y - uSea, 0.0 );
  float k1 = uSSS.x * h * pow( clamp( dot( uSunDir, - V ), 0.0, 1.0 ), 4.0 ) * pow( 0.5 - 0.5 * NoL, 3.0 );
  float k2 = uSSS.y * NoV * NoV;
  vec3 body = inscatter + ( k1 + k2 ) * uScatter * sun + uSSS.z * max( NoL, 0.0 ) * uScatter * sun;

  // how mirror-like: rough far water must not go white at the horizon
  const float F0 = 0.02;
  float F90 = max( 1.0 - 0.7 * sqrt( alpha ), F0 );
  float F = F0 + ( F90 - F0 ) * pow( 1.0 - NoV, 5.0 );
  vec3 R = reflect( - V, Nrm ); R.y = abs( R.y );
  vec3 refl = skyLod( R, clamp( log2( alpha * 160.0 ), 0.0, uSkyMaxLod ) );

  // the sun on the water, as wide as the water is rough
  float aS = max( alpha, 0.015 ), aS2 = aS * aS;
  vec3 H = normalize( uSunDir + V );
  float NoH = max( dot( Nrm, H ), 0.0 ), nl = max( NoL, 0.0 );
  float dd = NoH * NoH * ( aS2 - 1.0 ) + 1.0;
  float D = aS2 / ( PI * dd * dd );
  float vis = 0.5 / ( nl * sqrt( NoV * NoV * ( 1.0 - aS2 ) + aS2 ) + NoV * sqrt( nl * nl * ( 1.0 - aS2 ) + aS2 ) + 1e-5 );
  float Fs = F0 + ( 1.0 - F0 ) * pow( 1.0 - max( dot( V, H ), 0.0 ), 5.0 );
  // capped: one pixel very much brighter than its neighbours is a spark that flashes as the view moves
  vec3 spec = min( sun * ( PI * D * vis * Fs * nl ), sun * uSpecCap );

  vec3 col = mix( body, refl, F ) + spec;

  if ( foam > 0.0 ) {
    float pat = vnoise( vXZ * 1.7 + uTime * 0.05 ) * 0.55 + vnoise( vXZ * 0.45 - uTime * 0.03 ) * 0.45;
    float cover = smoothstep( 1.05 - foam, 1.3 - foam, pat + 0.35 ) * sqrt( foam );
    float solid = smoothstep( 0.2, 0.9, foam * ( 0.55 + 0.7 * pat ) );
    vec3 albedo = mix( uFoamTint, vec3( 0.93, 0.92, 0.88 ), solid );
    vec3 lit = sun * ( 0.15 + 0.85 * clamp( NoL * 0.8 + 0.2, 0.0, 1.0 ) ) + ambient * 1.1;
    col = mix( col, uFoam.z * albedo * lit, cover * mix( 0.8, 1.0, solid ) );
  }

  // air between here and the water: toward the sky at the horizon in that direction, so the sea meets the sky
  // without a line
  float fog = max( uFog.y * ( 1.0 - exp( - dist * uFog.x ) ), 1.0 - exp( - dist * uFog.z ) );
  col = mix( col, skyLod( vec3( - V.x, 0.0, - V.z ), 3.0 ), fog );

  gl_FragColor = vec4( col, 1.0 );
  ${tone}
}`;

export function createSea({ renderer, skyMap, skyGain = 1, defines = {}, tone = '', sunDir, sunCol = [1, 1, 1], night = false, level = -38, fog = null, every = 1, q = new URLSearchParams() }) {
  every = Math.max(1, Math.round(+(q.get('seaevery') ?? every) || 1));
  if (!renderer ||!renderer.capabilities.isWebGL2 && !renderer.extensions) return null;
  if (!renderer.extensions.has('EXT_color_buffer_float')) return null;
  const num = (k, d) => (q.get(k) !== null && q.get(k) !== '' && !Number.isNaN(+q.get(k)) ? +q.get(k) : d);

  // A sea with some weather in it: a fresh breeze over a long fetch, and an older swell from another quarter.
  const params = {
    windSpeed: num('wind', 11), windDirection: num('winddir', 20), fetchKm: 150, spreadBlend: 0.85, windSwell: 0.25, gamma: 3.3, shortWavesFade: 0.04,
    capillaryFade: 0.08, waveScale: 1, swellScale: 0.7, swellWindSpeed: 7, swellDirection: -15, swellFetchKm: 900, swellSwell: 1,
    choppiness: num('chop', 0.85), foamRecovery: 0.7, timeScale: 1,
  };
  const sim = new OceanSim(renderer, params);

  // The sky the water mirrors: the panorama at its true brightness with a chain of smaller copies, the lower half
  // a mirror of the upper so a blurred look-up at the horizon never reaches what the picture has below it.
  const SW = 1024, SH = 512;
  const skyRT = new THREE.WebGLRenderTarget(SW, SH, { type: THREE.HalfFloatType, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, wrapS: THREE.RepeatWrapping, wrapT: THREE.ClampToEdgeWrapping, generateMipmaps: true, depthBuffer: false });
  const skyMat = pass(`precision highp float; uniform sampler2D map; uniform float gain; uniform float cap; in vec2 vUv; out vec4 o;
    void main() { vec3 c = texture( map, vec2( vUv.x, vUv.y < 0.5 ? 1.0 - vUv.y : vUv.y ) ).rgb * gain; o = vec4( min( c, vec3( cap ) ), 1.0 ); }`,
  { map: { value: skyMap }, gain: { value: skyGain }, cap: { value: 64 } });
  function bakeSky() {
    const prev = renderer.getRenderTarget();
    sim.quad.material = skyMat; renderer.setRenderTarget(skyRT); renderer.render(sim.quad, flatCam); renderer.setRenderTarget(prev);
  }
  bakeSky();

  const sunK = num('seasun', 1);
  const uniforms = {
    uDisp0: { value: null }, uDisp1: { value: null }, uDisp2: { value: null },
    uSlope0: { value: null }, uSlope1: { value: null }, uSlope2: { value: null }, uSlope3: { value: null },
    uSky: { value: skyRT.texture }, uSkyMaxLod: { value: Math.log2(SH) - 2 },
    uLength: { value: new THREE.Vector4(...LENGTHS) }, uWind: { value: params.windSpeed }, uTime: { value: 0 }, uSea: { value: level },
    uGridScale: { value: 1 }, uCellStep: { value: (2 * Math.PI) / ANGULAR },
    uRough: { value: num('searough', 0.02) }, uSpecCap: { value: num('seaspark', 60) },
    uSunDir: { value: sunDir }, uSunColor: { value: new THREE.Vector3(...sunCol).multiplyScalar(sunK) },
    uScatter: { value: new THREE.Vector3(...(night ? [0.004, 0.03, 0.05] : [0.006, 0.045, 0.062])) },
    uFoamTint: { value: new THREE.Vector3(0.62, 0.78, 0.82) },
    uSSS: { value: new THREE.Vector4(1.6, 0.06, 0.05, 0) },
    uFoam: { value: new THREE.Vector4(num('seafoam', 0.22), 1.6, 0.72, 0) },
    uFog: { value: new THREE.Vector3((fog?.density ?? 0.0015) * num('seafog', 1), fog?.cap ?? 0.6, num('seafog', 1) / 9000) },
  };
  // Tested against depth but not written to it: to the air and haze passes, which work from the depth picture, the
  // sea is then one thing all the way out (open sky, as the old sea was) instead of changing at the far distance.
  const material = new THREE.ShaderMaterial({ uniforms, vertexShader: VERT, fragmentShader: frag(tone), depthWrite: false });
  material.defines = { ...defines };
  const grids = [buildGrid(ANGULAR), buildGrid(ANGULAR / 2)];
  const mesh = new THREE.Mesh(grids[0], material);
  mesh.frustumCulled = false; mesh.name = 'sea';

  function bind() {
    uniforms.uDisp0.value = sim.displacement[0]; uniforms.uDisp1.value = sim.displacement[1]; uniforms.uDisp2.value = sim.displacement[2];
    uniforms.uSlope0.value = sim.slope[0]; uniforms.uSlope1.value = sim.slope[1]; uniforms.uSlope2.value = sim.slope[2]; uniforms.uSlope3.value = sim.slope[3];
  }
  // every: the waves are worked out once in this many frames (graphics.js: 1 on high, 2 on medium). The simulation is
  // 21 draws; the surface between two steps is the same water a frame older, and the time it is owed is not lost.
  let coarse = 0, tick = 0, owed = 0;
  function update(dt, camPos) {
    owed += Math.min(Math.max(dt, 0), 0.1);
    if (tick++ % every === 0) { sim.update(Math.min(owed, 0.1)); owed = 0; }
    bind();
    uniforms.uTime.value = sim.time; uniforms.uWind.value = params.windSpeed;
    const h = Math.abs(camPos.y - level);
    uniforms.uGridScale.value = Math.max(1, h / 2);
    // from high up the waves are smaller than a pixel: half as many vertices do (with slack, so it does not flip back and forth)
    coarse = +(h > 110 * (coarse ? 0.85 : 1.15));
    mesh.geometry = grids[coarse];
    uniforms.uCellStep.value = (2 * Math.PI) / (ANGULAR >> coarse);
  }
  update(0, new THREE.Vector3(0, 2, 0));      // compiles the simulation's shaders now, behind the loading screen

  function dispose() { sim.dispose(); skyRT.dispose(); skyMat.dispose(); material.dispose(); grids.forEach((g) => g.dispose()); }
  return { mesh, update, dispose, sim, params, uniforms, bakeSky, respec: () => { sim.dirty = true; } };
}
