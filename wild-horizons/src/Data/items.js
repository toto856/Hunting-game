// Objets : tout ce qui se porte, se range, s'achète ou se consomme. cat = catégorie d'inventaire ; shelf = rayon de la boutique ;
// rank = rang minimal du mode Histoire pour l'acheter (aucune limite en Monde libre).
export const CATEGORIES = { tool: 'Matériel', weapon: 'Armes et munitions', food: 'Vivres', dog: 'Chien', clothes: 'Vêtements', harvest: 'Prélèvements', paper: 'Documents', misc: 'Divers' };

export const ITEMS = {
  camera: { label: 'Appareil photo 70-300 mm', cat: 'tool', kg: 1.4, price: 1450, shelf: 'gear', equip: 'camera', desc: 'Boîtier reflex et téléobjectif. Clic droit pour viser, molette pour zoomer, clic gauche pour déclencher.' },
  binoculars: { label: 'Jumelles 8×42', cat: 'tool', kg: 0.7, price: 320, shelf: 'gear', desc: 'Observation à distance. Touche dédiée, molette pour le grossissement.' },
  flashlight: { label: 'Lampe torche', cat: 'tool', kg: 0.3, price: 45, shelf: 'gear', desc: 'Indispensable avant l’aube. Touche dédiée.' },
  phone: { label: 'Téléphone', cat: 'tool', kg: 0.2, price: 0, desc: 'Messages du garde, missions, météo.' },
  rifle: { label: 'Carabine à verrou .308', cat: 'weapon', kg: 3.9, price: 1890, shelf: 'gear', equip: 'rifle', desc: 'Carabine de chasse à verrou, lunette 3-9×40, chargeur de 4 cartouches. Réglée à 100 m. Grand gibier.' },
  ammo_308: { label: 'Cartouches .308 (à l’unité)', cat: 'weapon', kg: 0.025, price: 3, pack: 20, shelf: 'gear', desc: 'Balle demi-blindée de 11,7 g.' },
  shotgun: { label: 'Fusil superposé calibre 12', cat: 'weapon', kg: 3.2, price: 1240, shelf: 'gear', equip: 'shotgun', rank: 2, desc: 'Fusil de chasse à deux canons superposés. Gerbe de plombs efficace jusqu’à 35 m : petit gibier et gibier d’eau. Inadapté au grand gibier.' },
  ammo_12: { label: 'Cartouches calibre 12 (à l’unité)', cat: 'weapon', kg: 0.045, price: 1, pack: 25, shelf: 'gear', rank: 2, desc: 'Plomb n° 6, charge de 32 g.' },
  permit_roe: { label: 'Bracelet chevreuil', cat: 'paper', kg: 0, price: 120, shelf: 'counter', desc: 'Autorise le prélèvement d’un chevreuil. À apposer sur l’animal.' },
  permit_deer: { label: 'Bracelet cerf', cat: 'paper', kg: 0, price: 340, shelf: 'counter', rank: 4, desc: 'Autorise le prélèvement d’un cerf ou d’une biche.' },
  permit_boar: { label: 'Bracelet sanglier', cat: 'paper', kg: 0, price: 90, shelf: 'counter', rank: 3, desc: 'Autorise le prélèvement d’un sanglier (plan de régulation).' },
  permit_small: { label: 'Carnet petit gibier', cat: 'paper', kg: 0, price: 60, shelf: 'counter', rank: 2, desc: 'Autorise le prélèvement d’un lapin, d’un canard ou d’un renard.' },
  map_valley: { label: 'Carte de Black Pine Valley', cat: 'paper', kg: 0.05, price: 12, shelf: 'maps', desc: 'Carte topographique au 1/25 000. Débloque les repères sur la carte.' },
  guide_wildlife: { label: 'Guide de la faune', cat: 'paper', kg: 0.3, price: 24, shelf: 'maps', desc: 'Habitudes, traces et heures d’activité des espèces de la vallée.' },
  sandwich: { label: 'Sandwich', cat: 'food', kg: 0.25, price: 6, shelf: 'food', eat: { hunger: 0.4 }, desc: 'Pain de campagne, jambon, fromage.' },
  apple: { label: 'Pomme', cat: 'food', kg: 0.18, price: 1, shelf: 'food', eat: { hunger: 0.12, thirst: 0.06 }, desc: 'Récolte locale.' },
  stew_can: { label: 'Ragoût en conserve', cat: 'food', kg: 0.45, price: 5, shelf: 'food', eat: { hunger: 0.55 }, desc: 'Se mange chaud de préférence.' },
  energy_bar: { label: 'Barre de céréales', cat: 'food', kg: 0.06, price: 2, shelf: 'food', eat: { hunger: 0.15, fatigue: 0.04 }, desc: 'Un coup de fouet dans la poche.' },
  water_bottle: { label: 'Bouteille d’eau', cat: 'food', kg: 0.55, price: 2, shelf: 'food', eat: { thirst: 0.5 }, desc: 'Un demi-litre.' },
  coffee_cup: { label: 'Café chaud', cat: 'food', kg: 0.3, price: 3, shelf: 'coffee', eat: { thirst: 0.15, fatigue: 0.22, warmth: 0.2 }, desc: 'Noir, brûlant, salvateur à six heures du matin.' },
  thermos: { label: 'Thermos de café', cat: 'food', kg: 0.9, price: 9, shelf: 'coffee', eat: { thirst: 0.25, fatigue: 0.3, warmth: 0.3 }, uses: 3, desc: 'Trois tasses.' },
  dog_treat: { label: 'Friandise pour chien', cat: 'dog', kg: 0.03, price: 2, pack: 5, shelf: 'food', desc: 'Renforce l’attachement et l’obéissance.' },
  dog_food: { label: 'Croquettes (sac de 3 kg)', cat: 'dog', kg: 3, price: 18, shelf: 'food', desc: 'À verser dans la gamelle, près du panier.' },
  jacket_camo: { label: 'Veste de chasse', cat: 'clothes', kg: 1.1, price: 140, shelf: 'gear', wear: { visibility: 0.82, warmth: 0.25 }, desc: 'Tissu silencieux, motif forêt. Vous êtes vu de moins loin.' },
  boots_rubber: { label: 'Bottes en caoutchouc', cat: 'clothes', kg: 1.6, price: 75, shelf: 'gear', wear: { noise: 0.88 }, desc: 'Pas plus discrets, pieds au sec dans les marais.' },
  scent_cover: { label: 'Neutralisant d’odeur', cat: 'tool', kg: 0.2, price: 16, shelf: 'gear', use: 'scent', desc: 'Réduit votre odeur pendant deux heures.' },
  deer_call: { label: 'Appeau à cervidés', cat: 'tool', kg: 0.05, price: 28, shelf: 'gear', use: 'call', desc: 'Attire parfois un cerf ou un chevreuil curieux à portée de vue.' },
  fuel_can: { label: 'Jerrican (10 L)', cat: 'misc', kg: 8.5, price: 26, shelf: 'counter', use: 'fuel', desc: 'Dix litres d’essence pour finir la route.' },
  firewood: { label: 'Bûches', cat: 'misc', kg: 4, price: 0, desc: 'Pour le poêle du chalet.' },
  venison: { label: 'Venaison et gibier (kg)', cat: 'harvest', kg: 1, price: 0, sell: 11, desc: 'À vendre à la station ou à garder au congélateur.' },
  hide: { label: 'Peau', cat: 'harvest', kg: 2.5, price: 0, sell: 35, desc: 'Tannée par un artisan de la vallée.' },
  antlers: { label: 'Bois (trophée)', cat: 'harvest', kg: 3, price: 0, sell: 160, desc: 'Un beau massacre à accrocher au mur.' },
};

export const START_ITEMS = { phone: 1, camera: 1, binoculars: 1, flashlight: 1, dog_treat: 4, water_bottle: 1, sandwich: 1 };
export const START_STORAGE = {
  storage_armoury: { rifle: 1, ammo_308: 20 },     // le fusil de chasse arrive au rang 2 (Data/story.js)
  storage_wardrobe: { jacket_camo: 1 },
  storage_cabinet: { map_valley: 1, energy_bar: 3, scent_cover: 1 },
  storage_freezer: {},
  fridge_main: { apple: 3, stew_can: 2, water_bottle: 2 },
  pickup: { fuel_can: 1 },
};
export const STORAGE_LABELS = { warden: 'Coffre du 4×4', marten: 'Coffre du tout-terrain', storage_armoury: 'Armurerie', storage_wardrobe: 'Penderie', storage_cabinet: 'Armoire à équipement', storage_freezer: 'Congélateur', fridge_main: 'Réfrigérateur', pickup: 'Benne du pick-up' };
export const SHELVES = { food: 'Boissons et produits frais', coffee: 'Café à emporter', gear: 'Équipement de plein air', maps: 'Cartes et guides', counter: 'Caisse — permis et services' };
