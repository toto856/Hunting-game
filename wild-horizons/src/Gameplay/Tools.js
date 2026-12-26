// Ce que le joueur tient en main : appareil photo (photographie animalière notée) et carabine (chasse virtuelle sobre, balistique simple),
// appeau, prélèvement réglementé. Les modèles tenus en main sont procéduraux et remplaçables.
import * as THREE from 'three';
import { clamp, lerp, damp } from '../Core/MathUtil.js';
import { el } from '../UI/Dom.js';
import { MESSAGES } from '../Data/missions.js';

const _o = new THREE.Vector3(), _d = new THREE.Vector3(), _d2 = new THREE.Vector3(), _up = new THREE.Vector3(0, 1, 0);
const MUZZLE = 820, MAG = 4, ZERO = 100, G = 9.81;
const drop = (d) => 0.5 * G * (d / MUZZLE) ** 2;
const PERMITS = { roe_deer: 'permit_roe', deer: 'permit_deer', boar: 'permit_boar', fox: 'permit_small', rabbit: 'permit_small', duck: 'permit_small' };

export class Tools {
  constructor() {
    this.hand = null; this.aiming = false; this.focal = 135; this.scope = 4; this.photos = []; this.mag = 0; this.chambered = false; this.boltT = 0; this.reloadT = 0;
    this.pending = []; this.stats = { photos: 0, shots: 0, hits: 0, harvest: 0, bestPhoto: 0 }; this.species = {}; this.callT = 0; this._flash = 0; this._grab = null; this._raise = 0;
  }

  init(game) {
    this.game = game;
    const ui = document.getElementById('ui');
    this.vf = el('div', { class: 'viewfinder hidden' }, [el('div', { class: 'vf-frame' }), el('div', { class: 'vf-focus' }), this.vfInfo = el('div', { class: 'vf-info' }), this.vfSubject = el('div', { class: 'vf-subject' })]);
    this.sc = el('div', { class: 'scope hidden' }, [el('div', { class: 'scope-ring' }), el('div', { class: 'scope-h' }), el('div', { class: 'scope-v' }), this.scInfo = el('div', { class: 'scope-info' })]);
    this.shutter = el('div', { class: 'shutter' });
    this.ammoChip = el('div', { class: 'hud-ammo hidden' });
    ui.append(this.vf, this.sc, this.shutter);
    this._models();
    game.events.on('game:new', () => { this.hand = null; this.photos = []; this.mag = 0; this.chambered = false; this.pending = []; this.stats = { photos: 0, shots: 0, hits: 0, harvest: 0, bestPhoto: 0 }; this.species = {}; this._show(); });
    game.events.on('animal:inspect', ({ animal }) => game.gamePanels && game.gamePanels.openHarvest(animal));
    game.events.on('vehicle:enter', () => this.equip(null, true));
    game.events.on('panel:open', () => { this.aiming = false; });
  }

  // Modèles tenus en main : géométrie simple, proportions réelles.
  _models() {
    const game = this.game, cam = game.camera;
    if (!cam.parent) game.scene.add(cam);
    const steel = new THREE.MeshStandardMaterial({ color: 0x1b1c1e, roughness: 0.42, metalness: 0.85 }), wood = new THREE.MeshStandardMaterial({ color: 0x4a2f1c, roughness: 0.55 }),
      black = new THREE.MeshStandardMaterial({ color: 0x111112, roughness: 0.6 }), glass = new THREE.MeshStandardMaterial({ color: 0x20303a, roughness: 0.1, metalness: 0.6 });
    const box = (m, w, h, d, x, y, z, rx = 0) => { const o = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); o.position.set(x, y, z); o.rotation.x = rx; return o; };
    const cyl = (m, r, l, x, y, z, r2 = r) => { const o = new THREE.Mesh(new THREE.CylinderGeometry(r2, r, l, 14), m); o.rotation.x = Math.PI / 2; o.position.set(x, y, z); return o; };
    const rifle = this.rifleModel = new THREE.Group();
    rifle.add(cyl(steel, 0.0095, 0.62, 0, 0.012, -0.62), box(steel, 0.034, 0.042, 0.2, 0, 0, -0.22), box(wood, 0.04, 0.046, 0.44, 0, -0.03, -0.36), box(wood, 0.042, 0.1, 0.34, 0, -0.058, 0.04, 0.18),
      cyl(black, 0.014, 0.3, 0, 0.064, -0.2), cyl(black, 0.021, 0.07, 0, 0.064, -0.38, 0.017), cyl(black, 0.019, 0.06, 0, 0.064, -0.04, 0.016), cyl(glass, 0.0165, 0.004, 0, 0.064, -0.012),
      box(black, 0.012, 0.03, 0.02, 0, 0.038, -0.26), box(black, 0.012, 0.03, 0.02, 0, 0.038, -0.14), box(steel, 0.05, 0.01, 0.012, 0.03, 0.012, -0.13), box(black, 0.03, 0.05, 0.06, 0, -0.058, -0.2));
    const cm = this.camModel = new THREE.Group();
    cm.add(box(black, 0.14, 0.095, 0.07, 0, 0, 0), box(black, 0.06, 0.03, 0.05, 0, 0.06, 0.005), cyl(black, 0.04, 0.17, 0, -0.004, -0.12, 0.037), cyl(steel, 0.041, 0.012, 0, -0.004, -0.1), cyl(glass, 0.034, 0.004, 0, -0.004, -0.207), box(wood, 0.035, 0.09, 0.05, 0.062, -0.004, -0.012));
    for (const g of [rifle, cm]) { g.traverse((o) => { if (o.isMesh) { o.castShadow = false; o.frustumCulled = false; } }); g.visible = false; cam.add(g); }
  }

  equip(what, quiet) {
    const game = this.game, inv = game.inventory;
    if (what && !inv.has(what)) { if (!quiet) game.events.emit('hud:toast', { text: what === 'rifle' ? 'Vous n’avez pas de carabine sur vous. Elle est rangée dans la penderie du chalet.' : 'Vous n’avez pas cet objet sur vous.', kind: 'warn' }); return false; }
    if (this.hand === what) return true;
    this.hand = what; this.aiming = false; this._raise = 0; game.player.aimFov = 0;
    if (what) game.player.setBinoculars(false);
    this._show();
    game.events.emit('tool:equip', { tool: what });
    if (!quiet) {
      const k = (a) => game.input.label(a, 'foot');
      game.events.emit('hud:toast', { time: 5, text: what === 'camera' ? `Appareil photo en main — [${k('aim')}] viser · molette : zoom · [${k('fire')}] déclencher` : what === 'rifle' ? `Carabine en main — [${k('aim')}] épauler · [${k('fire')}] tirer · [${k('reload')}] recharger` : 'Mains libres.' });
    }
    return true;
  }
  _show() {
    this.rifleModel.visible = this.hand === 'rifle' && !this.aiming; this.camModel.visible = this.hand === 'camera' && !this.aiming;
    this.vf.classList.toggle('hidden', !(this.hand === 'camera' && this.aiming)); this.sc.classList.toggle('hidden', !(this.hand === 'rifle' && this.aiming)); document.body.classList.toggle('aiming', !!this.hand && this.aiming);
  }

  // ------------------------------------------------------------------ appareil photo
  score(s) {
    const env = this.game.env, a = s.animal;
    if (!a.alive) return 0;
    const frame = clamp(s.size / 0.34, 0.04, 1) ** 0.7, comp = 0.55 + 0.45 * s.centered;
    const calm = a.state === 'flee' ? 0.62 : a.state === 'alert' ? 0.86 : a.state === 'graze' || a.state === 'drink' ? 1.08 : 1;
    const sun = env && env.sunDir ? env.sunDir.y : 1, light = sun < -0.05 ? 0.3 : sun < 0.06 ? 0.7 : sun < 0.3 ? 1.1 : 0.95;
    return Math.round(clamp(100 * frame * comp * calm * light * (1 - 0.5 * (env.fogAmount || 0)), 0, 100));
  }
  takePhoto() {
    const game = this.game, cam = game.camera, wl = game.wildlife;
    if (this._shotT > 0) return;
    this._shotT = 0.55; this._flash = 0.09; this.shutter.classList.add('on');
    game.events.emit('camera:shutter', {});
    const subs = wl ? wl.inView(cam, 500).filter((s) => s.animal.alive && Math.abs(s.x) < 0.95 && Math.abs(s.y) < 0.95) : [];
    let best = null, bs = -1;
    for (const s of subs) { s.score = this.score(s); if (s.score > bs) { bs = s.score; best = s; } }
    const env = game.env, photo = { id: Date.now().toString(36) + Math.floor(Math.random() * 1e3), day: env ? env.day : 0, time: env ? env.time : 0, species: best ? best.animal.species : null, label: best ? best.animal.label : 'Paysage',
      score: best ? best.score : 0, distance: best ? Math.round(best.distance) : 0, focal: Math.round(this.focal), count: subs.length, value: best ? Math.round(best.score * 0.012 * (best.animal.def.photoScore || 100)) : 0, sold: false, thumb: null };
    this.photos.unshift(photo); if (this.photos.length > 30) this.photos.length = 30;
    this._grab = photo; this.stats.photos++;
    if (best) {
      const sp = this.species[photo.species] || (this.species[photo.species] = { photos: 0, best: 0, harvest: 0 }); sp.photos++; sp.best = Math.max(sp.best, photo.score); this.stats.bestPhoto = Math.max(this.stats.bestPhoto, photo.score);
      game.events.emit('hud:toast', { title: 'Photographie', text: `${photo.label} à ${photo.distance} m — note ${photo.score} / 100${photo.score < 25 ? ' (sujet trop petit dans le cadre)' : ''}`, time: 4.5 });
    } else game.events.emit('hud:toast', { title: 'Photographie', text: 'Aucun animal net dans le cadre.', time: 3 });
    game.events.emit('photo:taken', { photo, subjects: subs.map((s) => ({ species: s.animal.species, score: s.score, distance: s.distance })) });
  }
  // Vignette : copie du rendu de l'image en cours (après le rendu, dans la même tâche).
  lateUpdate() {
    if (!this._grab) return;
    const photo = this._grab; this._grab = null;
    try {
      const c = this._thumb || (this._thumb = document.createElement('canvas')); c.width = 256; c.height = 144;
      c.getContext('2d').drawImage(this.game.renderer.domElement, 0, 0, 256, 144); photo.thumb = c.toDataURL('image/jpeg', 0.72);
    } catch { photo.thumb = null; }
  }
  // Vend les clichés au portail du parc. Retourne le montant versé.
  sellPhotos() {
    let total = 0, n = 0;
    for (const p of this.photos) if (!p.sold && p.value > 0) { p.sold = true; total += p.value; n++; }
    if (total > 0) this.game.economy.earn(total, `Clichés pour le recensement (${n})`);
    return { total, n };
  }

  // ------------------------------------------------------------------ carabine
  reload() {
    const game = this.game, inv = game.inventory;
    if (this.reloadT > 0 || this.hand !== 'rifle') return;
    const need = MAG - this.mag - (this.chambered ? 0 : 0), have = inv.count('ammo_308');
    if (this.mag >= MAG && this.chambered) { game.events.emit('hud:toast', { text: 'Chargeur plein.', time: 2 }); return; }
    if (have <= 0 && this.mag <= 0) { game.events.emit('hud:toast', { text: 'Plus de cartouches. On en trouve au rayon équipement de la station.', kind: 'warn' }); return; }
    const n = Math.min(need, have); if (n > 0) { inv.remove('ammo_308', n); this.mag += n; }
    this.reloadT = 1.0 + n * 0.45; this.aiming = false; game.player.aimFov = 0; this._show();
    game.events.emit('weapon:reload', { rounds: n });
  }
  fire() {
    const game = this.game, p = game.player, cam = game.camera, w = game.world, wl = game.wildlife;
    if (this.reloadT > 0 || this.boltT > 0) return;
    if (!this.chambered) { game.events.emit('weapon:empty', {}); game.events.emit('hud:toast', { text: `Chambre vide — [${game.input.label('reload', 'foot')}] recharger`, time: 2.5 }); return; }
    if (p.indoors) { game.events.emit('hud:toast', { text: 'On ne tire pas à l’intérieur d’un bâtiment.', kind: 'warn' }); return; }
    for (const pad of w.pads || []) if (Math.hypot(pad.x - p.pos.x, pad.z - p.pos.z) < 150) { game.events.emit('hud:toast', { title: 'Sécurité', text: 'Tir interdit à moins de 150 m des habitations. Éloignez-vous du bâtiment.', kind: 'warn' }); return; }
    this.chambered = false; this.boltT = 1.15; this.stats.shots++;
    cam.getWorldPosition(_o); cam.getWorldDirection(_d);
    const steady = (p.stance === 'prone' ? 0.35 : p.stance === 'crouch' ? 0.65 : 1) * (1 + (1 - p.stamina) * 3) * (1 + p.speed * 0.8);
    const sigma = (this.aiming ? 0.0011 : 0.02) * steady;
    _d.x += (Math.random() + Math.random() - 1) * sigma; _d.y += (Math.random() + Math.random() - 1) * sigma; _d.z += (Math.random() + Math.random() - 1) * sigma; _d.normalize();
    // Trajectoire : réglage à 100 m, chute au-delà.
    const first = wl ? wl.raycast(_o, _d, 600) : null, ground = w.raycast(_o, _d, 600);
    const dist = first ? first.distance : ground ? ground.dist : 300, off = drop(ZERO) / ZERO * dist - drop(dist);
    _d2.copy(_d).multiplyScalar(dist).addScaledVector(_up, off).normalize();
    const hit = wl ? wl.raycast(_o, _d2, 600) : null, wall = w.raycast(_o, _d2, 600);
    const blocked = hit && wall && wall.dist < hit.distance - 0.4;
    const shot = { t: dist / MUZZLE, animal: hit && !blocked ? hit.animal : null, zone: hit ? hit.zone : null, distance: hit && !blocked ? hit.distance : wall ? wall.dist : dist, from: p.pos.clone(), point: hit && !blocked ? hit.point : wall ? wall.point : null };
    this.pending.push(shot);
    p.pitch = clamp(p.pitch + 0.028, -1.5, 1.5); p.fovKick = 5;
    game.events.emit('weapon:fire', { pos: p.pos, weapon: 'rifle' });
    if (wl) wl.scare(p.pos, 520, 1, 'shot');
  }
  _resolve(s) {
    const game = this.game, wl = game.wildlife;
    if (!s.animal) { game.events.emit('shot:result', { hit: false, distance: s.distance }); game.events.emit('hud:toast', { title: 'Tir', text: 'Manqué.', time: 2.5 }); return; }
    const energy = clamp(2.7 - s.distance / 250, 0.9, 2.7), r = wl.hit(s.animal, { zone: s.zone, energy, from: s.from });
    if (r.protected) { game.events.emit('hud:toast', { title: 'Faune protégée', text: 'Mode photographie : les animaux ne peuvent pas être prélevés. Le coup de feu les a seulement fait fuir.', kind: 'warn', time: 6 }); return; }
    if (r.ignored) return;
    this.stats.hits++; s.animal.shot = { zone: s.zone, distance: Math.round(s.distance), clean: !!r.clean };
    const zone = { vital: 'zone vitale', head: 'tête', body: 'corps', limb: 'membre' }[s.zone] || s.zone;
    game.events.emit('shot:result', { hit: true, animal: s.animal, zone: s.zone, distance: s.distance, down: !!r.down });
    game.events.emit('hud:toast', { title: 'Tir', text: `Atteinte à ${Math.round(s.distance)} m — ${zone}.${r.down ? '' : ' L’animal s’enfuit : suivez-le, le chien peut le retrouver (« Cherche »).'}`, time: 6 });
  }

  // Prélèvement d'un animal abattu : bracelet obligatoire, venaison dans la benne si le pick-up est proche.
  harvestInfo(a) {
    const inv = this.game.inventory, permit = PERMITS[a.species], wt = a.variant && a.variant.weight, kg = Math.max(1, Math.round((Array.isArray(wt) ? (wt[0] + wt[1]) / 2 : wt || 20) * 0.42));
    if (a.def && a.def.protected) return { protected: true, permit: null, hasPermit: false, kg: 0, antlers: false, hide: false };
    return { permit, hasPermit: !!permit && inv.has(permit), kg, antlers: a.sex === 'm' && (a.species === 'deer' || a.species === 'roe_deer'), hide: a.species !== 'rabbit' && !(a.def && a.def.bird) };
  }
  harvest(a) {
    const game = this.game, inv = game.inventory, eco = game.economy, info = this.harvestInfo(a);
    if (!game.wildlife.collect(a)) return false;
    if (info.protected) {
      const fine = eco.unlimited ? 800 : Math.min(800, Math.max(0, eco.money)); eco.spend(fine, 'Amende — espèce protégée'); game.phone && game.phone.message('fine');
      game.events.emit('harvest:done', { animal: a, species: a.species, legal: false, kg: 0 });
      game.events.emit('hud:toast', { title: 'Espèce protégée', kind: 'warn', time: 7, text: `${a.def.label} : espèce protégée. L’animal est remis à la garde du parc, amende de ${fine} crédits.` });
      return true;
    }
    let legal = info.hasPermit;
    if (legal) inv.remove(info.permit, 1);
    else { const fine = eco.unlimited ? 400 : Math.min(400, Math.max(0, eco.money)); eco.spend(fine, 'Amende — prélèvement sans bracelet'); game.phone && game.phone.message('fine'); }
    const v = game.vehicles && game.vehicles.nearest(a.pos, 40), bag = v ? 'pickup' : 'self';
    const put = (id, n) => { if (n <= 0) return 0; if (bag === 'pickup') { const c = inv.container('pickup').items; c[id] = (c[id] || 0) + n; return n; } const room = Math.max(0, Math.floor((inv.maxKg - inv.weight()) / inv.def(id).kg)); const k = Math.min(n, room); if (k > 0) inv.add(id, k, true); return k; };
    if (info.antlers) put('antlers', 1); if (info.hide) put('hide', 1);          // le trophée et la peau d'abord : la venaison prend la place qui reste
    const got = put('venison', info.kg);
    const sp = this.species[a.species] || (this.species[a.species] = { photos: 0, best: 0, harvest: 0 }); sp.harvest++; this.stats.harvest++;
    game.events.emit('harvest:done', { animal: a, species: a.species, legal, kg: got });
    game.events.emit('hud:toast', { title: 'Prélèvement', time: 7, text: `${got} kg de venaison ${bag === 'pickup' ? 'chargés dans la benne du pick-up' : 'dans le sac'}${got < info.kg ? ` (${info.kg - got} kg laissés sur place : approchez le pick-up pour tout emporter)` : ''}.${legal ? ' Bracelet apposé.' : ' Sans bracelet : amende retenue.'}` });
    return true;
  }

  // Appeau : attire parfois le meneur d'une harde de cervidés calme vers le joueur.
  call() {
    const game = this.game, wl = game.wildlife, p = game.player;
    if (this.callT > 0) { game.events.emit('hud:toast', { text: 'Laissez la forêt retomber dans le silence avant de rappeler.', time: 3 }); return; }
    this.callT = 45; game.events.emit('player:call', { pos: p.pos });
    let lured = 0;
    if (wl) for (const a of wl.animals) {
      if (!a.alive || (a.species !== 'deer' && a.species !== 'roe_deer') || a.state === 'flee' || a.state === 'alert') continue;
      const d = Math.hypot(a.pos.x - p.pos.x, a.pos.z - p.pos.z); if (d > 260 || d < 40 || Math.random() > 0.4) continue;
      const k = 1 - 45 / d; a.state = 'walk'; a.gait = 'walk'; a.goal = null; a.timer = 80; a.target = { x: lerp(p.pos.x, a.pos.x, 1 - k), z: lerp(p.pos.z, a.pos.z, 1 - k) }; lured++;
      if (lured >= 2) break;
    }
    game.events.emit('hud:toast', { title: 'Appeau', text: lured ? 'Quelque chose a répondu au loin. Restez immobile, face au vent.' : 'Aucune réponse pour l’instant.', time: 4.5 });
  }

  update(dt, rdt) {
    const game = this.game, input = game.input, p = game.player;
    if (this._flash > 0 && (this._flash -= rdt) <= 0) this.shutter.classList.remove('on');
    if (this._shotT > 0) this._shotT -= rdt;
    if (dt > 0) {
      this.callT = Math.max(0, this.callT - dt);
      for (let i = this.pending.length - 1; i >= 0; i--) if ((this.pending[i].t -= dt) <= 0) { const s = this.pending[i]; this.pending.splice(i, 1); this._resolve(s); }
      if (this.boltT > 0 && (this.boltT -= dt) <= 0 && this.mag > 0) { this.mag--; this.chambered = true; game.events.emit('weapon:bolt', {}); }
      if (this.reloadT > 0 && (this.reloadT -= dt) <= 0) { if (!this.chambered && this.mag > 0) { this.mag--; this.chambered = true; } game.events.emit('weapon:ready', {}); }
    }
    const can = game.controlling && !p.driving;
    if (can) {
      if (input.pressed('slot1') || input.pressed('photo')) this.equip(this.hand === 'camera' ? null : 'camera');
      if (input.pressed('slot2')) this.equip(this.hand === 'rifle' ? null : 'rifle');
      if (input.pressed('slot3')) this.equip(null);
      if (input.pressed('slot4') && game.inventory.has('deer_call')) this.call();
    }
    const want = can && !!this.hand && input.down('aim') && this.reloadT <= 0 && !p.running;
    if (want !== this.aiming) { this.aiming = want; this._show(); game.events.emit('tool:aim', { on: want, tool: this.hand }); }
    if (this.aiming) {
      const wheel = input.mouse.wheel;
      const base = game.config.data.fov;
      if (this.hand === 'camera') {
        if (wheel) this.focal = clamp(this.focal * (wheel < 0 ? 1.14 : 0.88), 70, 300);
        p.aimFov = 2 * Math.atan(12 / this.focal) * 180 / Math.PI;
        const subs = game.frame % 6 === 0 && game.wildlife ? game.wildlife.inView(game.camera, 500) : this._subs || []; this._subs = subs;
        const s = subs.find((x) => x.animal.alive && Math.abs(x.x) < 0.6 && Math.abs(x.y) < 0.6);
        const info = `${Math.round(this.focal)} mm  ·  f/5,6  ·  ${game.env && game.env.isNight ? 'ISO 6400' : 'ISO 400'}  ·  ${this.photos.length} / 30`;
        if (info !== this._vfi) { this._vfi = info; this.vfInfo.textContent = info; }
        const sub = s ? `${s.animal.label} — ${Math.round(s.distance)} m` : ''; if (sub !== this._vfs) { this._vfs = sub; this.vfSubject.textContent = sub; }
        if (input.pressed('fire')) this.takePhoto();
      } else {
        if (wheel) this.scope = clamp(this.scope * (wheel < 0 ? 1.15 : 0.87), 3, 9);
        p.aimFov = 2 * Math.atan(Math.tan(base * Math.PI / 360) / this.scope) * 180 / Math.PI;
        const info = `×${this.scope.toFixed(1).replace('.', ',')}  ·  réglée à ${ZERO} m`; if (info !== this._sci) { this._sci = info; this.scInfo.textContent = info; }
        if (input.pressed('fire')) this.fire();
      }
    } else {
      if (p.aimFov) p.aimFov = 0;
      if (can && this.hand === 'rifle' && input.pressed('fire')) this.fire();
      if (can && this.hand === 'camera' && input.pressed('fire')) game.events.emit('hud:toast', { text: `Visez d’abord avec [${input.label('aim', 'foot')}].`, time: 2 });
    }
    if (can && this.hand === 'rifle' && input.pressed('reload')) this.reload();
    // Modèle tenu : léger balancement, abaissé pendant le rechargement.
    this._raise = damp(this._raise, this.hand && !this.aiming ? 1 : 0, 9, rdt);
    const bobx = Math.sin(game.time * 1.7) * 0.003 + Math.sin((p.bob || 0)) * 0.006 * (p.bobAmp || 0), boby = Math.sin(game.time * 2.3) * 0.002 + Math.abs(Math.cos(p.bob || 0)) * 0.006 * (p.bobAmp || 0);
    const low = (this.reloadT > 0 ? 0.09 : 0) + (this.boltT > 0.5 ? 0.02 : 0) + (1 - this._raise) * 0.25;
    this.rifleModel.position.set(0.17 + bobx, -0.19 - low + boby, -0.42); this.rifleModel.rotation.set(0.02 - low * 1.2, 0.035, this.boltT > 0.5 ? 0.12 : 0);
    this.camModel.position.set(0.19 + bobx, -0.22 - low + boby, -0.5); this.camModel.rotation.set(0.05, 0.3, 0);
    // Munitions.
    const hud = game.hud;
    if (hud && hud.bottom) {
      if (!this.ammoChip.parentNode) hud.bottom.append(this.ammoChip);
      const txt = this.hand === 'rifle' ? `Carabine · ${this.chambered ? 1 : 0} + ${this.mag} · réserve ${game.inventory.count('ammo_308')}` : this.hand === 'camera' ? `Appareil photo · ${this.photos.length} clichés` : '';
      if (txt !== this._ammo) { this._ammo = txt; this.ammoChip.textContent = txt; this.ammoChip.classList.toggle('hidden', !txt); }
    }
  }

  serialize() { return { hand: this.hand, focal: this.focal, scope: this.scope, mag: this.mag, chambered: this.chambered, stats: this.stats, species: this.species, photos: this.photos.slice(0, 14) }; }
  deserialize(d) {
    if (!d) return;
    Object.assign(this, { focal: d.focal || 135, scope: d.scope || 4, mag: d.mag || 0, chambered: !!d.chambered, stats: { photos: 0, shots: 0, hits: 0, harvest: 0, bestPhoto: 0, ...(d.stats || {}) }, species: d.species || {}, photos: d.photos || [] });
    this.pending = []; this.hand = null; this.equip(d.hand && this.game.inventory.has(d.hand) ? d.hand : null, true); this._show();
  }
}
