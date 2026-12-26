// Paramètres (menu principal et menu Pause) : graphismes, commandes, audio, jeu, interface.
// Chaque contrôle écrit dans game.config (qui se sauvegarde seul et prévient les systèmes par événements).
import { el, clear } from './Dom.js';
import { QUALITY_PRESETS, QUALITY_FIELDS, GRAPHICS_MODES } from '../Core/Config.js';
import { row, seg, toggle, slider, stepper, select, section } from './MenuWidgets.js';
import { actionLabel, CONTEXT_LABELS } from './MenuHelp.js';

const TABS = [['graphics', 'Graphismes'], ['controls', 'Commandes'], ['audio', 'Audio'], ['game', 'Jeu'], ['hud', 'Interface']];
const AUDIO = [['master', 'Volume général'], ['ambience', 'Ambiances'], ['effects', 'Effets'], ['music', 'Musique'], ['ui', 'Interface']];
const HUD = {
  enabled: 'Afficher l’interface en jeu', compass: 'Boussole', clock: 'Heure et date', temperature: 'Température', wind: 'Vent', stamina: 'Endurance',
  objective: 'Objectif en cours', dog: 'État du chien', minimap: 'Mini-carte', markers: 'Marqueurs', subtitles: 'Sous-titres', hints: 'Conseils et invites',
};
const TIME_SCALES = [1, 5, 10, 20, 30, 60];
export const DIFFICULTIES = [
  { value: 'debutant', label: 'Débutant' }, { value: 'normal', label: 'Normal' }, { value: 'simulation', label: 'Simulation' },
];

// Préréglage dont toutes les valeurs correspondent aux réglages courants, sinon « personnalise ».
export function matchPreset(q) {
  for (const [name, p] of Object.entries(QUALITY_PRESETS)) if (QUALITY_FIELDS.every((f) => Math.abs(p[f.key] - q[f.key]) < 1e-6)) return name;
  return 'personnalise';
}

const dayLength = (scale) => { const min = Math.round(1440 / scale); return min >= 120 ? `${Math.round(min / 60)} h` : `${min} min`; };

// state : { tab, capture: { active, finish(code), cancel() } } — conservé par le système de menus (Échap et souris pendant une capture).
export function buildSettings(game, state) {
  const cfg = game.config, input = game.input, cap = state.capture;
  let offs = [];
  const body = el('div', { class: 'mn-settings' });
  const tabs = el('div', { class: 'mn-tabs', role: 'tablist' });
  const buttons = {};
  const cleanup = () => { if (cap.active && cap.cancel) cap.cancel(); offs.forEach((off) => off && off()); offs = []; };

  function graphics() {
    const q = () => cfg.quality;
    const preset = seg(Object.entries(QUALITY_PRESETS).map(([value, p]) => ({ value, label: p.label })), matchPreset(q()), (name) => cfg.setPreset(name), { wrap: true });
    const custom = el('span', { class: 'mn-chip', text: 'Personnalisé' });
    // Mode graphique : quatre grandes cartes, le choix le plus simple.
    const cards = GRAPHICS_MODES.map((m) => el('button', { type: 'button', class: 'mn-mode' + (m.preset === 'ultra_realiste' ? ' top' : ''), 'data-preset': m.preset, onclick: () => cfg.setPreset(m.preset) }, [el('b', { text: m.label }), el('small', { text: m.text })]));
    const modeNote = el('p', { class: 'mn-text mn-mode-note' });
    const ctrls = {};
    const rows = QUALITY_FIELDS.map((f) => {
      ctrls[f.key] = f.levels
        ? stepper(f.levels, q()[f.key], (v) => cfg.setQuality(f.key, v))
        : slider({ min: f.min, max: f.max, step: f.step, value: q()[f.key], format: f.format, label: f.label, onChange: (v) => cfg.setQuality(f.key, v) });
      return row(f.label, ctrls[f.key]);
    });
    const sync = () => {
      const m = matchPreset(q());
      preset.set(m); custom.classList.toggle('hidden', m !== 'personnalise');
      for (const c of cards) { const on = c.dataset.preset === m; c.classList.toggle('on', on); c.setAttribute('aria-pressed', on ? 'true' : 'false'); }
      const cur = GRAPHICS_MODES.find((g) => g.preset === m);
      modeNote.textContent = cur ? `Mode actif : ${cur.label}.` : m === 'personnalise' ? 'Mode actif : réglages personnalisés (voir la qualité détaillée ci-dessous).' : `Mode actif : préréglage « ${QUALITY_PRESETS[m].label} ».`;
      for (const f of QUALITY_FIELDS) ctrls[f.key].set(q()[f.key]);
    };
    sync();
    offs.push(game.events.on('config:quality', sync));
    const fov = slider({ min: 60, max: 100, step: 1, value: cfg.data.fov, format: (v) => `${v}°`, label: 'Champ de vision', onInput: (v) => {
      cfg.set('fov', v);
      game.camera.fov = v; game.camera.updateProjectionMatrix();
    } });
    return el('div', {}, [
      el('p', { class: 'mn-text mn-gpu' }, ['Carte graphique détectée : ', el('b', { text: game.gpu || 'inconnue' })]),
      section('Mode graphique'),
      el('div', { class: 'mn-modes' }, cards),
      modeNote,
      section('Tous les préréglages'),
      el('div', { class: 'mn-presets' }, [preset.node, custom]),
      section('Affichage'),
      row('Champ de vision', fov),
      row('Résolution dynamique', toggle(cfg.data.dynamicResolution, (v) => cfg.set('dynamicResolution', v)), 'Ajuste la résolution pour tenir la fréquence visée.'),
      row('Fréquence visée', seg([30, 45, 60, 90, 120, 144].map((v) => ({ value: v, label: `${v}` })), cfg.data.targetFps, (v) => cfg.set('targetFps', v)), 'Images par seconde.'),
      section('Qualité détaillée'),
      ...rows,
    ]);
  }

  function controls() {
    const c = cfg.controls;
    const autoLayout = async () => {
      let detected = (navigator.language || 'fr').toLowerCase().startsWith('fr') ? 'azerty' : 'qwerty';
      try { if (navigator.keyboard && navigator.keyboard.getLayoutMap) detected = (await navigator.keyboard.getLayoutMap()).get('KeyQ') === 'a' ? 'azerty' : 'qwerty'; } catch { /* API indisponible */ }
      if (cfg.controls.layout === 'auto') input.setLayout(detected, false);
    };
    const layoutHint = el('small');
    const paintLayout = () => { layoutHint.textContent = `Disposition utilisée : ${input.layout === 'azerty' ? 'AZERTY' : 'QWERTY'}.`; };
    const layout = seg([{ value: 'auto', label: 'Automatique' }, { value: 'azerty', label: 'AZERTY' }, { value: 'qwerty', label: 'QWERTY' }], c.layout, (v) => {
      cfg.set('controls.layout', v);
      if (v === 'auto') autoLayout(); else input.setLayout(v);
    });
    const list = el('div', { class: 'mn-bind-groups' });
    const status = el('div', { class: 'mn-msg' });

    // Touches partagées par plusieurs actions d'un même contexte (les actions générales comptent partout).
    const conflicts = (ctx, action) => {
      const mine = input.bindings[ctx][action] || [], out = [];
      const scopes = ctx === 'global' ? ['global', 'foot', 'vehicle'] : [ctx, 'global'];
      for (const s of scopes) for (const [a, codes] of Object.entries(input.bindings[s] || {})) {
        if (s === ctx && a === action) continue;
        if (codes.some((code) => mine.includes(code))) out.push(actionLabel(s, a));
      }
      return out;
    };

    function renderBindings(focus) {
      clear(list);
      for (const ctx of ['foot', 'vehicle', 'global']) {
        const grid = el('div', { class: 'mn-binds' });
        for (const action of Object.keys(input.bindings[ctx] || {})) {
          const codes = input.bindings[ctx][action] || [], clash = conflicts(ctx, action);
          const keyBtn = el('button', {
            type: 'button', class: 'mn-bind-key', 'data-bind': `${ctx}.${action}`, text: codes.map((code) => input.codeLabel(code)).join(' / ') || '—',
            title: clash.length ? `Également utilisée par : ${clash.join(', ')}` : 'Modifier cette touche',
            onclick: () => capture(ctx, action, keyBtn),
          });
          grid.append(el('div', { class: 'mn-bind' + (clash.length ? ' conflict' : '') }, [el('span', { text: actionLabel(ctx, action) }), keyBtn]));
        }
        list.append(section(CONTEXT_LABELS[ctx]), grid);
      }
      paintLayout();
      if (focus) { const b = list.querySelector(`[data-bind="${focus}"]`); if (b) b.focus(); }
    }

    function capture(ctx, action, btn) {
      if (cap.active && cap.cancel) cap.cancel();
      btn.classList.add('listening'); btn.textContent = 'Appuyez sur une touche…';
      status.className = 'mn-msg'; status.textContent = `${actionLabel(ctx, action)} : appuyez sur une touche ou un bouton de souris. Échap pour annuler.`;
      cap.active = true;
      cap.finish = (code) => {
        cap.active = false; cap.finish = null; cap.cancel = null;
        if (code && code !== 'Escape') {
          input.rebind(ctx, action, code);
          const clash = conflicts(ctx, action);
          status.className = 'mn-msg' + (clash.length ? ' warn' : ' good');
          status.textContent = `${actionLabel(ctx, action)} : ${input.codeLabel(code)}.` + (clash.length ? ` Touche également utilisée par : ${clash.join(', ')}.` : '');
        } else { status.className = 'mn-msg'; status.textContent = 'Modification annulée.'; }
        renderBindings(`${ctx}.${action}`);
      };
      cap.cancel = () => { input.captureNext(null); if (cap.finish) cap.finish(null); };
      input.captureNext((code) => { if (cap.finish) cap.finish(code); });
    }

    offs.push(game.events.on('input:layout', () => { if (!cap.active) renderBindings(); }));
    const pad = el('p', { class: 'mn-text' });
    const paintPad = () => {
      pad.textContent = (input.padConnected ? 'Manette connectée. ' : 'Aucune manette détectée (appuyez sur un bouton pour la réveiller). ')
        + 'Les manettes Xbox et PlayStation sont reconnues automatiquement, sans réglage : stick gauche pour se déplacer, stick droit pour regarder.';
    };
    paintPad();
    offs.push(game.events.on('input:gamepad', paintPad));
    renderBindings();
    return el('div', {}, [
      section('Clavier et souris'),
      row('Disposition du clavier', layout, layoutHint),
      row('Sensibilité de la souris', slider({ min: 0.2, max: 3, step: 0.05, value: c.sensitivity, format: (v) => `${Math.round(v * 100)} %`, label: 'Sensibilité de la souris', onInput: (v) => cfg.set('controls.sensitivity', v) })),
      row('Inverser l’axe vertical', toggle(c.invertY, (v) => cfg.set('controls.invertY', v))),
      row('S’accroupir', seg([{ value: true, label: 'Bascule' }, { value: false, label: 'Maintien' }], c.toggleCrouch !== false, (v) => cfg.set('controls.toggleCrouch', v))),
      row('Balancement de la tête', toggle(c.headBob !== false, (v) => cfg.set('controls.headBob', v))),
      section('Manette'), pad,
      section('Touches'),
      el('p', { class: 'mn-text', text: 'Cliquez sur une touche pour la remplacer.' }),
      status, list,
      el('div', { class: 'mn-actions' }, [el('button', { type: 'button', class: 'btn', 'data-act': 'reset-bindings', text: 'Rétablir les commandes par défaut', onclick: () => {
        if (cap.active && cap.cancel) cap.cancel();
        input.resetBindings(); renderBindings();
        status.className = 'mn-msg good'; status.textContent = 'Commandes par défaut rétablies.';
      } })]),
    ]);
  }

  function audio() {
    return el('div', {}, [section('Volumes'), ...AUDIO.filter(([k]) => k in cfg.audio).map(([k, label]) => row(label, slider({
      min: 0, max: 100, step: 1, value: Math.round(cfg.audio[k] * 100), format: (v) => `${v} %`, label, onInput: (v) => cfg.set(`audio.${k}`, v / 100),
    })))]);
  }

  function gameplay() {
    const g = cfg.gameplay;
    const flag = (key, label, hint) => row(label, toggle(g[key] !== false, (v) => cfg.set(`gameplay.${key}`, v)), hint);
    const scaleHint = el('small');
    const paintScale = (v) => { scaleHint.textContent = v === 1 ? 'Une journée de jeu dure 24 heures.' : `Une journée de jeu dure ${dayLength(v)}.`; };
    paintScale(g.timeScale);
    const scales = TIME_SCALES.includes(g.timeScale) ? TIME_SCALES : [...TIME_SCALES, g.timeScale].sort((a, b) => a - b);
    return el('div', {}, [
      section('Partie'),
      row('Difficulté', seg(DIFFICULTIES, g.difficulty, (v) => cfg.set('gameplay.difficulty', v))),
      row('Vitesse du temps', stepper(scales.map((v) => (v === 1 ? 'Temps réel' : `× ${v}`)), g.timeScale, (v) => { cfg.set('gameplay.timeScale', v); paintScale(v); }, scales), scaleHint),
      row('Caméra au départ', seg([{ value: 'first', label: 'Première personne' }, { value: 'third', label: 'Troisième personne' }], g.startCamera === 'third' ? 'third' : 'first', (v) => cfg.set('gameplay.startCamera', v))),
      section('Survie et entretien'),
      flag('survival', 'Besoins de survie', 'Active l’ensemble des besoins du personnage.'),
      flag('hunger', 'Faim et soif'),
      flag('fatigue', 'Fatigue et sommeil'),
      flag('fuel', 'Consommation de carburant'),
      flag('wear', 'Usure du matériel et des véhicules'),
    ]);
  }

  function hud() {
    return el('div', {}, [section('Éléments affichés'), ...Object.keys(cfg.hud).map((k) => row(HUD[k] || k, toggle(cfg.hud[k], (v) => {
      cfg.set(`hud.${k}`, v);
      if (k === 'enabled' && game.hud) game.hud.visible = v;
    }, ['Masqué', 'Affiché'])))]);
  }

  const BUILD = { graphics, controls, audio, game: gameplay, hud };
  function show(tab) {
    cleanup();
    state.tab = BUILD[tab] ? tab : 'graphics';
    for (const [id, b] of Object.entries(buttons)) { const on = id === state.tab; b.classList.toggle('on', on); b.setAttribute('aria-selected', on ? 'true' : 'false'); }
    clear(body).append(BUILD[state.tab]());
    if (body.parentNode) body.parentNode.scrollTop = 0;
  }
  for (const [id, label] of TABS) { buttons[id] = el('button', { type: 'button', class: 'mn-tab', role: 'tab', 'data-tab': id, text: label, onclick: () => show(id) }); tabs.append(buttons[id]); }
  show(state.tab || 'graphics');
  return { tabs, body, show, dispose: cleanup };
}
