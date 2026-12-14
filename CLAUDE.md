# CLAUDE.md

Préprocessing des données d'entraînement des modèles CV RF-DETR (données et corpus sur le Drive,
modèles consommés par le plugin QGIS `archeologia-pipeline`). Des archéologues de toute
la France envoient des datasets vecteur hétérogènes ; ce repo les audite et uniformise
les nommages vers une taxonomie maîtresse.

Dépôts voisins : le plugin `archeologia-pipeline` (consommateur des modèles, cf. « Skills partagés » plus bas) et
`C:/projets/Archeologia/archeologia-infra` (calcul distant + publication Géoplateforme des indices) — un sujet de flux ou
de publication ne se traite pas ici. La carte complète (rôles, routage, ce qui circule, secrets) est le skill partagé
`/archeologia:depots` : l'invoquer dès qu'une demande touche un autre dépôt.

Deux couches : un outil Python **déterministe** (audit.json + rapport HTML statique par
livraison) et une couche sémantique pilotée par Claude (skill `/audit-dataset`) qui mappe
les noms bruts sur la taxonomie, avec validation humaine de chaque décision.

## Commands (Windows — ne jamais activer le venv, appeler son python directement)

```
# Tous les outils répondent à --help ; seules les options MATÉRIELLES sont listées ici (gardé par tests\test_doc_cli.py)
.venv\Scripts\python.exe -m audit "<dataset-path>" [--no-open] [--distinct-cap 30] [--value-cap 100]   # audit d'une livraison ; relever les deux plafonds quand un champ de typologie dépasse 30 valeurs (44 : 139 types)
.venv\Scripts\python.exe tools\galerie_audit.py <vecteur> --champ <Type> --mnt <dalles|raster> [--propositions <json>] [--references-auto "<racine zones>"] [--n 3] [--ref-n 2] [--ref-zones 2] [--indices ombrage relief svf ld cvat] [--legende <champs>] [--valeurs <v> ...] [--zone <zone_id auditée>] [--ensembles 20] [--couverture <couverture.vrt>] [--ouvrir]  # galerie de JUGEMENT d'un audit (étape 3bis OBLIGATOIRE de /audit-dataset, règle 2026-10-29) : planche standard de 5 indices par exemple (ombrage, relief local, SVF, LD, VAT combiné — rvt du plugin rvt-qgis), annotation en calque SVG masquable (touche A), échelle 50 m, page à sommaire latéral (pavé numérique 2/8 = valeur suivante/précédente, 1-6 = un seul indice en grand, 0 = tous, clic = vue agrandie avec comparaison épinglée P, décision par valeur G/I/N exportable, ? = raccourcis ; bandeau bleu « ZONE ÉTUDIÉE » / fond vert « RÉFÉRENCE — <zone> » sur chaque exemple ; panneau « couverture » (touche 7) = produit COUVERTURE du plugin sur les exemples de la zone étudiée (tools\couverture_lidar.py sur les seules dalles des exemples, France IGN ; rouge < 30 %), sinon la page dit « couverture LiDAR non disponible » ; carte de situation repliable en tête : emprise, exemples, références — Leaflet incrusté, fond Esri en ligne, contours seuls hors ligne), puis exemples des entités de rapprochement pris dans les autres zones via zones/inventaire.json (--zone = la zone auditée, exclue) ; annotations voisines en tireté orange sur chaque vignette ; section « ensembles » = paires de types DIFFÉRENTS à moins de 20 m (un site tracé en plusieurs couches : motte + enceinte + fossé, 2026-11-24 ; tous les cas d'une paire ≤ 6, colonne « suit le contour » = doublons probables) ; légende des couleurs sous chaque image ; CACHE d'images par (MNT, fenêtre, indices, RECETTE) : ne jamais vider la sortie, la 2e génération ne coûte que la page ; dalles nommées _<X>_<Y>_ = coin NW ; sortie audits/<nom du dossier>/galerie_<champ>/
.venv\Scripts\python.exe tests\run_all.py                        # TOUS les auto-tests (la porte de parité venv_onnx se lance à part, cf. bloc bench)
.venv\Scripts\python.exe tools\dispatch_roboflow.py <attr.json> <zips> <staging>  # cf. /dispatch-roboflow
.venv\Scripts\python.exe tools\inventaire_donnees.py [--verif] [--complet] [--sans-model-training] [--sans-d] [--sha1] [--rasters] [--out <inventaire.json>]  # --rasters = ouvre chaque raster de raw/ (RASTER_ILLISIBLE ; après chaque dépôt et une fois par mois ; long, et lit chaque fichier par DriveFS : vérifier la place sur C: avant, jamais encore lancé sur tout le Drive) ; NOTE_PERIMEE = note à traiter dont la condition est déjà remplie ; inventaire.json = SEULE source du site des zones (zones, datasets, corpus, runs, modèles, incohérences, non utilisé, local D:) ; lecture seule, cache incrémental D:\training-models\_cache_inventaire (--complet = tout reparcourir ; model-training à froid ≈ 27 min), AUCUNE donnée personnelle (masquage contrôlé par --verif, CONFORME requis) ; sortie par défaut <zones>\inventaire.json ; puis build_site_donnees
.venv\Scripts\python.exe tools\build_site_donnees.py "<zones>\inventaire.json" [-o <index.html>] [--veille <sources.json>]  # site autonome des données (zones\index.html, ouvrable d'un double-clic depuis le Drive) depuis l'inventaire ; régénérer après tout dépôt de zone/dataset/modèle ; vue « Carte » = un marqueur par zone à son `emprise` (calculée par l'inventaire : centiles 1–99 des entités du GPKG d'entités, sinon des vecteurs livrés), palier d'avancement 0–6 et chaîne détaillée par dossier, Leaflet incrusté depuis tools\vendor\leaflet-1.9.4, fonds en ligne servis sans clé en file:// (Esri, ombrage LiDAR HD IGN — pas CARTO) ; le tableau de bord porte la même carte sous les chiffres clés (notes repliées par type, arbitrages toujours visibles) ; sélecteur « Style » du bandeau = 4 directions artistiques (jeux de jetons CSS `:root[data-da=…]`, clair + sombre, contrastes AA vérifiés par l'audit UI/UX du 2026-11-16) ; vue « Sources externes » = veille de données ouvertes docs\veille_donnees_<date>\sources.json (la plus récente par défaut, images incrustées) ; spec docs/superpowers/specs/2026-10-28-site-donnees-design.md
.venv\Scripts\python.exe tools\milieu_worldcover.py <entree.gpkg> <sortie.gpkg> [--couche C] [--tampon 30] [--seuil-foret 50]  # milieu de chaque entité (foret/ouvert/bati/eau) d'après ESA WorldCover 2021 10 m (CC BY 4.0, dalles 3° en cache D:\training-models\_cache_worldcover) : wc_arbre_pct dans un tampon, pour comparer une classe selon son environnement (galerie par strate pays × milieu)
.venv\Scripts\python.exe tools\build_haye_gpkg.py [--out <dossier>]  # reconstruit le GPKG de 54_foret_de_haye
.venv\Scripts\python.exe tools\build_fontainebleau_gpkg.py <source> [--out <dossier>]  # reconstruit le GPKG de 77_fontainebleau (Digit_*.shp)
C:\OSGeo4W\bin\python-qgis.bat tools\projet_qgis.py <sortie.qgs> [--dalles nom=<dossier|glob>] [--raster nom=<tif|vrt>] [--vecteur nom=<gpkg>:<couche>[@<champ>][#<champ>][!<valeur>]] [--ligne nom=<gpkg>:<couche>]  # PROJET QGIS de jugement (règle utilisateur 2026-11-16 : toute donnée à juger se livre en .qgs, dalles regroupées en UNE couche VRT vérifiée) ; points = petit point plein à liseré blanc, lignes/polygones = contour rouge, `#champ` = une couleur par valeur avec effectifs en légende (style validé par l utilisateur 2026-11-16) + catégorie « autres / ajouts » pour qu'une entité dessinée pendant la revue reste visible, étiquette `@champ` (un CHAMP, le .bat déforme `||` ; l appeler par subprocess Python, pas depuis Bash : chemins à espaces), AUCUNE source sur G: (le Drive se démonte : couche « inutilisable » à l'ouverture, vécu 2026-11-26) — copier d'abord sur D: à côté du projet ; rasters en dessous dans le groupe « Indices » MUTUELLEMENT EXCLUSIF (un seul indice coché à la fois, règle utilisateur 2026-11-18), chemins relatifs ; refus si le .qgs existe ; TOUJOURS le Python de QGIS 3.44 (OSGeo4W, la version qu'ouvre l'utilisateur) : un projet écrit par QGIS 4.0.3 ne se charge qu'en partie dans 3.44 (constaté 2026-11-17)
C:\OSGeo4W\bin\python-qgis.bat tools\run_plugin.py --mnt <dossier de dalles MNT> --sortie <dossier> --entites <id> [<id> ...] [--indices LD SLRM ...|tous] [--cfg <chemin.pointé>=<valeur>] [--seuil <entité>=<valeur>] [--nom <analyse>]  # --seuil = seuil de confiance surchargé d'une entité, comme le réglage avancé de l'interface (ex. tumulus=0.05 pour voir sous le seuil déployé) ; --indices sans --entites = run d'indices seul (choisir les indices d'un dataset) ; --cfg = réglage de la config du plugin (ex. rvt_params.slrm.radius_m=15, processing.tile_overlap=55 : marge entre dalles, 20 % = 200 m à 0,5 m, à relever pour un rayon plus grand) : les VARIANTES d'indices se font ainsi, par le plugin ; PIPELINE DU PLUGIN hors interface (règle utilisateur 2026-11-17 : tout test de détection se rend COMME le plugin) : mode « MNT existants », entités cochées comme dans l'interface (resolve_runs_from_entities), indice + détection + seuils + fiabilité + livrable/projet.qgs écrit par son qgs_writer ; amorçage hors écran = dev/rendu_hors_ecran.py du plugin ; à lancer par subprocess Python
.venv\Scripts\python.exe tools\build_mines_vosges_gpkg.py <raw> <sortie.gpkg>  # inventaire minier 67_68 (3 .xls, ogr2ogr XLS) -> points EPSG:2154 ; Lambert I carto / II étendu détecté ligne par ligne d'après Y (en-tête X(L2E) faux), lignes écartées dans la couche `ecartees`
.venv\Scripts\python.exe tools\slice_zone.py <config.yaml> [--out <dossier>] [--seed N] [--split-depuis <split_manifest.yaml>]  # tuiles 648px + split spatial (cf. configs\) ; --split-depuis = reprendre l'affectation blocs->split d'un manifest antérieur (jamais re-tirer un split)
.venv\Scripts\python.exe tools\slice_carres.py configs\tumulus_carres_<zone>_ld648_<gsd>_v1.yaml [--out <dossier_datasets>] [--refaire] [--carres c1 c2]  # zone revue PAR CARRÉS (annotation exhaustive dans des carrés seulement, chantier tumulus 2026-12) : un dataset slice_zone par carré et par grille (NW puis SE : une grille seule laisse une bande non couverte), indice ROGNÉ au carré, `gsd_m` plus fin que l'indice = agrandissement INTER_LINEAR comme le plugin, carré ENTIER dans un split (`splits:`, slice_zone `split_impose`), options slice_zone `min_part_objet` (morceau d'objet trop petit non annoté) et couche `ecarter_tuile` (toute tuile qui la touche est écartée) ; verif_dataset CONFORME exigé par dataset, reprise idempotente ; écrit <rasters_out>\<serie>_corpus_datasets.yaml = la liste `datasets:` de la recette de corpus (en valid/test la grille SE est restreinte à la bande que la NW ne couvre pas) ; --carres = essai sur un échantillon
.venv\Scripts\python.exe tools\build_zone_gpkg.py configs\vecteurs_<zone>.yaml <source> [--out <dossier>]  # GPKG entités depuis livraison auditée
.venv\Scripts\python.exe tools\verif_zone_gpkg.py configs\vecteurs_<zone>.yaml <source> <gpkg>  # boucle de vérification du GPKG
.venv\Scripts\python.exe tools\verif_dataset.py <dataset> [--gpkg <chemin>]  # boucle de vérification d'un dataset découpé
.venv\Scripts\python.exe tools\upload_roboflow_split.py <dataset> --workspace <id> --projet <id> [--suffixe-classes <site>] [--test] [--dry-run] [--eviter <ids>] [--paralleles 10]  # upload split IMPOSÉ (clé : env ROBOFLOW_API_KEY) ; JAMAIS --batch ; reste : --help
.venv\Scripts\python.exe tools\purge_roboflow_zone.py <zone_tag> --workspace <id> --projet <id> [--dry-run] [--oui]  # purge par tag AVANT re-upload d'un lot rectifié (corbeille+dédup parées, cf. /upload-roboflow)
.venv\Scripts\python.exe tools\recaler_lignes.py configs\recalage_<zone>.yaml <gpkg> <raster> [--out <dossier>]  # recalage des lignes sur le relief (méthode B)
.venv\Scripts\python.exe tools\verif_recalage.py configs\recalage_<zone>.yaml <gpkg_source> <gpkg_recale> <raster>  # boucle de vérification du recalage
.venv\Scripts\python.exe -m tools.review_recalage <gpkg_recale> <raster> [--decisions <yaml>] [--port 5175]  # app locale de revue/édition (décisions YAML, jamais le GPKG ; --decisions = YAML jetable pour tester sans écraser)
.venv\Scripts\python.exe tools\analyse_corrections.py <decisions.yaml> <gpkg_recale>  # typologie des corrections + suggestions de paramètres
.venv\Scripts\python.exe tools\appliquer_decisions.py <gpkg_source> <gpkg_recale> <decisions.yaml> [--out <gpkg_final>] [--recale-depuis <gpkg_revu>]  # GPKG final (décisions humaines appliquées ; --recale-depuis si l'algo a re-tourné après la revue)
.venv\Scripts\python.exe tools\verif_application.py <gpkg_source> <gpkg_recale> <decisions.yaml> <gpkg_final> [<gpkg_reference>]  # boucle de vérification de l'application (référence = le --recale-depuis du producteur, sinon verdict faux)
.venv\Scripts\python.exe tools\coco_a_gpkg.py <payload> <sortie> --classes <c1> ... [--forme bbox|ellipse] [--fusion SRC=DST ...] [--rasters]  # GPKG EPSG:2154 depuis un payload COCO dispatché — --forme ellipse OBLIGATOIRE pour le corpus fours ; uid=split:annotation_id, dalles LHD = coin NW (vérifié WFS IGN)
.venv\Scripts\python.exe tools\verif_coco_a_gpkg.py <payload> <sortie> [--fusion SRC=DST ...]  # boucle de vérification (recompte + regéoréf indépendants) — RÉPÉTER les --fusion du producteur, sinon verdict faux
.venv\Scripts\python.exe tools\corriger_georef_dalles.py <gpkg> <dossier_dalles> <gpkg_sortie> [--gsd 0.5] [--cote 1000]  # corrige les annotations issues de dalles LD « à marge » (2 201 px = km + 50 m géoréférencé comme 1 000 m : compression 10 % vers le NW, ±50 m aux bords — découverte 2026-09-06, haut_doubs/ales/la_capelle) ; refuse d'écraser ; vérifier par corrélation ANCIEN/NOUVEAU (cf. /revue-annotations)
.venv\Scripts\python.exe tools\revue_auto_annotations.py <gpkg> <raster> [--couches c1 c2] [--diam-min 3] [--diam-max 60]  # revue AUTOMATIQUE avant découpe (tailles, allongement, invalides, doublons IoU≥0,5, hors raster, NoData, taille FIXE = boîtes synthétiques) ; verdict RAS / À VOIR (exit 2) ; ne modifie rien
<venv_onnx du plugin>\python.exe tools\verif_parite_onnx.py <best.pth> <best.onnx> <dossier_tuiles> --resolution <res> --seuil <déployé> [--n 120]  # parité de DÉCISION PyTorch/ONNX d'un modèle de détection sur N tuiles de test (même prétraitement que la porte du plugin ; appariement classe + boîte + score) — CONFORME requis avant installation (la porte d'export ne teste que 2 images) ; PYTHONIOENCODING=utf-8
.venv\Scripts\python.exe tools\verif_poids_evalues.py <data/models du plugin> [--strict]  # GARDE-FOU best_ema/best_total (2026-09-14) : les poids livrés (weights/best.pth) sont-ils CEUX qu'a mesurés chaque entrainement/evaluation*/ ? Preuve par la TAILLE (`_meta.modeles.<nom>.taille_octets` d'appariements.json — elle survit à la purge du brouillon qui portait le checkpoint, et les 3 checkpoints d'un run rfdetr ont des tailles distinctes) puis par l'empreinte. Verdicts : CONFORME / CONFORME_TAILLE (présomption) / AUTO_REFERENCE (l'éval a mesuré le fichier livré : ne prouve rien) / SUSPECT (exit 2 : les chiffres publiés ne décrivent pas le modèle installé) / INDÉTERMINABLE ; --strict n'accepte que CONFORME. Seule l'entrée du modèle est lue, jamais une baseline ; auto-test tests\test_verif_poids_evalues.py
.venv\Scripts\python.exe tools\temoin_couche.py <gpkg> <couche> [--comparer <temoin.txt>]  # témoin d'intégrité (effectif + sha256 WKB) avant/après tout run long sur une couche que l'utilisateur édite dans QGIS ; DIFFÉRENT = relancer (exit 1)
.venv\Scripts\python.exe tools\dedup_annotations.py <gpkg> <gpkg_sortie> [--iou 0.5] [--couches c1 c2]  # supprime les annotations en double (IoU boîtes ≥ --iou, même couche), trace `doublon_de` dans <couche>_doublons ; distingue inter-dalles (objet dans la marge de 2 dalles voisines — apparaît APRÈS correction du géoréf) / intra-dalle ; refuse d'écraser
.venv\Scripts\python.exe tools\verif_alignement_ld.py <raster_ref> <raster_test> [--dalles 6] [--tolerance 1.0]  # CONTRÔLE OBLIGATOIRE avant d'utiliser un raster livré ou régénéré : corrélation de phase par grille 3×3 DANS des dalles km, verdict ALIGNÉ / TRANSLATION / ÉCHELLE (le décalage qui change de signe N-S = couverture de dalle fausse, leçon 2026-09-06) ; sans GPU
.venv\Scripts\python.exe tools\telecharger_dalles_ign.py <entites.gpkg> <sortie> [--anneau 1] [--mt 4]  # dalles MNT LiDAR HD IGN (GeoTIFF 1 km 0,5 m) via la grille WFS IGNF_LIDAR-HD_METADONNEE:metadata (champ url_mnt ; l'ancienne couche IGNF_MNT-LIDAR-HD:dalle a disparu en 2026-10) : cellules occupées + anneau, reprise idempotente, CRS estampillé
.venv\Scripts\python.exe tools\telecharger_mnt_fenetre.py --pays <fr|gb-eng|gb-wls|gb-sct|ie|de-sh|nl|be-vl|no|dk|se|it-toscana|it-fvg|it-sardegna|it-piemonte|it-bolzano> --emprise xmin ymin xmax ymax --crs <epsg> <sortie.tif> [--l93] [--res 1.0] [--max-km2 25] [--min-valide 0.99]  # MNT terrain nu d'une EMPRISE depuis les services LiDAR OUVERTS (dk = clé gratuite Datafordeler DATAFORDELER_APIKEY, se = compte Geotorget gratuit LANTMATERIET_USER/_PASSWORD) : GeoTIFF float32 dans le CRS et sur la grille NATIFS, CRS + NoData + tags SOURCES/LICENCE estampillés ; Italie = LiDAR RÉGIONAUX (toscana 1-2 m EPSG:3003 CC BY / CC BY-SA selon la dalle, le LiDAR 2019-21 n'est PAS ouvert ; fvg 1 m ; sardegna 1 m partiel ; piemonte 5 m ; bolzano 0,5 m ; les autres régions n'ont rien d'ouvert, cf. --help) ; --l93 = une passe bilinéaire EPSG:2154 alignée (canevas et corpus français et existant seulement, JAMAIS pour une nouvelle zone étrangère — règle CRS 2026-11-16 : le plugin accepte le CRS natif projeté métrique en MNT/indices existants depuis le 2026-10-31, sans reprojection, et — branche plugin `feat/indices-en-metres` — règle les rayons des indices et la fenêtre de détection EN MÈTRES à la résolution réelle du MNT : un MNT natif à 1 m n'a plus à être rééchantillonné à 0,5 m pour retrouver l'anneau LD 5–10 m ni l'échelle des modèles) ; HALO OBLIGATOIRE pour tout MNT destiné à un run du plugin (règle utilisateur 2026-11-01) : zone d'intérêt + ≥ moitié de la plus grande fenêtre d'analyse des modèles cochés de chaque côté (enclos 648 m → ≥ 324 m), ou dalles jointives — sinon fenêtres complétées par du vide et objets coupés au bord (run allemand 2026-10-31, cf. skill installer-modele-plugin § Halo) ; REFUS exit 2 (compte exigé, > --max-km2, fenêtre vide/partielle comptée en pleine résolution) ; caches D:\training-models\_cache_mnt_fenetre (index SH/Écosse, dalles XYZ) et D:\veille_irlande\dalles ; temporaires à côté de la sortie ; importable telecharger(pays, emprise, crs, sortie, l93, res) ; auto-test tests\test_telecharger_mnt_fenetre.py [--reseau]
D:\veille_irlande\venv_adaf_cu128\Scripts\python.exe tools\auto_label_depressions.py <ld.tif> <selection.gpkg> <sortie.gpkg> --poids <ckpt>  # auto-labels circular_depression par run_rf_detr_1 @0,395 (tuiles 1 km alignées grille, parité d'inférence) ; 0 détection = garde-fou, diagnostiquer au plancher avant d'accepter
.venv\Scripts\python.exe tools\build_gpkg_ponctuelles.py <zone> <sortie.gpkg> [--source|--payload|--auto-labels]  # GPKG des zones spéciales du corpus fours/charbonnières (chailluz r=5 m, blois rayons réels, rambouillet COCO+GPKG+ignorer)
.venv\Scripts\python.exe tools\mosaique_mnt.py <dossier_dalles> <sortie.tif> [--tr 1.0] [--crs 2154]  # MNT téléchargés (étrangers ou IGN) -> UNE mosaïque en une passe, EPSG:2154 par défaut (France, existant) ; NOUVELLE zone étrangère : --crs <son CRS projeté natif> (ex. 2157 ITM, 27700 BNG ; règle CRS 2026-11-16), CRS géographique refusé ; JAMAIS de reprojection dalle par dalle (canevas union + joints RVT)
.venv\Scripts\python.exe tools\telecharger_dalles_gsi.py --noms <DATA_NAME...> [--couche <couche>] [--epsg2154]  # dalles LiDAR ouvertes irlandaises (DTM GeoTIFF) depuis l'index D:\veille_irlande ; --liste pour l'inventaire ; cf. suivi_corpus.yaml (corpus Irlande)
.venv\Scripts\python.exe tools\generer_ld.py <mnt.tif> <sortie_ld.tif> [--procs N]  # LD 8 bits, rayons AUTO selon résolution (anneau 5-10 m constant), étirement fixe, CHAÎNE DU PLUGIN depuis le 2026-11-18 (identique au LD du plugin à 100 %, tests\test_ld_par_dalles_vs_plugin.py ; datasets antérieurs = ancienne conversion maison, ±1 sur ~40 % des px, non régénérés), auto-vérifié CONFORME ; --procs = tuiles en parallèle (sortie byte-identique vérifiée, ~1,5 Go RAM/process — pour les canevas géants)
.venv\Scripts\python.exe tools\ld_par_dalles.py <dossier_dalles_mnt> <sortie> [--procs 6] [--marge-m 20] [--indice ld|ombrage|relief|svf|cvat|mstp]  # mstp = MSTP du PLUGIN (parité 100 %, tests\test_mstp_vs_plugin.py ; 3 bandes ; --marge-m ≥ 200 exigé, sinon couture entre dalles comme sur les MSTP dalle par dalle de raw/MNT Bretagne) ; LD = CHAÎNE DU PLUGIN chargée telle quelle (dominance_locale + float_to_8bit du rvt embarqué + reclass_rvt_byte) : identique au LD du plugin à MNT égal (même fonction que generer_ld.ld_plugin) ; ombrage/relief/svf/cvat = recettes des GALERIES, PAS celles du plugin (corrélation 0,93-0,96 ; l'ombrage du plugin est un M-HS 3 bandes) ; LD dalle par dalle SANS COUTURE (marge lue chez les voisines via un VRT, rognage exact ; auto-contrôle --demo = identique au LD d'un bloc) -> ld_<dalle>.tif + ld.vrt vérifié + journal (OK / MEDIANE_HORS_PLAGE : le relief pentu éclaircit le LD, mesuré 2026-11-16 Vosges : médiane 98 à 0-5°, 133 à 20-25°, 200 au-delà de 40° — pas un défaut) ; reprise idempotente, écriture atomique ; pour les jeux de dalles clairsemés (une zone d'objets épars sur un département) où une mosaïque generer_ld serait un canevas géant vide
.venv\Scripts\python.exe tools\comparer_indices.py <annotations.gpkg> --couche <c> --champ <classe> --indice <nom>=<raster|vrt> [--indice ...] --out <dossier> [--temoins 5]  # cache par indice dans --out (ajouter une variante ne recalcule qu elle : ne pas vider --out) ; CHOIX DES INDICES d un dataset : contraste intérieur/anneau et netteté du contour de chaque objet, AUC contre un TÉMOIN AU HASARD (même forme posée dans l emprise réelle des dalles, mêmes témoins pour tous les indices) par classe + planche de vignettes par indice ; la visibilité objet par objet est FAUSSE dès que l anneau contient des structures non annotées (nécropoles) : ne sert qu à CLASSER les indices, le jugement visuel des planches tranche
.venv\Scripts\python.exe tools\reduire_indice.py <dossier|liste.txt de dalles> <sortie> [--gsd 1.0]  # dalles d'indice 8 bits -> résolution d'ENTRAÎNEMENT par cv2 INTER_AREA, EXACTEMENT comme le plugin réduit une fenêtre de détection prise sur un MNT plus fin (computer_vision_onnx.py) : un dataset à 1 m = indice calculé à 0,5 m (chaîne du plugin) PUIS réduit, jamais un indice calculé sur un MNT rééchantillonné (règle 2026-11-23) ; NoData propagé au bloc ; auto-contrôle --demo
.venv\Scripts\python.exe tools\couverture_lidar.py <dossier_dalles_mnt_ou_ld> <sortie> [--plugin <src du plugin>] [--procs 4] [--seuil 30]  # produit COUVERTURE du plugin hors plugin (Le Jeune et al. 2017 : % de cellules 1 m à ≥ 1 point sol dans un disque de 5 cellules, classes 2/6/9/66/67) sur les dalles du dossier : nuages LiDAR HD IGN (url_npl, User-Agent du plugin sinon 403) -> PDAL count calé sur la dalle km -> coverage_math + coverage_polygons du PLUGIN chargés tels quels (pas de copie) -> couverture_<dalle>.tif + couverture.vrt + zones_mal_couvertes.gpkg (< 30 %, ≥ 25 m²) ; PARITÉ prouvée (tests\test_couverture_lidar_vs_plugin.py, banc p18ref) : comptage PDAL binmode (sinon rayon 1,4 m), nuages voisins lus sur 2 m quand ils sont dans le dossier -> raster ET zones identiques au plugin à 100 % ; sans voisin, bordure de 2 cellules à 93-98 %
.venv\Scripts\python.exe tools\planche_indices.py <mnt> <sortie> --emprise xmin ymin xmax ymax [--nom d] [--gpkg gt.gpkg]  # planche de TOUS les indices RVT + variantes (choix des canaux multicanaux) — MNT 1 m exigé, recettes VAT/CVAT/e3MSTP vérifiées sur l'install rvt-qgis
D:\veille_irlande\venv_sam\Scripts\python.exe tools\proposer_polygones_irlande.py <points.gpkg> <ld.tif> <sortie.gpkg>  # propositions hybrides cercle+SAM (corpus Irlande, cf. /corpus-irlande) — venv_sam OBLIGATOIRE (torch)
.venv\Scripts\python.exe tools\verif_polygones_irlande.py <points.gpkg> <propositions.gpkg>  # boucle de vérification des propositions (CONFORME requis avant revue humaine)
D:\veille_irlande\venv_sam\Scripts\python.exe tools\sam_polygones_bbox.py <gpkg> <couche> <ld.tif|vrt> <gpkg_sortie> [--couche-sortie X] [--marge 20] [--limite N] [--increment <gpkg_sam_precedent>]  # BOUNDING BOXES -> polygones SAM 2.1 par défaut (--increment = ne recalcule que les boîtes nouvelles/modifiées, le reste repris tel quel) (box prompt élargi de --marge m par côté, repli bbox si aucun masque plausible ; champs methode/sam_score/diam_eq_m/iou_bbox) — venv_sam OBLIGATOIRE ; cf. /revue-annotations
.venv\Scripts\python.exe tools\verif_sam_polygones_bbox.py <gpkg> <couche> <gpkg_sortie> [--couche-sortie X] [--marge 20]  # contrôleur indépendant SANS GPU (effectif, attributs, centre dans le polygone, tenue dans la boîte élargie) — RÉPÉTER la --marge du producteur, sinon verdict faux
.venv\Scripts\python.exe tools\deposer_revue_zone.py <gpkg_revue> <sortie_v3.gpkg> --couches <c1> <c2>=<couche_ref> <c3>= ... [--reference <gpkg_v2>] [--sam <c_sam> ...] [--copier <gpkg>:<couche> ...]  # staging du GPKG d'entités v3 après revue humaine (cf. /revue-annotations § Dépôt) : decision_humaine inchangé/modifié/ajouté (uid partagé sinon BOÎTE contre boîte, ±0,01 m) vs la couche de même nom de la référence = dernière version déposée, geom_origine, <c>_supprimees (motif supprime_qgis/doublon, <c>_doublons rapatriée), fid du livrable réattribués 1..N et fid_source des couches SAM REMAPPÉS (polygones sans boîte écartés), couches v2 recopiées schéma préservé, sortie dans le CRS de la 1re couche revue (projeté métrique exigé, les autres couches y sont reprojetées) ; refuse d'écraser et refuse G:
.venv\Scripts\python.exe tools\verif_deposer_revue_zone.py <gpkg_revue> <sortie_v3.gpkg> --couches <c1> <c2>=<couche_ref> ... [--reference <gpkg_v2>] [--sam ...] [--copier ...] [--marge 0]  # contrôleur indépendant SANS GPU (mêmes arguments que le producteur ET la --marge du producteur SAM, sinon verdict faux ; c=couche_ref = couche renommée pendant la revue, c= = sans référence) — CONFORME requis avant robocopy vers G:
.venv\Scripts\python.exe tools\build_corpus.py configs\corpus_lineaires_v2.yaml <dossier_datasets> [--out <dossier>]  # corpus d'entraînement multi-zones (classes canoniques) — ATTENTION : --out est le dossier DU corpus (rmtree !), défaut corpus\<nom> ; ne JAMAIS passer --out corpus
.venv\Scripts\python.exe tools\repeindre_dataset.py <dataset_ld_v1> datasets --mnt <tif|glob> [--ld <raster>]  # datasets multicanaux (csl+crim) aux pixels recalculés, splits/COCO INTACTS — jamais re-slicer pour changer de canaux
.venv\Scripts\python.exe tools\generer_slrm_cvat.py <mnt.tif> <sortie_dir> [--prefixe p]  # SLRM r10 ADAF + « cvat » (VAT general mal nommé, cf. § multicanal) 8 bits auto-vérifiés
D:\veille_irlande\venv_adaf_cu128\Scripts\python.exe tools\inferer_corpus.py <corpus> <poids.pth> <out> --metriques <metriques_eval.json>  # détections d'un modèle sur les tuiles d'un corpus (detections.json px + GPKG dans le CRS `grille.crs` de chaque dataset — couche `detections`, ou `detections_<EPSG>` par CRS si le corpus en mélange ; retenu = seuil F1-max par classe du metriques_eval canonique, plancher 0,15 pour les scores écrasés type Chailluz) — venv_adaf_cu128 GPU ; reste : --help
D:\veille_irlande\venv_adaf_cu128\Scripts\python.exe tools\inferer_raster.py <raster> <poids.pth> <gpkg> --couche <nom> --classes <c1> ... --seuil <F1-max> [--gsd 1.0] [--recouvrement 96] [--limite N]  # inférence d'un modèle sur un RASTER entier par fenêtres glissantes (rééchantillonné au --gsd du modèle, NMS IoU 0,5 sur les recouvrements) -> couches <nom> (polygones) + <nom>_bbox ajoutées au GPKG (refus si existantes) ; --seuil = seuil F1-max du metriques_eval canonique, champ retenu ; venv_adaf_cu128 GPU ; ex. enclos_fr sur un LD 0,5 m : --gsd 1.0 --seuil 0.41
.venv\Scripts\python.exe -m tools.review_detections <corpus> <detections.json> [--decisions <yaml>] [--port 5176]  # app locale de revue des détections par tuile, tout en BOUNDING BOXES (valider/invalider/redimensionner/reclasser/ajouter une boîte, GT du dataset marquée, masquage touche D ; décisions YAML immédiates, jamais le corpus — même contrat que review_recalage)
D:\veille_irlande\venv_adaf_cu128\Scripts\python.exe tools\courbes_eval.py --coco <parent valid+test|split> --modele "nom=best.pth@res" [--modele ...] --out <dossier> [--tache detection|segmentation] [--fusion src=dst ...] [--reprendre-de <eval_precedente> ...] [--adopter-cache] [--critere iou|couverture|axe] [--tolerance 5] [--unite fragment|polygone] [--seuil-classe c=v ...] [--masques-cache <dossier>]  # éval outillée DÉTECTION+SEG (remplace seuil_f1_detection.py) : metriques_eval.json CANONIQUE (source des seuils du model_card : F1-max + bloc etude_seuil, tableau d'étude imprimé) + planches ; --critere couverture (seg seulement) = vérité par recouvrement >= 50 % des masques annotés, pour les LINÉAIRES (dossier evaluation_couverture/ séparé, cache à empreinte distincte) ; --critere axe (2026-10-22, seg) = vérité par la DISTANCE À L'AXE annoté (squelettes, --tolerance en m, gsd lu dans corpus_manifest.yaml), + P_len/R_len, fausses_par_distance, sensibilite (coupures à t ± 1,5 m) ; --unite polygone (axe seulement) = unités fusionnées comme le plugin, en deux passes au seuil de classe (--seuil-classe, sinon model_card voisin des poids, sinon F1-max) : bandes/fiabilité sur les polygones, bandes_fragments + etude_seuil.sous_seuil à côté ; --masques-cache = masques prédits en RLE (preds_<split>.json, format de l'audit) relus sans GPU ; P/R/F1/PR + cache appariements.json à empreinte (venv_adaf_cu128 — GPU ; --fusion matériel : classes croisées enclos ; reste : --help)
.venv\Scripts\python.exe tools\verif_courbes_eval.py <dossier_eval>  # contrôleur indépendant SANS GPU : recalcule P/R/F1/AP depuis appariements.json — CONFORME requis avant dépôt/seuils/dashboard
.venv\Scripts\python.exe tools\completer_metriques_eval.py <dossier_eval> [--out <dossier>] [--forcer]  # ajoute les blocs additifs manquants à un metriques_eval.json antérieur : par_zone_classe (2026-09-03 ; zone × classe : n_gt/tp/fp/R/P au seuil global, R au seuil de classe, R_max), etude_seuil (2026-09-09 ; F2-max, plateaux F1, FP/image, seuil proposé, tableau — global + par classe) et critere (2026-10-08 ; iou|couverture, déduit de la ligne appariement — lu par le profil des scores du plugin), depuis appariements.json SANS GPU ni réinférence ; reste byte-identique + champ complete_le ; refuse si rien ne manque ; copie locale puis re-dépôt, re-vérifier par verif_courbes_eval
.venv\Scripts\python.exe tools\tableau_modeles.py "<racine model-training>" [--out <html>] [--depot <repo>] [--plugin <data/models|plugin.zip>] [--seuil-fragile 30] [--min-train 100]  # dashboard HTML famille/version/classe depuis les metriques_eval.json (sparklines d'évolution, lien vers les planches, runs sans mesure comptés + signalés s'ils ont un checkpoint) + FICHE repliée par modèle (données par classe/zone depuis manifests/corpus du --depot, run, époques FUSIONNÉES metrics.csv + historiques de reprise, badge et seuils déployés resitués dans la fenêtre mesurée [bas du plateau F1 ≥ 95 % ; F1-max] depuis les model_card du --plugin) ; régénérer après tout dépôt d'évaluation
.venv\Scripts\python.exe tools\points_a_recaler.py <ld.tif> <sortie.gpkg> [--smr <points.gpkg>] [--couches ...]  # couche de recalage humain : points sur données valides, garde-fou bord 20 m, tri par contraste
.venv\Scripts\python.exe tools\fermer_lignes_emprises.py <lignes.gpkg> <sortie.gpkg> --couches <c1> <c2> ... [--aire-min 50] [--aire-max 25000] [--objets-multiples]  # --objets-multiples (tumulus, mottes) = plusieurs objets par labellisation : chaque brin fermé séparé + coupure aux étranglements (col ≤ 80 % de la largeur), champ `piece` ; lignes -> emprises pleines (chaînage+morpho, banc perforation IoU 0,998) ; 3 étages : auto / à vérifier / arbitrage humain (pilotés par --aire-*) ; sortie dans le CRS de la 1re couche (projeté métrique exigé)
.venv\Scripts\python.exe tools\verif_corpus.py configs\corpus_lineaires_v2.yaml <dossier_datasets> <corpus>  # boucle de vérification du corpus
.venv\Scripts\python.exe tools\cloturer_chantier.py D:\brouillons\<chantier> [<autre brouillon> ...] [--cible <racine>] [--sans-defaut]  # plusieurs brouillons en une passe (l'indexation du Drive coûte ~45 min, elle n'est faite qu'une fois) : contrôle de clôture d'un brouillon : quels fichiers n'ont AUCUN jumeau dans les destinations pérennes (Drive, repo, plugin) ; ce qui est délibérément non déposé va dans <brouillon>\cloture-ignore.txt (motifs glob + justification) ; verdict CLÔTURABLE (0) / À DÉPOSER (2), ne supprime rien
# --- banc d'essai d'inférence (tools\bench\, sorties D:\pipeline_results\bench) ---
docker build -t archeologia-bench:cpu --build-arg BASE=python:3.11-slim-bookworm --build-arg ORT_PKG=onnxruntime==1.24.1 tools\bench
docker build -f tools\bench\Dockerfile.gpu -t archeologia-bench:gpu tools\bench   # CUDA par wheels pip
# montages : /data (splits stagés en local), /plugin (plugin QGIS, ro), /harness (ce repo, ro), /out (D:\pipeline_results)
#   python3 -m tools.bench forward --data /data/valid --device cpu --floor 0.05   # cache des sorties brutes
#   python3 -m tools.bench e0      --data /data/valid                            # plafond de rappel
#   python3 -m tools.bench sweep   --data /data/valid --axes /harness/configs/bench/e2_un_axe.yaml --cle <cle>
#   python3 -m tools.bench bootstrap --run e2_un_axe                             # IC95 apparié par tuile
#   python3 -m tools.bench niveaub --data /data/test --gpkg /vec --axes .../e_niveaub.yaml
#   python3 -m tools.bench {info|subset|comparer} --help                         # inventaire / sous-échantillon figé / IC95 A-vs-B
#   python3 -m tools.bench.report                                                # rapport HTML
#   python3 -m tools.bench.<module> --help  # modules : seuils_par_classe visuel superpositions postpro_{hysteresis,reattribution,trous_sahi} e1_onnx_vs_torch
.venv\Scripts\python.exe tools\bench\deposer.py --bench D:\pipeline_results\bench --staging <dossier>  # dépôt Drive du banc (staging + robocopy /E)
.venv\Scripts\python.exe tools\verif_bench.py --out D:\pipeline_results\bench     # contrôleur indépendant
<venv_onnx>\python.exe tests\test_parity_bench.py    # PORTE : decode.py doit reproduire le plugin à l'identique
# setup initial : py -3.11 -m venv .venv ; .venv\Scripts\pip install -r requirements.txt
# GPU (poste de 2026-12, RTX 5080 = sm_120) : D:\veille_irlande\venv_adaf_cu128 (torch 2.7.1+cu128) ; l'ancien venv_adaf (torch 2.5.1+cu124) ne CALCULE PAS sur cette carte (cuda.is_available() dit True, tout calcul échoue) — il ne sert plus qu'en repli CPU (CUDA_VISIBLE_DEVICES=-1). Recréé le 2026-12-14 : torch cu128 puis freeze de venv_adaf sans torch en --no-deps (aitlas exige h5py<3.2.1, non compilable)
```

Sortie par défaut : `audits\<nom-normalisé>\` (stable, écrasée à chaque run — les audits
sont régénérables, ils ne sont pas commités). Normalisation = `normalize()` de scan.py :
accents supprimés (NFKD), minuscules, tout run de caractères hors `[a-z0-9]` fusionné en
un seul `_`, `_` de bord retirés, repli `dataset` si vide. Ex. « Prospection Rambouillet »
→ `audits\prospection_rambouillet\`. La CLI imprime les chemins exacts sur stdout
(ligne `Sorties :`). Cette section est la source de vérité de la CLI : la skill
`audit-dataset` lit la commande ici.

## Taxonomie — taxonomy/entities.yaml + taxonomy/aliases.yaml

Schémas documentés en tête de chaque fichier. Règles non négociables :

- `id` : snake_case ASCII, regex `^[a-z][a-z0-9_]*$` (contrat `docs/model_contract.md` du
  plugin). Les accents comptent partout ailleurs : `charbonniere` (id) ≠ `charbonnière`
  (label/classe Roboflow, conservée verbatim).
- **Ne JAMAIS renommer un id `canonical`** sans vérifier le plugin
  (`archeologia-pipeline/src/config/config_manager.py` → `_ENTITY_ID_RENAMES`) et les
  classes Roboflow liées (`roboflow_classes`).
- Claude ne crée des entités qu'en `status: candidate`. La promotion en `canonical` et le
  remplissage de `plugin_entity_id`/`roboflow_classes` sont des décisions humaines.
- `aliases.yaml` est **append-only** : jamais modifier ni supprimer une entrée existante.
- Après toute édition : valider (regex des ids, unicité des ids, chaque `entity_id`
  d'alias existe dans entities.yaml, `morphology` ∈ {circulaire, lineaire, zone},
  `status` ∈ {canonical, candidate}).

## Workflow

audit (Python) → classification interactive des inconnus (l'utilisateur valide chaque
mapping) → append aliases + entités candidates → relancer l'audit. Le tout via
`/audit-dataset <chemin>`. Historique des décisions = provenance dans aliases.yaml +
git log ; pas de fichier de log séparé.

**Chaîne d'un modèle, sans étape facultative** (chaque skill nomme le suivant dans
son frontmatter `suivant:`) : `/prepare-zone-training` → `/corpus-entrainement`
(corpus CONFORME déposé) → `/entrainement-modele` (run Colab, éval outillée
`courbes_eval` + `verif_courbes_eval` CONFORME, choix des seuils SOUS le F1-max et
fiabilité en cellule 11bis, package) → `/archeologia:installer-modele-plugin` (poids évalués =
poids livrés, export ONNX + parité, contrat, catalogue, validateur 1/1, registre,
dashboard) → `/archeologia:fiche-classe-plugin` (fiche de CHAQUE classe et cible dérivée :
candidats → choix humain → cadrage → rédaction sur sources primaires → relecture
adverse → injection → report Drive → zones situées (`zones_corpus.py` du plugin) ; les
regroupements se calibrent d'abord sur un run de test avec des cibles dessinées) → clôture
du brouillon de chantier. Un modèle dont le validateur du plugin signale encore « pas de
bloc 'fiche' » n'est pas livré. **Échelle au sol (2026-10-31)** : `training_params.json` du package porte `mnt.resolution` (GSD des tuiles) et, dans `rvt.params` comme dans `model_card.preferred_rvt.params`, `gsd_m` + `rmin_m`/`rmax_m` (anneau LD en mètres, 5–10 m = `generer_ld.py`) : le plugin en tire la taille de la fenêtre de détection (`args.yaml` sahi en pixels à `gsd_m`) et l'avertissement d'échelle ; `dev/harmoniser_echelle_modeles.py --ecrire` du plugin la pose sur un package ancien, son validateur la contrôle.

**Skills partagés pour l'installation d'un modèle** (règle 2026-09-15, plugin Claude Code depuis
le 2026-10-08) : `installer-modele-plugin` et `fiche-classe-plugin` n'existent qu'**une fois**, dans
la marketplace locale `C:/projets/Archeologia/claude-plugins` (plugin `archeologia`, enregistré par
`.claude/settings.json` de chaque dépôt ; `/archeologia:installer-modele-plugin`,
`/archeologia:fiche-classe-plugin`, `/archeologia:depots`). Les invoquer dès que le sujet apparaît ;
les modifier = éditer et commiter là-bas (lus en place, `/reload-plugins`) — plus de copie ni de
script de synchronisation. Le contrat (`docs/model_contract.md`), le validateur
(`scripts/validate_models_metadata.py`), l'outillage des fiches (`dev/fiches/`) et le fichier des
zones (`dev/fiches/zones_corpus.py` → `data/zones_corpus.json`) vivent dans le plugin, les outils
d'évaluation/export (`tools/courbes_eval.py`, `verif_poids_evalues.py`, `verif_parite_onnx.py`,
`tableau_modeles.py`) vivent ici — on ne duplique jamais le code.

**Ce que le plugin lit dans une évaluation** (profil des scores et fiches, 2026-10-07/08) — à ne
pas défaire côté `courbes_eval` : `critere` en tête (« iou » = objets appariés un à un,
« couverture » = fragments, « axe » = unités jugées par la distance à l'axe, fragments ou
polygones selon `unite` ; `completer_metriques_eval.py` l'ajoute aux évals anciennes) ;
`etude_seuil.bandes` (tp/fp par pas de 0,05, re-agrégées par le plugin en coupant aux seuils de
la classe) et `etude_seuil.tableau` (rappel interpolé entre deux pas) dans `global` et chaque
`par_classe[c]` ; `par_zone_classe[zone][classe].{bandes, n_gt}` pour les petits multiples par
zone (affichés à partir de deux zones ; rappel et F1 par zone recalculés sur les bandes, au
critère objet seulement) ; le point d'équilibre P/R est lu dans l'évaluation **de référence** du
modèle (celle où le seuil est choisi), pas dans `fiabilite.source` — un modèle garde donc son
éval canonique même quand une éval de couverture existe, et celle-ci porte aussi
`par_zone_classe`. Le bandeau « Appris sur » situe les zones citées par les fiches à partir
des `split_manifest.yaml` de `datasets/*/` (union des tuiles) : ne pas renommer un dossier de
dataset ni son `zone:`, et relancer `dev/fiches/zones_corpus.py` du plugin après tout modèle
dont une fiche cite une zone nouvelle. `display_name` du model_card (« Modèle … ») est le nom
affiché dans le journal de fin de run et le rapport de traitement du plugin.

## Entraînement (datasets v2, modèles RF-DETR segmentation)

- Chaîne par zone : audit (`/audit-dataset`) → GPKG entités (`build_zone_gpkg` +
  `configs/vecteurs_<zone>.yaml`) → découpe (`slice_zone` + `configs/lineaires_<zone>_*.yaml`)
  → **boucle de vérification** (`verif_zone_gpkg`, `verif_dataset`) → carte de contrôle
  validée par l'utilisateur → dépôt Drive → assemblage dans un corpus COCO déposé sur le
  Drive. Skills : `/prepare-zone-training` puis `/corpus-entrainement`
  (build_corpus + verif_corpus + dépôt — le chaînon qui manquait au corpus graduel).
- **CRS des données** (règle utilisateur 2026-11-16) : France = Lambert 93 (EPSG:2154) ;
  zone étrangère = le système PROJETÉ métrique officiel du pays (ITM EPSG:2157, BNG
  EPSG:27700, UTM national…), jamais de degrés, et **plus de reprojection en L93** (hors de
  France L93 déforme — +8,8 m/km et 8° de rotation à Sligo — et reprojeter un MNT le
  rééchantillonne, ce qui lisse le micro-relief ; le plugin accepte le CRS natif depuis le
  2026-10-31 : entraîner en natif = conditions d'usage). Le modèle ne voit que des pixels à un
  GSD : ce qui doit être homogène dans un corpus, c'est le **GSD au sol**, pas le CRS — un
  corpus peut mélanger des zones en CRS différents (`grille.crs` de chaque split_manifest).
  Outils : `slice_zone`, `deposer_revue_zone`/verif, `fermer_lignes_emprises`,
  `verif_polygones_irlande` suivent le CRS d'entrée et refusent un CRS géographique ;
  `mosaique_mnt --crs`, `inferer_corpus` (une couche par CRS). **Exception historique** : les 9
  zones `irlande/ie_*` (GPKG en EPSG:2154, corpus enclos_ie / enclos_fr / graduel, splits
  GELÉS) restent en L93 — écart 0,9 % sans effet mesurable, re-tirer un split est interdit ;
  `telecharger_dalles_gsi --epsg2154` et `telecharger_mnt_fenetre --l93` ne servent plus qu'à
  la France et à cet existant.
- **Jamais de split aléatoire** (cf. docs/fuite_spatiale_train_test.html) : split spatial
  par blocs de 2 km, tracé dans `split_manifest.yaml`, imposé à l'upload et jamais re-tiré.
  **Les manifests versionnés font foi** (2026-08-31) : `manifests/split/<dataset>.yaml`,
  `manifests/corpus/<corpus>.yaml` et `configs/eval_fr_gelee_v1.yaml` sont commités —
  re-tirer un split est interdit sans décision humaine ; pour fours/lineaires/verdun le
  split versionné TIENT LIEU d'éval gelée. Re-copier dans manifests/ après tout
  slice_zone/build_corpus.
  Tuiles **648 px sans chevauchement** (RF-DETR seg : résolution divisible par 24 ;
  pin `rfdetr>=1.8.3,<2.0` ; résolution d'entraînement = résolution d'export ONNX).
- **Contrôle d'alignement OBLIGATOIRE** (leçon 2026-09-06, règle utilisateur) : tout raster
  livré ou régénéré passe `tools/verif_alignement_ld.py` contre une référence géoréférencée
  indépendante (LD régénéré depuis le MNT IGN, ou MNT IGN) AVANT découpe ; toute image de
  dalle passe par `geo_dalle()` de coco_a_gpkg (largeur × 0,5 m = km + marge, sinon REFUS) ;
  la carte de contrôle se dessine sur un raster INDÉPENDANT des images livrées. Cause : les
  dalles LD de 2 201 px (km + 50 m de marge) ont été géoréférencées comme 1 000 m sur
  haut_doubs/ales/la_capelle (compression 10 %, ±50 m aux bords, annotations comprimées,
  corpus v2 et run det v1 invalides sur ces zones ; correctif `corriger_georef_dalles.py`).
- **Un CONFORME ne vaut que pour ce que le contrôleur mesure** (règle utilisateur
  2026-09-07 « contrôler tes résultats avant de les livrer ») : avant d'annoncer un
  résultat calculé, lire ses distributions et ses cas extrêmes, annoncer chaque anomalie
  avec sa cause ou corriger et relancer, et étendre le vérificateur à ce qui a manqué
  (cas vécus : replis SAM injustifiés, offset de classes deviné par courbes_eval, porte
  de parité ONNX aveugle à la permutation des requêtes).
- **Témoin au hasard avant tout verdict automatique** (2026-11-18) : un contrôle qui classe
  des entités (« décalé », « visible », « couvert »…) se lance d'abord sur des points tirés
  au hasard dans la même emprise ; on n'annonce que l'ÉCART au témoin. Cas vécu : 92 % des
  points miniers « décalés » au premier contrôle, alors que le témoin au hasard faisait
  presque aussi bien (9-13 % contre 4 %) — la méthode ne distinguait rien.
- **Le plugin est la seule référence de traitement** (2026-11-18) : un outil d'ici qui
  produit ce que produit le plugin (LD, couverture, détection, fiabilité, projet stylé)
  CHARGE ses modules tels quels (`generer_ld.ld_plugin`, `couverture_lidar.modules_plugin`)
  ou fait tourner son pipeline (`run_plugin.py`) — jamais de réécriture. Chaque outil de ce
  type a son test de parité dans `tests/` (lancé par `run_all.py`) : un écart après une mise
  à jour du plugin se voit là. Divergences trouvées le 2026-11-17 : arrondi du LD,
  couverture comptée au rayon, inférence maison (7/7 emprises à Dreux contre 6/7).
- **Version du plugin écrite dans chaque indice** (2026-11-23) : nos outils chargent le code du CLONE du plugin tel
  qu'il est au moment du calcul, et sa branche change souvent. Le LD du 44 calculé le 17/11 sur une autre branche
  différait de ±1-2 niveaux sur ~80 % des px du plugin de `dev`. `generer_ld`/`ld_par_dalles` écrivent le tag
  `PLUGIN=<branche>@<commit>` dans chaque sortie et au journal ; `ld_par_dalles` REFUSE de compléter un dossier
  contenant des dalles d'une autre version (ou sans version) : repartir d'un dossier vide.
- **Vocabulaire du plugin d'abord** (2026-11-18) : un terme qui peut nommer un produit du
  plugin (couverture, fiabilité, indice, livrable, analyse…) s'entend AU SENS DU PLUGIN —
  vérifier `src/app/services/vocabulaire.py` avant de l'interpréter (« la couverture » =
  produit COUVERTURE + zones < 30 %, pas l'emprise des dalles).
- **Après toute correction géométrique d'annotations** (géoréf, recalage, fusion) :
  `dedup_annotations.py` puis `revue_auto_annotations.py` avant découpe — les doublons
  inter-dalles n'apparaissent qu'une fois le géoréférencement juste (−433 fours, −345
  charbonnières le 2026-09-07).
- **Comparer les modèles sur les zones non vues** par chacun : un modèle entraîné sur
  les mêmes dalles (export Roboflow, split aléatoire) n'est pas une baseline — run_rf_detr_1
  faisait 0,57 de F1 global et 0,02 de rappel à Blois. Tout `.pth` évalué porte un sidecar
  `best.json` (`class_names`, `class_offset`) : courbes_eval le lit en priorité.
- **Boucle de vérification systématique** (règle utilisateur 2026-07-27) : produire →
  vérifier les FICHIERS produits par contrôleur indépendant → corriger → REproduire →
  re-vérifier. Aucune livraison (Drive/Roboflow) avant verdict conforme.
- **Éval outillée standard** (règle utilisateur 2026-08-17, révisée 2026-08-31) : TOUT
  nouveau modèle (détection bbox OU segmentation) passe par `tools/courbes_eval.py`,
  superposé au modèle précédent/baseline sur la MÊME éval gelée (appariement IoU
  masque/bbox ≥ 0,5, balayage de seuil — jamais de seuil fixe). Sortie canonique
  `metriques_eval.json` = SOURCE UNIQUE des seuils du model_card
  (`thresholds.confidence_default` + `confidence_per_class` CHOISIS dans la fenêtre
  mesurée — cf. « Choix du seuil de production » ci-dessous —, champ
  `seuils_provenance` = mesure + choix). Rangement : Drive `runs/training/<run>/evaluation/`
  (metriques_eval.json + planches + appariements.json) ; plugin
  `data/models/<modele>/entrainement/evaluation/` (éval du modèle déployé) et
  `entrainement/comparaison_<vs>/` (superpositions). `evaluation_results.json` racine
  = legacy notebook (appariement incompatible, seuil fixe 0,3) : documentaire, JAMAIS
  réécrit ni source de seuils. Après tout dépôt d'évaluation : régénérer le dashboard
  (`tools/tableau_modeles.py` → index.html racine model-training ; depuis le
  2026-09-03 : fiche repliée par modèle — données par classe depuis
  `manifests/corpus/<corpus>.yaml`, zones et zone × classe depuis
  `par_zone_classe` (évals antérieures complétées par
  `completer_metriques_eval.py`), run depuis params_run.yaml/config.json +
  metrics.csv fusionnés, badge plugin avec `--plugin` ; comptes en ANNOTATIONS,
  seuils d'affichage fragile < 30 objets mesurés, rare < 100 annotations train).
  **La traçabilité
  du run vit dans `entrainement/`** : `metrics.csv` (+ historiques si reprises +
  NOTE-metriques.md), `hparams.yaml`, tfevents — le contrat reste à la racine.
  **JAMAIS de `visualizations/`** dans `data/models/` du plugin ni dans ce dépôt (règle
  utilisateur 2026-09-15 ; prédictions de test et planches d'inférence d'un run : Drive `runs/training/<run>/visualizations/`, ou `D:\brouillons\<chantier>\` le temps d'un test ; le validateur du plugin refuse le dossier ;
  les 7 modèles installés ont été purgés le 2026-09-15 après vérification fichier par
  fichier sur le Drive). Cf. skill `/installer-modele-plugin` pour la checklist complète
  (ONNX, parité binarisée, sidecar class_offset, entité catalogue).
- **Choix du seuil de production** (règle utilisateur 2026-09-09, remplace « seuil =
  F1-max ») : le F1-max pèse un oubli comme un faux positif ; en prospection l'oubli ne
  se rattrape jamais alors qu'un faux positif se rejette en secondes sur le RVT. Le seuil
  déployé se choisit donc **SOUS le F1-max, par ÉTUDE de la courbe à chaque modèle**
  — jamais par formule. `courbes_eval` publie pour ça le bloc `etude_seuil` (global +
  par classe) : F2-max, plateaux F1 ≥ 98 %/95 %, R_max au plancher, FP par image,
  précision marginale des détections ajoutées, tableau au pas 0,05, et
  `seuil_propose` = max(F2-max, bas du plateau 95 %) qui n'est qu'un POINT DE DÉPART.
  Lecture : plateau étroit ou FP/image déjà lourds (linéaires) → rester près du F1-max ;
  plateau large et FP/image faibles (fours, dépressions, enclos IE) → descendre jusqu'au
  F2-max ; classe rare/inutilisable (F1 < 0,2) → ne pas descendre ; précision marginale
  < ~0,15 → on n'ajoute que du bruit ; regarder `par_zone_classe` (un seuil plus bas rend
  du rappel aux zones faibles). Fenêtre admise : **[bas du plateau F1 ≥ 95 % ; F1-max]**
  (par classe aussi) ; hors fenêtre ou AU F1-max = à justifier. Le choix et ses raisons
  vont dans `seuils_provenance` du model_card (REQUIS dès que l'éval porte
  `etude_seuil`) ; le notebook (cellule 11bis) refuse un seuil hors fenêtre ou sans
  justification, le validateur du plugin et `tableau_modeles` resituent le seuil déployé
  dans la fenêtre. Une éval antérieure se complète SANS GPU par
  `completer_metriques_eval.py` (ajoute `etude_seuil`) puis re-verif. Les outils de revue
  (`inferer_corpus`/`inferer_raster`, champ `retenu`) restent au F1-max = référence de
  MESURE, pas le seuil déployé. Application du 2026-09-09 aux 5 modèles évalués :
  dépressions 0,395→0,29, enclos IE 0,375→0,25, ponctuelles 0,40→0,29, enclos FR
  0,37→0,30, linéaires v3 parcellaire 0,28→0,26 et talus_fosse 0,305→0,25 (plateau
  étroit, FP/image lourds : on reste près du F1-max ; chemin_creux 0,245 inchangé).
- **Fiabilité affichée dans QGIS** (décision utilisateur 2026-09-09, catégories de la
  proposition A, rendu = dégradé de luminosité de la couleur de classe sans
  remplissage, coupures PAR CLASSE) : la légende du plugin ne montre plus des tranches de score mais
  « douteux / possible / probable / très probable », définis par la **part de vrais objets
  mesurée au banc** dans la tranche (garantie 35 / 60 / 85 %) — le mot a le même sens pour
  tous les modèles, seules les coupures de score changent. `courbes_eval` publie
  `etude_seuil.bandes` (tp/fp par tranche de 0,05 = table de calibrage) et
  `fiabilite_proposee` ; la cellule 11bis calcule les catégories au seuil RETENU de chaque
  classe (`coupures_fiabilite` : première tranche dont la part de vrais, lissée sur deux
  tranches, atteint le niveau, monotone ; `fiabilite_par_classe` : catégories < 30
  détections ou sous leur niveau FUSIONNÉES vers le bas — enclos FR n'a que douteux /
  probable, chemin_creux douteux / possible) → `UI["fiabilite"]` → `thresholds.fiabilite`
  du model_card (`{categorie, seuil, garanti, mesure, n}` par classe + provenance). LIRE les
  effectifs avant de figer ; `FIABILITE_RETENUE` + `JUSTIFICATION_FIABILITE` pour surcharger.
  Le validateur du plugin re-dérive mesure/n des bandes et exige la 1re catégorie AU seuil
  de la classe. Une éval antérieure se complète par `completer_metriques_eval.py` (ajoute
  `bandes`, aussi par zone × classe). Ne jamais définir une catégorie par le score brut.
  **Linéaires** (constat Fénétrange 2026-09-09 : des détections excellentes classées
  « douteux ») : l'IoU 1-1 ≥ 0,5 compte fausse une détection correcte mais fragmentée ou
  décalée de quelques mètres → `courbes_eval --critere couverture` (vrai = ≥ 50 % de la
  détection sur les masques annotés ; annotation retrouvée = ≥ 50 % couverte par les
  prédictions, score = confiance d'atteinte ; enregistrements avec `tps_pred`), éval
  déposée à part dans `entrainement/evaluation_couverture/` (`fiabilite.source`) ; et
  calibrer sur les seules zones à annotation EXHAUSTIVE (`fiabilite.zones`, tables
  `par_zone_classe.bandes`) — une zone incomplètement annotée compte ses bonnes détections
  en faux (Fontainebleau : P 0,23 contre 0,48 à Haye). Ce sera souvent le cas des corpus
  linéaires : la mesure du banc y est un PLANCHER, à dire dans la provenance.
  **Audit du 2026-10-22** (`D:/brouillons/eval_lineaires_2026-10-22/rapport.html`) : la
  couverture reste un rapport de surfaces sur un tampon de 7 m conventionnel (vérité 1 m
  plus étroite → P 0,54 → 0,45, coupures d'un cran) et compte des fragments que l'écran ne
  montre pas (P 0,54 → 0,47 en polygones fusionnés). D'où `--critere axe --tolerance 5
  --unite polygone` : vrai = ≥ 50 % du squelette de l'unité à ≤ t m de l'axe annoté (à 3,5 m
  il reproduit la couverture à ±0,01 : c'est l'auto-contrôle), unité = polygone fusionné
  comme le plugin (deux passes au seuil de classe, confiance moyenne pondérée par l'aire),
  bandes et fiabilité sur ces polygones, `sous_seuil` (polygones de la seconde passe,
  recopié par le plugin dans `thresholds.fiabilite.sous_seuil`), `fausses_par_distance`
  (la part « > 30 m » est celle qui mérite une relecture d'annotation) et `sensibilite`
  (coupures à t ± 1,5 m : une coupure qui change de cran est fragile). Le choix de t s'écrit
  dans `seuils_provenance` ; une éval ancienne ne se convertit pas (il faut les masques :
  réinférer, ou relire un `--masques-cache`).
- **Nommage des configs de découpe** (2026-08-31) : toute NOUVELLE config suit
  `<famille>_<zone_id>_ld648_v<N>.yaml` (zone_id = id zones, ex.
  `ponctuelles_41_blois_ld648_v2`) ; l'existant n'est PAS renommé (référencé par les
  manifestes). Le champ `zone:` porte l'id CANONIQUE `<region>/<dept>_<site>`
  (jointure zone↔modèle — les ids inventés d'enclos_fr ont été patchés le 2026-08-31).
- **Rangement model-training** (décision 2026-08-31) : UNE famille par thème à la
  racine du Drive `model-training/` (nom snake_case ASCII sans accents ni tirets —
  vérifier l'existant AVANT de créer une famille ou un run ; c'est ainsi que
  `fours_charbonnieres` et `fours-à-chaux_charbonnieres` ont coexisté ; la famille
  `fours_charbonnieres` est RENOMMÉE `ponctuelles` le 2026-09-03 — 3 classes ponctuelles
  four (fours à chaux) / charbonniere / circular_depression, dossier Drive
  `ponctuelles/ponctuelles_3_classes/`, dossier local `D:/entrainement_ponctuelles/` ; les
  noms de corpus/run/modèle antérieurs restent) ; les
  générations obsolètes descendent dans `legacy_<annee>/` (les 3 familles détection
  2025 sont dans `legacy_2025/`, cf. son LISEZ-MOI — le run_rf_detr_1 du plugin en
  vient). Un lancement raté (dossier de run horodaté sans poids ni metrics, + son
  miroir runs/inference) se supprime IMMÉDIATEMENT, avant de relancer.
- **Chantier enclos** (2026-08) : entité plugin `enclos_circulaire` (le derived_target
  `enclos` du modèle formes_lineaires est COMMENTÉ, réactivable). Modèles :
  `enclos_ie_seg_ld_v1` et `enclos_fr_seg_ld_v1` (renommés le 2026-08-20, ex *_seg_v1 —
  corpus irlandais 1 089 emprises, test mAP@50 0,682, seuil 0,375 ; sélections UI QGIS à
  re-choisir). **Pas de Roboflow pour les enclos** : corpus COCO sur le
  Drive uniquement (`model-training/enclos/`, corpus enclos_ie_648_v1 / enclos_fr_648_v1 /
  enclos_frie_graduel_648_v1). **Éval française GELÉE** : `eval_fr_gelee_v1.yaml`
  (listes d'images nominatives) — jamais re-tirée, extensions de GT en train seulement.
  GSD enclos = 1 m (LD Rmin5/Rmax10) ; ringfort/enclosure fusionnés à l'entraînement.
- **Chantier multicanal enclos** (2026-08-20) : 4 corpus déposés sur le Drive —
  enclos_{ie,fr}_648_{csl,crim}_v1, mêmes tuiles/splits/COCO que les v1 (datasets
  repeints par `repeindre_dataset.py`, canal B byte-identique v1, éval gelée intacte).
  CSL = R:cvat_combined (vrai VAT combined) / G:slrm r10 ±0,5 (standard ADAF) / B:LD ;
  CRIM = RGB crim_orrd. Les 4 runs csl/crim sont ENTRAÎNÉS (20-21/08) mais jamais
  mesurés par l'éval outillée (« sans mesure » au dashboard) : le comparatif final
  6 modèles par courbes_eval sur l'éval FR gelée reste à lancer, 3 passes (une par
  représentation) — cf. `docs/google_collab/NOTES-runs-multicanal-enclos.md`.
  Les datasets `*_csl648`/`*_crim648` n'ont PAS de config slice_zone : normal, ils
  sortent de `repeindre_dataset` (la config de référence = celle du dataset LD v1). Le « cvat » de generer_slrm_cvat.py est un VAT general mal nommé
  (SVF 0,7965 non standard) — le vrai CVAT est dans planche_indices/repeindre_dataset.
- **Notebook d'entraînement canonique** (règle 2026-08-20) :
  `G:\Mon Drive\Colab Notebooks\rfdetr_unified_pipeline_v2.ipynb` — c'est LUI qu'on
  paramètre à chaque entraînement (copie locale docs/google_collab/ → édition cellule 2
  → redépôt G:). Depuis le 2026-09-03 sa section 11 EST l'éval outillée (clone du
  dépôt d'outils épinglé `EVAL_TOOLS_REF` — un commit POUSSÉ, sinon Colab voit les anciens
  outils —, courbes_eval + verif dans Colab, étude du seuil imprimée, puis cellule 11bis
  = CHOIX justifié des seuils sous le F1-max → packaging) ;
  `evaluation_results.json` n'est plus produit. Guide complet section par section
  (défauts rfdetr 1.8.3, checkpoints, pièges de reprise, sources) :
  `docs/google_collab/GUIDE-parametrage-rfdetr_unified_pipeline_v2.md`.
- **Un script scratchpad réutilisé deux sessions de suite doit être promu dans
  `tools/`** (leçon : points_a_recaler perdu dans une purge de scratchpad et réécrit
  deux fois avant promotion).
- Talus/fossés : 3 entités — `talus` et `fosse` (sources qui distinguent), `talus_fosse`
  (labels indistincts, ex. fossébutte Haye). Classes plateforme suffixées `<entite>_<site>` ;
  buffer de lignes standard pour tout NOUVEAU dataset : **7 m de largeur totale**
  (décision 2026-07-28 — absorbe les offsets de digitalisation ; datasets existants :
  Haye/Fontainebleau 4,8 m, Rambouillet/Saint-Germain/Blois 5 m, à régénérer au
  recalage) ; couches linéaires non entraînées en `ignorer:` (bloquent les négatifs
  sans annoter).
- **Recalage des vecteurs** (2026-07-28, spec `docs/superpowers/specs/2026-07-28-recalage-vecteurs-design.md`,
  skill `/recalage-zone`) : lignes recalées sur le LD (méthode B — profils perpendiculaires,
  pénalité de distance, couloir partagé entre voisines) avec revue humaine exhaustive dans
  `tools/review_recalage` et **calibration de l'algo par les corrections humaines**
  (géométries éditées = vérité terrain, non-régression sur les acceptées). Polarités :
  talus/parcellaire clair, fossé/chemin creux sombre, `talus_fosse` fusionné = sombre imposé.
  Seuils a_revoir surchargeables par zone (`seuils_statut:`, justifiés par mesure). GPKG
  final v2 déposé avec `geom_origine` + `decision_humaine` ; **pas de re-upload Roboflow
  avant que toutes les zones soient recalées** (remplacement groupé, re-slice 7 m d'abord).
- **Roboflow est retiré de la chaîne d'entraînement** (constat et décision utilisateur
  2026-11-16 : plus aucun upload depuis 2026-07, aucune famille active ne l'utilise, les
  corpus COCO du Drive alimentent directement le notebook Colab). `/dispatch-roboflow`,
  `/upload-roboflow`, `upload_roboflow_split.py` et `purge_roboflow_zone.py` restent pour
  les ANCIENS exports et envois (2025-07) ; on ne les propose plus après une découpe.
  Pour mémoire : la **source de vérité est locale** (split_manifest + upload_manifest) ; la
  plateforme est un miroir de contrôle qualité. Ses pièges connus (dédup corbeille,
  batch_name→file Annotate, annotation null = VOC vide, champ `labels` toujours vide,
  search plafonné à 250 à l'ordre instable, compteur de classes en cache) sont parés dans
  `upload_roboflow_split.py` — lire la mémoire persistante avant d'y toucher.

## Brouillons de chantier — `D:\brouillons\<chantier>\` (règle 2026-09-09)

Un chantier d'entraînement fabrique beaucoup de local jetable (rasters intermédiaires,
GPKG de revue, poids rapatriés, diagnostics). **Racine unique** `D:\brouillons\` ;
un dossier par chantier, nommé comme le corpus ou le modèle visé (`ponctuelles_2cl_v3`,
`depressions_grandes_v1`, `lineaires_v3`) — plus jamais un `D:\entrainement_*` par
chantier à la racine du disque.

- **Rien de durable ne vit là** : tout ce qui compte a une destination pérenne — Drive
  `zones/<zone>/` (sources, GPKG d'entités, MNT/LD), Drive
  `model-training/<famille>/` (datasets, corpus, runs, évaluations, package), repo
  (configs, manifests, notebook `docs/google_collab/`), plugin `data/models/`.
  Le brouillon est une copie de travail, jamais l'original.
- **`CHANTIER.md` à la racine du brouillon** : quoi, où ça part, ce qui reste à faire.
  (C'est la formalisation des `REMISE-*.md` / `REPRISE-*.md` déjà pratiqués.)
- **Toute config commitée qui pointe sur un brouillon porte son équivalent pérenne en
  commentaire** : `gpkg: D:/brouillons/<...>/x.gpkg  # = Drive training/vecteurs/<zone>_entites_l93_v3.gpkg`
  (gabarit : les `depressions_*_ld648_v1.yaml`). Sans ça, supprimer le brouillon rend la
  découpe irreproductible — au 2026-09-09, 27 configs pointaient sur `D:\entrainement_*`
  et 49 de leurs 54 lignes `raster:`/`gpkg:` n'avaient pas leur équivalent Drive.
- **Clôture** : quand les données travaillées sont déposées, les datasets créés et
  l'entraînement fait, le brouillon **se supprime**. Avant de proposer la suppression :
  `.venv\Scripts\python.exe tools\cloturer_chantier.py D:\brouillons\<chantier>` —
  verdict CLÔTURABLE (exit 0) ou À DÉPOSER (exit 2, liste par dossier). Ce qui sort
  SANS JUMEAU se traite : déposer, ou l'inscrire dans `cloture-ignore.txt` à la racine
  du brouillon (un motif glob par ligne, **justification obligatoire en commentaire** :
  dalles MNT IGN re-téléchargeables, mosaïques, journaux, intermédiaires périmés).
  **Avant de supprimer, archiver le `cloture-ignore.txt` dans `docs/`** (gabarit :
  `docs/cloture_brouillons_2026-09-09.md`) : c'est la seule trace de ce qui a été
  sciemment détruit. **La suppression reste une décision humaine** — l'outil ne
  supprime rien, il faut demander.
- Les dossiers de travail du repo (`datasets\`, `corpus\`, `audits\`) suivent la même
  règle : jetables une fois déposés, régénérables depuis les configs commitées.
- **Les données lourdes vivent sur D:, jamais sur C:** (règle utilisateur 2026-10-26 : C: n'a
  plus de place). `corpus\` et `datasets\` sont des **jonctions** vers
  `D:\training-models\corpus` et `D:\training-models\datasets` : les chemins relatifs des
  outils (`corpus\<nom>`, `datasets\<dataset>`) restent valables et tout ce qui s'y écrit va
  sur D:. Ne jamais supprimer ni recréer ces dossiers en dossiers ordinaires (une jonction
  absente se repose par `New-Item -ItemType Junction -Path corpus -Target D:\training-models\corpus`) ;
  vérifier `(Get-Item corpus).LinkType` = `Junction` avant un gros `build_corpus`/`slice_zone`.
  Tout autre dossier lourd (exports, runs, MNT, mosaïques, audits volumineux) se crée
  directement sur D: (`D:\training-models\…` ou `D:\brouillons\<chantier>\`), jamais dans le repo
  ni dans le profil utilisateur.

## Pièges de session (outil Bash, encodage, Drive) — mesurés 2026-09-06/08

- L'outil Bash **halve les antislashs** dans les heredocs (`'\\'` arrive en `'\'`,
  `b"a\\t"` devient une tabulation) : écrire les scripts avec Write, jamais de `\\`
  dans un heredoc ; construire l'antislash hors littéral (`bytes([92])`) ; dans un YAML
  entre guillemets doubles `\t` = tabulation → slashs avant partout.
- Tout script qui imprime des accents : `PYTHONIOENCODING=utf-8` (sinon crash charmap).
- `Get-PSDrive G` avant chaque accès Drive ; DriveFS mort = relancer
  `C:\Program Files\Google\Drive File Stream\launch.bat` et attendre ; `robocopy` exit 1 =
  succès ; grep sur G: = inventorier (`Get-ChildItem`) puis grep par liste de fichiers.
- Un job GPU écrit tout à la fin : sortie dans un fichier séparé, jamais dans le GPKG
  ouvert par QGIS ; témoin d'intégrité (effectif + sha256 WKB) avant/après tout run long.
- Commit à chaque jalon vérifié (configs, manifests, outils, skills), pas en fin de
  chantier (deux jours non commités le 2026-09-08).
- **Traitement long** (gabarit : `tools/ld_par_dalles.py`) : journal d'avancement écrit AU FIL
  DE L'EAU (n/total, %) ; écriture atomique (`.part` puis renommage) et reprise idempotente
  (ce qui existe est complet, on le saute) ; restes `.part` effacés au démarrage ; copies
  Drive vérifiées par lecture LOCALE (jamais un stat Drive par fichier) avec 3 essais ;
  `Get-PSDrive` avant chaque lot. Arrêter un ProcessPool = tuer aussi ses enfants
  `multiprocessing.spawn` (sinon ils continuent d'écrire — vécu 2026-11-17).
- **Itérer vite** (règle utilisateur 2026-11-25 : les échanges courts ont beaucoup de valeur) : tout traitement qu'on
  RELANCE (galerie, choix d'indices, recherche, contrôle) RÉUTILISE ce qu'il a déjà calculé (cache nommé d'après ses
  entrées : `galerie_audit` images, `comparer_indices` mesures par indice, `inventaire_donnees`, `courbes_eval`,
  reprise idempotente de `ld_par_dalles`) — ne jamais vider une sortie pour relancer ; tourne EN FOND dès que son
  entrée est prête, pendant qu'on avance sur autre chose ; est d'abord TESTÉ sur un échantillon (quelques dalles,
  quelques objets) avant de partir sur tout — vécu 2026-11-24 : 2 × 30 min de recherche de buttes avant de voir qu'elle
  ne triait rien ; lit ses données sur D: (copie locale du Drive) : DriveFS est lent et se démonte en cours de route.
- **Routine de fin de journée** : pousser les commits de ce dépôt (`claude-plugins` n'a pas de dépôt distant : commits locaux seulement) ;
  `inventaire_donnees.py --verif` puis `build_site_donnees.py` ; Notion pour ce qui a changé
  (`/archeologia:notion`) ; point des brouillons ouverts (chacun a son `CHANTIER.md` DÈS sa
  création) ; toute action terminée réécrit sa note de manifest en `DÉCISION <date>:` dans la
  foulée (une note périmée a induit en erreur 5 fois le 2026-11-16).
- **Dossier de vérification pour un tiers** (gabarit : `docs/verification_mines_vosges_2026-11/`
  sur le Drive) : projet QGIS 3.44 (`projet_qgis.py`), entités d'ORIGINE seules, indices de
  relief sur TOUTE l'emprise des entités (pas seulement autour des cas), couverture du plugin
  (`couverture_lidar.py`, raster décoché + zones < 30 %), un signet par cas, `LISEZ-MOI.md`
  court ; viser la version simple d'abord et montrer une capture avant de déposer.

## Rasters externes (GSI, IGN WMS, .asc…) — pièges mesurés

Cinq variantes de livraison cassées rencontrées en une semaine (2026-08) ; règles :

- **Estampiller/harmoniser AVANT tout VRT/mosaïque** : CRS absent (GSI Kerry),
  LOCAL_CS (GSI phase2), WKT custom étiqueté "EPSG:2154" (WMS IGN) → estampiller le
  vrai code EPSG (rasterio `r+`). Dtype discordant (WMS IGN Float32 vs Drive Float64)
  → convertir (`gdal_translate -ot`).
- **gdalbuildvrt SAUTE les dalles incompatibles EN SILENCE** (projection, dtype) et
  sort quand même un VRT « valide » : toujours `grep -c Skipping` sur ses logs, et
  **vérifier les fenêtres produites en PLEINE résolution** (compter les pixels
  valides) — un verdict CONFORME global peut mentir (médiane échantillonnée au 1/8).
- GDAL (OSGeo4W) ne lit PAS les chemins git-bash `/g/...` : toujours `G:/...`.
- **Slashs avant dans tout code/config généré** (le `\v` de `D:\veille_irlande`
  devient une tabulation verticale — déjà mordu trois fois) ; valider le YAML/JSON
  généré AVANT écriture (octets de contrôle compris).
- Archives : zips GSI à 4 structures + .7z (py7zr) ; détecter par magic bytes, pas
  par extension. WMS IGN : GeoTIFF exact par dalle via la grille WFS
  `IGNF_MNT-LIDAR-HD:dalle` (data.geopf.fr).
- Montages fragiles : **GoogleDriveFS meurt en cours de session** (3 fois en un
  jour, y compris en plein gdalwarp) — vérifier `Get-PSDrive` avant toute opération
  G:/D:, relancer via `Start-Process GoogleDriveFS.exe`, attendre le remontage ;
  robocopy exit 1 = succès (piège connu).

## Stockage Drive — zones

Racine : `G:\Mon Drive\Archeologia\Archeologia_Shared\data\zones`.
Renommages du 2026-10-28 (audit `docs/audit_donnees_2026-10-28/`) : `data_regions_v2` →
`zones` (base principale, COMPLÈTE : toute source y est, preuve fichier par fichier) ;
`data_regions` (v1) → `_backup_data_regions_2025`, vidé puis **SUPPRIMÉ le 2026-10-28**
(sources déplacées dans `zones`, 279 Gio de sorties pipeline 2025 purgés, corbeille Drive 30 j,
résumé `docs/audit_donnees_2026-10-28/purge_backup.md`). Il n'existe plus de v1 : toute
livraison reçue non auditée va dans `zones/_inbox/<livraison>/` (5 en attente au 2026-10-28 :
mormal, ille_et_vilaine, bretagne_2, vérité terrain Dreux, captures dropcloud), passe
`/audit-dataset`, puis devient une zone. Zips d'origine des livraisons : `raw/archives/`.
`zones/inventaire.json` (généré par `tools/inventaire_donnees.py`) est la SEULE source du
site `zones/index.html` (`tools/build_site_donnees.py`) : régénérer les deux après tout dépôt.
Rapport d'audit fondateur : https://claude.ai/code/artifact/c1ccfd2e-37b0-4bfc-bf8e-7c853b3bfb03
Audit du workflow + consolidation (2026-08-31) : `docs/audit_workflow_2026-08.html`
(artifact : https://claude.ai/code/artifact/a20c288a-b872-4abe-8a3a-119ab8133f81)

- Par zone `<region>/<dept>_<site>[_<annee>]` (snake_case ASCII) : `manifest.yaml` +
  `raw/` (**sources** — données livrées par l'archéologue ET données de base produites par
  nous : vecteurs labels + `raw/docs/` (rapports/thèses/DRAC) + `raw/MNT/` = MNT de base
  **et** indices de visualisation (SVF/HS/LD/VAT…) à plat) + `training/vecteurs/` (GPKG
  nettoyés, EPSG:2154 en France, CRS projeté natif à l'étranger — cf. § Entraînement « CRS des
  données ») + `training/roboflow/` (payloads d'upload + `upload_manifest.yaml`).
  `raw/` n'est plus « immuable » au sens strict (peut contenir des rasters régénérés) mais la
  règle « ne pas éditer en place sur G:, redéposer » tient. Convention : **le MNT de base et
  ses indices vont TOUJOURS dans `raw/MNT/`** (même endroit dans chaque zone). Les dalles
  LiDAR IGN source (`.laz`, ~100-140 Go/zone, re-téléchargeables) ne sont **pas** en cloud
  (pointeur manifest) ; les prédictions/détections du modèle restent **hors** `zones`
  (pipeline_results local — risque de contamination si mêlées au raw). `transformed/` renommé
  `training/` le 2026-07-22.
- Tags Roboflow par image : `<zone_id>` + `<region>`. Sous-classes : `<entite>_<site>`
  (ex. charbonniere_vosges). L'export Roboflow ne préserve PAS les tags : les
  `upload_manifest.yaml` locaux font foi.
- `index.html` à la racine de `zones` = site des données (9 vues : tableau de bord, carte, entités ×
  zones, zones, datasets, corpus, modèles, non utilisé, incohérences) ; il ne lit que
  `inventaire.json`. Régénérer après toute évolution (zone, dataset, corpus, modèle) :
  `tools\inventaire_donnees.py --verif` (CONFORME requis) puis `tools\build_site_donnees.py`.
  Les datasets découpés vivent dans `model-training/_datasets/` (jamais dans une zone), les
  corpus dans `model-training/<famille>/<sous>/corpus/` (plus de `dataset/`).
- **Notes typées** dans les `manifest.yaml` (alimentent la section « À traiter » de l'index) :
  `ARBITRAGE:` (bloquant, décision humaine), `TODO:` (action à mener), `ATTENTION:` (alerte
  non bloquante), `DÉCISION <date>:` (actée, informative), sans préfixe = info. Toujours
  écrire les nouvelles notes avec ces préfixes.
- Interdits absolus : supprimer/déplacer sans décision humaine explicite ; éditer un
  fichier en place sur G: (copie locale puis re-dépôt) ; écrire dans `_backup_data_regions_2025`.
- Écritures massives vers G: : toujours staging local puis `robocopy /E /MT:16`.
- Workflows : `/dispatch-roboflow` (ranger d'anciens exports Roboflow), `/audit-dataset` (auditer
  une livraison vecteur).
- Arbitrages pendants : aucun. Dept 44 : digitalisation **livrée le 2026-09-09** (après
  relance du 2026-07-16), déposée dans `zones/pays_de_la_loire/44_loire_atlantique/raw/`
  (`LiDAR_2024_2025_Digit_synthèse.gpkg` 3 882 polygones EPSG:2154, campagnes 2024/2025 ;
  `MNT/` 7 437 dalles km 0,5 m (CD44 2020, dont 4 illisibles à la source : LIDAR_367_6737 à 6740) + UNE seule dalle communale (Abbaretz) — et non 1 319 (constat 2026-11-17) ; `docs/` rapports ; copie locale
  `D:\data_regions\Loire Atlantique\`) ; reste à auditer (`/audit-dataset`) puis
  `/prepare-zone-training`.
  Vosges saônoises : résolu 2026-07-16 — Bourgogne-Franche-Comté confirmée par
  l'utilisateur (Mélisey 70270, Haute-Saône).
- Décisions actées 2026-07-27 (54_foret_de_haye, fusion parcellaire v1/v2) : quand deux
  versions d'une même entité coexistent, **garder toujours le tracé le plus long** ; sortir
  de l'emprise de la version la plus récente n'est pas disqualifiant.
- Décision actée 2026-07-27 : **split talus/fosse** — deux entités distinctes `talus` et
  `fosse` pour toute source qui les distingue (Fontainebleau) ; `talus_fosse` reste réservé
  aux sources fusionnées indissociables (Haye `fossébutte`) et au contrat plugin.
- Résolus le 2026-07-16 (base Notion + disque local) : `data_aude` = prénom du contact de
  la zone Blois (dépt 41 confirmé, cf. manifest sur le Drive) ; bataille de la Marne =
  Hauts-de-France confirmé (Ermenonville, Oise — l'hypothèse 77→IdF de l'audit était
  fausse) ; données Verdun retrouvées dans D:\data_regions\Verdun et restaurées dans v2
  (shapefiles complets + rasters 2013 + couche_regroupee.gpkg).
- Les données personnelles (noms/contacts des archéologues, issues de Notion) vivent dans
  les manifest.yaml du Drive privé — ne JAMAIS les committer dans ce repo public.
- Décisions actées 2026-07-16 : `verdun_3_classes` classe `abri`→`cratere` à la
  recréation ; base de recréation formes linéaires = `formes_lineaires_rmin10`
  (paramétrisation LD actuelle), `rmin20` = archive.

## Langue

Données, labels (`label_fr`) et interaction utilisateur : français. Code, commentaires et
identifiants : le code est en français-technique assumé (docstrings FR), les ids d'entités
sont du français translittéré ASCII (`charbonniere`, `chemin_creux`) — convention de tout
l'écosystème plugin/Roboflow.
