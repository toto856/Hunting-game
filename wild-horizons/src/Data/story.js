// Modes de jeu et progression.
// Histoire : missions en chapitres, rang de chasseur, matériel et véhicules qui se débloquent.
// Monde libre : tout est ouvert dès le départ, véhicule au choix, aucune mission imposée.

export const GAME_MODES = {
  story: { label: 'Histoire', tag: 'Progression',
    text: 'Vous arrivez à Black Pine Valley avec le pick-up du chalet et 15 000 crédits. À vous de gagner votre place.',
    points: ['Neuf missions en trois chapitres', 'Cinq rangs de chasseur à gravir', 'Fusil, bracelets et véhicules à débloquer'] },
  free: { label: 'Monde libre', tag: 'Tout est ouvert',
    text: 'Toute la vallée, tout de suite, sans mission imposée.',
    points: ['Véhicule et teinte au choix, les autres garés à la station', 'Carabine, fusil, munitions et bracelets dans le sac', 'Crédits illimités, pleins faits'] },
};

// Rangs : seuil d'expérience, titre, ce que le rang apporte (texte) et ses effets (grant : objets déposés à l'armurerie, bag : capacité du sac, discount : remise boutique).
export const RANKS = [
  { xp: 0, title: 'Nouveau venu', gives: ['Appareil photo, jumelles, carabine .308', 'Bracelet chevreuil en vente à la station'] },
  { xp: 200, title: 'Auxiliaire du parc', gives: ['Fusil superposé calibre 12 déposé à l’armurerie du chalet', 'Carnet petit gibier en vente à la station', 'Tout-terrain Marten en vente à la station'],
    grant: { storage_armoury: { shotgun: 1, ammo_12: 25 } } },
  { xp: 520, title: 'Chasseur de la vallée', gives: ['Bracelet sanglier en vente à la station', 'Sac de chasse : 38 kg au lieu de 32', '4×4 Warden en vente à la station'], bag: 38 },
  { xp: 950, title: 'Garde-chasse', gives: ['Bracelet cerf en vente à la station', 'Remise de 10 % à la boutique'], bag: 38, discount: 0.1 },
  { xp: 1500, title: 'Maître de Black Pine', gives: ['Remise de 20 % à la boutique et à l’atelier', 'Sac de 42 kg'], bag: 42, discount: 0.2 },
];

// Expérience hors missions (les missions portent leur propre valeur « xp »).
export const XP = {
  photo: (score) => Math.round(Math.max(0, score - 20) * 0.5),   // un cliché noté 80 rapporte 30
  newSpecies: 25,          // première image nette d'une espèce
  harvest: 45, clean: 25,  // prélèvement légal ; supplément pour un tir net
  dogPoint: 12, fine: -40,
};

export const CHAPTERS = [
  { title: 'Chapitre 1 — L’arrivée', text: 'Prendre ses marques : le chalet, la route du lac, le recensement.', missions: ['first_light', 'supplies', 'census'] },
  { title: 'Chapitre 2 — L’équipe', text: 'Faire travailler la chienne, premiers prélèvements encadrés.', missions: ['companion', 'regulation', 'small_game'] },
  { title: 'Chapitre 3 — La vallée', text: 'Le parc vous confie ses dossiers difficiles, jusqu’au grand cerf.', missions: ['dusk_fox', 'boar_damage', 'great_stag'] },
];

// Dotation du Monde libre.
export const FREE_ITEMS = {
  phone: 1, camera: 1, binoculars: 1, flashlight: 1, map_valley: 1, guide_wildlife: 1,
  rifle: 1, ammo_308: 40, shotgun: 1, ammo_12: 50,
  permit_roe: 3, permit_deer: 3, permit_boar: 3, permit_small: 8,
  deer_call: 1, scent_cover: 2, dog_treat: 8, water_bottle: 2, sandwich: 2, energy_bar: 3,
};
export const FREE_STORAGE = {
  storage_armoury: { ammo_308: 60, ammo_12: 75 },
  storage_wardrobe: { jacket_camo: 1, boots_rubber: 1 },
  storage_cabinet: { scent_cover: 2, thermos: 1, fuel_can: 1 },
  storage_freezer: {},
  fridge_main: { apple: 4, stew_can: 3, water_bottle: 4 },
};
