// Sauvegardes : emplacements versionnés dans le stockage du navigateur, sauvegarde automatique,
// copie de secours de la sauvegarde précédente, migrations entre versions du format.
export const SAVE_VERSION = 1;
const PREFIX = 'wildhorizons.save.';

// Migrations : MIGRATIONS[n] transforme une sauvegarde de version n en version n + 1.
const MIGRATIONS = {};

export class Save {
  constructor() { this.available = true; this.autoEvery = 300; this._timer = 0; this.playtime = 0; this.memory = new Map(); this.lastSavedAt = 0; }

  async init(game) {
    try { localStorage.setItem(PREFIX + 'probe', '1'); localStorage.removeItem(PREFIX + 'probe'); } catch { this.available = false; }
    game.events.on('save:request', (slot) => this.save(slot || 'auto'));
    window.addEventListener('beforeunload', () => { if (game.state === 'playing' || game.state === 'paused') this.save('auto', true); });
  }

  _get(key) { if (this.available) { try { return localStorage.getItem(key); } catch { return null; } } return this.memory.get(key) || null; }
  _set(key, value) {
    if (this.available) { try { localStorage.setItem(key, value); return true; } catch (e) { console.warn('[sauvegarde] écriture impossible', e); return false; } }
    this.memory.set(key, value); return true;
  }

  has(slot = 'auto') { return !!this._get(PREFIX + slot); }
  info(slot = 'auto') { try { const raw = this._get(PREFIX + slot); return raw ? JSON.parse(raw).meta : null; } catch { return null; } }
  list() { return ['auto', 'slot1', 'slot2', 'slot3'].map((slot) => ({ slot, meta: this.info(slot) })); }

  save(slot = 'auto', quiet = false) {
    const game = this.game;
    if (!game.player || game.state === 'loading' || game.state === 'menu') return false;
    const env = game.env;
    const data = {
      version: SAVE_VERSION, savedAt: Date.now(),
      meta: { place: game.world.regionAt(game.player.pos.x, game.player.pos.z).name, clock: env.clock, date: env.dateLabel, season: env.seasonName, playtime: Math.round(this.playtime), money: game.economy ? game.economy.money : undefined },
      systems: game.serialize(),
    };
    let json;
    try { json = JSON.stringify(data); } catch (e) { console.error('[sauvegarde]', e); return false; }
    const previous = this._get(PREFIX + slot);
    if (previous) this._set(PREFIX + slot + '.bak', previous);
    const ok = this._set(PREFIX + slot, json);
    this.lastSavedAt = Date.now();
    if (!quiet) game.events.emit('save:done', { slot, ok, persistent: this.available });
    return ok;
  }

  // Lit une sauvegarde (ou sa copie de secours si elle est illisible) et la met au format courant.
  read(slot = 'auto') {
    for (const key of [PREFIX + slot, PREFIX + slot + '.bak']) {
      try {
        const raw = this._get(key); if (!raw) continue;
        let data = JSON.parse(raw);
        while (data.version < SAVE_VERSION) { const m = MIGRATIONS[data.version]; if (!m) break; data = m(data); data.version++; }
        if (data.version > SAVE_VERSION) continue; // sauvegarde d'une version plus récente du jeu
        return data;
      } catch (e) { console.warn('[sauvegarde] lecture', key, e); }
    }
    return null;
  }

  load(slot = 'auto') {
    const data = this.read(slot);
    if (!data) return false;
    this.playtime = (data.meta && data.meta.playtime) || 0;
    this.game.deserialize(data.systems);
    this.game.events.emit('save:loaded', { slot });
    return true;
  }

  remove(slot) { try { localStorage.removeItem(PREFIX + slot); localStorage.removeItem(PREFIX + slot + '.bak'); } catch { /* indisponible */ } this.memory.delete(PREFIX + slot); }

  update(dt, rdt) {
    if (this.game.state !== 'playing') return;
    this.playtime += rdt; this._timer += rdt;
    if (this._timer >= this.autoEvery) { this._timer = 0; this.save('auto'); }
  }
}
