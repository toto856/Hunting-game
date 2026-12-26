// Véhicules : toutes les valeurs de conduite sont ici (aucune constante de réglage dans le code du système).
// Les trois modèles sortent du même générateur (tools/blender/build_vehicle.py) : dessins originaux, sans marque.
// points : repères en mètres dans le repère du véhicule (z vers l'avant) — hayon, chargement, capot, moteur, phares, sorties.
// rank / price : conditions d'achat en mode Histoire ; en Monde libre tout est disponible.
const DIALS = { speed: [0, 160, -125, 125], rpm: [0, 6000, -125, 125], fuel: [0, 1, -55, 55], temp: [0, 1, -55, 55] };
const SIDE_DOORS = { door_fl: { axis: 'y', open: -62 }, door_fr: { axis: 'y', open: 62 }, hood: { axis: 'x', open: -50 } };

export const VEHICLES = {
  pickup: {
    id: 'pickup', label: 'Pick-up Timberline', short: 'pick-up', model: 'models/vehicles/pickup',
    desc: 'Le pick-up du chalet : benne ouverte, 450 kg de charge, couple à bas régime. Le compagnon de travail.',
    mass: 1900, wheelbase: 3.30, track: 1.66, wheelRadius: 0.39, length: 5.45, width: 1.98, height: 1.84,
    engine: { idle: 750, redline: 4800, torque: 335, peak: 2600, band: 4300 },
    gears: [3.6, 2.1, 1.4, 1.0, 0.78], reverse: 3.4, final: 3.7, efficiency: 0.85,
    drag: 0.92, brake: 0.95, steerMax: 0.6, steerSpeedRef: 13, steerRate: 2.6,
    fuelMax: 76, fuelStart: 19, fuelIdle: 1.4, fuelLoad: 30, fuelScale: 3,   // l/h au ralenti, l/h à pleine charge, accélération du temps de consommation
    suspension: { up: 0.11, down: 0.13, stiffness: 190, damping: 17 },
    plate: 'BPV 483', seats: 2, cargoSlots: 24, cargoKg: 450, awd: true, price: 0, rank: 1, paint: '#27402f',
    cargo: { open: 'tailgate', label: 'Benne', where: 'dans la benne', openLabel: 'le hayon' },
    doors: { ...SIDE_DOORS, tailgate: { axis: 'x', open: -88 } }, dials: DIALS, wiperSweep: 105,
    points: { rear: -2.78, cargo: -1.75, front: 2.6, engine: 1.75, lamp: [0.92, 2.5], tail: -2.9, dome: [1.5, -0.05], roof: [0.95, 1.2], exits: [[1.75, 0.15], [-1.75, 0.15], [1.9, -1.6], [-1.9, -1.6], [0, -3.8], [0, 3.8]] },
  },
  warden: {
    id: 'warden', label: '4×4 Warden', short: '4×4', model: 'models/vehicles/warden',
    desc: 'Grand tout-terrain cinq places : gros moteur, long rayon d’action, coffre fermé à l’abri de la pluie.',
    mass: 2150, wheelbase: 2.80, track: 1.64, wheelRadius: 0.40, length: 4.85, width: 1.96, height: 1.95,
    engine: { idle: 700, redline: 5200, torque: 430, peak: 2400, band: 4600 },
    gears: [3.5, 2.1, 1.42, 1.0, 0.76], reverse: 3.4, final: 3.6, efficiency: 0.86,
    drag: 0.98, brake: 1.0, steerMax: 0.62, steerSpeedRef: 14, steerRate: 2.7,
    fuelMax: 88, fuelStart: 30, fuelIdle: 1.6, fuelLoad: 36, fuelScale: 3,
    suspension: { up: 0.12, down: 0.14, stiffness: 180, damping: 18 },
    plate: 'BPV 716', seats: 5, cargoSlots: 20, cargoKg: 380, awd: true, price: 14500, rank: 3, paint: '#3a4a55',
    cargo: { open: 'tailgate', label: 'Coffre', where: 'dans le coffre', openLabel: 'le coffre' },
    doors: { ...SIDE_DOORS, tailgate: { axis: 'x', open: 72 } }, dials: DIALS, wiperSweep: 105,
    points: { rear: -2.5, cargo: -2.1, front: 2.32, engine: 1.5, lamp: [0.95, 2.25], tail: -2.6, dome: [1.55, -0.4], roof: [0.95, 2.3], exits: [[1.75, -0.05], [-1.75, -0.05], [1.9, -1.4], [-1.9, -1.4], [0, -3.5], [0, 3.5]] },
  },
  marten: {
    id: 'marten', label: 'Tout-terrain Marten', short: 'tout-terrain', model: 'models/vehicles/marten',
    desc: 'Court, léger, agile : il passe entre les arbres là où les gros s’arrêtent. Petit réservoir, petit coffre.',
    mass: 1250, wheelbase: 2.30, track: 1.47, wheelRadius: 0.36, length: 4.13, width: 1.72, height: 1.82,
    engine: { idle: 800, redline: 5600, torque: 215, peak: 3000, band: 5000 },
    gears: [3.8, 2.2, 1.45, 1.0, 0.8], reverse: 3.6, final: 4.1, efficiency: 0.86,
    drag: 0.8, brake: 1.0, steerMax: 0.68, steerSpeedRef: 12, steerRate: 3.0,
    fuelMax: 48, fuelStart: 18, fuelIdle: 1.0, fuelLoad: 20, fuelScale: 3,
    suspension: { up: 0.12, down: 0.14, stiffness: 200, damping: 17 },
    plate: 'BPV 259', seats: 4, cargoSlots: 12, cargoKg: 220, awd: true, price: 6800, rank: 2, paint: '#b9a472',
    cargo: { open: 'tailgate', label: 'Coffre', where: 'dans le coffre', openLabel: 'le coffre' },
    doors: { ...SIDE_DOORS, tailgate: { axis: 'x', open: 72 } }, dials: DIALS, wiperSweep: 105,
    points: { rear: -2.3, cargo: -1.7, front: 1.92, engine: 1.25, lamp: [0.88, 1.85], tail: -2.3, dome: [1.45, -0.5], roof: [0.82, 1.9], exits: [[1.6, -0.15], [-1.6, -0.15], [1.7, -1.2], [-1.7, -1.2], [0, -3.2], [0, 3.1]] },
  },
};

// Teintes de carrosserie proposées (Monde libre, atelier).
export const PAINTS = [
  { id: 'forest', label: 'Vert forêt', hex: '#27402f' }, { id: 'slate', label: 'Gris ardoise', hex: '#3a4a55' }, { id: 'sand', label: 'Sable', hex: '#b9a472' },
  { id: 'brick', label: 'Rouge brique', hex: '#7c2218' }, { id: 'ivory', label: 'Ivoire', hex: '#d8d4c8' }, { id: 'night', label: 'Noir', hex: '#141516' },
  { id: 'lake', label: 'Bleu lac', hex: '#1f3d5e' }, { id: 'rust', label: 'Orange brûlé', hex: '#b4571c' },
];

// Adhérence, résistance au roulement et salissure par nature de sol.
export const SURFACES = {
  asphalt: { grip: 1.0, roll: 0.014, dirt: 0.0, wet: 0.22, label: 'asphalte' },
  gravel: { grip: 0.74, roll: 0.03, dirt: 0.25, wet: 0.12, label: 'gravier' },
  dirt: { grip: 0.68, roll: 0.036, dirt: 0.5, wet: 0.32, label: 'terre' },
  grass: { grip: 0.6, roll: 0.06, dirt: 0.2, wet: 0.3, label: 'herbe' },
  forest: { grip: 0.56, roll: 0.075, dirt: 0.35, wet: 0.28, label: 'sous-bois' },
  mud: { grip: 0.4, roll: 0.14, dirt: 1.0, wet: 0.2, label: 'boue' },
  snow: { grip: 0.34, roll: 0.085, dirt: 0.05, wet: 0, label: 'neige' },
  rock: { grip: 0.7, roll: 0.05, dirt: 0.1, wet: 0.25, label: 'roche' },
  wood: { grip: 0.8, roll: 0.02, dirt: 0, wet: 0.3, label: 'bois' },
  concrete: { grip: 0.95, roll: 0.015, dirt: 0, wet: 0.2, label: 'béton' },
  tile: { grip: 0.8, roll: 0.015, dirt: 0, wet: 0.3, label: 'carrelage' },
  water: { grip: 0.45, roll: 0.22, dirt: -1.5, wet: 0, label: 'gué' },
};
