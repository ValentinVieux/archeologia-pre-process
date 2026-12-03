---
name: audit-dataset
description: >
  Auditer un dossier de données vecteur archéologiques et classifier interactivement
  les noms d'entités inconnus dans la taxonomie maîtresse (taxonomy/entities.yaml,
  taxonomy/aliases.yaml). Utiliser quand l'utilisateur dit « audite ce dataset »,
  « auditer le dossier », « classifie les entités », « nouvelles données des
  archéologues », « audit this dataset », « classify unknown names », ou fournit le
  chemin d'une nouvelle livraison.
argument-hint: <chemin-du-dossier-dataset>
entrees:
  - "livraison vecteur brute (dossier local ou raw/ d'une zone du Drive `data/zones`, ou `zones/_inbox/<livraison>/`)"
sorties:
  - "audits/<nom-normalise>/ (audit.json + report.html + galerie_<champ>/index.html, régénérables)"
  - "taxonomy/aliases.yaml (append-only) + entités candidates (commit proposé)"
suivant: [prepare-zone-training]
---

# Audit d'un dataset + classification des noms inconnus

Interagir avec l'utilisateur en français. Toute écriture dans `taxonomy/` suit les
règles de CLAUDE.md § Taxonomie (regex des ids, candidate-only, aliases append-only,
validation post-édition).

## Étape 1 — Résoudre les entrées
- Chemin du dataset : depuis l'argument ; sinon le demander. Vérifier que le dossier
  existe. Une livraison reçue et pas encore auditée vit dans `zones/_inbox/<livraison>/`
  (convention 2026-10-28 ; il n'y a plus de v1) : `zones/index.html` → vue « Non utilisé »
  et le bloc `inbox` d'`inventaire.json` listent ce qui attend. `<dataset-name>` = nom du dossier normalisé comme `normalize()` de scan.py :
  accents supprimés, minuscules, runs non alphanumériques fusionnés en un seul `_`,
  `_` de bord retirés, repli `dataset` si vide.
- Lire en entier `taxonomy/entities.yaml` et `taxonomy/aliases.yaml`.
- **Travailler sur D:, jamais sur G: en place** (rapidité + règle Drive) : `Get-PSDrive` G et D (DriveFS meurt souvent :
  `launch.bat`), brouillon `D:rouillons\<zone>_audit\` + `CHANTIER.md` dès la création ; copier les VECTEURS livrés
  (+ sidecar `.cpg` si le manifest le demande, jamais sur G:) et le MNT de `raw/MNT/` (robocopy /MT:16) : la galerie lit
  le MNT ~100 fois, par DriveFS c'est 3 à 5 fois plus lent.

## Étape 2 — Lancer l'audit Python
Exécuter la commande de CLAUDE.md § Commands avec `--no-open` :
`.venv\Scripts\python.exe -m audit "<chemin>" --no-open`
En cas d'échec : s'arrêter et rapporter l'erreur. Ne JAMAIS parser les fichiers du
dataset soi-même en secours.

## Étape 3 — Collecter les inconnus
Lire audit.json au chemin exact imprimé par l'Étape 2 (ligne `Sorties :` du stdout —
ne pas recalculer le nom normalisé) → candidats dont `match` est `null`.
Re-vérification défensive (idempotence) : écarter tout candidat dont la forme
normalisée correspond déjà à un alias, un ignored, un id d'entité, un label_fr ou une
classe Roboflow. S'il ne reste rien : afficher le tableau récap (Étape 8) et s'arrêter.

## Étape 3bis — Galerie de jugement sur le relief (OBLIGATOIRE, règle utilisateur 2026-10-29)
Avant toute question de mapping, l'utilisateur doit VOIR ce qu'il classe : chaque valeur du champ
de typologie illustrée sur le relief, suivie d'exemples de la ou des entités de rapprochement
pris dans les autres zones. Procédure standard :
1. Écrire les propositions dans un JSON `{valeur: "entite[|entite_de_reference ...]"}` (scratchpad) :
   le premier id = la proposition (badge), les suivants = références à montrer en plus ;
   `"ignorer"` pour une valeur sans entité. Les valeurs déjà connues y figurent aussi avec leur
   mapping existant : on juge tout.
2. `tools\galerie_audit.py <vecteur> --champ <champ> --mnt <raw/MNT de la zone ou dalles IGN>
   --propositions <json> --references-auto "<racine zones>" --legende <champs utiles> --ouvrir`
   (CLAUDE.md § Commands). Pas de MNT livré → `telecharger_dalles_ign.py` d'abord. Les références
   viennent de `zones/inventaire.json` (couche de même nom dans le GPKG courant + dossier MNT) :
   régénérer l'inventaire s'il est antérieur au dernier dépôt. Sortie :
   `audits/<nom>/galerie_<champ>/index.html` (régénérable, non commitée). **Cache d'images** (2026-11-25) : les pixels
   sont nommés d'après (MNT, fenêtre, indices, recette) et réutilisés — la 1re génération coûte ~10 min, les suivantes
   (mapping, légende, ensembles changés) quelques secondes. NE JAMAIS supprimer le dossier de sortie pour régénérer ;
   une recette d'indice modifiée = monter `RECETTE` dans galerie_audit.py. Lancer la 1re génération en tâche de fond
   PENDANT qu'on prépare les questions.
3. Affichage standard, ne pas en dévier : par valeur, effectif, badge de proposition, jusqu'à 3
   exemples, chacun = PLANCHE de 5 indices dans cet ordre : ombrage 315°/45°, relief local ±0,5 m
   (r = 10 m), SVF r = 10 m (0,7-1), LD anneau 5-10 m (étirement fixe 0,5-1,8 de generer_ld),
   VAT combiné (recette CVAT de repeindre_dataset) ; contour rouge de l'entité = calque SVG
   MASQUABLE (case « annotations » ou touche A, exigence utilisateur), échelle 50 m toujours
   visible, légende fid · taille · champs ; chaque indice se masque aussi par sa case. Puis, par
   entité de référence, jusqu'à 2 exemples par zone dans 2 zones (cadre vert, zone en légende) ;
   un LD 8 bits livré s'affiche tel quel en un panneau. SVF/LD/VAT exigent rvt (plugin rvt-qgis).
4. `--zone <zone_id>` quand la livraison est déjà une zone (ses propres entités ne sont pas une référence). Lire la
   section « ensembles » AVANT les valeurs : une paire de types qui se touchent (motte + enceinte + fossé) pose la
   question « un site en plusieurs couches → classe d'ensemble ou classes séparées ? ». Tous les cas d'une paire rare
   (≤ 6) sont montrés ; la colonne « suit le contour » compte les paires où un tracé double le contour de l'autre
   (> 80 % à moins de 5 m : le même fossé tracé deux fois — 62/105 « enclos + fossé » en Bretagne). Chaque image porte
   sa légende (rouge = entité et son type, bleu = 2e type de la paire, tireté orange = voisines par type).
5. **Ré-audit d'une zone déjà auditée** (0 inconnu) : propositions = mappings existants, on juge TOUTES les valeurs ;
   signaler un alias devenu discutable (entité plus précise créée depuis, ex. « enclos funéraire » → enclos alors que
   `enclos_funeraire` existe : l'alias ne se modifie pas, l'écart se règle dans la config vecteurs_<zone>.yaml) ; et
   inventorier `training/vecteurs/` de la zone : les annotations déjà retravaillées (emprises, ajouts manuels —
   Bretagne : 174 enclos ajoutés à la main en 2026-08) sont la base, pas les seuls tracés livrés. Les montrer dans une
   2e galerie (`--champ source`, `--ensembles 0`) puis dans un projet QGIS de revue (copie locale modifiable, champ
   `origine` : fermeture auto / humain avec tracé livré / ajout sans tracé livré, couche des recouvrements à vérifier,
   tracés livrés en ligne) ; après la revue : diff contre l'original (disparues / nouvelles / modifiées, géométries
   invalides, attributs vides remplis), recherche des défauts de même forme (aire / enveloppe convexe < 0,6 = bande qui
   suit un fossé), dépôt en v<N+1> À CÔTÉ de la v<N> (staging, robocopy, sha256 relu) + note DÉCISION au manifest.
6. **Avant de donner le lien de la galerie** (règle utilisateur 2026-11-30) : écrire dans le chat un RÉSUMÉ de ce
   qu'il va observer — d'où viennent les données (source, type de géométrie, CRS, porteur de la typologie : champ ou
   couches), comment la page est organisée (sections dans l'ordre, nombre de valeurs et d'exemples, indices, couleurs),
   ce que montrent les ensembles et les références, les LIMITES connues (exemples hors MNT et pourquoi, références
   absentes, positions approximatives, doublons entre couches), et ce qu'on attend de lui en la regardant (les
   décisions à prendre). Y mettre aussi les CARACTÉRISTIQUES TECHNIQUES (précision utilisateur 2026-11-30) : MNT de
   la galerie (source, millésime si connu, résolution, CRS, licence), MNT des références et leurs zones, taille des
   fenêtres, paramètres de chaque indice, géométries et tailles des entités par valeur/couche, nombre d'exemples
   rendus / hors MNT. Dire explicitement QUI a produit chaque raster (précision utilisateur 2026-11-30) : le MNT vient
   de tel service, les indices sont CALCULÉS PAR NOUS (galerie_audit, rvt) avec des recettes fixes communes à toutes
   les galeries — pour le jugement, pas la chaîne du plugin (l'entraînement recalculera avec elle) — ; un indice
   LIVRÉ par la source (LD, SVF…) se signale comme tel. Le lien vient APRÈS ce résumé, puis les questions.
   **Couverture LiDAR** (demande utilisateur 2026-12-03, juger la qualité de la donnée) : zone FRANÇAISE (LiDAR HD IGN)
   = copier les seules dalles MNT sous les fenêtres d'exemples (gabarit `D:\brouillons\bretagne_35_audit\dalles_couverture.py`),
   `tools\couverture_lidar.py` dessus EN FOND, puis `galerie_audit --couverture <sortie>\couverture.vrt` (panneau en plus,
   les indices en cache ne sont pas refaits). Zone sans nuage de points classé (MNT étrangers livrés en raster) :
   la page affiche d'elle-même « couverture LiDAR non disponible » — le dire dans le résumé.
7. Les questions de l'Étape 5 citent la section de la galerie (`#v-<k>-<valeur>`) et se posent
   avec la galerie ouverte ; l'utilisateur peut regrouper ou scinder au vu des vignettes.

## Étape 4 — Clusteriser les variantes
Grouper les inconnus dont les formes normalisées sont identiques ou trivialement
proches (pluriel en `s`, ponctuation). Un cluster = une décision, mais chaque chaîne
brute du cluster recevra sa propre ligne dans aliases.yaml.

## Étape 5 — Proposer les classifications (EN CHAT : l'utilisateur refuse la fenêtre de questions)
Toutes les questions en UNE liste numérotée, chacune avec la recommandation et la raison (« → Recommandé : … »), pour
une réponse groupée (« 1 oui, 2 A… »). Une question qui porte sur un site précis donne ses coordonnées L93 et la
section de la galerie.
Pour chaque cluster, choisir un meilleur candidat en comparant la forme normalisée aux
ids, label_fr, alias et classes Roboflow existants. Options (≤ 4) :
1. Meilleure entité candidate — libellé « id (label_fr) »
2. Alternative plausible s'il y en a une
3. « Nouvelle catégorie »
4. « Ignorer (pas une entité) »
Dans le texte de la question : les chaînes brutes, leurs sources (fichier / couche /
champ) et les comptes d'occurrences tirés d'audit.json. Une réponse libre = un id à
valider contre entities.yaml.

## Étape 6 — Nouvelle catégorie
Si « Nouvelle catégorie » : proposer dans une question de suivi
- `id` : français translittéré ASCII snake_case, regex `^[a-z][a-z0-9_]*$`
- `label_fr` : label français accentué
- `morphology` : circulaire | lineaire | zone — inférée des types géométriques
  d'audit.json si disponibles, sinon du nom
- `status: candidate` — TOUJOURS. Ne jamais créer `canonical`, ne jamais remplir
  `plugin_entity_id` ni `roboflow_classes` (promotions manuelles).
Laisser l'utilisateur accepter ou ajuster avant d'écrire quoi que ce soit.

## Étape 7 — Persister
- Ajouter les entités candidates à `taxonomy/entities.yaml` (append en fin de liste).
- Ajouter une entrée par chaîne brute à `taxonomy/aliases.yaml` : section `aliases:`
  ({raw, entity_id, source_dataset, context, decided}) ou `ignored:`
  ({raw, source_dataset, decided}). Ne jamais modifier les lignes existantes.
- Valider les deux fichiers (règles CLAUDE.md § Taxonomie). Si invalide : corriger sa
  propre édition avant de continuer.

## Étape 8 — Régénérer + récapituler
- Relancer la commande de l'Étape 2 (audit.json/report.html reflètent les mappings).
- Afficher un tableau : nom(s) brut(s) | décision (entity_id, « NOUVEAU (candidate) »
  ou « ignoré ») | occurrences ; puis les comptes (mappés / nouveaux candidats /
  ignorés / inconnus restants — doit être 0).
- Proposer (sans l'exécuter d'office) :
  `git add taxonomy && git commit -m "taxonomy: map <N> aliases from <dataset-name>"`
- Si la livraison venait de `zones/_inbox/` : proposer (décision utilisateur, déplacement
  interne au Drive = métadonnées, 0 octet) la création de sa zone `<region>/<dept>_<site>/`
  — `manifest.yaml` (notes typées, pas de contact dans le dépôt), `raw/<livraison>/`,
  `raw/docs/`, `raw/archives/` pour le zip d'origine — puis régénérer
  `tools\inventaire_donnees.py --verif` et `tools\build_site_donnees.py`. Rien ne reste
  dans `_inbox/` sans une note qui dit pourquoi.
- **Notion d'équipe** (règle 2026-11-16) : invoquer `/archeologia:notion` — la ligne de la
  zone dans « Zones d'étude » (Données dispo en mots simples, lien drive, une note si la
  livraison pose problème) ; montrer avant, écrire après accord, relire après.
- Si la zone est destinée à l'entraînement : proposer d'enchaîner sur
  `/prepare-zone-training`.

## Garde-fous
- Chaque mapping est validé par l'utilisateur — ne jamais écrire un alias en silence,
  même pour un match quasi exact.
- Création d'entités : candidate uniquement. Aliases : append-only. Jamais de
  renommage ni de suppression.
- L'idempotence vit dans aliases.yaml (y compris `ignored:`) — relancer la skill sur
  le même dataset doit poser zéro question.
- Journal des décisions = provenance d'aliases.yaml + historique git. Ne pas créer de
  fichier de log séparé.
