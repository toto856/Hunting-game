// Progression : mode de jeu (Histoire ou Monde libre), expérience, rang de chasseur et déblocages.
// En Monde libre tout est permis : allows() répond toujours oui et l'expérience n'est pas comptée.
import { RANKS, XP, CHAPTERS, GAME_MODES } from '../Data/story.js';
import { MISSIONS } from '../Data/missions.js';

export class Progress {
  constructor() { this.mode = 'story'; this.xp = 0; this.rank = 0; this.seen = {}; this.granted = {}; this.vehicle = 'pickup'; this.owned = { pickup: true }; }

  init(game) {
    this.game = game;
    const ev = game.events;
    ev.on('game:new', ({ options } = {}) => {
      const o = options || {};
      this.mode = o.mode === 'free' ? 'free' : 'story';
      this.xp = 0; this.rank = this.free ? RANKS.length - 1 : 0; this.seen = {}; this.granted = {};
      this.vehicle = o.vehicle || 'pickup'; this.owned = { pickup: true, [this.vehicle]: true };
      this._apply(); this._emit(0, '', false);
    });
    ev.on('mission:complete', ({ mission }) => this.add(mission.xp || 60, `Mission — ${mission.title}`));
    ev.on('photo:taken', ({ photo }) => {
      if (!photo || !photo.species) return;
      let n = XP.photo(photo.score || 0);
      if ((photo.score || 0) >= 35 && !this.seen[photo.species]) { this.seen[photo.species] = 1; n += XP.newSpecies; }
      this.add(n, 'Photographie');
    });
    ev.on('harvest:done', ({ legal, animal }) => this.add(legal ? XP.harvest + (animal && animal.fatal === 'clean' ? XP.clean : 0) : XP.fine, legal ? 'Prélèvement conforme' : 'Infraction'));
    ev.on('dog:point', () => this.add(XP.dogPoint, 'Arrêt du chien'));
    // Sauvegarde antérieure aux modes de jeu : elle ne contient pas de progression, on la reconstitue.
    ev.on('save:loaded', () => { if (!this._loaded) this.deserialize(null); this._loaded = false; });
  }

  get free() { return this.mode === 'free'; }
  get level() { return this.rank + 1; }                      // rang affiché : 1 à 5
  get title() { return this.free ? GAME_MODES.free.label : RANKS[this.rank].title; }
  next() { return this.free ? null : RANKS[this.rank + 1] || null; }
  // Part du chemin vers le rang suivant, de 0 à 1.
  ratio() { const n = this.next(); if (!n) return 1; const a = RANKS[this.rank].xp; return Math.max(0, Math.min(1, (this.xp - a) / (n.xp - a))); }
  allows(level) { return this.free || !level || this.level >= level; }
  discount() { return this.free ? 0 : RANKS[this.rank].discount || 0; }
  price(p) { return Math.round(p * (1 - this.discount()) * 100) / 100; }
  owns(id) { return this.free || !!this.owned[id]; }
  own(id) { this.owned[id] = true; this._emit(0, '', false); }
  // Chapitre de l'histoire en cours : celui de la mission active, sinon de la prochaine.
  chapter() {
    const ms = this.game.missions; if (!ms || this.free) return null;
    const id = ms.active || ms._next || CHAPTERS.flatMap((c) => c.missions).find((m) => !ms.done.includes(m));
    const i = CHAPTERS.findIndex((c) => c.missions.includes(id));
    return i < 0 ? null : { index: i, ...CHAPTERS[i], done: CHAPTERS[i].missions.filter((m) => ms.done.includes(m)).length };
  }
  storyDone() { const ms = this.game.missions; return !!ms && CHAPTERS.every((c) => c.missions.every((m) => ms.done.includes(m))); }

  add(n, why) {
    if (this.free || !n) return;
    this.xp = Math.max(0, Math.round(this.xp + n));
    let up = false;
    while (this.rank < RANKS.length - 1 && this.xp >= RANKS[this.rank + 1].xp) { this.rank++; up = true; this._rankUp(); }
    this._emit(n, why, up);
    if (!up && Math.abs(n) >= 10) this.game.events.emit('hud:toast', { text: `${n > 0 ? '+' : '−'}${Math.abs(n)} XP · ${why}`, time: 3.2, kind: n < 0 ? 'warn' : '' });
  }
  _emit(delta, why, up) { this.game.events.emit('progress:change', { xp: this.xp, rank: this.rank, level: this.level, delta, why, up, mode: this.mode }); }

  _rankUp() {
    const game = this.game, r = RANKS[this.rank];
    this._apply(true);
    game.events.emit('hud:toast', { title: `Rang ${this.level} — ${r.title}`, text: r.gives.join(' · '), time: 11 });
    if (game.phone && game.phone.note) game.phone.note('Office du parc', `Vous passez au rang ${this.level} : ${r.title}. ${r.gives.join('. ')}.`);
    game.events.emit('progress:rank', { rank: this.rank, level: this.level, title: r.title });
    game.events.emit('save:request', 'auto');
  }
  // Effets des rangs acquis : objets déposés (une seule fois), capacité du sac.
  _apply(announce) {
    const game = this.game, inv = game.inventory; if (!inv) return;
    let bag = 32;
    if (this.free) bag = 42;
    else for (let i = 0; i <= this.rank; i++) {
      const r = RANKS[i]; if (r.bag) bag = Math.max(bag, r.bag);
      if (r.grant && !this.granted[i]) {
        this.granted[i] = 1;
        for (const box in r.grant) { const c = inv.container(box).items; for (const id in r.grant[box]) c[id] = (c[id] || 0) + r.grant[box][id]; }
        game.events.emit('inventory:change', {});
      }
    }
    inv.maxKg = bag;
  }
  // Dépose tout de suite ce qu'une mission exige (si le rang n'a pas encore été atteint par l'expérience).
  ensure(rankIndex) { if (this.free || this.rank >= rankIndex) return; this.xp = Math.max(this.xp, RANKS[rankIndex].xp); while (this.rank < rankIndex) { this.rank++; this._rankUp(); } this._emit(0, '', true); }

  serialize() { return { mode: this.mode, xp: this.xp, rank: this.rank, seen: this.seen, granted: this.granted, vehicle: this.vehicle, owned: this.owned }; }
  deserialize(d) {
    const game = this.game, ms = game.missions, inv = game.inventory;
    this._loaded = !!d;
    if (!d) {
      // Partie antérieure aux modes de jeu : histoire, expérience reconstituée d'après les missions terminées.
      this.mode = game.economy && game.economy.unlimited ? 'free' : 'story';
      this.xp = (ms ? ms.done : []).reduce((s, id) => s + ((MISSIONS[id] && MISSIONS[id].xp) || 60), 0);
      this.rank = this.free ? RANKS.length - 1 : 0; while (!this.free && this.rank < RANKS.length - 1 && this.xp >= RANKS[this.rank + 1].xp) this.rank++;
      this.seen = {}; this.granted = {}; this.vehicle = 'pickup'; this.owned = { pickup: true };
      // Le fusil a déjà été fourni à ces parties : ne pas le déposer une seconde fois.
      const has = (id) => inv && (inv.has(id) || Object.values(inv.containers).some((c) => c[id] > 0));
      if (has('shotgun')) this.granted[1] = 1;
    } else {
      this.mode = d.mode === 'free' ? 'free' : 'story'; this.xp = d.xp || 0; this.rank = Math.max(0, Math.min(RANKS.length - 1, d.rank || 0));
      this.seen = d.seen || {}; this.granted = d.granted || {}; this.vehicle = d.vehicle || 'pickup'; this.owned = d.owned || { pickup: true };
    }
    this._apply(); this._emit(0, '', false);
  }
}
