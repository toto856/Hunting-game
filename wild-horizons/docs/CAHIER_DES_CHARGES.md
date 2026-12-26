# Wild Horizons — cahier des charges permanent

Ce document reproduit tel quel le cahier des charges fourni au lancement du projet. Il reste la référence :
chaque fonctionnalité est réalisée progressivement, phase par phase (section 51), et l'état réel d'avancement est
tenu dans `ETAT.md`.

---

CRÉATION D'UN JEU VIDÉO DE CHASSE ULTRA-RÉALISTE AAA EN MONDE OUVERT

NOM DU JEU : WILD HORIZONS — HUNTING EXPERIENCE

==================================================
1. VISION GÉNÉRALE DU JEU
==================================================

Crée un véritable jeu vidéo de chasse et d'exploration en monde ouvert 3D, extrêmement réaliste, immersif, vivant et détaillé, avec une qualité visuelle digne des productions AAA modernes.

Le jeu doit s'inspirer du niveau de réalisme graphique et de l'immersion des grandes simulations de chasse comme Hunting Simulator 2 et Hunting Simulator 3, tout en proposant sa propre identité artistique, ses propres cartes, ses propres bâtiments, ses propres modèles 3D et ses propres mécaniques originales.

Le joueur doit avoir l'impression de vivre réellement dans une région sauvage, de posséder une maison, de conduire son véhicule, de préparer ses équipements, de s'occuper de son chien, d'explorer les montagnes, de parcourir les forêts et d'observer les animaux dans leur environnement naturel.

Le jeu doit proposer :

- Un immense monde ouvert entièrement explorable.
- Une caméra à la première personne.
- Une caméra à la troisième personne.
- Des graphismes photoréalistes.
- Des véhicules entièrement pilotables.
- Des maisons entièrement accessibles.
- Des intérieurs extrêmement détaillés.
- Des animaux avec une intelligence artificielle avancée.
- Des chiens de chasse intelligents.
- Un système de météo dynamique.
- Un cycle complet jour et nuit.
- Les quatre saisons.
- Une économie fonctionnelle.
- Des commerces accessibles.
- Des personnages non-joueurs vivants.
- Une personnalisation complète.
- Un système de progression.
- Un système de missions.
- Un mode exploration libre.
- Un mode photographie animalière.
- Un mode multijoueur coopératif.
- Une sauvegarde persistante.
- Un environnement interactif.
- Des animations naturelles.
- Une physique réaliste.
- Une ambiance sonore spatialisée.

L'objectif principal est de créer une expérience lente, contemplative, crédible et spectaculaire, dans laquelle chaque détail participe à l'immersion.

Éviter absolument les graphismes cartoon, les textures simplifiées, les bâtiments vides, les véhicules décoratifs impossibles à conduire, les arbres identiques répétés partout, les animaux robotiques et les environnements artificiels.

==================================================
2. MOTEUR GRAPHIQUE ET TECHNOLOGIES
==================================================

Utiliser de préférence Unreal Engine 5 pour exploiter des technologies de rendu modernes.

Prévoir les technologies suivantes selon les capacités de la plateforme :

- Nanite pour les éléments géométriques compatibles.
- Lumen pour l'illumination globale.
- Virtual Shadow Maps.
- World Partition.
- HLOD.
- Éclairage volumétrique.
- Brouillard volumétrique.
- Matériaux PBR.
- Réflexions dynamiques.
- Occlusion ambiante.
- Ray tracing optionnel.
- Anti-aliasing temporel.
- DLSS, FSR et XeSS lorsque disponibles.
- Streaming progressif des textures.
- Chargement dynamique du monde.
- Simulation physique Chaos.
- Animation procédurale.
- Inverse Kinematics.
- Système de végétation procédurale.
- Système de particules Niagara.

Objectifs graphiques :

- Résolution 1080p, 1440p et 4K.
- Textures 4K sur les objets principaux.
- Textures jusqu'à 8K sur certains éléments particulièrement visibles.
- 60 images par seconde sur une configuration adaptée.
- Distance d'affichage très élevée.
- Montagnes visibles à plusieurs kilomètres.
- Transitions de niveaux de détail progressives.
- Aucun écran de chargement entre deux zones voisines.
- Aucun objet apparaissant brutalement devant le joueur.
- Ombres précises et naturelles.
- Éclairage indirect réaliste.
- Gestion réaliste de l'exposition lumineuse.

Créer plusieurs configurations graphiques :

- Très faible.
- Faible.
- Moyen.
- Élevé.
- Très élevé.
- Ultra.
- Cinématique.
- Personnalisé.

Permettre au joueur de modifier indépendamment la qualité des textures, des ombres, de l'eau, de la végétation, des reflets, des nuages, du brouillard, des particules, des animaux et de la distance d'affichage.

==================================================
3. CARTE PRINCIPALE ET MONDE OUVERT
==================================================

Créer une immense réserve naturelle fictive appelée :

BLACK PINE VALLEY

Une région montagneuse inspirée des paysages du Canada, de l'Amérique du Nord et des grandes forêts européennes.

Dimensions finales visées :

- 20 kilomètres sur 20 kilomètres.
- Environ 400 km² de terrain.
- Plusieurs centaines de kilomètres de routes et de sentiers.
- Des milliers d'hectares de forêt.
- Des zones habitées.
- Des zones totalement sauvages.
- Des reliefs variés.
- Des différences importantes d'altitude.
- Des paysages naturels cohérents.

La carte doit comporter plusieurs régions distinctes.

RÉGION 1 — GREENWOOD FOREST

Une immense forêt profonde composée de :

- Pins.
- Sapins.
- Chênes.
- Bouleaux.
- Érables.
- Hêtres.
- Arbres morts.
- Souches.
- Troncs renversés.
- Fougeraies.
- Champignons.
- Mousses.
- Rochers.
- Petits ruisseaux.
- Clairières.
- Sentiers forestiers.
- Anciennes cabanes.
- Tours d'observation.

La luminosité doit changer lorsque le joueur pénètre dans la forêt. Les rayons du soleil traversent les branches. Des particules de pollen flottent dans l'air. Les feuilles bougent indépendamment selon le vent.

RÉGION 2 — SILVER PEAKS

Une chaîne de montagnes avec :

- Sommets enneigés.
- Falaises rocheuses.
- Vallées profondes.
- Lacs glaciaires.
- Forêts de haute altitude.
- Grottes naturelles.
- Cascades.
- Sentiers escarpés.
- Passages étroits.
- Rochers instables.
- Refuges de montagne.
- Berges gelées.
- Éboulis.
- Plaques de glace.

La température diminue avec l'altitude. La neige devient progressivement plus importante. Le vent devient plus puissant au sommet des montagnes.

RÉGION 3 — BLUEWATER LAKE

Un immense lac entouré de forêts.

Ajouter :

- Pontons en bois.
- Petits ports de pêche.
- Maisons au bord de l'eau.
- Bateaux.
- Barques.
- Canoës.
- Cabines de pêche.
- Plages de galets.
- Roseaux.
- Nénuphars.
- Petites îles.
- Pêcheurs.
- Oiseaux aquatiques.
- Poissons visibles sous l'eau.
- Reflets des montagnes.
- Brume matinale.

RÉGION 4 — GOLDEN MEADOWS

Une grande région agricole comprenant :

- Champs de blé.
- Champs de maïs.
- Prairies.
- Fermes.
- Granges.
- Silos.
- Tracteurs.
- Clôtures.
- Enclos.
- Routes de campagne.
- Petits étangs.
- Moulins.
- Maisons agricoles.
- Animaux domestiques.
- Chemins de terre.

RÉGION 5 — DARK MARSH

Une zone marécageuse avec :

- Eaux peu profondes.
- Sols boueux.
- Arbres immergés.
- Brouillard épais.
- Passerelles en bois.
- Grenouilles.
- Insectes.
- Canards.
- Végétation dense.
- Anciennes cabanes abandonnées.
- Petits canaux.
- Zones inondables.

RÉGION 6 — RED CANYON

Une région plus sèche avec :

- Roches rouges.
- Grandes falaises.
- Canyons.
- Rivières encaissées.
- Arbustes secs.
- Routes poussiéreuses.
- Anciennes exploitations minières.
- Ponts métalliques.
- Tunnels.
- Plateaux rocheux.
- Paysages panoramiques.

RÉGION 7 — PINE CREEK TOWN

Une petite ville américaine entièrement explorable avec :

- Une rue principale.
- Des maisons individuelles.
- Des commerces.
- Une station-service.
- Un garage automobile.
- Une concession automobile.
- Une armurerie.
- Une boutique de vêtements.
- Une animalerie.
- Une clinique vétérinaire.
- Un restaurant.
- Un café.
- Un motel.
- Un poste de garde forestier.
- Une mairie.
- Un supermarché.
- Un bureau de poste.
- Des parkings.
- Une caserne de pompiers.
- Un parc.
- Des lampadaires.
- Des trottoirs.
- Des panneaux routiers.
- Des habitants.

Chaque bâtiment important doit être accessible et posséder un intérieur cohérent avec son utilisation.

==================================================
4. QUALITÉ DU TERRAIN ET DES SOLS
==================================================

Chaque surface du jeu doit posséder ses propres caractéristiques graphiques, physiques et sonores.

Créer des matériaux distincts pour :

- Terre sèche.
- Terre humide.
- Boue.
- Sable.
- Gravier.
- Herbe courte.
- Herbe haute.
- Mousse.
- Feuilles mortes.
- Branches.
- Roche.
- Neige fraîche.
- Neige compacte.
- Glace.
- Asphalte.
- Béton.
- Bois.
- Métal.
- Eau peu profonde.

Les sols doivent réagir au passage du joueur, des animaux et des véhicules.

Exemples :

- Les chaussures laissent des empreintes dans la boue.
- Les pneus creusent des traces dans les chemins meubles.
- L'herbe se couche sous les pieds.
- Les fougères se déplacent lors du passage.
- Les feuilles mortes sont légèrement projetées.
- La neige se compacte.
- Les flaques produisent des éclaboussures.
- La poussière se soulève derrière les véhicules.
- La boue reste collée aux pneus.
- Les traces disparaissent progressivement selon la météo.

Utiliser plusieurs couches de textures pour éviter toute répétition visible.

Ajouter de petits détails au sol :

- Aiguilles de pin.
- Pommes de pin.
- Cailloux.
- Brindilles.
- Racines.
- Petits champignons.
- Herbes sauvages.
- Fleurs.
- Écorces.
- Plumes.
- Empreintes animales.
- Insectes.
- Petites flaques.

==================================================
5. VÉGÉTATION ULTRA-RÉALISTE
==================================================

Créer une végétation extrêmement dense, variée et naturelle.

Chaque espèce d'arbre doit posséder plusieurs variantes :

- Hauteur.
- Largeur.
- Âge.
- Inclinaison.
- Couleur.
- Forme des branches.
- Quantité de feuilles.
- État de santé.
- Présence de mousse.
- Présence de neige.

Les arbres ne doivent jamais être disposés selon une grille visible.

Créer des forêts avec différentes densités, des clairières naturelles, des zones de repousse, des arbres jeunes, des arbres centenaires et des zones où les arbres sont tombés naturellement.

Les branches doivent bouger selon :

- La direction du vent.
- La puissance du vent.
- La hauteur de l'arbre.
- La rigidité des branches.
- La quantité de neige.
- La proximité du joueur.

Les feuilles doivent être légèrement translucides lorsque le soleil passe derrière elles.

Ajouter :

- Des feuilles qui tombent en automne.
- Des gouttes qui ruissellent après la pluie.
- De la neige qui tombe des branches.
- Des branches qui craquent.
- Des oiseaux qui s'envolent.
- Des écureuils qui grimpent aux arbres.
- Des insectes qui volent autour des fleurs.
- Des papillons dans les prairies.
- Des lucioles pendant certaines nuits d'été.

==================================================
6. MÉTÉO DYNAMIQUE ET CLIMAT
==================================================

Créer un système météorologique entièrement dynamique.

Types de météo :

- Grand soleil.
- Ciel légèrement nuageux.
- Ciel couvert.
- Brouillard léger.
- Brouillard épais.
- Bruine.
- Pluie légère.
- Pluie intense.
- Orage.
- Tempête.
- Neige légère.
- Forte neige.
- Blizzard.
- Vent violent.
- Gel matinal.
- Canicule.
- Arc-en-ciel après certaines pluies.

La météo doit évoluer progressivement.

Les nuages doivent se déplacer naturellement et projeter de grandes ombres sur les montagnes, les champs et les forêts.

Lorsqu'il pleut :

- Les vêtements deviennent humides.
- Les routes deviennent réfléchissantes.
- Les gouttes tombent sur les vitres.
- Les essuie-glaces deviennent utiles.
- Des flaques apparaissent.
- Les rivières peuvent légèrement monter.
- Le sol devient boueux.
- Les pneus perdent de l'adhérence.
- Les animaux adaptent leur comportement.
- Le son de la pluie varie selon la surface.
- Les gouttes produisent des cercles dans l'eau.
- L'eau coule depuis les toitures.

Lorsqu'il neige :

- La neige s'accumule progressivement.
- Les arbres deviennent blancs.
- Les toits se recouvrent de neige.
- Les routes deviennent glissantes.
- Les traces de pas restent visibles.
- Les véhicules se couvrent de neige.
- Les vitres peuvent givrer.
- La respiration du joueur devient visible.
- Les sons deviennent plus étouffés.

Pendant les orages :

- Éclairs illuminant temporairement le paysage.
- Tonnerre avec délai selon la distance.
- Vent plus violent.
- Végétation agitée.
- Pluie variable.
- Animaux cherchant des abris.
- Réduction de la visibilité.

==================================================
7. CYCLE JOUR ET NUIT
==================================================

Créer un cycle complet de 24 heures avec une vitesse configurable.

Prévoir plusieurs ambiances lumineuses :

04h00 — Nuit profonde.
05h00 — Premières lumières bleutées.
06h00 — Lever du soleil.
07h00 — Lumière dorée.
09h00 — Matinée lumineuse.
12h00 — Soleil haut.
15h00 — Après-midi.
17h00 — Ombres longues.
19h00 — Coucher du soleil.
20h00 — Crépuscule.
22h00 — Nuit.
00h00 — Minuit.

Les horaires doivent évoluer selon les saisons.

Ajouter :

- Un soleil se déplaçant réellement dans le ciel.
- Une lune avec différentes phases.
- Des étoiles.
- Une voie lactée visible par temps clair.
- Des étoiles filantes occasionnelles.
- Des aurores boréales rares dans les régions adaptées.
- Un éclairage lunaire naturel.
- Une adaptation progressive de la vision à l'obscurité.
- Des lumières intérieures visibles depuis l'extérieur.
- Des lampadaires qui s'allument automatiquement.
- Des phares de véhicules visibles à distance.

==================================================
8. LES QUATRE SAISONS
==================================================

PRINTEMPS

- Fonte progressive de la neige.
- Rivières plus importantes.
- Apparition des fleurs.
- Herbe verte.
- Jeunes feuilles.
- Pluies régulières.
- Naissance de certains animaux.
- Retour de certains oiseaux migrateurs.

ÉTÉ

- Végétation dense.
- Journées longues.
- Températures élevées.
- Insectes.
- Prairies fleuries.
- Poussière sur les chemins.
- Orages de fin de journée.
- Activité touristique plus importante.

AUTOMNE

- Feuilles jaunes, rouges et orange.
- Chute progressive des feuilles.
- Brouillard matinal.
- Pluie plus fréquente.
- Sol humide.
- Champignons.
- Journées plus courtes.
- Changements de comportement animal.

HIVER

- Neige.
- Gel.
- Lacs partiellement gelés.
- Routes difficiles.
- Arbres sans feuilles.
- Respiration visible.
- Journées courtes.
- Animaux avec leur pelage hivernal.
- Nécessité de porter des vêtements chauds.

Le passage entre les saisons doit être progressif et visible dans l'ensemble du monde.

==================================================
9. PERSONNAGE PRINCIPAL
==================================================

Créer un personnage humain réaliste avec un système complet de création.

Personnalisation :

- Morphologie.
- Taille.
- Corpulence.
- Visage.
- Couleur de peau.
- Coiffure.
- Couleur des cheveux.
- Barbe.
- Moustache.
- Sourcils.
- Couleur des yeux.
- Cicatrices.
- Taches de rousseur.
- Âge apparent.
- Voix.

Le personnage doit posséder un corps complet visible à la première personne.

Lorsque le joueur regarde vers le bas, il doit voir :

- Ses jambes.
- Ses chaussures.
- Son pantalon.
- Ses mains.
- Ses bras.
- Sa veste.
- Ses équipements.
- Son ombre.

Animations à prévoir :

- Marche lente.
- Marche normale.
- Course.
- Sprint.
- Accroupissement.
- Déplacement accroupi.
- Position allongée.
- Escalade légère.
- Franchissement d'obstacles.
- Passage au-dessus d'une clôture.
- Montée d'une échelle.
- Ouverture d'une porte.
- Entrée dans un véhicule.
- Sortie d'un véhicule.
- Ouverture d'un coffre.
- Utilisation d'un téléphone.
- Consultation d'une carte.
- Utilisation de jumelles.
- Prise de nourriture.
- Consommation d'eau.
- Installation d'une tente.
- Allumage d'une cheminée.
- Assise sur une chaise.
- Sommeil dans un lit.
- Interaction avec un chien.

Les animations doivent utiliser des transitions fluides, une bonne gestion des appuis et un placement réaliste des pieds sur les terrains irréguliers.

==================================================
10. VÊTEMENTS ET ÉQUIPEMENTS
==================================================

Créer un système de vêtements entièrement personnalisable.

TÊTE

- Casquettes.
- Bonnets.
- Chapeaux.
- Cagoules.
- Cache-cou.
- Casques de protection adaptés.
- Lampes frontales.
- Lunettes de soleil.

HAUT DU CORPS

- T-shirts.
- Chemises.
- Pulls.
- Polaires.
- Vestes.
- Vestes imperméables.
- Doudounes.
- Parkas.
- Gilets.
- Vestes de camouflage.
- Tenues orange haute visibilité.

BAS DU CORPS

- Jeans.
- Pantalons cargo.
- Pantalons de randonnée.
- Pantalons imperméables.
- Pantalons thermiques.
- Pantalons de camouflage.

PIEDS

- Bottes en caoutchouc.
- Chaussures de randonnée.
- Bottes de neige.
- Bottes en cuir.
- Chaussures légères.
- Guêtres.

ACCESSOIRES

- Gants.
- Montres.
- Ceintures.
- Sacs à dos.
- Sacoches.
- Gourdes.
- Boussoles.
- GPS.
- Radios.
- Jumelles.
- Appareils photo.

Chaque vêtement possède des caractéristiques :

- Poids.
- Protection thermique.
- Imperméabilité.
- Résistance.
- Encombrement.
- Bruit produit.
- Capacité de rangement.
- État d'usure.
- Niveau d'humidité.

Les vêtements peuvent devenir sales, mouillés, boueux ou enneigés.

==================================================
11. SYSTÈME DE SURVIE ET DE BESOINS
==================================================

Prévoir un système de survie configurable et désactivable.

Caractéristiques du joueur :

- Santé.
- Endurance.
- Fatigue.
- Faim.
- Soif.
- Température corporelle.
- Humidité.
- Poids transporté.
- Qualité du sommeil.

Le joueur peut :

- Dormir.
- Se reposer.
- Boire.
- Manger.
- Préparer un repas.
- Faire un café.
- Se réchauffer devant une cheminée.
- Changer de vêtements.
- Utiliser une trousse de premiers secours.
- Installer un campement.
- S'abriter dans son véhicule.
- Prendre une douche à son domicile.

Éviter les jauges qui diminuent trop rapidement.

Le système doit renforcer l'immersion et rester configurable pour permettre une expérience plus détendue.

==================================================
12. MAISON PRINCIPALE DU JOUEUR
==================================================

Créer une grande maison de chasse entièrement accessible, située dans une clairière au bord d'un lac, entourée de montagnes et de forêts.

Style architectural :

- Chalet nord-américain haut de gamme.
- Structure en bois massif.
- Fondations en pierre.
- Grandes baies vitrées.
- Toiture inclinée.
- Cheminée en pierre.
- Terrasse extérieure.
- Balcon.
- Éclairage chaleureux.
- Garage double.
- Sous-sol.
- Étage.
- Jardin.
- Ponton privé.
- Chenil.
- Atelier.

La maison doit posséder de véritables dimensions cohérentes et être entièrement meublée.

EXTÉRIEUR

Ajouter :

- Une allée en gravier.
- Une boîte aux lettres.
- Un portail.
- Une clôture.
- Des luminaires extérieurs.
- Une sonnette.
- Des gouttières.
- Des descentes d'eau.
- Des piles de bois.
- Une hache décorative dans une souche.
- Un barbecue.
- Une table extérieure.
- Des chaises.
- Des fauteuils.
- Un hamac.
- Un foyer extérieur.
- Des pots de fleurs.
- Des outils de jardinage.
- Un abri à bois.
- Des traces de pneus.
- Un chemin jusqu'au lac.
- Un petit hangar.
- Un bateau amarré.

ENTRÉE DE LA MAISON

Créer :

- Une porte principale ouvrable.
- Une serrure.
- Un paillasson.
- Un porte-manteau.
- Un banc.
- Un meuble à chaussures.
- Des bottes.
- Des vestes suspendues.
- Un miroir.
- Un interrupteur.
- Des cadres photographiques.
- Un rangement pour les clés.
- Une lampe murale.

SALON

Créer un salon extrêmement chaleureux avec :

- Un grand canapé en cuir.
- Deux fauteuils.
- Une table basse en bois massif.
- Un tapis.
- Une cheminée fonctionnelle.
- Du bois à proximité.
- Une télévision fonctionnelle.
- Une télécommande.
- Une bibliothèque.
- Des livres.
- Des magazines de nature.
- Des plantes.
- Des rideaux.
- Des lampes.
- Une horloge fonctionnelle.
- Des photographies.
- Des trophées.
- Une radio.
- Des tasses.
- Des couvertures.
- Des coussins.
- Des objets personnels.

La cheminée doit produire :

- Des flammes réalistes.
- Des braises.
- Des étincelles.
- Une lumière dynamique.
- Des sons de crépitement.
- De la chaleur.
- Une fumée extérieure visible.

CUISINE

Créer une cuisine complète avec :

- Réfrigérateur ouvrable.
- Congélateur.
- Four.
- Plaques de cuisson.
- Micro-ondes.
- Évier.
- Robinet fonctionnel.
- Lave-vaisselle.
- Machine à café.
- Grille-pain.
- Placards.
- Tiroirs.
- Assiettes.
- Verres.
- Couverts.
- Casseroles.
- Poêles.
- Planche à découper.
- Fruits.
- Pain.
- Conserves.
- Bouteilles.
- Épices.
- Poubelle.
- Table de cuisine.
- Chaises.

Permettre au joueur de préparer des repas, boire un café, ranger des aliments et remplir sa gourde.

SALLE À MANGER

- Grande table en bois.
- Six à huit chaises.
- Suspension lumineuse.
- Vaisselle.
- Buffet.
- Décorations.
- Fenêtres donnant sur le lac.

CHAMBRE PRINCIPALE

- Grand lit double.
- Draps réalistes.
- Couette.
- Oreillers.
- Tables de nuit.
- Réveil fonctionnel.
- Lampes de chevet.
- Dressing.
- Armoires ouvrables.
- Tiroirs.
- Miroir.
- Rideaux.
- Télévision.
- Balcon.
- Vue sur les montagnes.

Le joueur peut choisir son heure de réveil et dormir jusqu'à l'heure souhaitée.

SALLE DE BAIN

- Douche.
- Baignoire.
- Toilettes.
- Lavabo.
- Miroir.
- Serviettes.
- Produits d'hygiène.
- Tapis.
- Placards.
- Éclairage.
- Buée sur le miroir après une douche.

BUREAU

- Bureau en bois.
- Chaise.
- Ordinateur fonctionnel.
- Écran.
- Clavier.
- Souris.
- Lampe.
- Carnets.
- Stylos.
- Cartes de la région.
- Documents.
- Étagères.
- Appareil photo.
- Chargeurs.

L'ordinateur permet de :

- Consulter les missions.
- Acheter des équipements.
- Consulter la météo.
- Gérer les finances.
- Commander des véhicules.
- Consulter les photographies.
- Gérer les propriétés.
- Consulter les statistiques.

SALLE D'ÉQUIPEMENT

Créer une pièce sécurisée comprenant :

- Des armoires verrouillables.
- Des rangements.
- Des casiers.
- Des supports muraux.
- Une table de préparation.
- Des étagères.
- Des boîtes de rangement.
- Des accessoires.
- Des sacs.
- Des vêtements.
- Des jumelles.
- Des équipements de photographie.
- Des outils d'entretien.

SALLE DES TROPHÉES

Créer une grande pièce personnalisable avec :

- Murs en bois.
- Éclairage directionnel.
- Socles.
- Vitrines.
- Plaques personnalisées.
- Trophées.
- Bois de cervidés.
- Photographies encadrées.
- Récompenses.
- Médailles.
- Cartes des réserves.
- Statistiques de collection.

Permettre de choisir la disposition, l'éclairage, les matériaux et les objets exposés.

SOUS-SOL

- Cave.
- Réserves alimentaires.
- Congélateurs.
- Étagères.
- Buanderie.
- Machine à laver.
- Sèche-linge.
- Chaudière.
- Tableau électrique.
- Atelier.
- Espace de stockage.

Toutes les pièces doivent posséder des sons différents selon leur taille et leurs matériaux.

==================================================
13. GARAGE ET ATELIER
==================================================

Créer un garage réaliste pouvant accueillir deux à quatre véhicules.

Ajouter :

- Portes de garage électriques.
- Télécommandes.
- Éclairage fluorescent.
- Établi.
- Boîtes à outils.
- Clés.
- Tournevis.
- Visserie.
- Compresseur.
- Cric.
- Roues de secours.
- Pneus.
- Bidons.
- Étagères.
- Chiffons.
- Produits de nettoyage.
- Tuyau d'arrosage.
- Nettoyeur haute pression.
- Chargeur de batterie.
- Rangements.
- Traces d'huile.
- Sol en béton.
- Calendrier mural.
- Radio d'atelier.

Fonctionnalités :

- Laver son véhicule.
- Réparer les dégâts.
- Changer les pneus.
- Modifier la carrosserie.
- Modifier la couleur.
- Installer des accessoires.
- Faire le plein depuis une réserve adaptée.
- Ranger du matériel.
- Attacher une remorque.
- Consulter l'état mécanique.

==================================================
14. AUTRES MAISONS ET PROPRIÉTÉS
==================================================

Permettre au joueur d'acheter plusieurs propriétés.

PROPRIÉTÉ 1 — PETITE CABANE FORESTIÈRE

- Une pièce principale.
- Un lit.
- Un poêle à bois.
- Une petite cuisine.
- Une table.
- Une terrasse.
- Un espace de stockage.
- Un abri extérieur.

PROPRIÉTÉ 2 — MAISON DE CAMPAGNE

- Deux chambres.
- Une cuisine.
- Un salon.
- Une salle de bain.
- Un garage.
- Un jardin.
- Une petite grange.

PROPRIÉTÉ 3 — CHALET DE MONTAGNE

- Grandes fenêtres.
- Cheminée.
- Balcon.
- Trois chambres.
- Terrasse panoramique.
- Garage.
- Sauna.
- Local à équipements.

PROPRIÉTÉ 4 — MAISON AU BORD DU LAC

- Ponton privé.
- Hangar à bateau.
- Terrasse.
- Cuisine moderne.
- Deux étages.
- Vue panoramique.
- Espace de pêche.

PROPRIÉTÉ 5 — GRAND DOMAINE

- Grande maison principale.
- Plusieurs chambres.
- Dépendances.
- Garages multiples.
- Chenils.
- Terrain privé.
- Forêt.
- Étang.
- Grange.
- Atelier.
- Grande salle des trophées.

Chaque propriété doit être personnalisable.

Permettre de changer :

- Les meubles.
- Les peintures.
- Les sols.
- Les tapis.
- Les luminaires.
- Les décorations.
- Les rideaux.
- Les équipements.
- Les clôtures.
- Les portes.
- Les couleurs extérieures.
- L'aménagement du jardin.

==================================================
15. VÉHICULES ULTRA-DÉTAILLÉS
==================================================

Créer une véritable collection de véhicules originaux et entièrement pilotables avec des modèles extérieurs et intérieurs de haute qualité.

Les véhicules doivent posséder une identité propre, des marques fictives et des designs originaux.

CATÉGORIE 1 — PICK-UP

- NorthPeak Ranger 2500.
- TimberWolf XT.
- IronTrail V8.
- Mountain Ridge HD.
- Frontier Expedition.

Caractéristiques :

- Deux ou quatre portes.
- Cabine simple ou double.
- Grande benne arrière.
- Transmission intégrale.
- Suspension adaptée aux chemins.
- Crochet d'attelage.
- Coffres de rangement.
- Pneus tout-terrain.
- Différentes motorisations.

CATÉGORIE 2 — 4X4

- WildRock Defender.
- Alpine Explorer.
- Forest King.
- Summit Trail.
- TerraCross.

Ajouter des modèles :

- Courts.
- Longs.
- Anciens.
- Modernes.
- Utilitaires.
- Haut de gamme.

CATÉGORIE 3 — SUV

- SUV familial.
- SUV de luxe.
- SUV compact.
- SUV hybride.
- SUV électrique.
- SUV tout-terrain.

CATÉGORIE 4 — QUADS

- Quad utilitaire.
- Quad sportif.
- Quad tout-terrain.
- Quad avec coffre.
- Quad avec remorque.

CATÉGORIE 5 — BUGGYS ET SSV

- Buggy deux places.
- Buggy quatre places.
- SSV utilitaire.
- SSV avec benne.
- SSV fermé pour l'hiver.

CATÉGORIE 6 — AUTRES VÉHICULES

- Moto tout-terrain.
- Vélo électrique.
- VTT.
- Motoneige.
- Camionnette.
- Camping-car.
- Tracteur.
- Petit camion utilitaire.

CATÉGORIE 7 — EMBARCATIONS

- Barque.
- Bateau à moteur.
- Canoë.
- Kayak.
- Bateau de pêche.
- Bateau pneumatique.

==================================================
16. MODÉLISATION EXTÉRIEURE DES VOITURES
==================================================

Chaque véhicule doit posséder :

- Une carrosserie extrêmement détaillée.
- Une peinture multicouche.
- Des reflets réalistes.
- Des joints de carrosserie.
- Des poignées de portes.
- Des charnières.
- Des serrures.
- Des vitres transparentes.
- Des rétroviseurs fonctionnels.
- Des essuie-glaces.
- Des phares.
- Des clignotants.
- Des feux de position.
- Des feux de recul.
- Des feux de freinage.
- Des antibrouillards.
- Une plaque d'immatriculation.
- Une calandre.
- Des grilles d'aération.
- Des passages de roues.
- Des jantes.
- Des écrous.
- Des disques de frein.
- Des étriers.
- Des amortisseurs.
- Des ressorts.
- Un arbre de transmission visible lorsque pertinent.
- Un châssis.
- Un échappement.
- Un réservoir.
- Une antenne.
- Des marchepieds.
- Des protections inférieures.

Toutes les portes doivent pouvoir être ouvertes indépendamment.

Permettre également d'ouvrir :

- Le capot.
- Le coffre.
- La benne.
- La trappe à carburant.
- La boîte à gants.
- Les rangements intérieurs.

Les véhicules doivent progressivement se salir selon les terrains parcourus.

Ajouter :

- Boue sur les pneus.
- Projections sur les portières.
- Poussière sur la carrosserie.
- Insectes sur le pare-brise.
- Gouttes de pluie.
- Neige sur le toit.
- Givre sur les vitres.
- Rayures.
- Bosses.
- Dégâts visuels progressifs.

==================================================
17. INTÉRIEUR COMPLET DES VOITURES
==================================================

Chaque véhicule doit posséder un intérieur intégralement modélisé et utilisable en vue première personne.

Ajouter :

- Volant.
- Logo de marque fictive.
- Compteur de vitesse.
- Compte-tours.
- Jauge de carburant.
- Température moteur.
- Kilométrage.
- Voyants lumineux.
- Écran multimédia.
- GPS fonctionnel.
- Radio.
- Commandes de climatisation.
- Chauffage.
- Aérateurs.
- Boutons.
- Commutateurs.
- Levier de vitesse.
- Sélecteur de transmission.
- Frein à main.
- Pédales.
- Sièges.
- Appuie-têtes.
- Ceintures.
- Accoudoirs.
- Porte-gobelets.
- Vide-poches.
- Pare-soleil.
- Rétroviseur central.
- Plafonnier.
- Poignées intérieures.
- Boutons de vitres électriques.
- Haut-parleurs.
- Tapis de sol.
- Coutures des sièges.
- Surfaces en cuir, tissu, plastique et métal.
- Prises USB.
- Compartiments de rangement.

Le tableau de bord doit être entièrement animé.

Le volant tourne avec les roues.

Les mains du personnage suivent le volant.

Les pieds bougent sur les pédales.

Le personnage manipule le levier de vitesse.

Les aiguilles évoluent en temps réel.

Les écrans affichent les informations du véhicule.

Les rétroviseurs montrent réellement l'environnement lorsque les performances le permettent.

La caméra intérieure doit réagir légèrement :

- Aux accélérations.
- Aux freinages.
- Aux bosses.
- Aux changements de vitesse.
- Aux virages.
- Aux vibrations du moteur.

Permettre de regarder librement autour de soi dans l'habitacle.

==================================================
18. PHYSIQUE ET CONDUITE DES VÉHICULES
==================================================

Créer une simulation de conduite crédible.

Chaque roue doit gérer indépendamment :

- Le contact au sol.
- L'adhérence.
- La compression.
- Le débattement de suspension.
- Le glissement.
- Le freinage.
- La rotation.
- L'enfoncement dans les terrains meubles.

Simuler :

- Le poids du véhicule.
- Le centre de gravité.
- Le transfert de masse.
- Le couple moteur.
- Les rapports de vitesse.
- La perte d'adhérence.
- Les montées difficiles.
- Les descentes.
- Les ornières.
- Les dérapages.
- Les passages dans l'eau.
- Les terrains rocheux.
- Les chemins boueux.
- Le frein moteur.
- La consommation de carburant.
- L'usure mécanique configurable.

Permettre au joueur de :

- Démarrer le moteur.
- Couper le moteur.
- Klaxonner.
- Allumer les phares.
- Utiliser les clignotants.
- Activer les feux de détresse.
- Activer les essuie-glaces.
- Ouvrir les fenêtres.
- Utiliser la radio.
- Activer le chauffage.
- Changer de caméra.
- Activer le mode quatre roues motrices.
- Choisir une boîte automatique ou manuelle.
- Utiliser une caméra de recul.
- Atteler une remorque.
- Charger du matériel.
- Transporter son chien.

Créer des sons différents pour chaque motorisation.

Les véhicules produisent du bruit susceptible de déranger les animaux à proximité.

==================================================
19. PERSONNALISATION DES VÉHICULES
==================================================

Permettre l'achat et l'installation de :

- Peintures.
- Couleurs métallisées.
- Couleurs mates.
- Couleurs satinées.
- Motifs de camouflage.
- Jantes.
- Pneus routiers.
- Pneus tout-terrain.
- Pneus boue.
- Pneus neige.
- Suspensions.
- Pare-chocs.
- Protections.
- Galeries de toit.
- Coffres de toit.
- Rampes lumineuses.
- Projecteurs.
- Marchepieds.
- Treuils.
- Snorkels.
- Attelages.
- Arceaux.
- Couvre-bennes.
- Cellules de camping.
- Supports de rangement.
- Caisses de transport pour chiens.
- Remorques.
- Plaques personnalisées.
- Selleries.
- Accessoires intérieurs.

Les modifications doivent avoir un impact visible et, lorsque pertinent, un impact sur le poids, la consommation et les capacités du véhicule.

==================================================
20. STATION-SERVICE
==================================================

Créer plusieurs stations-service accessibles.

Extérieur :

- Pompes à carburant.
- Écrans numériques.
- Tuyaux.
- Pistolets de distribution.
- Panneaux de prix.
- Éclairage nocturne.
- Parking.
- Bornes de recharge.
- Station de gonflage.
- Station de lavage.
- Poubelles.
- Distributeurs automatiques.

Intérieur :

- Comptoir.
- Caisse.
- Employé.
- Rayons.
- Boissons.
- Nourriture.
- Café.
- Journaux.
- Accessoires automobiles.
- Produits d'entretien.
- Toilettes.

Le joueur peut sortir de sa voiture, ouvrir la trappe à carburant, sélectionner une pompe, effectuer le plein, payer et reprendre la route.

==================================================
21. ANIMAUX SAUVAGES
==================================================

Créer un écosystème vivant avec des espèces réparties dans des réserves adaptées à leur habitat.

GRANDS MAMMIFÈRES

- Cerf élaphe.
- Cerf de Virginie.
- Cerf mulet.
- Chevreuil.
- Daim.
- Élan.
- Wapiti.
- Caribou.
- Sanglier.
- Mouflon.
- Chamois.
- Bouquetin.
- Bison.

PRÉDATEURS

- Ours brun.
- Ours noir.
- Loup.
- Renard.
- Coyote.
- Lynx.
- Puma.

PETITS MAMMIFÈRES

- Lapin.
- Lièvre.
- Écureuil.
- Marmotte.
- Castor.
- Blaireau.
- Raton laveur.
- Loutre.
- Hérisson.

OISEAUX

- Canard.
- Oie.
- Faisan.
- Perdrix.
- Dindon sauvage.
- Corbeau.
- Aigle.
- Faucon.
- Hibou.
- Chouette.
- Pigeon.
- Héron.
- Pic-vert.
- Petits oiseaux forestiers.

AUTRES ANIMAUX

- Grenouilles.
- Serpents.
- Lézards.
- Poissons.
- Papillons.
- Abeilles.
- Libellules.
- Moustiques.
- Fourmis.

Toutes les espèces ne sont pas chassables.

Créer des espèces protégées, des animaux uniquement observables et des règles spécifiques à chaque réserve.

==================================================
22. MODÉLISATION DES ANIMAUX
==================================================

Chaque animal doit posséder :

- Une anatomie crédible.
- Une morphologie adaptée.
- Un squelette d'animation complet.
- Des muscles visibles sous la peau.
- Un pelage réaliste.
- Des poils de différentes longueurs.
- Des yeux humides et réfléchissants.
- Des oreilles mobiles.
- Des narines animées.
- Une respiration visible.
- Des mouvements de queue.
- Des paupières.
- Une bouche animée.
- Des sabots ou des pattes détaillés.
- Des variations individuelles.
- Des différences selon l'âge.
- Des différences selon le sexe.
- Des variations saisonnières du pelage.

Chaque individu possède ses propres données :

- Identifiant unique.
- Espèce.
- Âge.
- Sexe.
- Taille.
- Poids.
- Apparence.
- État de santé.
- Niveau de vigilance.
- Territoire.
- Groupe social.
- Historique de déplacements.

Prévoir des variations rares de coloration lorsque cela correspond à l'espèce.

Les bois des cervidés doivent présenter différentes formes, tailles et asymétries.

==================================================
23. INTELLIGENCE ARTIFICIELLE ANIMALE
==================================================

Les animaux doivent vivre indépendamment du joueur.

Ils doivent pouvoir :

- Dormir.
- Se réveiller.
- Marcher.
- Courir.
- Trottiner.
- Brouter.
- Boire.
- Chercher de la nourriture.
- Se reposer.
- Se protéger de la pluie.
- Rejoindre leur groupe.
- Communiquer.
- Se déplacer en troupeau.
- Traverser une rivière.
- Éviter les routes fréquentées.
- Réagir aux véhicules.
- Réagir aux prédateurs.
- Explorer leur territoire.
- Modifier leurs habitudes selon les saisons.

Créer un système de perception comprenant :

- Vision.
- Audition.
- Odorat.
- Mémoire.
- Niveau de stress.
- Curiosité.
- Vigilance.

Le comportement doit varier selon :

- L'espèce.
- La personnalité individuelle.
- L'âge.
- La météo.
- La température.
- L'heure.
- La saison.
- La présence humaine.
- Les perturbations récentes.

Les animaux doivent utiliser des comportements collectifs crédibles.

Un troupeau ne doit jamais se déplacer comme un seul bloc parfaitement synchronisé.

Chaque animal doit posséder son propre rythme et ses propres réactions.

Créer différents états comportementaux :

- Calme.
- Repos.
- Alimentation.
- Observation.
- Curiosité.
- Méfiance.
- Alerte.
- Fuite.
- Recherche d'un abri.
- Retour progressif au calme.

Les animaux ne doivent jamais apparaître directement devant le joueur sans justification.

Leur population doit être persistante et simulée à différentes fréquences selon la distance.

==================================================
24. ANIMATIONS ANIMALES
==================================================

Créer des animations extrêmement naturelles.

Exemples pour un cerf :

- Baisser la tête pour manger.
- Relever la tête.
- Bouger les oreilles indépendamment.
- Cligner des yeux.
- Observer les alentours.
- Renifler l'air.
- Secouer la tête.
- Bouger la queue.
- Se gratter.
- Se coucher.
- Se relever.
- Marcher lentement.
- Trottiner.
- Galoper.
- Franchir un obstacle.
- Traverser un ruisseau.
- Interagir avec un autre individu.

Les pieds doivent correctement suivre le relief.

Les animaux doivent éviter de glisser sur le sol, traverser les arbres ou flotter au-dessus des rochers.

Le pelage doit réagir légèrement au vent et à l'humidité.

==================================================
25. CHIENS DE CHASSE ET COMPAGNONS
==================================================

Créer un système complet de compagnons canins.

Races disponibles :

- Labrador Retriever.
- Golden Retriever.
- Beagle.
- Braque allemand.
- Épagneul breton.
- Setter anglais.
- Springer Spaniel.
- Teckel.
- Chien de Saint-Hubert.
- Berger allemand.
- Border Collie.

Chaque chien possède :

- Un nom personnalisable.
- Un âge.
- Une couleur.
- Un poids.
- Une taille.
- Une personnalité.
- Un niveau d'énergie.
- Une relation avec le joueur.
- Un niveau d'obéissance.
- Des compétences.
- Des besoins.
- Un niveau de fatigue.

Interactions :

- Caresser.
- Nourrir.
- Donner de l'eau.
- Brosser.
- Laver.
- Jouer.
- Lancer une balle.
- Promener en laisse.
- Faire monter dans le véhicule.
- Faire descendre du véhicule.
- Faire entrer dans la maison.
- Faire dormir dans son panier.
- Entraîner.
- Récompenser.

Commandes :

- Viens.
- Assis.
- Couché.
- Reste.
- Au pied.
- Cherche.
- Rapporte.
- Attends.
- Retourne au véhicule.

Le chien doit avoir des animations naturelles :

- Remuer la queue.
- Haleter.
- Aboyer.
- Renifler.
- Se secouer après avoir nagé.
- Courir.
- Sauter.
- Boire.
- Dormir.
- Regarder son propriétaire.
- Poser sa tête sur le joueur.
- Se rouler dans l'herbe.
- Regarder par la fenêtre d'une voiture.

Créer une véritable relation affective et progressive entre le joueur et son chien.

==================================================
26. SYSTÈME DE CHASSE
==================================================

Créer une simulation de chasse virtuelle responsable et configurable.

Le jeu doit mettre l'accent sur :

- L'observation.
- La patience.
- L'exploration.
- La connaissance des espèces.
- L'identification des animaux.
- Le respect des règles de la réserve.
- La gestion des populations.
- La protection de la nature.
- La progression du personnage.

Ajouter des indices environnementaux :

- Empreintes.
- Herbes couchées.
- Branches déplacées.
- Traces dans la neige.
- Poils.
- Plumes.
- Marques sur les arbres.
- Zones de repos.
- Points d'eau.
- Sons d'animaux.

Créer un carnet naturaliste permettant d'enregistrer :

- Les espèces rencontrées.
- Les photographies.
- Les observations.
- Les horaires.
- Les lieux.
- Les caractéristiques individuelles.
- Les découvertes.
- Les statistiques.

Prévoir plusieurs niveaux de difficulté.

MODE DÉBUTANT

- Indices facilement visibles.
- Interface assistée.
- Identification simplifiée.
- Tutoriels.
- Carte détaillée.

MODE NORMAL

- Assistance modérée.
- Comportements naturels.
- Gestion progressive des équipements.

MODE SIMULATION

- Interface minimale.
- Navigation manuelle.
- Météo exigeante.
- Identification visuelle.
- Aucun marqueur artificiel permanent.
- Gestion avancée des ressources.

Ajouter une représentation sobre des résultats de chasse, sans violence graphique excessive.

==================================================
27. ARMES ET MATÉRIEL VIRTUEL
==================================================

Créer un catalogue d'équipements virtuels originaux.

Catégories :

- Carabines de chasse.
- Fusils de chasse.
- Arcs.
- Arbalètes.
- Équipements d'observation.
- Équipements photographiques.

Chaque équipement doit être modélisé avec :

- Des matériaux réalistes.
- Du bois.
- Du métal.
- Des polymères.
- Des surfaces mates.
- Des reflets.
- Des gravures fictives.
- Des vis.
- Des détails mécaniques visuels.
- Des traces d'usure.
- Des variations de couleur.

Animations :

- Prise en main.
- Inspection.
- Rangement.
- Sortie du sac.
- Changement d'équipement.
- Utilisation.
- Entretien visuel.
- Manipulations adaptées à chaque catégorie.

Créer une simulation de jeu cohérente comprenant :

- Une sensation de poids.
- Une inertie visuelle.
- Une stabilité variable.
- Un recul visuel adapté.
- Une simulation abstraite des projectiles.
- Des effets sonores spatialisés.
- Des réactions environnementales.
- Une gestion de l'usure.

Ajouter des accessoires virtuels :

- Optiques.
- Housses.
- Bretelles.
- Étuis.
- Rangements.
- Supports.
- Éléments esthétiques.

Les valeurs de performance doivent être équilibrées pour le gameplay.

==================================================
28. JUMELLES ET APPAREILS PHOTO
==================================================

Créer des jumelles avec :

- Zoom progressif.
- Mise au point.
- Effets optiques réalistes.
- Reflets sur les lentilles.
- Légère respiration de la caméra.
- Affichage optionnel des distances.
- Identification des espèces.
- Animation de prise en main.

Créer un appareil photo complet avec :

- Plusieurs objectifs.
- Zoom.
- Mise au point manuelle.
- Mise au point automatique.
- Ouverture.
- Vitesse d'obturation.
- Sensibilité ISO.
- Profondeur de champ.
- Mode rafale.
- Galerie.
- Album.
- Concours photographiques.

Permettre de vendre les meilleures photographies dans l'économie virtuelle du jeu.

Permettre également de les imprimer virtuellement et de les afficher dans les maisons.

==================================================
29. CAMPING ET VIE EN PLEINE NATURE
==================================================

Permettre au joueur de transporter et installer :

- Une tente.
- Un sac de couchage.
- Un tapis de sol.
- Une chaise pliante.
- Une table pliante.
- Un réchaud.
- Une glacière.
- Une lanterne.
- Une lampe.
- Un hamac.
- Une bâche.
- Une petite radio.
- Une batterie portable.

Créer plusieurs types de campements.

- Campement léger.
- Campement confortable.
- Campement permanent.
- Camping-car.
- Tente de toit sur véhicule.

Le joueur peut :

- Dormir.
- Préparer un repas.
- Observer le ciel.
- Boire un café.
- Écouter la nature.
- Organiser son inventaire.
- Consulter une carte.
- Se reposer avec son chien.

Les feux de camp doivent respecter les restrictions de la réserve et les conditions météorologiques.

==================================================
30. EAU, LACS ET RIVIÈRES
==================================================

Créer un système d'eau photoréaliste.

Ajouter :

- Vagues dynamiques.
- Petites ondulations.
- Courants.
- Reflets.
- Réfraction.
- Transparence.
- Écume.
- Caustiques.
- Végétation aquatique.
- Galets visibles sous l'eau.
- Différences de profondeur.
- Cascades.
- Rapides.
- Brouillard près des chutes d'eau.
- Éclaboussures.
- Gouttes.
- Interactions avec les bateaux.

Lorsqu'un personnage entre dans l'eau :

- Des ondulations apparaissent.
- Des éclaboussures sont générées.
- Les vêtements deviennent humides.
- Les sons évoluent selon la profondeur.
- Les mouvements ralentissent progressivement.

Les bateaux doivent réagir :

- Aux vagues.
- Au poids.
- À la vitesse.
- Au courant.
- Au vent.
- Aux changements de direction.

==================================================
31. VILLE ET PERSONNAGES NON-JOUEURS
==================================================

Créer une petite population locale crédible.

Personnages :

- Habitants.
- Commerçants.
- Garagistes.
- Vendeurs automobiles.
- Gardes forestiers.
- Vétérinaires.
- Agriculteurs.
- Pêcheurs.
- Randonneurs.
- Photographes.
- Touristes.
- Campeurs.
- Guides.
- Serveurs.
- Chauffeurs.
- Employés municipaux.

Les personnages possèdent des routines quotidiennes.

Exemple :

- Se réveiller.
- Quitter leur domicile.
- Prendre leur véhicule.
- Aller travailler.
- Prendre une pause.
- Aller au restaurant.
- Faire des courses.
- Promener leur chien.
- Rentrer chez eux.
- Éteindre les lumières.
- Dormir.

Les habitants doivent pouvoir :

- Saluer le joueur.
- Entretenir une conversation.
- Donner des missions.
- Vendre des produits.
- Réagir à la météo.
- Ouvrir un parapluie.
- Porter des vêtements adaptés.
- Conduire.
- Se garer.
- Attendre à un passage piéton.

Ajouter une circulation routière crédible avec :

- Voitures.
- Pick-up.
- Camions.
- Tracteurs.
- Camping-cars.
- Motos.
- Véhicules utilitaires.

Les véhicules non-joueurs doivent respecter les routes, les intersections et les limitations de vitesse.

==================================================
32. COMMERCES
==================================================

ARMURERIE

- Comptoir.
- Vitrines.
- Présentoirs.
- Équipements.
- Accessoires.
- Caisses.
- Vendeur.
- Catalogue.
- Espace de consultation en 3D.

MAGASIN DE VÊTEMENTS

- Portants.
- Mannequins.
- Cabines d'essayage.
- Chaussures.
- Vestes.
- Sacs.
- Miroirs.

CONCESSION AUTOMOBILE

- Grandes baies vitrées.
- Hall d'exposition.
- Véhicules exposés.
- Bureaux.
- Vendeurs.
- Parking.
- Atelier.
- Zone d'essai.

Permettre au joueur de :

- Ouvrir les véhicules.
- Examiner l'intérieur.
- S'installer au volant.
- Changer les couleurs.
- Comparer les modèles.
- Configurer les options.
- Effectuer un essai.
- Acheter un véhicule.
- Revendre un véhicule.

SUPERMARCHÉ

- Rayons alimentaires.
- Réfrigérateurs.
- Fruits.
- Boissons.
- Produits de camping.
- Produits pour animaux.
- Caisses.
- Paniers.

ANIMALERIE

- Nourriture.
- Paniers.
- Colliers.
- Laisses.
- Jouets.
- Caisses de transport.
- Accessoires personnalisables.

RESTAURANT

- Tables.
- Chaises.
- Menu.
- Cuisine.
- Serveurs.
- Clients.
- Terrasse.
- Repas.
- Boissons.
- Ambiance sonore.

MOTEL

- Réception.
- Parking.
- Chambres.
- Lits.
- Salles de bain.
- Télévisions.
- Distributeurs.
- Possibilité de louer une chambre.

==================================================
33. SYSTÈME ÉCONOMIQUE
==================================================

Créer une monnaie virtuelle.

Le joueur commence avec :

- 15 000 crédits.
- Une petite cabane.
- Un ancien pick-up.
- Des vêtements basiques.
- Un équipement de départ.
- Un téléphone.
- Une paire de jumelles.
- Un sac à dos.
- Une carte.
- Une mission d'introduction.

Le joueur peut gagner de l'argent grâce à :

- Des missions.
- Des contrats de gestion de la faune.
- La photographie.
- Des concours.
- L'exploration.
- Des missions de garde forestier.
- Des livraisons.
- La recherche d'animaux perdus.
- Des travaux agricoles.
- Des activités de pêche.
- Des récompenses de progression.

Dépenses :

- Véhicules.
- Carburant.
- Entretien.
- Vêtements.
- Nourriture.
- Équipements.
- Maisons.
- Mobilier.
- Chiens.
- Soins vétérinaires.
- Permis virtuels.
- Déplacements.
- Accessoires.

Exemples de prix à équilibrer :

- Café : 3 crédits.
- Repas : 18 crédits.
- Veste : 150 crédits.
- Bottes : 180 crédits.
- Jumelles : 350 crédits.
- Tente : 500 crédits.
- Appareil photo : 1 800 crédits.
- Quad : 7 500 crédits.
- Ancien pick-up : 12 000 crédits.
- Pick-up moderne : 48 000 crédits.
- 4x4 haut de gamme : 75 000 crédits.
- Petite cabane : 25 000 crédits.
- Maison de campagne : 95 000 crédits.
- Chalet de luxe : 350 000 crédits.
- Grand domaine : 850 000 crédits.

Prévoir un mode libre avec argent illimité.

==================================================
34. MISSIONS ET PROGRESSION
==================================================

Créer une campagne principale comprenant des personnages récurrents et une histoire autour de la protection de Black Pine Valley.

Le joueur arrive dans la région après avoir hérité d'une ancienne cabane familiale.

Il doit progressivement :

- Restaurer sa propriété.
- Découvrir les réserves.
- Rencontrer les habitants.
- Réparer son ancien véhicule.
- Adopter un chien.
- Apprendre à connaître les espèces.
- Participer à la gestion de la réserve.
- Développer sa réputation.
- Acheter de nouvelles propriétés.
- Débloquer de nouvelles régions.

Exemples de missions :

- Photographier un cerf au lever du soleil.
- Retrouver un chien perdu.
- Réparer une tour d'observation.
- Livrer du matériel à un refuge.
- Observer une meute de loups.
- Recenser les animaux d'une vallée.
- Nettoyer une zone naturelle.
- Retrouver un véhicule abandonné.
- Aider un randonneur égaré.
- Photographier une espèce rare.
- Installer une caméra d'observation.
- Explorer une ancienne mine sécurisée.
- Restaurer un ponton.
- Transporter des provisions pendant une tempête.
- Participer à un événement de photographie.

Créer des niveaux de réputation avec les différents habitants et organismes.

Arbres de compétences :

- Exploration.
- Observation.
- Photographie.
- Conduite.
- Endurance.
- Gestion du chien.
- Camping.
- Connaissance des animaux.
- Gestion des propriétés.

==================================================
35. TÉLÉPHONE PORTABLE FONCTIONNEL
==================================================

Créer un smartphone virtuel entièrement utilisable.

Le joueur doit réellement sortir son téléphone de sa poche.

Applications :

- Carte.
- GPS.
- Météo.
- Horloge.
- Réveil.
- Messages.
- Contacts.
- Banque.
- Missions.
- Boutique.
- Concession automobile.
- Immobilier.
- Galerie.
- Appareil photo.
- Gestion du chien.
- Carnet animalier.
- Statistiques.
- Paramètres.
- Calendrier.
- Notes.
- Assistant de voyage.

Le téléphone affiche :

- L'heure.
- La date.
- La température.
- La batterie.
- Le réseau.
- Les notifications.
- Un fond d'écran personnalisable.

Le GPS peut être connecté à l'écran du véhicule.

==================================================
36. CARTE ET NAVIGATION
==================================================

Créer une carte topographique détaillée avec :

- Courbes de niveau.
- Relief.
- Forêts.
- Rivières.
- Lacs.
- Routes.
- Sentiers.
- Maisons.
- Commerces.
- Stations-service.
- Refuges.
- Tours d'observation.
- Propriétés.
- Limites des réserves.
- Zones protégées.
- Points d'intérêt.

Permettre :

- Zoom.
- Déplacement.
- Rotation.
- Placement de marqueurs.
- Création d'itinéraires.
- Ajout de notes.
- Filtres.
- Coordonnées.
- Mesure de distance.
- Affichage de l'altitude.
- Affichage météorologique.

Les régions inconnues peuvent être découvertes progressivement par l'exploration.

==================================================
37. INVENTAIRE
==================================================

Créer un inventaire visuel moderne avec des modèles 3D inspectables.

Catégories :

- Équipements.
- Vêtements.
- Nourriture.
- Boissons.
- Outils.
- Accessoires.
- Objets de mission.
- Matériel de camping.
- Matériel photographique.
- Objets pour chiens.
- Documents.
- Clés.

Chaque objet possède :

- Nom.
- Description.
- Modèle 3D.
- Poids.
- Volume.
- État.
- Valeur.
- Quantité.
- Catégorie.

Créer des espaces de stockage indépendants :

- Poches.
- Sac à dos.
- Coffre de voiture.
- Benne.
- Remorque.
- Garage.
- Maison.
- Armoires.
- Campement.

Permettre de glisser-déposer les objets et d'inspecter leur modèle en rotation libre.

==================================================
38. INTERFACE UTILISATEUR
==================================================

Créer une interface moderne, élégante, minimaliste et professionnelle.

Style graphique :

- Vert forêt.
- Noir légèrement transparent.
- Blanc cassé.
- Gris anthracite.
- Orange discret.
- Icônes fines.
- Typographie lisible.
- Animations fluides.
- Effets de transparence subtils.

Pendant l'exploration, afficher uniquement les informations nécessaires.

Éléments optionnels :

- Boussole.
- Heure.
- Température.
- Direction du vent.
- Endurance.
- Santé.
- Objectif actuel.
- État du chien.
- Indicateur d'interaction.

Dans un véhicule :

- Vitesse.
- Rapport.
- Carburant.
- État mécanique.
- GPS.
- Antipatinage.
- Transmission.

Permettre de désactiver intégralement le HUD pour une immersion totale.

Aucune interface ne doit ressembler à un prototype technique ou à un menu de développement.

==================================================
39. MENU PRINCIPAL
==================================================

Créer un menu principal cinématique en temps réel.

Scène :

Une maison en bois au bord d'un lac, tôt le matin.

Un pick-up légèrement couvert de boue est stationné devant le garage.

Un chien est couché sur la terrasse.

De la fumée s'échappe de la cheminée.

Les arbres bougent sous le vent.

Des oiseaux traversent le ciel.

Une légère brume flotte sur le lac.

Les montagnes apparaissent en arrière-plan.

La caméra se déplace lentement autour de la propriété.

Le menu doit comporter :

- Continuer.
- Nouvelle partie.
- Charger une partie.
- Multijoueur.
- Exploration libre.
- Mode photographie.
- Galerie.
- Paramètres.
- Crédits.
- Quitter.

Ajouter des transitions élégantes, des sons d'interface discrets et une musique originale calme, acoustique et cinématographique.

==================================================
40. DESIGN SONORE ULTRA-IMMERSIF
==================================================

Le son représente une partie essentielle du réalisme.

Créer un système audio 3D spatialisé.

SONS DE LA NATURE

- Vent dans les arbres.
- Feuilles.
- Branches.
- Oiseaux.
- Insectes.
- Grenouilles.
- Rivières.
- Cascades.
- Vagues.
- Pluie.
- Tonnerre.
- Neige.
- Craquements de bois.
- Animaux au loin.

SONS DU PERSONNAGE

- Respiration.
- Pas.
- Frottement des vêtements.
- Fermetures éclair.
- Sac à dos.
- Manipulation des objets.
- Fatigue.
- Bruit des bottes dans la boue.

SONS DES VÉHICULES

- Démarrage.
- Ralenti.
- Accélération.
- Changements de vitesse.
- Freinage.
- Pneus sur gravier.
- Pneus dans la boue.
- Suspension.
- Carrosserie.
- Portières.
- Coffre.
- Clignotants.
- Essuie-glaces.
- Ventilation.
- Pluie sur le toit.
- Radio.

SONS DE LA MAISON

- Plancher qui craque.
- Cheminée.
- Horloge.
- Réfrigérateur.
- Robinet.
- Douche.
- Portes.
- Tiroirs.
- Machine à café.
- Vent extérieur étouffé.
- Pluie sur les fenêtres.

Le son doit être modifié selon :

- La distance.
- Les obstacles.
- Les murs.
- La végétation.
- Le relief.
- La météo.
- La position du joueur.
- L'ouverture des fenêtres.
- La présence du joueur dans un véhicule.

Prévoir une réverbération adaptée aux maisons, aux grottes, aux montagnes et aux forêts.

==================================================
41. PHYSIQUE ET INTERACTIONS
==================================================

Tous les objets importants doivent être interactifs.

Le joueur peut :

- Ouvrir les portes.
- Fermer les portes.
- Ouvrir les fenêtres.
- Allumer les lumières.
- Éteindre les lumières.
- Ouvrir les tiroirs.
- Ouvrir les armoires.
- Déplacer certains meubles.
- Ramasser des objets.
- Poser des objets.
- S'asseoir.
- Se coucher.
- Utiliser les appareils.
- Remplir une gourde.
- Manipuler les clés.
- Porter des cartons.
- Charger un véhicule.
- Utiliser une télécommande.
- Attacher une remorque.
- Interagir avec les animaux domestiques.

Utiliser une interaction contextuelle unique.

Lorsqu'un joueur regarde un objet interactif, afficher un petit texte discret.

Exemples :

[E] Ouvrir la porte
[E] Entrer dans le véhicule
[E] Caresser le chien
[E] Préparer un café
[E] Ouvrir le coffre
[E] Dormir
[E] Faire le plein
[E] Consulter la carte

Les objets doivent respecter les collisions et la gravité.

Les portes doivent pivoter sur leurs charnières.

Les tiroirs doivent réellement coulisser.

Les objets rangés doivent conserver leur position après une sauvegarde.

==================================================
42. MODE MULTIJOUEUR
==================================================

Créer un mode coopératif de 2 à 8 joueurs.

Fonctionnalités :

- Sessions privées.
- Sessions publiques.
- Invitations.
- Chat vocal de proximité.
- Radios virtuelles.
- Missions coopératives.
- Exploration.
- Transport de passagers.
- Campements partagés.
- Visite des maisons.
- Photographie collective.
- Partage d'itinéraires.
- Activités de pêche.
- Gestion d'une propriété commune.

Synchroniser :

- Les animaux.
- Les véhicules.
- Les joueurs.
- La météo.
- L'heure.
- Les portes.
- Les équipements.
- Les chiens.
- Les objets.
- Les missions.

Désactiver par défaut les dégâts entre joueurs.

==================================================
43. MODE PHOTO CINÉMATIQUE
==================================================

Créer un mode photo professionnel.

Options :

- Caméra libre.
- Focale.
- Ouverture.
- Exposition.
- Contraste.
- Saturation.
- Température des couleurs.
- Mise au point.
- Profondeur de champ.
- Vignettage.
- Grain.
- Format d'image.
- Affichage des règles de composition.
- Masquage du HUD.
- Résolution élevée.
- Filtres.
- Sauvegarde des réglages.

Permettre de photographier :

- Les paysages.
- Les animaux.
- Les véhicules.
- Les maisons.
- Les chiens.
- Le personnage.
- Les couchers de soleil.
- Les tempêtes.
- Les scènes nocturnes.

==================================================
44. PETITS DÉTAILS D'IMMERSION
==================================================

Ajouter un maximum de petits détails réalistes.

- La montre indique réellement l'heure.
- Les horloges des maisons fonctionnent.
- Les fenêtres deviennent humides.
- La respiration est visible dans le froid.
- Les vêtements bougent avec le vent.
- Les chaussures transportent de la boue.
- Le chien laisse des empreintes.
- Le chien regarde son propriétaire.
- Les oiseaux s'envolent au passage d'une voiture.
- Les phares éclairent les particules de brouillard.
- Les pneus restent sales après un trajet.
- Les moteurs refroidissent progressivement.
- Les pots d'échappement produisent de la condensation.
- Les clés bougent dans l'habitacle.
- Les sièges se compriment légèrement.
- Les rétroviseurs vibrent subtilement.
- Les gouttes glissent sur les vitres.
- Les essuie-glaces déplacent réellement l'eau.
- Les feuilles tombent sur les voitures.
- Les lampes attirent certains insectes.
- Les rideaux bougent lorsque les fenêtres sont ouvertes.
- La vapeur monte du café chaud.
- Les aliments restent dans le réfrigérateur.
- Le feu de cheminée diminue progressivement.
- Les lumières des maisons voisines changent la nuit.
- Les panneaux routiers réfléchissent les phares.
- Les fils électriques bougent légèrement.
- Les drapeaux suivent le vent.
- Les branches se couvrent de neige.
- Les gouttières évacuent l'eau.
- Les flaques reflètent les véhicules.
- Les bottes produisent différents sons selon les sols.
- Les animaux laissent des traces.
- Les portes mal fermées peuvent bouger légèrement.
- Les écrans éclairent le visage du personnage.
- Le soleil produit des reflets naturels.
- Les pièces intérieures restent éclairées de façon crédible.
- Les objets déplacés restent à leur place.
- Les sons extérieurs changent lorsque les fenêtres sont ouvertes.
- La végétation présente de légères variations de couleur.
- Les paysages ne présentent aucune répétition évidente.

==================================================
45. COMMANDES CLAVIER ET SOURIS
==================================================

Prévoir les commandes suivantes, entièrement modifiables.

DÉPLACEMENTS

Z : Avancer.
S : Reculer.
Q : Aller à gauche.
D : Aller à droite.
Majuscule : Courir.
Ctrl : S'accroupir.
W : S'allonger.
Espace : Franchir un obstacle.
Alt : Regarder librement.
E : Interagir.
F : Action secondaire.
V : Changer de caméra.

INTERFACE

Tabulation : Inventaire.
M : Carte.
P : Téléphone.
J : Journal.
K : Compétences.
Échap : Pause.
F1 : Aide.
F2 : Mode photographie.
F3 : Masquer l'interface.

ÉQUIPEMENT

1 à 9 : Raccourcis.
B : Jumelles.
L : Lampe.
R : Action de rechargement virtuelle.
Molette : Zoom ou sélection.

VÉHICULES

Z : Accélérer.
S : Freiner ou reculer.
Q : Tourner à gauche.
D : Tourner à droite.
E : Entrer ou sortir.
I : Démarrer ou couper le moteur.
H : Klaxon.
L : Phares.
K : Essuie-glaces.
A : Clignotant gauche.
R : Clignotant droit.
X : Feux de détresse.
Espace : Frein à main.
C : Caméra.
G : Transmission intégrale.
T : Gestion de la remorque.

Prévoir également les configurations QWERTY et la prise en charge complète des manettes Xbox et PlayStation.

==================================================
46. SAUVEGARDE ET PERSISTANCE
==================================================

Sauvegarder :

- La position du joueur.
- La position des véhicules.
- L'orientation des véhicules.
- Le carburant.
- L'état mécanique.
- La saleté.
- Les équipements.
- Les vêtements.
- Les propriétés.
- Les meubles.
- Les objets déplacés.
- Les finances.
- Les missions.
- Les chiens.
- Les animaux persistants.
- Les photographies.
- Les statistiques.
- La météo.
- La date.
- L'heure.
- Les réglages.

Prévoir :

- Sauvegarde automatique.
- Sauvegarde manuelle.
- Plusieurs emplacements.
- Sauvegardes de secours.
- Récupération après interruption.
- Migration des anciennes sauvegardes.
- Confirmation avant suppression.

==================================================
47. OPTIMISATION ET PERFORMANCES
==================================================

Optimiser le jeu dès le début du développement.

Utiliser :

- World Partition.
- Streaming asynchrone.
- HLOD.
- Instanciation de végétation.
- Object pooling.
- Occlusion culling.
- Frustum culling.
- Optimisation des matériaux.
- Compression des textures.
- Gestion de la mémoire.
- Simulation animale à fréquence variable.
- Simplification des animations éloignées.
- Gestion adaptative des ombres.
- Réglage dynamique de résolution.
- Chargement progressif des intérieurs.

Les bâtiments éloignés peuvent utiliser des représentations simplifiées.

Les animaux lointains peuvent être simulés mathématiquement avant de retrouver leur modèle complet à proximité.

Les détails graphiques doivent augmenter progressivement lorsque le joueur se rapproche.

Éviter :

- Les chutes brutales de FPS.
- Les microblocages pendant la conduite.
- Les collisions invisibles injustifiées.
- Les objets flottants.
- Les textures qui apparaissent tardivement.
- Les animaux bloqués.
- Les véhicules incontrôlables.
- Les temps de chargement excessifs.
- Les fuites de mémoire.

==================================================
48. DIRECTION ARTISTIQUE
==================================================

Le rendu final doit être photoréaliste, naturel et cinématographique.

Rechercher :

- Des couleurs naturelles.
- Un contraste équilibré.
- Des verts réalistes.
- Une lumière douce le matin.
- Une lumière chaude au coucher du soleil.
- Des nuits crédibles.
- Des matériaux physiquement cohérents.
- Une végétation volumineuse.
- Des paysages spectaculaires.
- Des intérieurs chaleureux.
- Des véhicules extrêmement détaillés.
- Des animaux vivants et naturels.

Éviter absolument :

- Les couleurs excessivement saturées.
- Les effets de bloom trop puissants.
- Les filtres orange permanents.
- Le flou excessif.
- Les textures plastiques.
- Les surfaces parfaitement propres partout.
- Les arbres identiques.
- Les modèles low poly visibles.
- Les voitures sans intérieur.
- Les bâtiments cubiques sans détails.
- Les personnages rigides.
- Les animations répétitives.
- Les menus génériques.
- Les interfaces trop envahissantes.
- Les effets visuels arcade.
- Les objets disproportionnés.

==================================================
49. PREMIÈRE SCÈNE DU JEU
==================================================

La première partie commence à 06h15, au début de l'automne.

Le joueur se réveille dans une petite maison en bois située au bord d'un lac.

Une lumière dorée traverse les rideaux.

Une légère brume flotte au-dessus de l'eau.

Des oiseaux chantent dans les arbres.

Le vent fait légèrement bouger les branches.

Une horloge indique 06h15.

La température extérieure est de 8 degrés.

Le joueur se lève de son lit grâce à une animation naturelle.

Il peut regarder autour de lui, observer ses mains, ouvrir les rideaux, utiliser la salle de bain et descendre les escaliers.

Dans le salon, une cheminée contient encore quelques braises.

Un chien dort sur un tapis.

Le joueur peut le caresser.

Il se dirige ensuite vers la cuisine, ouvre un placard, prend une tasse et prépare un café.

La vapeur monte de la tasse.

Le joueur peut s'asseoir sur la terrasse pour admirer le lever du soleil.

Un cerf apparaît de l'autre côté du lac.

Des canards traversent l'eau.

Le téléphone du joueur reçoit un message du garde forestier local.

Une première mission lui propose de découvrir la réserve et de photographier plusieurs espèces.

Le joueur entre dans sa pièce d'équipement.

Il choisit une veste, un pantalon, des chaussures, un sac à dos, une gourde, des jumelles et un appareil photo.

Il ouvre ensuite la porte de sa maison.

Un ancien pick-up vert foncé est stationné dans l'allée.

La carrosserie est légèrement sale.

Des gouttes de rosée recouvrent le pare-brise.

Le joueur ouvre la benne et y dépose son matériel.

Il ouvre la portière arrière pour faire monter son chien.

Il ouvre la portière conducteur.

L'animation montre le personnage s'installer dans le siège, fermer la porte et mettre sa ceinture.

Le joueur démarre le moteur.

Les aiguilles du tableau de bord s'animent.

La radio s'allume doucement.

Le GPS affiche la route à suivre.

Le joueur quitte son domicile en roulant lentement sur le chemin de gravier.

Les pneus écrasent les petites pierres.

La suspension réagit aux irrégularités du chemin.

Les premiers rayons du soleil traversent les arbres.

Une rivière longe la route.

Un groupe de cervidés traverse une clairière au loin.

Le joueur est désormais totalement libre d'explorer le monde.

Cette séquence doit être entièrement jouable et interactive.

==================================================
50. INSTRUCTIONS DE DÉVELOPPEMENT POUR L'IA
==================================================

Tu dois réellement développer le jeu.

Commence par analyser l'environnement de développement disponible, les capacités graphiques, les dépendances et les outils utilisables.

Utilise Unreal Engine 5 avec C++ et Blueprints si cet environnement est disponible.

Si le développement doit être effectué dans un navigateur, utilise Three.js ou Babylon.js avec WebGL2 ou WebGPU, une bibliothèque physique adaptée et une architecture modulaire.

Ne mélange pas plusieurs moteurs dans le même projet sans raison technique.

Organise proprement le projet avec des dossiers distincts :

/Core
/World
/Terrain
/Vegetation
/Weather
/Lighting
/Water
/Wildlife
/Animals
/Dogs
/Vehicles
/Weapons
/Equipment
/Buildings
/Interiors
/Characters
/Animations
/Materials
/Textures
/Audio
/UI
/Inventory
/Economy
/Missions
/Multiplayer
/SaveSystem
/Optimization
/Tests

Créer des systèmes indépendants et réutilisables.

Utiliser des données configurables pour les animaux, les véhicules, les objets, les vêtements, les propriétés et les missions.

Prévoir des sauvegardes compatibles avec les futures évolutions du jeu.

Ne te contente pas de générer une image, une description, une vidéo, un menu statique ou une fausse interface.

Produis un véritable environnement 3D jouable.

Toutes les fonctionnalités affichées dans la version livrée doivent fonctionner.

Ne présente jamais une fonctionnalité comme terminée si elle ne fonctionne pas réellement.

Utilise uniquement des modèles, textures, sons, musiques et animations originaux, fournis ou disposant d'une licence adaptée.

Si certains assets sont indisponibles, crée des versions procédurales soignées et remplaçables.

==================================================
51. ORDRE DE CRÉATION OBLIGATOIRE
==================================================

Développer le projet progressivement afin d'obtenir une qualité maximale.

PHASE 1 — BASE JOUABLE

- Création du moteur de jeu.
- Caméra première personne.
- Déplacements.
- Collisions.
- Gravité.
- Terrain.
- Éclairage.
- Ciel.
- Arbres.
- Herbe.
- Lac.
- Sons d'ambiance.
- Interface minimale.

PHASE 2 — PREMIÈRE ZONE DE QUALITÉ AAA

Créer une première zone de 2 km sur 2 km extrêmement détaillée.

Inclure :

- Une forêt dense.
- Un lac.
- Une rivière.
- Une montagne.
- Une maison entièrement meublée.
- Une route asphaltée.
- Un chemin de terre.
- Une station-service.
- Un garage.
- Un petit commerce.
- Des animaux.
- Un cycle jour et nuit.
- Une météo dynamique.

PHASE 3 — VÉHICULE

Créer un premier pick-up entièrement fonctionnel.

- Extérieur détaillé.
- Intérieur complet.
- Portes ouvrables.
- Volant animé.
- Tableau de bord.
- Phares.
- Essuie-glaces.
- Conduite.
- Suspensions.
- Sons.
- Carburant.
- Coffre.
- Caméras.
- Saleté dynamique.

PHASE 4 — MAISON

Terminer toutes les interactions domestiques.

- Portes.
- Fenêtres.
- Lumières.
- Lit.
- Réfrigérateur.
- Douche.
- Machine à café.
- Télévision.
- Ordinateur.
- Rangements.
- Garage.

PHASE 5 — ANIMAUX

Créer en priorité :

- Cerf.
- Chevreuil.
- Sanglier.
- Renard.
- Lapin.
- Canard.
- Écureuil.

Ajouter leurs animations, leurs besoins et leur intelligence artificielle.

PHASE 6 — CHIEN

Créer un Labrador entièrement animé avec les commandes principales et les interactions affectives.

PHASE 7 — GAMEPLAY COMPLET

- Inventaire.
- Équipements.
- Observation.
- Chasse virtuelle.
- Photographie.
- Missions.
- Économie.
- Boutique.
- Téléphone.
- Sauvegarde.

PHASE 8 — AGRANDISSEMENT

- Nouvelles régions.
- Nouveaux véhicules.
- Autres propriétés.
- Nouvelles espèces.
- Ville.
- Habitants.
- Saisons.
- Commerces supplémentaires.

PHASE 9 — MULTIJOUEUR ET FINITIONS

- Coopération.
- Réseau.
- Synchronisation.
- Optimisation.
- Tests.
- Correction des bugs.
- Amélioration graphique.
- Amélioration des animations.
- Amélioration sonore.

À chaque phase, conserver une version jouable.

==================================================
52. EXIGENCES DE QUALITÉ FINALES
==================================================

Le résultat doit donner l'impression d'entrer dans un véritable monde naturel.

Le joueur doit pouvoir passer une journée entière dans le jeu sans être obligé de chasser.

Il doit pouvoir se réveiller chez lui, déjeuner, prendre une douche, choisir ses vêtements, promener son chien, conduire son pick-up, faire le plein, acheter du matériel, explorer les montagnes, observer les animaux, prendre des photographies, camper, retourner chez lui et dormir.

Chaque élément doit être cohérent avec les autres systèmes.

La pluie doit modifier les routes, les véhicules, les vêtements, les sols, les sons et les comportements des animaux.

La nuit doit modifier l'éclairage, les commerces, les habitants et la faune.

Les saisons doivent transformer progressivement les paysages.

Les véhicules doivent être utiles au transport et à l'exploration.

Les maisons doivent réellement servir à la vie quotidienne du joueur.

Les animaux doivent donner l'impression d'exister même lorsque personne ne les observe.

La priorité absolue est la qualité visuelle, le réalisme, l'immersion, la liberté, les animations, les interactions et la stabilité.

Commence maintenant le développement réel de la première version jouable.

Ne réduis pas automatiquement le projet à une simple démonstration composée de cubes et de formes géométriques.

Consacre le maximum de ressources disponibles aux matériaux, à l'éclairage, aux modèles, aux animations et à l'atmosphère.

Si l'intégralité du jeu ne peut pas être développée en une seule génération, conserve ce document comme cahier des charges permanent et réalise chaque fonctionnalité progressivement.

Termine et teste chaque système avant de passer au suivant.

Le résultat final doit être une simulation de chasse, de conduite, d'exploration et de vie en pleine nature extrêmement réaliste, immersive, riche en détails et agréable à jouer.==================================================
53. MODE BATTUE ULTRA-RÉALISTE
==================================================

Créer un mode de chasse en battue extrêmement immersif, jouable en solo avec des personnages contrôlés par intelligence artificielle ou en multijoueur avec de véritables joueurs.

La battue doit représenter un événement collectif complet, depuis l'arrivée au rendez-vous de chasse jusqu'au retour au pavillon en fin de journée.

Prévoir des événements comprenant :

- 5 à 60 participants virtuels.
- Des chasseurs contrôlés par IA.
- Des traqueurs contrôlés par IA.
- Plusieurs conducteurs de chiens.
- Des meutes de chiens.
- Un responsable de battue.
- Des gardes forestiers.
- Des véhicules individuels.
- Des véhicules de transport collectif.
- Des remorques pour chiens.
- Des postes matérialisés dans le monde.
- Des panneaux de signalisation.
- Des radios fonctionnelles.
- Des bracelets virtuels de gestion.
- Des équipements orange haute visibilité.
- Une organisation générée par le jeu.
- Des conditions météorologiques variables.

Chaque battue doit être différente de la précédente.

Les participants doivent avoir des apparences, des vêtements, des véhicules, des voix, des chiens et des comportements différents.

Créer une véritable ambiance de chasse collective avec des discussions, des déplacements, des préparatifs, des aboiements et des conversations radio.

==================================================
54. LES DIFFÉRENTS MODES DE BATTUE
==================================================

MODE 1 — BATTUE CLASSIQUE

Le joueur participe à une journée de chasse organisée par une association virtuelle.

Le jeu génère automatiquement :

- La date de l'événement.
- Le nombre de participants.
- Les espèces autorisées.
- Les objectifs de gestion.
- Les rôles disponibles.
- Les zones de l'événement.
- Les horaires.
- Les pauses.
- Les véhicules présents.
- Les chiens participants.
- Les conditions météorologiques.

MODE 2 — BATTUE AU SANGLIER

Créer une ambiance particulièrement immersive avec :

- Forêts denses.
- Sous-bois.
- Ronces.
- Fougères.
- Zones boueuses.
- Sangliers de différentes tailles.
- Groupes familiaux.
- Animaux solitaires.
- Meutes de chiens.
- Communications radio.
- Bruits de branches.
- Déplacements d'animaux dans les fourrés.
- Réactions dynamiques de la végétation.

MODE 3 — BATTUE AUX CERVIDÉS

Prévoir une simulation comprenant :

- Cerfs.
- Biches.
- Daguets.
- Faons.
- Chevreuils.
- Daims.
- Groupes de différentes tailles.
- Animaux protégés selon les règles de la session.
- Objectifs d'identification.
- Missions d'observation.

MODE 4 — BATTUE MULTI-ESPÈCES

Plusieurs espèces peuvent être présentes dans une même session.

Le joueur doit respecter les autorisations virtuelles affichées dans son carnet de chasse.

Certaines espèces sont uniquement observables.

MODE 5 — BATTUE AVEC CHASSEURS IA

Le joueur est le seul participant humain.

Tous les autres participants disposent d'une intelligence artificielle autonome avec :

- Déplacements.
- Conversations.
- Émotions.
- Réactions.
- Animations.
- Utilisation de véhicules.
- Gestion de leurs chiens.
- Respect des limites de la session.
- Participation aux événements.

MODE 6 — BATTUE MULTIJOUEUR

Créer des sessions de 2 à 32 joueurs, avec possibilité de compléter les participants manquants par des IA.

Fonctionnalités :

- Salon multijoueur.
- Choix du rôle.
- Invitations.
- Chat vocal.
- Radio virtuelle.
- Carte collective.
- Événements synchronisés.
- Objectifs communs.
- Résultats collectifs.
- Photographie de groupe.
- Débriefing de fin de journée.

MODE 7 — ORGANISATEUR DE BATTUE

Le joueur peut gérer une association de chasse virtuelle.

Il peut choisir :

- Le nom de l'association.
- Son logo.
- Ses couleurs.
- Son pavillon.
- Ses membres.
- Son budget.
- Ses véhicules.
- Ses chiens.
- Son calendrier.
- Les réserves disponibles.
- Le nombre de participants.
- Le niveau de difficulté.
- Les espèces virtuellement autorisées.
- Les paramètres de sécurité.
- Les paramètres météorologiques.

L'organisation spatiale de la battue reste automatiquement gérée par le moteur de jeu selon des zones fictives prédéfinies et sécurisées.

MODE 8 — TRAQUEUR

Le joueur incarne un traqueur accompagné de chiens.

Le gameplay repose sur :

- La progression en forêt.
- Les déplacements dans la végétation.
- La communication radio.
- La gestion des chiens.
- L'observation.
- Les réactions des animaux.
- Le franchissement des obstacles.
- La fatigue.
- L'orientation.
- Les événements dynamiques.

MODE 9 — CONDUCTEUR DE CHIENS

Le joueur gère sa propre meute.

Il doit :

- Transporter ses chiens.
- Vérifier leur état.
- Installer leurs équipements.
- Surveiller leur position virtuelle.
- Donner des commandes.
- Gérer leur fatigue.
- Les rappeler.
- Les retrouver.
- Leur donner de l'eau.
- Les ramener au chenil.
- S'occuper d'eux après l'événement.

MODE 10 — BATTUE LIBRE ET PERSONNALISÉE

Permettre au joueur de configurer entièrement une session fictive.

Il peut modifier :

- La carte.
- La saison.
- La météo.
- L'heure.
- La durée.
- La population animale.
- La difficulté.
- Le nombre de participants.
- Le nombre de chiens.
- Le nombre de véhicules.
- Les espèces présentes.
- Les objectifs.
- Les aides visuelles.
- Les règles de simulation.

==================================================
55. RENDEZ-VOUS DE CHASSE ET PAVILLON
==================================================

Créer un grand rendez-vous de chasse entièrement accessible.

Le bâtiment doit être situé à proximité d'une forêt, avec un grand parking en gravier.

EXTÉRIEUR

- Grand portail.
- Panneau de l'association.
- Parking pour 40 à 60 véhicules.
- Pick-up stationnés.
- 4x4 couverts de boue.
- Remorques.
- Camionnettes.
- Quads.
- Chenils.
- Bancs.
- Tables.
- Abri couvert.
- Fontaine à eau.
- Zone de lavage.
- Éclairage extérieur.
- Poubelles.
- Porte-drapeaux.
- Panneaux d'information.
- Barbecue.
- Terrasse.

INTÉRIEUR

- Grande salle commune.
- Tables en bois.
- Plusieurs dizaines de chaises.
- Cheminée.
- Poêle à bois.
- Cuisine.
- Machine à café.
- Réfrigérateurs.
- Évier.
- Plaques de cuisson.
- Placards.
- Vestiaires.
- Toilettes.
- Bureau du responsable.
- Tableau d'affichage.
- Carte murale.
- Photographies.
- Trophées.
- Râteliers sécurisés.
- Armoires.
- Porte-manteaux.
- Horloges.
- Radios.
- Documents administratifs.
- Registre des participants.

Les personnages doivent pouvoir s'asseoir, boire un café, discuter, manger, consulter des documents, ranger leurs affaires et se déplacer librement.

==================================================
56. DÉROULEMENT COMPLET D'UNE JOURNÉE DE BATTUE
==================================================

06H00 — RÉVEIL

Le joueur se réveille chez lui.

Il regarde la météo, consulte ses messages, choisit ses vêtements et prépare son équipement.

06H30 — PRÉPARATION

Le joueur prend son petit-déjeuner, s'occupe de ses chiens et charge son véhicule.

Il peut ouvrir son garage, démarrer son pick-up et partir au rendez-vous.

07H00 — ARRIVÉE AU PAVILLON

De nombreux véhicules sont déjà présents.

Des chiens aboient dans les remorques.

Des participants discutent devant le bâtiment.

Certains boivent un café.

D'autres enfilent leurs bottes et leurs vêtements orange.

Les véhicules arrivent progressivement.

07H30 — PETIT-DÉJEUNER COLLECTIF

Le joueur peut entrer dans le pavillon, saluer les participants, prendre un café et discuter avec les personnages.

07H45 — INSCRIPTION

Le joueur confirme sa participation dans un registre virtuel.

Il consulte les règles de la journée et sélectionne son rôle.

08H00 — BRIEFING

Le responsable présente la session, ses objectifs, les espèces autorisées, les restrictions et les règles de sécurité.

Les participants écoutent et réagissent naturellement.

08H30 — DÉPART

Les chasseurs rejoignent leurs véhicules.

Les moteurs démarrent progressivement.

Les portières se ferment.

Les véhicules quittent le parking.

Le joueur peut conduire son propre véhicule ou être passager dans celui d'un autre participant.

09H00 — PREMIÈRE SESSION

Les différents personnages rejoignent leurs emplacements attribués par le jeu.

Les communications radio commencent.

La forêt devient progressivement plus animée.

Les chiens aboient au loin.

Les animaux réagissent aux événements.

11H30 — FIN DE LA PREMIÈRE SESSION

Les participants reçoivent un signal de fin.

Les interactions de chasse sont automatiquement désactivées.

Les chiens sont rappelés.

Les personnages retournent progressivement vers leurs véhicules.

12H00 — REPAS COLLECTIF

Retour au rendez-vous.

Repas chaud, discussions, boissons, repos et gestion des chiens.

13H30 — DEUXIÈME SESSION

Une nouvelle session est organisée avec des conditions différentes.

La météo peut évoluer.

La luminosité change.

Les animaux conservent la mémoire des événements précédents.

16H30 — FIN DE JOURNÉE

Les participants retournent au pavillon.

Le jeu présente les statistiques de la journée, les observations, les objectifs réalisés et les événements importants.

17H30 — RETOUR À LA MAISON

Le joueur charge son matériel, récupère ses chiens et reprend la route.

18H00 — ENTRETIEN

Le joueur peut :

- Laver sa voiture.
- Nettoyer ses bottes.
- Ranger son matériel.
- Nourrir ses chiens.
- Prendre une douche.
- Préparer son repas.
- Consulter les photographies.
- Planifier sa prochaine sortie.
- Aller dormir.

Les horaires doivent rester entièrement configurables.

==================================================
57. INTELLIGENCE ARTIFICIELLE DES CHASSEURS
==================================================

Chaque chasseur IA doit être un personnage unique.

Caractéristiques individuelles :

- Nom.
- Prénom.
- Âge.
- Taille.
- Corpulence.
- Visage.
- Coiffure.
- Barbe.
- Voix.
- Accent.
- Expérience virtuelle.
- Personnalité.
- Véhicule.
- Vêtements.
- Équipements.
- Chien.
- Relation avec le joueur.

Créer plusieurs personnalités :

- Calme.
- Bavard.
- Réservé.
- Enthousiaste.
- Professionnel.
- Débutant.
- Expérimenté.
- Amical.
- Humoristique.
- Sérieux.

Les IA doivent être capables de :

- Marcher.
- Courir.
- Discuter.
- Saluer.
- Serrer la main.
- Regarder autour d'elles.
- Réagir aux sons.
- Sortir leur téléphone.
- Consulter leur montre.
- Utiliser leur radio.
- Boire.
- Manger.
- S'asseoir.
- Monter dans une voiture.
- Conduire.
- Ouvrir un coffre.
- Manipuler leur équipement.
- Appeler leur chien.
- Attendre.
- Se protéger de la pluie.

Pendant les périodes d'attente, les personnages doivent avoir de petites animations naturelles.

Ils peuvent changer légèrement de posture, respirer, se gratter, ajuster leurs vêtements ou observer le paysage.

Aucun personnage ne doit rester complètement immobile comme une statue.

==================================================
58. RADIOS ET COMMUNICATIONS
==================================================

Créer des talkies-walkies entièrement modélisés.

Ajouter :

- Écran numérique.
- Boutons.
- Antenne.
- Sélecteur de canal.
- Niveau de batterie.
- Volume.
- Haut-parleur.
- Microphone.
- Clip de ceinture.

Le joueur peut prendre sa radio en main.

Créer des communications vocales dynamiques.

Exemples de dialogues :

- « Tout le monde est arrivé ? »
- « Bien reçu. »
- « La session va commencer. »
- « Les chiens sont revenus. »
- « Il commence à pleuvoir ici. »
- « J'ai aperçu un chevreuil. »
- « Attention, il y a des promeneurs dans la zone. »
- « La session est suspendue. »
- « Fin de la battue. »
- « On se retrouve au rendez-vous. »
- « Est-ce que quelqu'un a vu mon chien ? »

Ajouter des effets sonores réalistes :

- Grésillements.
- Bruit de transmission.
- Compression vocale.
- Interférences.
- Bip.
- Clic de bouton.
- Variation de réception.
- Bruit ambiant derrière les voix.

Prévoir des sous-titres pour toutes les communications.

==================================================
59. SYSTÈME DE SÉCURITÉ DES BATTUES
==================================================

Créer des règles de sécurité strictes dans la simulation.

- Identification obligatoire.
- Zones interdites matérialisées.
- Protection des participants.
- Protection des chiens.
- Protection des promeneurs.
- Protection des animaux domestiques.
- Interdiction des interactions dangereuses à proximité des habitations.
- Désactivation automatique hors session.
- Suspension en cas d'incident.
- Système de contrôle par le responsable.
- Respect des espèces protégées.
- Pénalités de réputation.
- Annulation des actions interdites.

Tous les personnages humains et chiens doivent être protégés contre les tirs du joueur.

Le jeu doit privilégier une simulation responsable.

==================================================
60. SYSTÈME DE SPAWN DES ANIMAUX
==================================================

Créer un gestionnaire de population animale extrêmement avancé, configurable et persistant.

Le joueur doit pouvoir choisir le fonctionnement de la génération des animaux depuis les paramètres de sa partie.

Créer les modes suivants.

MODE 1 — SPAWN NATUREL

Les animaux sont générés selon :

- Leur habitat.
- Leur espèce.
- La saison.
- La météo.
- La température.
- L'altitude.
- La disponibilité de nourriture.
- La présence d'eau.
- La densité forestière.
- La capacité écologique de la région.

Les animaux vivent dans le monde indépendamment du joueur.

MODE 2 — SPAWN PERSISTANT

Chaque animal est enregistré individuellement dans la sauvegarde.

Un animal rencontré aujourd'hui peut être retrouvé plusieurs jours plus tard.

Conserver :

- Son identifiant.
- Son apparence.
- Son âge.
- Son poids.
- Sa taille.
- Sa position.
- Son territoire.
- Ses relations sociales.
- Ses habitudes.
- Son historique.
- Son état de santé.
- Ses déplacements récents.

Un animal ne doit jamais être remplacé uniquement parce que le joueur a quitté la zone.

MODE 3 — SPAWN ALÉATOIRE

La population est régénérée au début d'une nouvelle partie ou d'une session spécifique.

Le joueur peut générer un nouveau monde animalier en utilisant une graine aléatoire appelée SEED.

Une même graine doit permettre de retrouver les mêmes conditions initiales.

MODE 4 — SPAWN RÉALISTE À FAIBLE DENSITÉ

- Animaux moins nombreux.
- Rencontres plus rares.
- Grandes distances entre certains groupes.
- Comportements particulièrement naturels.
- Observation exigeante.
- Écosystème persistant.

MODE 5 — SPAWN ABONDANT

- Nombre plus important d'animaux.
- Rencontres fréquentes.
- Groupes plus nombreux.
- Expérience accessible.
- Adapté aux joueurs souhaitant une partie plus dynamique.

MODE 6 — SPAWN EXTRÊME

Mode bac à sable permettant de multiplier artificiellement la population.

Multiplicateurs disponibles :

- x0,25
- x0,50
- x0,75
- x1
- x1,5
- x2
- x3
- x5
- x10

Adapter automatiquement la quantité d'animaux simulés aux performances disponibles.

MODE 7 — SPAWN PERSONNALISÉ

Le joueur peut régler chaque espèce indépendamment.

Exemples de paramètres :

- Activer ou désactiver une espèce.
- Population minimale.
- Population maximale.
- Densité.
- Taille moyenne des groupes.
- Proportion de mâles.
- Proportion de femelles.
- Proportion de jeunes.
- Distribution des âges.
- Variation des poids.
- Fréquence des apparences rares.
- Niveau de vigilance.
- Activité nocturne.
- Activité diurne.
- Fréquence de renouvellement.
- Reproduction virtuelle.
- Migration.
- Persistance.

MODE 8 — SPAWN SPÉCIAL BATTUE

Créer une population virtuelle spécifique à la session.

Options :

- Population existante de la réserve.
- Population générée pour l'événement.
- Population entièrement aléatoire.
- Population définie par scénario.
- Population personnalisée par l'organisateur.
- Espèces uniques.
- Plusieurs espèces.
- Présence de groupes familiaux.
- Présence d'individus rares.
- Présence d'animaux protégés.

MODE 9 — SPAWN PHOTOGRAPHIE

Créer un mode dédié à l'observation animale.

- Grande diversité d'espèces.
- Animaux entièrement protégés.
- Missions photographiques.
- Comportements sociaux fréquents.
- Apparitions saisonnières.
- Scènes naturelles rares.
- Animaux avec leurs petits.

MODE 10 — SPAWN SANDBOX

Créer un éditeur libre réservé aux parties personnalisées.

Permettre de générer :

- Un animal.
- Un groupe.
- Un troupeau.
- Une famille.
- Une meute.
- Des oiseaux.
- Des animaux rares.

Permettre également de :

- Mettre la simulation en pause.
- Modifier l'heure.
- Modifier la météo.
- Supprimer les animaux générés par l'éditeur.
- Réinitialiser une population.
- Modifier la vitesse du temps.
- Observer les comportements.
- Activer une caméra libre.

Désactiver les classements officiels pendant l'utilisation de ce mode.

==================================================
61. MENU COMPLET DE CONFIGURATION DU SPAWN
==================================================

Créer un véritable menu interactif.

POPULATION ANIMALE

Densité générale              [ 100 % ]
Densité des sangliers         [ 100 % ]
Densité des cerfs             [ 100 % ]
Densité des chevreuils        [ 100 % ]
Densité des daims             [ 100 % ]
Densité des renards           [ 100 % ]
Densité des lapins            [ 100 % ]
Densité des oiseaux           [ 100 % ]
Densité des prédateurs        [ 100 % ]

COMPORTEMENT

Réalisme des animaux          [ Ultra ]
Intelligence artificielle     [ Ultra ]
Mémoire des animaux           [ Activée ]
Groupes familiaux             [ Activés ]
Reproduction virtuelle        [ Activée ]
Vieillissement                [ Activé ]
Migration                     [ Activée ]
Réactions météorologiques     [ Activées ]
Variations individuelles      [ Activées ]
Comportements sociaux         [ Activés ]

GÉNÉRATION

Mode de population            [ Persistant ]
Renouvellement                [ Naturel ]
Graine du monde               [ 483926 ]
Apparences rares              [ Naturelles ]
Simulation hors écran         [ Activée ]
Population adaptative         [ Activée ]

BOUTONS

- Appliquer.
- Annuler.
- Réinitialiser.
- Enregistrer un préréglage.
- Charger un préréglage.
- Générer une nouvelle population.
- Prévisualiser les statistiques.

Chaque modification doit réellement affecter le fonctionnement du jeu.

==================================================
62. SPAWN DES VÉHICULES, PNJ ET DU JOUEUR
==================================================

Permettre plusieurs méthodes de démarrage.

SPAWN DU JOUEUR

- Dans son lit.
- Dans son salon.
- Devant sa maison.
- Dans son garage.
- Dans son véhicule.
- Au pavillon de chasse.
- Dans un motel.
- Dans un refuge.
- Dans un campement.
- À la dernière position enregistrée.
- Dans une propriété sélectionnée.
- À un point personnalisé en mode libre.

SPAWN DES VÉHICULES

- Garage personnel.
- Parking de la maison.
- Parking de la concession.
- Parking du pavillon.
- Station-service.
- Dernière position enregistrée.
- Parking public.
- Hangar.
- Point de livraison.

Les véhicules doivent apparaître avec leur état enregistré.

- Carburant.
- Kilométrage.
- Saleté.
- Dégâts.
- Couleur.
- Accessoires.
- Contenu du coffre.
- Position des portes.
- Remorque.
- État du moteur.

SPAWN DES PERSONNAGES

- Selon leur domicile.
- Selon leur emploi.
- Selon leur emploi du temps.
- Selon les événements.
- Selon les commerces ouverts.
- Selon les conditions météorologiques.

Ne jamais générer un véhicule à l'intérieur d'un autre véhicule.

Ne jamais générer un personnage dans un mur, sous le terrain ou devant une voiture en mouvement.

==================================================
63. ANIMAUX ULTRA-PHOTORÉALISTES
==================================================

La qualité visuelle des animaux doit constituer l'une des plus grandes priorités du jeu.

Chaque animal doit pouvoir être observé à quelques centimètres avec un niveau de détail spectaculaire.

Créer les modèles à partir de références anatomiques réalistes et d'assets originaux.

Utiliser plusieurs niveaux de détail.

LOD CINÉMATIQUE

- Géométrie très détaillée.
- Pelage individuel.
- Moustaches.
- Cils.
- Détails musculaires.
- Veines discrètes.
- Peau texturée.
- Sabots détaillés.
- Humidité des yeux.
- Détails des narines.
- Déformations naturelles.

LOD PROCHE

- Anatomie complète.
- Pelage dynamique optimisé.
- Expressions faciales.
- Animations musculaires.
- Matériaux haute définition.

LOD MOYEN

- Géométrie simplifiée progressivement.
- Pelage représenté par des cartes de poils.
- Animations complètes.
- Ombres optimisées.

LOD LOINTAIN

- Géométrie légère.
- Silhouette préservée.
- Couleurs cohérentes.
- Animations simplifiées.
- Aucun changement brutal d'apparence.

==================================================
64. FOURRURE ET PELAGE
==================================================

Utiliser un système de Groom ou une technologie équivalente pour les animaux proches.

Chaque espèce doit avoir son propre type de pelage.

CARACTÉRISTIQUES

- Longueur variable.
- Épaisseur variable.
- Densité variable.
- Orientation individuelle.
- Couleurs multiples.
- Sous-poil.
- Poils de couverture.
- Reflets naturels.
- Translucidité légère.
- Ombres internes.
- Variation de brillance.
- Irrégularités naturelles.

Le pelage doit réagir :

- Au vent.
- À la pluie.
- À l'eau.
- À la neige.
- À la boue.
- Aux mouvements.
- À la respiration.
- Aux changements de saison.

Lorsqu'un animal sort de l'eau :

- Ses poils deviennent plus foncés.
- Les poils se regroupent.
- Des gouttes tombent.
- L'animal peut se secouer.
- Le pelage sèche progressivement.

En hiver, certains animaux possèdent une fourrure plus épaisse.

Au printemps, prévoir une transition progressive de la mue.

==================================================
65. YEUX ET EXPRESSIONS ANIMALES
==================================================

Créer des yeux extrêmement réalistes.

Chaque œil comprend :

- Cornée.
- Iris.
- Pupille adaptée à l'espèce.
- Reflets environnementaux.
- Film humide.
- Paupières.
- Cils.
- Coins des yeux.
- Variation naturelle de couleur.

Animations :

- Clignement naturel.
- Mouvement indépendant du regard.
- Réaction à la lumière.
- Observation latérale.
- Changement de direction du regard.
- Fermeture progressive pendant le repos.

Créer également :

- Narines animées.
- Mouvements du museau.
- Mouvements des lèvres.
- Mastication.
- Déglutition.
- Vibrations des oreilles.
- Mouvements des joues.
- Salive discrète.
- Respiration visible dans le froid.

Les animaux doivent exprimer naturellement le calme, la curiosité, la fatigue, la surprise et la vigilance.

==================================================
66. SANGLIERS EXTRÊMEMENT RÉALISTES
==================================================

Créer plusieurs catégories de sangliers :

- Marcassins.
- Jeunes individus.
- Bêtes rousses.
- Laies.
- Jeunes mâles.
- Mâles adultes.
- Vieux mâles.
- Individus particulièrement imposants.

MODÉLISATION

- Corps massif.
- Épaules puissantes.
- Cou épais.
- Dos légèrement arqué.
- Groin humide.
- Narines mobiles.
- Oreilles couvertes de poils.
- Petits yeux brillants.
- Soies épaisses.
- Crinière dorsale.
- Défenses de tailles variables.
- Sabots divisés.
- Queue animée.
- Boue sur les flancs.
- Variations naturelles de couleur.
- Cicatrices anciennes discrètes.
- Différences de corpulence.

ANIMATIONS

- Marche lente.
- Trottinement.
- Course.
- Accélération progressive.
- Changements de direction.
- Reniflement.
- Fouissement du sol.
- Recherche de nourriture.
- Bain de boue.
- Frottement contre un arbre.
- Secouement du corps.
- Repos.
- Sommeil.
- Communication avec le groupe.
- Traversée d'un ruisseau.
- Passage dans les fougères.
- Franchissement d'un tronc.

SONS

- Grognements.
- Soufflements.
- Reniflements.
- Respiration.
- Bruit des sabots.
- Bruit de végétation.
- Bruit de boue.
- Communications entre individus.
- Sons différents selon l'âge.

Les marcassins doivent présenter un pelage rayé caractéristique adapté à leur stade de développement.

Les groupes familiaux doivent rester socialement cohérents.

==================================================
67. CERFS ET BICHES ULTRA-RÉALISTES
==================================================

Créer différents individus selon l'âge et la morphologie.

- Faon.
- Jeune biche.
- Biche adulte.
- Daguet.
- Jeune cerf.
- Cerf adulte.
- Cerf âgé.
- Grand cerf dominant.

DÉTAILS VISUELS

- Longues jambes.
- Musculature naturelle.
- Cou puissant chez certains mâles.
- Pelage brun variable.
- Poitrail.
- Ventre plus clair.
- Museau humide.
- Grandes oreilles mobiles.
- Sabots détaillés.
- Queue.
- Yeux expressifs.
- Taches saisonnières chez les jeunes.
- Pelage hivernal.

SYSTÈME DE BOIS PROCÉDURAUX

Créer des bois générés individuellement.

Paramètres :

- Longueur.
- Épaisseur.
- Courbure.
- Nombre de ramifications.
- Espacement.
- Symétrie.
- Asymétrie.
- Couleur.
- Texture.
- Usure.
- Petites irrégularités.
- Développement saisonnier.
- Présence de velours.
- Chute annuelle.
- Repousse.

Chaque cerf doit posséder des bois reconnaissables.

ANIMATIONS

- Broutage.
- Mastication.
- Rumination.
- Observation.
- Marche élégante.
- Trot.
- Galop.
- Saut.
- Repos couché.
- Lever du corps.
- Secouement des oreilles.
- Grattage.
- Interaction sociale.
- Comportements saisonniers.
- Brame.
- Interactions entre mâles.

Le brame doit disposer de plusieurs enregistrements ou sons originaux différents, avec réverbération naturelle dans les vallées.

==================================================
68. CHEVREUILS ULTRA-RÉALISTES
==================================================

Créer :

- Brocards.
- Chevrettes.
- Faons.
- Jeunes individus.

Caractéristiques :

- Corps fin.
- Jambes élancées.
- Grandes oreilles.
- Museau fin.
- Yeux noirs brillants.
- Pelage roux en été.
- Pelage gris-brun en hiver.
- Miroir clair à l'arrière.
- Petits bois variables chez les mâles.
- Morphologie individuelle.

Animations particulières :

- Déplacements rapides.
- Bonds naturels.
- Arrêts soudains.
- Observation.
- Mouvement indépendant des oreilles.
- Broutage.
- Toilettage.
- Communication.
- Repos dans l'herbe.
- Interactions entre les petits et leur mère.

==================================================
69. PRÉDATEURS ULTRA-RÉALISTES
==================================================

LOUPS

- Hiérarchies sociales cohérentes.
- Groupes familiaux.
- Communication vocale.
- Hurlements.
- Jeux entre individus.
- Toilettage.
- Repos collectif.
- Déplacements coordonnés.
- Protection des jeunes.
- Territoires persistants.

RENARDS

- Queue volumineuse.
- Pelage roux détaillé.
- Oreilles très mobiles.
- Déplacements souples.
- Reniflements.
- Curiosité.
- Bonds.
- Repos près des terriers.
- Activités nocturnes.

OURS

- Masse corporelle importante.
- Fourrure dense.
- Démarche lourde.
- Griffes détaillées.
- Mouvements musculaires.
- Recherche de nourriture.
- Grattage.
- Baignade.
- Repos.
- Comportements saisonniers.
- Interaction avec les oursons.

LYNX

- Grandes pattes.
- Oreilles avec pinceaux.
- Pelage tacheté.
- Queue courte.
- Déplacements silencieux.
- Sauts.
- Escalade.
- Observation.
- Repos sur les rochers.

==================================================
70. OISEAUX ET PETITS ANIMAUX
==================================================

Créer un système de vol réaliste.

Les oiseaux doivent pouvoir :

- Décoller.
- Atterrir.
- Planer.
- Battre des ailes.
- Se poser sur une branche.
- Marcher.
- Nager.
- Plonger.
- Nettoyer leurs plumes.
- Construire des nids.
- Communiquer.
- Se déplacer en groupe.

Les plumes doivent présenter une structure détaillée avec différentes couches.

Les canards doivent créer des ondulations à la surface de l'eau.

Les oiseaux doivent éviter les arbres, les bâtiments et les autres oiseaux.

Les écureuils doivent pouvoir grimper sur les troncs et sauter entre certaines branches.

Les lapins doivent pouvoir rejoindre leurs terriers et se reposer dans l'herbe.

Les petits animaux doivent contribuer à rendre le monde constamment vivant.

==================================================
71. SYSTÈME MUSCULAIRE ET LOCOMOTION
==================================================

Créer une locomotion animale avancée.

Utiliser :

- Squelettes adaptés à chaque espèce.
- Animation Blueprint.
- Motion Matching lorsque pertinent.
- Inverse Kinematics.
- Placement procédural des pattes.
- Déformation musculaire.
- Animation secondaire.
- Simulation des tissus mous.
- Adaptation aux pentes.
- Correction des intersections.
- Transitions fluides.

Chaque patte doit se poser correctement sur le terrain.

Les animaux doivent adapter leur posture :

- Aux montées.
- Aux descentes.
- Aux escaliers naturels.
- Aux sols glissants.
- Aux rochers.
- À la boue.
- À la neige.
- Aux cours d'eau.

Le poids du corps doit se transférer naturellement pendant les déplacements.

Lors d'un changement de direction, l'animal doit légèrement incliner son corps et ajuster ses appuis.

Interdire les rotations instantanées et les glissements artificiels.

==================================================
72. INTELLIGENCE ARTIFICIELLE ANIMALE AVANCÉE
==================================================

Chaque animal doit posséder un cerveau virtuel individuel.

Variables internes :

- Faim.
- Soif.
- Fatigue.
- Énergie.
- Température.
- Stress.
- Curiosité.
- Vigilance.
- Confiance.
- Mémoire.
- Sociabilité.
- Âge.
- Expérience.
- État physique.

Créer une architecture basée sur :

- Utility AI.
- Behavior Trees.
- State Machines.
- AI Perception.
- Navigation dynamique.
- Mémoire contextuelle.
- Système de stimuli.
- Gestion des priorités.
- Comportements collectifs.

Chaque animal analyse régulièrement son environnement et choisit une activité selon ses besoins.

Exemple de journée naturelle :

- Réveil.
- Étirement.
- Déplacement.
- Alimentation.
- Interaction sociale.
- Recherche d'eau.
- Repos.
- Observation.
- Toilettage.
- Nouveau déplacement.
- Sommeil.

Chaque animal possède une personnalité légèrement différente.

Deux animaux de la même espèce ne doivent pas systématiquement prendre la même décision.

==================================================
73. MÉMOIRE ET ÉMOTIONS ANIMALES
==================================================

Créer une mémoire à plusieurs niveaux.

MÉMOIRE COURTE

- Sons récents.
- Mouvements récents.
- Événements proches.
- Présence d'autres animaux.
- Changements soudains.

MÉMOIRE MOYENNE

- Perturbations récentes.
- Lieux déjà visités.
- Interactions sociales.
- Zones de repos.
- Conditions environnementales.

MÉMOIRE LONGUE

- Territoire.
- Groupe familial.
- Expériences passées.
- Habitudes saisonnières.
- Lieux familiers.

Les animaux doivent conserver temporairement les conséquences d'un événement stressant.

Le retour au calme doit être progressif.

Une région régulièrement perturbée peut voir ses habitudes animales évoluer au cours des journées virtuelles.

==================================================
74. REPRODUCTION, CROISSANCE ET VIEILLISSEMENT
==================================================

Créer un véritable cycle de vie animal.

Chaque animal peut :

- Naître.
- Grandir.
- Devenir indépendant.
- Développer sa morphologie.
- Atteindre l'âge adulte.
- Vieillir.
- Mourir naturellement.

Simuler la croissance progressivement.

Un jeune cerf observé pendant une année virtuelle peut devenir un adulte reconnaissable plusieurs années plus tard.

Conserver les caractéristiques individuelles.

Créer une transmission virtuelle de certaines caractéristiques visuelles :

- Couleur du pelage.
- Morphologie.
- Taille.
- Particularités physiques.
- Forme générale des bois.

Les populations doivent naturellement évoluer selon les saisons, les ressources et les limites écologiques du monde.

==================================================
75. ANIMAUX RARES ET EXCEPTIONNELS
==================================================

Créer des variations rares adaptées aux espèces.

- Albinisme.
- Mélanisme.
- Leucisme.
- Pelage pie.
- Colorations inhabituelles.
- Individus particulièrement grands.
- Individus particulièrement petits.
- Bois asymétriques.
- Bois atypiques.
- Marques naturelles uniques.

Chaque individu rare doit être persistant.

Créer un système de rareté :

- Commun.
- Peu commun.
- Rare.
- Très rare.
- Exceptionnel.
- Unique.

Les animaux rares peuvent être découverts, photographiés et enregistrés dans le carnet naturaliste.

Éviter les effets lumineux artificiels, les contours colorés et les marqueurs magiques.

Leur rareté doit être visible naturellement grâce à leur apparence.

==================================================
76. MEUTES DE CHIENS DE BATTUE
==================================================

Ajouter des races supplémentaires de chiens courants.

- Grand Bleu de Gascogne.
- Petit Bleu de Gascogne.
- Griffon Vendéen.
- Griffon Nivernais.
- Anglo-Français.
- Ariégeois.
- Porcelaine.
- Beagle-Harrier.
- Bruno du Jura.
- Basset Fauve de Bretagne.
- Grand Gascon Saintongeois.
- Chien de Saint-Hubert.

Permettre de posséder plusieurs chiens.

Tailles de meutes configurables :

- 1 chien.
- 2 chiens.
- 4 chiens.
- 6 chiens.
- 8 chiens.
- 10 chiens.
- 15 chiens.
- 20 chiens.
- 30 chiens en simulation avancée.

Chaque chien doit avoir :

- Son nom.
- Sa race.
- Son sexe.
- Son âge.
- Son collier.
- Son aboiement.
- Son apparence.
- Sa personnalité.
- Son propriétaire.
- Sa condition physique.
- Sa fatigue.
- Son niveau d'entraînement.
- Sa relation avec les autres chiens.

Les chiens doivent interagir entre eux.

Ils peuvent :

- Jouer.
- Se renifler.
- Courir ensemble.
- Dormir ensemble.
- Se suivre.
- Communiquer.
- Attendre leur propriétaire.
- Boire.
- Manger.
- Se secouer.
- Monter dans leur remorque.

Chaque chien doit avoir une voix légèrement différente.

Superposer les aboiements de manière naturelle selon la distance et l'environnement.

==================================================
77. CHENIL PROFESSIONNEL
==================================================

Créer un grand chenil personnalisable.

Équipements :

- Boxes individuels.
- Boxes collectifs.
- Niches.
- Paniers.
- Couvertures.
- Gamelles.
- Distributeurs d'eau.
- Réserves de nourriture.
- Portails.
- Clôtures.
- Parc d'exercice.
- Zone de lavage.
- Éclairage.
- Chauffage.
- Ventilation.
- Caméras.
- Rangements.
- Bureau.
- Infirmerie vétérinaire virtuelle.

Fonctionnalités :

- Nourrir tous les chiens.
- Remplir les gamelles.
- Nettoyer les boxes.
- Promener les chiens.
- Gérer les groupes.
- Consulter leur santé.
- Organiser leur repos.
- Personnaliser les colliers.
- Enregistrer les pedigrees fictifs.
- Adopter de nouveaux chiens.
- Organiser des séances d'éducation.

==================================================
78. COLLIERS GPS ET TABLETTE DE SUIVI
==================================================

Créer des colliers GPS virtuels personnalisables.

Couleurs :

- Orange.
- Jaune.
- Rouge.
- Bleu.
- Vert.
- Rose.
- Violet.
- Noir.

Créer un appareil GPS entièrement modélisé avec :

- Écran couleur.
- Boutons.
- Antenne.
- Batterie.
- Carte.
- Zoom.
- Liste des chiens.
- État de connexion.

Informations disponibles :

- Nom du chien.
- Position virtuelle.
- Distance.
- Vitesse.
- État de fatigue.
- Batterie du collier.
- Historique des déplacements.
- Statut.
- Dernière position connue.

Ajouter une application équivalente dans le smartphone du joueur.

==================================================
79. REMORQUES ET TRANSPORT DES CHIENS
==================================================

Créer plusieurs types de remorques :

- Petite remorque deux chiens.
- Remorque quatre chiens.
- Remorque six chiens.
- Remorque huit chiens.
- Grande remorque double essieu.
- Cellule de transport pour pick-up.
- Fourgon aménagé.

Ajouter :

- Portes individuelles.
- Grilles.
- Serrures.
- Charnières.
- Ventilation.
- Éclairage.
- Roues.
- Suspensions.
- Garde-boue.
- Plaques.
- Feux arrière.
- Rangements.
- Réserves d'eau.
- Compartiments.
- Tapis.
- Système de fixation.

Chaque chien doit pouvoir entrer et sortir grâce à une animation.

La remorque doit posséder une physique indépendante.

Elle doit suivre naturellement le véhicule, réagir aux bosses et modifier son comportement de conduite.

==================================================
80. POSTES ET AMÉNAGEMENTS DE LA RÉSERVE
==================================================

Créer différents aménagements entièrement modélisés.

- Miradors en bois.
- Tours d'observation.
- Cabanes surélevées.
- Postes couverts.
- Affûts photographiques.
- Bancs.
- Plateformes.
- Échelles.
- Passerelles.
- Abris.
- Panneaux numérotés.
- Panneaux de sécurité.
- Barrières forestières.

Ajouter un vieillissement visuel :

- Bois décoloré.
- Mousse.
- Humidité.
- Vis rouillées.
- Peinture usée.
- Petites fissures.
- Feuilles accumulées.
- Neige.
- Toiles d'araignées.

Le joueur peut monter, descendre, s'asseoir et observer le paysage.

Les structures doivent posséder des collisions précises et des animations d'interaction naturelles.

==================================================
81. AUTRES MODES DE JEU
==================================================

Ajouter également les modes suivants.

MODE CARRIÈRE

Progression complète avec argent, propriétés, réputation, véhicules et missions.

MODE CHASSE LIBRE

Accès immédiat aux réserves et aux équipements débloqués.

MODE APPROCHE

Expérience individuelle centrée sur la marche, l'exploration et l'observation.

MODE AFFÛT

Expérience contemplative depuis des installations virtuelles.

MODE PETIT GIBIER

Sessions dédiées aux espèces autorisées de petite taille.

MODE GIBIER D'EAU

Lacs, marais, oiseaux aquatiques, bateaux et chiens rapporteurs.

MODE MONTAGNE

Exploration des reliefs, météo difficile et animaux de haute altitude.

MODE SURVIE

Gestion approfondie de la température, de la faim, de la soif et du sommeil.

MODE GARDE FORESTIER

Protection de la réserve, recensement des animaux, entretien des infrastructures et assistance aux visiteurs.

MODE PHOTOGRAPHE ANIMALIER

Objectifs photographiques, concours et découverte des espèces.

MODE CONDUITE TOUT-TERRAIN

Exploration libre en pick-up, 4x4, quad et buggy.

MODE VIE À LA CAMPAGNE

Gestion de sa maison, de ses chiens, de ses véhicules et de ses activités quotidiennes.

MODE DIRECTEUR

Contrôle de la météo, des saisons, de la population animale et des événements pour créer ses propres scénarios.

MODE NATURE

Aucune mission obligatoire, aucune contrainte financière, uniquement la nature et l'exploration.

==================================================
82. PARAMÈTRES COMPLETS DE CRÉATION DE PARTIE
==================================================

Créer un écran de configuration ultra-complet.

-----------------------------------------------
NOUVELLE PARTIE
-----------------------------------------------

Nom de la partie        [ Ma réserve ]
Mode de jeu             [ Battue personnalisée ]
Réserve                 [ Black Pine Valley ]
Saison                  [ Automne ]
Mois                    [ Novembre ]
Heure                   [ 07h00 ]
Météo                   [ Dynamique ]
Température             [ Automatique ]
Vitesse du temps        [ x1 ]
Durée de session        [ Libre ]
Difficulté              [ Simulation ]

-----------------------------------------------
PARTICIPANTS
-----------------------------------------------

Nombre de chasseurs     [ 25 ]
Nombre de traqueurs     [ 8 ]
Conducteurs de chiens   [ 3 ]
Nombre de chiens        [ 20 ]
Nombre de véhicules     [ 18 ]
Comportement IA         [ Ultra-réaliste ]
Communications radio    [ Activées ]
Dialogues               [ Activés ]
Circulation             [ Activée ]

-----------------------------------------------
ANIMAUX
-----------------------------------------------

Mode de spawn           [ Persistant ]
Densité générale        [ 100 % ]
Sangliers               [ Activés ]
Cerfs                   [ Activés ]
Chevreuils              [ Activés ]
Daims                   [ Activés ]
Renards                 [ Activés ]
Lapins                  [ Activés ]
Oiseaux                 [ Activés ]
Prédateurs              [ Activés ]
Animaux rares           [ Activés ]
Groupes familiaux       [ Activés ]
Vieillissement          [ Activé ]
Reproduction            [ Activée ]
Mémoire animale         [ Activée ]

-----------------------------------------------
RÉALISME
-----------------------------------------------

Physique                [ Ultra ]
Animations              [ Ultra ]
Pelage                  [ Ultra ]
Intelligence animale    [ Ultra ]
Comportement social     [ Ultra ]
Météo réaliste          [ Activée ]
Saleté dynamique        [ Activée ]
Empreintes              [ Activées ]
Végétation interactive  [ Activée ]
Fatigue                 [ Activée ]
Faim et soif            [ Activées ]
Carburant               [ Activé ]
Usure                   [ Activée ]

-----------------------------------------------
DÉPART
-----------------------------------------------

Position initiale       [ Maison ]
Véhicule                [ Pick-up 4x4 ]
Propriété               [ Chalet forestier ]
Chien                   [ Labrador ]
Argent initial          [ 15 000 crédits ]
Équipements             [ Standard ]

-----------------------------------------------
INTERFACE
-----------------------------------------------

HUD                     [ Minimaliste ]
Boussole                [ Activée ]
Mini-carte              [ Désactivée ]
Marqueurs               [ Désactivés ]
Sous-titres             [ Activés ]
Aides                   [ Désactivées ]
Caméra                  [ Première personne ]

-----------------------------------------------

[ ENREGISTRER LE PRÉRÉGLAGE ]

[ RÉINITIALISER ]

[ RETOUR ]

[ COMMENCER LA PARTIE ]

==================================================
83. EXIGENCES ABSOLUES POUR LE RÉSULTAT FINAL
==================================================

Je veux un jeu dans lequel chaque sortie est différente.

Je veux pouvoir me réveiller chez moi à 6 heures du matin, entendre mes chiens aboyer, ouvrir mes volets, voir la pluie tomber, prendre un café, mettre mes bottes, ouvrir mon garage, démarrer mon pick-up, atteler ma remorque et rejoindre une battue avec plusieurs dizaines de participants.

Je veux pouvoir ouvrir les portes de ma voiture, voir mes mains sur le volant, entendre les essuie-glaces, regarder mes rétroviseurs, traverser des chemins boueux et observer les traces laissées par mes pneus.

Je veux pouvoir rencontrer les autres personnages, discuter avec eux, entrer dans le pavillon, boire un café et participer à une journée complète.

Je veux entendre les chiens au loin, les branches craquer, les feuilles bouger, les oiseaux s'envoler et les animaux traverser naturellement la végétation.

Je veux que les sangliers possèdent de véritables soies, que les cerfs aient des bois uniques, que les chevreuils bougent naturellement leurs oreilles et que les animaux respirent, clignent des yeux et réagissent au monde.

Je veux pouvoir reconnaître un animal plusieurs jours plus tard grâce à son apparence unique.

Je veux pouvoir personnaliser entièrement les populations, les saisons, les conditions météorologiques, les véhicules, les propriétés, les chiens et les événements.

Je veux que les animaux vivent même lorsque je ne suis pas présent.

Je veux que le monde donne constamment l'impression d'être vivant.

Chaque système doit fonctionner réellement.

Chaque bouton doit avoir une fonction.

Chaque véhicule doit être pilotable.

Chaque bâtiment principal doit être accessible.

Chaque animal doit posséder une intelligence artificielle.

Chaque interaction doit être animée.

Chaque sauvegarde doit conserver l'état du monde.

Privilégier une qualité graphique photoréaliste, des animations fluides, une direction artistique naturelle et une immersion maximale.

Développer progressivement toutes ces fonctionnalités en conservant une version jouable, optimisée et stable à chaque étape.
