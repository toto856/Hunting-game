// Réglages du jeu : qualité graphique (préréglages + valeurs indépendantes),
// options de jeu, interface, audio. Conservés dans le navigateur, séparément des sauvegardes.

const KEY = 'wildhorizons.settings.v1';

// Chaque préréglage fixe toutes les valeurs ; « personnalisé » garde celles du joueur.
export const QUALITY_PRESETS = {
  tres_faible: { label: 'Très faible', resolution: 0.6, textures: 0, shadows: 0, water: 0, vegetation: 0, reflections: 0, clouds: 0, fog: 0, particles: 0, animals: 0, viewDistance: 0, postfx: 0 },
  faible: { label: 'Faible', resolution: 0.75, textures: 1, shadows: 1, water: 1, vegetation: 1, reflections: 0, clouds: 1, fog: 1, particles: 1, animals: 1, viewDistance: 1, postfx: 0 },
  moyen: { label: 'Moyen', resolution: 0.9, textures: 2, shadows: 2, water: 2, vegetation: 2, reflections: 1, clouds: 2, fog: 2, particles: 2, animals: 2, viewDistance: 2, postfx: 1 },
  eleve: { label: 'Élevé', resolution: 1, textures: 3, shadows: 3, water: 3, vegetation: 3, reflections: 2, clouds: 3, fog: 3, particles: 3, animals: 3, viewDistance: 3, postfx: 2 },
  tres_eleve: { label: 'Très élevé', resolution: 1, textures: 3, shadows: 4, water: 4, vegetation: 4, reflections: 3, clouds: 3, fog: 3, particles: 3, animals: 3, viewDistance: 4, postfx: 3 },
  ultra: { label: 'Ultra', resolution: 1.25, textures: 4, shadows: 4, water: 4, vegetation: 5, reflections: 3, clouds: 4, fog: 4, particles: 4, animals: 4, viewDistance: 5, postfx: 3 },
  cinematique: { label: 'Cinématique', resolution: 1.5, textures: 4, shadows: 5, water: 4, vegetation: 6, reflections: 4, clouds: 4, fog: 4, particles: 4, animals: 4, viewDistance: 6, postfx: 4 },
  // Tout au maximum, plus ce que les autres préréglages n'ont pas : ombres de contact en pleine résolution, netteté, anticrénelage ×8, pelage volumétrique long.
  ultra_realiste: { label: 'Ultra réaliste', resolution: 1.5, textures: 4, shadows: 5, water: 4, vegetation: 6, reflections: 4, clouds: 4, fog: 4, particles: 4, animals: 5, viewDistance: 6, postfx: 5 },
};

// Modes graphiques proposés en tête des réglages : quatre choix simples, chacun renvoie à un préréglage.
export const GRAPHICS_MODES = [
  { preset: 'faible', label: 'Performance', text: 'Pour les ordinateurs modestes : fluidité avant tout.' },
  { preset: 'eleve', label: 'Équilibré', text: 'Le réglage conseillé : ombres de contact, pelage, reflets.' },
  { preset: 'ultra', label: 'Haute qualité', text: 'Végétation dense, longue distance d’affichage, résolution accrue.' },
  { preset: 'ultra_realiste', label: 'Ultra réaliste', text: 'Tout au maximum : rendu le plus fin, pelage long, ombres de contact pleine résolution. Carte graphique puissante requise.' },
];

export const QUALITY_FIELDS = [
  { key: 'resolution', label: 'Échelle de résolution', min: 0.5, max: 2, step: 0.05, format: (v) => Math.round(v * 100) + ' %' },
  { key: 'textures', label: 'Textures', levels: ['Très faible', 'Faible', 'Moyen', 'Élevé', 'Ultra'] },
  { key: 'shadows', label: 'Ombres', levels: ['Désactivées', 'Faible', 'Moyen', 'Élevé', 'Très élevé', 'Cinématique'] },
  { key: 'water', label: 'Eau', levels: ['Simple', 'Faible', 'Moyen', 'Élevé', 'Ultra'] },
  { key: 'vegetation', label: 'Végétation', levels: ['Très faible', 'Faible', 'Moyen', 'Élevé', 'Très élevé', 'Ultra', 'Cinématique'] },
  { key: 'reflections', label: 'Reflets', levels: ['Ciel seul', 'Faible', 'Moyen', 'Élevé', 'Ultra'] },
  { key: 'clouds', label: 'Nuages', levels: ['Simples', 'Faible', 'Moyen', 'Élevé', 'Ultra'] },
  { key: 'fog', label: 'Brouillard et rayons', levels: ['Simple', 'Faible', 'Moyen', 'Élevé', 'Ultra'] },
  { key: 'particles', label: 'Particules', levels: ['Minimales', 'Faible', 'Moyen', 'Élevé', 'Ultra'] },
  { key: 'animals', label: 'Animaux et pelage', levels: ['Très faible', 'Faible', 'Moyen', 'Élevé', 'Ultra', 'Ultra réaliste'] },
  { key: 'viewDistance', label: "Distance d'affichage", levels: ['Très courte', 'Courte', 'Moyenne', 'Longue', 'Très longue', 'Ultra', 'Cinématique'] },
  { key: 'postfx', label: 'Post-traitement', levels: ['Désactivé', 'Faible', 'Moyen', 'Élevé', 'Cinématique', 'Ultra réaliste'] },
];

const DEFAULTS = {
  quality: { preset: 'eleve', ...QUALITY_PRESETS.eleve },
  dynamicResolution: true,
  targetFps: 60,
  fov: 68,
  gameplay: {
    difficulty: 'normal', // debutant | normal | simulation
    survival: true, hunger: true, fatigue: true, fuel: true, wear: true,
    timeScale: 30, // 1 s réelle = 30 s de jeu (journée de 48 min)
    unlimitedMoney: false,
    startCamera: 'first',
  },
  hud: { enabled: true, compass: true, clock: true, temperature: true, wind: true, stamina: true, objective: true, dog: true, minimap: false, markers: true, subtitles: true, hints: true },
  audio: { master: 0.8, ambience: 0.9, effects: 0.9, music: 0.5, ui: 0.6 },
  controls: { sensitivity: 1, invertY: false, layout: 'auto', custom: {}, toggleCrouch: true, headBob: true },
};

function merge(base, extra) {
  const out = Array.isArray(base) ? [...base] : { ...base };
  if (!extra) return out;
  for (const k of Object.keys(extra)) {
    if (extra[k] && typeof extra[k] === 'object' && !Array.isArray(extra[k]) && base[k] && typeof base[k] === 'object') out[k] = merge(base[k], extra[k]);
    else out[k] = extra[k];
  }
  return out;
}

export class Config {
  constructor(events) {
    this.events = events;
    let stored = null;
    try { stored = JSON.parse(localStorage.getItem(KEY) || 'null'); } catch { stored = null; }
    this.data = merge(DEFAULTS, stored);
    this.firstRun = !stored;
  }

  get quality() { return this.data.quality; }
  get gameplay() { return this.data.gameplay; }
  get hud() { return this.data.hud; }
  get audio() { return this.data.audio; }
  get controls() { return this.data.controls; }

  save() { try { localStorage.setItem(KEY, JSON.stringify(this.data)); } catch { /* stockage indisponible */ } }

  setPreset(name) {
    const p = QUALITY_PRESETS[name];
    if (!p) return;
    const { label, ...values } = p;
    this.data.quality = { preset: name, ...values };
    this.save();
    this.events.emit('config:quality', this.data.quality);
  }

  setQuality(key, value) {
    this.data.quality[key] = value;
    this.data.quality.preset = 'personnalise';
    this.save();
    this.events.emit('config:quality', this.data.quality);
  }

  // Modifie une valeur par chemin : set('hud.compass', false)
  set(pathStr, value) {
    const parts = pathStr.split('.');
    let o = this.data;
    for (let i = 0; i < parts.length - 1; i++) o = o[parts[i]];
    o[parts[parts.length - 1]] = value;
    this.save();
    this.events.emit('config:change', { path: pathStr, value });
    this.events.emit('config:' + parts[0], this.data[parts[0]]);
  }

  get(pathStr) { return pathStr.split('.').reduce((o, k) => (o == null ? o : o[k]), this.data); }

  reset() { this.data = merge(DEFAULTS, null); this.save(); this.events.emit('config:quality', this.data.quality); this.events.emit('config:change', {}); }
}

// Valeurs concrètes dérivées des niveaux de qualité, lues par les systèmes de rendu.
export function qualityValues(q) {
  const pick = (arr, i) => arr[Math.max(0, Math.min(arr.length - 1, i | 0))];
  return {
    pixelRatio: q.resolution,
    anisotropy: pick([1, 2, 4, 8, 16], q.textures),
    terrainDetail: pick([0, 0, 1, 1, 1], q.textures), // double échantillonnage anti-répétition
    shadowSize: pick([0, 1024, 2048, 2048, 4096, 4096], q.shadows),
    shadowCascades: pick([0, 1, 2, 2, 2, 2], q.shadows),
    shadowNear: pick([0, 40, 45, 55, 60, 70], q.shadows),
    shadowFar: pick([0, 0, 260, 340, 420, 520], q.shadows),
    waterReflection: pick([0, 0, 512, 768, 1024, 1536], Math.min(q.water, q.reflections + 1)),
    waterDetail: q.water,
    treeLod0: pick([12, 16, 20, 26, 32, 40, 52], q.vegetation),
    treeLod1: pick([40, 55, 70, 90, 110, 140, 180], q.vegetation),
    treeLod2: pick([100, 130, 170, 210, 260, 320, 400], q.vegetation),
    treeDensity: pick([0.45, 0.6, 0.78, 0.9, 1, 1, 1], q.vegetation),
    grassCount: pick([0, 22000, 48000, 84000, 120000, 165000, 240000], q.vegetation),
    grassRadius: pick([0, 26, 36, 46, 56, 66, 80], q.vegetation),
    coverRadius: pick([20, 30, 42, 55, 68, 80, 95], q.vegetation),
    cloudSteps: q.clouds,
    godRays: q.fog >= 2 && q.postfx >= 1,
    fogQuality: q.fog,
    particles: pick([0.25, 0.45, 0.7, 1, 1.4], q.particles),
    animalsNear: pick([12, 20, 32, 48, 70, 70], q.animals),
    viewDistance: pick([900, 1400, 2200, 3200, 4500, 6000, 8000], q.viewDistance),
    impostorDistance: pick([500, 700, 950, 1300, 1700, 2200, 2800], q.viewDistance),
    msaa: pick([0, 0, 2, 4, 4, 8], q.postfx),
    ao: pick([0, 0, 1, 2, 3, 4], q.postfx),              // ombres de contact : 0 sans, 1-2 demi-résolution, 3-4 pleine résolution
    sharpen: pick([0, 0, 0.12, 0.2, 0.28, 0.4], q.postfx),
    furShells: pick([0, 0, 8, 12, 16, 24], q.animals),   // couches de pelage sur les animaux proches
    furRange: pick([0, 0, 14, 22, 32, 48], q.animals),
    bloom: q.postfx >= 2,
    grain: q.postfx >= 3,
  };
}
