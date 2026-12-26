// Économie, inventaire (sac, rangements du chalet, benne du pick-up) et besoins du personnage.
import { ITEMS, START_ITEMS, START_STORAGE, STORAGE_LABELS } from '../Data/items.js';
import { FREE_ITEMS, FREE_STORAGE } from '../Data/story.js';
import { clamp } from '../Core/MathUtil.js';
import { el, fmtMoney } from '../UI/Dom.js';

export class Economy {
  constructor() { this.money = 15000; this.unlimited = false; this.ledger = []; this.spent = 0; this.earned = 0; }
  init(game) {
    this.game = game;
    game.events.on('game:new', ({ options } = {}) => {
      const o = options || {};
      this.unlimited = !!o.unlimitedMoney; this.money = o.startMoney != null ? o.startMoney : 15000; this.ledger = []; this.spent = this.earned = 0;
      game.events.emit('economy:change', { money: this.money, delta: 0, unlimited: this.unlimited });
    });
  }
  canAfford(n) { return this.unlimited || this.money >= n - 1e-6; }
  _log(delta, label) {
    this.ledger.unshift({ delta, label, day: this.game.env ? this.game.env.day : 0 }); if (this.ledger.length > 40) this.ledger.length = 40;
    this.game.events.emit('economy:change', { money: this.money, delta, label, unlimited: this.unlimited });
  }
  spend(n, label = 'Achat') {
    if (n <= 0) return true;
    if (!this.canAfford(n)) { this.game.events.emit('hud:toast', { title: 'Compte', text: `Solde insuffisant (${fmtMoney(this.money)}).`, kind: 'warn' }); return false; }
    if (!this.unlimited) this.money = Math.round((this.money - n) * 100) / 100;
    this.spent += n; this._log(-n, label); return true;
  }
  earn(n, label = 'Revenu') { if (n <= 0) return; this.money = Math.round((this.money + n) * 100) / 100; this.earned += n; this._log(n, label); }
  label() { return this.unlimited ? 'Crédits illimités' : fmtMoney(this.money); }
  serialize() { return { money: this.money, unlimited: this.unlimited, ledger: this.ledger, spent: this.spent, earned: this.earned }; }
  deserialize(d) { if (!d) return; this.money = d.money ?? 15000; this.unlimited = !!d.unlimited; this.ledger = d.ledger || []; this.spent = d.spent || 0; this.earned = d.earned || 0; }
}

const copy = (o) => JSON.parse(JSON.stringify(o));

export class Inventory {
  constructor() { this.items = copy(START_ITEMS); this.containers = copy(START_STORAGE); this.worn = {}; this.uses = {}; this.maxKg = 32; }
  init(game) {
    this.game = game;
    game.events.on('game:new', ({ options } = {}) => {
      const free = !!(options && options.mode === 'free');
      this.items = copy(free ? FREE_ITEMS : START_ITEMS); this.containers = copy(free ? FREE_STORAGE : START_STORAGE); this.worn = {}; this.uses = {}; this.maxKg = 32;
      if (free) this.container((options && options.vehicle) || 'pickup').items.fuel_can = 1;
      this._mods(); game.events.emit('inventory:change', {});
    });
  }
  def(id) { return ITEMS[id]; }
  count(id) { return this.items[id] || 0; }
  has(id) { return this.count(id) > 0; }
  weight(bag = this.items) { let w = 0; for (const k in bag) w += (ITEMS[k] ? ITEMS[k].kg : 0) * bag[k]; return w; }
  list(bag = this.items) { return Object.keys(bag).filter((k) => bag[k] > 0 && ITEMS[k]).map((id) => ({ id, def: ITEMS[id], n: bag[id] })); }
  add(id, n = 1, quiet = false) {
    if (!ITEMS[id] || n <= 0) return false;
    this.items[id] = (this.items[id] || 0) + n;
    this.game.events.emit('inventory:change', { id, delta: n });
    if (!quiet) this.game.events.emit('hud:toast', { title: 'Sac', text: `${ITEMS[id].label}${n > 1 ? ' × ' + n : ''}`, time: 2.6 });
    return true;
  }
  remove(id, n = 1) {
    if (this.count(id) < n) return false;
    this.items[id] -= n; if (this.items[id] <= 0) { delete this.items[id]; if (this.worn[id]) { delete this.worn[id]; this._mods(); } }
    this.game.events.emit('inventory:change', { id, delta: -n }); return true;
  }
  container(id) { if (!this.containers[id]) this.containers[id] = {}; return { id, label: STORAGE_LABELS[id] || 'Rangement', items: this.containers[id] }; }
  // Déplace n exemplaires entre le sac (« self ») et un rangement.
  move(from, to, id, n = 1) {
    const a = from === 'self' ? this.items : this.container(from).items, b = to === 'self' ? this.items : this.container(to).items;
    n = Math.min(n, a[id] || 0); if (n <= 0) return false;
    if (to === 'self' && this.weight() + ITEMS[id].kg * n > this.maxKg + 1e-6) { this.game.events.emit('hud:toast', { title: 'Sac', text: 'Trop lourd : déposez du matériel dans un rangement ou la benne.', kind: 'warn' }); return false; }
    a[id] -= n; if (a[id] <= 0) delete a[id]; b[id] = (b[id] || 0) + n;
    if (from === 'self' && this.worn[id] && !this.items[id]) { delete this.worn[id]; this._mods(); }
    this.game.events.emit('inventory:change', { id, delta: to === 'self' ? n : -n }); return true;
  }
  _mods() {
    const p = this.game.player; let vis = 1, noise = 1;
    for (const id in this.worn) { const w = ITEMS[id].wear || {}; vis *= w.visibility || 1; noise *= w.noise || 1; }
    p.visMod = vis; p.noiseMod = noise;
  }
  // Utiliser un objet du sac. Retourne true si quelque chose s'est produit.
  use(id) {
    const game = this.game, d = ITEMS[id], t = (text, kind) => game.events.emit('hud:toast', { title: d.label, text, kind, time: 3.5 });
    if (!d || !this.has(id)) return false;
    if (d.eat) {
      game.needs.consume(d.eat);
      if (d.uses) { this.uses[id] = (this.uses[id] || d.uses) - 1; if (this.uses[id] <= 0) { delete this.uses[id]; this.remove(id, 1); } } else this.remove(id, 1);
      game.events.emit('player:consume', { id }); t(d.eat.thirst && !d.eat.hunger ? 'Vous buvez.' : 'Vous mangez.'); return true;
    }
    if (d.wear) { if (this.worn[id]) delete this.worn[id]; else this.worn[id] = true; this._mods(); t(this.worn[id] ? 'Enfilé.' : 'Retiré.'); game.events.emit('inventory:change', { id }); return true; }
    if (d.equip) { game.tools.equip(game.tools.hand === d.equip ? null : d.equip); return true; }
    if (d.use === 'scent') { game.needs.scentT = 2; game.player.scentMod = 0.45; this.remove(id, 1); t('Votre odeur est masquée pour deux heures.'); return true; }
    if (d.use === 'call') { game.tools.call(); return true; }
    if (d.use === 'fuel') {
      const v = game.vehicles && game.vehicles.nearest(game.player.pos, 6);
      if (!v) { t('Approchez-vous de votre véhicule pour verser le jerrican.', 'warn'); return false; }
      const add = v.refuel(10); if (add < 0.5) { t('Le réservoir est déjà plein.'); return false; }
      this.remove(id, 1); t(`${add.toFixed(1).replace('.', ',')} litres versés dans le réservoir.`); game.events.emit('fuel:done', { vehicle: v, litres: add, cost: 0 }); return true;
    }
    if (id === 'dog_treat') { if (game.dog && game.dog.loaded && game.dog.pos.distanceTo(game.player.pos) < 4) { game.dog.feed(); return true; } t('Votre chien est trop loin.', 'warn'); return false; }
    if (id === 'dog_food') { if (game.dog && game.dog.loaded) { game.dog.hunger = 0; game.dog.affection = clamp(game.dog.affection + 3, 0, 100); this.remove(id, 1); t('Gamelle remplie. Elle n’aura plus faim de la journée.'); return true; } return false; }
    if (id === 'binoculars') { game.player.setBinoculars(!game.player.binoculars); return true; }
    if (id === 'flashlight') { game.player.lampOn = !game.player.lampOn; return true; }
    if (id === 'phone') { game.gamePanels.openPhone(); return true; }
    if (id === 'map_valley') { game.gamePanels.openMap(); return true; }
    return false;
  }
  serialize() { return { items: this.items, containers: this.containers, worn: this.worn, uses: this.uses }; }
  deserialize(d) {
    if (!d) return;
    this.items = d.items || {}; this.containers = d.containers || {}; this.worn = d.worn || {}; this.uses = d.uses || {};
    // Parties antérieures à l'armurerie : la carabine et ses cartouches quittent la penderie, le fusil de chasse est fourni.
    if (!this.containers.storage_armoury) {
      const w = this.containers.storage_wardrobe || {}, a = this.containers.storage_armoury = {};
      for (const id of ['rifle', 'ammo_308']) if (w[id]) { a[id] = w[id]; delete w[id]; }
      if (!this.items.shotgun) { a.shotgun = 1; a.ammo_12 = 25; }
    }
    this._mods(); this.game.events.emit('inventory:change', {});
  }
}

// Faim, soif, fatigue : 0 = comblé, 1 = critique. Désactivables (réglage « survie » de la nouvelle partie).
export class Needs {
  constructor() { this.hunger = 0.3; this.thirst = 0.25; this.fatigue = 0.1; this.scentT = 0; this.enabled = true; this._warn = {}; }
  init(game) {
    this.game = game;
    game.events.on('game:new', ({ options } = {}) => { this.hunger = 0.3; this.thirst = 0.25; this.fatigue = 0.1; this.scentT = 0; this._warn = {}; this.enabled = !options || options.survival !== false; game.player.scentMod = 1; });
  }
  consume(e) {
    this.hunger = clamp(this.hunger - (e.hunger || 0), 0, 1); this.thirst = clamp(this.thirst - (e.thirst || 0), 0, 1); this.fatigue = clamp(this.fatigue - (e.fatigue || 0), 0, 1);
    this._warn = {};
  }
  // Dormir jusqu'à l'heure demandée : le temps avance, la fatigue retombe, la partie est sauvegardée.
  sleep(until) {
    const game = this.game, env = game.env, now = env.time, hours = ((until - now) % 24 + 24) % 24 || 24;
    game.events.emit('sleep:start', { hours });
    env.advance(hours);
    this.fatigue = clamp(this.fatigue - hours / 7, 0, 1); this.hunger = clamp(this.hunger + hours / 20, 0, 1); this.thirst = clamp(this.thirst + hours / 16, 0, 1);
    if (game.dog) { game.dog.energy = 1; game.dog.hunger = clamp(game.dog.hunger + hours / 16, 0, 1); }
    game.events.emit('sleep:end', { hours, time: env.time });
    game.events.emit('save:request', 'auto');
    return hours;
  }
  update(dt) {
    const game = this.game, p = game.player, env = game.env;
    if (dt <= 0 || !env) return;
    const hrs = dt * (env.timeScale || 60) / 3600;
    if (this.scentT > 0 && (this.scentT -= hrs) <= 0) { p.scentMod = 1; game.events.emit('hud:toast', { text: 'Le neutralisant d’odeur ne fait plus effet.', time: 3 }); }
    const gp = game.config.gameplay;
    if (this.enabled && gp.survival !== false) {
      const effort = p.running ? 2.2 : p.speed > 1 ? 1.2 : 1;
      if (gp.hunger !== false) { this.hunger = clamp(this.hunger + hrs / 16 * effort, 0, 1); this.thirst = clamp(this.thirst + hrs / 11 * effort, 0, 1); } else this.hunger = this.thirst = 0;
      if (gp.fatigue !== false) this.fatigue = clamp(this.fatigue + hrs / 19 * effort, 0, 1); else this.fatigue = 0;
      const worst = Math.max(this.hunger, this.thirst, this.fatigue);
      if (worst > 0.9 && p.stamina > 0.45) p.stamina = Math.max(0.45, p.stamina - dt * 0.2);
      for (const [k, text] of [['hunger', 'Vous avez faim. Mangez quelque chose : réfrigérateur du chalet, sac ou boutique.'], ['thirst', 'Vous avez soif. Buvez à un robinet ou ouvrez une bouteille.'], ['fatigue', 'La fatigue se fait sentir. Un café aide, une nuit de sommeil répare.']]) {
        if (this[k] > 0.75 && !this._warn[k]) { this._warn[k] = true; game.events.emit('hud:toast', { title: 'Besoins', text, kind: 'warn', time: 6 }); } else if (this[k] < 0.6) this._warn[k] = false;
      }
    }
    // Rappel discret dans le coin bas gauche.
    const hud = game.hud; if (!hud || !hud.bottom) return;
    if (!this.chip) { this.chip = el('div', { class: 'hud-needs' }); hud.bottom.append(this.chip); }
    const txt = this.enabled ? [this.hunger > 0.6 ? 'Faim' : '', this.thirst > 0.6 ? 'Soif' : '', this.fatigue > 0.6 ? 'Fatigue' : ''].filter(Boolean).join(' · ') : '';
    if (txt !== this._txt) { this._txt = txt; this.chip.textContent = txt; }
  }
  serialize() { return { hunger: this.hunger, thirst: this.thirst, fatigue: this.fatigue, scentT: this.scentT, enabled: this.enabled }; }
  deserialize(d) { if (!d) return; Object.assign(this, { hunger: d.hunger ?? 0.3, thirst: d.thirst ?? 0.25, fatigue: d.fatigue ?? 0.1, scentT: d.scentT || 0, enabled: d.enabled !== false }); this.game.player.scentMod = this.scentT > 0 ? 0.45 : 1; }
}
