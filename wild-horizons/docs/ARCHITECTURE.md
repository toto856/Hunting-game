# Wild Horizons — architecture et contrats

Référence pour tout le code du jeu. Three.js r180 (modules ES, `lib/three/`), WebGL2, sans étape de compilation :
`index.html` charge `src/main.js`. Tout est en mètres ; x = est, y = haut, z = sud ; un cap `yaw` de 0 regarde vers −z (nord),
`forward = (−sin yaw, 0, −cos yaw)`.

## 1. Dossiers

```
src/Core        Game (boucle, états), Events, Input, Config, Assets, Interact, MathUtil
src/World       carte (WorldMap), génération (WorldGen), requêtes de terrain et collisions (World)
src/Terrain  src/Water  src/Vegetation  src/Weather  src/Lighting     rendu du monde
src/Characters  joueur        src/Buildings  bâtiments et intérieurs      src/Vehicles  véhicules
src/Wildlife    faune (IA, population)    src/Dogs  chiens      src/Inventory  src/Economy  src/Missions
src/Weapons     armes et tir   src/Audio   src/UI   src/SaveSystem   src/Data  tables de données
assets/         modèles (GLB), textures (WebP)        tools/  chaîne de fabrication des assets, essais
styles/         une feuille par module d'interface    docs/   cahier des charges, conventions, état
```

## 2. Jeu, systèmes, boucle

`window.game` (classe `Game`) : `renderer, scene, camera, events, input, config, quality, assets, time, frame, fps, errors`.
Un **système** est un objet enregistré par `game.addSystem(nom, objet, ordre)` ; il devient `game[nom]` et reçoit `objet.game`.
Méthodes facultatives : `async init(game)`, `update(dt, rdt)`, `fixedUpdate(h)` (1/60 s), `lateUpdate(dt, rdt)`,
`serialize()` → objet JSON, `deserialize(data)`. `dt` = temps simulé (0 en pause), `rdt` = temps réel de l'image.

Un **module** est un fichier de `src/` qui exporte `export async function register(game, params)` et y ajoute ses systèmes.
Les modules livrés sont listés dans `MODULES` (`src/main.js`) ; pour essayer un module : `?mods=UI/Menus.js,Audio/Audio.js`.
Un module ne modifie jamais les fichiers d'un autre : il passe par les événements et les API ci-dessous.
Un système absent doit être toléré partout : `if (game.wildlife) …`.

Ordres de mise à jour : weather 15, player 12, interact 13, world 10, buildings 16, vehicles 17, wildlife 22, dog 24, env 20,
terrain 30, water 40, forest 50, grass 52, cover 54, seasons 60, gameplay 100–140, save 150, panels 155, menus 158, hud 160,
audio 170, postfx 200. (Un système qui déplace la caméra doit passer avant `env` : ordre < 20.)

États : `game.state` ∈ `loading | menu | playing | paused` ; `game.setState(s)` émet `game:state {state, prev}`.
`game.simulating` (le monde avance : playing ou menu), `game.controlling` (le joueur a la main : playing et aucun panneau),
`game.timeScale` (0 fige le monde : mode photo). `game.openUI()` / `game.closeUI()` sont appelés par `game.panels`, pas directement.

## 3. Événements (`game.events.on(type, fn)` → fonction de désabonnement, `emit(type, données)`)

Socle : `game:state`, `game:ready`, `game:enter {fresh, direct}` (entrée dans le monde), `game:new {options}` (nouvelle partie
demandée par les menus, voir §9), `game:resize`, `game:error`, `config:quality`, `config:change {path, value}`,
`config:<section>` (ex. `config:audio`), `input:context`, `input:lock`, `input:nolock`, `input:rebind`, `input:gamepad`,
`panel:open {id}`, `panel:close {id}`, `ui:open`, `ui:close`, `ui:allclosed`, `save:done {slot, ok}`, `save:loaded {slot}`,
`save:request {slot}`, `hud:toast {text, title, kind, time}`, `place:discovered {id, name}`.

Monde : `env:newday {day, year}`, `weather:change {type, label}`, `weather:thunder {distance, delay}`,
`player:step {surface, speed, stance, wading}`, `player:land {impact, surface}`, `player:jump`, `player:stance`,
`player:camera`, `player:lamp`, `player:binoculars`, `player:bounds`, `interact:target`, `interact:done {item, which}`.

Bâtiments : `door:open|door:close {id, building, pos, kind}`, `light:switch {group, on, building, pos}`,
`building:enter|building:exit {building, room}`,
`ix:use {kind, id, building, pos, yaw, state}` — le joueur utilise un point d'intérêt (`kind` : bed, coffee_machine, fridge,
sink, stove, tv, computer, shower, toilet, storage, wardrobe, workbench, fireplace, radio, sofa, dogbed, mailbox, woodpile,
fuel_pump, shop_counter, garage_lift, vending, air_pump, car_wash…). Les bâtiments gèrent seuls l'effet visible (écran, eau,
feu, lumière) ; les systèmes de jeu réagissent à l'événement (dormir, manger, ranger, acheter, faire le plein).

Véhicules : `vehicle:enter {vehicle, seat}`, `vehicle:exit {vehicle}`, `vehicle:engine {vehicle, on, failed}`,
`vehicle:horn {vehicle, on}`, `vehicle:lights {vehicle}`, `vehicle:blinker {vehicle, on}`, `vehicle:door {vehicle, door, open}`,
`vehicle:impact {vehicle, speed, strength, pos}`, `vehicle:fuel {vehicle, empty}`, `vehicle:gear {vehicle, gear}`.

Faune et chien : `animal:alert {animal, cause}`, `animal:flee {animal, cause}`, `animal:call {animal, kind, pos}`,
`animal:hit {animal, zone}`, `animal:down {animal, clean}`, `dog:command {name}`, `dog:bark {pos, kind}`,
`dog:found {animal, pos}`, `dog:state {state}`, `dog:pet`.

Jeu : `inventory:change`, `item:use {id}`, `economy:change {money, delta, reason}`, `mission:start|mission:update|mission:complete
{mission}`, `photo:taken {subjects, score, dataUrl}`, `weapon:fire {weapon, pos, dir}`, `weapon:reload`, `weapon:empty`,
`shot:result {animal, zone, distance, clean}`, `sleep:start {hours}`, `sleep:end`, `needs:change`.

## 4. Entrées (`game.input`)

Actions par contexte (`foot`, `vehicle`, `ui`, plus `global` valable partout) — table complète dans `Core/Input.js`
(`defaultBindings`). `input.pressed(action)` (front montant), `input.down(action)`, `input.moveVector()` → {x, y},
`input.lookDelta(rdt)`, `input.mouse.wheel`, `input.label(action, contexte)` → texte de la touche (« E », « Maj »),
`input.setContext(ctx)`, `input.rebind(ctx, action, code)`, `input.resetBindings()`, `input.setLayout('azerty'|'qwerty')`,
`input.captureNext(cb)`, `input.requestLock()` (uniquement depuis un clic ou une touche), `input.locked`, `input.padConnected`.
Globales : pause (Échap), inventory (Tab), map, phone (P), journal (J), help (F1), photo (F2), hud (F3), quicksave (F5).
À pied : forward/back/left/right, run, crouch, prone, jump, freelook, interact (E), secondary (F), camera (V), skills (K),
binoculars (B), lamp (L), reload (R), fire (clic gauche), aim (clic droit), slot1…slot9, dogCome (G), dogMenu (T).
Véhicule : throttle/brake/steerLeft/steerRight, interact (E : sortir), engine (I), horn (H), headlights (L), wipers (K),
blinkLeft (A), blinkRight (R), hazards (X), handbrake (Espace), camera (C/V), awd (G), trailer (T), radio (F), gearUp, gearDown.

## 5. Monde (`game.world`)

`size` (2048), `half`, `inside(x,z)`, `heightAt(x,z)`, `normalAt`, `slopeAt`, `waterAt(x,z)` (niveau de l'eau ou −Infinity),
`waterDepthAt`, `isLake`, `lakeDistance`, `riverDistance`, `forestAt` (0..1), `grassAt`, `biomeAt` → {forest, grass, marsh, wet,
bare, dirt, gravel}, `roadAt(x,z)` → {road, dist}|null (`road.type` : asphalt, gravel, dirt), `surfaceAt(x,z,y)` → 'grass'|
'forest'|'dirt'|'gravel'|'asphalt'|'rock'|'mud'|'snow'|'water' ou la surface d'une plate-forme ('wood', 'concrete', 'tile'…),
`regionAt(x,z)`, `groundAt(x,z,y,step)` → {y, platform} (sol le plus haut ne dépassant pas y + marche, plates-formes comprises),
`ceilingAt(x,z,y)`, `raycast(origin, dir, max, {ignore, water, colliders})` → {dist, point, normal, kind: 'terrain'|'water'|
'collider', collider}|null, `lineOfSight(a, b)`, `clampToBounds(pos)`, `padById` (parcelles aplanies : house, station,
tower…), `roadPoint(road, s)` → {x, z, y, tx, tz}.
Collisions : `addCircle(x,z,r,y0,y1,tag)`, `addBox(x,z,hx,hz,rot,y0,y1,tag)`, `moveCollider(c,x,z,rot)`, `removeCollider(c)`,
`resolve(pos, rayon, y0, y1, ignore)` (repousse `pos` hors des obstacles), `addPlatform({x, z, w, d, rot, y, y2?, axis?,
surface, thickness})` (rectangle orienté praticable : plancher, pont, rampe si `y2`), `removePlatform(p)`.
Carte : `World/WorldMap.js` (ROADS, PADS, PLACES, REGIONS…).

## 6. Ciel, météo, joueur

`game.env` : `time` (heures 0–24), `day`, `season` (0 printemps … 3 hiver), `clock`, `dateLabel`, `isNight`, `isDay`, `sunDir`,
`setTime(h)`, `advance(heures)`, `setSeason(i)`, champs écrits par la météo : `rain`, `snowfall`, `wetness`, `snowCover`,
`fogAmount`, `temperature`, `wind` {x, z, speed}, `cloudCover`. `game.weather` : `current`, `label`, `set(type, instant, lock)`,
`forecast()`, types clear, fair, cloudy, overcast, mist, fog, drizzle, rain, storm, snow, blizzard ; `weather.roofs.push({x,z,hx,hz,rot,top})`
pour abriter de la pluie. L'heure avance de `config.gameplay.timeScale` secondes de jeu par seconde.

`game.player` : `pos` (pieds, Vector3), `vel`, `yaw`, `pitch`, `speed`, `stance` ('stand'|'crouch'|'prone'), `mode` ('fp'|'tp'),
`eye`, `grounded`, `swimming`, `stamina`, `noise` (0..1), `visibility` (0..1), `surface`, `indoors`, `lampOn`, `binoculars`,
`headPosition(out)`, `forward(out)`, `teleport(x, z, yaw, y)`, `setStance(s)`, `setBinoculars(on)`,
`frozen = true` (plus de déplacement), `driving = véhicule` (le système véhicule pilote alors la caméra lui-même),
`cameraOverride = (camera, rdt) => {}` (cinématique, mode photo), `aimFov` (visée), `fovKick`.

`game.interact.add({ pos (Vector3 ou () => Vector3), radius = 2.3, label (texte ou fonction), action(), hold (secondes),
enabled(), secondaryLabel, secondary(), priority, context: 'foot'|'vehicle'|'any' })` → objet à passer à `remove()`.
L'invite « [E] Ouvrir la porte » est affichée par le HUD.

## 7. Rendu

Matériaux : `MeshStandardMaterial`/`MeshPhysicalMaterial` profitent automatiquement du brouillard, des ombres de nuages, de
l'humidité et de la neige (`Lighting/WorldShading.js`). Intérieur : `material.defines = { WH_INDOOR: 1 }` (ni pluie ni neige).
Lumières : créées une fois, allumées/éteintes par `intensity` (jamais ajoutées/retirées en cours de jeu : recompilation).
Peu de lumières ponctuelles actives à la fois (≤ 8 visibles) ; ombres portées réservées au soleil et, au plus, 1–2 projecteurs.
Modèles : `await game.assets.gltf('models/…glb')` → gltf (`scene`, `animations`) ; `assets.texture(chemin, {srgb, wrap, flipY})`,
`assets.json(chemin)`. Conventions de nommage des nœuds : `docs/CONVENTIONS_ASSETS.md`. Objets nombreux : `InstancedMesh`.
`game.postfx` : `fadeTo(v)`, `blink(action)` (fondu au noir, action, retour), `capture(largeur)` → dataURL, `mask`.
Couches : 0 = monde, 1 = herbe et détails non réfléchis. Caméra : `game.camera` (ordre de rotation YXZ).

## 8. Interface

Tout le DOM vit dans `#ui` (pointer-events désactivés par défaut : les réactiver sur les éléments interactifs).
`UI/Dom.js` : `el(tag, attrs, enfants)`, `clear`, `kbd`, `fmtMoney`, `fmtDist`, `useStyle('styles/x.css')`.
`game.panels.open(id, nœud, {onClose, dim, locked})`, `close(id)`, `toggle(id, build, opts)`, `isOpen(id)`, `any` : Échap ferme
le panneau du dessus (`game.panels.escapeFrame === game.frame` quand il vient de le faire). Classes : `.window`,
`.window-head`, `.window-body`, `.window-foot`, `.btn`, `.btn.primary`, `.kbd`, `h3.section`, `.panel`.
Messages : `game.events.emit('hud:toast', { text, title, kind: ''|'warn'|'good', time })`. `game.hud.extra` : conteneur pour
des éléments de HUD supplémentaires. Charte : vert forêt, noir translucide, blanc cassé, anthracite, orange discret
(variables CSS de `styles/main.css`), icônes fines, pas d'émoticônes, textes en français. Pas de `alert/confirm/prompt`.
Stockage : `localStorage` peut manquer (try/catch) ; les sauvegardes passent par `game.save`.

## 9. Contrats des systèmes de jeu

`game.buildings` : `list`, `anchor(id)` → {pos, yaw, kind, id, building}|null, `spawn(id)` → {pos, yaw}|null,
`isIndoor(x, y, z)`, `roomAt(x, y, z)`, `setDoor(id, ouvert)`, `setLights(groupe, on)`, `state(id)` (tv, feu… allumés ?).

`game.vehicles` : `list`, `current` (conduit par le joueur), `byId(id)`, `nearest(pos, r)`, `enter(v, seat)`, `exit()`.
Véhicule : `id, def, pos, yaw, quat, vel, speed (m/s, signé), speedKmh, rpm, gear, engineOn, fuel, fuelMax, damage (0..1),
dirt (0..1), lights {head: 0|1|2, hazards, blinkL, blinkR}, wipers, awd, handbrake, occupants {driver, passenger, dog},
cargo, refuel(litres) → litres ajoutés, repair(), wash(), teleport(x, z, yaw)`.

`game.wildlife` : `animals`, `species` (table), `near(pos, r, out)`, `raycast(origin, dir, max)` → {animal, point, distance,
zone: 'vital'|'head'|'body'|'limb'}|null, `hit(animal, {zone, energy, from})`, `scare(pos, rayon, intensité)`,
`count(espèce)`, `configure({mode, density, seed})`. Animal : `id, species, def, pos, yaw, speed, state, alive, sex, age,
weight, variant, awareness (0..1), distance (au joueur), visible (dans le champ, non masqué), object`.

`game.dog` : `pos, yaw, state, name, affection (0..100), energy, command(nom)` ('come', 'sit', 'stay', 'follow', 'lie',
'search', 'free', 'car'), `pet()`, `feed()`, `inVehicle`.

`game.inventory` : `has(id)`, `count(id)`, `add(id, n)`, `remove(id, n)`, `items`, `equipped`, `open()`.
`game.economy` : `money`, `add(n, raison)`, `spend(n, raison)` → booléen, `unlimited`. `game.missions` : `active`, `list`,
`start(id)`, `complete(id)`. `game.needs` : `hunger, thirst, fatigue, warmth` (0..1).
`game.audio` : `play(nom, {pos, volume, pitch})`, `resume()` ; il écoute les événements du §3.

`game:new {options}` : `{ mode: 'career'|'free', season (0–3), weather, time, difficulty, unlimitedMoney,
spawn: { mode, density, seed }, slot }`. `game.save` : `save(slot)`, `load(slot)`, `has`, `info`, `list`, `remove`.

## 10. Essais

`node tools/serve.mjs [port]` sert le jeu. `node tools/shot.mjs <sortie.png> "<requête>" [--frames N] [--eval "code"] [--w --h]`
ouvre le jeu dans Chromium sans écran (rendu logiciel : 30–60 s par capture), exécute `--eval` (accès à `window.game`),
avance de N images (`game.tick(1/30)`), capture, et imprime un JSON (`errors`, `tris`, `calls`, `state`). Paramètres d'URL :
`q=<préréglage>` (tres_faible … cinematique), `debug`, `play` (sans menu), `time=h`, `weather=<type>`, `pos=x,z`, `yaw=r`,
`season=n`, `noveg` (sans végétation : chargement rapide), `mods=…`, `only=…`. Un essai utile : agir par l'API ou en
simulant les touches (`game.input.keys.add('KeyW')`), avancer de quelques images, vérifier l'état et l'image.
`--after "code"` s'exécute après les images et avant la capture ; `b=<bâtiment>` place le joueur devant un bâtiment ;
`seed=`, `spawn=`, `density=` règlent la faune.

## 11. Systèmes de jeu ajoutés (modules de `MODULES`, `src/main.js`)

| Système | Ordre | Rôle et points d'entrée |
|---|---|---|
| `game.buildings` | 16 | Chalet, station. `spawn(id)`, `anchor(id)`, `use(id)`, `state(id)`, `setDoor`, `setLights`, `roomAt`, `isIndoor`, `pump`. Émet `ix:use {kind, id, pos, state, shelf}`, `door:open|close`, `light:switch`. |
| `game.vehicles` | 17 | `list`, `current`, `nearest(pos, r)`, `enter(v, seat)`, `exit()`, `camMode`. Véhicule : `pos, yaw, speedKmh, rpm, gear, engineOn, fuel, damage, dirt, lights, refuel(), repair(), wash(), setPart()`. |
| `game.lights` | 18 | Réserve de lumières ponctuelles partagée ; règle `env.artificial` (adaptation de l'œil), avec `env.lampAdapt` et `env.headAdapt`. |
| `game.wildlife` | 22 | `animals`, `species`, `configure`, `spawnHerd`, `near`, `scare`, `raycast`, `hit`, `collect`, `inView(camera, max)`. |
| `game.dog` | 24 | `command(id)`, `pet()`, `feed()`, `whistle()`, `openMenu()` ; états sleep, follow, hold, free, search, toCar, ride. |
| `game.economy` | 100 | `money`, `unlimited`, `canAfford`, `spend(n, libellé)`, `earn`, `ledger`. |
| `game.inventory` | 104 | `items`, `containers`, `worn`, `count/has/add/remove/list/weight`, `container(id)`, `move(de, vers, id, n)`, `use(id)`. |
| `game.needs` | 108 | `hunger, thirst, fatigue`, `consume({…})`, `sleep(jusquà)`. |
| `game.tools` | 112 | `hand` (null, camera, rifle), `equip`, `takePhoto`, `sellPhotos`, `reload`, `fire`, `harvestInfo`, `harvest`, `call`, `photos`, `stats`, `species`. |
| `game.missions` (= `game.phone`) | 116 | `mission`, `objectives()`, `start(id)`, `message(id)`, `messages` ; première scène sur `game:enter {fresh}` ; conséquences des `ix:use`. |
| `game.gamePanels` | 120 | `openInventory`, `openStorage(id)`, `openShop(rayon)`, `openGarage`, `openSleep`, `openComputer`, `openNotices`, `openPhone`, `openMap`, `openJournal`, `openHarvest(animal)`. |
| `game.audio` | 170 | Son synthétisé (WebAudio), démarré au premier clic ; réagit aux événements, volumes de `config.audio`. |

Fiches de données : `src/Data/animals.js` (espèces, modes d'apparition), `vehicles.js`, `buildings.js`, `items.js`, `missions.js`.
Ajouter une espèce : un modèle `assets/models/animals/<nom>.glb` + `.json` (script `tools/blender/build_<nom>.py`) et une entrée dans `SPECIES`.
Oiseau d'eau : `bird: true` dans la fiche (colvert). L'animal apparaît sur le lac, sa décision passe par `_birdDecide`
(nage, barbotage, alerte) et son déplacement par `_birdMove` (altitude `a.fly`, envol groupé `_takeOff`, amerrissage).
Le modèle est posé à la ligne de flottaison (y = 0 = surface de l'eau) ; une variante de plumage se déclare par
`material: '<suffixe>'` dans la variante et un matériau `<espèce>_<suffixe>` dans le fichier.
