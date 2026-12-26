// Véhicules : toutes les valeurs de conduite sont ici (aucune constante de réglage dans le code du système).
export const VEHICLES = {
  pickup: {
    id: 'pickup', label: 'Pick-up Timberline 75', short: 'pick-up', model: 'models/vehicles/pickup',
    mass: 1900, wheelbase: 3.30, track: 1.66, wheelRadius: 0.39, length: 5.3, width: 1.98, height: 1.8,
    engine: { idle: 750, redline: 4800, torque: 335, peak: 2600, band: 4300 },
    gears: [3.6, 2.1, 1.4, 1.0, 0.78], reverse: 3.4, final: 3.7, efficiency: 0.85,
    drag: 0.92, brake: 0.95, steerMax: 0.6, steerSpeedRef: 13, steerRate: 2.6,
    fuelMax: 76, fuelStart: 19, fuelIdle: 1.4, fuelLoad: 30, fuelScale: 3,   // l/h au ralenti, l/h à pleine charge, accélération du temps de consommation
    suspension: { up: 0.11, down: 0.13, stiffness: 190, damping: 17 },
    plate: 'BPV 483', seats: 2, cargoSlots: 24, cargoKg: 450, awd: true, price: 0,
    doors: { door_fl: { axis: 'y', open: -62 }, door_fr: { axis: 'y', open: 62 }, hood: { axis: 'x', open: -50 }, tailgate: { axis: 'x', open: -88 } },
    dials: { speed: [0, 160, -125, 125], rpm: [0, 6000, -125, 125], fuel: [0, 1, -55, 55], temp: [0, 1, -55, 55] },
    wiperSweep: 105,
  },
};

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
