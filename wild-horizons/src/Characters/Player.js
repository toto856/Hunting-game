// Joueur : déplacement à pied (marche, course, accroupi, couché, saut, nage), collisions,
// caméra à la première et à la troisième personne, jumelles, lampe, endurance.
import * as THREE from 'three';
import { clamp, lerp, damp, dampAngle, smoothstep } from '../Core/MathUtil.js';

const STANCE = { stand: { eye: 1.68, height: 1.82, speed: 2.25 }, crouch: { eye: 1.02, height: 1.15, speed: 1.15 }, prone: { eye: 0.36, height: 0.5, speed: 0.48 } };
const RADIUS = 0.33, RUN = 5.4, GRAVITY = 16, JUMP = 5.0, STEP = 0.55;

export class Player {
  constructor() {
    this.pos = new THREE.Vector3(); this.vel = new THREE.Vector3();
    this.yaw = 0; this.pitch = 0; this.bodyYaw = 0;
    this.stance = 'stand'; this.eye = STANCE.stand.eye;
    this.grounded = true; this.swimming = false; this.wading = 0;
    this.stamina = 1; this.running = false; this.speed = 0;
    this.mode = 'fp'; this.tpDist = 3.4;
    this.driving = false; this.frozen = false; this.indoors = null;
    this.binoculars = false; this.zoom = 8; this.lampOn = false;
    this.noise = 0; this.visibility = 1; this.surface = 'grass';
    this.bob = 0; this.bobAmp = 0; this.landDip = 0; this.stride = 0; this.sway = 0;
    this.fovKick = 0; this.aimFov = 0;       // réglé par d'autres systèmes (arme, appareil photo)
    this.cameraOverride = null;              // fonction(camera, dt) : prend la main sur la caméra (cinématique, mode photo)
    this.distanceWalked = 0;
  }

  async init(game) {
    this.world = game.world;
    this.lamp = new THREE.SpotLight(0xfff1d6, 0, 46, 0.42, 0.55, 1.4);
    this.lamp.castShadow = false; this.lamp.position.set(0.18, -0.12, 0.05); this.lamp.target.position.set(0.1, -0.1, -8);
    game.camera.add(this.lamp, this.lamp.target);
    game.camera.layers.enable(1);
    const h = this.world.padById.house;
    this.teleport(h.x + 6, h.z + 12, Math.PI * 0.5);
  }

  teleport(x, z, yaw, y) {
    this.pos.set(x, y !== undefined ? y : this.world.groundAt(x, z, 1e9).y, z);
    this.vel.set(0, 0, 0); if (yaw !== undefined) { this.yaw = yaw; this.bodyYaw = yaw; } this.grounded = true;
    this._syncCamera(0);
  }
  headPosition(out = new THREE.Vector3()) { return out.set(this.pos.x, this.pos.y + this.eye, this.pos.z); }
  forward(out = new THREE.Vector3()) { return out.set(-Math.sin(this.yaw), 0, -Math.cos(this.yaw)); }
  get height() { return STANCE[this.stance].height; }

  setStance(s) {
    if (s === this.stance) return;
    // Se relever exige de la place au-dessus de la tête.
    if (STANCE[s].height > STANCE[this.stance].height && this.world.ceilingAt(this.pos.x, this.pos.z, this.pos.y + 0.3) < this.pos.y + STANCE[s].height) return;
    this.stance = s; this.game.events.emit('player:stance', s);
  }

  update(dt, rdt) {
    const game = this.game, input = game.input;
    if (this.driving) { this._lamp(rdt); return; }
    const control = game.controlling && !this.frozen && !this.cameraOverride;
    // --- Regard ---
    if (control) {
      const look = input.lookDelta(rdt);
      const zoomK = this.binoculars ? 1 / (this.zoom * 0.8) : this.aimFov ? clamp(this.aimFov / 55, 0.07, 1) : 1;
      this.yaw -= look.x * zoomK; this.pitch = clamp(this.pitch - look.y * zoomK, -1.5, 1.5);
      if (input.pressed('camera')) { this.mode = this.mode === 'fp' ? 'tp' : 'fp'; game.events.emit('player:camera', this.mode); }
      if (input.pressed('crouch')) this.setStance(this.stance === 'crouch' ? 'stand' : 'crouch');
      if (input.pressed('prone')) this.setStance(this.stance === 'prone' ? 'stand' : 'prone');
      if (input.pressed('binoculars')) this.setBinoculars(!this.binoculars);
      if (input.pressed('lamp')) { this.lampOn = !this.lampOn; game.events.emit('player:lamp', this.lampOn); }
      if (this.binoculars && input.mouse.wheel) this.zoom = clamp(this.zoom * (input.mouse.wheel < 0 ? 1.18 : 0.85), 4, 14);
      else if (this.mode === 'tp' && input.mouse.wheel) this.tpDist = clamp(this.tpDist + Math.sign(input.mouse.wheel) * 0.4, 1.6, 7);
    }
    this._lamp(rdt);
    if (dt <= 0) { this._syncCamera(rdt); return; }
    // --- Déplacement ---
    const mv = control ? input.moveVector() : { x: 0, y: 0 };
    const w = this.world, st = STANCE[this.stance];
    const waterY = w.waterAt(this.pos.x, this.pos.z), ground = w.groundAt(this.pos.x, this.pos.z, this.pos.y + 0.1, STEP);
    const depth = waterY === -Infinity ? 0 : Math.max(0, waterY - ground.y);
    this.swimming = depth > 1.35 && this.pos.y < waterY - 1.0 + 0.05;
    this.wading = this.swimming ? 1 : clamp(depth / 1.2, 0, 1);
    const wantRun = control && input.down('run') && mv.y > 0.3 && this.stance === 'stand' && this.stamina > 0.03 && !this.swimming && !this.binoculars;
    this.running = wantRun;
    let target = this.swimming ? 1.3 : wantRun ? RUN : st.speed;
    target *= 1 - this.wading * 0.55;
    // La pente ralentit la montée.
    const fx = -Math.sin(this.yaw), fz = -Math.cos(this.yaw), rx = Math.cos(this.yaw), rz = -Math.sin(this.yaw);
    let wx = fx * mv.y + rx * mv.x, wz = fz * mv.y + rz * mv.x;
    const wl = Math.hypot(wx, wz); if (wl > 1) { wx /= wl; wz /= wl; }
    if (wl > 0.01 && this.grounded) {
      const ahead = w.groundAt(this.pos.x + wx * 0.8, this.pos.z + wz * 0.8, this.pos.y + 0.6, STEP).y - ground.y;
      target *= clamp(1 - Math.max(0, ahead) * 0.55, 0.35, 1) * (mv.y < -0.2 ? 0.7 : 1);
    }
    const accel = this.grounded || this.swimming ? (wl > 0.01 ? 11 : 14) : 2.2;
    this.vel.x = damp(this.vel.x, wx * target, accel, dt); this.vel.z = damp(this.vel.z, wz * target, accel, dt);
    if (this.swimming) {
      this.vel.y = damp(this.vel.y, (waterY - 1.32 - this.pos.y) * 3, 6, dt);
    } else {
      this.vel.y -= GRAVITY * dt;
      if (control && input.pressed('jump') && this.grounded && this.stance !== 'prone' && this.stamina > 0.08) {
        if (this.stance === 'crouch') this.setStance('stand');
        else { this.vel.y = JUMP; this.grounded = false; this.stamina = Math.max(0, this.stamina - 0.06); game.events.emit('player:jump', {}); }
      }
    }
    // Pente trop raide : on glisse.
    if (this.grounded && !ground.platform) {
      const n = w.normalAt(this.pos.x, this.pos.z, _n);
      if (n.y < 0.62) { const k = (0.62 - n.y) * 30 * dt; this.vel.x += n.x * k; this.vel.z += n.z * k; }
    }
    const before = _b.copy(this.pos);
    this.pos.x += this.vel.x * dt; this.pos.z += this.vel.z * dt; this.pos.y += this.vel.y * dt;
    w.resolve(this.pos, RADIUS, this.pos.y + 0.35, this.pos.y + st.height);
    if (w.clampToBounds(this.pos)) game.events.emit('player:bounds', {});
    // Sol.
    const g = w.groundAt(this.pos.x, this.pos.z, this.pos.y + 0.05, this.grounded ? STEP : 0.25);
    const wasGrounded = this.grounded;
    if (this.swimming) this.grounded = false;
    else if (this.pos.y <= g.y + (this.grounded ? 0.3 : 0.0) && this.vel.y <= 0.01) {
      if (!wasGrounded) { const impact = -this.vel.y; this.landDip = Math.min(0.28, impact * 0.03); game.events.emit('player:land', { impact, surface: w.surfaceAt(this.pos.x, this.pos.z, this.pos.y + 0.3) }); }
      this.pos.y = this.grounded ? damp(this.pos.y, g.y, 26, dt) : g.y; if (this.pos.y < g.y) this.pos.y = g.y;
      this.vel.y = 0; this.grounded = true;
    } else this.grounded = false;
    // Plafond.
    const ceil = w.ceilingAt(this.pos.x, this.pos.z, this.pos.y + 0.4);
    if (this.pos.y + st.height > ceil && this.vel.y > 0) { this.vel.y = 0; this.pos.y = ceil - st.height; }
    // --- Endurance, bruit, pas ---
    const moved = Math.hypot(this.pos.x - before.x, this.pos.z - before.z);
    this.speed = moved / dt; this.distanceWalked += moved;
    if (this.running && this.speed > 3) this.stamina = Math.max(0, this.stamina - dt / 26);
    else this.stamina = Math.min(1, this.stamina + dt / (this.speed > 0.5 ? 22 : 11));
    if (this.grounded && this.speed > 0.3) {
      this.stride += moved; const len = this.running ? 2.1 : this.stance === 'stand' ? 1.45 : 1.0;
      if (this.stride > len / 2) { this.stride = 0; this.surface = w.surfaceAt(this.pos.x, this.pos.z, this.pos.y + 0.3); game.events.emit('player:step', { surface: this.surface, speed: this.speed, stance: this.stance, wading: this.wading }); }
    }
    const surfNoise = { forest: 0.9, grass: 0.6, gravel: 1.1, dirt: 0.7, asphalt: 0.5, snow: 0.8, mud: 0.9, water: 1.3, wood: 0.9, rock: 0.6 }[this.surface] || 0.7;
    const stanceNoise = this.stance === 'stand' ? 1 : this.stance === 'crouch' ? 0.4 : 0.2;
    this.noise = damp(this.noise, clamp(this.speed / RUN, 0, 1.2) * surfNoise * stanceNoise * (this.noiseMod || 1), 5, dt);
    this.visibility = (this.stance === 'stand' ? 1 : this.stance === 'crouch' ? 0.55 : 0.25) * (0.55 + 0.45 * clamp(this.speed / 2.5, 0, 1)) * (this.visMod || 1);
    this.eye = damp(this.eye, st.eye, 9, dt);
    this.bodyYaw = dampAngle(this.bodyYaw, this.yaw, 8, dt);
    this.bobAmp = damp(this.bobAmp, this.grounded ? clamp(this.speed / RUN, 0, 1) : 0, 8, dt);
    this.bob += moved * (this.running ? 2.6 : 3.6);
    this.landDip = damp(this.landDip, 0, 7, dt);
    this.sway += dt;
    this._syncCamera(rdt);
  }

  setBinoculars(on) {
    if (on && this.driving) return;
    this.binoculars = on;
    const fx = this.game.postfx; if (fx) { fx.mask = on ? 1 : 0; fx.maskAperture = 0.47; }
    this.game.events.emit('player:binoculars', on);
  }

  _lamp(rdt) { this.lamp.intensity = damp(this.lamp.intensity, this.lampOn ? 30 : 0, 14, rdt); if (this.game.env) this.game.env.lampAdapt = this.lampOn ? 0.8 : 0; }

  _syncCamera(rdt) {
    const game = this.game, cam = game.camera;
    if (this.cameraOverride) { this.cameraOverride(cam, rdt); return; }
    const fovBase = game.config.data.fov;
    const targetFov = this.binoculars ? fovBase / this.zoom : this.aimFov ? this.aimFov : fovBase + (this.running ? 4 : 0) + this.fovKick;
    if (Math.abs(cam.fov - targetFov) > 0.01) { cam.fov = damp(cam.fov, targetFov, this.binoculars ? 18 : 9, rdt || 0.016); cam.updateProjectionMatrix(); }
    const headBob = game.config.controls.headBob !== false ? 1 : 0;
    const by = Math.sin(this.bob * 2) * 0.028 * this.bobAmp * headBob, bx = Math.cos(this.bob) * 0.02 * this.bobAmp * headBob;
    const breath = Math.sin(this.sway * 1.3) * 0.004 * (1 + (1 - this.stamina) * 5);
    const zoomSway = this.binoculars ? (0.0016 + (1 - this.stamina) * 0.004) * (this.stance === 'prone' ? 0.25 : this.stance === 'crouch' ? 0.55 : 1) : 0;
    const eyeY = this.pos.y + this.eye + by - this.landDip + breath + (this.swimming ? Math.sin(this.sway * 1.9) * 0.03 : 0);
    if (this.mode === 'fp' || this.binoculars) {
      cam.position.set(this.pos.x + Math.cos(this.yaw) * bx, eyeY, this.pos.z - Math.sin(this.yaw) * bx);
      cam.rotation.set(this.pitch + Math.sin(this.sway * 0.9) * zoomSway, this.yaw + Math.cos(this.sway * 0.7) * zoomSway, -bx * 0.6);
    } else {
      // Troisième personne : caméra derrière l'épaule, ramenée devant les obstacles.
      const cp = Math.cos(this.pitch), dirx = Math.sin(this.yaw) * cp, diry = -Math.sin(this.pitch), dirz = Math.cos(this.yaw) * cp;
      _o.set(this.pos.x + Math.cos(this.yaw) * 0.45, eyeY + 0.12, this.pos.z - Math.sin(this.yaw) * 0.45);
      _d.set(dirx, diry, dirz).normalize();
      const hit = this.world.raycast(_o, _d, this.tpDist + 0.3, { ignore: 'tree' });
      const d = hit ? Math.max(0.4, hit.dist - 0.3) : this.tpDist;
      cam.position.copy(_o).addScaledVector(_d, d);
      cam.rotation.set(this.pitch, this.yaw, 0);
    }
    cam.updateMatrixWorld();
  }

  serialize() { return { x: this.pos.x, y: this.pos.y, z: this.pos.z, yaw: this.yaw, pitch: this.pitch, stance: this.stance, stamina: this.stamina, mode: this.mode, lamp: this.lampOn, walked: this.distanceWalked }; }
  deserialize(d) {
    this.pos.set(d.x, d.y, d.z); this.yaw = d.yaw || 0; this.pitch = d.pitch || 0; this.stance = d.stance || 'stand'; this.stamina = d.stamina ?? 1; this.mode = d.mode || 'fp'; this.lampOn = !!d.lamp; this.distanceWalked = d.walked || 0;
    this.vel.set(0, 0, 0); this._syncCamera(0);
  }
}
const _n = new THREE.Vector3(), _b = new THREE.Vector3(), _o = new THREE.Vector3(), _d = new THREE.Vector3();
