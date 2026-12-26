// Éclairage commun à tous les matériaux : brouillard atmosphérique avec hauteur,
// ombres de nuages, surfaces mouillées, neige. Les fragments de shader de three.js
// sont étendus une seule fois ; chaque matériau standard en profite automatiquement.
//
// Un matériau d'intérieur s'en exclut avec : material.defines = { WH_INDOOR: 1 }.
import * as THREE from 'three';

export const GLOBALS = {
  uWhSunDir: { value: new THREE.Vector3(0.4, 0.6, 0.3).normalize() },   // vers le soleil (ou la lune la nuit)
  uWhSunColor: { value: new THREE.Color(1, 0.95, 0.85) },               // couleur de diffusion du soleil dans la brume
  uWhFogColor: { value: new THREE.Color(0.6, 0.7, 0.8) },
  uWhFogParams: { value: new THREE.Vector4(0.00035, 0.012, 0, 1) },     // densité, décroissance avec l'altitude, altitude de base, opacité max
  uWhMist: { value: new THREE.Vector4(0, 6, 0.08, 0) },                 // brume au sol : densité, épaisseur (m), -, -
  uWhWet: { value: new THREE.Vector4(0, 0, 0, 0) },                     // humidité des surfaces, neige au sol, pluie, flaques
  uWhCloud: { value: new THREE.Vector4(0.4, 0, 0, 0.55) },              // couverture, décalage x, décalage z, force des ombres
  uWhWind: { value: new THREE.Vector4(1, 0, 0.3, 0) },                  // direction xz, force, temps
  uWhNoise: { value: null },                                            // texture de bruit répétable (RGBA)
  uWhTime: { value: 0 },
};

export function injectGlobals(shader) { for (const k in GLOBALS) shader.uniforms[k] = GLOBALS[k]; }

// Texture de bruit répétable : R, G = bruit de valeur à deux fréquences, B = bruit fin, A = cellules.
function makeNoiseTexture(size = 256) {
  const data = new Uint8Array(size * size * 4);
  const rnd = (seed) => { let a = seed >>> 0; return () => { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; };
  const layer = (period, seed) => {
    const r = rnd(seed), g = new Float32Array(period * period);
    for (let i = 0; i < g.length; i++) g[i] = r();
    return (x, y) => {
      const fx = (x / size) * period, fy = (y / size) * period;
      const x0 = Math.floor(fx) % period, y0 = Math.floor(fy) % period, x1 = (x0 + 1) % period, y1 = (y0 + 1) % period;
      let tx = fx - Math.floor(fx), ty = fy - Math.floor(fy); tx = tx * tx * (3 - 2 * tx); ty = ty * ty * (3 - 2 * ty);
      return (g[y0 * period + x0] * (1 - tx) + g[y0 * period + x1] * tx) * (1 - ty) + (g[y1 * period + x0] * (1 - tx) + g[y1 * period + x1] * tx) * ty;
    };
  };
  const fbm = (periods, seed) => { const ls = periods.map((p, i) => layer(p, seed + i * 17)); return (x, y) => { let v = 0, a = 0.5, s = 0; for (const l of ls) { v += l(x, y) * a; s += a; a *= 0.5; } return v / s; }; };
  const a = fbm([4, 8, 16, 32, 64], 11), b = fbm([8, 16, 32, 64, 128], 71), c = fbm([32, 64, 128], 131), d = fbm([2, 4, 8], 191);
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    const i = (y * size + x) * 4;
    data[i] = a(x, y) * 255; data[i + 1] = b(x, y) * 255; data[i + 2] = c(x, y) * 255; data[i + 3] = d(x, y) * 255;
  }
  const t = new THREE.DataTexture(data, size, size, THREE.RGBAFormat, THREE.UnsignedByteType);
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.needsUpdate = true;
  return t;
}

export const WH_PARS_FRAGMENT = /* glsl */`
uniform vec3 uWhSunDir; uniform vec3 uWhSunColor; uniform vec3 uWhFogColor; uniform vec4 uWhFogParams; uniform vec4 uWhMist;
uniform vec4 uWhWet; uniform vec4 uWhCloud; uniform sampler2D uWhNoise; uniform float uWhTime;
varying vec3 vWhWorld;
// Ombre portée des nuages au sol (1 = plein soleil).
float whCloudShadow(vec3 wp) {
  vec2 p = (wp.xz + uWhSunDir.xz / max(0.12, uWhSunDir.y) * (900.0 - wp.y)) * 0.00016 + uWhCloud.yz;
  float n = texture2D(uWhNoise, p).r * 0.62 + texture2D(uWhNoise, p * 3.1 + 0.37).g * 0.38;
  float c = smoothstep(1.0 - uWhCloud.x - 0.12, 1.0 - uWhCloud.x + 0.22, n);
  return 1.0 - c * uWhCloud.w;
}
// Brouillard : densité exponentielle décroissante avec l'altitude + brume au sol + diffusion vers le soleil.
vec3 whApplyFog(vec3 color, vec3 wp) {
  vec3 ray = wp - cameraPosition; float dist = length(ray); vec3 dir = ray / max(dist, 1e-4);
  float b = uWhFogParams.y;
  float h0 = cameraPosition.y - uWhFogParams.z;
  float t = b * ray.y;
  float integ = abs(t) > 1e-4 ? (1.0 - exp(-t)) / t : 1.0;
  float od = uWhFogParams.x * exp(-b * max(h0, -40.0)) * dist * integ;
  // Brume au sol (matin, pluie) : couche mince près de l'eau et des creux.
  float mh = uWhMist.y; float m0 = (cameraPosition.y - uWhFogParams.z) / mh; float mt = ray.y / mh;
  float minteg = abs(mt) > 1e-4 ? (1.0 - exp(-mt)) / mt : 1.0;
  od += uWhMist.x * exp(-max(m0, -3.0)) * dist * minteg;
  float f = (1.0 - exp(-od)) * uWhFogParams.w;
  float sun = max(dot(dir, uWhSunDir), 0.0);
  vec3 fc = uWhFogColor + uWhSunColor * (pow(sun, 8.0) * 0.55 + pow(sun, 64.0) * 0.6);
  return mix(color, fc, clamp(f, 0.0, 1.0));
}
`;

let installed = false;
export function installWorldShading() {
  if (installed) return;
  installed = true;
  GLOBALS.uWhNoise.value = makeNoiseTexture(256);
  const C = THREE.ShaderChunk;
  C.fog_pars_vertex = /* glsl */`
#ifdef USE_FOG
  varying float vFogDepth;
  varying vec3 vWhWorld;
#endif`;
  C.fog_vertex = /* glsl */`
#ifdef USE_FOG
  vFogDepth = - mvPosition.z;
  {
    vec4 whWp = vec4( transformed, 1.0 );
    #ifdef USE_INSTANCING
      whWp = instanceMatrix * whWp;
    #endif
    vWhWorld = ( modelMatrix * whWp ).xyz;
  }
#endif`;
  C.fog_pars_fragment = /* glsl */`
#ifdef USE_FOG
  uniform vec3 fogColor;
  varying float vFogDepth;
  #ifdef FOG_EXP2
    uniform float fogDensity;
  #else
    uniform float fogNear; uniform float fogFar;
  #endif
  ${WH_PARS_FRAGMENT}
#endif`;
  C.fog_fragment = /* glsl */`
#ifdef USE_FOG
  gl_FragColor.rgb = whApplyFog( gl_FragColor.rgb, vWhWorld );
#endif`;
  // Ombres de nuages : atténuent la lumière directe du soleil.
  C.lights_fragment_begin = C.lights_fragment_begin.replace(
    'getDirectionalLightInfo( directionalLight, directLight );',
    `getDirectionalLightInfo( directionalLight, directLight );
		#if defined( USE_FOG ) && ! defined( WH_INDOOR )
		directLight.color *= whCloudShadow( vWhWorld );
		#endif`);
  // Lumières d'intérieur (decay > 2) : presque sans effet sur les matériaux d'extérieur, pour ne pas traverser les murs.
  C.lights_fragment_begin = C.lights_fragment_begin.replace(
    'getPointLightInfo( pointLight, geometryPosition, directLight );',
    `getPointLightInfo( pointLight, geometryPosition, directLight );
		#ifndef WH_INDOOR
		if ( pointLight.decay > 2.001 ) directLight.color *= 0.07;
		#endif`);
  // Intérieurs : le ciel n'éclaire qu'à travers les ouvertures.
  C.lights_fragment_begin = C.lights_fragment_begin.replace(
    '#if defined( RE_IndirectSpecular )',
    `#if defined( WH_INDOOR ) && defined( RE_IndirectDiffuse )
	irradiance *= 0.42;
#endif
#if defined( RE_IndirectSpecular )`);
  C.lights_fragment_maps = C.lights_fragment_maps.replace(
    'iblIrradiance += getIBLIrradiance( geometryNormal );',
    `iblIrradiance += getIBLIrradiance( geometryNormal );
		#ifdef WH_INDOOR
		iblIrradiance *= 0.42;
		#endif`);
  C.lights_fragment_maps = C.lights_fragment_maps.replace(
    'radiance += getIBLRadiance( geometryViewDir, geometryNormal, material.roughness );',
    `radiance += getIBLRadiance( geometryViewDir, geometryNormal, material.roughness );
	#ifdef WH_INDOOR
	radiance *= 0.3;
	#endif`);
  // Surfaces mouillées et neige.
  C.lights_physical_fragment += /* glsl */`
#if defined( USE_FOG ) && ! defined( WH_INDOOR ) && ! defined( WH_NO_WEATHER )
{
  vec3 whN = normalize( ( vec4( normal, 0.0 ) * viewMatrix ).xyz );
  float whUp = smoothstep( 0.15, 0.75, whN.y );
  #ifndef WH_NO_WET
  float whWet = uWhWet.x * ( 0.35 + 0.65 * whUp );
  material.diffuseColor *= mix( 1.0, 0.58, whWet );
  material.roughness = mix( material.roughness, min( material.roughness, 0.22 ), whWet * 0.85 );
  #endif
  float whSn = texture2D( uWhNoise, vWhWorld.xz * 0.11 ).g;
  float whSnow = clamp( uWhWet.y * 1.6 - 0.25 + ( whSn - 0.5 ) * 0.5, 0.0, 1.0 ) * smoothstep( 0.3, 0.72, whN.y + ( whSn - 0.5 ) * 0.2 );
  #ifdef WH_SNOW_SCALE
  whSnow *= WH_SNOW_SCALE;
  #endif
  material.diffuseColor = mix( material.diffuseColor, vec3( 0.80, 0.84, 0.90 ), whSnow );
  material.roughness = mix( material.roughness, 0.82, whSnow );
  material.specularColor = mix( material.specularColor, vec3( 0.04 ), whSnow );
}
#endif`;
  // Tous les matériaux reçoivent les uniformes communs.
  THREE.Material.prototype.onBeforeCompile = function (shader) { injectGlobals(shader); };
}

// Vent : déplacement à appliquer aux sommets d'un végétal (GLSL, étape sommet).
// whWind(position monde de l'instance, hauteur relative 0..1, phase) -> décalage en xz et y.
export const WH_WIND_VERTEX = /* glsl */`
uniform vec4 uWhWind;
vec3 whWind(vec3 basePos, float h, float flutter, vec3 localPos) {
  float t = uWhWind.w; float s = uWhWind.z;
  float ph = basePos.x * 0.071 + basePos.z * 0.053;
  float gust = 0.6 + 0.4 * sin(t * 0.31 + ph * 0.6) + 0.25 * sin(t * 0.83 + ph * 1.7);
  float sway = (sin(t * 1.15 + ph) * 0.6 + sin(t * 2.3 + ph * 2.1) * 0.25 + 0.35) * gust;
  vec2 dir = uWhWind.xy;
  float bend = h * h * s * sway;
  vec3 off = vec3(dir.x * bend, -abs(bend) * 0.12 * h, dir.y * bend);
  float fl = flutter * s * (0.35 + 0.65 * gust);
  off += vec3(sin(t * 3.7 + localPos.y * 2.3 + localPos.x * 1.7 + ph), sin(t * 4.3 + localPos.x * 2.9 + localPos.z * 2.1) * 0.6, cos(t * 3.1 + localPos.z * 2.5 + localPos.y * 1.3 + ph)) * fl;
  return off;
}
`;
