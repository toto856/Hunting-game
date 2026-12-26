// Post-traitement : rendu HDR anticrénelé, halo discret, rayons de soleil, courbe tonale AgX,
// étalonnage, vignette, grain. Sert aussi les captures (mode photo) et les effets d'écran
// (jumelles, appareil photo, sous l'eau).
import * as THREE from 'three';

const FS_VERT = /* glsl */`varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`;

const DOWN_FRAG = /* glsl */`
precision highp float; varying vec2 vUv; uniform sampler2D tMap; uniform vec2 uTexel; uniform float uThreshold;
void main() {
  vec3 c = texture2D(tMap, vUv).rgb * 0.5;
  c += texture2D(tMap, vUv + uTexel * vec2(-1.0, -1.0)).rgb * 0.125; c += texture2D(tMap, vUv + uTexel * vec2(1.0, -1.0)).rgb * 0.125;
  c += texture2D(tMap, vUv + uTexel * vec2(-1.0, 1.0)).rgb * 0.125; c += texture2D(tMap, vUv + uTexel * vec2(1.0, 1.0)).rgb * 0.125;
  if (uThreshold > 0.0) { float l = max(c.r, max(c.g, c.b)); c *= smoothstep(uThreshold, uThreshold * 2.2, l); c = min(c, vec3(24.0)); }
  gl_FragColor = vec4(c, 1.0);
}`;
const UP_FRAG = /* glsl */`
precision highp float; varying vec2 vUv; uniform sampler2D tMap; uniform sampler2D tAdd; uniform vec2 uTexel; uniform float uMix;
void main() {
  vec3 c = texture2D(tMap, vUv + uTexel * vec2(-1.0, -1.0)).rgb + texture2D(tMap, vUv + uTexel * vec2(1.0, -1.0)).rgb + texture2D(tMap, vUv + uTexel * vec2(-1.0, 1.0)).rgb + texture2D(tMap, vUv + uTexel * vec2(1.0, 1.0)).rgb;
  gl_FragColor = vec4(c * 0.25 * uMix + texture2D(tAdd, vUv).rgb, 1.0);
}`;
const FINAL_FRAG = /* glsl */`
precision highp float; varying vec2 vUv;
uniform sampler2D tScene; uniform sampler2D tBloom; uniform sampler2D tDepth;
uniform float uBloom; uniform float uTime; uniform float uGrain; uniform float uVignette; uniform float uSaturation; uniform float uContrast;
uniform vec3 uTint; uniform vec4 uSunScreen; // xy position écran, z intensité, w visible
uniform vec3 uSunColor; uniform vec4 uMask;  // x type de masque (0 aucun, 1 jumelles, 2 viseur), y ouverture, z flou de bord, w sous l'eau
uniform float uFade; uniform vec2 uAspect; uniform float uDamage;
#include <tonemapping_pars_fragment>
float hash(vec2 p) { vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
void main() {
  vec2 uv = vUv;
  if (uMask.w > 0.0) uv += vec2(sin(uv.y * 34.0 + uTime * 2.1), cos(uv.x * 29.0 + uTime * 1.7)) * 0.0035 * uMask.w;
  vec3 col = texture2D(tScene, uv).rgb;
  col += texture2D(tBloom, uv).rgb * uBloom;
  // Rayons de soleil : accumulation radiale du ciel dégagé vers le soleil.
  if (uSunScreen.z > 0.001) {
    vec2 delta = (uSunScreen.xy - uv) / 24.0 * 0.85;
    vec2 p = uv; float acc = 0.0; float w = 1.0;
    float jitter = hash(gl_FragCoord.xy + uTime);
    p += delta * jitter;
    for (int i = 0; i < 24; i++) {
      float d = texture2D(tDepth, p).r;
      vec2 q = (p - uSunScreen.xy) * uAspect;
      acc += step(0.9999999, d) * w * smoothstep(0.75, 0.0, length(q));
      w *= 0.955; p += delta;
    }
    col += uSunColor * acc / 24.0 * uSunScreen.z;
  }
  if (uMask.w > 0.0) col = mix(col, col * vec3(0.32, 0.55, 0.62) + vec3(0.0, 0.012, 0.018), uMask.w * 0.85);
  col = AgXToneMapping(col);
  // Étalonnage : contraste et saturation mesurés, teinte d'ambiance légère.
  col = clamp((col - 0.5) * uContrast + 0.5, 0.0, 1.0);
  float l = dot(col, vec3(0.2126, 0.7152, 0.0722));
  col = mix(vec3(l), col, uSaturation) * uTint;
  vec2 c = (vUv - 0.5) * uAspect;
  float r = length(c);
  col *= 1.0 - uVignette * smoothstep(0.42, 1.05, r);
  if (uMask.x > 0.5) {
    float m;
    if (uMask.x < 1.5) { // jumelles : deux cercles qui se chevauchent
      float a = length(c - vec2(-0.2, 0.0)), b = length(c - vec2(0.2, 0.0));
      m = smoothstep(uMask.y, uMask.y - uMask.z, min(a, b));
    } else m = smoothstep(uMask.y, uMask.y - uMask.z, r);
    col *= m;
  }
  col = mix(col, vec3(0.35, 0.02, 0.02), uDamage * smoothstep(0.25, 0.9, r));
  col += (hash(gl_FragCoord.xy + fract(uTime) * 91.0) - 0.5) * uGrain;
  col *= uFade;
  gl_FragColor = vec4(col, 1.0);
  #include <colorspace_fragment>
}`;

export class PostFX {
  async init(game) {
    this.game = game;
    const r = game.renderer;
    this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2));
    this.quad.frustumCulled = false;
    this.qscene = new THREE.Scene(); this.qscene.add(this.quad);
    this.qcam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    this.down = new THREE.ShaderMaterial({ uniforms: { tMap: { value: null }, uTexel: { value: new THREE.Vector2() }, uThreshold: { value: 0 } }, vertexShader: FS_VERT, fragmentShader: DOWN_FRAG, depthTest: false, depthWrite: false });
    this.up = new THREE.ShaderMaterial({ uniforms: { tMap: { value: null }, tAdd: { value: null }, uTexel: { value: new THREE.Vector2() }, uMix: { value: 1 } }, vertexShader: FS_VERT, fragmentShader: UP_FRAG, depthTest: false, depthWrite: false });
    this.final = new THREE.ShaderMaterial({
      uniforms: {
        tScene: { value: null }, tBloom: { value: null }, tDepth: { value: null }, uBloom: { value: 0.045 }, uTime: { value: 0 }, uGrain: { value: 0.012 }, uVignette: { value: 0.28 },
        uSaturation: { value: 1.12 }, uContrast: { value: 1.07 }, uTint: { value: new THREE.Color(1, 1, 1) }, uSunScreen: { value: new THREE.Vector4() }, uSunColor: { value: new THREE.Color() },
        uMask: { value: new THREE.Vector4() }, uFade: { value: 1 }, uAspect: { value: new THREE.Vector2(1, 1) }, uDamage: { value: 0 },
      }, vertexShader: FS_VERT, fragmentShader: FINAL_FRAG, depthTest: false, depthWrite: false,
    });
    this.fade = 1; this.fadeTarget = 1; this.fadeSpeed = 1.5;
    this.mask = 0; this.maskAperture = 0.46; this.underwater = 0; this.damage = 0;
    this._build();
    game.events.on('game:resize', () => this._build());
    game.events.on('config:quality', () => this._build());
    game.pipeline = this;
  }

  _build() {
    const game = this.game, r = game.renderer;
    const size = r.getDrawingBufferSize(new THREE.Vector2());
    const w = Math.max(8, size.x), h = Math.max(8, size.y);
    if (this.rt) { this.rt.dispose(); this.rt.depthTexture && this.rt.depthTexture.dispose(); for (const t of this.mips) t.dispose(); }
    const samples = Math.min(game.quality.msaa, r.capabilities.maxSamples || 0);
    const depth = new THREE.DepthTexture(w, h); depth.type = THREE.UnsignedIntType; depth.minFilter = depth.magFilter = THREE.NearestFilter;
    this.rt = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, samples, depthBuffer: true, depthTexture: depth, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
    this.mips = [];
    let mw = w, mh = h;
    for (let i = 0; i < 5; i++) {
      mw = Math.max(2, mw >> 1); mh = Math.max(2, mh >> 1);
      this.mips.push(new THREE.WebGLRenderTarget(mw, mh, { type: THREE.HalfFloatType, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter }));
    }
    this.final.uniforms.uAspect.value.set(w / h, 1);
  }

  _pass(mat, target) { this.quad.material = mat; this.game.renderer.setRenderTarget(target); this.game.renderer.render(this.qscene, this.qcam); }

  fadeTo(v, speed = 1.5) { this.fadeTarget = v; this.fadeSpeed = speed; }
  // Fondu au noir, action, retour (repos, entrée dans un véhicule, voyage rapide…).
  async blink(action, speed = 2.2) {
    this.fadeTo(0, speed);
    await new Promise((res) => setTimeout(res, 1000 / speed + 60));
    try { await action(); } finally { this.fadeTo(1, speed); }
  }

  render(dt) {
    const game = this.game, r = game.renderer, env = game.env, q = game.quality;
    this.fade += Math.sign(this.fadeTarget - this.fade) * Math.min(Math.abs(this.fadeTarget - this.fade), dt * this.fadeSpeed);
    r.setRenderTarget(this.rt);
    r.render(game.scene, game.camera);
    const u = this.final.uniforms;
    u.tScene.value = this.rt.texture; u.tDepth.value = this.rt.depthTexture;
    if (q.bloom) {
      let src = this.rt.texture, sw = this.rt.width, sh = this.rt.height;
      for (let i = 0; i < this.mips.length; i++) {
        this.down.uniforms.tMap.value = src; this.down.uniforms.uTexel.value.set(1 / sw, 1 / sh); this.down.uniforms.uThreshold.value = i === 0 ? 1.15 : 0;
        this._pass(this.down, this.mips[i]); src = this.mips[i].texture; sw = this.mips[i].width; sh = this.mips[i].height;
      }
      // Remontée : chaque niveau s'ajoute au précédent (rendu dans le niveau supérieur par mélange additif).
      this.up.blending = THREE.AdditiveBlending; this.up.transparent = true;
      for (let i = this.mips.length - 1; i > 0; i--) {
        this.up.uniforms.tMap.value = this.mips[i].texture; this.up.uniforms.tAdd.value = null; this.up.uniforms.uTexel.value.set(1 / this.mips[i].width, 1 / this.mips[i].height); this.up.uniforms.uMix.value = 0.85;
        const prev = r.autoClear; r.autoClear = false; this._pass(this.up, this.mips[i - 1]); r.autoClear = prev;
      }
      u.tBloom.value = this.mips[0].texture; u.uBloom.value = 0.05;
    } else { u.tBloom.value = null; u.uBloom.value = 0; }
    // Rayons : position du soleil à l'écran.
    let rays = 0;
    if (q.godRays && env) {
      _v.copy(env.lightDir).multiplyScalar(1000).add(game.camera.position).project(game.camera);
      const facing = _f.set(0, 0, -1).applyQuaternion(game.camera.quaternion).dot(env.lightDir);
      if (_v.z < 1 && facing > 0.2) {
        rays = (0.2 + env.fogAmount * 0.9 + env.mist * 0.35) * Math.min(1, (facing - 0.2) * 2.5) * (env.isNight ? 0.25 : 1) * Math.min(1, env.sun.intensity / 2 + 0.1);
        u.uSunScreen.value.set(_v.x * 0.5 + 0.5, _v.y * 0.5 + 0.5, rays, 1);
        u.uSunColor.value.copy(env.sun.color).multiplyScalar(0.55);
      }
    }
    if (!rays) u.uSunScreen.value.z = 0;
    u.uTime.value = game.time; u.uGrain.value = q.grain ? 0.014 : 0; u.uFade.value = this.fade;
    u.uMask.value.set(this.mask, this.maskAperture, 0.03, this.underwater);
    u.uDamage.value = this.damage;
    if (env) {
      // Teinte d'ambiance : légèrement chaude au lever/coucher, froide la nuit et par temps de neige.
      const warm = env.dayFactor * (1 - Math.min(1, Math.abs(env.sunDir.y) * 4)) * (1 - env.cloudDark);
      u.uTint.value.setRGB(1 + warm * 0.035 - env.night * 0.05, 1 + warm * 0.005 - env.night * 0.01, 1 - warm * 0.04 + env.night * 0.07);
      u.uSaturation.value = 1.12 - env.cloudDark * 0.18 - env.night * 0.22;
    }
    this._pass(this.final, null);
  }

  // Capture de l'image courante (mode photo, miniatures de sauvegarde). Retourne une URL de données JPEG.
  capture(width = 640, quality = 0.82) {
    const game = this.game, r = game.renderer;
    this.render(0);
    const src = r.domElement, h = Math.round(width * src.height / src.width);
    const c = document.createElement('canvas'); c.width = width; c.height = h;
    c.getContext('2d').drawImage(src, 0, 0, width, h);
    return c.toDataURL('image/jpeg', quality);
  }
}
const _v = new THREE.Vector3(), _f = new THREE.Vector3();
