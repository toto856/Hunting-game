// Météo dynamique : états enchaînés avec transitions progressives, température, vent,
// pluie et neige en particules, sol mouillé, flaques, enneigement, éclairs.
import * as THREE from 'three';
import { GLOBALS } from '../Lighting/WorldShading.js';
import { Rng, clamp, lerp, smoothstep, damp } from '../Core/MathUtil.js';

// couverture nuageuse, assombrissement, brouillard, brume au sol, pluie, neige, vent
export const WEATHER_TYPES = {
  clear:    { label: 'Dégagé',            icon: 'sun',    cover: 0.12, dark: 0.0,  fog: 0.08, mist: 0.15, rain: 0,    snow: 0,   wind: 0.18 },
  fair:     { label: 'Belles éclaircies', icon: 'partly', cover: 0.4,  dark: 0.08, fog: 0.1,  mist: 0.15, rain: 0,    snow: 0,   wind: 0.28 },
  cloudy:   { label: 'Nuageux',           icon: 'cloud',  cover: 0.7,  dark: 0.42, fog: 0.16, mist: 0.2,  rain: 0,    snow: 0,   wind: 0.35 },
  overcast: { label: 'Couvert',           icon: 'cloud',  cover: 0.96, dark: 0.75, fog: 0.22, mist: 0.25, rain: 0,    snow: 0,   wind: 0.3 },
  mist:     { label: 'Brume',             icon: 'fog',    cover: 0.5,  dark: 0.35, fog: 0.5,  mist: 1.0,  rain: 0,    snow: 0,   wind: 0.06 },
  fog:      { label: 'Brouillard',        icon: 'fog',    cover: 0.8,  dark: 0.6,  fog: 0.85, mist: 1.0,  rain: 0,    snow: 0,   wind: 0.04 },
  drizzle:  { label: 'Bruine',            icon: 'rain',   cover: 0.95, dark: 0.7,  fog: 0.36, mist: 0.5,  rain: 0.25, snow: 0,   wind: 0.3 },
  rain:     { label: 'Pluie',             icon: 'rain',   cover: 1.0,  dark: 0.85, fog: 0.34, mist: 0.4,  rain: 0.65, snow: 0,   wind: 0.5 },
  storm:    { label: 'Orage',             icon: 'storm',  cover: 1.0,  dark: 1.0,  fog: 0.38, mist: 0.3,  rain: 1.0,  snow: 0,   wind: 0.95 },
  snow:     { label: 'Neige',             icon: 'snow',   cover: 1.0,  dark: 0.7,  fog: 0.42, mist: 0.3,  rain: 0,    snow: 0.7, wind: 0.3 },
  blizzard: { label: 'Tempête de neige',  icon: 'snow',   cover: 1.0,  dark: 0.85, fog: 0.75, mist: 0.4,  rain: 0,    snow: 1.0, wind: 0.9 },
};
// Probabilités de transition par saison (printemps, été, automne, hiver).
const NEXT = {
  clear: { clear: 3, fair: 4, mist: 1 }, fair: { clear: 3, fair: 2, cloudy: 3 }, cloudy: { fair: 3, cloudy: 2, overcast: 3, drizzle: 1 },
  overcast: { cloudy: 3, overcast: 1, drizzle: 2, rain: 3, fog: 1 }, mist: { clear: 3, fair: 3, fog: 1 }, fog: { mist: 3, overcast: 2 },
  drizzle: { overcast: 3, rain: 2, cloudy: 2 }, rain: { drizzle: 2, overcast: 2, storm: 1.2, cloudy: 1 }, storm: { rain: 4, overcast: 1 },
  snow: { overcast: 3, snow: 2, blizzard: 0.8, cloudy: 2 }, blizzard: { snow: 4 },
};
const SEASON_TEMP = [11, 21, 10, -2];      // température moyenne
const SEASON_BIAS = [                       // facteur sur les états, par saison
  { rain: 1.2, drizzle: 1.2, mist: 1.2 }, { clear: 1.6, fair: 1.3, storm: 1.6, fog: 0.3, mist: 0.5 },
  { mist: 2.2, fog: 1.8, rain: 1.3, overcast: 1.2 }, { overcast: 1.3, fog: 1.2 },
];

const RAIN_VERT = /* glsl */`
attribute vec4 aSeed;
uniform vec3 uCam; uniform vec4 uP; // temps, vitesse de chute, longueur, taille de boîte
uniform vec3 uWindV; uniform vec4 uRoofA[4]; uniform vec4 uRoofB[4]; uniform float uSnowMode;
varying float vA; varying vec2 vUv2;
void main() {
  float box = uP.w; float t = uP.x;
  vec3 p = aSeed.xyz * box;
  float speed = uP.y * (0.8 + aSeed.w * 0.4);
  p.y -= t * speed; p.xz += uWindV.xz * t * (0.6 + 0.4 * aSeed.w);
  if (uSnowMode > 0.5) p.xz += vec2(sin(t * 0.9 + aSeed.w * 40.0), cos(t * 0.7 + aSeed.x * 31.0)) * 0.35;
  p = mod(p - uCam + box * 0.5, box) - box * 0.5 + uCam;
  // Abris : pas de précipitations sous un toit.
  float open = 1.0;
  for (int i = 0; i < 4; i++) {
    vec4 a = uRoofA[i], b = uRoofB[i];
    vec2 d = p.xz - a.xy; vec2 l = vec2(d.x * b.x - d.y * b.y, d.x * b.y + d.y * b.x);
    if (abs(l.x) < a.z && abs(l.y) < a.w && p.y < b.z) open = 0.0;
  }
  vec3 fall = normalize(vec3(uWindV.x, -uP.y, uWindV.z));
  vec3 toCam = normalize(uCam - p);
  vec3 side = normalize(cross(fall, toCam));
  vec3 wp;
  if (uSnowMode > 0.5) { vec3 upv = cross(toCam, side); wp = p + (side * position.x + upv * (position.y - 0.5)) * uP.z; }
  else wp = p + side * position.x * 0.012 + fall * (position.y - 0.5) * uP.z;
  float dist = distance(p, uCam);
  vA = open * smoothstep(0.6, 2.5, dist) * (1.0 - smoothstep(box * 0.35, box * 0.5, dist));
  vUv2 = position.xy;
  gl_Position = projectionMatrix * viewMatrix * vec4(wp, 1.0);
}`;
const RAIN_FRAG = /* glsl */`
precision highp float; varying float vA; varying vec2 vUv2; uniform vec3 uColor; uniform float uOpacity; uniform float uSnowMode;
void main() {
  float a = vA * uOpacity;
  if (uSnowMode > 0.5) a *= smoothstep(0.5, 0.15, length(vUv2 - vec2(0.0, 0.5)));
  else a *= (1.0 - abs(vUv2.x) * 2.0) * smoothstep(0.0, 0.2, vUv2.y) * smoothstep(1.0, 0.6, vUv2.y);
  if (a < 0.004) discard;
  gl_FragColor = vec4(uColor, a);
}`;

export class Weather {
  constructor() {
    this.type = 'mist'; this.next = 'fair'; this.blend = 1; this.timeLeft = 1.2; // heures de jeu avant le prochain changement
    this.cur = { ...WEATHER_TYPES.mist }; this.locked = false;
    this.rng = new Rng(20260612);
    this.roofs = [];      // abris : { x, z, hx, hz, rot, top }
    this.queue = [];      // prévisions : [{ type, hours }]
    this.thunderTimer = 8;
    this.mode = 'dynamic';
  }

  async init(game) {
    this.env = game.env;
    this.rng = new Rng((game.world.def.seed ^ 0x5bd1e995) >>> 0);
    this._fillQueue();
    const count = 14000;
    const quad = new THREE.PlaneGeometry(1, 1); quad.translate(0, 0.5, 0);
    const mk = (n, snow) => {
      const geo = new THREE.InstancedBufferGeometry(); geo.index = quad.index; geo.setAttribute('position', quad.attributes.position);
      const seed = new Float32Array(n * 4); for (let i = 0; i < n * 4; i++) seed[i] = Math.random();
      geo.setAttribute('aSeed', new THREE.InstancedBufferAttribute(seed, 4)); geo.instanceCount = n;
      const mat = new THREE.ShaderMaterial({
        uniforms: { uCam: { value: new THREE.Vector3() }, uP: { value: new THREE.Vector4(0, 10, 0.5, 28) }, uWindV: { value: new THREE.Vector3() }, uColor: { value: new THREE.Color(0.7, 0.75, 0.8) }, uOpacity: { value: 0 },
          uRoofA: { value: [0, 1, 2, 3].map(() => new THREE.Vector4(0, 0, 0, 0)) }, uRoofB: { value: [0, 1, 2, 3].map(() => new THREE.Vector4(1, 0, -1e6, 0)) }, uSnowMode: { value: snow ? 1 : 0 } },
        vertexShader: RAIN_VERT, fragmentShader: RAIN_FRAG, transparent: true, depthWrite: false, side: THREE.DoubleSide, fog: false,
      });
      const mesh = new THREE.Mesh(geo, mat); mesh.frustumCulled = false; mesh.visible = false; mesh.renderOrder = 20; mesh.layers.set(1); mesh.matrixAutoUpdate = false;
      game.scene.add(mesh); return mesh;
    };
    this.rainMesh = mk(count, false); this.snowMesh = mk(9000, true);
    this._apply(0, true);
  }

  _pick(from, season) {
    const table = NEXT[from] || NEXT.fair, bias = SEASON_BIAS[season] || {};
    const items = [];
    for (const [k, w] of Object.entries(table)) {
      let ww = w * (bias[k] || 1);
      if (season === 3 && (k === 'rain' || k === 'drizzle' || k === 'storm')) continue;     // l'hiver, il neige
      if (season === 1 && k === 'fog') ww *= 0.3;
      items.push([k, ww]);
    }
    if (season === 3 && (from === 'overcast' || from === 'cloudy')) items.push(['snow', 3.5]);
    let total = 0; for (const it of items) total += it[1];
    let r = this.rng.next() * total;
    for (const it of items) { r -= it[1]; if (r <= 0) return it[0]; }
    return items[0][0];
  }
  _fillQueue() {
    let last = this.queue.length ? this.queue[this.queue.length - 1].type : this.next;
    while (this.queue.length < 10) { const t = this._pick(last, this.env ? this.env.season : 2); this.queue.push({ type: t, hours: 1.2 + this.rng.next() * 3.5 }); last = t; }
  }
  // Prévisions lisibles par le téléphone : [{ type, label, icon, inHours, hours, temp }]
  forecast() {
    let t = this.timeLeft; const out = [{ type: this.next, ...pickInfo(this.next), inHours: 0, hours: this.timeLeft, temp: Math.round(this.env.temperature) }];
    for (const q of this.queue) { out.push({ type: q.type, ...pickInfo(q.type), inHours: t, hours: q.hours, temp: Math.round(this._tempAt((this.env.time + t) % 24, q.type)) }); t += q.hours; }
    return out;
  }
  // Force un état (menu, missions). lock = true : la météo ne change plus toute seule.
  set(type, instant = false, lock = false) {
    if (!WEATHER_TYPES[type]) return;
    this.type = this.next; this.next = type; this.blend = instant ? 1 : 0; this.from = { ...this.cur }; this.locked = lock; this.timeLeft = 2 + this.rng.next() * 3;
    if (instant) { this.cur = { ...WEATHER_TYPES[type] }; this._apply(0, true); }
  }
  get label() { return WEATHER_TYPES[this.blend > 0.5 ? this.next : this.type].label; }
  get icon() { return WEATHER_TYPES[this.blend > 0.5 ? this.next : this.type].icon; }
  get current() { return this.blend > 0.5 ? this.next : this.type; }

  _tempAt(hour, type) {
    const env = this.env, s = env.season, t = env.seasonT, nextS = (s + 1) % 4;
    const base = lerp(SEASON_TEMP[s], SEASON_TEMP[nextS], Math.max(0, t - 0.5));
    const w = WEATHER_TYPES[type] || WEATHER_TYPES.fair;
    const swing = lerp(6.5, 2.2, w.dark);
    return base + Math.cos((hour - 15) / 24 * Math.PI * 2) * swing - w.rain * 2.5 - w.snow * 3 - (w.fog > 0.4 ? 1.5 : 0);
  }

  _apply(dt, instant) {
    const env = this.env, c = this.cur;
    const k = instant ? 1 : 1 - Math.exp(-dt * 0.5);
    env.cloudCover += (c.cover - env.cloudCover) * k; env.cloudDark += (c.dark - env.cloudDark) * k;
    // La brume du matin se lève avec le soleil.
    const dawn = smoothstep(4.5, 6.5, env.time) * (1 - smoothstep(8.5, 10.5, env.time));
    const mistNow = Math.max(c.mist, dawn * 0.9 * (1 - c.rain)) * (1 - env.wind.strength * 0.6);
    env.fogAmount += (Math.max(c.fog, dawn * 0.3) - env.fogAmount) * k; env.mist += (mistNow - env.mist) * k;
    env.rain += (c.rain - env.rain) * k; env.snowfall += (c.snow - env.snowfall) * k;
    env.wind.strength += (c.wind - env.wind.strength) * k;
    env.temperature += (this._tempAt(env.time, this.current) - env.temperature) * (instant ? 1 : 1 - Math.exp(-dt * 0.08));
    env.humidity = clamp(0.45 + c.fog * 0.4 + c.rain * 0.3 + env.mist * 0.15, 0, 1);
    env.pressure = 1022 - c.dark * 22 - c.rain * 10;
  }

  update(dt, rdt) {
    const game = this.game, env = this.env;
    const gh = dt * env.timeScale / 3600; // heures de jeu écoulées
    if (this.mode === 'dynamic' && !this.locked) {
      this.timeLeft -= gh;
      if (this.timeLeft <= 0) {
        const q = this.queue.shift(); this._fillQueue();
        this.type = this.next; this.next = q.type; this.timeLeft = q.hours; this.blend = 0; this.from = { ...this.cur };
        game.events.emit('weather:change', { type: this.next, label: WEATHER_TYPES[this.next].label });
      }
    }
    if (this.blend < 1) {
      this.blend = Math.min(1, this.blend + gh / 0.6 + rdt * 0.004);
      const a = this.from || WEATHER_TYPES[this.type], b = WEATHER_TYPES[this.next], t = this.blend * this.blend * (3 - 2 * this.blend);
      for (const key of ['cover', 'dark', 'fog', 'mist', 'rain', 'snow', 'wind']) this.cur[key] = lerp(a[key], b[key], t);
      // Sous zéro la pluie tombe en neige, au-dessus la neige fond en pluie.
      if (env.temperature < 0.5 && this.cur.rain > 0) { this.cur.snow = Math.max(this.cur.snow, this.cur.rain * 0.8); this.cur.rain = 0; }
    }
    this._apply(dt + rdt * 0.02, false);
    // Vent : direction lentement variable.
    env.wind.dir += (Math.sin(game.time * 0.013) * 0.4 + Math.sin(game.time * 0.0047 + 2) * 0.8) * dt * 0.02;
    env.wind.x = Math.cos(env.wind.dir); env.wind.z = Math.sin(env.wind.dir);
    // Sol : humidité, flaques, neige.
    const wetTarget = clamp(env.rain * 1.6 + env.snowfall * 0.2, 0, 1);
    env.wetness = wetTarget > env.wetness ? damp(env.wetness, wetTarget, 0.12, dt) : Math.max(0, env.wetness - gh * (0.22 + env.dayFactor * 0.25));
    env.puddles = env.rain > 0.3 ? Math.min(1, env.puddles + gh * env.rain * 1.4) : Math.max(0, env.puddles - gh * 0.16);
    if (env.snowfall > 0.05 && env.temperature < 1.5) env.snowCover = Math.min(1, env.snowCover + gh * env.snowfall * 0.6);
    else if (env.temperature > 1) env.snowCover = Math.max(0, env.snowCover - gh * (0.02 + Math.max(0, env.temperature - 1) * 0.012 + env.rain * 0.2));
    // Orage : éclairs.
    if (env.lightning > 0) env.lightning = Math.max(0, env.lightning - rdt * 3.2);
    if (this.cur.rain > 0.9 && this.cur.dark > 0.95 && dt > 0) {
      this.thunderTimer -= dt;
      if (this.thunderTimer <= 0) {
        this.thunderTimer = 6 + this.rng.next() * 22;
        const dist = 300 + this.rng.next() * 2600;
        env.lightning = clamp(1.3 - dist / 2600, 0.25, 1);
        game.events.emit('weather:thunder', { distance: dist, delay: dist / 340 });
      }
    }
    // Particules.
    const cam = game.camera.position, q = game.quality.particles;
    const wv = _w.set(env.wind.x, 0, env.wind.z).multiplyScalar(env.wind.strength * 7);
    const setRoofs = (mat) => {
      for (let i = 0; i < 4; i++) {
        const r = this.roofs[i];
        if (r) { mat.uniforms.uRoofA.value[i].set(r.x, r.z, r.hx, r.hz); mat.uniforms.uRoofB.value[i].set(Math.cos(-r.rot), Math.sin(-r.rot), r.top, 0); }
        else mat.uniforms.uRoofB.value[i].z = -1e6;
      }
    };
    const rain = this.rainMesh, snow = this.snowMesh;
    rain.visible = env.rain > 0.02; snow.visible = env.snowfall > 0.02;
    if (rain.visible) {
      const u = rain.material.uniforms; u.uCam.value.copy(cam); u.uP.value.set(game.time, 11, 0.55 + env.rain * 0.5, 26); u.uWindV.value.copy(wv);
      u.uOpacity.value = 0.16 + env.rain * 0.26; rain.geometry.instanceCount = Math.floor(14000 * Math.min(1, q) * clamp(env.rain * 1.3, 0.1, 1));
      u.uColor.value.copy(GLOBALS.uWhFogColor.value).multiplyScalar(1.5).addScalar(0.06); setRoofs(rain.material);
    }
    if (snow.visible) {
      const u = snow.material.uniforms; u.uCam.value.copy(cam); u.uP.value.set(game.time, 1.6, 0.05, 30); u.uWindV.value.copy(wv).multiplyScalar(0.6);
      u.uOpacity.value = 0.85; snow.geometry.instanceCount = Math.floor(9000 * Math.min(1, q) * clamp(env.snowfall * 1.3, 0.1, 1));
      u.uColor.value.copy(GLOBALS.uWhFogColor.value).multiplyScalar(1.2).addScalar(0.25); setRoofs(snow.material);
    }
  }

  serialize() { return { type: this.type, next: this.next, blend: this.blend, timeLeft: this.timeLeft, queue: this.queue, cur: this.cur, locked: this.locked, mode: this.mode, wet: this.env.wetness, snow: this.env.snowCover, puddles: this.env.puddles, temp: this.env.temperature }; }
  deserialize(d) {
    Object.assign(this, { type: d.type, next: d.next, blend: d.blend, timeLeft: d.timeLeft, queue: d.queue || [], cur: d.cur || { ...WEATHER_TYPES[d.next] }, locked: !!d.locked, mode: d.mode || 'dynamic' });
    this.from = { ...this.cur }; this._fillQueue();
    this.env.wetness = d.wet || 0; this.env.snowCover = d.snow || 0; this.env.puddles = d.puddles || 0; this.env.temperature = d.temp ?? this.env.temperature;
    this._apply(0, true);
  }
}
function pickInfo(type) { const w = WEATHER_TYPES[type]; return { label: w.label, icon: w.icon }; }
const _w = new THREE.Vector3();
