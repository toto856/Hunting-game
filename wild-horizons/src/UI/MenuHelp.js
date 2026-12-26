// Aide et commandes (référence construite à partir des raccourcis réellement actifs), noms français des actions, crédits.
import { el, kbd } from './Dom.js';
import { section } from './MenuWidgets.js';

export const CONTEXT_LABELS = { foot: 'À pied', vehicle: 'Véhicule', global: 'Général' };

export const ACTION_LABELS = {
  global: {
    pause: 'Pause / menu', inventory: 'Inventaire', map: 'Carte', phone: 'Téléphone', journal: 'Journal', help: 'Aide et commandes',
    photo: 'Mode photo', hud: 'Afficher / masquer l’interface', quicksave: 'Sauvegarde rapide',
    settings: 'Paramètres (en jeu)', gfxMode: 'Changer de mode graphique',
  },
  foot: {
    forward: 'Avancer', back: 'Reculer', left: 'Aller à gauche', right: 'Aller à droite', run: 'Courir', crouch: 'S’accroupir', prone: 'S’allonger',
    jump: 'Sauter', interact: 'Interagir', secondary: 'Action secondaire', camera: 'Changer de vue',
    slot1: 'Appareil photo', slot2: 'Carabine', slot3: 'Ranger l’équipement', slot4: 'Appeau', slot5: 'Fusil de chasse',
    binoculars: 'Jumelles', lamp: 'Lampe', reload: 'Recharger', fire: 'Tirer / utiliser', aim: 'Viser', dogCome: 'Rappeler le chien', dogMenu: 'Ordres au chien',
  },
  vehicle: {
    throttle: 'Accélérer', brake: 'Freiner / reculer', steerLeft: 'Tourner à gauche', steerRight: 'Tourner à droite', interact: 'Sortir du véhicule',
    engine: 'Démarrer / couper le moteur', horn: 'Klaxon', headlights: 'Phares', wipers: 'Essuie-glaces', blinkLeft: 'Clignotant gauche',
    blinkRight: 'Clignotant droit', hazards: 'Feux de détresse', handbrake: 'Frein à main', camera: 'Changer de vue', awd: 'Quatre roues motrices',
    radio: 'Radio',
  },
};

export function actionLabel(context, action) {
  const known = ACTION_LABELS[context] && ACTION_LABELS[context][action];
  if (known) return known;
  const slot = /^slot(\d+)$/.exec(action);
  return slot ? `Emplacement rapide ${slot[1]}` : action;
}

// Groupes de la référence : [contexte, action] ; une action absente des raccourcis du jeu est simplement omise.
const GROUPS = [
  ['Déplacement', [['foot', 'forward'], ['foot', 'back'], ['foot', 'left'], ['foot', 'right'], ['foot', 'run'], ['foot', 'crouch'], ['foot', 'prone'],
    ['foot', 'jump'], ['foot', 'camera']]],
  ['Actions', [['foot', 'interact'], ['foot', 'secondary'], ['foot', 'fire'], ['foot', 'aim'], ['foot', 'reload'], ['foot', 'binoculars'], ['foot', 'lamp'],
    ['foot', 'dogCome'], ['foot', 'dogMenu']]],
  ['Équipement', [['global', 'inventory'], ['foot', 'slots']]],
  ['Véhicule', [['vehicle', 'throttle'], ['vehicle', 'brake'], ['vehicle', 'steerLeft'], ['vehicle', 'steerRight'], ['vehicle', 'handbrake'],
    ['vehicle', 'interact'], ['vehicle', 'engine'], ['vehicle', 'headlights'], ['vehicle', 'blinkLeft'],
    ['vehicle', 'blinkRight'], ['vehicle', 'hazards'], ['vehicle', 'wipers'], ['vehicle', 'horn'], ['vehicle', 'awd'],
    ['vehicle', 'camera'], ['vehicle', 'radio']]],
  ['Interface', [['global', 'pause'], ['global', 'map'], ['global', 'phone'], ['global', 'journal'], ['global', 'help'], ['global', 'photo'],
    ['global', 'hud'], ['global', 'quicksave'], ['global', 'settings'], ['global', 'gfxMode']]],
];

const helpRow = (label, keys) => el('div', { class: 'help-row' }, [el('span', { text: label }), el('span', { class: 'mn-keys' }, keys)]);

export function buildHelp(game) {
  const input = game.input, b = input.bindings;
  const key = (action, ctx) => input.label(action, ctx);
  const root = el('div', { class: 'mn-help' });

  root.append(section('Premiers pas'), el('p', { class: 'mn-text' }, [
    'Vous arrivez au chalet du lac, à Black Pine Valley. Déplacez-vous avec ', kbd(key('forward', 'foot')), ' ', kbd(key('left', 'foot')), ' ',
    kbd(key('back', 'foot')), ' ', kbd(key('right', 'foot')), ' et regardez autour de vous à la souris. Près d’une porte, d’un objet ou d’un véhicule, ',
    'une invite indique quoi faire : ', kbd(key('interact', 'foot')), ' par défaut. Les animaux sont sensibles au bruit et aux mouvements : avancez accroupi (',
    kbd(key('crouch', 'foot')), '), restez à couvert et observez de loin aux jumelles (', kbd(key('binoculars', 'foot')), '). La lampe (', kbd(key('lamp', 'foot')),
    ') sert la nuit. La partie est enregistrée automatiquement ; le menu Pause (', kbd(key('pause', 'global')),
    ') permet de sauvegarder dans un emplacement, de régler les graphismes et de modifier chaque touche.',
  ]));

  for (const [title, entries] of GROUPS) {
    const grid = el('div', { class: 'help-grid' });
    if (title === 'Déplacement') grid.append(helpRow('Regarder', [kbd('Souris')]));
    for (const [ctx, action] of entries) {
      if (action === 'slots') {
        for (const [slot, label] of [['slot1', 'Appareil photo'], ['slot2', 'Carabine'], ['slot5', 'Fusil de chasse'], ['slot3', 'Ranger l’équipement'], ['slot4', 'Appeau']]) {
          if (b.foot[slot] && b.foot[slot].length) grid.append(helpRow(label, [kbd(key(slot, 'foot'))]));
        }
        continue;
      }
      const codes = b[ctx] && b[ctx][action];
      if (!codes || !codes.length) continue;
      grid.append(helpRow(actionLabel(ctx, action), [kbd(key(action, ctx))]));
    }
    if (grid.children.length) root.append(section(title), grid);
  }

  root.append(section('Manette'), el('p', { class: 'mn-text', text: (input.padConnected ? 'Manette connectée. ' : 'Aucune manette détectée. ')
    + 'Les manettes Xbox et PlayStation sont reconnues automatiquement : stick gauche pour se déplacer, stick droit pour regarder, gâchette droite pour tirer ; '
    + 'en véhicule, gâchette droite pour accélérer et gâchette gauche pour freiner ; Start pour la pause.' }));
  return root;
}

// Fenêtre d'aide affichée en jeu par game.panels (F1).
export function buildHelpWindow(game, onClose) {
  return el('div', { class: 'window panel mn-window' }, [
    el('header', { class: 'window-head' }, [el('h2', { text: 'Aide et commandes' }), el('button', { type: 'button', class: 'btn mn-back', onclick: onClose }, ['Fermer ', kbd(game.input.label('help', 'global'))])]),
    el('div', { class: 'window-body' }, [buildHelp(game)]),
  ]);
}

export function buildCredits() {
  const line = (what, who, licence) => el('div', { class: 'mn-credit' }, [el('span', { text: what }), el('div', {}, [el('b', { text: who }), licence ? el('small', { text: licence }) : null])]);
  return el('div', { class: 'mn-credits' }, [
    el('div', { class: 'mn-credits-head' }, [
      el('div', { class: 'mn-kicker', text: 'Black Pine Valley' }),
      el('div', { class: 'mn-credits-title', text: 'Wild Horizons' }),
      el('div', { class: 'mn-sub', text: 'Hunting Experience' }),
    ]),
    section('Technique'),
    line('Moteur de rendu', 'three.js (r180)', 'Licence MIT'),
    section('Ressources'),
    line('Textures et environnements', 'Poly Haven', 'Licence CC0'),
    line('Modèles numérisés de la faune et du chien', 'Grab3D', 'Licence CC0'),
    line('Modèles 3D', 'Réalisés avec Blender pour ce projet', null),
  ]);
}
