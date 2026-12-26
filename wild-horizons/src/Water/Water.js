// Eau : lac Bluewater (réflexion plane optionnelle) et rivière Pine Creek (ruban suivant le lit).
import * as THREE from 'three';
import { GLOBALS, WH_PARS_FRAGMENT } from '../Lighting/WorldShading.js';

const VERT = /* glsl */`
attribute vec4 aFlow; // direction xz du courant, vitesse, profondeur au centre (rivière)
varying vec3 vWhWorld; varying vec4 vFlow; varying vec4 vRefl;
uniform mat4 uTexMatrix;
void main() {
  vec4 wp = modelMatrix * vec4(position, 1.0);
  vWhWorld = wp.xyz; vFlow = aFlow;
  vRefl = uTexMatrix * wp;
  gl_Position = projectionMatrix * viewMatrix * wp;
}`;

const FRAG = /* glsl */`
precision highp float;
${WH_PARS_FRAGMENT}
varying vec4 vFlow; varying vec4 vRefl;
uniform sampler2D tReflect; uniform sampler2D uField; uniform vec4 uTerrain; uniform vec4 uWhWind;
uniform vec3 uZenith; uniform vec3 uHorizon; uniform vec3 uLightColor; uniform vec4 uOpts; // réflexion plane active, rivière, intensité, sous l'eau
uniform vec3 uShallow; uniform vec3 uDeep;
float hN(vec2 p) { return texture2D(uWhNoise, p).r; }
vec2 ripple(vec2 p, float t, float amp) {
  // Deux nappes de bruit qui glissent en sens croisés : gradient par différences finies.
  const float e = 0.004;
  vec2 a = p * 0.045 + vec2(t * 0.011, t * 0.007), b = p * 0.13 - vec2(t * 0.017, -t * 0.012), c = p * 0.41 + vec2(-t * 0.031, t * 0.026);
  vec2 g = vec2(hN(a + vec2(e, 0.0)) - hN(a - vec2(e, 0.0)), hN(a + vec2(0.0, e)) - hN(a - vec2(0.0, e))) * 1.0;
  g += vec2(hN(b + vec2(e, 0.0)) - hN(b - vec2(e, 0.0)), hN(b + vec2(0.0, e)) - hN(b - vec2(0.0, e))) * 0.7;
  g += vec2(texture2D(uWhNoise, c + vec2(e, 0.0)).g - texture2D(uWhNoise, c - vec2(e, 0.0)).g, texture2D(uWhNoise, c + vec2(0.0, e)).g - texture2D(uWhNoise, c - vec2(0.0, e)).g) * 0.45;
  return g * amp;
}
float rainRings(vec2 p, float t) {
  float s = 0.0;
  for (int i = 0; i < 2; i++) {
    vec2 q = p * (i == 0 ? 1.7 : 2.9) + float(i) * 7.3; vec2 c = floor(q); vec2 f = fract(q) - 0.5;
    float h = fract(sin(dot(c, vec2(127.1, 311.7))) * 43758.5453);
    float ph = fract(t * (0.9 + h * 0.6) + h);
    float r = length(f - (vec2(h, fract(h * 57.0)) - 0.5) * 0.5);
    s += sin((r - ph * 0.45) * 60.0) * smoothstep(0.06, 0.0, abs(r - ph * 0.45)) * (1.0 - ph);
  }
  return s;
}
void main() {
  vec3 wp = vWhWorld;
  vec3 V = normalize(cameraPosition - wp);
  float dist = length(cameraPosition - wp);
  float t = uWhTime;
  bool river = uOpts.y > 0.5;
  float depth;
  vec2 fuv = (wp.xz + uTerrain.x) / (uTerrain.z * uTerrain.w) + 0.5 / uTerrain.z;
  if (river) depth = vFlow.w; else depth = wp.y - texture2D(uField, fuv).r;
  if (depth < -0.02) discard;
  float wind = uWhWind.z;
  float amp = (river ? 5.0 + vFlow.z * 9.0 : 2.2 + wind * 9.0) * mix(1.0, 0.35, smoothstep(60.0, 600.0, dist));
  vec2 p = river ? wp.xz - vFlow.xy * t * vFlow.z * 1.3 : wp.xz + uWhWind.xy * t * (0.25 + wind * 1.6);
  vec2 g = ripple(p, t * (river ? 2.2 : 1.0), amp);
  if (uWhWet.z > 0.02) g += vec2(rainRings(wp.xz, t), rainRings(wp.zx + 3.1, t)) * uWhWet.z * 0.5 * smoothstep(90.0, 10.0, dist);
  vec3 N = normalize(vec3(-g.x, 1.0, -g.y));
  if (uOpts.w > 0.5) N = -N;
  float ndv = clamp(dot(N, V), 0.0, 1.0);
  float F = 0.02 + 0.98 * pow(1.0 - ndv, 5.0);
  // Réflexion : image plane du monde si disponible, sinon ciel analytique.
  vec3 R = reflect(-V, N); R.y = abs(R.y);
  vec3 sky = mix(uHorizon, uZenith, pow(clamp(R.y, 0.0, 1.0), 0.45));
  vec3 refl = sky;
  if (uOpts.x > 0.5 && !river) {
    vec2 ruv = vRefl.xy / vRefl.w + N.xz * (0.035 + 0.5 / (1.0 + dist * 0.05));
    vec3 rc = texture2D(tReflect, clamp(ruv, 0.001, 0.999)).rgb;
    refl = rc;
  }
  // Reflet du soleil / de la lune.
  vec3 Hh = normalize(V + uWhSunDir);
  float spec = pow(max(dot(N, Hh), 0.0), 520.0) * 28.0 + pow(max(dot(N, Hh), 0.0), 60.0) * 0.12;
  vec3 sun = uLightColor * spec * whCloudShadow(wp);
  // Couleur de l'eau selon la profondeur.
  float k = 1.0 - exp(-max(depth, 0.0) * (river ? 1.4 : 0.55));
  vec3 body = mix(uShallow, uDeep, k) * (uHorizon * 0.9 + uLightColor * 0.14 * max(uWhSunDir.y, 0.0) + 0.012);
  vec3 col = mix(body, refl, F) + sun;
  float alpha = clamp(max(F, k * 0.94 + 0.06), 0.0, 1.0);
  // Écume : rivage et rapides.
  float fn = texture2D(uWhNoise, p * 0.9 + vec2(t * 0.05, -t * 0.03)).g * texture2D(uWhNoise, p * 0.31 - t * 0.02).r * 2.6;
  float foam = smoothstep(0.16, 0.0, depth) * smoothstep(0.35, 0.75, fn + 0.25) * 0.6;
  if (river) foam += smoothstep(0.03, 0.2, vFlow.z - 0.25) * smoothstep(0.45, 0.9, fn + vFlow.z * 0.5) * 0.9;
  col = mix(col, (uHorizon * 1.1 + uLightColor * 0.35) * 0.9, clamp(foam, 0.0, 1.0));
  alpha = max(alpha, clamp(foam, 0.0, 1.0));
  alpha *= smoothstep(-0.02, 0.05, depth);
  gl_FragColor = vec4(whApplyFog(col, wp), alpha);
}`;

export class Water {
  async init(game) {
    const world = game.world, env = game.env;
    this.uniforms = {
      ...GLOBALS, tReflect: { value: null }, uField: { value: world.fieldTex }, uTerrain: { value: new THREE.Vector4(world.half, world.size, world.res, world.cell) },
      uZenith: env.skyUniforms.uZenith, uHorizon: env.skyUniforms.uHorizon, uLightColor: { value: new THREE.Color() }, uOpts: { value: new THREE.Vector4(0, 0, 1, 0) },
      uShallow: { value: new THREE.Color(0.26, 0.34, 0.27) }, uDeep: { value: new THREE.Color(0.045, 0.11, 0.13) }, uTexMatrix: { value: new THREE.Matrix4() },
    };
    const mk = (river) => new THREE.ShaderMaterial({
      uniforms: { ...this.uniforms, uOpts: river ? { value: new THREE.Vector4(0, 1, 1, 0) } : this.uniforms.uOpts },
      vertexShader: VERT, fragmentShader: FRAG, transparent: true, depthWrite: false, side: THREE.DoubleSide, fog: false,
    });
    // Lac : un grand plan au niveau de l'eau (le relief le masque partout ailleurs).
    const lakeGeo = new THREE.PlaneGeometry(1150, 640, 8, 6); lakeGeo.rotateX(-Math.PI / 2);
    const n = lakeGeo.attributes.position.count;
    lakeGeo.setAttribute('aFlow', new THREE.BufferAttribute(new Float32Array(n * 4), 4));
    this.lake = new THREE.Mesh(lakeGeo, mk(false));
    this.lake.position.set(465, world.waterLevel, 215); this.lake.renderOrder = 5; this.lake.name = 'Lac'; this.lake.matrixAutoUpdate = false; this.lake.updateMatrix();
    game.scene.add(this.lake);
    // Rivière : ruban le long du lit, au niveau d'eau calculé à la génération.
    const pts = world.river.pts.filter((p, i) => !p.inLake || i <= world.river.mouthIndex + 6);
    const pos = [], flow = [], idx = [];
    const ACROSS = [-1.25, -0.6, 0, 0.6, 1.25];
    pts.forEach((p, i) => {
      const nx = -p.tz, nz = p.tx, speed = Math.min(1.2, 0.18 + p.slope * 5.5);
      for (const a of ACROSS) {
        pos.push(p.x + nx * p.hw * a, p.y + 0.02, p.z + nz * p.hw * a);
        const d = Math.abs(a); flow.push(p.tx, p.tz, speed, d >= 1.2 ? -0.03 : 0.22 + 0.85 * (1 - d * d));
      }
      if (i > 0) for (let j = 0; j < ACROSS.length - 1; j++) { const a = (i - 1) * ACROSS.length + j, b = a + 1, c = a + ACROSS.length, d = c + 1; idx.push(a, c, b, b, c, d); }
    });
    const rg = new THREE.BufferGeometry();
    rg.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); rg.setAttribute('aFlow', new THREE.Float32BufferAttribute(flow, 4)); rg.setIndex(idx);
    rg.computeBoundingSphere();
    this.river = new THREE.Mesh(rg, mk(true)); this.river.renderOrder = 5; this.river.name = 'Riviere';
    game.scene.add(this.river);
    // Réflexion plane.
    this.vcam = new THREE.PerspectiveCamera();
    this.vcam.layers.set(0);
    this._applyQuality(game);
    game.events.on('config:quality', () => this._applyQuality(game));
  }

  _applyQuality(game) {
    const size = game.quality.waterReflection;
    if (this.rt) { this.rt.dispose(); this.rt = null; }
    if (size) this.rt = new THREE.WebGLRenderTarget(size, Math.round(size * 0.6), { type: THREE.HalfFloatType, samples: 0, depthBuffer: true });
    this.uniforms.tReflect.value = this.rt ? this.rt.texture : null;
  }

  // Rendu de la réflexion (appelé avant le rendu principal).
  lateUpdate() {
    const game = this.game, env = game.env, cam = game.camera, level = game.world.waterLevel;
    this.uniforms.uLightColor.value.copy(env.sun.color).multiplyScalar(env.sun.intensity);
    const under = cam.position.y < level && game.world.isLake(cam.position.x, cam.position.z);
    this.uniforms.uOpts.value.w = under ? 1 : 0;
    this.underwater = under;
    const near = cam.position.x > -260 && cam.position.z > -330 && cam.position.z < 800;
    const active = !!this.rt && !under && near && cam.position.y < 420;
    this.uniforms.uOpts.value.x = active ? 1 : 0;
    if (!active) return;
    const v = this.vcam, r = game.renderer;
    cam.updateMatrixWorld();
    _pos.setFromMatrixPosition(cam.matrixWorld);
    _rot.extractRotation(cam.matrixWorld);
    _look.set(0, 0, -1).applyMatrix4(_rot).add(_pos);
    v.position.set(_pos.x, 2 * level - _pos.y, _pos.z);
    _tgt.set(_look.x, 2 * level - _look.y, _look.z);
    v.up.set(0, 1, 0).applyMatrix4(_rot); v.up.y *= -1;
    v.lookAt(_tgt);
    v.near = cam.near; v.far = cam.far; v.updateMatrixWorld(); v.matrixWorldInverse.copy(v.matrixWorld).invert();
    v.projectionMatrix.copy(cam.projectionMatrix);
    this.uniforms.uTexMatrix.value.set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1).multiply(v.projectionMatrix).multiply(v.matrixWorldInverse);
    // Plan de coupe oblique : rien sous la surface n'apparaît dans le reflet.
    _plane.set(_up, -level - 0.05).applyMatrix4(v.matrixWorldInverse);
    _clip.set(_plane.normal.x, _plane.normal.y, _plane.normal.z, _plane.constant);
    const pm = v.projectionMatrix, e = pm.elements;
    _q.set((Math.sign(_clip.x) + e[8]) / e[0], (Math.sign(_clip.y) + e[9]) / e[5], -1, (1 + e[10]) / e[14]);
    _clip.multiplyScalar(2 / _clip.dot(_q));
    e[2] = _clip.x; e[6] = _clip.y; e[10] = _clip.z + 1; e[14] = _clip.w;
    const lakeVis = this.lake.visible, riverVis = this.river.visible, auto = r.shadowMap.autoUpdate;
    this.lake.visible = false; this.river.visible = false; r.shadowMap.autoUpdate = false;
    game.events.emit('render:reflection', true);
    r.setRenderTarget(this.rt); r.clear(); r.render(game.scene, v); r.setRenderTarget(null);
    game.events.emit('render:reflection', false);
    this.lake.visible = lakeVis; this.river.visible = riverVis; r.shadowMap.autoUpdate = auto;
  }
}
const _pos = new THREE.Vector3(), _look = new THREE.Vector3(), _tgt = new THREE.Vector3(), _rot = new THREE.Matrix4(), _up = new THREE.Vector3(0, 1, 0);
const _plane = new THREE.Plane(), _clip = new THREE.Vector4(), _q = new THREE.Vector4();
