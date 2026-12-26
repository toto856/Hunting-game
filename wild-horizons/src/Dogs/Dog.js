// Chien de compagnie (Labrador) : ordres, quête à l'odeur, arrêt, besoins et affection, voyage en voiture.
import * as THREE from 'three';
import { clone as cloneSkinned } from 'three/addons/utils/SkeletonUtils.js';
import { addFur } from '../Animals/Fur.js';
import { clamp, damp, dampAngle, angleDelta } from '../Core/MathUtil.js';
import { el } from '../UI/Dom.js';

export async function register(game) { game.addSystem('dog', new Dog(), 24); }

const TAU = Math.PI * 2;
export const DOG_COMMANDS = [
  { id: 'follow', label: 'Au pied', hint: 'Le chien vous suit de près.' },
  { id: 'sit', label: 'Assis', hint: 'Il s’assoit et attend.' },
  { id: 'lie', label: 'Couché', hint: 'Il se couche et reste discret.' },
  { id: 'stay', label: 'Pas bouger', hint: 'Il garde sa place jusqu’au prochain ordre.' },
  { id: 'search', label: 'Cherche', hint: 'Il remonte une piste et marque l’arrêt devant le gibier.' },
  { id: 'free', label: 'Va jouer', hint: 'Il explore librement autour de vous.' },
  { id: 'car', label: 'En voiture', hint: 'Il saute dans le véhicule.' },
];
const SPEED = { walk: 1.21, trot: 2.62, run: 5.21, sniff: 0.73, swim: 0.9 };
const _v = new THREE.Vector3(), _a = new THREE.Vector3(), _b = new THREE.Vector3();

export class Dog {
  constructor() {
    this.name = 'Ruby'; this.breed = 'Labrador'; this.pos = new THREE.Vector3(); this.yaw = 0; this.speed = 0;
    this.state = 'sleep'; this.order = 'follow'; this.pose = 'sleep'; this.timer = 0; this.affection = 58; this.hunger = 0.25; this.energy = 1; this.wet = 0;
    this.target = null; this.pointing = null; this.inVehicle = null; this.loaded = false; this._stuck = 0; this._clip = ''; this._once = 0; this._scan = 0; this._wander = new THREE.Vector3(); this._barkT = 0;
  }

  async init(game) {
    this.game = game; this.world = game.world;
    try {
      const gltf = await game.assets.gltf('models/animals/labrador.glb');
      const root = this.root = new THREE.Group(); root.name = 'dog';
      const model = this.model = cloneSkinned(gltf.scene); root.add(model);
      model.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; o.frustumCulled = false; } });
      // Poil court et dense du labrador (pelage en couches, voir Animals/Fur.js).
      this.furs = []; const coats = []; model.traverse((o) => { if (o.isSkinnedMesh && o.material && /_body$/.test(o.material.name)) coats.push(o); });
      for (const o of coats) { const f = addFur(o, { length: 0.013, density: 400, tail: 1.3 }); if (f) this.furs.push(f); }
      this.mixer = new THREE.AnimationMixer(model); this.actions = {};
      for (const c of gltf.animations) this.actions[c.name] = this.mixer.clipAction(c);
      game.scene.add(root); this.loaded = true;
    } catch (err) { console.error('[chien] modèle indisponible :', err); return; }
    this._home();
    const ix = game.interact, head = new THREE.Vector3();
    ix.add({ pos: () => head.set(this.pos.x + Math.sin(this.yaw) * 0.3, this.pos.y + 0.5, this.pos.z + Math.cos(this.yaw) * 0.3), radius: 2.2, aim: 0.6, priority: 1, enabled: () => !this.inVehicle,
      label: () => `Caresser ${this.name}`, action: () => this.pet(), secondaryLabel: 'Donner une friandise', secondary: () => this.feed() });
    game.events.on('game:new', () => { this.affection = 58; this.hunger = 0.25; this.energy = 1; this.inVehicle = null; this._home(); });
    game.events.on('vehicle:enter', ({ vehicle }) => { if (this.state !== 'sleep' && this.order !== 'stay' && this.pos.distanceTo(vehicle.pos) < 14) this._board(vehicle); });
    game.events.on('vehicle:exit', ({ vehicle }) => { if (this.inVehicle === vehicle) this._unboard(); });
    game.events.on('animal:down', ({ animal }) => { if (this.order === 'search' || this.order === 'follow') this._lastDown = animal; });
    game.events.on('weapon:fire', () => { if (this.state === 'sleep') this._wake(); });
  }

  _home() {
    const sp = this.game.buildings && this.game.buildings.spawn ? this.game.buildings.spawn('dog') : null;
    if (sp) { this.pos.copy(sp.pos); this.yaw = sp.yaw + Math.PI; this.homePos = sp.pos.clone(); this.state = 'sleep'; this.order = 'follow'; this.pose = 'sleep'; }
    else { const p = this.game.player.pos; this.pos.set(p.x + 1.5, p.y, p.z + 1); this.state = 'follow'; this.pose = 'idle'; }
    this._apply();
  }

  // ------------------------------------------------------------------ ordres
  command(id, quiet) {
    const game = this.game, t = (text) => { if (!quiet) game.events.emit('hud:toast', { title: this.name, text, time: 3.2 }); };
    if (!this.loaded) return false;
    if (id === 'come') id = 'follow';
    if (this.inVehicle && id !== 'car') { if (!game.player.driving) this._unboard(); else { t('Elle attend sagement sur la banquette.'); return false; } }
    if (this.state === 'sleep') this._wake();
    // Obéissance : un chien peu attaché ou affamé obéit moins vite.
    const obey = clamp(0.45 + this.affection / 120 - this.hunger * 0.25, 0.3, 1);
    this._delay = (1 - obey) * 1.6;
    this.order = id; this.pointing = null; this.target = null;
    if (id === 'follow') { this.state = 'follow'; t('Au pied !'); }
    else if (id === 'sit') { this.state = 'hold'; this.pose = 'sit'; t('Assis.'); }
    else if (id === 'lie') { this.state = 'hold'; this.pose = 'lie'; t('Couché.'); }
    else if (id === 'stay') { this.state = 'hold'; this.pose = this.pose === 'lie' ? 'lie' : 'sit'; t('Pas bouger.'); }
    else if (id === 'free') { this.state = 'free'; this.timer = 0; t('Va jouer !'); }
    else if (id === 'search') { this.state = 'search'; this._scan = 0; t('Cherche !'); }
    else if (id === 'car') {
      const v = game.vehicles && game.vehicles.nearest(this.pos, 60);
      if (!v) { t('Aucun véhicule à proximité.'); this.order = 'follow'; this.state = 'follow'; return false; }
      this.state = 'toCar'; this.target = v; t('En voiture !');
    }
    game.events.emit('dog:command', { command: id }); game.events.emit('dog:state', { state: this.state });
    return true;
  }
  pet() {
    if (this.state === 'sleep') this._wake();
    this.affection = clamp(this.affection + 2.5, 0, 100); this._playOnce('pet', 2.2); this._face(this.game.player.pos);
    this.game.events.emit('dog:pet', {}); this.game.events.emit('hud:toast', { title: this.name, text: this.affection > 80 ? 'Elle se colle contre vous en remuant la queue.' : 'Elle apprécie la caresse.', time: 2.6 });
  }
  feed() {
    const game = this.game, inv = game.inventory;
    if (inv && inv.count && inv.count('dog_treat') <= 0) { game.events.emit('hud:toast', { title: this.name, text: 'Vous n’avez plus de friandises. On en trouve à la boutique de la station.', kind: 'warn' }); return; }
    if (inv && inv.remove) inv.remove('dog_treat', 1);
    if (this.state === 'sleep') this._wake();
    this.hunger = clamp(this.hunger - 0.35, 0, 1); this.affection = clamp(this.affection + 4, 0, 100); this._playOnce('eat', 2.4);
    game.events.emit('dog:fed', {}); game.events.emit('hud:toast', { title: this.name, text: 'Friandise avalée en deux secondes.', time: 2.6 });
  }
  whistle() { if (!this.loaded) return; if (this.state === 'sleep') this._wake(); this.command('follow', true); this.game.events.emit('dog:whistle', {}); this.game.events.emit('hud:toast', { title: this.name, text: 'Vous sifflez : elle revient au pied.', time: 2.4 }); }
  _wake() { if (this.state !== 'sleep') return; this.state = 'follow'; this.pose = 'idle'; this._playOnce('get_up', 1.1); this.game.events.emit('dog:wake', {}); }
  bark() { if (this._barkT > 0) return; this._barkT = 2.5; this._playOnce('bark', 0.9); this.game.events.emit('dog:bark', { pos: this.pos }); }

  _board(v) { this.inVehicle = v; v.occupants.dog = this; this.state = 'ride'; this.pose = 'sit'; this.game.events.emit('dog:state', { state: 'ride' }); }
  _unboard() {
    const v = this.inVehicle; if (!v) return;
    v.occupants.dog = null; this.inVehicle = null;
    v.toWorld(-1.9, 0, -0.2, _a); this.world.resolve(_a, 0.35, v.pos.y, v.pos.y + 0.8);
    this.pos.set(_a.x, this.world.groundAt(_a.x, _a.z, v.pos.y + 0.6, 0.6).y, _a.z);
    this.state = 'follow'; this.order = 'follow'; this.pose = 'idle'; this.root.quaternion.identity(); this._playOnce('shake', 1.2);
    this.game.events.emit('dog:state', { state: 'follow' });
  }

  // ------------------------------------------------------------------ animation
  _play(name, fade = 0.25, scale = 1) {
    const act = this.actions[name]; if (!act) return;
    act.timeScale = scale;
    if (this._clip === name) return;
    const prev = this.actions[this._clip]; this._clip = name;
    act.reset(); act.setLoop(THREE.LoopRepeat, Infinity); act.clampWhenFinished = false; act.play();
    if (prev && prev !== act) prev.crossFadeTo(act, fade, false);
  }
  _playOnce(name, time) { if (!this.actions[name]) return; this._once = time; this._onceClip = name; const a = this.actions[name]; const prev = this.actions[this._clip]; this._clip = name; a.reset(); a.timeScale = 1; a.setLoop(THREE.LoopRepeat, Infinity); a.play(); if (prev && prev !== a) prev.crossFadeTo(a, 0.2, false); }
  _face(p) { this.yaw = Math.atan2(p.x - this.pos.x, p.z - this.pos.z); }

  // ------------------------------------------------------------------ déplacement
  _moveTo(tx, tz, speed, dt, stopAt = 0.4) {
    const w = this.world, dx = tx - this.pos.x, dz = tz - this.pos.z, dist = Math.hypot(dx, dz);
    if (dist < stopAt) { this.speed = damp(this.speed, 0, 10, dt); return dist; }
    this.yaw = dampAngle(this.yaw, Math.atan2(dx, dz), 7, dt);
    this.speed = damp(this.speed, Math.min(speed, 0.6 + dist * 1.6), 5, dt);
    const ox = this.pos.x, oz = this.pos.z;
    this.pos.x += Math.sin(this.yaw) * this.speed * dt; this.pos.z += Math.cos(this.yaw) * this.speed * dt;
    const hit = w.resolve(this.pos, 0.28, this.pos.y + 0.15, this.pos.y + 0.6, this.inVehicle ? this.inVehicle.collider : null);
    const made = Math.hypot(this.pos.x - ox, this.pos.z - oz);
    this._stuck = hit && made < this.speed * dt * 0.35 ? this._stuck + dt : Math.max(0, this._stuck - dt * 0.5);
    if (hit && this._stuck > 0.25) this.yaw += (this._side || (this._side = Math.random() < 0.5 ? 1 : -1)) * 2.2 * dt; else if (this._stuck <= 0) this._side = 0;
    const g = w.groundAt(this.pos.x, this.pos.z, this.pos.y, 0.6), water = g.platform ? -Infinity : w.waterAt(this.pos.x, this.pos.z);
    this.swimming = water - g.y > 0.42;
    const ty = this.swimming ? water - 0.36 : g.y;
    this.pos.y = this.swimming || ty < this.pos.y - 0.6 ? damp(this.pos.y, ty, 8, dt) : ty;
    if (this.swimming) this.wet = 1;
    return dist;
  }
  // Rejoint le joueur hors de sa vue quand le chemin est vraiment bloqué (porte fermée, clôture).
  _catchUp() {
    const p = this.game.player, w = this.world, back = p.yaw;
    for (const d of [3.5, 5, 7]) for (const a of [0, 0.7, -0.7, 1.4, -1.4]) {
      _a.set(p.pos.x + Math.sin(back + a) * d, 0, p.pos.z + Math.cos(back + a) * d);
      const g = w.groundAt(_a.x, _a.z, p.pos.y + 0.5, 0.7); if (Math.abs(g.y - p.pos.y) > 1.2) continue;
      _b.copy(_a); w.resolve(_b, 0.3, g.y + 0.15, g.y + 0.6); if (Math.hypot(_b.x - _a.x, _b.z - _a.z) > 0.2) continue;
      this.pos.set(_a.x, g.y, _a.z); this._stuck = 0; return true;
    }
    return false;
  }

  update(dt, rdt) {
    if (!this.loaded) return;
    const game = this.game, input = game.input, p = game.player;
    if (game.controlling) {
      if (input.pressed('dogCome')) this.whistle();
      if (input.pressed('dogMenu')) this.openMenu();
    }
    if (dt <= 0) { this._apply(); return; }
    this.hunger = clamp(this.hunger + dt / 5400, 0, 1); this._barkT -= dt; this.wet = Math.max(0, this.wet - dt / 90);
    if (this.hunger > 0.9) this.affection = Math.max(0, this.affection - dt / 240);
    this.energy = clamp(this.energy + (this.speed > 3.5 ? -dt / 240 : dt / 300), 0.15, 1);
    if (this._delay > 0) { this._delay -= dt; this.speed = damp(this.speed, 0, 6, dt); this._anim(dt); this._apply(); return; }
    const dP = Math.hypot(p.pos.x - this.pos.x, p.pos.z - this.pos.z);
    const runSp = SPEED.run * (0.75 + 0.25 * this.energy);

    if (this.state === 'ride') {
      const v = this.inVehicle; if (!v) this.state = 'follow';
      else { v.anchorPos('dog_seat', this.pos); this.speed = 0; this.pose = 'sit'; this._anim(dt); this.root.position.copy(this.pos); this.root.quaternion.copy(v.quat); this.mixer.update(dt); return; }
    }
    if (this.state === 'sleep') {
      this.speed = 0; this.pose = 'sleep';
      if (dP < 1.6 && p.speed > 2.2) this._wake();
      const h = game.env ? game.env.time : 8; if (h > 7.2 && h < 20 && dP > 12) this._wake();
    } else if (this.state === 'follow') {
      this.pose = 'idle';
      // Place au pied : légèrement derrière, côté gauche du joueur.
      const fx = -Math.sin(p.yaw), fz = -Math.cos(p.yaw);
      const tx = p.pos.x - fx * 1.1 + fz * 0.9, tz = p.pos.z - fz * 1.1 - fx * 0.9;
      const d = Math.hypot(tx - this.pos.x, tz - this.pos.z);
      const sp = d > 14 ? runSp : d > 4.5 ? SPEED.trot * 1.25 : d > 1.2 ? Math.max(SPEED.walk, Math.min(p.speed * 1.1, SPEED.trot)) : 0;
      if (sp > 0 || this.speed > 0.3) this._moveTo(tx, tz, sp, dt, 0.9); else { this.speed = 0; if (dP < 3) this.yaw = dampAngle(this.yaw, Math.atan2(p.pos.x - this.pos.x, p.pos.z - this.pos.z), 1.2, dt); }
      if ((this._stuck > 3.5 && dP > 6) || dP > 90) { if (!p.driving) this._catchUp(); }
      if (p.driving && dP > 30) { this.state = 'hold'; this.pose = 'sit'; this.order = 'stay'; game.events.emit('hud:toast', { title: this.name, text: 'Elle s’assoit et vous regarde partir. Revenez la chercher ou rappelez-la.', time: 4 }); }
    } else if (this.state === 'hold') {
      this.speed = damp(this.speed, 0, 10, dt); this.timer += dt;
      if (this.pose === 'sit' && this.order === 'stay' && this.timer > 40) this.pose = 'lie';
      if (dP < 6) this.yaw = dampAngle(this.yaw, Math.atan2(p.pos.x - this.pos.x, p.pos.z - this.pos.z), 0.8, dt);
    } else if (this.state === 'free') {
      this.pose = 'idle'; this.timer -= dt;
      if (this.timer <= 0 || dP > 32) {
        const a = Math.random() * TAU, r = 6 + Math.random() * 16; this._wander.set(p.pos.x + Math.sin(a) * r, 0, p.pos.z + Math.cos(a) * r);
        this.timer = 4 + Math.random() * 7; this._sniff = Math.random() < 0.5;
      }
      const d = this._moveTo(this._wander.x, this._wander.z, this._sniff ? SPEED.walk : SPEED.trot, dt, 0.7);
      if (d < 0.7) this.pose = this._sniff ? 'sniff' : 'idle';
      if (this.speed > 2 && game.wildlife && (this._scan -= dt) <= 0) { this._scan = 1.5; game.wildlife.scare(this.pos, 16, 0.7, 'dog'); }
    } else if (this.state === 'search') this._search(dt, runSp);
    else if (this.state === 'toCar') {
      const v = this.target; if (!v) { this.state = 'follow'; }
      else { v.toWorld(-1.7, 0, 0, _a); const d = this._moveTo(_a.x, _a.z, runSp, dt, 0.8); if (d < 0.9 && Math.abs(v.speed) < 1) { this._board(v); v.pulseDoor('door_fr', 0.9); this.affection = clamp(this.affection + 0.5, 0, 100); } if (this._stuck > 5) this._catchUp(); }
    }
    this._anim(dt); this._apply(); this.mixer.update(dt);
    this._hudTick(); this._furTick(rdt);
  }
  // Pelage : couches pleines de près, réduites puis absentes au loin.
  _furTick(rdt) {
    if (!this.furs || !this.furs.length || (this._furT = (this._furT || 0) - rdt) > 0) return;
    this._furT = 0.4;
    const game = this.game, fq = game.quality.furShells | 0, fr = game.quality.furRange || 0, d = game.camera.position.distanceTo(this.pos);
    const n = !fq || d > fr ? 0 : d < fr * 0.5 ? fq : Math.max(6, Math.round(fq * 0.6));
    for (const f of this.furs) f.set(n, clamp((fr - d) / (fr * 0.3), 0.4, 1));
  }

  // Quête : cap sur l'animal le plus proche sous le vent, arrêt à bonne distance, aboiement devant un animal abattu.
  _search(dt, runSp) {
    const game = this.game, wl = game.wildlife, p = game.player;
    if (this.pointing) {
      const a = this.pointing; this.speed = damp(this.speed, 0, 12, dt); this.pose = 'point'; this._face(a.pos);
      const d = Math.hypot(a.pos.x - this.pos.x, a.pos.z - this.pos.z);
      if (!a.alive || a.state === 'flee' || d > 70) { this.pointing = null; this._scan = 2; this.pose = 'idle'; }
      return;
    }
    if ((this._scan -= dt) <= 0) {
      this._scan = 1.2; this.target = null;
      const range = 70 + this.affection * 0.9, env = game.env || {}, wind = env.wind || { x: 0, z: 0 };
      let best = null, bs = Infinity;
      if (this._lastDown && this._lastDown.pos && !this._lastDown.collected) best = this._lastDown;
      else if (wl) for (const a of wl.animals) {
        if (a.collected) continue;
        const dx = a.pos.x - this.pos.x, dz = a.pos.z - this.pos.z, d = Math.hypot(dx, dz); if (d > range) continue;
        // Le vent porte l'odeur : un animal au vent du chien est senti de plus loin.
        const up = d > 1 ? -(dx * wind.x + dz * wind.z) / d : 0, score = d * (1 - 0.35 * up) * (a.alive ? 1 : 0.5);
        if (score < bs) { bs = score; best = a; }
      }
      this.target = best;
      if (!best && Math.hypot(p.pos.x - this.pos.x, p.pos.z - this.pos.z) > 45) { this.state = 'follow'; this.order = 'follow'; game.events.emit('hud:toast', { title: this.name, text: 'Aucune piste fraîche par ici. Elle revient vers vous.', time: 3.5 }); return; }
    }
    const a = this.target;
    if (!a) { this.pose = 'sniff'; this.timer -= dt; if (this.timer <= 0) { const an = Math.random() * TAU; this._wander.set(this.pos.x + Math.sin(an) * 12, 0, this.pos.z + Math.cos(an) * 12); this.timer = 5; } this._moveTo(this._wander.x, this._wander.z, SPEED.walk * 1.2, dt, 0.6); return; }
    const d = Math.hypot(a.pos.x - this.pos.x, a.pos.z - this.pos.z);
    if (!a.alive) {
      if (d > 2.2) { this.pose = 'idle'; this._moveTo(a.pos.x, a.pos.z, runSp * 0.8, dt, 2); }
      else { this.speed = 0; this._face(a.pos); this.pose = 'sit'; if (this._found !== a) { this._found = a; this.bark(); this.affection = clamp(this.affection + 2, 0, 100); game.events.emit('dog:found', { animal: a }); game.events.emit('hud:toast', { title: this.name, text: `Elle a retrouvé l’animal (${a.def.label.toLowerCase()}) et vous attend à côté.`, time: 5 }); } if (this._barkT <= 0 && Math.hypot(p.pos.x - this.pos.x, p.pos.z - this.pos.z) > 12) this.bark(); }
      return;
    }
    const stop = clamp(a.def.fleeDist ? a.def.fleeDist * 0.6 : 22, 9, 30);
    if (d > stop) { this.pose = 'idle'; this._moveTo(a.pos.x, a.pos.z, d > 45 ? SPEED.trot * 1.2 : SPEED.walk * 1.25, dt, stop); if (d < 60 && this.speed < 2) this.pose = this.speed < 0.2 ? 'sniff' : 'idle'; }
    else {
      this.pointing = a; this.affection = clamp(this.affection + 0.6, 0, 100);
      const dirs = ['N', 'NE', 'E', 'SE', 'S', 'SO', 'O', 'NO'], brg = dirs[((Math.round(Math.atan2(a.pos.x - this.pos.x, -(a.pos.z - this.pos.z)) / (TAU / 8)) % 8) + 8) % 8];
      game.events.emit('dog:point', { animal: a, distance: d });
      game.events.emit('hud:toast', { title: this.name, text: `Elle marque l’arrêt : ${a.def.label.toLowerCase()} à environ ${Math.round(d / 5) * 5} m, direction ${brg}.`, time: 6 });
    }
  }

  _anim(dt) {
    if (this._once > 0) { this._once -= dt; if (this._once > 0) return; this._clip = this._onceClip; }
    const s = this.speed;
    if (this.swimming && s > 0.1) this._play('swim', 0.3, clamp(s / SPEED.swim, 0.6, 1.6));
    else if (s > 3.6) this._play('run', 0.2, s / SPEED.run);
    else if (s > 1.7) this._play('trot', 0.2, s / SPEED.trot);
    else if (s > 0.25) this._play(this.pose === 'sniff' ? 'sniff' : 'walk', 0.2, s / (this.pose === 'sniff' ? SPEED.sniff : SPEED.walk));
    else if (this.pose === 'sleep') this._play('sleep', 0.5);
    else if (this.pose === 'sit') this._play('sit', 0.45);
    else if (this.pose === 'lie') this._play('lie', 0.5);
    else if (this.pose === 'point') this._play('point', 0.3);
    else if (this.pose === 'sniff') this._play('sniff', 0.3, 0.8);
    else {
      const p = this.game.player, near = Math.hypot(p.pos.x - this.pos.x, p.pos.z - this.pos.z) < 3.2;
      this._play(near && this.affection > 45 && p.speed < 0.4 ? 'wag' : 'idle', 0.4);
    }
  }
  _apply() { if (!this.root) return; this.root.position.copy(this.pos); this.root.rotation.set(0, this.yaw, 0); }

  // ------------------------------------------------------------------ interface
  openMenu() {
    const game = this.game; if (!this.loaded || game.panels.isOpen('dog')) return;
    const list = el('div', { class: 'dog-list' }), close = () => game.panels.close('dog');
    DOG_COMMANDS.forEach((c, i) => list.append(el('button', { class: 'btn dog-btn', onclick: () => { close(); this.command(c.id); } }, [el('span', { class: 'kbd', text: String(i + 1) }), el('span', { class: 'dog-name', text: c.label }), el('small', { text: c.hint })])));
    const mood = this.hunger > 0.75 ? 'affamée' : this.energy < 0.4 ? 'fatiguée' : this.affection > 75 ? 'très attachée' : this.affection > 45 ? 'confiante' : 'réservée';
    const node = el('div', { class: 'panel dog-panel' }, [el('h3', { text: `${this.name} — ${this.breed}` }), el('div', { class: 'dog-meta', text: `Humeur : ${mood} · Affection ${Math.round(this.affection)} / 100 · Faim ${Math.round(this.hunger * 100)} %` }), list,
      el('div', { class: 'dog-meta', text: `Sifflet : [${game.input.label('dogCome', 'foot')}] — Fermer : Échap` })]);
    const onKey = (e) => { const n = /^Digit([1-9])$/.exec(e.code) || /^Numpad([1-9])$/.exec(e.code); if (n && DOG_COMMANDS[n[1] - 1]) { e.preventDefault(); close(); this.command(DOG_COMMANDS[n[1] - 1].id); } };
    window.addEventListener('keydown', onKey, true);
    game.panels.open('dog', node, { dim: false, onClose: () => window.removeEventListener('keydown', onKey, true) });
  }
  _hudTick() {
    const hud = this.game.hud; if (!hud || !hud.bottom) return;
    if (!this.chip) { this.chip = el('div', { class: 'hud-dog' }); hud.bottom.append(this.chip); }
    const show = this.game.config.hud.dog !== false;
    const label = { sleep: 'dort', follow: 'au pied', hold: this.pose === 'lie' ? 'couchée' : 'assise', free: 'en liberté', search: this.pointing ? 'à l’arrêt' : 'en quête', toCar: 'rejoint le véhicule', ride: 'à bord' }[this.state] || '';
    const text = show ? `${this.name} · ${label}` : '';
    if (text !== this._chip) { this._chip = text; this.chip.textContent = text; }
  }

  serialize() { return { name: this.name, x: this.pos.x, y: this.pos.y, z: this.pos.z, yaw: this.yaw, state: this.state, order: this.order, pose: this.pose, affection: this.affection, hunger: this.hunger, energy: this.energy, ride: this.inVehicle ? this.inVehicle.id : null }; }
  deserialize(d) {
    if (!d || !this.loaded) return;
    this.name = d.name || this.name; this.pos.set(d.x, d.y, d.z); this.yaw = d.yaw || 0; this.affection = d.affection ?? 58; this.hunger = d.hunger ?? 0.25; this.energy = d.energy ?? 1;
    this.state = d.state === 'ride' || d.state === 'toCar' ? 'follow' : d.state || 'follow'; this.order = d.order || 'follow'; this.pose = d.pose || 'idle'; this.pointing = null; this.target = null; this.inVehicle = null;
    if (d.ride && this.game.vehicles) { const v = this.game.vehicles.byId(d.ride); if (v) this._board(v); }
    this._apply();
  }
}
