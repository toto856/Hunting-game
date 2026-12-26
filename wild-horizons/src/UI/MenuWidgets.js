// Contrôles de formulaire des menus : chacun renvoie { node, value, set(v) } ; set() met à jour l'affichage sans rappeler onChange.
import { el } from './Dom.js';

export const section = (title) => el('h3', { class: 'section', text: title });

// Ligne « libellé — contrôle ». hint : texte ou nœud affiché sous le libellé.
export function row(label, control, hint) {
  const hintNode = hint ? (hint.nodeType ? hint : el('small', { text: hint })) : null;
  return el('div', { class: 'mn-row' }, [
    el('div', { class: 'mn-row-label' }, [el('span', { text: label }), hintNode]),
    el('div', { class: 'mn-row-ctl' }, [].concat(control).map((c) => (c && c.node) || c)),
  ]);
}

// Choix exclusif en boutons accolés. options : [{ value, label, title }]
export function seg(options, value, onChange, opts = {}) {
  const node = el('div', { class: 'mn-seg' + (opts.wrap ? ' wrap' : ''), role: 'radiogroup' });
  const api = {
    node, value,
    set(v) {
      api.value = v;
      buttons.forEach((b, i) => { const on = options[i].value === v; b.classList.toggle('on', on); b.setAttribute('aria-checked', on ? 'true' : 'false'); });
    },
  };
  const buttons = options.map((o) => el('button', {
    type: 'button', class: 'mn-seg-btn', role: 'radio', text: o.label, title: o.title, 'data-value': String(o.value),
    onclick: () => { if (api.value === o.value) return; api.set(o.value); onChange(o.value); },
  }));
  node.append(...buttons);
  api.set(value);
  return api;
}

export function toggle(value, onChange, labels = ['Désactivé', 'Activé']) {
  const text = el('span', { class: 'mn-toggle-text' });
  const api = {
    value: !!value,
    set(v) { api.value = !!v; node.classList.toggle('on', api.value); node.setAttribute('aria-checked', api.value ? 'true' : 'false'); text.textContent = labels[api.value ? 1 : 0]; },
  };
  const node = el('button', { type: 'button', class: 'mn-toggle', role: 'switch', onclick: () => { api.set(!api.value); onChange(api.value); } },
    [el('span', { class: 'mn-toggle-track' }, [el('span', { class: 'mn-toggle-knob' })]), text]);
  api.node = node;
  api.set(value);
  return api;
}

// Curseur. onInput : à chaque mouvement ; onChange : à la validation (relâchement).
export function slider({ min, max, step, value, format = String, onInput, onChange, label }) {
  const out = el('output', { class: 'mn-slider-val' });
  const input = el('input', { type: 'range', class: 'mn-slider', min: String(min), max: String(max), step: String(step), 'aria-label': label });
  const paint = () => {
    const v = parseFloat(input.value);
    input.style.setProperty('--p', `${((v - min) / (max - min)) * 100}%`);
    out.textContent = format(v);
  };
  const api = { node: el('div', { class: 'mn-slider-box' }, [input, out]), input, value, set(v) { api.value = v; input.value = String(v); paint(); } };
  input.addEventListener('input', () => { api.value = parseFloat(input.value); paint(); if (onInput) onInput(api.value); });
  input.addEventListener('change', () => { api.value = parseFloat(input.value); if (onChange) onChange(api.value); });
  api.set(value);
  return api;
}

// Sélecteur à crans : « ‹ Élevé › » avec un repère par niveau. levels : libellés ; values : valeurs associées (indices par défaut).
export function stepper(levels, value, onChange, values = null) {
  const label = el('span', { class: 'mn-step-label' });
  const pips = levels.map(() => el('i'));
  const index = (v) => { const i = values ? values.indexOf(v) : v | 0; return Math.max(0, Math.min(levels.length - 1, i < 0 ? 0 : i)); };
  const move = (d) => {
    const i = Math.max(0, Math.min(levels.length - 1, index(api.value) + d));
    const v = values ? values[i] : i;
    if (v === api.value) return;
    api.set(v); onChange(v);
  };
  const prev = el('button', { type: 'button', class: 'mn-step-btn', 'aria-label': 'Niveau précédent', text: '‹', onclick: () => move(-1) });
  const next = el('button', { type: 'button', class: 'mn-step-btn', 'aria-label': 'Niveau suivant', text: '›', onclick: () => move(1) });
  const api = {
    node: el('div', { class: 'mn-step' }, [prev, el('div', { class: 'mn-step-mid' }, [label, el('span', { class: 'mn-step-pips' }, pips)]), next]),
    value,
    set(v) {
      api.value = v;
      const i = index(v);
      label.textContent = levels[i];
      pips.forEach((p, k) => p.classList.toggle('on', k <= i));
      prev.disabled = i === 0; next.disabled = i === levels.length - 1;
    },
  };
  api.set(value);
  return api;
}

// Liste déroulante native. options : [{ value, label }]
export function select(options, value, onChange, label) {
  const node = el('select', { class: 'mn-select', 'aria-label': label }, options.map((o) => el('option', { value: String(o.value), text: o.label })));
  const api = {
    node, value,
    set(v) { api.value = v; const i = options.findIndex((o) => o.value === v); node.selectedIndex = i < 0 ? 0 : i; },
  };
  node.addEventListener('change', () => { const o = options[node.selectedIndex]; if (!o) return; api.value = o.value; onChange(o.value); });
  api.set(value);
  return api;
}

export const fmtClock = (h) => { const m = Math.round(h * 60); return `${String(Math.floor(m / 60) % 24).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`; };
export const fmtPlaytime = (s) => { const m = Math.round((s || 0) / 60); return m < 60 ? `${m} min de jeu` : `${Math.floor(m / 60)} h ${String(m % 60).padStart(2, '0')} de jeu`; };
