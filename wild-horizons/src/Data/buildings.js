// Bâtiments du monde : où ils sont posés, ce qu'on peut y faire.
// Les modèles suivent le contrat de nommage de docs/CONVENTIONS_ASSETS.md ; leur fiche JSON complète le GLB.

export const BUILDINGS = [
  {
    id: 'house', name: 'Chalet du lac', model: 'models/buildings/chalet', pad: 'house',
    indoor: (name) => !/__ext$/.test(name),               // matériaux d'intérieur (ni pluie ni neige, ambiance atténuée)
    roofs: [{ min: [-12.6, -8.82], max: [11.35, 0.22], top: 5.9 }, { min: [-4.0, -0.4], max: [-1.0, 1.25], top: 2.9 }],
    lights: { porch: 'night', deck: 'off' },              // état initial des groupes : on | off | night (allumé du crépuscule à l'aube)
    locked: [],
    extras: [{ type: 'armoury', pos: [-2.03, 0.3, -3.99], rotY: 0 }],   // vitrine à fusils de l'entrée, adossée au mur nord (repère du bâtiment)
  },
  {
    id: 'station', name: 'Pine Creek Junction', model: 'models/buildings/station', pad: 'station',
    indoor: (name) => /^(floor_tile|plaster|ceiling|wood_dark|labels)$/.test(name),
    roofs: [{ min: [-6.9, 5.0], max: [6.9, 13.0], top: 5.5 }],
    lights: { canopy: 'night', sign: 'night', yard: 'night', shop: 'on', garage: 'on' },
    open: [6, 22],                                         // heures d'ouverture de la boutique et du garage
  },
];

// Points d'intérêt « ix_<nom> » : type d'usage, invite affichée, effet géré par le bâtiment lui-même.
//   toggle : état allumé/éteint tenu par le bâtiment (eau, feu, écran…) ; opens : portes de meuble à ouvrir ; hold : appui long (s).
export const IX = {
  sink_kitchen: { kind: 'sink', label: ['Ouvrir le robinet', 'Fermer le robinet'], toggle: 'water', marker: 'water_sink_kitchen' },
  sink_bathroom: { kind: 'sink', label: ['Ouvrir le robinet', 'Fermer le robinet'], toggle: 'water', marker: 'water_sink_bathroom' },
  stove_hob: { kind: 'stove', label: ['Allumer la plaque', 'Éteindre la plaque'], toggle: 'heat' },
  coffee_machine: { kind: 'coffee_machine', label: 'Préparer un café', hold: 1.1 },
  fridge_main: { kind: 'fridge', label: 'Ouvrir le réfrigérateur', opens: ['door_fridge'] },
  storage_cabinet: { kind: 'storage', label: "Ouvrir l'armoire à équipement", opens: ['door_cabinet'] },
  storage_wardrobe: { kind: 'wardrobe', label: 'Ouvrir la penderie', opens: ['door_wardrobe_l', 'door_wardrobe_r'] },
  storage_freezer: { kind: 'storage', label: 'Ouvrir le congélateur' },
  armoury_main: { kind: 'armoury', label: "Ouvrir l'armurerie" },
  shower_main: { kind: 'shower', label: 'Prendre une douche', hold: 1.2, marker: 'water_shower' },
  toilet_main: { kind: 'toilet', label: 'Utiliser les toilettes', hold: 0.8 },
  computer_desk: { kind: 'computer', label: "Utiliser l'ordinateur", screen: 'computer' },
  bed_main: { kind: 'bed', label: 'Dormir' },
  fireplace_main: { kind: 'fireplace', label: ['Allumer le poêle', 'Éteindre le poêle'], toggle: 'fire', hold: 0.8, opens: ['door_stove'] },
  tv_main: { kind: 'tv', label: ['Allumer la télévision', 'Éteindre la télévision'], toggle: 'screen', screen: 'tv' },
  dogbed_main: { kind: 'dogbed', label: 'Panier du chien' },
  sofa_main: { kind: 'sofa', label: "S'asseoir un moment", hold: 0.8 },
  workbench_garage: { kind: 'workbench', label: "Utiliser l'établi" },
  mailbox_main: { kind: 'mailbox', label: 'Relever le courrier' },
  woodpile_main: { kind: 'woodpile', label: 'Prendre du bois' },
  radio_kitchen: { kind: 'radio', label: ['Allumer la radio', 'Éteindre la radio'], toggle: 'sound' },
  pump_1: { kind: 'fuel_pump', label: 'Faire le plein (essence)' }, pump_2: { kind: 'fuel_pump', label: 'Faire le plein (essence)' },
  pump_3: { kind: 'fuel_pump', label: 'Faire le plein (essence)' }, pump_4: { kind: 'fuel_pump', label: 'Faire le plein (gazole)' },
  air_main: { kind: 'air_pump', label: 'Gonfler les pneus et rincer le véhicule', hold: 1.2 },
  payphone_main: { kind: 'payphone', label: 'Téléphone public' },
  propane_main: { kind: 'propane', label: 'Échanger une bouteille de gaz' },
  shop_counter: { kind: 'shop_counter', label: 'Passer à la caisse' },
  shop_fridge: { kind: 'shop_shelf', label: 'Boissons et produits frais', shelf: 'food', opens: ['door_fridge_3'] },
  shop_coffee: { kind: 'shop_shelf', label: 'Café à emporter', shelf: 'coffee' },
  shop_gear: { kind: 'shop_shelf', label: 'Équipement de plein air', shelf: 'gear' },
  shop_map: { kind: 'shop_shelf', label: 'Cartes et guides', shelf: 'maps' },
  shop_board: { kind: 'notice_board', label: "Consulter le tableau d'affichage" },
  garage_service: { kind: 'garage_service', label: "Comptoir de l'atelier" },
  garage_lift: { kind: 'garage_lift', label: 'Pont élévateur' },
};

// Invites des portes, d'après leur identifiant (door_<id>).
export const DOOR_LABELS = {
  front: "la porte d'entrée", deck: 'la porte de la terrasse', bedroom: 'la porte de la chambre', bathroom: 'la porte de la salle de bain',
  garage_inner: 'la porte du garage', shower: 'la porte de la douche', garage_door: 'la porte du garage', shop_front: 'la porte de la boutique',
  shop_back: 'la porte de service', garage_bay_1: "le rideau de l'atelier", garage_bay_2: "le rideau de l'atelier", garage_office: 'la porte du bureau',
  window_living: 'la fenêtre', window_bedroom: 'la fenêtre',
};

// Prix des carburants (crédits par litre), affichés sur le totem et les pompes.
export const FUEL_PRICES = { petrol: 1.62, diesel: 1.71, premium: 1.84 };
