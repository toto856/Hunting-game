// Wild Horizons — point d'entrée : crée le jeu, enregistre les systèmes dans l'ordre, lance la boucle.
import { Game } from './Core/Game.js';
import { Interact } from './Core/Interact.js';
import { World } from './World/World.js';
import { Environment } from './Lighting/Environment.js';
import { PostFX } from './Lighting/PostFX.js';
import { Terrain } from './Terrain/Terrain.js';
import { Water } from './Water/Water.js';
import { Forest } from './Vegetation/Forest.js';
import { Grass } from './Vegetation/Grass.js';
import { GroundCover } from './Vegetation/GroundCover.js';
import { Weather } from './Weather/Weather.js';
import { Seasons } from './Weather/Seasons.js';
import { Player } from './Characters/Player.js';
import { Save } from './SaveSystem/Save.js';
import { Hud } from './UI/Hud.js';
import { Panels } from './UI/Panels.js';

const params = new URLSearchParams(location.search);
// Modules de jeu chargés au démarrage (chemins relatifs à src/). Chaque fichier exporte register(game).
const MODULES = ['Buildings/Buildings.js', 'Vehicles/Vehicles.js', 'Wildlife/Wildlife.js', 'Dogs/Dog.js', 'Gameplay/Gameplay.js', 'Audio/Audio.js', 'UI/Menus.js'];
// Systèmes sans lesquels le monde ne peut pas s'afficher.
const CORE = ['world', 'env', 'weather', 'terrain', 'water', 'player', 'interact', 'hud', 'postfx'];
const fill = document.getElementById('ld-fill'), label = document.getElementById('ld-label'), loading = document.getElementById('loading');
const STEPS = {
  world: 'Relief de Black Pine Valley', env: 'Ciel et lumière', terrain: 'Sols et routes', water: 'Lac et rivière', forest: 'Forêt', grass: 'Prairies',
  cover: 'Sous-bois', weather: 'Météo', seasons: 'Saison', buildings: 'Bâtiments', player: 'Personnage', vehicles: 'Véhicules', wildlife: 'Faune', dog: 'Compagnon',
  audio: 'Ambiances sonores', hud: 'Interface', postfx: 'Image', inventory: 'Équipement', economy: 'Économie', missions: 'Missions', phone: 'Téléphone',
  menus: 'Menus', save: 'Sauvegarde', interact: 'Interactions',
};

function fail(err) {
  console.error(err);
  label.textContent = 'Le jeu n’a pas pu démarrer.';
  const pre = document.createElement('div'); pre.className = 'ld-error';
  pre.textContent = String(err && err.message ? err.message : err) + '\n\nWild Horizons a besoin d’un navigateur récent avec WebGL 2 (Chrome, Edge, Firefox, Safari 16+).';
  label.after(pre);
}

async function boot() {
  const canvas = document.getElementById('view');
  const probe = document.createElement('canvas').getContext('webgl2');
  if (!probe) throw new Error('WebGL 2 est indisponible sur cet appareil ou dans ce navigateur.');
  const game = new Game(canvas);
  window.game = game;
  if (params.get('q')) game.config.setPreset(params.get('q'));

  game.addSystem('world', new World(), 10);
  game.addSystem('env', new Environment(), 20);
  game.addSystem('terrain', new Terrain(), 30);
  game.addSystem('water', new Water(), 40);
  if (!params.has('noveg')) {
    game.addSystem('forest', new Forest(), 50);
    game.addSystem('grass', new Grass(), 52);
    game.addSystem('cover', new GroundCover(), 54);
  }
  game.addSystem('weather', new Weather(), 15);   // avant le ciel : il lit la météo de l'image en cours
  game.addSystem('seasons', new Seasons(), 60);
  game.addSystem('player', new Player(), 12);     // avant le monde visible : la caméra est à jour pour tous
  game.addSystem('interact', new Interact(), 13);
  game.addSystem('save', new Save(), 150);
  game.addSystem('hud', new Hud(), 160);
  game.addSystem('panels', new Panels(), 155);
  game.addSystem('postfx', new PostFX(), 200);

  // Modules de jeu : chacun exporte register(game) et ajoute ses systèmes.
  // ?mods=Dossier/Fichier.js,… en ajoute à la volée (essais d'un module isolé) ; ?only=… n'en garde que certains.
  const wanted = params.get('only') ? params.get('only').split(',') : null;
  const modules = MODULES.filter((m) => !wanted || wanted.some((w) => m.includes(w))).concat((params.get('mods') || '').split(',').filter(Boolean));
  for (const path of modules) {
    try { const mod = await import('./' + path); await mod.register(game, params); }
    catch (err) { console.error('[module ' + path + ']', err); game.errors.push('module ' + path + ' : ' + (err && err.message)); }
  }

  // L'ordre d'initialisation suit les dépendances, pas l'ordre de mise à jour ; les systèmes absents de la liste viennent ensuite.
  const known = ['world', 'env', 'weather', 'terrain', 'water', 'forest', 'grass', 'cover', 'seasons', 'buildings', 'player', 'interact', 'vehicles', 'wildlife', 'dog',
    'inventory', 'economy', 'missions', 'phone', 'audio', 'save', 'hud', 'panels', 'menus', 'postfx'];
  const initOrder = known.filter((n) => game.systems.has(n)).concat([...game.systems.keys()].filter((n) => !known.includes(n)));
  const total = initOrder.length;
  let done = 0;
  game.events.on('load:progress', (p) => { fill.style.width = `${Math.round(((done + (p.ratio || 0)) / total) * 100)}%`; });
  for (const name of initOrder) {
    const system = game.systems.get(name);
    label.textContent = (STEPS[name] || 'Préparation') + '…';
    fill.style.width = `${Math.round((done / total) * 100)}%`;
    await new Promise((r) => requestAnimationFrame(() => setTimeout(r, 0)));
    try { if (system.init) await system.init(game); system._inited = true; }
    catch (err) {
      // Un module de jeu défaillant ne doit pas empêcher d'entrer dans le monde ; le socle, lui, est indispensable.
      if (CORE.includes(name)) throw err;
      console.error('[init ' + name + ']', err); game.errors.push('init ' + name + ' : ' + (err && err.stack || err));
    }
    done++;
  }
  fill.style.width = '100%'; label.textContent = 'Prêt.';

  // Options de test par l'adresse : ?time=14.5&weather=rain&pos=x,z&season=3
  if (params.get('time')) game.env.setTime(parseFloat(params.get('time')));
  if (params.get('season')) { game.env.setSeason(parseInt(params.get('season'), 10)); game.seasons.apply(game); }
  if (params.get('weather')) game.weather.set(params.get('weather'), true, true);
  if (params.get('pos')) { const [x, z] = params.get('pos').split(',').map(Number); game.player.teleport(x, z, params.get('yaw') ? parseFloat(params.get('yaw')) : 0); }

  game.events.emit('game:ready', {});
  game.start();
  // Quelques images pour compiler les shaders avant de lever le rideau.
  await new Promise((r) => setTimeout(r, 400));
  loading.classList.add('out'); setTimeout(() => loading.remove(), 1200);
  canvas.addEventListener('click', () => { if (game.state === 'playing' && game.uiOpen === 0) game.input.requestLock(); });
  // Avec les menus, on arrive sur l'écran d'accueil ; les essais (?play, ?pos=…) entrent directement en jeu.
  const direct = params.has('play') || params.has('pos') || !game.menus || !game.menus.showMain;
  if (direct) { game.input.setContext('foot'); game.setState('playing'); game.events.emit('game:enter', { fresh: !params.has('pos'), direct: true }); }
  else game.menus.showMain();
}

boot().catch(fail);
