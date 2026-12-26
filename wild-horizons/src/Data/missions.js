// Missions du mode Histoire : chaînées par « next », regroupées en chapitres dans Data/story.js.
// xp : expérience versée à la fin ; msg : message du téléphone qui annonce la mission ; rank : rang (1 à 5) garanti au départ de la mission.
// Objectifs : { type, …, count } ; les types sont évalués dans Gameplay/Missions.js.
export const MISSIONS = {
  first_light: {
    title: 'Première lumière', giver: 'Garde Elena Marsh', reward: 250, xp: 60, msg: 'welcome',
    brief: 'Une harde de cerfs vient boire sur la rive d’en face au lever du jour. Photographiez-en un pour le recensement d’automne.',
    objectives: [
      { id: 'coffee', type: 'use', kind: 'coffee_machine', text: 'Préparer un café dans la cuisine', optional: true },
      { id: 'photo', type: 'photo', species: ['deer'], minScore: 25, text: 'Photographier un cerf ou une biche (appareil photo : touche 1, clic droit pour viser)' },
    ],
    done: 'Belle image. Le recensement démarre bien : 250 crédits versés sur votre compte.', next: 'supplies',
  },
  supplies: {
    title: 'Le plein avant l’hiver', giver: 'Garde Elena Marsh', reward: 120, xp: 60, msg: 'fuel',
    brief: 'Le vieux pick-up est presque à sec. Descendez à la station Pine Creek Junction par la route du lac, faites le plein et prenez de quoi tenir quelques jours.',
    objectives: [
      { id: 'drive', type: 'visit', place: 'station', radius: 45, text: 'Rejoindre la station Pine Creek Junction en pick-up' },
      { id: 'fuel', type: 'refuel', litres: 15, text: 'Mettre au moins 15 litres d’essence' },
      { id: 'buy', type: 'buy', count: 1, text: 'Acheter un article à la boutique' },
    ],
    done: 'Réservoir plein, sac garni. Vous voilà autonome.', next: 'census',
  },
  census: {
    title: 'Recensement d’automne', giver: 'Garde Elena Marsh', reward: 600, xp: 110, msg: 'census',
    brief: 'Le parc a besoin d’images nettes de trois espèces différentes. Approchez face au vent, restez bas, laissez le chien au pied.',
    objectives: [{ id: 'species', type: 'photoSpecies', count: 3, minScore: 35, text: 'Photographier trois espèces différentes (note de 35 ou plus)' }],
    done: 'Trois espèces documentées. Le parc vous verse 600 crédits.', next: 'companion',
  },
  companion: {
    title: 'Un chien de travail', giver: 'Garde Elena Marsh', reward: 200, xp: 80, msg: 'companion',
    brief: 'Votre Labrador a du nez. Donnez-lui l’ordre « Cherche » et laissez-le marquer l’arrêt devant un animal.',
    objectives: [
      { id: 'pet', type: 'dog', action: 'pet', text: 'Caresser le chien' },
      { id: 'point', type: 'dog', action: 'point', text: 'Obtenir un arrêt sur un animal sauvage (ordre « Cherche »)' },
    ],
    done: 'Un vrai duo. Elena note votre équipe pour les prochaines régulations.', next: 'regulation',
  },
  regulation: {
    title: 'Plan de régulation', giver: 'Garde Elena Marsh', reward: 450, xp: 130, msg: 'regulation',
    brief: 'Les chevreuils abîment les jeunes plantations du versant nord. Achetez un bracelet à la station et prélevez un animal, proprement, loin des habitations.',
    objectives: [
      { id: 'permit', type: 'have', item: 'permit_roe', text: 'Acheter un bracelet chevreuil à la caisse de la station' },
      { id: 'harvest', type: 'harvest', species: ['roe_deer'], text: 'Prélever un chevreuil (carabine à l’armurerie du chalet, dans l’entrée)' },
    ],
    done: 'Prélèvement déclaré et conforme. Merci pour la forêt.', next: 'small_game',
  },
  small_game: {
    title: 'Petit gibier', giver: 'Garde Elena Marsh', reward: 380, xp: 120, msg: 'small_game', rank: 2,
    brief: 'Les lapins minent la digue du lac et les colverts n’ont jamais été aussi nombreux. Le parc vous confie un fusil de chasse : il vous attend à l’armurerie du chalet. Prenez un carnet petit gibier par pièce à la station.',
    objectives: [
      { id: 'gun', type: 'have', item: 'shotgun', text: 'Prendre le fusil superposé à l’armurerie du chalet' },
      { id: 'permit', type: 'have', item: 'permit_small', text: 'Acheter un carnet petit gibier à la caisse de la station (un par pièce)' },
      { id: 'harvest', type: 'harvest', species: ['rabbit', 'duck'], count: 2, text: 'Prélever deux lapins ou canards au fusil (touche 5, à moins de 30 m)' },
    ],
    done: 'Deux pièces déclarées, la digue respire. Vous gardez le fusil.', next: 'dusk_fox',
  },
  dusk_fox: {
    title: 'L’heure du renard', giver: 'Garde Elena Marsh', reward: 320, xp: 110, msg: 'dusk_fox',
    brief: 'Un renard rôde autour de la station au crépuscule. Je veux son portrait pour le fichier du parc : une belle image, pas un tir.',
    objectives: [{ id: 'photo', type: 'photo', species: ['fox'], minScore: 40, text: 'Photographier un renard, note de 40 ou plus (il sort à l’aube et au crépuscule)' }],
    done: 'Superbe. Il est fiché sous le nom de « Rouquin ».', next: 'boar_damage',
  },
  boar_damage: {
    title: 'Dégâts de sangliers', giver: 'Garde Elena Marsh', reward: 700, xp: 160, msg: 'boar_damage', rank: 3,
    brief: 'Une compagnie retourne les prairies de Greenwood chaque nuit. Le plan de régulation vous autorise un sanglier : bracelet à la station, carabine, tir net.',
    objectives: [
      { id: 'permit', type: 'have', item: 'permit_boar', text: 'Acheter un bracelet sanglier à la caisse de la station' },
      { id: 'harvest', type: 'harvest', species: ['boar'], text: 'Prélever un sanglier à la carabine (touche 2)' },
    ],
    done: 'Les prairies vous remercient. Le parc vous verse 700 crédits.', next: 'great_stag',
  },
  great_stag: {
    title: 'Le grand cerf', giver: 'Garde Elena Marsh', reward: 1500, xp: 250, msg: 'great_stag', rank: 4,
    brief: 'Le plan de chasse du parc prévoit un cerf cette saison, et c’est à vous que je le confie. Approchez face au vent, visez le défaut de l’épaule, et prenez votre temps.',
    objectives: [
      { id: 'permit', type: 'have', item: 'permit_deer', text: 'Acheter un bracelet cerf à la caisse de la station' },
      { id: 'harvest', type: 'harvest', species: ['deer'], text: 'Prélever un cerf ou une biche à la carabine' },
    ],
    done: 'Le plan de chasse est bouclé. Black Pine Valley a trouvé son garde.', next: null,
  },
};
export const FIRST_MISSION = 'first_light';

export const MESSAGES = {
  welcome: { from: 'Garde Elena Marsh', text: 'Bonjour ! Les cerfs sont sur la rive d’en face en ce moment. Si vous m’en photographiez un pour le recensement, le parc vous dédommagera. Prenez un café d’abord, il fait 8 °C.' },
  fuel: { from: 'Garde Elena Marsh', text: 'J’ai vu votre pick-up hier : la jauge est dans le rouge. Passez à Pine Creek Junction, c’est à cinq minutes par la route du lac.' },
  census: { from: 'Garde Elena Marsh', text: 'Trois espèces, trois images nettes. Le renard sort au crépuscule, les lapins près des clairières.' },
  companion: { from: 'Garde Elena Marsh', text: 'Vous devriez faire travailler votre chienne. Ordre « Cherche », et suivez-la sans courir.' },
  regulation: { from: 'Garde Elena Marsh', text: 'Le plan de régulation est ouvert sur le versant nord. Bracelet obligatoire, tir interdit à moins de 150 m des bâtiments.' },
  small_game: { from: 'Garde Elena Marsh', text: 'J’ai fait déposer un fusil superposé dans votre armurerie. Lapins sur la digue, colverts sur le lac : deux pièces, un carnet par pièce.' },
  dusk_fox: { from: 'Garde Elena Marsh', text: 'Le renard de la station est de sortie vers 19 h. Appareil photo seulement, et gardez la chienne au pied.' },
  boar_damage: { from: 'Garde Elena Marsh', text: 'Les sangliers ont encore labouré Greenwood cette nuit. Vous avez le rang pour le bracelet : on compte sur vous.' },
  great_stag: { from: 'Garde Elena Marsh', text: 'Le grand cerf brame sur la rive nord. C’est le dernier bracelet du plan de chasse, et il est pour vous.' },
  fine: { from: 'Office du parc', text: 'Un prélèvement sans bracelet a été constaté. Une amende a été retenue sur votre compte.' },
};
