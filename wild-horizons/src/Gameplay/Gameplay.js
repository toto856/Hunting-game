// Systèmes de jeu : économie, sac, besoins, outils (photo, carabine), missions et panneaux.
import { Economy, Inventory, Needs } from './Economy.js';
import { Tools } from './Tools.js';
import { Missions } from './Missions.js';
import { Progress } from './Progress.js';
import { GamePanels } from '../UI/GamePanels.js';

export async function register(game) {
  game.addSystem('economy', new Economy(), 100);
  game.addSystem('inventory', new Inventory(), 104);
  game.addSystem('progress', new Progress(), 106);   // après le sac : les déblocages y déposent des objets
  game.addSystem('needs', new Needs(), 108);
  game.addSystem('tools', new Tools(), 112);
  game.addSystem('missions', new Missions(), 116);
  game.addSystem('gamePanels', new GamePanels(), 120);
}
