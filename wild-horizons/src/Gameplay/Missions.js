// Missions, messages du téléphone, première scène et conséquences des interactions (chalet, station, garage).
import * as THREE from 'three';
import { MISSIONS, FIRST_MISSION, MESSAGES } from '../Data/missions.js';
import { clamp, smoothstep } from '../Core/MathUtil.js';
import { el, fmtMoney } from '../UI/Dom.js';

const _a = new THREE.Vector3(), _b = new THREE.Vector3();

export class Missions {
  constructor() { this.active = null; this.progress = {}; this.done = []; this.messages = []; this.unread = 0; this.flags = {}; this.queue = []; this._t = 0; this.intro = null; }

  init(game) {
    this.game = game; game.phone = this;
    const ev = game.events;
    ev.on('game:new', () => { this.active = null; this.progress = {}; this.done = []; this.messages = []; this.unread = 0; this.flags = {}; this.queue = []; this._draw(); });
    ev.on('game:enter', ({ fresh } = {}) => { if (fresh) this._firstScene(); else this._draw(); });
    ev.on('photo:taken', ({ photo }) => {
      this._each('photo', (o) => photo.species && o.species.includes(photo.species) && photo.score >= (o.minScore || 0));
      this._each('photoSpecies', (o, st) => { if (!photo.species || photo.score < (o.minScore || 0)) return false; st.set = st.set || []; if (!st.set.includes(photo.species)) st.set.push(photo.species); st.n = st.set.length; return st.n >= o.count; });
    });
    ev.on('ix:use', (e) => { this._each('use', (o) => o.kind === e.kind); this._consequence(e); });
    ev.on('fuel:done', ({ litres }) => this._each('refuel', (o, st) => { st.n = (st.n || 0) + litres; return st.n >= o.litres; }));
    ev.on('shop:buy', () => this._each('buy', (o, st) => { st.n = (st.n || 0) + 1; return st.n >= (o.count || 1); }));
    ev.on('dog:pet', () => this._each('dog', (o) => o.action === 'pet'));
    ev.on('dog:point', () => this._each('dog', (o) => o.action === 'point'));
    ev.on('harvest:done', ({ species, legal }) => this._each('harvest', (o, st) => { if (!o.species.includes(species) || !legal) return false; st.n = (st.n || 0) + 1; return st.n >= (o.count || 1); }));
    ev.on('inventory:change', () => this._each('have', (o) => game.inventory.has(o.item)));
    ev.on('config:hud', () => this._draw());
  }

  // ------------------------------------------------------------------ missions
  get mission() { return this.active ? MISSIONS[this.active] : null; }
  objectives() { const m = this.mission; return m ? m.objectives.map((o) => ({ ...o, done: !!(this.progress[o.id] && this.progress[o.id].done), n: this.progress[o.id] ? this.progress[o.id].n : 0 })) : []; }
  start(id) {
    const m = MISSIONS[id]; if (!m) return;
    this.active = id; this.progress = {}; this._next = null;
    if (m.rank && this.game.progress) this.game.progress.ensure(m.rank - 1);     // le rang que la mission suppose est garanti
    this.game.events.emit('mission:start', { id, mission: m });
    this.game.events.emit('hud:toast', { title: 'Nouvelle mission', text: `${m.title} — ${m.objectives.find((o) => !o.optional).text}`, time: 8 });
    this._each('have', (o) => this.game.inventory.has(o.item));
    this._draw();
  }
  _each(type, test) {
    const m = this.mission; if (!m) return;
    let changed = false;
    for (const o of m.objectives) {
      if (o.type !== type) continue;
      const st = this.progress[o.id] || (this.progress[o.id] = { done: false, n: 0 });
      if (st.done) continue;
      if (test(o, st)) { st.done = true; changed = true; this.game.events.emit('mission:objective', { id: this.active, objective: o.id }); this.game.events.emit('hud:toast', { title: 'Objectif atteint', text: o.text, time: 4 }); }
      else changed = changed || type === 'refuel' || type === 'photoSpecies' || type === 'buy' || type === 'harvest';
    }
    if (changed) { this._draw(); if (m.objectives.every((o) => o.optional || (this.progress[o.id] && this.progress[o.id].done))) this._complete(); }
  }
  _complete() {
    const game = this.game, id = this.active, m = MISSIONS[id]; if (!m) return;
    this.active = null; this.done.push(id); this._next = m.next || null;
    if (m.reward) game.economy.earn(m.reward, `Mission — ${m.title}`);
    game.events.emit('mission:complete', { id, mission: m });
    game.events.emit('hud:toast', { title: 'Mission accomplie', text: `${m.title}. ${m.done}`, time: 9 });
    if (m.next) { this.queue.push({ t: 9, fn: () => { const key = MISSIONS[m.next] && MISSIONS[m.next].msg; if (key) this.message(key); } }); this.queue.push({ t: 13, fn: () => this.start(m.next) }); }
    else this.queue.push({ t: 10, fn: () => game.events.emit('hud:toast', { title: 'Histoire terminée', text: 'Vous avez bouclé les trois chapitres. La vallée reste ouverte : photographiez, explorez, régulez — ou lancez une partie en Monde libre.', time: 12 }) });
    game.events.emit('save:request', 'auto');
    this._draw();
  }
  message(id) {
    const m = MESSAGES[id]; if (!m) return;
    const env = this.game.env;
    this.messages.unshift({ id, from: m.from, text: m.text, day: env ? env.dateLabel : '', time: env ? env.time : 0, read: false }); this.unread++;
    if (this.messages.length > 30) this.messages.length = 30;
    this.game.events.emit('phone:message', { id });
    this.game.events.emit('hud:toast', { title: `Message — ${m.from}`, text: `${m.text.slice(0, 110)}${m.text.length > 110 ? '…' : ''}  [${this.game.input.label('phone', 'global')}]`, time: 9 });
  }

  // Message libre (annonce de rang, de livraison…).
  note(from, text) {
    const env = this.game.env;
    this.messages.unshift({ id: 'note', from, text, day: env ? env.dateLabel : '', time: env ? env.time : 0, read: false }); this.unread++;
    if (this.messages.length > 30) this.messages.length = 30;
    this.game.events.emit('phone:message', { id: 'note' });
  }

  // ------------------------------------------------------------------ première scène
  _firstScene() {
    const game = this.game, b = game.buildings, p = game.player, env = game.env, params = new URLSearchParams(location.search);
    const bed = b && b.spawn ? b.spawn('player_bed') : null;
    const free = !!(game.progress && game.progress.free);
    if (!bed) { if (!free && !this.active && !this.done.length) this.queue.push({ t: 6, fn: () => this.start(FIRST_MISSION) }); return; }
    if (!game.menus || !game.menus.options) { if (!params.has('time')) env.setTime(6.25); }
    p.teleport(bed.pos.x, bed.pos.z, bed.yaw, bed.pos.y);
    if (b.setLights) { b.setLights('bedroom', false, true); b.setLights('porch', true, true); }
    // Réveil : la caméra se redresse depuis l'oreiller.
    const t0 = game.time; this.intro = { t0 };
    const fade = el('div', { class: 'wake-fade' }); document.getElementById('ui').append(fade); setTimeout(() => fade.classList.add('out'), 400); setTimeout(() => fade.remove(), 3600);
    p.frozen = true;
    p.cameraOverride = (cam, rdt) => {
      const k = smoothstep(0, 1, clamp((game.time - t0 - 1.2) / 3.2, 0, 1));
      cam.position.set(p.pos.x, p.pos.y + 0.62 + (p.eye - 0.62) * k, p.pos.z);
      cam.rotation.set(0.85 * (1 - k), p.yaw + 0.5 * (1 - k), 0.3 * (1 - k));
      if (k >= 1) { p.cameraOverride = null; p.frozen = false; this.intro = null; }
    };
    // La harde de l'autre rive.
    const spot = this._farShore(); this.flags.herd = spot ? [spot.x, spot.z] : null;
    if (spot && game.wildlife && game.wildlife.spawnHerd) { const herd = game.wildlife.spawnHerd('deer', spot.x, spot.z, 6, {}); for (const a of herd || []) { a.state = 'graze'; a.timer = 200 + Math.random() * 120; a.awareness = 0; } }
    game.events.emit('hud:toast', { title: 'Black Pine Valley', text: `${env.dateLabel}, ${String(Math.floor(env.time)).padStart(2, '0')} h ${String(Math.round((env.time % 1) * 60)).padStart(2, '0')}. ${Math.round(env.temperature)} °C dehors. Le chalet craque doucement.`, time: 8 });
    if (free) this.queue.push({ t: 9, fn: () => game.events.emit('hud:toast', { title: 'Monde libre', time: 14,
      text: `Tout est ouvert. Dans le sac : carabine [${game.input.label('slot2', 'foot')}], fusil [${game.input.label('slot5', 'foot')}], appareil photo [${game.input.label('slot1', 'foot')}], bracelets. Votre véhicule attend devant le chalet, les autres sont à la station.` }) });
    else if (!this.active && !this.done.length) { this.queue.push({ t: 9, fn: () => this.message('welcome') }); this.queue.push({ t: 15, fn: () => this.start(FIRST_MISSION) }); }
    if (game.hud && game.hud.showPlace) this.queue.push({ t: 5, fn: () => game.hud.showPlace('Chalet du lac', 'Bluewater Lake · Black Pine Valley') });
  }
  // Point de la rive opposée, visible depuis le chalet par-dessus le lac.
  _farShore() {
    const w = this.game.world, pad = w.padById.house; if (!pad) return null;
    _a.set(pad.x, pad.y + 2.6, pad.z);
    let best = null, bs = Infinity;
    for (let ang = 0; ang < Math.PI * 2; ang += Math.PI / 36) for (let r = 120; r <= 250; r += 10) {
      const x = pad.x + Math.cos(ang) * r, z = pad.z + Math.sin(ang) * r;
      if (!w.inside(x, z)) continue;
      const ld = w.lakeDistance(x, z); if (ld < 5 || ld > 20 || w.slopeAt(x, z) > 0.45 || w.roadAt(x, z)?.dist < 12) continue;
      if (!w.isLake(pad.x + Math.cos(ang) * r * 0.55, pad.z + Math.sin(ang) * r * 0.55)) continue;
      _b.set(x, w.heightAt(x, z) + 1.2, z); if (!w.lineOfSight(_a, _b)) continue;
      const s = Math.abs(r - 165) + w.forestAt(x, z) * 60; if (s < bs) { bs = s; best = { x, z }; }
    }
    return best;
  }

  // ------------------------------------------------------------------ conséquences des interactions
  _consequence(e) {
    const game = this.game, needs = game.needs, inv = game.inventory, gp = game.gamePanels, t = (text, title, kind) => game.events.emit('hud:toast', { text, title, kind, time: 4.5 });
    switch (e.kind) {
      case 'coffee_machine': needs.consume({ fatigue: 0.22, thirst: 0.12 }); t('Le café coule, noir et brûlant. La fatigue recule.', 'Café'); break;
      case 'sink': if (e.state) { needs.consume({ thirst: 0.4 }); if (!this.flags.sink) { this.flags.sink = true; t('Vous buvez au robinet. L’eau vient de la source du versant nord.'); } } break;
      case 'fridge': gp.openStorage('fridge_main'); break;
      case 'storage': case 'wardrobe': gp.openStorage(e.id); break;
      case 'armoury': gp.openArmoury(); break;
      case 'workbench': gp.openStorage('workbench', 'Établi — rangement'); break;
      case 'vehicle_cargo': gp.openStorage(e.id || 'pickup', e.vehicle ? `${e.vehicle.def.cargo.label} du ${e.vehicle.def.short}` : undefined); break;
      case 'vehicle_dealer': gp.openDealer(e.vehicle); break;
      case 'shower': needs.consume({ fatigue: 0.08 }); needs.scentT = Math.max(needs.scentT, 3); game.player.scentMod = Math.min(game.player.scentMod || 1, 0.7); t('Une douche chaude. Votre odeur sera moins marquée pendant trois heures.', 'Douche'); break;
      case 'toilet': game.events.emit('house:flush', {}); break;
      case 'computer': gp.openComputer(); break;
      case 'bed': gp.openSleep(); break;
      case 'sofa': game.env.advance(1); needs.consume({ fatigue: 0.1 }); t('Vous vous reposez une heure en regardant le lac.'); break;
      case 'dogbed': if (game.dog && game.dog.loaded) { if (inv.has('dog_food')) inv.use('dog_food'); else t(`${game.dog.name} : affection ${Math.round(game.dog.affection)} / 100, faim ${Math.round(game.dog.hunger * 100)} %. Des croquettes sont en vente à la station.`, 'Panier'); } break;
      case 'mailbox': {
        const day = game.env.day;
        if (!this.flags.mailGuide) { this.flags.mailGuide = true; this.flags.mailDay = day; inv.add('guide_wildlife', 1); t('Un colis du parc : le guide de la faune de Black Pine Valley.', 'Courrier'); }
        else if (this.flags.mailDay !== day) { this.flags.mailDay = day; const f = game.weather && game.weather.forecast ? game.weather.forecast()[0] : null; t(`Bulletin du parc : ${f ? f.label.toLowerCase() + ' attendu, ' + Math.round(f.temp) + ' °C.' : 'rien à signaler.'}`, 'Courrier'); }
        else t('Rien de plus aujourd’hui.', 'Courrier');
        break;
      }
      case 'woodpile': if (inv.count('firewood') >= 6) t('Vous portez déjà assez de bûches.'); else inv.add('firewood', 2); break;
      case 'fireplace': if (e.state && inv.has('firewood')) inv.remove('firewood', 1); break;
      case 'air_pump': { const v = game.vehicles && game.vehicles.nearest(e.pos, 9); if (v) { v.wash(); t('Pneus à la bonne pression, carrosserie rincée.', 'Station'); } else t('Garez le véhicule près de la borne.', 'Station', 'warn'); break; }
      case 'payphone': { const m = this.mission; t(m ? `« ${m.brief} »` : '« Rien d’urgent pour le moment. Profitez de la vallée. »', 'Garde Elena Marsh'); break; }
      case 'propane': t('Votre bouteille de gaz est encore pleine : rien à échanger.', 'Station'); break;
      case 'shop_counter': gp.openShop('counter'); break;
      case 'shop_shelf': gp.openShop(e.shelf || 'food'); break;
      case 'notice_board': gp.openNotices(); break;
      case 'garage_service': case 'garage_lift': gp.openGarage(e.pos); break;
      default: break;
    }
  }

  update(dt, rdt) {
    if (dt <= 0) return;
    const game = this.game;
    for (let i = this.queue.length - 1; i >= 0; i--) if ((this.queue[i].t -= dt) <= 0) { const q = this.queue[i]; this.queue.splice(i, 1); q.fn(); }
    if ((this._t -= dt) > 0) return; this._t = 0.5;
    const m = this.mission, p = game.player;
    if (m) for (const o of m.objectives) if (o.type === 'visit') { const pl = game.world.places[o.place]; if (pl && Math.hypot(pl.x - p.pos.x, pl.z - p.pos.z) < (o.radius || 30)) this._each('visit', (x) => x === o); }
  }

  // Rappel d'objectif à l'écran (désactivable dans les réglages d'affichage).
  _draw() {
    const game = this.game, hud = game.hud; if (!hud || !hud.root) return;
    if (!this.box) { this.box = el('div', { class: 'hud-objective' }); hud.root.append(this.box); }
    const m = this.mission, show = !!m && game.config.hud.objective !== false;
    this.box.classList.toggle('hidden', !show); if (!show) return;
    this.box.replaceChildren(el('div', { class: 'obj-title', text: m.title }), ...this.objectives().map((o) => el('div', { class: 'obj-line' + (o.done ? ' done' : '') + (o.optional ? ' opt' : ''),
      text: (o.done ? '✓ ' : '· ') + o.text + (o.type === 'refuel' && !o.done ? ` (${Math.floor(o.n || 0)} / ${o.litres} L)` : o.type === 'photoSpecies' && !o.done ? ` (${o.n || 0} / ${o.count})` : o.type === 'harvest' && o.count > 1 && !o.done ? ` (${o.n || 0} / ${o.count})` : '') })));
  }

  serialize() { return { active: this.active, progress: this.progress, done: this.done, messages: this.messages, unread: this.unread, flags: this.flags, pending: this.active || (this.game.progress && this.game.progress.free) ? null : this._next || (!this.done.length ? FIRST_MISSION : null) }; }
  deserialize(d) {
    if (!d) return;
    Object.assign(this, { active: d.active || null, progress: d.progress || {}, done: d.done || [], messages: d.messages || [], unread: d.unread || 0, flags: d.flags || {} }); this.queue = [];
    if (!this.active && d.pending) this.queue.push({ t: 4, fn: () => this.start(d.pending) });
    this._draw();
  }
}
export { fmtMoney };
