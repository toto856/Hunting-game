// Faune de Black Pine Valley : une entrée par espèce. Tout ce qui règle le comportement est ici, pas dans le code.
//   perKm2 : individus par km² en mode « Naturel » ; herd : taille d'un groupe ; home : rayon du domaine vital (m)
//   speed : allures (m/s) ; senses : portées de base (m) pour la vue, l'ouïe, l'odorat ; fleeDist : distance de fuite (m)
//   body : dos (hauteur), longueur, rayon du tronc ; vitals / head : [x, y, z, rayon] dans le repère du modèle (mètres, +Z vers l'avant)
//   activity : niveau d'activité sur 24 h (0 repos … 1 pleine activité), une valeur toutes les 3 heures à partir de minuit

const LOCO = { idle: 'idle', walk: 'walk', trot: 'trot', run: 'run', eat: 'eat', drink: 'drink', alert: 'alert', lie: 'lie', lieDown: 'lie_down', getUp: 'get_up', death: 'death', swim: 'swim' };

export const SPECIES = {
  deer: {
    fur: { length: 0.024, density: 260, tail: 0.9 },   // pelage en couches : longueur (m), mèches par mètre, facteur sur la queue
    label: 'Cerf élaphe', category: 'Grand gibier', model: 'models/animals/deer',
    variants: [
      { id: 'stag', label: 'Cerf', sex: 'm', share: 0.35, scale: [0.97, 1.08], weight: [150, 230], hide: [] },
      { id: 'hind', label: 'Biche', sex: 'f', share: 0.65, scale: [0.84, 0.92], weight: [85, 130], hide: ['antlers'] },
    ],
    perKm2: 5, herd: [3, 6], home: 260, habitat: { forest: 1, grass: 0.75, marsh: 0.3 }, edge: 0.6,
    speed: { walk: 1.05, trot: 2.9, run: 11.5 }, turn: 2.4, senses: { sight: 150, hearing: 120, smell: 180 }, fleeDist: 190,
    body: { back: 1.21, length: 1.7, radius: 0.3 }, vitals: [0, 0.9, 0.36, 0.15], head: [0, 1.47, 0.93, 0.13],
    activity: [0.5, 0.35, 0.95, 0.6, 0.25, 0.4, 1.0, 0.75], swims: true, clips: LOCO, call: 'deer', value: 480, photoScore: 120,
  },
  roe_deer: {
    fur: { length: 0.02, density: 300, tail: 0.8 },   // pelage en couches : longueur (m), mèches par mètre, facteur sur la queue
    label: 'Chevreuil', category: 'Grand gibier', model: 'models/animals/deer', derived: 'deer', tint: [1.1, 0.93, 0.8],
    variants: [
      { id: 'buck', label: 'Brocard', sex: 'm', share: 0.45, scale: [0.57, 0.61], weight: [20, 30], hide: [] },
      { id: 'doe', label: 'Chevrette', sex: 'f', share: 0.55, scale: [0.53, 0.57], weight: [17, 26], hide: ['antlers'] },
    ],
    perKm2: 4, herd: [1, 3], home: 180, habitat: { forest: 0.8, grass: 1, marsh: 0.4 }, edge: 1,
    speed: { walk: 0.8, trot: 2.4, run: 10 }, turn: 3, senses: { sight: 130, hearing: 130, smell: 160 }, fleeDist: 150,
    body: { back: 0.7, length: 0.98, radius: 0.175 }, vitals: [0, 0.52, 0.21, 0.09], head: [0, 0.85, 0.54, 0.08],
    activity: [0.45, 0.3, 1.0, 0.55, 0.3, 0.45, 1.0, 0.7], swims: true, clips: LOCO, call: 'roe', value: 260, photoScore: 90,
  },
  boar: {
    fur: { length: 0.034, density: 210, tail: 0.5 },   // pelage en couches : longueur (m), mèches par mètre, facteur sur la queue
    label: 'Sanglier', category: 'Grand gibier', model: 'models/animals/boar',
    variants: [{ id: 'boar', label: 'Sanglier', sex: 'm', share: 0.4, scale: [0.98, 1.1], weight: [80, 130], hide: [] }, { id: 'sow', label: 'Laie', sex: 'f', share: 0.6, scale: [0.86, 0.95], weight: [60, 90], hide: [] }],
    perKm2: 3.5, herd: [2, 6], home: 300, habitat: { forest: 1, grass: 0.5, marsh: 0.9 }, edge: 0.4,
    speed: { walk: 1.1, trot: 2.7, run: 10.5 }, turn: 2.2, senses: { sight: 70, hearing: 140, smell: 260 }, fleeDist: 110,
    body: { back: 0.86, length: 1.6, radius: 0.22 }, vitals: [0, 0.55, 0.18, 0.13], head: [0, 0.47, 0.72, 0.1],
    activity: [0.9, 0.85, 0.7, 0.25, 0.15, 0.3, 0.85, 1.0], swims: true, clips: { ...LOCO, drink: 'eat', swim: 'trot' }, call: 'boar', value: 320, photoScore: 130,
  },
  fox: {
    fur: { length: 0.03, density: 300, tail: 2.2 },   // pelage en couches : longueur (m), mèches par mètre, facteur sur la queue
    label: 'Renard roux', category: 'Prédateur', model: 'models/animals/fox',
    variants: [{ id: 'dog', label: 'Renard', sex: 'm', share: 0.5, scale: [0.97, 1.06], weight: [6, 9], hide: [] }, { id: 'vixen', label: 'Renarde', sex: 'f', share: 0.5, scale: [0.9, 0.98], weight: [4.5, 7], hide: [] }],
    perKm2: 1.2, herd: [1, 1], home: 320, habitat: { forest: 0.8, grass: 0.9, marsh: 0.5 }, edge: 1,
    speed: { walk: 0.76, trot: 2.2, run: 8.5 }, turn: 3.6, senses: { sight: 110, hearing: 150, smell: 200 }, fleeDist: 130,
    body: { back: 0.4, length: 0.72, radius: 0.11 }, vitals: [0, 0.3, 0.14, 0.065], head: [0, 0.42, 0.42, 0.07],
    activity: [0.9, 0.8, 0.85, 0.35, 0.2, 0.3, 0.9, 1.0], swims: false, clips: { ...LOCO, drink: 'eat', swim: 'trot', special: 'pounce' }, call: 'fox', value: 150, photoScore: 160,
  },
  rabbit: {
    fur: { length: 0.018, density: 380, tail: 1.6 },   // pelage en couches : longueur (m), mèches par mètre, facteur sur la queue
    label: 'Lapin de garenne', category: 'Petit gibier', model: 'models/animals/rabbit',
    variants: [{ id: 'buck', label: 'Lapin', sex: 'm', share: 0.5, scale: [0.95, 1.08], weight: [1.3, 2], hide: [] }, { id: 'doe', label: 'Lapine', sex: 'f', share: 0.5, scale: [0.92, 1.05], weight: [1.3, 2.1], hide: [] }],
    perKm2: 9, herd: [2, 5], home: 45, habitat: { forest: 0.35, grass: 1, marsh: 0.2 }, edge: 1,
    speed: { walk: 0.5, trot: 1.6, run: 9 }, turn: 6, senses: { sight: 70, hearing: 90, smell: 60 }, fleeDist: 55,
    body: { back: 0.18, length: 0.4, radius: 0.085 }, vitals: [0, 0.11, 0.07, 0.05], head: [0, 0.17, 0.19, 0.045],
    activity: [0.6, 0.5, 1.0, 0.5, 0.25, 0.4, 1.0, 0.8], swims: false,
    clips: { ...LOCO, walk: 'hop', trot: 'hop', drink: 'eat', lie: 'idle', lieDown: null, getUp: null, swim: 'hop' }, call: null, value: 35, photoScore: 50,
  },
  // Canard colvert : vit sur le lac, barbote, s'envole quand on l'approche et se repose plus loin sur l'eau.
  duck: {
    label: 'Canard colvert', category: 'Gibier d’eau', model: 'models/animals/duck', bird: true,
    variants: [{ id: 'drake', label: 'Colvert', sex: 'm', share: 0.5, scale: [0.98, 1.06], weight: [1.0, 1.4], hide: [] }, { id: 'hen', label: 'Cane', sex: 'f', share: 0.5, scale: [0.94, 1.02], weight: [0.9, 1.2], hide: [], material: 'hen' }],
    perKm2: 3.5, herd: [2, 6], home: 60, habitat: { forest: 0, grass: 0, marsh: 1 }, edge: 0,
    speed: { walk: 0.35, trot: 0.7, run: 15 }, turn: 2.2, senses: { sight: 95, hearing: 110, smell: 0 }, fleeDist: 60,
    body: { back: 0.10, length: 0.5, radius: 0.085 }, vitals: [0, 0.045, 0.03, 0.06], head: [0, 0.22, 0.22, 0.035],
    activity: [0.3, 0.3, 1.0, 0.7, 0.5, 0.6, 1.0, 0.5], swims: true,
    clips: { idle: 'idle', walk: 'swim', trot: 'swim', run: 'fly', eat: 'eat', drink: 'eat', alert: 'alert', lie: 'idle', lieDown: null, getUp: null, death: 'death', swim: 'swim' },
    call: 'duck', value: 25, photoScore: 80,
  },
  // Écureuil roux : espèce protégée (aucun prélèvement autorisé), sujet de photographie.
  squirrel: {
    fur: { length: 0.011, density: 520, tail: 3.2 },   // pelage en couches : longueur (m), mèches par mètre, facteur sur la queue
    label: 'Écureuil roux', category: 'Espèce protégée', model: 'models/animals/squirrel', protected: true,
    variants: [{ id: 'male', label: 'Écureuil', sex: 'm', share: 0.5, scale: [0.95, 1.08], weight: [0.28, 0.36], hide: [] }, { id: 'female', label: 'Écureuil', sex: 'f', share: 0.5, scale: [0.93, 1.05], weight: [0.27, 0.35], hide: [] }],
    perKm2: 7, herd: [1, 2], home: 35, habitat: { forest: 1, grass: 0.08, marsh: 0.05 }, edge: 0.3,
    speed: { walk: 0.35, trot: 1.5, run: 5.5 }, turn: 7, senses: { sight: 55, hearing: 70, smell: 40 }, fleeDist: 28,
    body: { back: 0.085, length: 0.21, radius: 0.04 }, vitals: [0, 0.055, 0.03, 0.03], head: [0, 0.07, 0.085, 0.025],
    activity: [0.05, 0.05, 0.9, 1.0, 0.7, 0.8, 0.6, 0.1], swims: false,
    clips: { ...LOCO, trot: 'run', drink: 'eat', lie: 'idle', lieDown: null, getUp: null, swim: 'run' }, call: null, value: 0, photoScore: 70,
  },
};

// Modes de génération de la faune (section 60 du cahier des charges). density : multiplicateur général ; wary : vigilance ;
// herd : taille des groupes ; habitat : poids du milieu dans le placement (0 = au hasard) ; protect : aucun tir ne blesse.
export const SPAWN_MODES = {
  natural:    { label: 'Naturel', density: 1, wary: 1, herd: 1, habitat: 1 },
  persistent: { label: 'Persistant', density: 1, wary: 1, herd: 1, habitat: 1, persistent: true },
  random:     { label: 'Aléatoire (graine)', density: 1, wary: 1, herd: 1, habitat: 0 },
  realistic:  { label: 'Réaliste à faible densité', density: 1, defaultDensity: 0.5, wary: 1.35, herd: 0.8, habitat: 1 },
  abundant:   { label: 'Abondant', density: 1, defaultDensity: 2, wary: 0.9, herd: 1.2, habitat: 1 },
  extreme:    { label: 'Extrême', density: 1, defaultDensity: 5, wary: 1, herd: 1, habitat: 1 },
  custom:     { label: 'Personnalisé', density: 1, wary: 1, herd: 1, habitat: 1, perSpecies: true },
  battue:     { label: 'Spécial battue', density: 1.3, wary: 1.1, herd: 1.6, habitat: 1, forestOnly: true },
  photo:      { label: 'Photographie', density: 1.3, wary: 0.6, herd: 1, habitat: 1, protect: true },
  sandbox:    { label: 'Bac à sable', density: 1, wary: 0.8, herd: 1, habitat: 1, sandbox: true },
};
