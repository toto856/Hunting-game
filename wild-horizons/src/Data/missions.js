// Missions : chaînées par « next ». Objectifs : { type, …, count } ; les types sont évalués dans Gameplay/Missions.js.
export const MISSIONS = {
  first_light: {
    title: 'Première lumière', giver: 'Garde Elena Marsh', reward: 250,
    brief: 'Une harde de cerfs vient boire sur la rive d’en face au lever du jour. Photographiez-en un pour le recensement d’automne.',
    objectives: [
      { id: 'coffee', type: 'use', kind: 'coffee_machine', text: 'Préparer un café dans la cuisine', optional: true },
      { id: 'photo', type: 'photo', species: ['deer'], minScore: 25, text: 'Photographier un cerf ou une biche (appareil photo : touche 1, clic droit pour viser)' },
    ],
    done: 'Belle image. Le recensement démarre bien : 250 crédits versés sur votre compte.', next: 'supplies',
  },
  supplies: {
    title: 'Le plein avant l’hiver', giver: 'Garde Elena Marsh', reward: 120,
    brief: 'Le vieux pick-up est presque à sec. Descendez à la station Pine Creek Junction par la route du lac, faites le plein et prenez de quoi tenir quelques jours.',
    objectives: [
      { id: 'drive', type: 'visit', place: 'station', radius: 45, text: 'Rejoindre la station Pine Creek Junction en pick-up' },
      { id: 'fuel', type: 'refuel', litres: 15, text: 'Mettre au moins 15 litres d’essence' },
      { id: 'buy', type: 'buy', count: 1, text: 'Acheter un article à la boutique' },
    ],
    done: 'Réservoir plein, sac garni. Vous voilà autonome.', next: 'census',
  },
  census: {
    title: 'Recensement d’automne', giver: 'Garde Elena Marsh', reward: 600,
    brief: 'Le parc a besoin d’images nettes de trois espèces différentes. Approchez face au vent, restez bas, laissez le chien au pied.',
    objectives: [{ id: 'species', type: 'photoSpecies', count: 3, minScore: 35, text: 'Photographier trois espèces différentes (note de 35 ou plus)' }],
    done: 'Trois espèces documentées. Le parc vous verse 600 crédits.', next: 'companion',
  },
  companion: {
    title: 'Un chien de travail', giver: 'Garde Elena Marsh', reward: 200,
    brief: 'Votre Labrador a du nez. Donnez-lui l’ordre « Cherche » et laissez-le marquer l’arrêt devant un animal.',
    objectives: [
      { id: 'pet', type: 'dog', action: 'pet', text: 'Caresser le chien' },
      { id: 'point', type: 'dog', action: 'point', text: 'Obtenir un arrêt sur un animal sauvage (ordre « Cherche »)' },
    ],
    done: 'Un vrai duo. Elena note votre équipe pour les prochaines régulations.', next: 'regulation',
  },
  regulation: {
    title: 'Plan de régulation', giver: 'Garde Elena Marsh', reward: 450,
    brief: 'Les chevreuils abîment les jeunes plantations du versant nord. Achetez un bracelet à la station et prélevez un animal, proprement, loin des habitations.',
    objectives: [
      { id: 'permit', type: 'have', item: 'permit_roe', text: 'Acheter un bracelet chevreuil à la caisse de la station' },
      { id: 'harvest', type: 'harvest', species: ['roe_deer'], text: 'Prélever un chevreuil (carabine dans la penderie du chalet)' },
    ],
    done: 'Prélèvement déclaré et conforme. Merci pour la forêt.', next: null,
  },
};
export const FIRST_MISSION = 'first_light';

export const MESSAGES = {
  welcome: { from: 'Garde Elena Marsh', text: 'Bonjour ! Les cerfs sont sur la rive d’en face en ce moment. Si vous m’en photographiez un pour le recensement, le parc vous dédommagera. Prenez un café d’abord, il fait 8 °C.' },
  fuel: { from: 'Garde Elena Marsh', text: 'J’ai vu votre pick-up hier : la jauge est dans le rouge. Passez à Pine Creek Junction, c’est à cinq minutes par la route du lac.' },
  census: { from: 'Garde Elena Marsh', text: 'Trois espèces, trois images nettes. Le renard sort au crépuscule, les lapins près des clairières.' },
  companion: { from: 'Garde Elena Marsh', text: 'Vous devriez faire travailler votre chienne. Ordre « Cherche », et suivez-la sans courir.' },
  regulation: { from: 'Garde Elena Marsh', text: 'Le plan de régulation est ouvert sur le versant nord. Bracelet obligatoire, tir interdit à moins de 150 m des bâtiments.' },
  fine: { from: 'Office du parc', text: 'Un prélèvement sans bracelet a été constaté. Une amende a été retenue sur votre compte.' },
};
