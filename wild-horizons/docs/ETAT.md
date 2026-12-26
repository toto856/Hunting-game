# État d'avancement — Wild Horizons

Ce document dit ce qui fonctionne réellement, ce qui est partiel et ce qui n'existe pas encore.
Il suit l'ordre des phases du cahier des charges (`CAHIER_DES_CHARGES.md`, section 51).

Légende : **Fait** = développé et vérifié par un test automatique (jeu lancé dans Chromium sans écran, état contrôlé, parfois image relue) ·
**Fait, non vérifié à l'image** = le code tourne sans erreur mais le rendu n'a pas été contrôlé visuellement ·
**Partiel** · **Absent**.

Limite générale des tests : ils tournent sur un rendu logiciel (SwiftShader), sans carte graphique, sans souris ni clavier réels.
Les performances, le confort des commandes et le son n'ont pas pu être jugés sur une vraie machine.

## Moteur

Unreal Engine 5 n'est pas disponible dans l'environnement de développement : le jeu est écrit pour le navigateur avec
Three.js r180 (WebGL2), un seul moteur, architecture modulaire (`ARCHITECTURE.md`). Les modèles sont construits avec Blender
en ligne de commande (`tools/blender/`), les textures viennent de Poly Haven (CC0), les sons sont synthétisés.

## Phase 1 — Base jouable

| Élément | État |
|---|---|
| Boucle de jeu à pas fixe, états (chargement, menu, jeu, pause) | Fait |
| Entrées clavier/souris, AZERTY ou QWERTY, touches modifiables, manette | Fait (manette non essayée avec un vrai périphérique) |
| Menu principal, nouvelle partie configurable, options, aide, pause | Fait |
| Préréglages de qualité (Très faible → Cinématique, Personnalisé), résolution dynamique | Fait |
| Sauvegardes versionnées par emplacement, sauvegarde rapide, sauvegarde automatique | Fait (stockage du navigateur) |
| Personnage : marche, course, accroupi, allongé, saut, nage, endurance, 1re et 3e personne | Fait — en 3e personne le personnage est un mannequin simple |

## Phase 2 — Première zone (2 km × 2 km)

| Élément | État |
|---|---|
| Relief, lac, rivière, pont, montagne, route goudronnée, route forestière, sentiers | Fait |
| Forêt dense (plusieurs essences, niveaux de détail), herbe, sous-bois | Fait |
| Cycle jour/nuit, lune, étoiles, exposition adaptative | Fait |
| Météo dynamique (éclaircies, couvert, brume, pluie, orage, neige), vent, prévisions | Fait |
| Saisons | Fait |
| Chalet du lac entièrement meublé | Fait |
| Station-service, boutique, atelier | Fait — pas de personnages (caissier, mécanicien) : les achats se font par panneau |
| Les six autres régions de la carte finale (20 km × 20 km) | Absent |

## Phase 3 — Pick-up

| Élément | État |
|---|---|
| Carrosserie, habitacle, benne, moteur sous le capot (modèles Blender, 64 000 à 71 000 triangles par véhicule) | Fait |
| Optiques en profondeur (couronne, parabole, ampoule, glace), feux arrière striés, troisième feu stop | Fait |
| Joints de vitres, gouttières, grille d'auvent, nervures de capot, baguettes, coiffes de ridelles | Fait |
| Lettrages en relief : nom du modèle sur les ailes et le hayon, marquage des flancs de pneus | Fait |
| Textures peintes à la main sur la carrosserie (salissures fines, micro-rayures) | Absent : matériaux unis, occlusion cuite par sommet |
| Portières, capot, hayon animés | Fait, non vérifié à l'image en jeu |
| Conduite : moteur, boîte automatique, propulsion ou 4 roues motrices, suspension, adhérence par surface, collisions | Fait |
| Volant animé, tableau de bord à aiguilles, témoins, compteur kilométrique | Fait |
| Phares (croisement, route), feux arrière, stop, recul, clignotants, détresse, plafonnier | Fait |
| Essuie-glaces, klaxon, radio | Fait, essuie-glaces non vérifiés à l'image |
| Carburant, plein à la pompe (débit au compte), usure, réparation et lavage à l'atelier | Fait |
| Salissure progressive de la carrosserie | Fait, non vérifiée à l'image |
| Caméras habitacle, poursuite, capot, pare-chocs | Fait |
| Benne utilisable comme rangement, chien passager | Fait |
| Boîte manuelle, remorque, autres véhicules (quad, 4×4, bateau…) | Absent |

## Phase 4 — Interactions du chalet

Portes, interrupteurs, lit (sommeil et sauvegarde), réfrigérateur, congélateur, placards et penderie (rangement),
douche, toilettes, évier, cafetière, cuisinière, cheminée, canapé, télévision, radio, ordinateur (portail du parc :
vente des photos, missions, compte, météo), boîte aux lettres, tas de bois, établi, panier du chien : **Fait**.
Fenêtres ouvrantes : non vérifié. Cuisine de plats, lessive, décoration : **Absent**.

## Phase 5 — Faune

| Espèce | État |
|---|---|
| Cerf élaphe (cerf, biche) | Fait — robe et forme issues d'un modèle numérisé libre (CC0), squelette et 13 animations du jeu ; bois séparés, la biche n'en porte pas |
| Sanglier (mâle, laie) | Fait — même procédé (modèle numérisé CC0, 10 animations) |
| Lapin de garenne | Fait — même procédé (6 animations) |
| Écureuil roux | Fait — même procédé ; espèce protégée (photo seulement, amende en cas de tir) ; reste au sol, ne grimpe pas aux arbres |
| Canard colvert (mâle, cane) | Fait — corps numérisé CC0 pour le mâle, robe brune dérivée pour la cane ; les ailes restent celles du modèle construit avec Blender ; vit sur le lac en petits groupes, barbote, s'envole quand on l'approche ; ne marche pas sur la berge |
| Renard roux | Partiel — toujours le modèle construit avec Blender : le modèle numérisé disponible a la queue enroulée contre le corps et n'a pas pu être animé proprement |
| Chevreuil | Partiel — utilise le modèle du cerf réduit et reteinté, pas de modèle propre |

Procédé (`tools/blender/scan_animal.py`) : le modèle numérisé (400 000 triangles, pose naturelle) est recousu, allégé
(6 000 à 15 000 triangles), déplié, sa couleur et son relief recuits en textures 1024, puis déformé vers la pose de repos
du squelette du jeu, dont il reprend les poids et les animations. Relu à l'image dans le jeu : les huit animaux côte à
côte, à l'arrêt ou en train de brouter, sans erreur. Non relu : chaque animation de chaque espèce en mouvement
(course, vol, mort), et le rendu sur une vraie carte graphique.

IA commune : besoins, activité selon l'heure, hardes, vue / ouïe / odorat avec le vent, alerte, fuite, mémoire de la peur,
cris, zones vitales, mort et récupération. Dix modes d'apparition et graine de monde : **Fait**.
Variantes rares, cycle de vie complet, traces et indices au sol : **Absent**.

## Phase 6 — Labrador

Ruby dort au chalet, se réveille au sifflet ou à la caresse. Ordres : au pied, assis, couché, pas bouger, cherche, va jouer,
en voiture. Piste à l'odeur selon le vent, marque l'arrêt, retrouve un animal abattu, monte dans le pick-up, nage,
affection, faim, énergie : **Fait** (suivi, recherche et arrêt testés ; poses debout et assise relues à l'image, les autres animations non).
Modèle : Labrador chocolat issu d'un modèle numérisé libre (CC0), même procédé que la faune ; le collier du premier modèle a disparu.
Meutes, chenil, colliers GPS, autres races : **Absent**.

## Phase 7 — Jeu

| Élément | État |
|---|---|
| Sac à dos (poids), rangements du chalet et de la benne, objets consommables, vêtements à effet | Fait |
| Jumelles, lampe, appeau, neutralisant d'odeur | Fait |
| Appareil photo : visée, zoom, notation du cliché, galerie, vente au parc | Fait |
| Carabine : lunette, balistique (chute, temps de vol), culasse, rechargement, règles de sécurité | Fait — tir refusé en intérieur et près des bâtiments |
| Prélèvement : bracelet obligatoire, amende sinon, venaison / peau / bois, revente | Fait — résultat présenté sobrement, sans violence graphique |
| Missions (5, enchaînées), messages de la garde, objectifs à l'écran | Fait |
| Économie : 15 000 crédits au départ, mode argent illimité, relevé de compte | Fait |
| Boutique (4 rayons et caisse), atelier | Fait |
| Téléphone, carte de la vallée, carnet de terrain | Fait |
| Besoins : faim, soif, fatigue (désactivables) | Fait |
| Première scène : réveil à 6 h 15, brume, harde sur l'autre rive, message de la garde, première mission photo | Fait |
| Son : moteur, pas selon le sol, portes, tir, déclencheur, pluie, vent, oiseaux, cris, chien | Fait par synthèse — jamais écouté sur une vraie machine |
| Compétences, création du personnage, tenues visibles, armes multiples, arc | Absent |

## Phases 8 et 9

Modes battue, chasseurs non joueurs, structures de réserve, remorques, autres modes de jeu, multijoueur, optimisation
sur matériel réel : **Absent**. Le cahier des charges reste la référence pour la suite.

## Ce que les essais automatiques ont réellement exercé

Un scénario complet tourne sans erreur dans le navigateur de test (`tools/shot.mjs`, entrées clavier et souris simulées) :

- **Menu → nouvelle partie** : réveil dans la chambre à 6 h 15, 15 000 crédits, sac de départ, chienne endormie, pick-up devant le chalet, faune en place.
- **Conduite** : montée à bord, démarrage à la clé, 19,5 km/h après 4 s d'accélération, phares, essuie-glaces, freinage, descente (moteur coupé).
- **Plein** : 15 litres servis à la pompe, 24,30 crédits débités.
- **Chasse** : carabine chargée, visée à la lunette, tir à 56 m en zone vitale, animal abattu net ; fiche de prélèvement, bracelet consommé, 24 kg de venaison dans le sac (le reste demande le pick-up).
- **Chienne** : revient au pied depuis 14 m, puis « cherche » : piste un lapin et marque l'arrêt.
- **Canards** : 15 colverts répartis en 3 groupes sur le lac ; au calme ils nagent et barbotent ; approchés à 22 m, les six du groupe s'envolent ensemble (15 m/s, 9 à 20 m de haut), se reposent 310 m plus loin après 27 s ; tir sur l'eau puis en vol : l'oiseau tombe, flotte, peut être prélevé (bracelet petit gibier).
- **Photo** : cliché noté et vendu au parc ; première mission validée.
- **Chalet et station** : chaque interaction ouvre son panneau ou produit son effet (café, douche, lit, réfrigérateur, ordinateur, boutique, atelier…).
- **Sauvegarde** : écriture puis relecture de l'état complet.

- **Paramètres en jeu** : la touche O ouvre les paramètres sans passer par le menu de pause et Retour ramène à la partie ; F6 passe d'un mode graphique au suivant (Performance, Équilibré, Haute qualité, Ultra réaliste), appliqué tout de suite. Les deux touches se réaffectent dans Paramètres → Commandes.
- **Véhicules** : les trois modèles se chargent et s'affichent sans erreur ; portières, capots et hayons s'ouvrent jusqu'au bout (l'abattant du pick-up passe entre les feux, qui restent sur les ailes) ; feux, stops et troisième feu stop s'allument ; montée à bord et vue du poste de conduite relues à l'image (planche de bord, aérateurs, compteurs, plus de jour sur le moteur au pied du pare-brise). Non relu : conduite prolongée, salissure et dégâts sur les nouvelles pièces.

Ce que ces essais ne disent pas : le ressenti des commandes à la main, la fluidité sur une vraie carte graphique, le rendu sonore.

## Défauts connus

- Par brume à l'aube, le contraste est faible : les animaux lointains se détachent mal.
- La carte se dessine à l'ouverture (un court temps de calcul la première fois).
- Les vignettes des photos ne sont pas conservées dans la sauvegarde (la galerie affiche alors « Aperçu indisponible »).
- Pas de personnages non joueurs.
