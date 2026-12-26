// Véhicules pilotables. Physique maison : modèle à voie unique avec glissement latéral, quatre roues échantillonnées sur le terrain,
// caisse suspendue (pompage, tangage, roulis), boîte automatique, adhérence par nature de sol. Habitacle, caméras, éclairage, essuie-glaces,
// carburant, salissure. Les valeurs de réglage sont dans Data/vehicles.js.
import * as THREE from 'three';
import { VEHICLES, SURFACES, PAINTS } from '../Data/vehicles.js';
import { FUEL_PRICES } from '../Data/buildings.js';
import { clamp, lerp, damp, smoothstep, angleDelta } from '../Core/MathUtil.js';
import { el, fmtMoney } from '../UI/Dom.js';
import { drawCluster, drawPlate } from './Dashboard.js';

export async function register(game) { game.addSystem('vehicles', new Vehicles(), 17); }

const G = 9.81, TAU = Math.PI * 2, RAD = Math.PI / 180;
const CAMS = ['interior', 'chase', 'hood', 'bumper'];
const CAM_LABEL = { interior: 'Vue intérieure', chase: 'Vue extérieure', hood: 'Vue capot', bumper: 'Vue pare-chocs' };
const _v = new THREE.Vector3(), _a = new THREE.Vector3(), _b = new THREE.Vector3(), _p = new THREE.Vector3();
const _q = new THREE.Quaternion(), _q2 = new THREE.Quaternion(), _e = new THREE.Euler(0, 0, 0, 'YXZ'), _m = new THREE.Matrix4();
const Z = new THREE.Vector3(0, 0, 1);
const DIRT_GLSL = /* glsl */`
uniform float uDirt;
varying vec3 vVehPos;
float vehHash(vec3 p) { p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
float vehNoise(vec3 x) { vec3 i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(vehHash(i), vehHash(i + vec3(1, 0, 0)), f.x), mix(vehHash(i + vec3(0, 1, 0)), vehHash(i + vec3(1, 1, 0)), f.x), f.y),
             mix(mix(vehHash(i + vec3(0, 0, 1)), vehHash(i + vec3(1, 0, 1)), f.x), mix(vehHash(i + vec3(0, 1, 1)), vehHash(i + vec3(1, 1, 1)), f.x), f.y), f.z); }
`;

class Vehicle {
  constructor(sys, def, gltf, sheet, id) {
    this.sys = sys; this.def = def; this.sheet = sheet; this.id = id;
    this.pos = new THREE.Vector3(); this.vel = new THREE.Vector3(); this.quat = new THREE.Quaternion();
    this.yaw = 0; this.pitch = 0; this.roll = 0; this.pitchV = 0; this.rollV = 0; this.vy = 0; this.air = 0;
    this.speed = 0; this.speedKmh = 0; this.rpm = 0; this.gear = 1; this.shiftT = 0; this.engineOn = false; this.starting = 0;
    this.fuel = def.fuelStart; this.fuelMax = def.fuelMax; this.damage = 0; this.dirt = 0.12; this.temp = 0; this.odo = 48213;
    this.lights = { head: 0, hazards: false, blinkL: false, blinkR: false }; this.wipers = 0; this.awd = false; this.handbrake = true; this.radio = false;
    this.occupants = { driver: null, passenger: null, dog: null }; this.cargo = [];
    this.throttle = 0; this.brake = 0; this.steer = 0; this.steerIn = 0; this.skid = 0; this.slip = 0; this.surface = 'dirt'; this.depth = 0;
    this.braking = false; this.reversing = false; this.asleep = false; this.blinkT = 0; this.blinkOn = false; this.wipeT = 0; this.spin = 0;
    this._aLong = 0; this._vfPrev = 0; this._yawRate = 0; this._surfT = 0; this._stopT = 0; this._sig = ''; this._hintT = 0;
    this.h = [0, 0, 0, 0]; this.comp = [0, 0, 0, 0];
    this._build(gltf);
  }

  _build(gltf) {
    const game = this.sys.game, def = this.def;
    const root = this.root = new THREE.Group(); root.name = 'vehicle_' + this.id; root.rotation.order = 'YXZ';
    const model = gltf.scene; root.add(model);
    const n = this.nodes = {};
    for (const c of model.children) n[c.name] = c;
    // Les repères portés par une pièce mobile (poignées sur les portières) ne sont pas à la racine : on les retrouve aussi.
    model.traverse((o) => { if (o.name && !n[o.name]) n[o.name] = o; });
    this.dirtU = { value: this.dirt }; this.invU = { value: new THREE.Matrix4() };
    const cache = new Map(); this.lamps = {}; this.mats = {};
    const dirty = (m, k) => {
      m.onBeforeCompile = (sh) => {
        sh.uniforms.uDirt = this.dirtU; sh.uniforms.uVehInv = this.invU;
        sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nuniform mat4 uVehInv;\nvarying vec3 vVehPos;')
          .replace('#include <begin_vertex>', '#include <begin_vertex>\nvVehPos = (uVehInv * modelMatrix * vec4(transformed, 1.0)).xyz;');
        sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\n' + DIRT_GLSL)
          .replace('#include <color_fragment>', `#include <color_fragment>
            float vehLow = 1.0 - smoothstep(0.3, 1.3, vVehPos.y);
            float vehSplash = max(smoothstep(0.75, 0.2, abs(abs(vVehPos.z) - ${(def.wheelbase / 2).toFixed(2)})) * (1.0 - smoothstep(0.5, 1.15, vVehPos.y)), smoothstep(-1.2, ${(-def.length / 2).toFixed(2)}, vVehPos.z) * 0.5);
            float vehN = vehNoise(vVehPos * 7.0) * 0.6 + vehNoise(vVehPos * 23.0) * 0.4;
            float vehDirt = clamp(uDirt * (0.3 + 1.2 * vehLow + 0.9 * vehSplash) * (0.35 + 1.3 * vehN), 0.0, 0.94) * ${k.toFixed(2)};
            diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.21, 0.175, 0.13) * (0.75 + 0.5 * vehN), vehDirt);`)
          .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = mix(roughnessFactor, 0.96, vehDirt);')
          .replace('#include <metalnessmap_fragment>', '#include <metalnessmap_fragment>\nmetalnessFactor *= 1.0 - vehDirt;')
          .replace('#include <lights_physical_fragment>', '#include <lights_physical_fragment>\n#ifdef USE_CLEARCOAT\n  material.clearcoat *= 1.0 - vehDirt;\n#endif');
      };
      m.customProgramCacheKey = () => 'wh-veh-dirt-' + k + '-' + def.id;
    };
    const DIRTY = { paint: 1, paint_bed: 1, chrome: 0.9, trim_black: 0.9, underbody: 1, alloy: 1, disc: 1, rubber: 0.8, glass: 0.45, glass_dark: 0.45 };
    const matFor = (src, node) => {
      const lampNode = /^light_/.test(node);
      const key = lampNode ? src.name + '@' + node : src.name;
      let m = cache.get(key); if (m) return m;
      if (src.name === 'paint') {
        // Peinture métallisée sous vernis : la base accroche la lumière, le vernis renvoie le ciel.
        m = new THREE.MeshPhysicalMaterial({ color: src.color, metalness: 0.35, roughness: 0.34, clearcoat: 1, clearcoatRoughness: 0.045, vertexColors: src.vertexColors, side: src.side });
        m.envMapIntensity = 1.2; this.mats.paint = m;
      } else m = src.clone();
      m.name = src.name; cache.set(key, m);
      if (src.name in DIRTY) dirty(m, DIRTY[src.name]);
      if (src.name === 'chrome') { m.metalness = 1; m.roughness = 0.05; m.color.set(0xf3f5f6); m.envMapIntensity = 1.5; }
      if (src.name === 'alloy') { m.metalness = 0.92; m.roughness = 0.3; m.envMapIntensity = 1.2; }
      if (src.name === 'glass') { m.transparent = true; m.opacity = 0.24; m.depthWrite = false; m.roughness = 0.03; m.side = THREE.DoubleSide; m.envMapIntensity = 2.1; m.color.set(0x8fa39b); }
      if (src.name === 'glass_dark') { m.transparent = true; m.opacity = 0.7; m.depthWrite = false; m.roughness = 0.03; m.side = THREE.DoubleSide; m.envMapIntensity = 2.1; m.color.set(0x161c1b); }
      if (src.name === 'mirror') { m.metalness = 1; m.roughness = 0.04; m.color.set(0xdfe6e6); }
      if (/^lamp_/.test(src.name)) { m.emissiveIntensity = 0; if (lampNode) this.lamps[node] = m; else if (src.name === 'lamp_blink') { m.emissive.set(0xff7a18); this.mats.needle = m; } }
      if (src.name === 'screen_gauges') {
        const c = document.createElement('canvas'); c.width = 1024; c.height = 384;
        const t = new THREE.CanvasTexture(c); t.flipY = false; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
        m.map = t; m.emissiveMap = t; m.color.set(0xffffff); m.emissive.set(0xffffff); m.emissiveIntensity = 0.05; m.roughness = 0.4; m.vertexColors = false;
        this.cluster = { canvas: c, ctx: c.getContext('2d'), tex: t, mat: m };
      }
      if (src.name === 'screen_plate') {
        const c = document.createElement('canvas'); c.width = 256; c.height = 128; drawPlate(c.getContext('2d'), 256, 128, def.plate);
        const t = new THREE.CanvasTexture(c); t.flipY = false; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
        m.map = t; m.color.set(0xffffff); m.vertexColors = false; m.emissive.set(0x000000);
      }
      return m;
    };
    for (const c of model.children) {
      const inside = c.name === 'interior' || /^(needle|steering|cluster|mirror_center|light_dome)/.test(c.name);
      c.traverse((o) => {
        if (!o.isMesh) return;
        o.material = Array.isArray(o.material) ? o.material.map((m) => matFor(m, c.name)) : matFor(o.material, c.name);
        const mm = Array.isArray(o.material) ? o.material[0] : o.material;
        const glass = /^glass/.test(mm.name);
        o.castShadow = !inside && !glass && !/^(light_|plate_|wiper)/.test(c.name);
        o.receiveShadow = !glass;
        if (glass) o.renderOrder = 3;
      });
    }
    // Pièces animées.
    this.wheels = ['wheel_fl', 'wheel_fr', 'wheel_rl', 'wheel_rr'].map((k, i) => {
      const o = n[k]; o.rotation.order = 'YXZ';
      return { node: o, x: o.position.x, y: o.position.y, z: o.position.z, front: i < 2 };
    });
    this.parts = {};
    for (const k in def.doors) if (n[k]) this.parts[k] = { node: n[k], q0: n[k].quaternion.clone(), axis: def.doors[k].axis === 'y' ? new THREE.Vector3(0, 1, 0) : new THREE.Vector3(1, 0, 0), open: def.doors[k].open * RAD, t: 0, target: 0, timer: 0 };
    this.spinners = {};
    for (const k of ['steering_wheel', 'needle_speed', 'needle_rpm', 'needle_fuel', 'needle_temp', 'wiper_l', 'wiper_r']) if (n[k]) this.spinners[k] = { node: n[k], q0: n[k].quaternion.clone(), a: 0 };
    this.anchors = {};
    for (const k of ['eye_driver', 'cam_hood', 'cam_bumper', 'seat_driver', 'seat_passenger', 'dog_seat', 'exhaust_tip', 'fuel_cap', 'hitch', 'bed_floor', 'door_handle_fl', 'door_handle_fr']) if (n[k]) this.anchors[k] = n[k];
    // Éclairage réel : un projecteur pour les deux phares, une source rouge à l'arrière.
    const pt = def.points;
    const spot = this.spot = new THREE.SpotLight(0xfff0d2, 0, 95, 0.6, 0.65, 1.5); spot.position.set(0, pt.lamp[0], pt.lamp[1]); spot.castShadow = false;
    spot.target.position.set(0, 0.2, 30); root.add(spot, spot.target);
    this.rearPos = new THREE.Vector3(); this.domePos = new THREE.Vector3();
    if (game.lights) {
      this.rearSrc = game.lights.add({ pos: this.rearPos, color: new THREE.Color(1, 0.12, 0.06), intensity: 0, range: 7, on: false, indoor: false });
      this.domeSrc = game.lights.add({ pos: this.domePos, color: new THREE.Color(1, 0.86, 0.66), intensity: 1.1, range: 3.2, on: false, indoor: false });
    }
    game.scene.add(root);
    this.collider = this.sys.world.addBox(0, 0, def.width / 2 - 0.02, def.length / 2 - 0.05, 0, 0, 2, 'vehicle');
    this.roof = { x: 0, z: 0, hx: pt.roof[0], hz: pt.roof[1], rot: 0, top: 0 };
    this.paint = def.paint; this.setPaint(def.paint);
  }
  setPaint(hex) { this.paint = hex; if (this.mats.paint) this.mats.paint.color.set(hex); }

  // ------------------------------------------------------------------ état
  forward(out = new THREE.Vector3()) { return out.set(Math.sin(this.yaw), 0, Math.cos(this.yaw)); }
  toWorld(lx, ly, lz, out = new THREE.Vector3()) { return out.set(lx, ly, lz).applyQuaternion(this.quat).add(this.pos); }
  anchorPos(name, out = new THREE.Vector3()) { const a = this.anchors[name]; return a ? a.getWorldPosition(out) : out.copy(this.pos); }
  teleport(x, z, yaw, y) {
    const w = this.sys.world;
    this.pos.set(x, y !== undefined ? y : w.groundAt(x, z, 1e9).y, z); if (yaw !== undefined) this.yaw = yaw;
    this.vel.set(0, 0, 0); this.vy = 0; this.speed = 0; this.pitchV = this.rollV = 0; this.asleep = false;
    this._sample(); this.pos.y = (this.h[0] + this.h[1] + this.h[2] + this.h[3]) / 4; this._attitude(1, true); this._sync();
  }
  refuel(litres) { const add = clamp(litres, 0, this.fuelMax - this.fuel); this.fuel += add; return add; }
  repair() { this.damage = 0; }
  wash() { this.dirt = 0; }
  setPart(id, open, quiet) {
    const p = this.parts[id]; if (!p) return;
    p.target = open ? 1 : 0; p.timer = 0;
    if (!quiet) this.sys.game.events.emit('vehicle:door', { vehicle: this, id, open: !!open });
  }
  isOpen(id) { const p = this.parts[id]; return !!p && p.target > 0.5; }
  pulseDoor(id, hold = 0.9) { const p = this.parts[id]; if (!p) return; this.setPart(id, true); p.timer = hold; }
  startEngine() {
    const game = this.sys.game;
    if (this.engineOn || this.starting > 0) return;
    if (this.fuel <= 0.05) { game.events.emit('hud:toast', { text: 'Le réservoir est vide. Faites le plein à la station Pine Creek Junction.', title: 'Panne sèche', kind: 'warn' }); return; }
    if (this.depth > 0.85) { game.events.emit('hud:toast', { text: 'Le moteur est noyé : sortez le véhicule de l’eau.', kind: 'warn' }); return; }
    this.starting = 0.85 + this.damage * 1.2; game.events.emit('vehicle:engine', { vehicle: this, on: false, starting: true });
  }
  stopEngine(reason) {
    if (!this.engineOn && this.starting <= 0) return;
    this.engineOn = false; this.starting = 0; this.sys.game.events.emit('vehicle:engine', { vehicle: this, on: false, reason });
  }

  // ------------------------------------------------------------------ physique
  _sample() {
    const w = this.sys.world, sy = Math.sin(this.yaw), cy = Math.cos(this.yaw);
    for (let i = 0; i < 4; i++) {
      const wh = this.wheels[i], wx = this.pos.x + wh.x * cy + wh.z * sy, wz = this.pos.z - wh.x * sy + wh.z * cy;
      this.h[i] = w.groundAt(wx, wz, this.pos.y, 0.75).y;
    }
  }
  _attitude(h, snap) {
    const d = this.def, hF = (this.h[0] + this.h[1]) / 2, hR = (this.h[2] + this.h[3]) / 2, hL = (this.h[0] + this.h[2]) / 2, hRt = (this.h[1] + this.h[3]) / 2;
    const pT = -Math.atan2(hF - hR, d.wheelbase) + clamp(-this._aLong * 0.006, -0.035, 0.05);
    const rT = Math.atan2(hL - hRt, d.track) + clamp(this.speed * this._yawRate * 0.008, -0.07, 0.07);
    if (snap) { this.pitch = pT; this.roll = rT; this.pitchV = this.rollV = 0; return; }
    this.pitchV += ((pT - this.pitch) * 95 - this.pitchV * 11.5) * h; this.pitch += this.pitchV * h;
    this.rollV += ((rT - this.roll) * 95 - this.rollV * 11.5) * h; this.roll += this.rollV * h;
  }

  step(h) {
    const sys = this.sys, game = sys.game, w = sys.world, d = this.def, e = d.engine, env = game.env || {};
    const driven = sys.current === this;
    let thr = driven ? this.throttle : 0, brk = driven ? this.brake : 0;
    const hb = driven ? this.handbrake : true;
    if (this.asleep && !driven) return;

    // Démarreur.
    if (this.starting > 0) { this.starting -= h; if (this.starting <= 0) { this.engineOn = true; game.events.emit('vehicle:engine', { vehicle: this, on: true }); } }

    this._sample();
    const hF = (this.h[0] + this.h[1]) / 2, hR = (this.h[2] + this.h[3]) / 2, hL = (this.h[0] + this.h[2]) / 2, hRt = (this.h[1] + this.h[3]) / 2;
    const yT = (hF + hR) / 2;
    if ((this._surfT -= h) <= 0) {
      this._surfT = 0.1;
      this.surface = w.surfaceAt(this.pos.x, this.pos.z, this.pos.y + 0.5);
      const g = w.groundAt(this.pos.x, this.pos.z, this.pos.y, 0.75);
      this.depth = g.platform ? 0 : Math.max(0, w.waterAt(this.pos.x, this.pos.z) - g.y);
      if (this.depth > 0.12) this.surface = 'water';
    }
    const S = SURFACES[this.surface] || SURFACES.grass;
    const grounded = this.air < 0.05;
    const grip = S.grip * (1 - S.wet * (env.rain || 0)) * (grounded ? 1 : 0.05);

    let sy = Math.sin(this.yaw), cy = Math.cos(this.yaw);
    let vf = this.vel.x * sy + this.vel.z * cy, vl = this.vel.x * cy - this.vel.z * sy;

    // Boîte automatique : « frein » sert de marche arrière à l'arrêt, « accélérateur » repasse en marche avant.
    if (driven && this.engineOn) {
      if (this.gear > 0 && brk > 0.1 && thr < 0.1 && vf < 0.5) { if ((this._stopT += h) > 0.28) { this.gear = -1; this._stopT = 0; game.events.emit('vehicle:shift', { vehicle: this, gear: -1 }); } }
      else if (this.gear < 0 && thr > 0.1 && brk < 0.1 && vf > -0.5) { if ((this._stopT += h) > 0.2) { this.gear = 1; this._stopT = 0; game.events.emit('vehicle:shift', { vehicle: this, gear: 1 }); } }
      else this._stopT = 0;
    }
    let accel = thr, brake = brk;
    if (this.gear < 0) { accel = brk; brake = thr; }
    this.reversing = this.gear < 0; this.braking = driven && brake > 0.05;
    if (!this.engineOn) accel = 0;
    if (this.shiftT > 0) { this.shiftT -= h; accel *= 0.25; }

    const ratio = this.gear > 0 ? d.gears[this.gear - 1] : d.reverse, dir = this.gear > 0 ? 1 : -1;
    const wheelRpm = Math.abs(vf) / (TAU * d.wheelRadius) * 60;
    let rpm = 0;
    if (this.engineOn) {
      rpm = Math.max(e.idle, wheelRpm * ratio * d.final);
      if (Math.abs(vf) < 5) rpm = Math.max(rpm, e.idle + accel * 1700);           // glissement du convertisseur au démarrage
      if (!grounded) rpm = Math.max(rpm, e.idle + accel * 3200);
    } else if (this.starting > 0) rpm = 260 + Math.sin(game.time * 40) * 60;
    this.rpm = damp(this.rpm, Math.min(rpm, e.redline + 150), this.engineOn ? 9 : 4, h);
    if (this.gear > 0 && this.shiftT <= 0 && this.engineOn && grounded) {
      const up = accel > 0.8 ? 4150 : 2500 + accel * 1300;
      if (this.rpm > up && this.gear < d.gears.length) { this.gear++; this.shiftT = 0.3; game.events.emit('vehicle:shift', { vehicle: this, gear: this.gear }); }
      else if (this.gear > 1 && (this.rpm < 1250 || (accel > 0.9 && this.rpm < 2200 && wheelRpm * d.gears[this.gear - 2] * d.final < 4000))) { this.gear--; this.shiftT = 0.25; game.events.emit('vehicle:shift', { vehicle: this, gear: this.gear }); }
    }
    const curve = this.rpm > e.redline ? 0 : clamp(1 - ((this.rpm - e.peak) / e.band) ** 2, 0.32, 1);
    const power = 1 - this.damage * 0.45;
    let drive = accel * e.torque * curve * power * ratio * d.final * d.efficiency / d.wheelRadius;
    const tractionMax = grip * d.mass * G * (this.awd ? 0.96 : 0.54);
    this.slip = clamp((drive - tractionMax) / (tractionMax + 1), 0, 1);
    drive = Math.min(drive, tractionMax) * dir;

    // Pente : composante de la pesanteur le long de la caisse et en travers.
    const slopeF = (hF - hR) / d.wheelbase, slopeL = (hL - hRt) / d.track;
    const gF = -G * slopeF / Math.sqrt(1 + slopeF * slopeF), gL = -G * slopeL / Math.sqrt(1 + slopeL * slopeL);
    const drag = (d.drag + this.depth * 60) * vf * Math.abs(vf);
    vf += ((drive - drag) / d.mass + (grounded ? gF : 0)) * h;
    // Résistances de type frottement : elles arrêtent le véhicule sans jamais l'inverser.
    let fr = S.roll * (1 + this.depth * 4) * G;
    if (grounded) {
      fr += brake * d.brake * grip * G + (hb ? 0.42 * grip * G : 0);
      if (this.engineOn && accel < 0.05) fr += 0.25 + 0.5 * ratio / d.gears[0];                 // frein moteur
      if (!this.engineOn) fr += 0.5;
    }
    const dv = fr * h;
    const holding = Math.abs(gF) < fr || brake > 0.2 || hb;
    if (Math.abs(vf) <= dv && (accel < 0.02 || !this.engineOn) && holding) vf = 0; else vf -= Math.sign(vf) * Math.min(dv, Math.abs(vf));
    this._aLong = damp(this._aLong, (vf - this._vfPrev) / h, 6, h); this._vfPrev = vf;

    // Direction.
    const sMax = Math.min(d.steerMax, Math.atan(1.25 * G * Math.max(0.35, S.grip) * d.wheelbase / Math.max(1, vf * vf)));
    const sT = (driven ? this.steerIn : 0) * sMax, ds = d.steerRate * (Math.abs(sT) < Math.abs(this.steer) ? 1.7 : 1) * h;
    this.steer += clamp(sT - this.steer, -ds, ds);
    this._yawRate = grounded ? vf * Math.tan(this.steer) / d.wheelbase : this._yawRate * 0.99;
    this.vel.x = sy * vf + cy * vl; this.vel.z = cy * vf - sy * vl;
    this.yaw += this._yawRate * h;
    sy = Math.sin(this.yaw); cy = Math.cos(this.yaw);
    vf = this.vel.x * sy + this.vel.z * cy; vl = this.vel.x * cy - this.vel.z * sy;
    if (grounded) {
      vl += gL * h * (Math.abs(vf) > 0.3 || Math.abs(gL) > grip * G * 0.9 ? 1 : 0);
      const lat = grip * G * (hb && Math.abs(vf) > 2.5 ? 0.42 : 1) * (1 - 0.35 * this.slip) * h;
      this.skid = damp(this.skid, clamp((Math.abs(vl) - lat) / 3, 0, 1), 10, h);
      vl = Math.abs(vl) <= lat ? 0 : vl - Math.sign(vl) * lat;
    }
    this.vel.x = sy * vf + cy * vl; this.vel.z = cy * vf - sy * vl;
    this.pos.x += this.vel.x * h; this.pos.z += this.vel.z * h;

    // Obstacles : trois disques le long de la caisse.
    const sp2 = this.vel.x * this.vel.x + this.vel.z * this.vel.z;
    if (sp2 > 0.0004) {
      for (const lz of [1.72, 0, -1.72]) {
        _p.set(this.pos.x + lz * sy, 0, this.pos.z + lz * cy); const ox = _p.x, oz = _p.z;
        if (!w.resolve(_p, 0.94, this.pos.y + 0.4, this.pos.y + 1.6, this.collider)) continue;
        const dx = _p.x - ox, dz = _p.z - oz, len = Math.hypot(dx, dz); if (len < 1e-5) continue;
        this.pos.x += dx; this.pos.z += dz;
        const nx = dx / len, nz = dz / len, vn = this.vel.x * nx + this.vel.z * nz;
        if (vn < 0) {
          this.vel.x -= nx * vn * 1.12; this.vel.z -= nz * vn * 1.12;
          if (lz !== 0) this.yaw += clamp((nx * cy - nz * sy) * Math.sign(lz) * -vn * 0.012, -0.05, 0.05);
          if (-vn > 2.2) { if (game.config.gameplay.wear !== false) this.damage = clamp(this.damage + (-vn - 2.2) * 0.012, 0, 1); game.events.emit('vehicle:crash', { vehicle: this, speed: -vn }); }
        }
      }
      const lim = w.half - 8;
      if (Math.abs(this.pos.x) > lim || Math.abs(this.pos.z) > lim) {
        this.pos.x = clamp(this.pos.x, -lim, lim); this.pos.z = clamp(this.pos.z, -lim, lim); this.vel.multiplyScalar(0.5);
        if (driven) game.events.emit('player:bounds', {});
      }
    }
    vf = this.vel.x * sy + this.vel.z * cy;

    // Caisse : pompage sur la suspension, chute libre au-dessus du sol.
    const s = d.suspension;
    let acc;
    if (this.pos.y > yT + 0.035) { acc = -G; this.air += h; }
    else { if (this.air > 0.14 && this.vy < -2.5) game.events.emit('vehicle:land', { vehicle: this, speed: -this.vy }); this.air = 0; acc = s.stiffness * (yT - this.pos.y) - s.damping * this.vy; }
    this.vy += acc * h; this.pos.y += this.vy * h;
    if (this.pos.y < yT - s.down) { this.pos.y = yT - s.down; if (this.vy < 0) this.vy = 0; }
    this._attitude(h, false);

    // Grandeurs dérivées, consommation, température, salissure.
    this.speed = vf; this.speedKmh = Math.abs(vf) * 3.6; this.odo += Math.abs(vf) * h / 1000; this.spin += vf * h / d.wheelRadius;
    if (this.engineOn) {
      if (game.config.gameplay.fuel !== false) this.fuel -= (d.fuelIdle + d.fuelLoad * accel * this.rpm / 4000) / 3600 * h * d.fuelScale;
      this.temp = damp(this.temp, 0.48 + accel * 0.14 + this.damage * 0.25, 0.012, h);
      if (this.fuel <= 0) { this.fuel = 0; this.stopEngine('fuel'); if (driven) game.events.emit('hud:toast', { text: 'Le moteur cale : le réservoir est vide.', title: 'Panne sèche', kind: 'warn' }); }
      if (this.depth > 0.95) { this.stopEngine('water'); if (driven) game.events.emit('hud:toast', { text: 'Le moteur a pris l’eau et s’est arrêté.', kind: 'warn' }); }
    } else this.temp = damp(this.temp, 0, 0.004, h);
    const rain = env.rain || 0;
    this.dirt = clamp(this.dirt + (S.dirt > 0 ? S.dirt * Math.abs(vf) * h * 0.0009 * (1 + rain * 1.5) : S.dirt * 0.02 * h * Math.min(1, this.depth * 2)) - rain * 0.0035 * h, 0, 1);
    if (!driven && sp2 < 0.0004 && Math.abs(this.vy) < 0.02 && Math.abs(this.pitchV) + Math.abs(this.rollV) < 0.01 && this.starting <= 0) { this.asleep = true; this.vel.set(0, 0, 0); this.speed = 0; }
  }

  // ------------------------------------------------------------------ affichage
  _sync() {
    const root = this.root;
    root.position.copy(this.pos); root.rotation.set(this.pitch, this.yaw, this.roll); root.updateMatrixWorld(true);
    this.quat.copy(root.quaternion); this.invU.value.copy(root.matrixWorld).invert();
    const c = this.collider;
    if (Math.abs(c.x - this.pos.x) + Math.abs(c.z - this.pos.z) > 0.02 || Math.abs(angleDelta(c.rot, -this.yaw)) > 0.004) this.sys.world.moveCollider(c, this.pos.x, this.pos.z, -this.yaw);
    c.y0 = this.pos.y - 0.2; c.y1 = this.pos.y + this.def.height + 0.06;
  }

  render(dt) {
    const game = this.sys.game, d = this.def, env = game.env || {}, sn = this.spinners, s = d.suspension;
    this._sync();
    // Roues : débattement, roulement, braquage.
    const sp = Math.sin(this.pitch), sr = Math.sin(this.roll);
    for (let i = 0; i < 4; i++) {
      const wh = this.wheels[i];
      const plane = this.pos.y - wh.z * sp + wh.x * sr;
      this.comp[i] = damp(this.comp[i], clamp(this.h[i] - plane, -s.down, s.up), 28, dt);
      wh.node.position.y = wh.y + this.comp[i];
      wh.node.rotation.set(this.spin, wh.front ? this.steer : 0, 0);
    }
    // Ouvrants.
    for (const k in this.parts) {
      const p = this.parts[k];
      if (p.timer > 0 && (p.timer -= dt) <= 0) this.setPart(k, false);
      if (Math.abs(p.t - p.target) < 1e-4) continue;
      p.t = clamp(p.t + Math.sign(p.target - p.t) * dt * (k === 'hood' ? 1.6 : 2.6), 0, 1);
      p.node.quaternion.copy(p.q0).multiply(_q.setFromAxisAngle(p.axis, p.open * smoothstep(0, 1, p.t)));
    }
    const spinTo = (k, a) => { const o = sn[k]; if (!o || Math.abs(o.a - a) < 1e-4) return; o.a = a; o.node.quaternion.copy(o.q0).multiply(_q.setFromAxisAngle(Z, a)); };
    spinTo('steering_wheel', this.steer / d.steerMax * 1.55 * TAU * 0.5);
    const dial = (k, val) => { const r = d.dials[k]; return -lerp(r[2], r[3], clamp((val - r[0]) / (r[1] - r[0]), 0, 1.04)) * RAD; };
    const live = this.engineOn || this.starting > 0;
    spinTo('needle_speed', damp(sn.needle_speed.a, dial('speed', this.speedKmh), 10, dt));
    spinTo('needle_rpm', damp(sn.needle_rpm.a, dial('rpm', this.rpm), 14, dt));
    spinTo('needle_fuel', damp(sn.needle_fuel.a, dial('fuel', live ? this.fuel / this.fuelMax : 0), 2.5, dt));
    spinTo('needle_temp', damp(sn.needle_temp.a, dial('temp', live ? this.temp : 0), 2.5, dt));
    // Essuie-glaces : 0 arrêt, 1 lent, 2 rapide ; ils finissent toujours leur course.
    const wSpeed = this.wipers === 2 ? 1.5 : this.wipers === 1 ? 0.8 : 0;
    if (wSpeed > 0 || this.wipeT % 1 > 0.001) {
      const before = Math.floor(this.wipeT); this.wipeT += dt * (wSpeed || 1.2);
      if (!wSpeed && Math.floor(this.wipeT) > before) this.wipeT = Math.floor(this.wipeT);
      const a = -(0.5 - 0.5 * Math.cos((this.wipeT % 1) * TAU)) * d.wiperSweep * RAD;
      spinTo('wiper_l', a); spinTo('wiper_r', a);
    }
    // Feux.
    const L = this.lights, driven = this.sys.current === this;
    const anyBlink = L.hazards || L.blinkL || L.blinkR;
    if (anyBlink) { this.blinkT += dt; const on = this.blinkT % 0.7 < 0.36; if (on !== this.blinkOn) { this.blinkOn = on; if (driven) game.events.emit('vehicle:blink', { vehicle: this, on }); } } else { this.blinkT = 0; this.blinkOn = false; }
    const lamp = (k, v) => { const m = this.lamps[k]; if (m) m.emissiveIntensity = v; };
    const head = L.head === 2 ? 9 : L.head === 1 ? 4.5 : 0, tail = L.head ? 1.1 : 0;
    lamp('light_head_l', head); lamp('light_head_r', head);
    lamp('light_tail_l', tail * 1.6); lamp('light_tail_r', tail * 1.6);
    const brakeI = this.braking ? 6 : tail * 0.5; lamp('light_brake_l', brakeI); lamp('light_brake_r', brakeI); lamp('light_brake_c', this.braking ? 6 : 0);
    const rev = this.reversing && this.engineOn ? 3.5 : 0; lamp('light_reverse_l', rev); lamp('light_reverse_r', rev);
    const bl = this.blinkOn && (L.hazards || L.blinkL) ? 5 : 0, br = this.blinkOn && (L.hazards || L.blinkR) ? 5 : 0;
    lamp('light_blink_fl', bl); lamp('light_blink_rl', bl); lamp('light_blink_fr', br); lamp('light_blink_rr', br);
    const dome = this.isOpen('door_fl') || this.isOpen('door_fr') || this.parts.door_fl.t > 0.02;
    lamp('light_dome', dome ? 2.2 : 0);
    const night = 1 - smoothstep(0.0, 0.25, env.sunDir ? env.sunDir.y : 1);
    this.spot.intensity = damp(this.spot.intensity, L.head === 2 ? 230 : L.head === 1 ? 100 : 0, 12, dt);
    this.spot.angle = L.head === 2 ? 0.52 : 0.66; this.spot.target.position.y = L.head === 2 ? 0.55 : 0.05;
    this.toWorld(0, 0.95, d.points.tail, this.rearPos); this.toWorld(0, d.points.dome[0], d.points.dome[1], this.domePos);
    if (this.rearSrc) { this.rearSrc.on = tail > 0 || this.braking; this.rearSrc.intensity = this.braking ? 5 : 1.3; this.domeSrc.on = dome; }
    if (this.mats.needle) this.mats.needle.emissiveIntensity = L.head ? 1.4 : 0.25;
    // Combiné : redessiné seulement quand un voyant change.
    const C = this.cluster;
    if (C) {
      C.mat.emissiveIntensity = L.head ? 0.5 + 0.5 * night : 0.04;
      const gear = !live ? 'P' : this.gear < 0 ? 'R' : Math.abs(this.speed) < 0.3 && this.handbrake ? 'P' : 'D' + this.gear;
      const sig = [gear, bl > 0, br > 0, L.head, this.handbrake && driven, this.fuel < this.fuelMax * 0.13, this.awd, live, this.engineOn, Math.floor(this.odo * 10), this.damage > 0.5, this.temp > 0.8].join('|');
      if (sig !== this._sig) {
        this._sig = sig;
        drawCluster(C.ctx, C.canvas.width, C.canvas.height, this.sheet.cluster, d, { gear, left: bl > 0, right: br > 0, head: L.head, handbrake: this.handbrake && driven, fuelLow: this.fuel < this.fuelMax * 0.13,
          awd: this.awd, ignition: live, running: this.engineOn, odo: this.odo, engineWarn: this.damage > 0.5, hot: this.temp > 0.8 });
        C.tex.needsUpdate = true;
      }
    }
    this.dirtU.value = this.dirt;
  }
}

export class Vehicles {
  constructor() { this.list = []; this.current = null; this.active = 'pickup'; this.camMode = 'interior'; this.camYaw = 0; this.camPitch = -0.04; this.chaseYaw = 0; this.chasePitch = -0.2; this.chaseHead = 0; this._idle = 0; this.blend = 1; this.fuelling = null; }

  async init(game) {
    this.game = game; this.world = game.world; this.defs = VEHICLES;
    this._from = { pos: new THREE.Vector3(), quat: new THREE.Quaternion() };
    await Promise.all(Object.values(VEHICLES).map(async (def) => {
      try {
        const [gltf, sheet] = await Promise.all([game.assets.gltf(def.model + '.glb'), game.assets.json(def.model + '.json')]);
        this.list.push(new Vehicle(this, def, gltf, sheet, def.id));
      } catch (err) { console.error('[véhicules] chargement impossible :', def.id, err); game.errors && game.errors.push('véhicules : ' + err.message); }
    }));
    this.list.sort((a, b) => Object.keys(VEHICLES).indexOf(a.id) - Object.keys(VEHICLES).indexOf(b.id));
    for (const v of this.list) { this._place(v); this._interactions(v); }
    this._hud();
    game.events.on('ix:use', (e) => { if (e.kind === 'fuel_pump') this._pump(e); });
    game.events.on('game:new', ({ options } = {}) => {
      const o = options || {};
      if (this.current) this._leave(true);
      this.active = this.byId(o.vehicle) ? o.vehicle : 'pickup'; this._free = o.mode === 'free';
      for (const v of this.list) { v.setPaint(v.id === this.active && o.vehicleColor ? o.vehicleColor : v.def.paint); this._reset(v); }
    });
    game.events.on('game:state', ({ state }) => { if (state === 'playing') game.input.setContext(this.current ? 'vehicle' : game.uiOpen ? 'ui' : 'foot'); });
  }

  // Le véhicule du joueur attend devant le chalet ; les autres sont garés devant la boutique de la station.
  _place(v) {
    const b = this.game.buildings, sp = b && b.spawn ? b.spawn('pickup') : null;
    if (v.id !== this.active) {
      const st = b && b.byId ? b.byId.get('station') : null, k = this.list.filter((o) => o.id !== this.active).indexOf(v);
      if (st) { const w = st.toWorld([-4.7, 4.7, 0][k % 3], 0, -3.9); v.teleport(w.x, w.z, Math.atan2(st.sin, st.cos)); return; }   // l'arrière vers la vitrine : on repart en marche avant
    }
    if (sp) v.teleport(sp.pos.x, sp.pos.z, sp.yaw + Math.PI);
    else { const pad = this.world.padById ? this.world.padById.house : null; const p = this.game.player.pos; v.teleport(pad ? pad.x - 22 : p.x + 6, pad ? pad.z + 6 : p.z + 4, 0); }
  }
  // Le joueur peut-il se servir de ce véhicule ? (en mode Histoire, il faut l'avoir acheté.)
  usable(v) { const pr = this.game.progress; return !pr || pr.owns(v.id); }
  main() { return this.current || this.byId(this.active) || this.list[0] || null; }
  _reset(v) {
    const d = v.def;
    Object.assign(v, { fuel: this._free ? d.fuelMax : d.fuelStart, damage: 0, dirt: v.id === this.active ? 0.12 : 0.02, temp: 0, odo: v.id === 'pickup' ? 48213 : 120, engineOn: false, starting: 0, gear: 1, wipers: 0, awd: false, handbrake: true, radio: false, cargo: [] });
    v.lights = { head: 0, hazards: false, blinkL: false, blinkR: false };
    for (const k in v.parts) v.setPart(k, false, true);
    this._place(v);
  }

  byId(id) { return this.list.find((v) => v.id === id) || null; }
  nearest(pos, r = 1e9) { let best = null, bd = r * r; for (const v of this.list) { const d = (v.pos.x - pos.x) ** 2 + (v.pos.z - pos.z) ** 2; if (d < bd) { bd = d; best = v; } } return best; }

  _interactions(v) {
    const game = this.game, ix = game.interact, t = (text, kind) => game.events.emit('hud:toast', { text, kind }), pt = v.def.points, cg = v.def.cargo;
    const P = () => new THREE.Vector3();
    const p1 = P(), p2 = P(), p3 = P(), p4 = P(), p5 = P(), p6 = P(), p7 = P(), p8 = P(), q8 = new THREE.Quaternion();
    const ok = () => this.usable(v);
    const board = (door) => { if (ok()) this.enter(v, 'driver', door); else game.events.emit('ix:use', { kind: 'vehicle_dealer', id: v.id, vehicle: v }); };
    const sale = () => `${v.def.label} — à vendre, ${fmtMoney(game.progress ? game.progress.price(v.def.price) : v.def.price)}`;
    ix.add({ pos: () => v.anchorPos('door_handle_fl', p1), radius: 2.6, aim: 0.6, priority: 2, label: () => (ok() ? `Monter dans le ${v.def.short}` : sale()), action: () => board('door_fl') });
    // Montée tolérante : il suffit d'être près du véhicule et tourné vers lui, sans viser une poignée.
    ix.add({ pos: () => v.toWorld(0, 1.05, 0.2, p7), radius: Math.max(3.6, v.def.length * 0.8), aim: 1.2, priority: -0.6, label: () => (ok() ? `Monter dans le ${v.def.short}` : sale()),
      action: () => { const side = p8.copy(game.player.pos).sub(v.pos).applyQuaternion(q8.copy(v.quat).invert()).x; board(side < 0 ? 'door_fr' : 'door_fl'); } });
    ix.add({ pos: () => v.anchorPos('door_handle_fr', p2), radius: 2.6, aim: 0.6, priority: 2, label: () => (ok() ? `Monter dans le ${v.def.short} (côté passager)` : sale()), action: () => board('door_fr') });
    ix.add({ pos: () => v.toWorld(0, 0.95, pt.rear, p3), radius: 2.4, aim: 0.5, priority: 1, enabled: ok, label: () => (v.isOpen('tailgate') ? `Fermer ${cg.openLabel}` : `Ouvrir ${cg.openLabel}`), action: () => v.setPart('tailgate', !v.isOpen('tailgate')) });
    ix.add({ pos: () => v.toWorld(0, 0.95, pt.cargo, p4), radius: 2.6, aim: 0.45, priority: 3, enabled: () => ok() && v.isOpen('tailgate'), label: () => `${cg.label} — ranger ou prendre du matériel`,
      action: () => game.events.emit('ix:use', { kind: 'vehicle_cargo', id: v.id, vehicle: v, pos: v.toWorld(0, 0.95, pt.cargo, P()) }) });
    ix.add({ pos: () => v.toWorld(0, 1.05, pt.front, p5), radius: 2.3, aim: 0.5, priority: 1, enabled: ok, label: () => (v.isOpen('hood') ? 'Fermer le capot' : 'Ouvrir le capot'), action: () => v.setPart('hood', !v.isOpen('hood')) });
    ix.add({ pos: () => v.toWorld(0, 1.0, pt.engine, p6), radius: 2.6, aim: 0.5, priority: 3, enabled: () => v.isOpen('hood'), label: () => 'Contrôler le moteur',
      action: () => t(v.damage < 0.15 ? 'Moteur en bon état. Niveaux d’huile et de liquide de refroidissement corrects.' : v.damage < 0.5 ? 'Le moteur a souffert : quelques fuites, puissance en baisse. Un passage au garage est conseillé.' : 'Moteur très endommagé. Faites réparer le véhicule au garage de Pine Creek Junction.', v.damage < 0.15 ? '' : 'warn') });
  }

  // ------------------------------------------------------------------ monter / descendre
  enter(v, seat = 'driver', door = 'door_fl') {
    const game = this.game, p = game.player;
    if (this.current || !v || !this.usable(v)) return false;
    if (v.isOpen('hood')) v.setPart('hood', false);
    this.current = v; v.occupants.driver = 'player'; v.asleep = false; p.driving = v; v.handbrake = false; this._enterT = game.time;
    game.input.setContext('vehicle');
    v.pulseDoor(door, 0.75);
    this._from.pos.copy(game.camera.position); this._from.quat.copy(game.camera.quaternion); this.blend = 0;
    this.camMode = 'interior'; this.camYaw = 0; this.camPitch = -0.04; this.chaseYaw = 0; this.chaseHead = v.yaw;
    if (game.weather && !game.weather.roofs.includes(v.roof)) game.weather.roofs.unshift(v.roof);
    game.events.emit('vehicle:enter', { vehicle: v, seat });
    if (!v.engineOn) game.events.emit('hud:toast', { text: `[${game.input.label('engine', 'vehicle')}] Démarrer le moteur · [${game.input.label('camera', 'vehicle')}] Changer de vue · [${game.input.label('interact', 'vehicle')}] Descendre`, time: 7 });
    return true;
  }

  exit() {
    const game = this.game, v = this.current;
    if (!v) return false;
    if (Math.abs(v.speed) > 1.2) { game.events.emit('hud:toast', { text: 'Arrêtez le véhicule avant de descendre.', kind: 'warn' }); return false; }
    const w = this.world;
    let spot = null;
    for (const [lx, lz] of v.def.points.exits) {
      v.toWorld(lx, 0, lz, _a); const g = w.groundAt(_a.x, _a.z, v.pos.y + 0.6, 0.6);
      if (Math.abs(g.y - v.pos.y) > 1.3 || (!g.platform && w.waterAt(_a.x, _a.z) - g.y > 1.0)) continue;
      _b.set(_a.x, g.y, _a.z); w.resolve(_b, 0.36, g.y + 0.3, g.y + 1.7);
      if (Math.hypot(_b.x - _a.x, _b.z - _a.z) < 0.3) { spot = { x: _b.x, y: g.y, z: _b.z, door: lx < 0 ? 'door_fr' : 'door_fl' }; break; }
    }
    if (!spot) { game.events.emit('hud:toast', { text: 'Impossible de descendre ici : les portières sont bloquées.', kind: 'warn' }); return false; }
    v.stopEngine('exit'); v.pulseDoor(spot.door, 0.8);
    this._leave(false);
    game.player.teleport(spot.x, spot.z, v.yaw + Math.PI, spot.y);
    game.events.emit('vehicle:exit', { vehicle: v });
    return true;
  }
  _leave(silent) {
    const game = this.game, v = this.current; if (!v) return;
    v.occupants.driver = null; v.handbrake = true; v.throttle = v.brake = v.steerIn = 0; v.lights.blinkL = v.lights.blinkR = false;
    this.current = null; game.player.driving = false;
    if (game.weather) { const i = game.weather.roofs.indexOf(v.roof); if (i >= 0) game.weather.roofs.splice(i, 1); }
    if (game.state === 'playing' && !game.uiOpen) game.input.setContext('foot');
    const fov = game.config.data.fov; if (game.camera.fov !== fov) { game.camera.fov = fov; game.camera.updateProjectionMatrix(); }
    if (silent) v.stopEngine('reset');
  }

  // ------------------------------------------------------------------ station-service
  _pump(e) {
    const game = this.game, t = (text, kind, title) => game.events.emit('hud:toast', { text, kind, title });
    if (this.fuelling) { this._endFuel('Distribution arrêtée'); return; }
    const pos = e.pos || game.player.pos, v = this.nearest(pos, 8);
    if (!v) { t('Garez le véhicule à côté de la pompe pour faire le plein.', 'warn', 'Carburant'); return; }
    if (v.engineOn) { t('Coupez le moteur avant de faire le plein.', 'warn', 'Carburant'); return; }
    if (v.fuel > v.fuelMax - 0.5) { t('Le réservoir est déjà plein.', '', 'Carburant'); return; }
    const eco = game.economy, price = FUEL_PRICES.petrol;
    if (eco && !eco.unlimited && eco.money < price) { t('Solde insuffisant pour acheter du carburant.', 'warn', 'Carburant'); return; }
    this.fuelling = { v, pos: new THREE.Vector3().copy(pos), litres: 0, price, max: eco && !eco.unlimited ? eco.money / price : Infinity };
    if (game.buildings) game.buildings.pump = { litres: 0, total: 0, price };
    game.events.emit('fuel:start', { vehicle: v });
    t('Remplissage en cours… Utilisez de nouveau la pompe pour arrêter.', '', 'Carburant');
  }
  _endFuel(reason) {
    const game = this.game, f = this.fuelling; if (!f) return;
    this.fuelling = null;
    const cost = Math.round(f.litres * f.price * 100) / 100;
    if (f.litres > 0.01 && game.economy && game.economy.spend) game.economy.spend(cost, 'Carburant');
    game.events.emit('fuel:done', { vehicle: f.v, litres: f.litres, cost });
    game.events.emit('hud:toast', { title: 'Carburant', text: `${reason} : ${f.litres.toFixed(1).replace('.', ',')} L pour ${cost.toFixed(2).replace('.', ',')} cr.` });
  }

  // ------------------------------------------------------------------ boucle
  fixedUpdate(h) { if (!this.game.simulating || this.game.state !== 'playing') return; for (const v of this.list) v.step(h); }

  update(dt, rdt) {
    const game = this.game, input = game.input, v = this.current;
    // Phares allumés : l'œil s'adapte (l'exposition de nuit redescend), au volant comme à côté du véhicule.
    if (game.env) { let adapt = 0; for (const o of this.list) if (o.lights.head > 0) adapt = Math.max(adapt, o === v ? 1 : clamp(1.2 - o.pos.distanceTo(game.player.pos) / 22, 0, 0.7)); game.env.headAdapt = adapt; }
    if (this._pendingEnter) { const pv = this.byId(this._pendingEnter); this._pendingEnter = null; if (pv && game.state === 'playing') { this.enter(pv); this.blend = 1; pv.parts.door_fl.timer = 0; pv.setPart('door_fl', false, true); } }
    if (v) {
      if (game.controlling) {
        const ax = input.padAxes || {};
        v.throttle = Math.max(input.down('throttle') ? 1 : 0, ax.rt || 0); v.brake = Math.max(input.down('brake') ? 1 : 0, ax.lt || 0);
        const key = (input.down('steerLeft') ? 1 : 0) - (input.down('steerRight') ? 1 : 0);
        v.steerIn = Math.abs(ax.lx || 0) > 0.02 ? -ax.lx : key;
        v.handbrake = input.down('handbrake');
        if (input.pressed('engine')) { if (v.engineOn || v.starting > 0) v.stopEngine('key'); else v.startEngine(); }
        if (input.pressed('headlights')) { v.lights.head = (v.lights.head + 1) % 3; this._toast(['Feux éteints', 'Feux de croisement', 'Feux de route'][v.lights.head]); game.events.emit('vehicle:switch', { vehicle: v }); }
        if (input.pressed('wipers')) { v.wipers = (v.wipers + 1) % 3; this._toast(['Essuie-glaces arrêtés', 'Essuie-glaces : lent', 'Essuie-glaces : rapide'][v.wipers]); game.events.emit('vehicle:switch', { vehicle: v }); }
        if (input.pressed('blinkLeft')) { v.lights.blinkL = !v.lights.blinkL; v.lights.blinkR = false; }
        if (input.pressed('blinkRight')) { v.lights.blinkR = !v.lights.blinkR; v.lights.blinkL = false; }
        if (input.pressed('hazards')) v.lights.hazards = !v.lights.hazards;
        if (input.pressed('awd')) { v.awd = !v.awd; this._toast(v.awd ? 'Quatre roues motrices enclenchées' : 'Propulsion (deux roues motrices)'); }
        if (input.pressed('horn')) { game.events.emit('vehicle:horn', { vehicle: v }); if (game.wildlife) game.wildlife.scare(v.pos, 140, 1, 'horn'); }
        if (input.pressed('radio')) { v.radio = !v.radio; game.events.emit('vehicle:radio', { vehicle: v, on: v.radio }); this._toast(v.radio ? 'Radio allumée' : 'Radio éteinte'); }
        if (input.pressed('camera')) { this.camMode = CAMS[(CAMS.indexOf(this.camMode) + 1) % CAMS.length]; this._toast(CAM_LABEL[this.camMode]); this.camYaw = 0; this.chaseYaw = 0; }
        if (v.throttle > 0.5 && !v.engineOn && v.starting <= 0 && game.time - v._hintT > 6) { v._hintT = game.time; this._toast(`Moteur arrêté — [${input.label('engine', 'vehicle')}] pour démarrer`); }
        // Clignotant : retour automatique quand le volant revient après un virage.
        if ((v.lights.blinkL || v.lights.blinkR) && !v.lights.hazards) { if (Math.abs(v.steer) > 0.2) v._turned = true; else if (v._turned && Math.abs(v.steer) < 0.04) { v._turned = false; v.lights.blinkL = v.lights.blinkR = false; } } else v._turned = false;
        // La touche qui vient de faire monter ne doit pas faire redescendre dans la même image.
        if (input.pressed('interact') && game.time - (this._enterT || 0) > 0.25) { this.exit(); }
      } else { v.throttle = 0; v.brake = 0; v.steerIn = 0; }
    }
    for (const c of this.list) c.render(rdt);
    const cur = this.current;
    if (cur) {
      const p = game.player; p.pos.copy(cur.pos); p.vel.copy(cur.vel);
      cur.roof.x = cur.pos.x; cur.roof.z = cur.pos.z; cur.roof.rot = -cur.yaw; cur.roof.top = cur.pos.y + cur.def.height;
      this._camera(cur, rdt);
    }
    if (this.fuelling) {
      const f = this.fuelling, add = f.v.refuel(Math.min(1.5 * dt, f.max - f.litres)); f.litres += add;
      if (game.buildings) game.buildings.pump = { litres: f.litres, total: f.litres * f.price, price: f.price };
      const far = game.player.pos.distanceTo(f.pos) > 6 || f.v.pos.distanceTo(f.pos) > 9;
      if (f.v.fuel >= f.v.fuelMax - 0.01) this._endFuel('Plein terminé'); else if (f.litres >= f.max - 0.01) this._endFuel('Solde épuisé'); else if (far || f.v.engineOn || this.current) this._endFuel('Distribution interrompue');
    }
    this._hudTick(cur);
  }

  _toast(text) { this.game.events.emit('hud:toast', { text, time: 2.6 }); }

  _camera(v, rdt) {
    const game = this.game, cam = game.camera, w = this.world;
    const look = game.controlling ? game.input.lookDelta(rdt) : { x: 0, y: 0 };
    const moved = Math.abs(look.x) + Math.abs(look.y) > 1e-5; this._idle = moved ? 0 : this._idle + rdt;
    const pos = _a, quat = _q2; let fov = game.config.data.fov;
    if (this.camMode === 'chase') {
      this.chaseYaw -= look.x; this.chasePitch = clamp(this.chasePitch - look.y, -1.1, 0.35);
      if (this._idle > 1.6 && Math.abs(v.speed) > 2) { this.chaseYaw = damp(this.chaseYaw, 0, 2.2, rdt); this.chasePitch = damp(this.chasePitch, -0.2, 1.2, rdt); }
      this.chaseHead += angleDelta(this.chaseHead, v.yaw) * (1 - Math.exp(-5 * rdt));
      const yaw = this.chaseHead + this.chaseYaw, cp = Math.cos(this.chasePitch), dist = 7.4 + v.speedKmh * 0.012;
      _b.set(v.pos.x, v.pos.y + 1.55, v.pos.z);
      pos.set(_b.x - Math.sin(yaw) * cp * dist, _b.y - Math.sin(this.chasePitch) * dist, _b.z - Math.cos(yaw) * cp * dist);
      const floor = Math.max(w.groundAt(pos.x, pos.z, 1e9).y, w.waterAt(pos.x, pos.z)) + 0.55; if (pos.y < floor) pos.y = floor;
      _m.lookAt(pos, _b, THREE.Object3D.DEFAULT_UP); quat.setFromRotationMatrix(_m);
      fov += clamp(v.speedKmh / 130, 0, 1) * 7;
    } else {
      const lim = this.camMode === 'interior' ? 2.5 : 1.1;
      this.camYaw = clamp(this.camYaw - look.x, -lim, lim); this.camPitch = clamp(this.camPitch - look.y, -1.0, 0.75);
      if (this._idle > 2.5 && Math.abs(v.speed) > 4) { this.camYaw = damp(this.camYaw, 0, 1.5, rdt); this.camPitch = damp(this.camPitch, -0.04, 1.5, rdt); }
      v.anchorPos(this.camMode === 'interior' ? 'eye_driver' : this.camMode === 'hood' ? 'cam_hood' : 'cam_bumper', pos);
      quat.copy(v.quat).multiply(_q.setFromEuler(_e.set(this.camPitch, Math.PI + this.camYaw, 0)));
      if (this.camMode === 'interior') fov += clamp(v.speedKmh / 130, 0, 1) * 3;
    }
    if (this.blend < 1) {
      this.blend = Math.min(1, this.blend + rdt / 0.65); const k = smoothstep(0, 1, this.blend);
      pos.lerpVectors(this._from.pos, pos, k); quat.copy(_q.copy(this._from.quat).slerp(quat, k));
    }
    cam.position.copy(pos); cam.quaternion.copy(quat);
    if (Math.abs(cam.fov - fov) > 0.01) { cam.fov = damp(cam.fov, fov, 6, rdt || 0.016); cam.updateProjectionMatrix(); }
    cam.updateMatrixWorld();
    _v.set(0, 0, -1).applyQuaternion(quat); game.player.yaw = Math.atan2(-_v.x, -_v.z); game.player.bodyYaw = game.player.yaw;
  }

  // ------------------------------------------------------------------ affichage tête haute
  _hud() {
    const root = document.getElementById('hud'); if (!root || this.hRoot) return;
    this.hSpeed = el('div', { class: 'veh-speed', text: '0' }); this.hGear = el('div', { class: 'veh-gear', text: 'P' });
    this.hFuel = el('div', { class: 'gauge-fill' }); this.hIcons = el('div', { class: 'veh-icons' });
    this.hRoot = el('div', { class: 'veh-hud hidden' }, [el('div', { class: 'veh-row' }, [this.hSpeed, el('div', { class: 'veh-unit', text: 'km/h' }), this.hGear]),
      el('div', { class: 'gauge' }, [el('div', { class: 'gauge-label', text: 'Carburant' }), el('div', { class: 'gauge-bar' }, this.hFuel)]), this.hIcons]);
    root.append(this.hRoot);
  }
  _hudTick(v) {
    if (!this.hRoot) { this._hud(); if (!this.hRoot) return; }
    const show = !!v && this.game.config.hud.vehicle !== false;
    if (show !== this._hShown) { this._hShown = show; this.hRoot.classList.toggle('hidden', !show); }
    if (!show) return;
    const sp = String(Math.round(v.speedKmh)); if (sp !== this._hs) { this._hs = sp; this.hSpeed.textContent = sp; }
    const g = !v.engineOn ? '—' : v.gear < 0 ? 'R' : 'D' + v.gear; if (g !== this._hg) { this._hg = g; this.hGear.textContent = g; }
    const f = Math.round(v.fuel / v.fuelMax * 100); if (f !== this._hf) { this._hf = f; this.hFuel.style.width = f + '%'; this.hFuel.classList.toggle('low', f < 13); }
    const L = v.lights, ic = [(L.hazards || L.blinkL) && v.blinkOn ? '◄' : '', L.head === 2 ? 'ROUTE' : L.head === 1 ? 'FEUX' : '', v.awd ? '4×4' : '', v.handbrake ? 'FREIN À MAIN' : '', v.wipers ? 'ESSUIE-GLACES' : '', !v.engineOn ? 'MOTEUR COUPÉ' : '', (L.hazards || L.blinkR) && v.blinkOn ? '►' : ''].filter(Boolean).join('  ·  ');
    if (ic !== this._hi) { this._hi = ic; this.hIcons.textContent = ic; }
  }

  // ------------------------------------------------------------------ sauvegarde
  serialize() {
    return { driving: this.current ? this.current.id : null, cam: this.camMode, active: this.active, list: this.list.map((v) => ({ id: v.id, paint: v.paint, x: v.pos.x, y: v.pos.y, z: v.pos.z, yaw: v.yaw, fuel: v.fuel, dirt: v.dirt, damage: v.damage, odo: v.odo, temp: v.temp,
      head: v.lights.head, awd: v.awd, wipers: v.wipers, engine: v.engineOn, cargo: v.cargo, open: Object.keys(v.parts).filter((k) => k !== 'door_fl' && k !== 'door_fr' && v.isOpen(k)) })) };
  }
  deserialize(data) {
    if (!data || !data.list) return;
    if (this.current) this._leave(true);
    if (data.active && this.byId(data.active) && data.active !== this.active) { this.active = data.active; for (const v of this.list) this._place(v); }
    for (const s of data.list) {
      const v = this.byId(s.id); if (!v) continue;
      if (s.paint) v.setPaint(s.paint);
      Object.assign(v, { fuel: s.fuel, dirt: s.dirt, damage: s.damage, odo: s.odo, temp: s.temp || 0, awd: !!s.awd, wipers: s.wipers || 0, cargo: s.cargo || [], engineOn: !!s.engine && s.fuel > 0, gear: 1 });
      v.lights = { head: s.head || 0, hazards: false, blinkL: false, blinkR: false };
      for (const k in v.parts) v.setPart(k, (s.open || []).includes(k), true);
      v.teleport(s.x, s.z, s.yaw, s.y);
    }
    if (data.cam && CAMS.includes(data.cam)) this._cam0 = data.cam;
    this._pendingEnter = data.driving || null;
  }
}
