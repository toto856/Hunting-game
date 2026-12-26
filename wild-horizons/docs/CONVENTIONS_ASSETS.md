# Conventions des modèles 3D (Blender → jeu)

Le jeu tourne dans le navigateur avec three.js r180 (WebGL2). Les modèles sont fabriqués
par des scripts Blender reproductibles, puis optimisés.

## Outils
- Blender 5.3 est installé comme module Python : `python3 -I tools/blender/<script>.py`
  (`import bpy`). Pas de carte graphique : rendu d'aperçu et cuisson avec **Cycles CPU**
  (4 cœurs — rester à 16–64 échantillons, 960×540 pour les aperçus, débruiteur activé).
- Scripts dans `tools/blender/`, un par modèle ou famille (`build_<nom>.py`), sans chemin absolu
  (chemins relatifs au fichier du script). Chaque script reconstruit tout à partir de zéro.
- Export glTF binaire (`bpy.ops.export_scene.gltf`, format GLB, +Y en haut, modificateurs appliqués,
  `export_extras=True`, sans Draco), puis optimisation :
  `node tools/optimize-glb.mjs brut.glb assets/models/<famille>/<nom>.glb --tex 1024`
  (textures WebP + compression meshopt ; conserve nœuds, squelettes, animations, extras).
- Fichiers intermédiaires (bruts, aperçus PNG, .blend) : dans `tools/.cache/` (ignoré par git), jamais dans `assets/`.

## Unités et axes
- 1 unité = 1 mètre, à l'échelle réelle. Échelle des objets appliquée (1,1,1).
- Dans le jeu : **x = est, y = haut, z = sud**. Dans Blender (Z en haut) : +X = est, +Y = nord.
- Ce qui se déplace (véhicule, animal, personnage) **regarde vers +Z dans le glTF**, soit vers −Y dans
  Blender (convention Blender habituelle), origine au sol, au centre.
- Bâtiments : origine au centre de la parcelle, au niveau du sol fini (y = 0).

## Maillage et matériaux
- Matériaux PBR métal/rugosité (Principled BSDF) : couleur, normale, ORM (occlusion R, rugosité V, métal B).
  Extensions lues par le jeu : clearcoat, emissive_strength, texture_transform, vernis de carrosserie.
  Pas de transmission/volume (trop coûteux) : le verre est un matériau `blend` semi-transparent nommé `glass*`.
- Textures 1024 px (2048 pour une grande surface unique), puissance de deux. Détails fins par
  textures et normales cuites plutôt que par des millions de triangles.
- Occlusion ambiante cuite (canal R de l'ORM, deuxième jeu d'UV inutile : même dépliage).
- Pas de N-gones à l'export, normales lissées avec arêtes vives marquées, pas de faces inversées.
- Nommage des nœuds en minuscules, `snake_case`, anglais technique (voir chaque fiche).
- Aucune marque, aucun logo réel, aucun modèle copié d'un jeu existant : créations originales.

## Vérification obligatoire
- Rendre des aperçus (face, profil, trois-quarts, dessus, intérieur le cas échéant) et **les regarder** ;
  corriger proportions, trous, normales, matériaux jusqu'à un résultat crédible.
- Vérifier le GLB final avec la sortie de `optimize-glb.mjs` (triangles, nœuds, animations, dimensions).
- Écrire à côté du GLB une fiche `<nom>.json` : dimensions, nœuds utiles, pivots, animations, budget.
