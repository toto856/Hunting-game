// Environnement : heure, date, saison, soleil et lune, ciel, lumière ambiante, ombres.
import * as THREE from 'three';
import { GLOBALS, installWorldShading } from './WorldShading.js';
import { clamp, lerp, smoothstep, saturate } from '../Core/MathUtil.js';

export const SEASONS = ['printemps', 'été', 'automne', 'hiver'];
export const MONTHS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre'];
const LAT = 46 * Math.PI / 180;
const CLOUD_ALT = 900;

const SKY_VERT = /* glsl */`
varying vec3 vDir;
void main() {
  vDir = normalize(position);
  vec4 p = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.0);
  gl_Position = p.xyww;
}`;

const SKY_FRAG = /* glsl */`
precision highp float;
varying vec3 vDir;
uniform vec3 uSun; uniform vec3 uMoon; uniform vec3 uSunCol; uniform vec3 uZenith; uniform vec3 uHorizon; uniform vec3 uGlow; uniform vec3 uGround;
uniform vec4 uCloud;   // couverture, décalage x, décalage z, assombrissement
uniform vec4 uParams;  // nuit (0..1), temps, altitude caméra, phase de lune
uniform vec3 uCamXZ;   // position caméra x, z, intensité des étoiles
uniform vec3 uFogSun;
uniform sampler2D uNoise;
float hash13(vec3 p) { p = fract(p * 0.1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
vec3 stars(vec3 d, float t) {
  vec3 col = vec3(0.0);
  for (int i = 0; i < 2; i++) {
    float sc = i == 0 ? 190.0 : 95.0;
    vec3 p = d * sc; vec3 c = floor(p); vec3 f = fract(p) - 0.5;
    float h = hash13(c + float(i) * 17.0);
    if (h > 0.975) {
      vec3 o = vec3(hash13(c + 3.1), hash13(c + 7.7), hash13(c + 11.3)) - 0.5;
      float r = length(f - o * 0.6);
      float mag = (h - 0.975) * 40.0; mag = mag * mag * (i == 0 ? 1.0 : 2.6);
      float tw = 0.75 + 0.25 * sin(t * (2.0 + h * 9.0) + h * 100.0);
      vec3 tint = mix(vec3(1.0, 0.86, 0.72), vec3(0.74, 0.84, 1.0), hash13(c + 5.5));
      col += tint * mag * tw * smoothstep(0.11, 0.0, r);
    }
  }
  return col;
}
float cloudDensity(vec2 p, float cover) {
  float n = texture2D(uNoise, p).r * 0.62 + texture2D(uNoise, p * 3.1 + 0.37).g * 0.38;
  float d = smoothstep(1.0 - cover - 0.12, 1.0 - cover + 0.22, n);
  float detail = texture2D(uNoise, p * 9.0 + 0.11).b;
  return clamp(d * (0.72 + 0.56 * detail) - (1.0 - d) * detail * 0.25, 0.0, 1.0);
}
void main() {
  vec3 d = normalize(vDir);
  float night = uParams.x;
  float h = max(d.y, 0.0);
  float mu = dot(d, uSun);
  // Dégradé atmosphérique.
  vec3 sky = mix(uHorizon, uZenith, pow(h, 0.42));
  sky += uGlow * pow(1.0 - h, 5.0) * (0.25 + 0.75 * pow(max(mu * 0.5 + 0.5, 0.0), 3.0));
  float mus = max(mu, 0.0);
  sky += uFogSun * (pow(mus, 8.0) * 0.55 + pow(mus, 64.0) * 0.6) * (1.0 - h * 0.5);
  // Étoiles et voie lactée.
  if (night > 0.02 && d.y > -0.05) {
    float ang = uParams.y * 0.00007;
    mat2 rot = mat2(cos(ang), -sin(ang), sin(ang), cos(ang));
    vec3 sd = d; sd.xy = rot * sd.xy; sd.yz = mat2(0.82, -0.57, 0.57, 0.82) * sd.yz;
    vec3 st = stars(sd, uParams.y);
    float band = exp(-pow(dot(sd, normalize(vec3(0.35, 0.2, 0.9))), 2.0) * 14.0);
    float mw = texture2D(uNoise, sd.xz * 1.3 + sd.y).r * texture2D(uNoise, sd.zy * 3.7).g;
    st += vec3(0.55, 0.62, 0.8) * band * mw * 0.5;
    sky += st * night * uCamXZ.z * smoothstep(-0.02, 0.2, d.y);
  }
  // Lune (éclairée par le vrai soleil : la phase est exacte).
  float mm = dot(d, uMoon);
  float moonR = 0.0093;
  if (mm > cos(moonR * 1.05)) {
    vec3 up = abs(uMoon.y) > 0.95 ? vec3(1.0, 0.0, 0.0) : vec3(0.0, 1.0, 0.0);
    vec3 mx = normalize(cross(up, uMoon)), my = cross(uMoon, mx);
    vec2 q = vec2(dot(d, mx), dot(d, my)) / sin(moonR);
    float r2 = dot(q, q);
    if (r2 < 1.0) {
      vec3 n = normalize(q.x * mx + q.y * my - sqrt(1.0 - r2) * uMoon);
      float lit = smoothstep(-0.05, 0.25, dot(n, uSun));
      float maria = texture2D(uNoise, q * 0.21 + 0.3).r * 0.5 + texture2D(uNoise, q * 0.9).g * 0.2;
      vec3 mc = vec3(0.95, 0.93, 0.86) * (0.55 + 0.6 * maria) * (lit * 2.2 + 0.015);
      sky = mix(sky, mc * (0.25 + 0.75 * smoothstep(-0.1, 0.25, uMoon.y)), smoothstep(1.0, 0.92, r2));
    }
  }
  sky += vec3(0.5, 0.56, 0.7) * pow(max(mm, 0.0), 300.0) * 0.12 * night;
  // Disque solaire.
  float sunDisc = smoothstep(0.99986, 0.99993, mu);
  vec3 sunL = uSunCol * sunDisc * 60.0;
  // Nuages : couche projetée, éclairée du côté du soleil.
  float cov = uCloud.x;
  vec3 col = sky;
  if (d.y > 0.004 && cov > 0.01) {
    float tt = (${CLOUD_ALT}.0 - uParams.z) / d.y;
    vec2 wp = uCamXZ.xy + d.xz * tt;
    vec2 p = wp * 0.00016 + uCloud.yz;
    float dens = cloudDensity(p, cov);
    // Voile de cirrus en altitude.
    float cir = texture2D(uNoise, wp * 0.000035 + uCloud.yz * 0.3).g * texture2D(uNoise, wp * 0.00011 + 0.5).r;
    cir = smoothstep(0.3, 0.75, cir * 2.2) * 0.35 * smoothstep(0.0, 0.5, cov + 0.25);
    vec3 ldir = uSun.y > -0.05 ? uSun : uMoon;
    float sh = cloudDensity(p + ldir.xz * 0.012, cov);
    float lightK = clamp(1.0 - sh * 0.75 + (1.0 - dens) * 0.35, 0.0, 1.0);
    vec3 base = mix(uHorizon, uZenith, 0.35) * 0.55 + uGround * 0.08;
    vec3 lit = uSunCol * (1.05 - uCloud.w * 0.6) + uZenith * 0.5;
    vec3 cc = mix(base * (1.0 - uCloud.w * 0.55), lit, lightK * (1.0 - uCloud.w * 0.7));
    cc += uSunCol * pow(mus, 10.0) * (1.0 - dens) * 1.4;         // liseré argenté
    cc = mix(cc, mix(uHorizon, uZenith, 0.2) + night * vec3(0.012, 0.014, 0.02), night * 0.82);
    float fade = exp(-tt * 0.00004);
    float a = dens * fade;
    col = mix(col, cc, a);
    col = mix(col, vec3(0.9, 0.92, 0.96) * (uSunCol * 0.5 + uZenith * 0.6), cir * fade * (1.0 - a) * (1.0 - night * 0.8));
    sunL *= (1.0 - dens) * (1.0 - dens);
  }
  col += sunL;
  // Sous l'horizon : brume puis sol (utile aux reflets et à l'éclairage ambiant).
  if (d.y < 0.0) col = mix(uHorizon + uFogSun * (pow(mus, 8.0) * 0.55), uGround, smoothstep(0.0, -0.25, d.y));
  gl_FragColor = vec4(max(col, 0.0), 1.0);
}`;

export class Environment {
  constructor() {
    this.time = 6.25;      // heure du jour (0–24)
    this.day = 255;        // jour de l'année (0–359), 12 mois de 30 jours
    this.year = 1;
    this.timeScale = 30;   // minutes de jeu par minute réelle
    this.paused = false;
    // Écrits par la météo (Weather) ; valeurs par défaut pour fonctionner sans elle.
    this.cloudCover = 0.35; this.cloudDark = 0.1; this.fogAmount = 0.15; this.mist = 0.5; this.rain = 0; this.snowfall = 0;
    this.wetness = 0; this.snowCover = 0; this.puddles = 0; this.temperature = 8; this.humidity = 0.6; this.pressure = 1018;
    this.wind = { dir: 0.6, strength: 0.25, x: 0.82, z: 0.56 };
    this.lightning = 0;
    // Dérivés.
    this.sunDir = new THREE.Vector3(); this.moonDir = new THREE.Vector3(); this.lightDir = new THREE.Vector3();
    this.sunColor = new THREE.Color(); this.dayFactor = 1; this.night = 0; this.moonPhase = 0.5;
    this.exposureBias = 0;  // correction d'exposition (intérieurs, jumelles…) en EV
    this.exposure = 1;
    this.shadowCenter = new THREE.Vector3();
    this._envTimer = 0; this._envKey = '';
  }

  get season() { return Math.floor(((this.day + 300) % 360) / 90); }   // 0 printemps … 3 hiver
  get seasonName() { return SEASONS[this.season]; }
  // Avancement dans la saison (0..1) et poids de l'automne / hiver pour les shaders.
  get seasonT() { return (((this.day + 300) % 360) % 90) / 90; }
  get autumn() { const s = this.season, t = this.seasonT; return s === 2 ? smoothstep(0, 0.45, t) : s === 3 ? 1 - smoothstep(0, 0.2, t) : 0; }
  get winter() { const s = this.season, t = this.seasonT; return s === 3 ? smoothstep(0, 0.25, t) : s === 0 ? 1 - smoothstep(0, 0.25, t) : 0; }
  get month() { return Math.floor(this.day / 30); }
  get dateLabel() { return `${(this.day % 30) + 1} ${MONTHS[this.month]}`; }
  get clock() { const h = Math.floor(this.time), m = Math.floor((this.time - h) * 60); return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}`; }
  get isNight() { return this.sunDir.y < -0.07; }
  get isDay() { return this.sunDir.y > 0.02; }

  async init(game) {
    installWorldShading();
    this.timeScale = game.config.gameplay.timeScale;
    game.events.on('config:gameplay', (g) => { this.timeScale = g.timeScale; });
    const scene = game.scene;
    scene.fog = new THREE.FogExp2(0x9fb4c8, 0.0001); // active les calculs de brouillard ; le rendu est personnalisé
    scene.background = null;

    this.sun = new THREE.DirectionalLight(0xffffff, 3);
    this.sun.castShadow = true;
    this.sun.shadow.bias = -0.00025; this.sun.shadow.normalBias = 0.035; this.sun.shadow.radius = 2.2;
    scene.add(this.sun, this.sun.target);
    this.hemi = new THREE.HemisphereLight(0xffffff, 0x444444, 0.15);
    scene.add(this.hemi);

    this.skyUniforms = {
      uSun: { value: this.sunDir }, uMoon: { value: this.moonDir }, uSunCol: { value: new THREE.Color() },
      uZenith: { value: new THREE.Color() }, uHorizon: { value: new THREE.Color() }, uGlow: { value: new THREE.Color() }, uGround: { value: new THREE.Color(0.05, 0.06, 0.04) },
      uCloud: { value: new THREE.Vector4() }, uParams: { value: new THREE.Vector4() }, uCamXZ: { value: new THREE.Vector3() }, uFogSun: GLOBALS.uWhSunColor,
      uNoise: GLOBALS.uWhNoise,
    };
    const skyMat = new THREE.ShaderMaterial({ uniforms: this.skyUniforms, vertexShader: SKY_VERT, fragmentShader: SKY_FRAG, side: THREE.BackSide, depthWrite: false, depthTest: true, fog: false });
    this.sky = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 24), skyMat);
    this.sky.frustumCulled = false; this.sky.renderOrder = -100; this.sky.name = 'Ciel';
    scene.add(this.sky);
    // Scène réduite au ciel pour l'éclairage ambiant et les reflets.
    this._envScene = new THREE.Scene();
    this._envSky = new THREE.Mesh(this.sky.geometry, skyMat); this._envSky.scale.setScalar(50);
    this._envScene.add(this._envSky);
    this._pmrem = new THREE.PMREMGenerator(game.renderer);
    this._applyQuality(game);
    game.events.on('config:quality', () => this._applyQuality(game));
    this.compute(0, game);
    this._refreshEnvMap(game, true);
  }

  _applyQuality(game) {
    const q = game.quality, s = this.sun.shadow;
    this.sun.castShadow = q.shadowSize > 0;
    if (q.shadowSize && s.mapSize.x !== q.shadowSize) { s.mapSize.set(q.shadowSize, q.shadowSize); if (s.map) { s.map.dispose(); s.map = null; } }
    this.shadowRange = q.shadowNear || 50;
    const c = s.camera; c.left = -this.shadowRange; c.right = this.shadowRange; c.top = this.shadowRange; c.bottom = -this.shadowRange; c.near = 1; c.far = 700; c.updateProjectionMatrix();
    s.radius = q.shadowSize >= 4096 ? 2.4 : 1.8;
  }

  setTime(hours) { this.time = ((hours % 24) + 24) % 24; this._envKey = ''; }
  advance(hours) {
    this.time += hours;
    while (this.time >= 24) { this.time -= 24; this.day++; if (this.day >= 360) { this.day = 0; this.year++; } this.game.events.emit('env:newday', { day: this.day, year: this.year }); }
  }
  setDate(day) { this.day = ((day % 360) + 360) % 360; this._envKey = ''; }
  setSeason(index) { this.setDate(((index * 90) + 60 + 15) % 360); }

  // Direction d'un astre : déclinaison, angle horaire -> vecteur monde (x est, y haut, z sud).
  _astro(decl, H, out) {
    const east = -Math.cos(decl) * Math.sin(H);
    const north = Math.cos(LAT) * Math.sin(decl) - Math.sin(LAT) * Math.cos(decl) * Math.cos(H);
    const up = Math.sin(LAT) * Math.sin(decl) + Math.cos(LAT) * Math.cos(decl) * Math.cos(H);
    return out.set(east, up, -north).normalize();
  }

  compute(dt, game) {
    const decl = 23.44 * Math.PI / 180 * Math.sin(2 * Math.PI * (this.day - 80) / 360);
    const H = (this.time - 12) * Math.PI / 12;
    this._astro(decl, H, this.sunDir);
    const lunar = ((this.day + this.year * 360 + this.time / 24) % 29.53) / 29.53; // 0 nouvelle lune, 0.5 pleine lune
    this.moonPhase = lunar;
    this._astro(decl * -0.8 + 0.09 * Math.sin(lunar * 6.283), H - lunar * Math.PI * 2, this.moonDir);
    const sy = this.sunDir.y;
    const day = smoothstep(-0.1, 0.12, sy);           // 0 nuit, 1 jour
    const night = 1 - smoothstep(-0.22, -0.02, sy);
    this.dayFactor = day; this.night = night;
    // Couleur du soleil : extinction atmosphérique selon la hauteur.
    const m = Math.min(1 / (Math.max(sy, 0) + 0.03), 14);
    const sc = this.sunColor.setRGB(Math.exp(-m * 0.04), Math.exp(-m * 0.092), Math.exp(-m * 0.21));
    const over = this.cloudDark;                       // 0 ciel dégagé, 1 très couvert
    const cover = this.cloudCover;
    const sunVis = smoothstep(-0.06, 0.05, sy) * (1 - over * 0.93) * (1 - smoothstep(0.55, 0.95, cover) * 0.6);
    const moonUp = smoothstep(-0.05, 0.12, this.moonDir.y);
    const moonLit = (0.5 - 0.5 * Math.cos(lunar * Math.PI * 2));  // fraction éclairée
    const moonI = moonUp * (0.05 + 0.3 * moonLit) * night * (1 - over * 0.8);
    // Astre qui éclaire la scène.
    const useSun = sunVis * 3.6 >= moonI * 0.3 && sy > -0.06;
    this.lightDir.copy(useSun ? this.sunDir : this.moonDir);
    if (this.lightDir.y < 0.035) { this.lightDir.y = 0.035; this.lightDir.normalize(); }
    if (useSun) { this.sun.color.copy(sc); this.sun.intensity = 3.7 * sunVis; }
    else { this.sun.color.setRGB(0.55, 0.68, 1.0); this.sun.intensity = moonI * 0.55; }
    if (this.lightning > 0) { this.sun.color.setRGB(0.8, 0.85, 1); this.sun.intensity += this.lightning * 6; }

    // Couleurs du ciel.
    const u = this.skyUniforms;
    const dusk = smoothstep(-0.16, 0.02, sy) * (1 - smoothstep(0.04, 0.42, sy));
    const zen = u.uZenith.value.setRGB(0.105, 0.24, 0.56).multiplyScalar(lerp(0.012, 1, day));
    zen.lerp(_c.setRGB(0.16, 0.2, 0.36), dusk * 0.55);
    const hor = u.uHorizon.value.setRGB(0.5, 0.66, 0.86).multiplyScalar(lerp(0.016, 1, day));
    hor.lerp(_c.setRGB(0.66, 0.46, 0.34), dusk * 0.62);
    // Temps couvert : le ciel devient gris, plus sombre sous la pluie.
    const grey = (0.42 - over * 0.2) * lerp(0.03, 1, day);
    zen.lerp(_c.setRGB(grey * 0.82, grey * 0.87, grey * 0.95), over * 0.92);
    hor.lerp(_c.setRGB(grey * 1.12, grey * 1.15, grey * 1.2), over * 0.9);
    // Nuit : lueur bleutée proportionnelle à la lune.
    const nl = night * (0.006 + 0.02 * moonLit * moonUp);
    zen.r += nl * 0.35; zen.g += nl * 0.5; zen.b += nl * 1.0;
    hor.r += nl * 0.6; hor.g += nl * 0.8; hor.b += nl * 1.3;
    if (this.lightning > 0) { zen.addScalar(this.lightning * 0.5); hor.addScalar(this.lightning * 0.7); }
    u.uGlow.value.setRGB(1.0, 0.42, 0.14).multiplyScalar(dusk * 0.5 * (1 - over));
    u.uSunCol.value.copy(sc).multiplyScalar(smoothstep(-0.07, 0.03, sy) * (1 - over * 0.85));
    u.uCloud.value.x = cover; u.uCloud.value.w = over;
    const cam = game.camera.position;
    u.uParams.value.set(night, game.time, cam.y, lunar);
    u.uCamXZ.value.set(cam.x, cam.z, (1 - over) * (1 - 0.6 * moonLit * moonUp));
    u.uGround.value.setRGB(0.07, 0.085, 0.05).multiplyScalar(lerp(0.03, 1, day) * (1 - over * 0.4));

    // Brouillard : même teinte que l'horizon pour un raccord invisible.
    const fogAmt = this.fogAmount;
    GLOBALS.uWhFogColor.value.copy(hor).lerp(zen, 0.12);
    GLOBALS.uWhSunColor.value.copy(sc).multiplyScalar(smoothstep(-0.08, 0.04, sy) * (1 - over) * (0.45 + 0.4 * fogAmt));
    GLOBALS.uWhFogParams.value.set(0.00022 + fogAmt * fogAmt * 0.014 + this.rain * 0.0012 + this.snowfall * 0.003, lerp(0.0085, 0.004, fogAmt), 0, 1);
    GLOBALS.uWhMist.value.set(this.mist * 0.006, 7.5, 0, 0);
    GLOBALS.uWhSunDir.value.copy(this.lightDir);
    GLOBALS.uWhWet.value.set(this.wetness, this.snowCover, this.rain, this.puddles);
    GLOBALS.uWhCloud.value.x = cover; GLOBALS.uWhCloud.value.w = (0.72 - over * 0.5) * smoothstep(0.0, 0.15, this.lightDir.y);
    const wsp = 0.0000022 * (0.4 + this.wind.strength * 2.2);
    GLOBALS.uWhCloud.value.y += this.wind.x * wsp * dt * 60; GLOBALS.uWhCloud.value.z += this.wind.z * wsp * dt * 60;
    u.uCloud.value.y = GLOBALS.uWhCloud.value.y; u.uCloud.value.z = GLOBALS.uWhCloud.value.z;
    GLOBALS.uWhWind.value.set(this.wind.x, this.wind.z, 0.06 + this.wind.strength * 0.55, game.time);
    GLOBALS.uWhTime.value = game.time;

    // Lumière d'appoint (le ciel fournit l'essentiel par la carte d'environnement).
    this.hemi.color.copy(zen).lerp(hor, 0.5); this.hemi.groundColor.copy(u.uGround.value).multiplyScalar(2.2);
    this.hemi.intensity = 0.35 + night * 0.9;
    // Exposition : l'œil s'adapte à la nuit et aux intérieurs.
    let target = lerp(1.0, 7.5, night) * lerp(1, 1.25, over * day);
    if (this.artificial > 0) target = lerp(target, Math.min(target, 1.7), this.artificial);   // œil adapté à une lumière artificielle proche
    target *= Math.pow(2, this.exposureBias);
    this.exposure += (target - this.exposure) * Math.min(1, (dt || 1) * 1.2);
    game.renderer.toneMappingExposure = this.exposure;
  }

  _refreshEnvMap(game, force) {
    const key = `${(this.time * 12) | 0}|${(this.cloudCover * 10) | 0}|${(this.cloudDark * 10) | 0}|${(this.fogAmount * 8) | 0}|${this.lightning > 0 ? 1 : 0}`;
    if (!force && key === this._envKey) return;
    this._envKey = key;
    const old = this._envRT;
    this._envRT = this._pmrem.fromScene(this._envScene, 0, 0.1, 100, { size: 128 });
    game.scene.environment = this._envRT.texture;
    game.scene.environmentIntensity = 1;
    if (old) old.dispose();
  }

  update(dt, rdt) {
    const game = this.game;
    if (!this.paused && dt > 0) this.advance(dt * this.timeScale / 3600);
    this.compute(dt, game);
    // Ciel centré sur la caméra.
    this.sky.position.copy(game.camera.position); this.sky.scale.setScalar(game.camera.far * 0.9); this.sky.updateMatrixWorld();
    // Carte d'ombres centrée devant le joueur, calée sur sa grille pour éviter le scintillement.
    const range = this.shadowRange;
    const fwd = _v.set(0, 0, -1).applyQuaternion(game.camera.quaternion); fwd.y = 0; if (fwd.lengthSq() > 1e-4) fwd.normalize();
    const c = this.shadowCenter.copy(game.camera.position).addScaledVector(fwd, range * 0.55);
    const texel = (range * 2) / Math.max(1, this.sun.shadow.mapSize.x);
    const L = this.lightDir;
    _r.set(1, 0, 0).cross(L).normalize(); if (_r.lengthSq() < 0.5) _r.set(0, 0, 1); _u.crossVectors(L, _r).normalize();
    const px = Math.round(c.dot(_r) / texel) * texel, py = Math.round(c.dot(_u) / texel) * texel, pz = c.dot(L);
    c.set(0, 0, 0).addScaledVector(_r, px).addScaledVector(_u, py).addScaledVector(L, pz);
    this.sun.target.position.copy(c); this.sun.position.copy(c).addScaledVector(L, 320);
    this.sun.target.updateMatrixWorld(); this.sun.updateMatrixWorld();
    this._envTimer -= rdt;
    if (this._envTimer <= 0) { this._envTimer = 2.2; this._refreshEnvMap(game, false); }
  }

  serialize() { return { time: this.time, day: this.day, year: this.year }; }
  deserialize(d) { this.time = d.time ?? this.time; this.day = d.day ?? this.day; this.year = d.year ?? this.year; this._envKey = ''; }
}
const _c = new THREE.Color(), _v = new THREE.Vector3(), _r = new THREE.Vector3(), _u = new THREE.Vector3();
