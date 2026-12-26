// Black Pine Valley — plan de la première zone jouable (2 km × 2 km).
// Repère : x vers l'est, z vers le sud, y vers le haut. Le nord est donc -z.
// Toutes les distances sont en mètres.

export const WORLD = {
  name: 'Black Pine Valley',
  size: 2048,
  half: 1024,
  cell: 2,          // résolution de la carte d'altitude
  res: 1025,
  waterLevel: 0,
  seed: 483926,
  playRadius: 1000, // au-delà : limite de la zone
};

// Sommets (dans la zone et à l'horizon) : x, z, hauteur, rayon.
export const PEAKS = [
  { name: 'Silver Peak', x: 520, z: -760, h: 470, r: 780 },
  { name: 'Mont Corbeau', x: -640, z: -860, h: 250, r: 560 },
  { x: 980, z: -300, h: 215, r: 500 },
  { x: -1010, z: -180, h: 135, r: 480 },
  // Chaîne lointaine (hors zone jouable), visible à plusieurs kilomètres.
  { x: -2600, z: -1900, h: 760, r: 1500 }, { x: 900, z: -2700, h: 960, r: 1600 }, { x: 2900, z: -900, h: 700, r: 1400 },
  { x: 2700, z: 1600, h: 520, r: 1400 }, { x: -500, z: 3000, h: 470, r: 1500 }, { x: -2900, z: 1000, h: 560, r: 1400 },
  { x: -1500, z: -3200, h: 880, r: 1500 }, { x: 2300, z: -2600, h: 820, r: 1300 },
];

// Lac Bluewater : union d'ellipses (la baie C fait face à la maison).
export const LAKE = {
  name: 'Bluewater Lake',
  level: 0,
  blobs: [
    { x: 420, z: 250, rx: 260, rz: 200 },
    { x: 640, z: 120, rx: 150, rz: 130 },
    { x: 95, z: 330, rx: 95, rz: 75 },
  ],
};

export const MARSH = { name: 'Dark Marsh', x: 770, z: 320, rx: 135, rz: 135 };

// Cours d'eau, de la source vers le lac.
export const RIVER = {
  name: 'Pine Creek',
  halfWidth: 4.6,
  points: [[130, -1024], [95, -880], [40, -760], [-60, -640], [-150, -540], [-200, -455], [-190, -360], [-130, -260], [-50, -170], [40, -90], [110, -10], [160, 60], [205, 115]],
};

// Routes et chemins. type : asphalt | dirt | gravel | trail
export const ROADS = [
  { id: 'route9', name: 'Route 9', type: 'asphalt', width: 7, shoulder: 7, speedLimit: 80,
    points: [[-1024, 520], [-800, 505], [-620, 480], [-455, 462], [-300, 500], [-120, 580], [80, 640], [300, 650], [520, 600], [760, 560], [1024, 590]] },
  { id: 'forest', name: 'Route forestière', type: 'asphalt', width: 5.6, shoulder: 6, speedLimit: 50,
    points: [[-620, 480], [-640, 380], [-600, 240], [-560, 80], [-500, -80], [-420, -230], [-320, -360], [-200, -455], [-120, -438], [-40, -400], [40, -362], [92, -338]] },
  { id: 'lakeroad', name: 'Chemin du Lac', type: 'dirt', width: 4.4, shoulder: 4, speedLimit: 30,
    points: [[-455, 462], [-420, 410], [-350, 330], [-270, 268], [-200, 250], [-215, 140], [-240, 20], [-258, -88]] },
  { id: 'driveway', name: 'Allée de la maison', type: 'gravel', width: 3.6, shoulder: 3, speedLimit: 15,
    points: [[-200, 250], [-150, 262], [-112, 276], [-84, 283], [-70, 284]] },
  { id: 'trail', name: 'Sentier de la rivière', type: 'trail', width: 1.5, shoulder: 2, speedLimit: 0,
    points: [[-258, -88], [-240, -170], [-200, -250], [-172, -302]] },
  { id: 'summit', name: 'Sentier de Silver Peak', type: 'trail', width: 1.4, shoulder: 2, speedLimit: 0,
    points: [[108, -348], [150, -400], [132, -470], [168, -540], [176, -612]] },
  { id: 'laketrail', name: 'Sentier du ponton', type: 'trail', width: 1.4, shoulder: 2, speedLimit: 0,
    points: [[-36, 300], [-22, 302], [-10, 303]] },
];

// Plates-formes aplanies pour les constructions : centre, dimensions, rotation (radians, autour de y).
export const PADS = [
  { id: 'house', x: -52, z: 296, w: 40, d: 32, rot: 0, margin: 9, minHeight: 3.0 },
  { id: 'station', x: -560, z: 438, w: 86, d: 48, rot: -0.109, margin: 10 },
  { id: 'tower', x: -262, z: -112, w: 10, d: 10, rot: 0.4, margin: 6 },
  { id: 'trailhead', x: 106, z: -332, w: 30, d: 22, rot: 0.42, margin: 8 },
];

// Clairières : pas d'arbres, herbe haute.
export const CLEARINGS = [
  { id: 'house', x: -52, z: 296, r: 46 },
  { id: 'tower', x: -262, z: -112, r: 44 },
  { id: 'deer', name: 'Clairière du Cerf', x: 100, z: 222, r: 36 },
  { id: 'west', name: 'Pré de Greenwood', x: -760, z: 60, r: 92 },
  { id: 'trailhead', x: 104, z: -332, r: 54 },
  { id: 'station', x: -560, z: 438, r: 62 },
];

// Lieux nommés (interface, carte, missions, points d'apparition).
export const PLACES = {
  house: { name: 'Chalet du lac', x: -52, z: 296 },
  station: { name: 'Pine Creek Junction', x: -560, z: 438 },
  tower: { name: "Tour d'observation de Greenwood", x: -262, z: -112 },
  bridge: { name: 'Pont de Pine Creek', x: -200, z: -455 },
  trailhead: { name: 'Départ du sentier de Silver Peak', x: 106, z: -332 },
  belvedere: { name: 'Belvédère de Silver Peak', x: 176, z: -612 },
  deerMeadow: { name: 'Clairière du Cerf', x: 100, z: 222 },
  marsh: { name: 'Dark Marsh', x: 770, z: 320 },
  rivermouth: { name: 'Embouchure de Pine Creek', x: 190, z: 95 },
  viewpoint: { name: 'Belvédère de la rivière', x: -172, z: -302 },
  meadow: { name: 'Pré de Greenwood', x: -760, z: 60 },
};

export const REGIONS = [
  { id: 'greenwood', name: 'Greenwood Forest', x: -480, z: -60 },
  { id: 'silver', name: 'Silver Peaks', x: 480, z: -700 },
  { id: 'bluewater', name: 'Bluewater Lake', x: 420, z: 250 },
  { id: 'meadows', name: 'Golden Meadows', x: 60, z: 820 },
  { id: 'marsh', name: 'Dark Marsh', x: 770, z: 320 },
];

export function regionAt(x, z) {
  if (z < -380 && x > -200) return REGIONS[1];
  const m = MARSH; if (((x - m.x) / m.rx) ** 2 + ((z - m.z) / m.rz) ** 2 < 1.2) return REGIONS[4];
  if (x > -20 && z > 60 && z < 500 && x < 720) return REGIONS[2];
  if (z > 600) return REGIONS[3];
  return REGIONS[0];
}
