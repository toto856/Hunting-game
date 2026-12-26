# Wild Horizons — Hunting Experience

Simulation de chasse, d'observation et de conduite en monde ouvert, jouable dans le navigateur.
Première zone : **Black Pine Valley**, 2 km × 2 km (lac, rivière, forêt, relief, chalet, route, station-service).

Moteur : **Three.js r180** (WebGL2), modules ES sans étape de compilation, physique maison.
Modèles construits avec **Blender** (scripts `tools/blender/`), textures CC0 Poly Haven, sons synthétisés.

## Lancer le jeu

```bash
cd wild-horizons
```

```bash
node tools/serve.mjs
```

Puis ouvrir http://localhost:8080 dans Chrome, Edge ou Firefox (ordinateur, carte graphique conseillée).
Aucune dépendance à installer pour jouer : Node ne sert qu'à distribuer les fichiers.

## Commandes (clavier AZERTY par défaut, modifiables dans Options → Commandes)

| À pied | |
|---|---|
| Z Q S D | se déplacer |
| Maj / Ctrl / W / Espace | courir / s'accroupir / s'allonger / sauter |
| E / F | interagir / action secondaire |
| 1 / 2 / 3 / 4 | appareil photo / carabine / mains libres / appeau |
| Clic droit / clic gauche / molette | viser / déclencher / zoom |
| R / B / L / V | recharger / jumelles / lampe / vue 1re–3e personne |
| G / T | rappeler le chien / ordres au chien |
| Tab / P / J / M | sac / téléphone / carnet / carte |
| F3 / F5 / Échap | masquer l'interface / sauvegarde rapide / pause |

| Au volant | |
|---|---|
| Z S Q D | accélérer, freiner (marche arrière à l'arrêt), tourner |
| I / Espace / G | contact / frein à main / 4 roues motrices |
| L / K / A / R / X | feux / essuie-glaces / clignotants / détresse |
| H / F / C | klaxon / radio / caméra (habitacle, poursuite, capot, pare-chocs) |
| E | descendre |

Manettes Xbox et PlayStation reconnues (disposition standard).

## Organisation

```
src/Core        boucle, entrées, configuration, évènements, qualité
src/World       carte, génération du terrain, collisions, requêtes de sol
src/Terrain, Vegetation, Water, Weather, Lighting
src/Buildings   chalet, station, portes, éclairage, interactions
src/Vehicles    pick-up : physique, habitacle, tableau de bord
src/Wildlife    faune, IA, modes d'apparition
src/Dogs        Labrador
src/Gameplay    économie, sac, besoins, outils (photo, carabine), missions
src/UI          menus, HUD, panneaux de jeu
src/Audio       son synthétisé
src/SaveSystem  sauvegardes versionnées
src/Data        fiches : animaux, véhicules, objets, missions, bâtiments
tools/          serveur local, captures de test, scripts Blender, optimisation GLB
docs/           cahier des charges, architecture, conventions, état d'avancement
```

L'état réel de chaque fonctionnalité — ce qui marche, ce qui manque — est tenu dans [`docs/ETAT.md`](docs/ETAT.md).
Le cahier des charges complet est conservé dans [`docs/CAHIER_DES_CHARGES.md`](docs/CAHIER_DES_CHARGES.md).

## Tests

```bash
node tools/shot.mjs /tmp/vue.png "play&q=moyen&time=10" --frames 40
```

Lance le jeu dans Chromium sans écran, capture une image et affiche l'état (erreurs, triangles, appels de dessin).
Paramètres d'URL utiles : `play`, `q=<préréglage>`, `time=<heure>`, `weather=`, `season=`, `pos=x,z`, `b=<bâtiment>`, `seed=`, `noveg`.

## Licences

Code et modèles du dossier `wild-horizons/` : créés pour ce projet. Textures et HDRI : Poly Haven (CC0).
Three.js : licence MIT (`lib/three/LICENSE`).
