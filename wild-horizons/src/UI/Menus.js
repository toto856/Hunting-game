// Menus du jeu : accueil (le monde vivant reste visible derrière), nouvelle partie, chargement, pause, paramètres, aide, crédits.
// L'accueil et la pause sont une couche plein écran dans #ui ; l'aide en jeu (F1) passe par game.panels.
import { el, clear, kbd, fmtMoney, useStyle } from './Dom.js';
import { WEATHER_TYPES } from '../Weather/Weather.js';
import { row, seg, toggle, slider, stepper, select, section, fmtClock, fmtPlaytime } from './MenuWidgets.js';
import { buildSettings, DIFFICULTIES } from './MenuSettings.js';
import { buildHelp, buildHelpWindow, buildCredits } from './MenuHelp.js';
import { GAME_MODES } from '../Data/story.js';
import { GRAPHICS_MODES } from '../Core/Config.js';
import { VEHICLES, PAINTS } from '../Data/vehicles.js';

const SEASONS = ['Printemps', 'Été', 'Automne', 'Hiver'];
const SLOT_NAMES = { auto: 'Sauvegarde automatique', slot1: 'Emplacement 1', slot2: 'Emplacement 2', slot3: 'Emplacement 3' };
const MANUAL_SLOTS = ['slot1', 'slot2', 'slot3'];
const START_MONEY = 15000;

// Modes d'apparition des animaux (cahier des charges, §60) ; density = densité proposée quand on choisit le mode.
export const SPAWN_MODES = [
  { value: 'natural', label: 'Naturel', density: 1, text: 'Répartition selon l’habitat, la saison, la météo et les ressources de chaque région.' },
  { value: 'persistent', label: 'Persistant', density: 1, text: 'Chaque animal est enregistré individuellement : on peut le retrouver plusieurs jours plus tard.' },
  { value: 'random', label: 'Aléatoire', density: 1, text: 'Population régénérée à partir de la graine du monde.' },
  { value: 'realistic', label: 'Réaliste à faible densité', density: 0.5, text: 'Animaux moins nombreux, rencontres rares, observation exigeante.' },
  { value: 'abundant', label: 'Abondant', density: 2, text: 'Animaux plus nombreux, rencontres fréquentes : une partie plus accessible.' },
  { value: 'extreme', label: 'Extrême', density: 5, text: 'Bac à sable : la population est multipliée artificiellement.' },
  { value: 'custom', label: 'Personnalisé', density: 1, text: 'Population réglée espèce par espèce.' },
  { value: 'battue', label: 'Spécial battue', density: 1, text: 'Population propre à une session de battue.' },
  { value: 'photo', label: 'Photographie', density: 1, text: 'Grande diversité d’espèces, animaux entièrement protégés : un mode dédié à l’observation.' },
  { value: 'sandbox', label: 'Sandbox', density: 1, text: 'Éditeur libre réservé aux parties personnalisées.' },
];
export const SPAWN_DENSITIES = [0.25, 0.5, 0.75, 1, 1.5, 2, 3, 5, 10];
const randomSeed = () => 100000 + Math.floor(Math.random() * 900000);

function describeMeta(meta, short) {
  if (!meta) return '';
  const head = [meta.place, [meta.date, meta.clock].filter(Boolean).join(', ')].filter(Boolean).join(' — ');
  if (short) return head;
  const tail = [meta.season, fmtPlaytime(meta.playtime), typeof meta.money === 'number' ? fmtMoney(meta.money) : null].filter(Boolean).join(' · ');
  return tail ? `${head} · ${tail}` : head;
}

export class Menus {
  constructor() {
    this.layer = null; this.kind = null; this.screen = null;
    this.slot = 'slot1';      // emplacement de la partie en cours (sauvegarde rapide, choix par défaut du menu Pause)
    this.options = null;      // options de la dernière « nouvelle partie »
    this._grace = 0; this._openedAt = 0; this._panelStamp = -1e9; this._swallowClick = false;
    this._settings = { tab: 'graphics', capture: { active: false, finish: null, cancel: null } };
    this._cancelInline = null; this._dispose = null; this._saved = new Set(); this._saveMsg = null;
    this._confirmQuit = false; this._quitFailed = false; this._cam = null; this._new = null;
  }

  get visible() { return !!this.layer; }

  async init(game) {
    useStyle('styles/menus.css');
    const ev = game.events;
    ev.on('game:state', ({ state }) => {
      document.body.classList.toggle('in-menu', state === 'menu'); document.body.classList.toggle('in-pause', state === 'paused');
      if (state === 'playing' && !this._hinted) {                       // rappel unique : les réglages s'ouvrent sans quitter la partie
        this._hinted = true;
        const k = (a) => (this.game.input.label ? this.game.input.label(a, 'global') : '') || (a === 'settings' ? 'O' : 'F6');
        setTimeout(() => { if (this.game.state === 'playing') ev.emit('hud:toast', { title: 'Paramètres en jeu', text: `${k('settings')} ouvre les paramètres · ${k('gfxMode')} change le mode graphique`, time: 6 }); }, 12000);
      }
    });
    ev.on('game:enter', () => {
      this._grace = performance.now() + 1000; this._closeLayer(); this._releaseCamera();
      if (game.hud && game.config.hud.enabled === false) game.hud.visible = false; // réglage « Afficher l'interface en jeu » conservé d'une session à l'autre
    });
    ev.on('panel:open', () => { this._panelStamp = performance.now(); });
    ev.on('panel:close', () => { this._panelStamp = performance.now(); });
    ev.on('input:lock', (locked) => this._onLock(locked));
    ev.on('save:done', (r) => { this._saveMsg = r; if (r && r.ok && r.slot) this._saved.add(r.slot); });
    window.addEventListener('keydown', (e) => this._onKey(e), true); // phase de capture : avant Core/Input
    document.addEventListener('visibilitychange', () => { if (document.hidden && this._canAutoPause()) this.openPause(); });
  }

  // ───────────────────────────── États ─────────────────────────────

  showMain() {
    const game = this.game;
    game.setState('menu');
    document.body.classList.add('in-menu');
    game.input.setContext('ui'); game.input.exitLock();
    this._installCamera();
    this._openLayer('main');
  }

  openPause() {
    const game = this.game;
    if (this.layer || game.state !== 'playing' || (game.panels && game.panels.any)) return false;
    game.setState('paused');
    game.input.setContext('ui'); game.input.exitLock();
    this._openLayer('pause');
    return true;
  }

  // Paramètres ouverts directement depuis le jeu (touche dédiée) : Retour ramène au jeu, pas au menu de pause.
  openSettings(tab) {
    if (!this.openPause()) return false;
    if (tab) this._settings.tab = tab;
    this._direct = true;
    return this.open('settings');
  }

  // Mode graphique suivant, appliqué tout de suite, sans quitter la partie.
  cycleGraphics() {
    const cfg = this.game.config, cur = cfg.data.quality && cfg.data.quality.preset;
    const i = GRAPHICS_MODES.findIndex((m) => m.preset === cur), next = GRAPHICS_MODES[(i + 1) % GRAPHICS_MODES.length];
    cfg.setPreset(next.preset);
    this.game.events.emit('hud:toast', { title: 'Mode graphique', text: next.label + ' — ' + next.text, time: 3.2 });
    return next.preset;
  }

  // fromClick : la reprise vient d'un clic, le navigateur accepte alors de reverrouiller la souris.
  resume(fromClick = true) {
    const game = this.game;
    if (!this.layer || this.kind !== 'pause') return false;
    this._closeLayer();
    game.input.setContext(game.player && game.player.driving ? 'vehicle' : 'foot');
    game.setState('playing');
    this._grace = performance.now() + 1000;
    if (fromClick) game.input.requestLock();
    else if (game.input.lockAvailable && !game.input.locked) game.events.emit('hud:toast', { text: 'Cliquez dans la vue pour reprendre le contrôle du regard.', time: 4 });
    return true;
  }

  _enter(fresh) {
    const game = this.game;
    this._closeLayer(); this._releaseCamera();
    game.input.setContext(!fresh && game.player && game.player.driving ? 'vehicle' : 'foot');
    game.setState('playing');
    game.events.emit('game:enter', { fresh });
    this._grace = performance.now() + 1000;
    game.input.requestLock();
  }

  startNewGame(options) {
    const game = this.game, cfg = game.config, o = options;
    this.options = o; this.slot = o.slot || this.slot;
    this._saved.add(this.slot); // le joueur a été prévenu : cet emplacement est celui de la nouvelle partie
    cfg.set('gameplay.difficulty', o.difficulty);
    cfg.set('gameplay.unlimitedMoney', !!o.unlimitedMoney);
    cfg.set('gameplay.survival', !!o.survival);
    game.events.emit('game:new', { options: o });
    if (game.env) {
      game.env.setSeason(o.season);
      if (game.seasons && game.seasons.apply) game.seasons.apply(game);
      game.env.setTime(o.time);
    }
    if (o.weather && o.weather !== 'auto' && game.weather) game.weather.set(o.weather, true, false);
    if (game.player) {
      const mode = cfg.gameplay.startCamera === 'third' ? 'tp' : 'fp';
      if (game.player.mode !== mode) { game.player.mode = mode; game.events.emit('player:camera', mode); }
    }
    this._enter(true);
    return o;
  }

  newGameOptions() {
    const o = this._new || this._newDefaults();
    const seed = Number.isFinite(o.spawn.seed) && o.spawn.seed > 0 ? o.spawn.seed : randomSeed();
    return {
      mode: o.mode, season: o.season, weather: o.weather, time: o.time, difficulty: o.difficulty, unlimitedMoney: o.mode === 'free', survival: o.survival,
      vehicle: o.mode === 'free' ? o.vehicle : 'pickup', vehicleColor: o.mode === 'free' ? o.vehicleColor : null,
      startMoney: o.mode === 'story' ? START_MONEY : null, spawn: { mode: o.spawn.mode, density: o.spawn.density, seed }, slot: o.slot,
    };
  }

  loadSlot(slot) {
    const game = this.game;
    if (!game.save || !game.save.load(slot)) return false;
    if (slot !== 'auto') { this.slot = slot; this._saved.add(slot); }
    this._enter(false);
    return true;
  }

  // Retour à l'accueil : sauvegarde automatique puis rechargement de la page (le monde repart d'un état propre).
  quitToMain(force = false) {
    const game = this.game;
    const ok = force || !game.save || game.save.save('auto', true);
    if (!ok) { this._quitFailed = true; this._renderCol('quit-no'); return false; }
    this._reload();
    return true;
  }
  _reload() { location.reload(); }

  toggleHelp() {
    const game = this.game;
    if (this.layer) return this.screen === 'help' ? this.back() : this.open('help');
    if (!game.panels || game.state !== 'playing') return false;
    return game.panels.toggle('help', () => buildHelpWindow(game, () => game.panels.close('help')));
  }

  _canAutoPause() {
    const game = this.game, now = performance.now();
    if (this.layer || game.state !== 'playing' || (game.panels && game.panels.any)) return false;
    return now >= this._grace && now - this._panelStamp > 400;
  }

  // Souris libérée en jeu (Échap capté par le navigateur, changement de fenêtre) : on ouvre la pause.
  _onLock(locked) {
    if (locked || !this._canAutoPause()) return;
    const game = this.game;
    if (game.timeScale === 0 || (game.player && game.player.cameraOverride)) return; // mode photo, cinématique : libération volontaire
    this.openPause();
  }

  update() {
    const game = this.game, input = game.input, panels = game.panels;
    if (this.layer) {
      if (this._settings.capture.active) return;
      if (input.pressed('help') && this.screen !== 'help') { this.open('help'); return; }
      if ((input.pressed('pause') || input.pressed('back')) && performance.now() - this._openedAt > 250) this.back();
      return;
    }
    if (game.state !== 'playing') return;
    const busy = !!(panels && panels.any);
    if (input.pressed('help')) { this.toggleHelp(); return; }
    if (input.pressed('quicksave') && game.save && !busy) game.save.save(this.slot || 'auto');
    if (input.pressed('gfxMode') && !busy) { this.cycleGraphics(); return; }
    if (input.pressed('settings') && !busy && performance.now() >= this._grace) { this.openSettings(); return; }
    if (input.pressed('pause') && !busy && (!panels || panels.escapeFrame !== game.frame) && performance.now() >= this._grace) this.openPause();
  }

  serialize() { return { slot: this.slot, options: this.options }; }
  deserialize(d) { if (!d) return; if (d.slot) { this.slot = d.slot; this._saved.add(d.slot); } this.options = d.options || null; }

  // ───────────────────────────── Caméra de l'accueil ─────────────────────────────

  // Survol lent du lac en direction du chalet, toujours à plus de 6 m du sol et de l'eau.
  _installCamera() {
    const game = this.game, player = game.player, world = game.world;
    if (!player || !world) return;
    const house = (world.padById && world.padById.house) || { x: 0, z: 0 };
    const level = (x, z) => Math.max(world.heightAt(x, z), world.waterAt ? world.waterAt(x, z) : -Infinity);
    const targetY = level(house.x, house.z) + 4;
    let t = 0, y = null;
    const cam = (camera, rdt) => {
      const step = Math.min(rdt || 0, 0.1);
      t += step;
      const s = 0.5 - 0.5 * Math.cos((t / 180) * Math.PI * 2); // approche en 90 s, puis recul, sans à-coup
      const dist = 360 - 262 * s, ang = -0.1 + 0.3 * s + 0.03 * Math.sin(t * 0.05);
      const x = house.x + Math.cos(ang) * dist, z = house.z + Math.sin(ang) * dist;
      const here = level(x, z);
      const base = Math.max(here, level(x + 14, z), level(x - 14, z), level(x, z + 14), level(x, z - 14));
      const want = base + 7.5 + 9 * (1 - s);
      y = y === null ? want : y + (want - y) * (1 - Math.exp(-step * 0.8));
      y = Math.max(y, here + 6.2);
      camera.position.set(x, y, z);
      camera.lookAt(house.x, targetY + 2 * (1 - s), house.z);
      const fov = game.config.data.fov;
      if (camera.fov !== fov) { camera.fov = fov; camera.updateProjectionMatrix(); }
    };
    this._cam = cam; player.cameraOverride = cam;
  }

  _releaseCamera() {
    const p = this.game.player;
    if (p && this._cam && p.cameraOverride === this._cam) p.cameraOverride = null;
    this._cam = null;
  }

  // ───────────────────────────── Couche plein écran ─────────────────────────────

  _openLayer(kind) {
    this._closeLayer();
    this.kind = kind; this.screen = null; this._confirmQuit = false; this._quitFailed = false;
    this.col = el('div', { class: 'mn-col' });
    this.sheetHost = el('div', { class: 'mn-sheet-host' });
    this.layer = el('div', { class: `mn-layer mn-${kind}`, role: 'dialog', 'aria-label': kind === 'main' ? 'Menu principal' : 'Pause' }, [this.col, this.sheetHost]);
    // Pendant la saisie d'une touche, un bouton de souris est une réponse valable (Core/Input n'écoute la souris que sur la vue 3D).
    this.layer.addEventListener('mousedown', (e) => {
      const cap = this._settings.capture;
      if (!cap.active) { this._swallowClick = false; return; }
      e.preventDefault(); e.stopPropagation();
      this.game.input.captureNext(null);
      this._swallowClick = true; // le clic qui suit ce bouton enfoncé ne doit rien activer
      if (cap.finish) cap.finish('Mouse' + e.button);
    }, true);
    this.layer.addEventListener('click', (e) => { if (this._swallowClick && e.detail > 0) { e.preventDefault(); e.stopPropagation(); } this._swallowClick = false; }, true);
    this.layer.addEventListener('contextmenu', (e) => e.preventDefault());
    document.getElementById('ui').append(this.layer);
    this._openedAt = performance.now();
    this._renderCol();
    const first = this.col.querySelector('.mn-list button');
    if (first) first.focus({ preventScroll: true });
  }

  _closeLayer() {
    if (!this.layer) return;
    this._closeSheet();
    this.layer.remove();
    this.layer = null; this.kind = null; this.col = null; this.sheetHost = null; this._confirmQuit = false; this._direct = false;
  }

  _closeSheet() {
    if (this._dispose) { this._dispose(); this._dispose = null; }
    this._cancelInline = null;
    if (this.sheetHost) clear(this.sheetHost);
    if (this.layer) this.layer.classList.remove('has-sheet');
    this.screen = null;
  }

  open(screen) {
    if (!this.layer || typeof this[`_screen_${screen}`] !== 'function') return false;
    if (this.kind === 'main' ? screen === 'save' : screen === 'new' || screen === 'credits') return false;
    this._closeSheet();
    this._confirmQuit = false; this._quitFailed = false;
    this.screen = screen;
    this._renderCol();
    const def = this[`_screen_${screen}`]();
    const sheet = el('section', { class: 'window panel mn-sheet', 'data-screen': screen }, [
      el('header', { class: 'window-head' }, [
        el('h2', { text: def.title }),
        el('button', { type: 'button', class: 'btn mn-back', onclick: () => { this._cancelInline = null; this.back(); } }, ['Retour ', kbd('Échap')]),
      ]),
      def.bar || null,
      el('div', { class: 'window-body' }, [def.body]),
      def.foot ? el('footer', { class: 'window-foot' }, def.foot) : null,
    ]);
    this.sheetHost.append(sheet);
    this.layer.classList.add('has-sheet');
    const first = sheet.querySelector('.mn-tab.on, .window-body button:not([disabled]), .window-body select, .window-body input') || sheet.querySelector('.mn-back');
    if (first) first.focus({ preventScroll: true });
    return true;
  }

  // Échap : annule une confirmation, ferme l'écran ouvert, sinon quitte la pause.
  back() {
    if (!this.layer) return false;
    if (this._cancelInline) { const cancel = this._cancelInline; this._cancelInline = null; cancel(); return true; }
    if (this.screen && this._direct && this.kind === 'pause') { this._direct = false; this._closeSheet(); return this.resume(false); }
    if (this.screen) { const prev = this.screen; this._closeSheet(); this._renderCol(prev); return true; }
    if (this.kind === 'pause') return this.resume(false);
    return false;
  }

  _focusables() {
    return [...this.layer.querySelectorAll('button, select, input')].filter((n) => !n.disabled && n.offsetParent !== null);
  }

  _moveFocus(dir) {
    const list = this._focusables();
    if (!list.length) return;
    let i = list.indexOf(document.activeElement);
    if (i < 0) { const start = this.screen ? list.findIndex((n) => this.sheetHost.contains(n)) : 0; i = dir > 0 ? Math.max(0, start) : list.length - 1; }
    else i = (i + dir + list.length) % list.length;
    list[i].focus();
  }

  _onKey(e) {
    if (!this.layer || this._settings.capture.active) return;
    const tag = e.target && e.target.tagName;
    const field = tag === 'INPUT' || tag === 'SELECT' || tag === 'TEXTAREA';
    if (e.code === 'Escape') {
      e.preventDefault(); e.stopPropagation();
      if (!e.repeat && performance.now() - this._openedAt > 250) this.back();
    } else if (e.code === 'Tab') {
      e.preventDefault(); e.stopPropagation();
      this._moveFocus(e.shiftKey ? -1 : 1);
    } else if (!field && (e.code === 'ArrowDown' || e.code === 'ArrowUp')) {
      e.preventDefault(); e.stopPropagation();
      this._moveFocus(e.code === 'ArrowDown' ? 1 : -1);
    } else if (!field && (e.code === 'Space' || e.code === 'Enter')) {
      e.stopPropagation(); // activation native du bouton (Core/Input annulerait Espace)
    }
  }

  // ───────────────────────────── Colonne de gauche ─────────────────────────────

  _renderCol(focusId) {
    if (!this.col) return;
    const game = this.game, col = clear(this.col), main = this.kind === 'main';
    if (main) {
      col.append(el('div', { class: 'mn-kicker', text: 'Black Pine Valley' }), el('h1', { class: 'mn-title', text: 'WILD HORIZONS' }), el('div', { class: 'mn-sub', text: 'Hunting Experience' }));
    } else {
      let where = '';
      try { const p = game.player.pos; where = [game.world.regionAt(p.x, p.z).name, `${game.env.dateLabel}, ${game.env.clock}`].filter(Boolean).join(' — '); } catch { where = ''; }
      col.append(el('div', { class: 'mn-kicker', text: where || 'Black Pine Valley' }), el('h1', { class: 'mn-title', text: 'Pause' }), el('div', { class: 'mn-sub', text: 'Wild Horizons' }));
    }
    const list = el('nav', { class: 'mn-list' });
    for (const e of (main ? this._mainEntries() : this._pauseEntries())) {
      if (e.node) { list.append(e.node); continue; }
      list.append(el('button', { type: 'button', class: 'btn' + (e.primary ? ' primary' : '') + (this.screen === e.id ? ' on' : ''), 'data-id': e.id, onclick: e.run },
        [el('span', { text: e.label }), e.detail ? el('small', { text: e.detail }) : null]));
    }
    const note = el('div', { class: 'mn-note' }, [kbd('Tab'), ' naviguer · ', kbd('Entrée'), ' valider · ', kbd('Échap'), main ? ' retour' : ' reprendre']);
    if (game.save && !game.save.available) note.append(el('div', { class: 'warn', text: 'Le stockage du navigateur est indisponible : les sauvegardes ne seront pas conservées après la fermeture de l’onglet.' }));
    col.append(list, note);
    if (focusId) { const b = list.querySelector(`[data-id="${focusId}"]`); if (b) b.focus({ preventScroll: true }); }
  }

  _mainEntries() {
    const save = this.game.save, out = [];
    const hasAuto = !!(save && save.has('auto'));
    if (hasAuto) out.push({ id: 'continue', label: 'Continuer', primary: true, detail: describeMeta(save.info('auto'), true), run: () => { if (!this.loadSlot('auto')) this.open('load'); } });
    out.push(
      { id: 'new', label: 'Nouvelle partie', primary: !hasAuto, run: () => this.open('new') },
      { id: 'load', label: 'Charger une partie', run: () => this.open('load') },
      { id: 'settings', label: 'Paramètres', run: () => this.open('settings') },
      { id: 'help', label: 'Aide et commandes', run: () => this.open('help') },
      { id: 'credits', label: 'Crédits', run: () => this.open('credits') },
    );
    return out;
  }

  _pauseEntries() {
    const out = [
      { id: 'resume', label: 'Reprendre', primary: true, run: () => this.resume(true) },
      { id: 'save', label: 'Sauvegarder', run: () => this.open('save') },
      { id: 'load', label: 'Charger', run: () => this.open('load') },
      { id: 'settings', label: 'Paramètres', run: () => this.open('settings') },
      { id: 'help', label: 'Aide et commandes', run: () => this.open('help') },
    ];
    if (!this._confirmQuit) {
      out.push({ id: 'quit', label: 'Retour au menu principal', run: () => {
        this._closeSheet();
        this._confirmQuit = true; this._quitFailed = false;
        this._cancelInline = () => { this._confirmQuit = false; this._renderCol('quit'); };
        this._renderCol('quit-no');
      } });
    } else {
      const failed = this._quitFailed;
      out.push({ node: el('div', { class: 'mn-confirm' }, [
        el('p', { text: failed ? 'La sauvegarde automatique a échoué. Quitter quand même ? La progression non enregistrée sera perdue.'
          : 'La partie sera enregistrée dans la sauvegarde automatique, puis le jeu reviendra au menu principal.' }),
        el('div', { class: 'mn-confirm-actions' }, [
          el('button', { type: 'button', class: 'btn primary', 'data-id': 'quit-yes', text: failed ? 'Quitter sans enregistrer' : 'Enregistrer et quitter', onclick: () => this.quitToMain(failed) }),
          el('button', { type: 'button', class: 'btn', 'data-id': 'quit-no', text: 'Annuler', onclick: () => this.back() }),
        ]),
      ]) });
    }
    return out;
  }

  // ───────────────────────────── Écrans ─────────────────────────────

  _newDefaults() {
    const g = this.game.config.gameplay, save = this.game.save;
    const free = MANUAL_SLOTS.find((s) => !(save && save.has(s))) || 'slot1';
    this._new = { mode: 'story', vehicle: 'pickup', vehicleColor: null, season: 2, weather: 'auto', time: 6.25, difficulty: g.difficulty || 'normal', survival: g.survival !== false,
      spawn: { mode: 'natural', density: 1, seed: randomSeed() }, slot: free };
    return this._new;
  }

  _screen_new() {
    const save = this.game.save, o = this._new || this._newDefaults();
    const modeHint = el('small'), slotHint = el('small'), spawnHint = el('small');
    // Deux façons de jouer : l'histoire (on progresse) ou le monde libre (tout est ouvert, on choisit son véhicule).
    const modeCards = Object.entries(GAME_MODES).map(([id, m]) => el('button', { type: 'button', class: 'mn-mode mn-mode-big', 'data-mode': id, onclick: () => { if (o.mode !== id) { o.mode = id; o.survival = id === 'story'; surv.set(o.survival); } paintMode(); } },
      [el('b', { text: m.label }), el('small', { text: m.text }), el('ul', {}, m.points.map((t) => el('li', { text: t })))]));
    const surv = toggle(o.survival, (v) => { o.survival = v; });
    const carCards = Object.values(VEHICLES).map((d) => el('button', { type: 'button', class: 'mn-mode mn-car', 'data-vehicle': d.id, onclick: () => { o.vehicle = d.id; o.vehicleColor = null; paintMode(); } },
      [el('img', { src: `assets/ui/vehicles/${d.id}.webp`, alt: '', loading: 'lazy' }), el('b', { text: d.label }), el('small', { text: d.desc }),
        el('small', { class: 'mn-car-specs', text: `${d.seats} places · ${d.cargoKg} kg de charge · réservoir ${d.fuelMax} L` })]));
    const swatches = PAINTS.map((c) => el('button', { type: 'button', class: 'mn-swatch', title: c.label, 'aria-label': c.label, 'data-paint': c.id, style: `background:${c.hex}`, onclick: () => { o.vehicleColor = c.hex; paintMode(); } }));
    const carBox = el('div', { class: 'mn-carbox' }, [el('div', { class: 'mn-modes mn-cars' }, carCards), row('Teinte de carrosserie', el('div', { class: 'mn-swatches' }, swatches), modeHint)]);
    const storyNote = el('p', { class: 'mn-text mn-mode-note', text: `Vous commencez avec le pick-up du chalet, la carabine et ${START_MONEY.toLocaleString('fr-FR')} crédits. Le fusil, les bracelets et les autres véhicules se gagnent avec le rang.` });
    const paintMode = () => {
      const free = o.mode === 'free', hex = o.vehicleColor || VEHICLES[o.vehicle].paint;
      for (const c of modeCards) c.classList.toggle('on', c.dataset.mode === o.mode);
      for (const c of carCards) c.classList.toggle('on', c.dataset.vehicle === o.vehicle);
      for (const c of swatches) c.classList.toggle('on', (PAINTS.find((q) => q.id === c.dataset.paint) || {}).hex === hex);
      carBox.classList.toggle('hidden', !free); storyNote.classList.toggle('hidden', free);
      modeHint.textContent = (PAINTS.find((q) => q.hex === hex) || { label: 'Teinte d’origine' }).label;
    };
    const paintSlot = () => {
      const meta = save ? save.info(o.slot) : null, used = !!(save && save.has(o.slot));
      slotHint.className = used ? 'warn' : '';
      slotHint.textContent = used ? `Occupé${meta ? ` (${describeMeta(meta, true)})` : ''} : cette partie sera remplacée à votre première sauvegarde.`
        : 'Emplacement libre. Il sert à la sauvegarde rapide et il est proposé dans le menu Pause.';
    };
    const paintSpawn = () => { spawnHint.textContent = (SPAWN_MODES.find((m) => m.value === o.spawn.mode) || SPAWN_MODES[0]).text; };
    const density = stepper(SPAWN_DENSITIES.map((d) => `× ${String(d).replace('.', ',')}`), o.spawn.density, (v) => { o.spawn.density = v; }, SPAWN_DENSITIES);
    const seed = el('input', { type: 'text', class: 'mn-input mn-seed', inputmode: 'numeric', maxlength: '6', 'aria-label': 'Graine du monde' });
    seed.value = String(o.spawn.seed);
    seed.addEventListener('input', () => { seed.value = seed.value.replace(/\D/g, '').slice(0, 6); o.spawn.seed = parseInt(seed.value || '0', 10); });
    const reseed = el('button', { type: 'button', class: 'btn mn-small', 'data-act': 'reseed', text: 'Nouvelle graine', onclick: () => { o.spawn.seed = randomSeed(); seed.value = String(o.spawn.seed); } });
    paintMode(); paintSlot(); paintSpawn();
    const body = el('div', { class: 'mn-form' }, [
      section('Mode de jeu'),
      el('div', { class: 'mn-modes mn-modes-2' }, modeCards), storyNote, carBox,
      section('Partie'),
      row('Difficulté', seg(DIFFICULTIES, o.difficulty, (v) => { o.difficulty = v; })),
      row('Besoins de survie', surv, 'Faim, soif, fatigue et froid.'),
      row('Emplacement de sauvegarde', seg(MANUAL_SLOTS.map((value, i) => ({ value, label: String(i + 1) })), o.slot, (v) => { o.slot = v; paintSlot(); }), slotHint),
      section('Monde'),
      row('Saison', seg(SEASONS.map((label, value) => ({ value, label })), o.season, (v) => { o.season = v; })),
      row('Météo de départ', select([{ value: 'auto', label: 'Aléatoire réaliste' }, ...Object.entries(WEATHER_TYPES).map(([value, w]) => ({ value, label: w.label }))],
        o.weather, (v) => { o.weather = v; }, 'Météo de départ'), 'Le temps évolue ensuite de lui-même.'),
      row('Heure de départ', slider({ min: 0, max: 23.75, step: 0.25, value: o.time, format: fmtClock, label: 'Heure de départ', onInput: (v) => { o.time = v; } })),
      section('Faune'),
      row('Apparition des animaux', select(SPAWN_MODES, o.spawn.mode, (v) => {
        o.spawn.mode = v; o.spawn.density = (SPAWN_MODES.find((m) => m.value === v) || SPAWN_MODES[0]).density;
        density.set(o.spawn.density); paintSpawn();
      }, 'Apparition des animaux'), spawnHint),
      row('Densité de population', density),
      row('Graine du monde', [seed, reseed], 'Une même graine redonne les mêmes conditions initiales.'),
    ]);
    return { title: 'Nouvelle partie', body, foot: [el('button', { type: 'button', class: 'btn primary', 'data-act': 'start', text: 'Commencer', onclick: () => this.startNewGame(this.newGameOptions()) })] };
  }

  _screen_load() { return { title: this.kind === 'main' ? 'Charger une partie' : 'Charger', body: this._slots('load') }; }
  _screen_save() { this._saveMsg = null; return { title: 'Sauvegarder', body: this._slots('save') }; }

  // Liste des emplacements ; les actions destructrices (supprimer, remplacer, charger en cours de partie) se confirment dans la ligne.
  _slots(mode) {
    const save = this.game.save, pause = this.kind === 'pause';
    const list = el('div', { class: 'mn-slots' }), msg = el('div', { class: 'mn-msg', role: 'status' });
    let pending = null, note = null;
    const btn = (label, run, act, cls = '') => el('button', { type: 'button', class: `btn ${cls}`, 'data-act': act, text: label, onclick: run });
    const done = () => { pending = null; this._cancelInline = null; };
    const ask = (slot, what) => { pending = { slot, what }; this._cancelInline = () => { pending = null; render(`${what}:${slot}`); }; render('no'); };
    const doLoad = (slot) => { done(); if (!this.loadSlot(slot)) { note = { text: `${SLOT_NAMES[slot]} : sauvegarde illisible.`, kind: 'warn' }; render(); } };
    const doSave = (slot) => {
      done(); this._saveMsg = null;
      const ok = save.save(slot);
      const r = this._saveMsg || { ok, persistent: save.available };
      if (ok) this.slot = slot;
      note = !r.ok ? { text: 'La sauvegarde a échoué (stockage plein ou indisponible).', kind: 'warn' }
        : r.persistent === false ? { text: `Partie enregistrée — ${SLOT_NAMES[slot]}, pour cette session seulement : le stockage du navigateur est indisponible.`, kind: 'warn' }
          : { text: `Partie enregistrée — ${SLOT_NAMES[slot]}.`, kind: 'good' };
      render(`save:${slot}`);
    };
    const doDelete = (slot) => {
      done(); save.remove(slot); this._saved.delete(slot);
      note = { text: `${SLOT_NAMES[slot]} : sauvegarde supprimée.`, kind: '' };
      render(); this._renderCol();
    };
    const render = (focus) => {
      clear(list);
      const slots = (save ? save.list() : []).filter((s) => mode === 'load' || s.slot !== 'auto');
      for (const { slot, meta } of slots) {
        const present = save.has(slot), asking = pending && pending.slot === slot ? pending.what : null;
        let actions = [];
        if (asking) {
          const run = asking === 'delete' ? doDelete : asking === 'load' ? doLoad : doSave;
          actions = [
            el('span', { class: 'mn-slot-ask', text: asking === 'delete' ? 'Supprimer définitivement cette sauvegarde ?' : asking === 'load' ? 'La progression non enregistrée sera perdue.' : 'Remplacer cette sauvegarde ?' }),
            btn(asking === 'delete' ? 'Supprimer' : asking === 'load' ? 'Charger' : 'Remplacer', () => run(slot), 'yes', asking === 'delete' ? 'danger' : 'primary'),
            btn('Annuler', () => this.back(), 'no'),
          ];
        } else if (mode === 'save') {
          actions = [btn(present ? 'Remplacer' : 'Enregistrer ici', () => (present && !this._saved.has(slot) ? ask(slot, 'save') : doSave(slot)), `save:${slot}`, 'primary')];
        } else if (present) {
          actions = [btn('Charger', () => (pause ? ask(slot, 'load') : doLoad(slot)), `load:${slot}`, 'primary'), btn('Supprimer', () => ask(slot, 'delete'), `delete:${slot}`, 'danger')];
        }
        const current = pause && slot === this.slot;
        list.append(el('div', { class: 'mn-slot' + (present ? '' : ' empty') + (asking ? ' asking' : ''), 'data-slot': slot }, [
          el('div', { class: 'mn-slot-info' }, [
            el('div', { class: 'mn-slot-name' }, [SLOT_NAMES[slot] || slot, current ? el('small', { text: 'partie en cours' }) : null]),
            el('div', { class: 'mn-slot-meta', text: present ? (meta ? describeMeta(meta) : 'Sauvegarde illisible') : 'Vide' }),
          ]),
          el('div', { class: 'mn-slot-actions' }, actions),
        ]));
      }
      if (!slots.length) list.append(el('p', { class: 'mn-text', text: 'Le système de sauvegarde est indisponible.' }));
      msg.className = 'mn-msg' + (note && note.kind ? ` ${note.kind}` : ''); msg.textContent = note ? note.text : '';
      if (focus) { const b = list.querySelector(`[data-act="${focus}"]`); if (b) b.focus({ preventScroll: true }); }
    };
    render();
    return el('div', {}, [list, msg]);
  }

  _screen_settings() {
    const s = buildSettings(this.game, this._settings);
    this._dispose = s.dispose;
    return { title: 'Paramètres', bar: s.tabs, body: s.body };
  }

  _screen_help() { return { title: 'Aide et commandes', body: buildHelp(this.game) }; }
  _screen_credits() { return { title: 'Crédits', body: buildCredits() }; }
}

export async function register(game) {
  game.addSystem('menus', new Menus(), 158);
}
