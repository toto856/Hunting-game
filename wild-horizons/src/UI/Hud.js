// Affichage tête haute minimal : boussole, heure et météo, endurance, invite d'interaction,
// notifications, nom des lieux. Entièrement masquable (F3).
import { el, clear, kbd } from './Dom.js';
import { PLACES } from '../World/WorldMap.js';

const CARDINALS = [[0, 'N'], [45, 'NE'], [90, 'E'], [135, 'SE'], [180, 'S'], [225, 'SO'], [270, 'O'], [315, 'NO']];
const STANCES = { stand: '', crouch: 'Accroupi', prone: 'Couché' };

export class Hud {
  async init(game) {
    const root = this.root = el('div', { id: 'hud', class: 'hidden' });
    document.getElementById('ui').append(root);
    this.visible = true;
    // Boussole.
    this.strip = el('div', { class: 'compass-strip' });
    this.ticks = [];
    for (let rep = -1; rep <= 1; rep++) {
      for (const [deg, label] of CARDINALS) this._tick(deg + rep * 360, label, label.length === 1 ? 'major' : '');
      for (let d = 15; d < 360; d += 15) if (d % 45) this._tick(d + rep * 360, String(d), '');
    }
    this.poiTicks = el('div', {}); this.strip.append(this.poiTicks);
    this.region = el('div', { class: 'hud-region' });
    root.append(el('div', { class: 'hud-top' }, [el('div', { class: 'compass' }, [this.strip, el('div', { class: 'compass-needle' })]), this.region]));
    // Heure, date, météo.
    this.clock = el('div', { class: 'hud-clock' }); this.meta = el('div', { class: 'hud-meta' }); this.meta2 = el('div', { class: 'hud-meta' });
    this.info = el('div', { class: 'hud-info' }, [this.clock, this.meta, this.meta2]);
    root.append(this.info);
    // Endurance, posture.
    this.staminaFill = el('div', { class: 'gauge-fill' });
    this.stamina = el('div', { class: 'gauge' }, [el('div', { class: 'gauge-label', text: 'Endurance' }), el('div', { class: 'gauge-bar' }, this.staminaFill)]);
    this.stance = el('div', { class: 'hud-stance' });
    this.bottom = el('div', { class: 'hud-bottom' }, [this.stamina, this.stance]);
    root.append(this.bottom);
    this.reticle = el('div', { class: 'reticle' }); root.append(this.reticle);
    this.prompt = el('div', { class: 'prompt panel hidden' }); this.hold = el('div', { class: 'hold' }); root.append(this.prompt);
    this.toasts = el('div', { class: 'toasts' }); root.append(this.toasts);
    this.place = el('div', { class: 'place-title' }, [el('h2'), el('div')]); root.append(this.place);
    this.debug = el('div', { class: 'debug hidden' }); root.append(this.debug);
    this.extra = el('div', {}); root.append(this.extra); // zone libre pour d'autres systèmes (véhicule, chien, missions…)

    game.events.on('game:state', ({ state }) => { root.classList.toggle('hidden', state === 'loading' || state === 'menu'); });
    game.events.on('interact:target', () => { this._promptKey = null; });
    game.events.on('hud:toast', (t) => this.toast(t.text, t.title, t.kind, t.time));
    game.events.on('save:done', ({ ok, persistent }) => this.toast(ok ? (persistent ? 'Partie sauvegardée.' : 'Partie sauvegardée pour cette session seulement (stockage du navigateur indisponible).') : 'La sauvegarde a échoué.', 'Sauvegarde', ok ? '' : 'warn'));
    game.events.on('player:bounds', () => { if (!this._boundsT || performance.now() - this._boundsT > 6000) { this._boundsT = performance.now(); this.toast('Vous atteignez la limite de la zone ouverte de Black Pine Valley.', 'Limite de la carte', 'warn'); } });
    game.events.on('weather:change', ({ label }) => this.toast(`Le temps change : ${label.toLowerCase()}.`, 'Météo'));
    this._slow = 0; this._regionName = ''; this._placeShown = new Set();
    this.showDebug = new URLSearchParams(location.search).has('debug');
  }

  _tick(deg, label, cls) { const t = el('div', { class: 'compass-tick ' + cls, text: label, style: { left: deg * 4 + 'px' } }); this.strip.append(t); }

  toast(text, title = '', kind = '', time = 5.5) {
    const t = el('div', { class: 'toast panel ' + (kind || '') }, [title ? el('b', { text: title }) : null, text]);
    this.toasts.append(t);
    while (this.toasts.children.length > 4) this.toasts.firstChild.remove();
    setTimeout(() => { t.classList.add('out'); setTimeout(() => t.remove(), 700); }, time * 1000);
  }
  showPlace(name, sub = 'Black Pine Valley') {
    this.place.firstChild.textContent = name; this.place.lastChild.textContent = sub; this.place.classList.add('on');
    clearTimeout(this._placeT); this._placeT = setTimeout(() => this.place.classList.remove('on'), 4200);
  }

  update(dt, rdt) {
    const game = this.game, p = game.player, env = game.env;
    if (game.input.pressed('hud')) { this.visible = !this.visible; }
    const hudCfg = game.config.hud;
    const show = this.visible && game.state !== 'menu' && game.state !== 'loading' && !(game.photo && game.photo.active);
    this.root.style.opacity = show ? '1' : '0';
    if (!show || !p) return;
    // Boussole : cap en degrés (0 = nord, sens horaire).
    const yaw = game.camera.rotation.y;
    let heading = ((-yaw * 180 / Math.PI) % 360 + 360) % 360;
    this.strip.style.transform = `translateX(${-heading * 4}px)`;
    this.strip.parentElement.parentElement.style.display = hudCfg.compass === false ? 'none' : '';
    // Invite d'interaction.
    const it = game.interact && game.interact.current;
    if (it) {
      const label = game.interact.labelOf(it), sec = game.interact.secondaryLabelOf(it);
      const key = label + '|' + sec;
      if (key !== this._promptKey) {
        this._promptKey = key; clear(this.prompt);
        this.prompt.append(el('span', {}, [kbd(game.input.label('interact')), ' ', label]));
        if (sec) this.prompt.append(el('span', { style: { color: 'var(--paper-dim)' } }, [kbd(game.input.label('secondary')), ' ', sec]));
        this.prompt.append(this.hold);
      }
      this.hold.style.width = it.hold ? `${Math.min(1, game.interact.holdT / it.hold) * 100}%` : '0';
      this.prompt.classList.remove('hidden');
    } else this.prompt.classList.add('hidden');
    this.reticle.style.display = hudCfg.reticle === false || p.driving || p.binoculars ? 'none' : '';
    // Endurance (affichée quand elle est entamée).
    this.staminaFill.style.width = `${p.stamina * 100}%`;
    this.stamina.classList.toggle('low', p.stamina < 0.25);
    this.stamina.style.opacity = p.stamina < 0.985 && !p.driving ? '1' : '0';
    this._slow -= rdt;
    if (this._slow > 0) return;
    this._slow = 0.25;
    this.stance.textContent = p.driving ? '' : (p.swimming ? 'Nage' : STANCES[p.stance]);
    this.clock.textContent = env.clock;
    this.meta.textContent = `${env.dateLabel} · ${env.seasonName}`;
    this.meta2.textContent = `${game.weather ? game.weather.label : ''} · ${Math.round(env.temperature)} °C`;
    this.info.style.display = hudCfg.clock === false ? 'none' : '';
    const region = game.world.regionAt(p.pos.x, p.pos.z).name;
    if (region !== this._regionName) { this._regionName = region; this.region.textContent = region; if (game.state === 'playing' && this._seenFirst) this.showPlace(region); this._seenFirst = true; }
    // Lieux nommés : annonce à l'approche (une fois par partie).
    for (const [id, pl] of Object.entries(PLACES)) {
      if (this._placeShown.has(id)) continue;
      if (Math.hypot(pl.x - p.pos.x, pl.z - p.pos.z) < 38) { this._placeShown.add(id); if (game.state === 'playing') { this.showPlace(pl.name, region); game.events.emit('place:discovered', { id, name: pl.name }); } }
    }
    if (this.showDebug) {
      this.debug.classList.remove('hidden');
      const info = game.renderer.info.render;
      this.debug.textContent = `${game.fps.toFixed(0)} i/s · ${(info.triangles / 1000).toFixed(0)}k tri · ${info.calls} appels\n${p.pos.x.toFixed(1)}, ${p.pos.y.toFixed(1)}, ${p.pos.z.toFixed(1)} · ${p.surface}\n${game.gpu}`;
    }
  }

  serialize() { return { places: [...this._placeShown] }; }
  deserialize(d) { this._placeShown = new Set(d.places || []); }
}
