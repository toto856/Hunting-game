// Herbe : touffes de brins instanciées sur une grille qui suit la caméra (deux anneaux :
// proche et dense, lointain et clairsemé). La hauteur du sol et la densité viennent
// des textures du monde ; vent, saison et neige sont calculés dans le shader.
import * as THREE from 'three';
import { GLOBALS, WH_PARS_FRAGMENT, WH_WIND_VERTEX } from '../Lighting/WorldShading.js';

const VERT = /* glsl */`
precision highp float;
attribute vec3 aOffset;   // position de la touffe dans la tuile (x, z) + graine
attribute vec4 aBlade;    // x largeur relative, y hauteur relative, z inclinaison, w orientation
uniform sampler2D uHeight; uniform sampler2D uBiome; uniform sampler2D uControl;
uniform vec4 uTerrain; uniform vec4 uRing; uniform vec4 uRing2; // rayon, hauteur de base, largeur, fondu proche ; rayon de touffe
uniform vec3 uCam; uniform vec4 uSeasonG;  // jaunissement, neige, hauteur saisonnière, -
uniform sampler2D uWhNoise;
${WH_WIND_VERTEX}
varying vec3 vWhWorld; varying vec3 vColorG; varying float vH; varying vec3 vN; varying float vFade;
float sampleH(vec2 xz) {
  vec2 f = clamp((xz + uTerrain.x) / uTerrain.w, vec2(0.0), vec2(uTerrain.z - 2.0)); vec2 i = floor(f); vec2 t = f - i; ivec2 p = ivec2(i);
  float a = texelFetch(uHeight, p, 0).r, b = texelFetch(uHeight, p + ivec2(1, 0), 0).r, c = texelFetch(uHeight, p + ivec2(0, 1), 0).r, d = texelFetch(uHeight, p + ivec2(1, 1), 0).r;
  return mix(mix(a, b, t.x), mix(c, d, t.x), t.y);
}
void main() {
  float R = uRing.x;
  vec2 tuft = mod(aOffset.xy - uCam.xz + R, 2.0 * R) - R + uCam.xz;
  float seed = aOffset.z;
  // Chaque instance est une touffe : les brins se répartissent autour de son centre.
  float bi = position.z;
  float h1 = fract(sin(dot(vec2(seed * 91.7 + 0.3, bi * 17.3 + 1.7), vec2(12.9898, 78.233))) * 43758.5453);
  float h2 = fract(h1 * 57.31 + bi * 0.37 + seed);
  float h3 = fract(h2 * 91.17 + seed * 3.1);
  float ang = aBlade.w + bi * 2.399 + h1 * 1.5;
  vec2 base = tuft + vec2(cos(ang), sin(ang)) * sqrt(h2) * uRing2.x * step(0.5, bi);
  vec2 guv = (base + uTerrain.x) / uTerrain.y;
  vec4 bio = texture2D(uBiome, guv);
  float dens = bio.r;
  // Plaques : l'herbe pousse par taches, plus rare sous les arbres.
  float patch_ = texture2D(uWhNoise, tuft * 0.021).g * 0.65 + texture2D(uWhNoise, tuft * 0.006 + 0.37).r * 0.6;
  float forestK = texture2D(uControl, guv).g;
  dens *= smoothstep(0.38, 0.78, patch_ + dens * 0.35) * (1.0 - 0.7 * smoothstep(0.35, 0.85, forestK));
  float dist = distance(base, uCam.xz);
  float fade = (1.0 - smoothstep(R * 0.72, R * 0.98, dist)) * smoothstep(uRing.w * 0.6, uRing.w, dist + 0.001);
  // Éclaircissement : les touffes dont la graine dépasse la densité disparaissent.
  float keep = step(seed * 0.92, dens * 1.5) * step(0.03, dens);
  float hgt = uRing.y * (0.5 + 1.2 * dens) * (0.6 + 0.8 * patch_) * aBlade.y * (0.55 + 0.8 * h3) * uSeasonG.z * fade * keep;
  float y0 = sampleH(base);
  if (y0 < 0.06) hgt = 0.0;
  float face = ang + 1.3 + h2 * 3.0;
  float ca = cos(face), sa = sin(face);
  vec3 p = position;
  float t = p.y;                       // 0 à la base, 1 à la pointe
  float w = p.x * uRing.z * aBlade.x * (0.7 + 0.6 * h1) * (1.0 + dist * 0.045);
  float lean = (aBlade.z + (h1 - 0.5) * 1.6) * t * t * 0.5;
  vec3 local = vec3(w * ca + lean * sa, t * hgt, -w * sa + lean * ca);
  vec3 wp = vec3(base.x, y0, base.y) + local;
  wp += whWind(vec3(tuft.x, 0.0, tuft.y), t, 0.0, p) * hgt * 1.7;
  vWhWorld = wp; vH = t; vFade = fade * keep;
  // Normale : mélange entre le brin et la verticale, pour un éclairage doux et cohérent avec le sol.
  vN = normalize(vec3(sa * 0.35 + lean * sa, 1.0, ca * 0.35 + lean * ca));
  float n = texture2D(uWhNoise, base * 0.013).r, n2 = texture2D(uWhNoise, base * 0.09 + 0.3).g;
  vec3 green = mix(vec3(0.06, 0.105, 0.024), vec3(0.12, 0.185, 0.045), n);
  vec3 dry = mix(vec3(0.20, 0.17, 0.07), vec3(0.30, 0.25, 0.11), n2);
  vColorG = mix(green, dry, clamp(uSeasonG.x * (0.55 + n2 * 0.9) + (h3 - 0.5) * 0.3, 0.0, 1.0));
  vColorG *= 0.8 + 0.4 * h1;
  gl_Position = projectionMatrix * viewMatrix * vec4(wp, 1.0);
}`;

const FRAG = /* glsl */`
precision highp float;
${WH_PARS_FRAGMENT}
uniform vec3 uLight; uniform vec3 uAmbient; uniform vec3 uGroundAmb; uniform vec4 uSeasonG;
uniform sampler2D uShadow; uniform mat4 uShadowMatrix; uniform vec2 uShadowOn;
varying vec3 vColorG; varying float vH; varying vec3 vN; varying float vFade;
float shadowAt(vec3 wp) {
  if (uShadowOn.x < 0.5) return 1.0;
  vec4 sc = uShadowMatrix * vec4(wp, 1.0); sc.xyz /= sc.w;
  if (sc.x < 0.0 || sc.x > 1.0 || sc.y < 0.0 || sc.y > 1.0 || sc.z > 1.0) return 1.0;
  float s = 0.0; float tx = uShadowOn.y;
  for (int i = 0; i < 4; i++) {
    vec2 o = vec2(float(i & 1) - 0.5, float(i >> 1) - 0.5) * tx * 1.5;
    vec4 pk = texture2D(uShadow, sc.xy + o);
    float d = dot(pk, vec4(0.99609375, 0.0038909912, 0.0000151992, 0.0000000596));
    s += step(sc.z - 0.0012, d);
  }
  return s * 0.25;
}
void main() {
  if (vFade < 0.01) discard;
  vec3 N = normalize(vN);
  float ndl = clamp(dot(N, uWhSunDir) * 0.6 + 0.4, 0.0, 1.0);
  float sh = shadowAt(vWhWorld) * whCloudShadow(vWhWorld);
  vec3 V = normalize(cameraPosition - vWhWorld);
  float back = pow(clamp(dot(V, -uWhSunDir), 0.0, 1.0), 3.0) * vH * 0.6;
  float ao = mix(0.55, 1.0, vH);
  vec3 col = vColorG * (0.75 + 0.5 * vH);
  float snow = clamp(uSeasonG.y * 1.5 - 0.3, 0.0, 1.0) * smoothstep(0.25, 0.9, vH + 0.2);
  col = mix(col, vec3(0.80, 0.84, 0.90), snow);
  col *= mix(1.0, 0.7, uWhWet.x);
  vec3 lit = col * (uLight * (ndl + back * 0.8) * sh * 0.32 + mix(uGroundAmb, uAmbient, 0.35 + 0.65 * vH) * ao);
  float spec = pow(clamp(dot(reflect(-uWhSunDir, N), V), 0.0, 1.0), 12.0) * vH * (0.05 + uWhWet.x * 0.25);
  lit += uLight * spec * sh * 0.3;
  gl_FragColor = vec4(whApplyFog(lit, vWhWorld), 1.0);
}`;

// Géométrie d'une touffe : plusieurs brins effilés (x = demi-largeur, y = hauteur 0..1).
function tuftGeometry(blades, segments) {
  const pos = [], idx = [];
  for (let b = 0; b < blades; b++) {
    const base = pos.length / 3;
    for (let s = 0; s <= segments; s++) {
      const t = s / segments, w = (1 - t * t) * 0.5;
      if (s === segments) pos.push(0, 1, b); else pos.push(-w, t, b, w, t, b);
    }
    for (let s = 0; s < segments - 1; s++) { const a = base + s * 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
    const a = base + (segments - 1) * 2; idx.push(a, a + 1, a + 2);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx);
  return g;
}

export class Grass {
  async init(game) {
    this.rings = [];
    this.uniformsShared = {
      ...GLOBALS, uHeight: { value: game.world.heightTex }, uBiome: { value: game.world.biomeTex }, uControl: { value: game.world.controlTex },
      uTerrain: { value: new THREE.Vector4(game.world.half, game.world.size, game.world.res, game.world.cell) }, uCam: { value: new THREE.Vector3() },
      uSeasonG: { value: new THREE.Vector4(0.3, 0, 1, 0) }, uLight: { value: new THREE.Color() }, uAmbient: { value: new THREE.Color() }, uGroundAmb: { value: new THREE.Color() },
      uShadow: { value: null }, uShadowMatrix: { value: new THREE.Matrix4() }, uShadowOn: { value: new THREE.Vector2(0, 0) },
    };
    this._build(game);
    game.events.on('config:quality', () => this._build(game));
  }

  _build(game) {
    for (const r of this.rings) { game.scene.remove(r.mesh); r.mesh.geometry.dispose(); r.mesh.material.dispose(); }
    this.rings = [];
    const q = game.quality;
    if (!q.grassCount) return;
    const mk = (radius, count, bladeH, bladeW, near, segments, blades, clump) => {
      const tuft = tuftGeometry(blades, segments);
      const geo = new THREE.InstancedBufferGeometry();
      geo.index = tuft.index; geo.setAttribute('position', tuft.attributes.position);
      const off = new Float32Array(count * 3), bl = new Float32Array(count * 4);
      // Grille perturbée : couverture régulière sans alignements visibles.
      const side = Math.ceil(Math.sqrt(count)), cell = (radius * 2) / side;
      let seed = 12345 + count; const rnd = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; };
      for (let i = 0; i < count; i++) {
        const gx = i % side, gz = Math.floor(i / side);
        off[i * 3] = (gx + rnd()) * cell; off[i * 3 + 1] = (gz + rnd()) * cell; off[i * 3 + 2] = rnd();
        bl[i * 4] = 0.7 + rnd() * 0.7; bl[i * 4 + 1] = 0.55 + rnd() * 0.9; bl[i * 4 + 2] = (rnd() - 0.5) * 1.6; bl[i * 4 + 3] = rnd() * 6.283;
      }
      geo.setAttribute('aOffset', new THREE.InstancedBufferAttribute(off, 3)); geo.setAttribute('aBlade', new THREE.InstancedBufferAttribute(bl, 4));
      geo.instanceCount = count;
      const mat = new THREE.ShaderMaterial({ uniforms: { ...this.uniformsShared, uRing: { value: new THREE.Vector4(radius, bladeH, bladeW, near) }, uRing2: { value: new THREE.Vector4(clump, 0, 0, 0) } }, vertexShader: VERT, fragmentShader: FRAG, side: THREE.DoubleSide, fog: false });
      const mesh = new THREE.Mesh(geo, mat);
      mesh.frustumCulled = false; mesh.castShadow = false; mesh.receiveShadow = false; mesh.layers.set(1); mesh.name = 'Herbe'; mesh.matrixAutoUpdate = false;
      game.scene.add(mesh);
      this.rings.push({ mesh, radius });
    };
    const nearR = Math.min(22, q.grassRadius * 0.45);
    mk(nearR, Math.floor(q.grassCount * 0.6), 0.36, 0.018, 0, 2, 6, 0.17);
    mk(q.grassRadius, Math.floor(q.grassCount * 0.4), 0.42, 0.04, nearR * 0.8, 1, 4, 0.36);
  }

  setSeason(yellow, snow, height) { this.uniformsShared.uSeasonG.value.set(yellow, snow, height, 0); }

  update() {
    const game = this.game, env = game.env, u = this.uniformsShared;
    u.uCam.value.copy(game.camera.position);
    u.uLight.value.copy(env.sun.color).multiplyScalar(env.sun.intensity);
    const sky = env.skyUniforms;
    u.uAmbient.value.copy(sky.uZenith.value).lerp(sky.uHorizon.value, 0.5).multiplyScalar(1.05);
    u.uGroundAmb.value.copy(sky.uHorizon.value).multiplyScalar(0.62);
    u.uSeasonG.value.y = env.snowCover;
    const sh = env.sun.shadow;
    if (env.sun.castShadow && sh.map) { u.uShadow.value = sh.map.texture; u.uShadowMatrix.value.copy(sh.matrix); u.uShadowOn.value.set(1, 1 / sh.mapSize.x); }
    else u.uShadowOn.value.x = 0;
  }
}
