# Audit des données d'entraînement et de l'architecture `data_regions_v2` — 2026-10-28

> Complété le même jour par la partie locale (section 6, tableaux A12–A15, bloc `local_d` de l'inventaire) une fois `D:` monté.

Lecture seule sur le Drive. Inventaire machine-lisible : `docs/audit_donnees_2026-10-28/inventaire.json`
(zones, datasets, corpus, runs, modèles, incohérences, non-utilisé, v1 ; ids stables pour les jointures).
Les tableaux A1–A11 en annexe sont générés depuis ce JSON.

## 0. Périmètre, méthode, limites

| Racine | Contenu | Parcours |
|---|---|---|
| `G:/…/data/data_regions_v2` | 24 zones, 58 003 fichiers, **358,2 Gio** | 1 `os.walk` (8 s, métadonnées DriveFS en cache) + lecture des 24 `manifest.yaml`, des 12 `upload_manifest.yaml`, des 40 GPKG de `training/vecteurs` et des 6 GPKG de `raw/` (pyogrio) |
| `G:/…/data/data_regions` (v1, gelé) | 23 livraisons, 61 023 fichiers, **316,7 Gio** | 1 `os.walk` |
| `G:/…/model-training` | 6 familles + `_datasets` + `legacy_2025`, 502 453 fichiers, **171,6 Gio** | 1 `os.walk` (27 min, 58 % des fichiers dans `legacy_2025`) + lecture des 12 `metriques_eval.json` (dossiers `evaluation*/`) des runs et des 15 `corpus_manifest.yaml` |
| dépôt `training-models` | 73 `manifests/split`, 14 `manifests/corpus`, 78 `configs`, `taxonomy/entities.yaml` (34 canoniques + 11 candidates) | lecture directe |
| plugin vivant (profil QGIS) | 7 `model_card.yaml`, 11 `metriques_eval.json`, `zones_corpus.json`, `entities_catalog.json` | lecture directe |
| `D:` (monté en seconde passe) | 11 racines, 1 527,5 Gio inventoriés sur 1 690,9 utilisés, 172,1 libres : `pipeline_results` 1 281, `data_regions` 116, `veille_irlande` 39, `brouillons` 35, `training-models` 22 (jonctions du dépôt), `similar_projects` 17, `_chailluz_extract` 15, 5 petites racines | 1 `os.walk` par racine (local, < 15 s chacun) ; jumeaux par (nom, taille) contre les listes Drive/dépôt/plugin déjà scannées ; sha1 sur 783 fichiers d'échantillon pour les datasets/corpus |

**Non fait** (à dire avant les chiffres) : les zips de `_archives_roboflow` (7,1 Gio) et les dalles MNT (1 317 pour le 44) n'ont pas été ouverts ; `legacy_2025/` (25,2 Gio) n'est compté qu'en volume ; les empreintes local ↔ Drive ne sont calculées que sur un échantillon (section 6.1) ; la plateforme Roboflow n'a pas été interrogée ; `data/similar_projects` du Drive, `$RECYCLE.BIN` et `System Volume Information` de D: ne sont pas parcourus. La première passe avait été faite **sans D:** ; la seconde (section 6) comble ce manque : doublons locaux mesurés, écart 44 résolu, brouillons et `veille_irlande` inventoriés. Effectifs recoupés par deux sources chaque fois que possible (GPKG ↔ manifests de split ↔ manifests de corpus ↔ évals ↔ registre ↔ copies locales) ; les écarts sont dans `incoherences` (196 entrées).

## 1. Les douze constats majeurs

| # | Constat | Preuve | Gravité |
|---|---|---|---|
| 1 | **La jointure zone↔dataset↔corpus↔modèle n'existe nulle part en un seul endroit.** Elle est éclatée sur 6 artefacts non synchronisés : `configs/*.yaml` (`zone:`), `manifests/split` (`zone:`), `manifests/corpus` (datasets→zone), `modeles.yaml` (ids de zone COURTS, zones *mesurées*), `model_card.yaml` (corpus en texte libre — `enclos_fr_seg_ld_v1` ne cite même pas le sien), `zones_corpus.json` du plugin (emprises). L'index v2 ne lit que `modeles.yaml` et les `upload_manifest.yaml` legacy : il ignore les 73 datasets découpés et les 14 corpus. | `inventaire.json › incoherences[JOINTURE_MULTI_COPIES]`, `tools/tableau_modeles.py:827` | élevée |
| 2 | **Le registre `modeles.yaml` dit faux sur 3 modèles installés et 1 non installé** : `enclos_fr`, `enclos_ie`, `lineaires_seg_v3_1` y sont « expérimental » alors que leur model_card est « production » ; `formes_lineaires_ld_a15_rmin10_rm_rfdetr_seg_1` y est « production » alors qu'il n'est plus dans le plugin. Son champ `evaluation.seuil` est le F1-max mesuré, jamais le seuil déployé (7/7 modèles) ; son champ `zones` = zones mesurées par l'éval, pas apprises (`maj_registre` conserve `statut`/`entites`/`notes` à la main). | tableau A7, codes `STATUT_REGISTRE_VS_PLUGIN`, `REGISTRE_PRODUCTION_NON_INSTALLE`, `SEUIL_REGISTRE_EST_F1MAX` | élevée |
| 3 | **Les datasets découpés vivent à trois endroits** sur le Drive : `model-training/_datasets/` (54), `model-training/<famille>/<sous>/_datasets/` (14 : ponctuelles v3, dépressions, cratères, tranchées), `data_regions_v2/<zone>/training/datasets/` (5 : linéaires v2). Chacun des 73 a exactement UNE copie Drive (aucun manquant, aucun doublon) — mais il faut connaître l'histoire pour la trouver. Sur D:, `training-models\{datasets,corpus}` est un miroir **exact** des 73 + 14 (nom + taille sur 80 330 fichiers, sha1 sur échantillon) : 21,9 Gio de copie de travail saine. Les corpus sont rangés sous `dataset/` (8) ou `corpus/` (6) selon la famille. | tableau A4 colonne « emplacement », code `DATASETS_TROIS_EMPLACEMENTS`, `CORPUS_DOSSIER_NOMMAGE` | élevée |
| 4 | **v1 n'est pas gelé** : 7 livraisons y ont reçu des écritures après le 2026-07-16, dont **trois livraisons nouvelles jamais reprises en v2** : `data_forêt_de_mormal` (2026-08-31, rapport 172 Mio + zip SIG), `data_ille_et_vilaine` (2026-09-04, `anomalie_<contact>.gpkg`), `data_dreux` (sorties pipeline mais un `VT_charbonnière_Dreux.gpkg` = vérité terrain possible). Sur 316,7 Gio, **211,5 Gio sont des sorties de pipeline régénérables** (prédictions comprises) qui n'ont rien à faire dans un backup de sources. `D:\data_regions` (116 Gio) en est une copie locale à 90 %, avec un **4e contenu non repris** : `Bretagne/data_bretagne_2-20260714T115825Z-1-001.zip` (234,6 Mio, 2026-07-14) qui n'existe que sur D:. | tableau A8, codes `V1_GELE_MODIFIE`, `V1_NON_REPRIS` | élevée |
| 5 | **Les versions de GPKG d'entités ne sont pas cumulatives et aucun fichier ne dit laquelle fait foi** : 40 GPKG dans `training/vecteurs`, 18 obsolètes ou hors nommage, 6 zones avec plusieurs versions canoniques ; à Rambouillet `_v3` (ponctuelles revues) ne porte plus les 7 couches linéaires de `_v2`. La « version courante » dépend de la famille de modèle, ce que ni le manifest ni l'index n'expriment. | tableau A3, code `GPKG_VERSIONS_NON_CUMULATIVES` | élevée |
| 6 | **22 zones sur 24 s'écartent de la convention** (seules `70_vosges_saonoises` et `62_vimy` sont propres) : rasters hors `raw/MNT/` dans 3 zones (34,7 Gio : `raw/MNT_local`, `raw/Haye_MNT_IGN`, `raw/Fontainebleau_MNT_IGN`, `raw/Rambouillet_MNT_IGN`), 3 sous-dossiers de `raw/` avec accent ou tiret, 11 manifests sans `roboflow.tags`, 1 fichier à la racine d'une zone (`ie_sligo/suivi_corpus_snapshot…`), 296 `desktop.ini`. Le README de v2 décrit encore `transformed/` et `docs/` et pointe sur le dépôt `archeologia-pre-process`. | tableau A2, codes `ZONE_CONVENTION`, `README_V2_PERIME` | moyenne |
| 7 | **Le `manifest.yaml` est devenu un journal** : 191 notes, 71 Ko de prose, 122 `DÉCISION`, 23 `ATTENTION`, 8 `TODO`, 2 `ARBITRAGE` ; 5 variantes de schéma (`localisation`, `surface_km2`, `lien_drive_source`, `donnees_annoncees` présents ou non) ; 19/24 portent un contact nominatif. Rien n'y dit : GPKG courant, état de la chaîne (audité / découpé / entraîné), pointeurs vers les datasets et modèles. Un site ne peut rien en tirer de structuré sans relire les notes. | tableau A1 colonnes TODO/ARB/ATT, `zones[*].manifest` | moyenne |
| 8 | **Sur 34 entités canoniques, 12 sont entraînées ; 20 ont des vecteurs disponibles et n'ont jamais servi** (9 401 géométries dans 52 couches qu'aucun dataset ne consomme : `extraction` 832, `butte` 353, `structure` 276, `anomalie_topographique` 234, `tas` 183, Bretagne : `enclos` 211 lignes, `tumulus` 48, `enceinte` 31…) ; `abri` et `regroupement_crateres` n'ont aucun vecteur. Deux zones livrées n'ont ni GPKG d'entités ni dataset : `44_loire_atlantique` (232,9 Gio = 65 % du volume de v2, 3 882 polygones non audités) et `62_vimy` (7 574 cratères + 202 tranchées = référence gelée annoncée). Trois zones (`57_fenetrange`, `70_vosges_saonoises`, `30_la_capelle`) n'ont **aucun vecteur dans `raw/`** : leurs GPKG descendent d'exports Roboflow 2025, la livraison archéologue n'a jamais été déposée. | tableaux A10, A11, `non_utilise` | moyenne |
| 9 | **`model-training` pèse 171,6 Gio dont l'essentiel est régénérable ou mort** : 112,3 Gio de runs (checkpoints intermédiaires `checkpoint_N.ckpt` + poids dupliqués racine/`checkpoints/` sur 14 runs = 4,8 Gio), 33,6 Gio pour les 4 runs multicanal enclos jamais mesurés, 12,4 Gio de runs 2025 (verdun ×3, formes_lineaires ×3, yolo ×2) hors `legacy_2025/`, un projet étranger `tranchees/wall-cracks-instance-segmentation-yolov-11` (0,84 Gio), un corpus `lineaires_648_v2` de même taille et même nombre de fichiers que `lineaires_648_v3` (2 332 Mio, 7 782 fichiers chacun — mêmes 5 datasets, seules les classes diffèrent ; empreintes non comparées) sans manifest versionné, 3 copies de `rf-detr-seg-large.pt` hors `_poids_base`, 2 fichiers `=1.4.0` (artefact `pip install rfdetr>=1.4.0`), 2 lancements ratés jamais supprimés (`ponctuelles_det_ld_v1_20260904_*`). Côté D: : `pipeline_results` 1 280,9 Gio (913,7 de `.laz` IGN re-téléchargeables, 66 jumelés sur le Drive), `brouillons` 34,9 Gio, 172 Gio libres. | tableaux A5, A6, codes `RUN_SANS_EVAL`, `RUN_SANS_POIDS_NI_EVAL`, `CORPUS_DRIVE_SANS_MANIFEST` | moyenne |
| 10 | **Les évals installées ne sont pas homogènes** : 5/7 `metriques_eval.json` du plugin n'ont pas le champ `critere` (le plugin le lit depuis le 2026-10-08 ; `completer_metriques_eval.py` n'est pas passé) ; 5/7 modèles gardent un `evaluation_results.json` legacy à la racine ; `ponctuelles_2cl_det_ld_v1` est mesuré sous le nom `…_ep34` ; 23/52 configs de découpe pointent sur `D:` sans équivalent Drive en commentaire (règle 2026-09-09) ; 5 configs `lineaires_*_v1` n'ont pas de manifest. | codes `EVAL_SANS_CRITERE`, `EVAL_LEGACY_PRESENTE`, `EVAL_NOM_DIFFERENT`, `CONFIG_SANS_EQUIV_DRIVE`, `CONFIG_SANS_MANIFEST` | faible |
| 11 | **Les sources des 39 datasets enclos n'existent que sur D:** : les 9 LD irlandais à 1 m (`D:\veille_irlande\indices\ld`, 0,66 Gio), les 4 GPKG d'emprises FR et leurs LD (`corpus_enclos_fr\{vecteurs,ld}`, 0,53 Gio) — cibles des 13 configs `enclos_*` — et le décodeur SAM affiné de production (`sam_ft\decoder_ft4b.pt`) n'ont **aucune copie** Drive/dépôt/plugin. Les annotations (9 GPKG) sont déposées, pas ce qui permet de refaire les datasets ni l'assistant d'annotation. 1,3 Gio à déposer. | section 6.4, codes `LOCAL_SEUL_SOURCES_ENCLOS`, `LOCAL_SEUL_SAM_FT` | élevée |
| 12 | **La règle des brouillons (2026-09-09) n'est pas appliquée** : 21 chantiers dans `D:\brouillons`, 0 `cloture-ignore.txt`, 3 `CHANTIER.md`, 34,8 Gio sur 34,9 sans jumeau — dont 30,4 Gio dans `optim_pipeline` (jeux de référence lidar `.laz`/`.tif`), 2,9 dans les sorties de la recette 0.18.0 ; conférences et recettes rangées en « brouillon de chantier ». Aucun n'est clôturable en l'état. | section 6.2, tableau A14, codes `BROUILLON_SANS_JUMEAU`, `BROUILLON_SANS_CHANTIER_MD` | moyenne |

## 2. Partie A — Inventaire

### A.1 Volumes

| Racine | Gio | Fichiers | Dont |
|---|---|---|---|
| `data_regions_v2` | 358,2 | 58 003 | `raw/` 338,2 (rasters MNT/indices 324,1 ; `raw/docs` 12,9) ; `training/` 12,95 (roboflow legacy 9,26 ; datasets 2,28 ; vecteurs 1,41) ; `_archives_roboflow` 7,1 ; `_a_trier` vide |
| par région | — | — | pays_de_la_loire 232,9 (44 seul) ; ile_de_france 44,3 ; occitanie 23,3 ; grand_est 21,1 ; bretagne 11,8 ; bourgogne_franche_comte 10,2 ; centre_val_de_loire 5,8 ; hauts_de_france 1,5 ; irlande 0,0 (raw sur `D:\veille_irlande`) |
| `data_regions` (v1) | 316,7 | 61 023 | 211,5 régénérables (sorties pipeline, tuiles 2025) ; Haye indices archéologue 15,25 (seule copie cloud) ; chailluz `Download.zip` 14,7 (seule copie cloud des indices livrés) |
| `model-training` | 171,6 | 502 453 | runs 112,3 ; `legacy_2025` 25,2 (289 096 fichiers) ; enclos 52,3 ; ponctuelles 28,3 ; lineaires 24,2 ; crateres_tranchees 18,2 ; verdun 10,9 ; tranchees 6,5 |

### A.2 Zones — lire les tableaux A1 (chaîne), A2 (raw), A3 (GPKG)

La colonne « chaîne » de A1 résume en 7 points : vecteurs livrés · MNT/indices · GPKG d'entités · GPKG revu (champ `decision_humaine`) · dataset découpé · corpus · modèle installé appris dessus.

- **13 zones françaises sont au bout de la chaîne** (un modèle installé les a apprises) ; les 9 irlandaises aussi (enclos_ie). Les 2 restantes, `44_loire_atlantique` et `62_vimy`, sont des livraisons brutes non auditées.
- **Revue humaine** (`decision_humaine` + `geom_origine`) : présente sur les linéaires de Blois, Haye, Fontainebleau, Rambouillet, Saint-Germain et sur les ponctuelles de Chailluz, Vosges, Fenêtrange, Blois ; absente sur haut_doubs, Alès, La Capelle (ponctuelles non revues : `_v4` n'y porte que des `*_doublons`), Verdun, Bretagne, Irlande.
- **Raw sans vecteur archéologue** : `57_fenetrange`, `70_vosges_saonoises`, `30_la_capelle_et_masmolene` (dalles LD seules). Leurs GPKG d'entités n'ont donc pas de source brute sur le Drive — c'est une dette de provenance (les manifests le disent en prose, décision 2026-07-22).
- **Roboflow legacy** : 12 datasets 2025 dispatchés (`fours_charbonnieres_ldo` ×6, `formes_lineaires_rmin10/20` ×4, verdun ×2 = 14 429 images + 5 Gio à Verdun), aucun `upload_manifest.yaml` ne porte classes ni comptes (l'index doit relire les COCO), aucun n'est réutilisé par la génération 2026.
- **Manifests** : `zone_id`/`region` cohérents avec le chemin sur 24/24 ; `created` 2026-07-16 pour 13 zones, 2026-07-22 (chailluz, 44), 2026-08-06/07 (Irlande), 2026-09-04 (Vimy). TODO/ARBITRAGE/ATTENTION verbatim dans `zones[*].manifest.notes_a_traiter` (33 notes à traiter : 23 ATTENTION, 8 TODO, 2 ARBITRAGE — dont 3 TODO identiques « revue humaine des annotations v3 » sur haut_doubs/Alès/La Capelle, 1 TODO licence Vimy, 2 ARBITRAGE « paires d'annotations à bord plat » Vosges/Rambouillet).

### A.3 Chaîne d'usage — tableaux A4 (datasets), A5 (corpus), A6 (runs), A7 (modèles)

- **73 datasets découpés** (manifests versionnés), 22 zones, 5 familles de nommage : `lineaires_<zone>_ld_648_v2` (ancien schéma, 5), `fours_charb_*_ld648_v1` (8), `ponctuelles_*_ld648_v2/v3` (15), `depressions_*_ld648_v1` (4), `enclos_{fr,ie}_<zone>_{ld,csl,crim}648_v1` (39), `crateres_55_verdun_ld252_v1`, `tranchees_55_verdun_ld648_v1`. Tous à 648 px sauf cratères (252) ; GSD 0,5 m sauf enclos (1 m) et 3 datasets fours_charb à 0,454 m (dalles 2 201 px d'avant la correction de géoréf — **ces 3 datasets v1 restent sur le Drive avec le GSD faux**). 1 dataset hors corpus : `ponctuelles_25_chailluz_ld648_v2`.
- **14 corpus**, tous sur le Drive, tous avec `corpus_manifest.yaml` ; `genere_le` absent (`None`) sur 4 manifests Drive antérieurs au 2026-08-31 (enclos_ie ×3, fours_charbonnieres). 6 corpus sans aucune éval qui les cite : enclos csl/crim ×4 (runs entraînés, jamais mesurés), `enclos_frie_graduel_648_v1`, `ponctuelles_648_v2`.
- **24 runs d'entraînement** : 8 mesurés par l'éval outillée (12 `metriques_eval.json` sous `evaluation*/`, dont couverture et axe pour linéaires et tranchées ; les `comparaison_*` ne sont pas comptés), 14 sans mesure (4 multicanal, `lineaires_seg_v2_1` mesuré seulement dans l'éval de v3_1, 1 run partiel ponctuelles, 8 génération 2025). Package (`package/model_card.yaml`) présent sur 12 runs.
- **14 noms de modèles** (plugin ∪ registre ∪ évals) : 7 installés — tous `status: production`, tous avec fiches, poids `best.pth` + `best.onnx` + sidecar — ; 3 retirés (`cratere_circulaire_2`, `run_rf_detr_1`, `verdun_3_classes_1`) ; 4 mesurés mais non installés (`fours_charb_seg_ld_v1_ep41`, `lineaires_seg_v2_1`, `formes_lineaires…seg_1`, `ponctuelles_2cl_det_ld_v1_ep34` = alias du modèle installé). Zones apprises = zones mesurées pour les 7 installés (les évals portent `par_zone_classe`).

### A.4 Confrontation des sources — tableau A9

147 incohérences, 26 codes. Par gravité : élevée 10 (`JOINTURE_MULTI_COPIES`, `DATASETS_TROIS_EMPLACEMENTS`, `REGISTRE_PRODUCTION_NON_INSTALLE`, `GPKG_VERSIONS_NON_CUMULATIVES`, `V1_NON_REPRIS` ×3, `V1_GELE_MODIFIE` ×2 > 10 Mio, …), moyenne ~75, faible/info le reste. Les 47 `ZONE_CONVENTION` sont listées zone par zone dans `zones[*].ecarts_convention`.

### A.5 Non utilisé — tableaux A10, A11 et `inventaire.json › non_utilise`

| Catégorie | Compte | Ce qui manque pour l'utiliser |
|---|---|---|
| zones sans dataset | 2 (`44_loire_atlantique`, `62_vimy`) | `/audit-dataset` → `build_zone_gpkg` → LD (dalles IGN pour Vimy, `generer_ld` pour le 44) → `/prepare-zone-training` |
| couches de GPKG canoniques non consommées | 52 couches, 9 401 géométries | une décision par entité : classe à entraîner, fusion, ou `ignorer:` ; pour Bretagne (lignes) : fermeture en emprises (`fermer_lignes_emprises`) |
| entités canoniques jamais entraînées | 22 (20 avec vecteurs) | idem ; `abri`/`regroupement_crateres` : aucune donnée |
| dataset sans corpus | `ponctuelles_25_chailluz_ld648_v2` | remplacé par v3 : à archiver ou supprimer (décision humaine) |
| corpus sans run évalué | 6 | 4 multicanal : lancer le comparatif courbes_eval (3 passes) ; `ponctuelles_648_v2` et `frie_graduel` : périmés |
| runs sans éval | 14 | 4 multicanal à mesurer ; 9 génération 2025 à descendre dans `legacy_2025/` ; 1 run partiel à supprimer |
| évals sans modèle installé | 4 | normal (baselines/comparaisons), à étiqueter comme telles |
| datasets Roboflow legacy (`training/roboflow`) | 12, 9,3 Gio | aucun usage 2026 ; archive de provenance |

### A.6 data_regions v1 — tableau A8 : ce que le backup renommé doit garder

- **À garder (seule copie cloud)** : `data_foret_de_Hayes/Haye_MNT_INDICES` (15,25 Gio, indices du MNT archéologue non IGN, pointeur manifest Haye), `data_foret_de_chailluz/Download.zip` (14,7 Gio, indices livrés sans MNT de base), `data_Saint-Germain_Marly` (2e version `.asc` + zip d'origine, 10,3 Gio), les zips d'origine de Vimy et Bretagne (doublons des raw extraits, valeur = preuve d'intégrité).
- **À migrer dans la base principale avant toute chose** (jamais auditées) : `data_forêt_de_mormal` (172 Mio), `data_ille_et_vilaine` (`anomalie_<contact>.gpkg`), et le `VT_charbonnière_Dreux.gpkg` de `data_dreux` si c'est bien une vérité terrain.
- **Sans valeur** (régénérable, contient des prédictions = risque de contamination si remêlé au raw) : les `output_pipeline_plugin_*` de vosges (80,6 Gio), bataille_de_la_marne (49,5), Rambouillet (29,0), blois, la_capelle, dreux, fenetrange, mont_de_la_croix, hautes_chaumes_forez ; les `dataset_*` d'Alès (33 Gio de tuiles 2025) ; parroy/dracy (captures + logs). Total ≈ 211,5 Gio. Le README de la migration (2026-07-22) prévoyait un `training/pipeline_v1/` pour le dérivé léger : il n'a jamais été créé.
- **Sous-décision de 2026-07-22 jamais tranchée** : créer ou non des stubs de zone pour dreux, bataille_de_la_marne, hautes_chaumes_forez, mont_de_la_croix.

## 3. Partie B — Avis critique de l'architecture v2

Le principe de v2 (une zone = `manifest.yaml` + `raw/` immuable + `training/` dérivé, ids snake_case, décisions tracées) est **bon et a tenu** : 24/24 manifests cohérents avec le chemin, 73/73 datasets retrouvés, 14/14 corpus retrouvés, 0 perte constatée. Ce qui ne tient pas, c'est tout ce qui a été ajouté *autour* sans décider où vit la vérité.

| # | Point | Constat mesuré | Risque | Recommandation | Nature |
|---|---|---|---|---|---|
| 1 | Convention par zone | 22/24 zones avec ≥ 1 écart ; 3 zones à rasters hors `raw/MNT/` (34,7 Gio) ; 10 manifests sans tags ; 3 noms non ASCII ; `training/datasets/` dans 5 zones ; README périmé | un outil qui cherche `raw/MNT/` rate Haye/Fontainebleau/Rambouillet (c'est déjà le cas de `build_v2_index`) | Réécrire le README v2 depuis CLAUDE.md ; déplacer les 4 dossiers MNT sous `raw/MNT/<source>/` (Haye : `MNT/archeologue_27572/` + `MNT/ign/`) ; renommer les 3 dossiers accentués ; **ne rien faire d'autre par déplacement** | déplacement (4 dossiers, décision humaine) + convention |
| 2 | Vérité de la jointure | 6 copies, 3 divergentes (registre statut/zones/seuil ; model_card sans corpus ; index v2 aveugle aux datasets) | chaque site/outil recalcule sa propre jointure ; le registre a déjà menti (constat 2) | **Une source : `manifests/` du dépôt** (split + corpus, versionnés, sha1) + les `model_card` du plugin pour l'état installé. Le registre `modeles.yaml` devient **entièrement généré** (statut lu du plugin, zones apprises lues des corpus, seuil déployé + F1-max distincts) ou disparaît au profit d'`inventaire.json` | convention + outil |
| 3 | `model-training/` vs `<zone>/training/` | datasets à 3 endroits ; corpus sous `dataset/` ×8 et `corpus/` ×6 ; `_datasets/` racine contient aussi `35_anomalie_lidar_bretagne_raw/vecteurs` et `veille_irlande` (pas des datasets) | impossible d'écrire un chemin de dataset sans consulter l'historique ; `--out` erroné déjà vécu (rmtree) | **Un seul emplacement** : `model-training/_datasets/<dataset>/` (déjà 54/73) ; déplacer les 19 autres ; `corpus/` partout (8 renommages) ; sortir les 3 intrus de `_datasets/` | déplacement (19 + 8 + 3, décision humaine) |
| 4 | `manifest.yaml` journal | 191 notes / 71 Ko ; 5 schémas ; aucun champ d'état | un site ne peut afficher que des badges TODO/ARBITRAGE et des paragraphes | Garder les notes typées (elles sont la mémoire) mais ajouter un bloc **structuré et généré** : `etat: {audite, gpkg_courant: {<famille>: <fichier>}, datasets: [...], modeles: [...]}` — produit par l'outil d'inventaire, jamais à la main | convention + outil |
| 5 | Nommage | zone ids canoniques respectés ; datasets : 2 schémas (`lineaires_<site>_ld_648_v2` vs `<famille>_<zone_id>_ld648_vN`), `fours_charb_25_chailluz` ≠ `25_besancon_chailluz`, `ponctuelles_30_la_capelle` ≠ `30_la_capelle_et_masmolene` ; familles Drive `ponctuelles_3_classes` vs corpus `fours_charbonnieres_648_v1` ; runs = nom du modèle sauf `ponctuelles_det_ld_v1_<horodatage>` | jointure dataset→zone impossible par le nom seul (elle passe par `split_manifest.zone`) | Ne pas renommer l'existant (manifestes) ; pour tout nouveau dataset imposer `<famille>_<zone_id complet>_<repr>648_vN` ; nommer les runs comme le modèle | convention |
| 6 | README v2 vs CLAUDE.md | README : `transformed/`, `docs/`, `_a_trier` documenté (vide), dépôt `archeologia-pre-process` ; CLAUDE.md : `training/`, `raw/docs/`, `raw/MNT/` | le lecteur du Drive (un archéologue, Inès) lit le mauvais contrat | README généré depuis une section de CLAUDE.md, daté | convention |
| 7 | Résidus | `_a_trier/` vide (1 `desktop.ini`) ; `modeles.yaml.bak-2026-10-22` ; 296 `desktop.ini` v2 (+ 10 v1) ; `ie_sligo/suivi_corpus_snapshot_2026-08-06.yaml` ; `=1.4.0` ×2, `rf-detr-seg-large.pt` ×3 hors `_poids_base`, `wall-cracks-*` dans `model-training` | bruit dans tout inventaire, 1 Gio de poids/projet étrangers | supprimer (décision humaine, liste exacte dans `inventaire.json › v2_racine`, `model_training.autres`, `incoherences[CORPUS_DRIVE_SANS_MANIFEST]`) | suppression |
| 8 | Génération d'un site sans lire le Drive | l'index actuel relit manifests + GPKG (pyogrio) + COCO des payloads legacy à chaque build (minutes sur DriveFS) ; il date du 2026-09-28, antérieur au dépôt 44 et au registre du 22/10 ; rien ne décrit les datasets/corpus/runs | index périmé en permanence, build fragile (DriveFS meurt) | **Séparer collecte et rendu** : l'outil d'inventaire (ce script promu dans `tools/`) écrit `inventaire.json` à la racine du Drive + une copie dans le dépôt ; le site statique ne lit que ce JSON. Scan incrémental par zone (mtime) ; `split_manifest`/`corpus_manifest` comme source des effectifs (jamais relire les PNG/COCO) | outil |
| 9 | Données personnelles | 19/24 manifests portent `source.contact` ; 7 `lien_drive_source` privés | un site partagé exposerait noms et liens | l'inventaire ne copie jamais `contact` (fait ici) ; déplacer les contacts dans un `contacts.yaml` hors de l'arbre publié, ou champ `prive:` filtré par l'outil | convention |
| 10 | Poids | v2 : 324 Gio de rasters (65 % pour le 44 seul, dalles IGN re-téléchargeables) ; v1 : 211 Gio régénérables ; `model-training` : 112 Gio de runs dont ~95 Gio de `.ckpt` intermédiaires/poids dupliqués, 33,6 Gio de multicanal non mesuré, 25 Gio legacy | G: 95 Gio libres ; chaque scan/backup paie 800 Gio dont ~350 régénérables | règle écrite : un run clos ne garde que `checkpoint_best_*` (1 exemplaire) + `evaluation/` + `package/` ; MNT IGN = pointeur + script de re-téléchargement (déjà `telecharger_dalles_ign.py`) ; v1 : ne sauvegarder que la liste « à garder » de A.6 | suppression (décision humaine, gain estimé > 300 Gio) |

## 4. Architecture cible (compacte) et chemin de migration minimal

### 4.1 Arborescence

```
Archeologia_Shared/data/
  zones/                                  # ex data_regions_v2 — NOM NOUVEAU, distinct des deux anciens
    README.md                             # généré depuis CLAUDE.md § Stockage, daté
    inventaire.json                       # généré (tools/inventaire_donnees.py) — SEULE source du site
    index.html                            # site statique, lit inventaire.json
    _inbox/<livraison>/                   # livraisons reçues non auditées (remplace les écritures dans v1)
    _archives_roboflow/
    <region>/<dept>_<site>/
      manifest.yaml                       # identité + notes typées (manuel) + bloc `etat:` (généré)
      raw/{<livraison>/, MNT/<source>/, docs/}
      training/{vecteurs/<zone>_entites_l93_v<N>.gpkg, roboflow/}   # plus de datasets/ ici
  _backup_data_regions_2025/              # ex data_regions — lecture seule, purgé du régénérable (A.6)
model-training/
  _datasets/<dataset>/                    # LES 73, et rien d'autre
  _poids_base/
  <famille>/<sous_famille>/{corpus/<corpus>/, runs/training/<nom_du_modele>/, runs/inference/}
  legacy_2025/                            # + les runs 2025 encore dans verdun/, tranchees/, lineaires_rambouillet_foret_haye/
  index.html                              # dashboard tableau_modeles (inchangé)
```

Fichiers de métadonnées : `manifests/split/*.yaml` et `manifests/corpus/*.yaml` (dépôt, existants) restent la vérité des datasets/corpus ; `model_card.yaml` du plugin = vérité de l'installé ; `inventaire.json` = jointure calculée, jamais éditée ; `modeles.yaml` = généré ou supprimé.

### 4.2 Pourquoi un nom nouveau et pas `data_regions`

Renommer v2 en `data_regions` ferait pointer silencieusement tout chemin oublié (14 fichiers du dépôt hors docs, 11 docs, 2 fichiers OVH, 2 skills, les mémoires) vers la nouvelle base, et le backup renommé perdrait son nom historique dans 11 documents. Un nom nouveau rend chaque chemin périmé **cassant** (erreur immédiate) au lieu de **trompeur**.

### 4.3 Chemins codés en dur à mettre à jour (grep `data_regions`)

| Dépôt | Fichiers |
|---|---|
| `training-models` (code/skills) | `CLAUDE.md`, `README.md`, `.claude/settings.json` (permission `Read(//d/data_regions/**)`), skills `audit-dataset`, `corpus-irlande`, `dispatch-roboflow`, `prepare-zone-training`, `revue-annotations`, `tools/build_v2_index.py`, `tools/v2_index_template.html`, `tools/build_haye_gpkg.py`, `tools/cloturer_chantier.py`, `tools/dispatch_roboflow.py`, `tools/tableau_modeles.py` — 32 occurrences `data_regions_v2`, 10 `data_regions` |
| `training-models` (docs, historiques — ne pas réécrire, ajouter une note) | 11 fichiers (`docs/audit_*.html`, `migration_raw_v1_to_v2.md`, notebooks, specs) |
| plugin vivant | **aucun** (vérifié : 0 occurrence) |
| `archeologia-ovh` | `CLAUDE.md`, `_local/copie-drive-44/job.json` (rclone `gdrive:…/data_regions_v2/pays_de_la_loire…`) |
| `claude-plugins` | `archeologia/skills/fiche-classe-plugin/SKILL.md`, `archeologia/skills/installer-modele-plugin/SKILL.md` |
| mémoire persistante | fiches citant `data_regions_v2` (à relire au renommage) |

### 4.4 Ordre minimal

1. Figer : cet inventaire (fait) ; relancer le scan juste avant le renommage pour avoir l'état T0.
2. Renommer sur le Drive (2 renommages, décision humaine) ; attendre la ré-indexation DriveFS ; `Get-PSDrive G`.
3. Mettre à jour les chemins (tableau 4.3), commiter, relancer `tests\run_all.py` et le build de l'index.
4. Déplacer dans `_inbox/` les 4 livraisons non reprises (mormal, ille_et_vilaine, VT Dreux, et `data_bretagne_2` depuis `D:\data_regions\Bretagne`) puis les auditer ; déposer les 1,3 Gio de sources enclos et le décodeur SAM de `D:\veille_irlande` (section 6.4).
5. Seulement ensuite, par décisions séparées : les 4 dossiers MNT (B.1), les 19 + 8 + 3 déplacements de `model-training` (B.3), les suppressions (B.7, B.10).

## 5. Ce qui reste à vérifier

- `data/similar_projects` du Drive n'a pas été parcouru : le jumeau de `D:\ArcheologIA_similar_projects` (17 Gio, Angkor) n'est donc ni confirmé ni infirmé.
- `$RECYCLE.BIN` et `System Volume Information` de D: ne sont pas parcourus : ~163 Gio d'écart entre l'espace utilisé (1 690,9 Gio) et la somme des racines inventoriées (1 527,5 Gio).
- L'identité local ↔ Drive des datasets/corpus est prouvée par nom + taille sur 100 % des fichiers et par sha1 sur un **échantillon** (783 fichiers : manifests, COCO, 3 images par dataset) — pas sur la totalité des 80 330 fichiers.
- Les 3 datasets `fours_charb_*` à GSD 0,454 m : confirmer qu'ils ne sont plus consommés que par `fours_charbonnieres_648_v1` (corpus périmé) avant de les archiver.
- `ponctuelles/_audits/audit_final_2026-09-04/`, `enclos/*/VOIR-comparaison.txt`, `D:\brouillons\optim_pipeline\reference` (nature exacte des jeux de référence lidar_local/lidar_ign) : non lus.
- `D:\pipeline_results` n'a été confronté qu'au Drive, pas à la Géoplateforme/OVH (dépôt `archeologia-ovh`) : ce qui y est publié n'est pas mesuré ici.

## 6. Local D: — ce qui n'existe que sur le disque (complément du 2026-10-28, D: monté)

Tableaux A12–A15 en annexe ; bloc `inventaire.json › local_d`. D: : 1 863 Gio, **172,1 Gio libres**, 11 racines + 1 fichier (`corpus_enclos_fr_fermeture.log`, 181 octets).

### 6.1 `D:\training-models` (jonctions `datasets\` et `corpus\` du dépôt) — 21,9 Gio : un miroir exact

- **73 datasets + 14 corpus présents localement, tous IDENTIQUES à leur unique copie Drive** (même liste de fichiers, mêmes tailles, 80 330 fichiers comparés ; sha1 identique sur 87/87 échantillons, 783 fichiers hachés des deux côtés). Aucun dataset ni corpus n'existe que localement ; aucun ne diverge. Le « doublon local » cherché est donc une **copie de travail propre** de 21,9 Gio (10,96 datasets + 10,98 corpus), régénérable depuis le Drive — et réciproquement.
- 3 dossiers de `datasets\` ne sont pas des datasets (`35_anomalie_lidar_bretagne_raw`, `35_anomalie_lidar_bretagne_vecteurs`, `veille_irlande`) : ce sont les mêmes intrus que dans `model-training/_datasets/` du Drive (sauvegarde du 2026-08-31).
- Conséquence sur le constat 3 : chaque dataset existe en **deux** exemplaires (D: + Drive), ce qui est voulu, mais le Drive reste la seule copie pérenne — l'éparpillement en trois emplacements Drive demeure.

### 6.2 `D:\brouillons` — 34,9 Gio, 21 chantiers : la règle de clôture n'est pas appliquée

- **0 chantier sur 21 a un `cloture-ignore.txt`, 3 ont un `CHANTIER.md`** (`recette_0.18.0`, `crateres_tranchees_v2`, `qualite_jpg_flux`). Les deux brouillons clôturés le 2026-09-09 (`entrainement_ponctuelles`, `entrainement_lineaires_v3`) ont bien disparu ; aucun des 21 actuels n'y figure.
- **34,8 Gio sur 34,9 n'ont aucun jumeau** (nom + taille) sur le Drive, le dépôt ou le plugin — mais 30,4 Gio tiennent dans un seul chantier, `optim_pipeline` (banc d'optimisation du pipeline, 2026-02 → 2026-10-23) : `reference/` 27,75 Gio = jeux de référence `v2/lidar_local` 12,9, `v2/lidar_ign` 8,0, `v1/mnt_existant` 3,4 (14,2 Gio de `.tif` + 13,0 Gio de `.laz` IGN re-téléchargeables), `donnees/` 2,3 Gio. Rien n'y dit ce qui doit survivre au chantier.
- Les 20 autres pèsent 4,5 Gio : `recette_0.18.0` 2,87 (sorties de recette QGIS : tif 1,45 + laz 1,2, régénérables), `recette_0.17.0` 0,46, `verif_reglages` 0,22, `eval_lineaires_2026-10-22` 0,21 (dont `cache/` 0,2 : masques prédits — le rapport HTML de ce chantier est cité par CLAUDE.md et n'a pas de jumeau Drive ni dépôt), 2 dossiers de conférence 0,27 (figures et pack de design, uniques), `fiabilite_lineaires_2026-10-22` 0,10 (16/19 fichiers jumelés dans le plugin et le Drive), `vignettes_candidates` 0,09 (569 vignettes non retenues), 11 chantiers < 70 Mio (scripts de diagnostic, pkl, planches).
- Verdict par chantier (tableau A14) : **aucun n'est clôturable en l'état** faute de `cloture-ignore.txt` ; `fiches_classes_2026-09-10`, `reco_indices`, `sauvegarde_couture_2026-09-17` n'ont qu'un résidu < 1 Mio ; les conférences et recettes sont hors périmètre entraînement (à ranger ailleurs qu'en « brouillon de chantier » ou à justifier) ; `optim_pipeline` est la seule décision lourde (30 Gio).
- Racine de `D:\brouillons` : 6 fichiers hors sujet (`LISEZ-MOI.md`, `talisman.txt`, un `.mp4` de 6,5 Mio, une vignette, un JSON de politique de stats) — à sortir.

### 6.3 `D:\data_regions` — 116,0 Gio : copie locale historique de v1, avec 4 contenus uniques

- 10 dossiers. Par le jumeau nom + taille : `25_Besançon…Chailluz` (= `Download.zip` de v1), `54_la_foret_de_haye` (15,3 Gio : indices archéologue de v1, MNT repris en v2), `78_Foret_domaniale_Saint-Germain`, `Rambouillet_Archeo`, `data_aude` (4,9 Gio = `41_blois/raw` de v2), `vimy_foret_domaniale` (= `62_vimy/raw` de v2) sont des **copies à 100 %** de v1 ou v2.
- **L'écart 44 est résolu** : v1 et la copie locale portent les **mêmes 1 319 `.tif`** (dalles communales 50 cm + diff, 43,5 Gio) + 6 PDF + le GPKG de digitalisation (56,07 Gio chacun, 1 319 ∩ 1 319) ; v2 porte en plus **6 120 dalles km** (`raw/MNT/Dalles_Km_LiDAR_44_2020_MNT_RST_L93_50cm` : 7 438 tif, 213 Gio, dont les 1 317 dalles de v1) → v2 = v1 ∪ dalles km. Seul piège : les rapports T2/T3/T4 (4,2 à 4,6 Go chacun, même taille partout) portent **trois noms différents** selon la copie (suffixes `-001/-002/-003`, `(1)`, `.pdf.pdf`) — le jumeau par nom échoue, le jumeau par taille les retrouve.
- **Contenu unique** : `Verdun` 10,06 Gio sans jumeau (sorties du modèle YOLO 2025 `output_model_*`, `cratere_obus_yolo`, tuiles, `venv` 0,3 Gio — génération 2025, régénérable ; le raw `Verdun_MNT` 11,5 Gio et `Verdun_Shp` sont en v2) ; `Bretagne/data_bretagne_2-20260714T115825Z-1-001.zip` **234,6 Mio, 2026-07-14, jamais déposé ni audité** (v1 n'a que `data_bretagne_1`, 0,4 Mio) ; `dropcloud_10_08_2026…` : 5 captures PNG/JPG de sites bretons (Plougastel, Ploudiry, Scrignac, Guitte), 0,0 Gio, sans zone.

### 6.4 `D:\veille_irlande` — 38,9 Gio : les sources de 13 datasets enclos n'existent QUE là

- `raw/` est vide pour les 9 zones irlandaises sur le Drive ; les `annotations/*.gpkg` (9) sont bien déposées (jumeau `training/vecteurs` de chaque zone). **Tout le reste est local seulement** :
  - `indices/ld/ld_<zone>.tif` : les **9 rasters LD à 1 m** d'où sortent les 27 datasets irlandais (`configs/enclos_ie_*.yaml → raster:`), 0,66 Gio ; + SLRM/CVAT 1,25 Gio ;
  - `corpus_enclos_fr/vecteurs/{bretagne,fontainebleau,rambouillet,saint_germain}_emprises.gpkg` : les **GPKG d'emprises des 12 datasets enclos_fr** (`configs/enclos_fr_*.yaml → gpkg:`), 0,5 Mio ; `corpus_enclos_fr/ld/*.tif + *_ld_1m.vrt` : leurs LD (0,53 Gio) ; `dem/` 3,3 Gio, `dalles_ign/` 0,5 Gio, 2 Gio de `.laz`, 4 Gio de sorties de test ;
  - `sam_ft/` : **le décodeur SAM affiné de production** (`decoder_ft4b.pt`, 16 Mio) + 5 archives + `split_irlande.yaml`, `cascade_params.yaml`, `recalage_cercles_params.yaml` — 0,11 Gio, aucune copie nulle part ;
  - `suivi_corpus.yaml` (41 Ko, journal du corpus irlandais), `irlande_lidar_dalles_index.gpkg`, `prospection/prospection_sligo_v1.gpkg`, `modeles/enclos_fr_seg_v1/weights/best.pth` (taille ≠ de toute copie Drive : à identifier) ;
  - `dalles/` 4,13 Gio : mosaïques MNT GSI par secteur (re-téléchargeables par `telecharger_dalles_gsi.py`, mais 1 h de recalcul par secteur) ; `venv_adaf` 5,7 + `venv_sam` 5,0 Gio (environnements, régénérables depuis `envs/*-freeze.txt`) ; `_corbeille` 5,8 ; `adaf_test` 5,35 ; `adaf_repo` 1,6 (tar).
- **Si D: meurt** : les 39 datasets enclos restent entraînables (copies Drive) mais **irreproductibles** (ni LD ni emprises déposés : les configs pointent dans le vide, `CONFIG_SANS_EQUIV_DRIVE` ×13), l'assistant d'annotation SAM (`/corpus-irlande`) perd son décodeur, et le journal `suivi_corpus.yaml` disparaît. À déposer : `indices/ld` (0,66 Gio) et `corpus_enclos_fr/{vecteurs,ld}` (0,53 Gio) dans `raw/MNT/` et `training/vecteurs/` des zones concernées, `sam_ft/` dans `model-training/enclos/` — 1,3 Gio en tout.

### 6.5 Autres racines

| Racine | Gio | Nature | Jumeau |
|---|---|---|---|
| `pipeline_results` | **1 280,9** (120 375 f) | sorties du plugin 2025–2026 : **913,7 Gio de `.laz`** (nuages IGN, re-téléchargeables), 279 Gio de tif, La Capelle 516 (426 laz), `detection_carrieres` 275 (236 laz), Bretagne 126, Saint-Germain HD 114, `output_test_data_[contact]` 53, Vosges 32, `bench` 32… | 66,2 Gio jumelés (les `output_pipeline_*` copiés en v1, `_datasets` du banc) ; 1 214,8 Gio sans jumeau — tout est régénérable par le plugin sauf la trace des runs |
| `ArcheologIA_similar_projects` | 17,0 (100 f) | Archaeoscape Angkor 17,0 (dataset externe), Maya 0,05, tableau `datasets_lidar_archeologie.xlsx` | non comparé à `data/similar_projects` du Drive (non parcouru) |
| `_chailluz_extract` | 14,7 (21 f) | extraction du `Download.zip` de chailluz (indices SVF/HS/SLOPE/VAT, pas de MNT) | le zip lui-même est en v1 et `D:\data_regions` ; extraction régénérable |
| `tests_fonctionnement_plugin` | 1,5 (327 f) | `out/` 1,0 + `data/` 0,3 (tif, 6 laz) + `test_irlande` : banc de tests du plugin 2026-08 | 1,45 Gio sans jumeau ; régénérable |
| `bench` | 1,05 (2 531 f) | données du banc d'inférence (`data/` 0,7 = tuiles corpus, `modeles/` 0,26 : un `.pth` + un `.onnx`) | 0,78 Gio jumelés (corpus Drive) ; `modeles/` sans jumeau (tailles ≠ plugin) |
| `_staging_add_v2` | 0,29 (35 f) | staging du dépôt v2 du 2026-07-22 (PDF, manifests) | 100 % jumelés en v2 → **supprimable** |
| `conf` | 0,23 (2 f) | 2 présentations `.pptx` (Lille 2026-10-01, partie technique) | **aucun jumeau** Drive/dépôt — uniques |

### 6.6 Ce que D: change à l'audit

| Constat | Avant | Après D: |
|---|---|---|
| 3 (datasets) | 3 emplacements Drive, 1 copie chacun | + une copie locale **exacte** de tout (21,9 Gio) : pas de divergence, pas de dataset orphelin — l'éparpillement Drive reste le problème |
| 4 (v1) | 3 livraisons non reprises | **+ 1** : `data_bretagne_2` (234 Mio, 2026-07-14) n'existe que sur `D:\data_regions\Bretagne` ; `D:\data_regions` = 116 Gio de copie v1/v2 dont 10 Gio de sorties 2025 Verdun |
| 8 (zones irlandaises) | `raw/` vide, pointeur attendu | les sources (9 LD, 4 emprises FR, LD FR, SAM affiné) **n'existent que sur D:** : 13 configs irreproductibles si le disque meurt — nouveau constat **11** |
| 9 (poids) | 171,6 Gio Drive | **+ 1 527 Gio sur D:** dont 1 281 de `pipeline_results` (914 de `.laz`) et 35 de brouillons ; 172 Gio libres |
| 10 (règles) | configs sans équivalent Drive | **règle brouillons non appliquée** : 0/21 `cloture-ignore.txt`, 18/21 sans `CHANTIER.md`, 34,8 Gio sans jumeau dont 30,4 dans `optim_pipeline` — nouveau constat **12** |
| §5 (écart 44) | inexpliqué | **résolu** : v2 = v1 ∪ 6 120 dalles km ; PDF identiques sous 3 noms |


---

# Annexes — tableaux générés depuis `inventaire.json`

### Tableau A1 — zones de data_regions_v2 (24)

| zone | région | Gio | fichiers | modif | organisme | chaîne ●=ok (vect·MNT·GPKG·revu·dataset·corpus·modèle) | GPKG courant | datasets | corpus | modèles appris | TODO | ARB. | ATT. |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 25_haut_doubs | bourgogne_franche_comte | 7.22 | 568 | 2026-09-09 | — | ●●●○●●● | 25_haut_doubs_entites_l93_v4.gpkg | 3 | fours_charbonnieres_648_v1, ponctuelles_2cl_648_v3, ponctuelles_648_v2 | fours_charb_seg_ld_v1_ep41, ponctuelles_2cl_det_ld_v1, ponctuelles_2cl_det_ld_v1_ep34 | 1 | 0 | 1 |
| 70_vosges_saonoises | bourgogne_franche_comte | 0.34 | 135 | 2026-09-09 | Indépendante | ○●●●●●● | 70_vosges_saonoises_entites_l93_v3.gpkg | 4 | depressions_grandes_648_v1, fours_charbonnieres_648_v1, ponctuelles_2cl_648_v3, ponctuelles_648_v2 | depressions_grandes_seg_ld_v1, fours_charb_seg_ld_v1_ep41, ponctuelles_2cl_det_ld_v1, ponctuelles_2cl_det_ld_v1_ep34 | 0 | 1 | 0 |
| 25_besancon_chailluz | bourgogne_franche_comte | 2.67 | 22 | 2026-09-09 | — | ●●●●●●● | 25_besancon_chailluz_entites_l93_v3.gpkg | 4 | depressions_grandes_648_v1, fours_charbonnieres_648_v1, ponctuelles_2cl_648_v3 | depressions_grandes_seg_ld_v1, fours_charb_seg_ld_v1_ep41, ponctuelles_2cl_det_ld_v1, ponctuelles_2cl_det_ld_v1_ep34 | 1 | 0 | 1 |
| 35_anomalie_lidar_bretagne | bretagne | 11.84 | 3062 | 2026-09-28 | — | ●●●○●●● | anomalie_lidar_bretagne_entites_l93.gpkg | 3 | enclos_fr_648_crim_v1, enclos_fr_648_csl_v1, enclos_fr_648_v1, enclos_frie_graduel_648_v1 | enclos_fr_seg_ld_v1 | 0 | 0 | 2 |
| 41_blois | centre_val_de_loire | 5.83 | 1860 | 2026-09-09 | Ministère de la Culture | ●●●●●●● | 41_blois_entites_l93_v3.gpkg | 4 | depressions_grandes_648_v1, fours_charbonnieres_648_v1, lineaires_648_v3, ponctuelles_2cl_648_v3, ponctuelles_648_v2 | depressions_grandes_seg_ld_v1, formes_lineaires_ld_a15_rmin10_rm_rfdetr_seg_1, fours_charb_seg_ld_v1_ep41, lineaires_seg_v2_1, lineaires_seg_v3_1, ponctuelles_2cl_det_ld_v1, ponctuelles_2cl_det_ld_v1_ep34 | 0 | 0 | 0 |
| 54_foret_de_haye | grand_est | 5.92 | 5084 | 2026-08-04 | — | ●●●●●●● | 54_foret_de_haye_entites_l93_v2.gpkg | 1 | lineaires_648_v3 | formes_lineaires_ld_a15_rmin10_rm_rfdetr_seg_1, lineaires_seg_v2_1, lineaires_seg_v3_1 | 1 | 0 | 2 |
| 55_verdun | grand_est | 14.42 | 14528 | 2026-09-16 | Sorbonne Université (Paris 4) | ●●●○●●● | 55_verdun_entites_l93_v1.gpkg | 2 | crateres_252_v1, tranchees_648_v1 | crateres_seg_ld_v1, tranchees_seg_ld_v1 | 0 | 0 | 0 |
| 57_fenetrange | grand_est | 0.78 | 300 | 2026-09-09 | — | ○●●●●●● | 57_fenetrange_entites_l93_v4.gpkg | 4 | depressions_grandes_648_v1, fours_charbonnieres_648_v1, ponctuelles_2cl_648_v3, ponctuelles_648_v2 | depressions_grandes_seg_ld_v1, fours_charb_seg_ld_v1_ep41, ponctuelles_2cl_det_ld_v1, ponctuelles_2cl_det_ld_v1_ep34 | 0 | 0 | 0 |
| 77_fontainebleau | ile_de_france | 11.80 | 11993 | 2026-07-28 | SRA Île-de-France | ●●●●●●● | 77_fontainebleau_entites_l93_v2.gpkg | 4 | enclos_fr_648_crim_v1, enclos_fr_648_csl_v1, enclos_fr_648_v1, enclos_frie_graduel_648_v1, lineaires_648_v3 | enclos_fr_seg_ld_v1, formes_lineaires_ld_a15_rmin10_rm_rfdetr_seg_1, lineaires_seg_v2_1, lineaires_seg_v3_1 | 0 | 0 | 0 |
| 78_rambouillet | ile_de_france | 27.96 | 10169 | 2026-09-09 | — | ●●●●●●● | 78_rambouillet_entites_l93_v3.gpkg | 7 | enclos_fr_648_crim_v1, enclos_fr_648_csl_v1, enclos_fr_648_v1, enclos_frie_graduel_648_v1, fours_charbonnieres_648_v1, lineaires_648_v3, ponctuelles_2cl_648_v3, ponctuelles_648_v2 | enclos_fr_seg_ld_v1, formes_lineaires_ld_a15_rmin10_rm_rfdetr_seg_1, fours_charb_seg_ld_v1_ep41, lineaires_seg_v2_1, lineaires_seg_v3_1, ponctuelles_2cl_det_ld_v1, ponctuelles_2cl_det_ld_v1_ep34 | 0 | 1 | 0 |
| 78_saint_germain_marly | ile_de_france | 4.59 | 1331 | 2026-07-28 | SRA Île-de-France | ●●●●●●● | 78_saint_germain_marly_entites_l93_v2.gpkg | 4 | enclos_fr_648_crim_v1, enclos_fr_648_csl_v1, enclos_fr_648_v1, enclos_frie_graduel_648_v1, lineaires_648_v3 | enclos_fr_seg_ld_v1, formes_lineaires_ld_a15_rmin10_rm_rfdetr_seg_1, lineaires_seg_v2_1, lineaires_seg_v3_1 | 0 | 0 | 1 |
| 30_ales_garrigues_ne | occitanie | 19.39 | 1083 | 2026-09-09 | — | ●●●○●●● | 30_ales_garrigues_ne_entites_l93_v4.gpkg | 3 | fours_charbonnieres_648_v1, ponctuelles_2cl_648_v3, ponctuelles_648_v2 | fours_charb_seg_ld_v1_ep41, ponctuelles_2cl_det_ld_v1, ponctuelles_2cl_det_ld_v1_ep34 | 1 | 0 | 1 |
| 30_la_capelle_et_masmolene | occitanie | 3.91 | 178 | 2026-09-09 | — | ○●●○●●● | 30_la_capelle_et_masmolene_entites_l93_v4.gpkg | 3 | fours_charbonnieres_648_v1, ponctuelles_2cl_648_v3, ponctuelles_648_v2 | fours_charb_seg_ld_v1_ep41, ponctuelles_2cl_det_ld_v1, ponctuelles_2cl_det_ld_v1_ep34 | 1 | 0 | 1 |
| 44_loire_atlantique | pays_de_la_loire | 232.94 | 7455 | 2026-10-13 | — | ●●○○○○○ | — | 0 | — | — | 1 | 0 | 0 |
| ie_sligo | irlande | 0.00 | 8 | 2026-08-07 | NMS / GSI / The Discovery Programme | ○○●○●●● | sligo_annotations_v2.gpkg | 3 | enclos_frie_graduel_648_v1, enclos_ie_648_crim_v1, enclos_ie_648_csl_v1, enclos_ie_648_v1 | enclos_ie_seg_ld_v1 | 0 | 0 | 1 |
| ie_kerry | irlande | 0.00 | 5 | 2026-08-07 | NMS / GSI | ○○●○●●● | kerry_annotations_v1.gpkg | 3 | enclos_frie_graduel_648_v1, enclos_ie_648_crim_v1, enclos_ie_648_csl_v1, enclos_ie_648_v1 | enclos_ie_seg_ld_v1 | 0 | 0 | 2 |
| ie_boyne_valley | irlande | 0.00 | 5 | 2026-08-07 | NMS / GSI | ○○●○●●● | boyne_valley_annotations_v1.gpkg | 3 | enclos_frie_graduel_648_v1, enclos_ie_648_crim_v1, enclos_ie_648_csl_v1, enclos_ie_648_v1 | enclos_ie_seg_ld_v1 | 0 | 0 | 2 |
| ie_galway_01 | irlande | 0.00 | 5 | 2026-08-07 | NMS / GSI | ○○●○●●● | galway_01_annotations_v1.gpkg | 3 | enclos_frie_graduel_648_v1, enclos_ie_648_crim_v1, enclos_ie_648_csl_v1, enclos_ie_648_v1 | enclos_ie_seg_ld_v1 | 0 | 0 | 1 |
| ie_roscommon | irlande | 0.00 | 5 | 2026-08-07 | NMS / GSI | ○○●○●●● | roscommon_annotations_v1.gpkg | 3 | enclos_frie_graduel_648_v1, enclos_ie_648_crim_v1, enclos_ie_648_csl_v1, enclos_ie_648_v1 | enclos_ie_seg_ld_v1 | 0 | 0 | 1 |
| ie_galway_02 | irlande | 0.00 | 5 | 2026-08-07 | NMS / GSI | ○○●○●●● | galway_02_annotations_v1.gpkg | 3 | enclos_frie_graduel_648_v1, enclos_ie_648_crim_v1, enclos_ie_648_csl_v1, enclos_ie_648_v1 | enclos_ie_seg_ld_v1 | 0 | 0 | 1 |
| ie_galway_b_02 | irlande | 0.00 | 5 | 2026-08-07 | NMS / GSI | ○○●○●●● | galway_b_02_annotations_v1.gpkg | 3 | enclos_frie_graduel_648_v1, enclos_ie_648_crim_v1, enclos_ie_648_csl_v1, enclos_ie_648_v1 | enclos_ie_seg_ld_v1 | 0 | 0 | 2 |
| ie_galway_b_01 | irlande | 0.00 | 5 | 2026-08-12 | NMS / GSI | ○○●○●●● | galway_b_01_annotations_v1.gpkg | 3 | enclos_frie_graduel_648_v1, enclos_ie_648_crim_v1, enclos_ie_648_csl_v1, enclos_ie_648_v1 | enclos_ie_seg_ld_v1 | 0 | 0 | 2 |
| ie_cork_03 | irlande | 0.00 | 5 | 2026-08-12 | NMS / GSI | ○○●○●●● | cork_03_annotations_v1.gpkg | 3 | enclos_ie_648_crim_v1, enclos_ie_648_csl_v1, enclos_ie_648_v1 | enclos_ie_seg_ld_v1 | 0 | 0 | 1 |
| 62_vimy | hauts_de_france | 1.54 | 165 | 2026-09-09 | ONF | ●●○○○○○ | — | 0 | — | — | 2 | 0 | 1 |

### Tableau A2 — contenu de raw/ par zone

| zone | sous-dossiers de raw/ (fichiers, Gio) | types (Gio) | GPKG livré | écarts à la convention |
|---|---|---|---|---|
| 25_haut_doubs | quadrillage (6 f, 0.00 Gio); shapefiles_labels (7 f, 0.00 Gio); MNT (270 f, 6.82 Gio) | raster 6.82 | oui | plusieurs versions canoniques de GPKG d'entités sans indication de la version courante : 25_haut_doubs_entites_l93_v3.gpkg, 25_haut_doubs_entites_l93_v4.gpkg |
| 70_vosges_saonoises | MNT (60 f, 0.26 Gio) | raster 0.26 |  | — |
| 25_besancon_chailluz | VECTO (7 f, 0.00 Gio); MNT (3 f, 2.66 Gio) | raster 2.66 |  | GPKG hors nommage <zone>_entites_l93_vN : chailluz_charbonnieres_l93.gpkg, auto_labels.gpkg, chailluz_entites.gpkg; manifest sans roboflow.tags |
| 35_anomalie_lidar_bretagne | (fichier) anomalie_lidar_bretagne.dbf (1 f, 0.00 Gio); (fichier) anomalie_lidar_bretagne.prj (1 f, 0.00 Gio); (fichier) anomalie_lidar_bretagne.qmd (1 f, 0.00 Gio); (fichier) anomalie_lidar_bretagne.shp (1 f, 0.00 Gio); (fichier) anomalie_lidar_bretagne.shx (1 f, 0.00 Gio); MNT (3026 f, 11.84 Gio) | raster 11.06, image 0.78, vecteur 0.00 |  | GPKG hors nommage <zone>_entites_l93_vN : anomalie_lidar_bretagne_entites_l93.gpkg |
| 41_blois | data_aude (16 f, 0.00 Gio); MNT (36 f, 5.33 Gio) | raster 4.94, autre 0.39 |  | training/datasets/ dans la zone (les datasets découpés vivent aussi dans model-training/); plusieurs versions canoniques de GPKG d'entités sans indication de la version courante : 41_blois_entites_l93_v2.gpkg, 41_blois_entites_l93_v3.gpkg; GPKG hors nommage <zone>_entites_l93_vN : blois_entites_l93.gpkg, blois_entites.gpkg |
| 54_foret_de_haye | Haye_Shp_fourni_par_archéologue (63 f, 0.01 Gio); MNT_local (2 f, 3.21 Gio); Haye_MNT_IGN (318 f, 1.52 Gio) | raster 4.73, vecteur 0.01 |  | rasters hors raw/MNT/ : raw/MNT_local/ (2 fichiers, 3.21 Gio); rasters hors raw/MNT/ : raw/Haye_MNT_IGN/ (318 fichiers, 1.52 Gio); training/datasets/ dans la zone (les datasets découpés vivent aussi dans model-training/); sous-dossier de raw/ hors nommage ASCII (accent ou tiret) : Haye_Shp_fourni_par_archéologue; GPKG hors nommage <zone>_entites_l93_vN : haye_entites_l93.gpkg |
| 55_verdun | Verdun_Shp (78 f, 1.16 Gio); MNT (9 f, 6.97 Gio); docs (1 f, 0.00 Gio) | raster 6.97, vecteur 1.07, doc 0.09 |  | GPKG hors nommage <zone>_entites_l93_vN : couche_regroupee.gpkg |
| 57_fenetrange | MNT (142 f, 0.57 Gio) | raster 0.57 |  | plusieurs versions canoniques de GPKG d'entités sans indication de la version courante : 57_fenetrange_entites_l93_v3.gpkg, 57_fenetrange_entites_l93_v4.gpkg |
| 77_fontainebleau | Data_ONF (19 f, 0.00 Gio); SHP (14 f, 0.00 Gio); These_Sophie-David (4 f, 0.00 Gio); docs (8 f, 0.02 Gio); MNT (8397 f, 6.34 Gio); Fontainebleau_MNT_IGN (978 f, 4.65 Gio) | raster 10.99, doc 0.02, vecteur 0.01, image 0.00 |  | rasters hors raw/MNT/ : raw/Fontainebleau_MNT_IGN/ (978 fichiers, 4.65 Gio); training/datasets/ dans la zone (les datasets découpés vivent aussi dans model-training/); sous-dossier de raw/ hors nommage ASCII (accent ou tiret) : These_Sophie-David; GPKG hors nommage <zone>_entites_l93_vN : fontainebleau_onf_l93.gpkg, fontainebleau_entites_l93.gpkg |
| 78_rambouillet | 78_Foret-Rambouillet_SHP (39 f, 0.00 Gio); docs (1 f, 0.25 Gio); Rambouillet_MNT_IGN (1122 f, 25.32 Gio) | raster 25.32, doc 0.25, vecteur 0.00 |  | rasters hors raw/MNT/ : raw/Rambouillet_MNT_IGN/ (1122 fichiers, 25.32 Gio); training/datasets/ dans la zone (les datasets découpés vivent aussi dans model-training/); sous-dossier de raw/ hors nommage ASCII (accent ou tiret) : 78_Foret-Rambouillet_SHP; plusieurs versions canoniques de GPKG d'entités sans indication de la version courante : 78_rambouillet_entites_l93_v2.gpkg, 78_rambouillet_entites_l93_v3.gpkg; GPKG hors nommage <zone>_entites_l93_vN : rambouillet_entites_l93.gpkg |
| 78_saint_germain_marly | SHP (25 f, 0.00 Gio); docs (2 f, 0.01 Gio); MNT (690 f, 4.40 Gio) | raster 4.40, doc 0.01 |  | training/datasets/ dans la zone (les datasets découpés vivent aussi dans model-training/); GPKG hors nommage <zone>_entites_l93_vN : saint_germain_marly_entites_l93.gpkg |
| 30_ales_garrigues_ne | quadrillage (19 f, 0.00 Gio); shapefiles_labels (19 f, 0.00 Gio); MNT (515 f, 18.59 Gio) | raster 18.59, vecteur 0.00 | oui | plusieurs versions canoniques de GPKG d'entités sans indication de la version courante : 30_ales_garrigues_ne_entites_l93_v3.gpkg, 30_ales_garrigues_ne_entites_l93_v4.gpkg |
| 30_la_capelle_et_masmolene | MNT (83 f, 3.78 Gio) | raster 3.78 |  | plusieurs versions canoniques de GPKG d'entités sans indication de la version courante : 30_la_capelle_et_masmolene_entites_l93_v3.gpkg, 30_la_capelle_et_masmolene_entites_l93_v4.gpkg |
| 44_loire_atlantique | docs (7 f, 12.61 Gio); (fichier) LiDAR_2024_2025_Digit_synthèse.gpkg (1 f, 0.00 Gio); MNT (7439 f, 220.33 Gio) | raster 220.33, doc 12.61, vecteur 0.00 | oui | manifest sans roboflow.tags |
| ie_sligo | — (vide) |  |  |  |
| ie_kerry | — (vide) |  |  |  |
| ie_boyne_valley | — (vide) |  |  |  |
| ie_galway_01 | — (vide) |  |  |  |
| ie_roscommon | — (vide) |  |  |  |
| ie_galway_02 | — (vide) |  |  |  |
| ie_galway_b_02 | — (vide) |  |  |  |
| ie_galway_b_01 | — (vide) |  |  |  |
| ie_cork_03 | — (vide) |  |  |  |
| 62_vimy | docs (1 f, 0.03 Gio); interp_archeo (47 f, 0.00 Gio); MNT (93 f, 1.51 Gio) | raster 1.49, doc 0.03, autre 0.01, vecteur 0.00 |  | — |

### Tableau A3 — GPKG d'entités (training/vecteurs) : couches, effectifs, revue

| zone | GPKG | taille | modif | couches (effectif, † = decision_humaine présente) |
|---|---|---|---|---|
| 25_haut_doubs | 25_haut_doubs_entites_l93_v3.gpkg | 0.5 Mio | 2026-09-07 | charbonniere 9, four 1172, circular_depression 104 |
| 25_haut_doubs | 25_haut_doubs_entites_l93_v4.gpkg **(courant)** | 0.5 Mio | 2026-09-09 | charbonniere 9, four 941, four_doublons 231, circular_depression 104 |
| 70_vosges_saonoises | 70_vosges_saonoises_entites_l93_v3.gpkg **(courant)** | 20.7 Mio | 2026-09-08 | charbonniere 2618†, charbonniere_supprimees 3†, four 13†, circular_depression 787†, depression_circulaire_grande 306†, depression_circulaire_grande_supprimees 481†, depression_circulaire_grande_sam 306 |
| 25_besancon_chailluz | chailluz_charbonnieres_l93.gpkg | 0.3 Mio | 2026-07-22 | charbonnieres 1712 |
| 25_besancon_chailluz | auto_labels.gpkg | 0.1 Mio | 2026-08-21 | circular_depression_auto 92 |
| 25_besancon_chailluz | chailluz_entites.gpkg | 7.3 Mio | 2026-08-21 | charbonniere 1712, circular_depression 92 |
| 25_besancon_chailluz | 25_besancon_chailluz_entites_l93_v3.gpkg **(courant)** | 8.3 Mio | 2026-09-08 | charbonniere 200†, charbonniere_supprimees 1618†, depression_circulaire_grande 1012†, depression_circulaire_grande_supprimees 36†, depression_circulaire_grande_sam 1012 |
| 35_anomalie_lidar_bretagne | anomalie_lidar_bretagne_entites_l93.gpkg **(courant)** | 1.1 Mio | 2026-08-04 | enclos 211, enceinte 31, enclos_funeraire 3, fosse 124, tumulus 48, parcellaire 25, motte 23, voie 20, mur 5, eperon_barre 4, menhir 3, batiment 4, gisement_de_surface 2, megalithe 2, charbonniere 1, dolmen 1, douve 1, extraction 1 |
| 41_blois | blois_entites_l93.gpkg | 1.0 Mio | 2026-07-28 | parcellaire 3257, talus_fosse 1100, chemin_creux 134, charbonniere 644 |
| 41_blois | 41_blois_entites_l93_v2.gpkg | 3.5 Mio | 2026-07-28 | parcellaire 3257†, talus_fosse 1099†, chemin_creux 133†, charbonniere 644 |
| 41_blois | blois_entites.gpkg | 2.7 Mio | 2026-08-21 | charbonniere 644 |
| 41_blois | 41_blois_entites_l93_v3.gpkg **(courant)** | 7.0 Mio | 2026-09-08 | charbonniere 644†, depression_circulaire_grande 525†, depression_circulaire_grande_sam 525, parcellaire 3257†, talus_fosse 1099†, chemin_creux 133† |
| 54_foret_de_haye | haye_entites_l93.gpkg | 1.9 Mio | 2026-07-27 | chaussee 64, circular_depression 177, parcellaire 5926, rempart 35, talus_fosse 88, tas 183, tranchee_chasse 7 |
| 54_foret_de_haye | 54_foret_de_haye_entites_l93_v2.gpkg **(courant)** | 4.7 Mio | 2026-07-28 | chaussee 64, circular_depression 177, parcellaire 5909†, rempart 35, talus_fosse 88†, tas 183, tranchee_chasse 7 |
| 55_verdun | couche_regroupee.gpkg | 522.3 Mio | 2026-04-13 | couche_regroupe 1 |
| 55_verdun | 55_verdun_entites_l93_v1.gpkg **(courant)** | 760.6 Mio | 2026-09-09 | cratere 731905, tranchees_et_boyaux 17366 |
| 57_fenetrange | 57_fenetrange_entites_l93_v3.gpkg | 32.6 Mio | 2026-09-08 | charbonniere 276†, four 2†, circular_depression 3079†, depression_circulaire_grande 2686†, depression_circulaire_grande_supprimees 634†, depression_circulaire_grande_sam 2686 |
| 57_fenetrange | 57_fenetrange_entites_l93_v4.gpkg **(courant)** | 32.6 Mio | 2026-09-08 | charbonniere 276†, four 2†, circular_depression 3079†, depression_circulaire_grande 2682†, depression_circulaire_grande_sam 2682, depression_circulaire_grande_supprimees 638† |
| 77_fontainebleau | fontainebleau_onf_l93.gpkg | 0.8 Mio | 2026-07-22 | parcellaire 859, limites 124 |
| 77_fontainebleau | fontainebleau_entites_l93.gpkg | 4.7 Mio | 2026-07-27 | parcellaire 15606, fosse 1885, talus 1477, chemin_creux 931, tranchees_et_boyaux 270, circular_depression 1091, mare_pts 214, cratere 128, butte_pts 63, chaos_rocheux 326, mare 219, extraction 197, zone_sableuse 128, zone_perturbee 97, indice_archeo 46, forage 38, butte 15, enclos 11, amenagement_militaire 8, parquet 5 |
| 77_fontainebleau | 77_fontainebleau_entites_l93_v2.gpkg **(courant)** | 12.7 Mio | 2026-07-28 | parcellaire 15606†, fosse 1885†, talus 1477†, chemin_creux 931†, tranchees_et_boyaux 270, circular_depression 1091, mare_pts 214, cratere 128, butte_pts 63, chaos_rocheux 326, mare 219, extraction 197, zone_sableuse 128, zone_perturbee 97, indice_archeo 46, forage 38, butte 15, enclos 11, amenagement_militaire 8, parquet 5 |
| 78_rambouillet | rambouillet_entites_l93.gpkg | 2.8 Mio | 2026-07-27 | parcellaire 2893, talus_fosse 1070, chemin_creux 875, voie 152, talus 77, amenagement_militaire 25, fosse 22, charbonniere 5063, circular_depression_pts 1148, structure 276, cratere 247, butte 226, circular_depression 662, extraction 531, anomalie_topographique 234, enclos 30, blaireautiere 6 |
| 78_rambouillet | 78_rambouillet_entites_l93_v2.gpkg | 5.8 Mio | 2026-07-28 | parcellaire 2893†, talus_fosse 1070†, chemin_creux 875†, voie 152†, talus 77†, amenagement_militaire 25, fosse 22†, charbonniere 5063, circular_depression_pts 1148, structure 276, cratere 247, butte 226, circular_depression 662, extraction 531, anomalie_topographique 234, enclos 30, blaireautiere 6 |
| 78_rambouillet | 78_rambouillet_entites_l93_v3.gpkg **(courant)** | 1.6 Mio | 2026-09-09 | charbonniere 5055, charbonniere_doublons 5, circular_depression 637, depression_pts_ignorer 1148 |
| 78_saint_germain_marly | saint_germain_marly_entites_l93.gpkg | 1.1 Mio | 2026-07-28 | parcellaire 879, voie 293, talus 63, fosse 27, cratere 2528, circular_depression_pts 102, butte 49, circular_depression 356, extraction 103, anomalie_relief 30, amenagement_militaire 17, enclos 9 |
| 78_saint_germain_marly | 78_saint_germain_marly_entites_l93_v2.gpkg **(courant)** | 1.8 Mio | 2026-07-28 | parcellaire 879†, voie 293†, talus 63†, fosse 27†, cratere 2528, circular_depression_pts 102, butte 49, circular_depression 356, extraction 103, anomalie_relief 30, amenagement_militaire 17, enclos 9 |
| 30_ales_garrigues_ne | 30_ales_garrigues_ne_entites_l93_v3.gpkg | 1.5 Mio | 2026-09-07 | charbonniere 2723, four 1016, circular_depression 939 |
| 30_ales_garrigues_ne | 30_ales_garrigues_ne_entites_l93_v4.gpkg **(courant)** | 1.6 Mio | 2026-09-09 | charbonniere 2382, charbonniere_doublons 341, four 851, four_doublons 165, circular_depression 939 |
| 30_la_capelle_et_masmolene | 30_la_capelle_et_masmolene_entites_l93_v3.gpkg | 0.2 Mio | 2026-09-07 | charbonniere 51, four 198, circular_depression 69 |
| 30_la_capelle_et_masmolene | 30_la_capelle_et_masmolene_entites_l93_v4.gpkg **(courant)** | 0.3 Mio | 2026-09-09 | charbonniere 47, charbonniere_doublons 4, four 161, four_doublons 37, circular_depression 69 |
| ie_sligo | sligo_annotations_v2.gpkg **(courant)** | 0.2 Mio | 2026-08-07 | annotations 398 |
| ie_sligo | sligo_verite_terrain_v1.gpkg | 0.2 Mio | 2026-08-06 | verite_terrain 247 |
| ie_kerry | kerry_annotations_v1.gpkg **(courant)** | 0.1 Mio | 2026-08-07 | annotations 60 |
| ie_boyne_valley | boyne_valley_annotations_v1.gpkg **(courant)** | 0.1 Mio | 2026-08-07 | annotations 11 |
| ie_galway_01 | galway_01_annotations_v1.gpkg **(courant)** | 0.2 Mio | 2026-08-07 | annotations 181 |
| ie_roscommon | roscommon_annotations_v1.gpkg **(courant)** | 0.2 Mio | 2026-08-07 | annotations 160 |
| ie_galway_02 | galway_02_annotations_v1.gpkg **(courant)** | 0.2 Mio | 2026-08-07 | annotations 151 |
| ie_galway_b_02 | galway_b_02_annotations_v1.gpkg **(courant)** | 0.1 Mio | 2026-08-07 | annotations 53 |
| ie_galway_b_01 | galway_b_01_annotations_v1.gpkg **(courant)** | 0.1 Mio | 2026-08-12 | annotations 40 |
| ie_cork_03 | cork_03_annotations_v1.gpkg **(courant)** | 0.1 Mio | 2026-08-12 | annotations 35 |

### Tableau A4 — datasets découpés (manifests/split, 73)

| dataset | zone | date | repr. | img train/valid/test | annotations par classe | corpus | emplacement(s) Drive | config ↔ Drive |
|---|---|---|---|---|---|---|---|---|
| crateres_55_verdun_ld252_v1 | 55_verdun | 2026-09-09 | ld | 5101/1455/732 | cratere 749869 | crateres_252_v1 | mt/crateres_tranchees/crateres_1_classe/_datasets/crateres_55_verdun_ld252_v1 | oui |
| depressions_25_besancon_chailluz_ld648_v1 | 25_besancon_chailluz | 2026-09-08 | ld | 161/63/46 | depression_circulaire_grande 1349 | depressions_grandes_648_v1 | mt/ponctuelles/depressions_grandes/_datasets/depressions_25_besancon_chailluz_ld648_v1 | oui |
| depressions_70_vosges_saonoises_ld648_v1 | 70_vosges_saonoises | 2026-09-08 | ld | 102/30/19 | depression_circulaire_grande 330 | depressions_grandes_648_v1 | mt/ponctuelles/depressions_grandes/_datasets/depressions_70_vosges_saonoises_ld648_v1 | oui |
| depressions_41_blois_ld648_v1 | 41_blois | 2026-09-08 | ld | 312/81/30 | depression_circulaire_grande 628 | depressions_grandes_648_v1 | mt/ponctuelles/depressions_grandes/_datasets/depressions_41_blois_ld648_v1 | oui |
| depressions_57_fenetrange_ld648_v1 | 57_fenetrange | 2026-09-08 | ld | 710/156/124 | depression_circulaire_grande 3035 | depressions_grandes_648_v1 | mt/ponctuelles/depressions_grandes/_datasets/depressions_57_fenetrange_ld648_v1 | oui |
| enclos_fr_bretagne_crim648_v1 | 35_anomalie_lidar_bretagne | 2026-08-16 | crim | 119/35/22 | enclos_circulaire 361 | enclos_fr_648_crim_v1 | mt/_datasets/enclos_fr_bretagne_crim648_v1 | ? |
| enclos_fr_bretagne_csl648_v1 | 35_anomalie_lidar_bretagne | 2026-08-16 | csl | 119/35/22 | enclos_circulaire 361 | enclos_fr_648_csl_v1 | mt/_datasets/enclos_fr_bretagne_csl648_v1 | ? |
| enclos_fr_bretagne_ld648_v1 | 35_anomalie_lidar_bretagne | 2026-08-16 | ld | 119/35/22 | enclos_circulaire 361 | enclos_fr_648_v1, enclos_frie_graduel_648_v1 | mt/_datasets/enclos_fr_bretagne_ld648_v1 | non |
| enclos_fr_fontainebleau_crim648_v1 | 77_fontainebleau | 2026-08-16 | crim | 12/5/2 | enclos_circulaire 17 | enclos_fr_648_crim_v1 | mt/_datasets/enclos_fr_fontainebleau_crim648_v1 | ? |
| enclos_fr_fontainebleau_csl648_v1 | 77_fontainebleau | 2026-08-16 | csl | 12/5/2 | enclos_circulaire 17 | enclos_fr_648_csl_v1 | mt/_datasets/enclos_fr_fontainebleau_csl648_v1 | ? |
| enclos_fr_fontainebleau_ld648_v1 | 77_fontainebleau | 2026-08-16 | ld | 12/5/2 | enclos_circulaire 17 | enclos_fr_648_v1, enclos_frie_graduel_648_v1 | mt/_datasets/enclos_fr_fontainebleau_ld648_v1 | non |
| enclos_fr_rambouillet_crim648_v1 | 78_rambouillet | 2026-08-16 | crim | 29/9/6 | enclos_circulaire 42 | enclos_fr_648_crim_v1 | mt/_datasets/enclos_fr_rambouillet_crim648_v1 | ? |
| enclos_fr_rambouillet_csl648_v1 | 78_rambouillet | 2026-08-16 | csl | 29/9/6 | enclos_circulaire 42 | enclos_fr_648_csl_v1 | mt/_datasets/enclos_fr_rambouillet_csl648_v1 | ? |
| enclos_fr_rambouillet_ld648_v1 | 78_rambouillet | 2026-08-16 | ld | 29/9/6 | enclos_circulaire 42 | enclos_fr_648_v1, enclos_frie_graduel_648_v1 | mt/_datasets/enclos_fr_rambouillet_ld648_v1 | non |
| enclos_fr_saint_germain_crim648_v1 | 78_saint_germain_marly | 2026-08-16 | crim | 4/3/2 | enclos_circulaire 12 | enclos_fr_648_crim_v1 | mt/_datasets/enclos_fr_saint_germain_crim648_v1 | ? |
| enclos_fr_saint_germain_csl648_v1 | 78_saint_germain_marly | 2026-08-16 | csl | 4/3/2 | enclos_circulaire 12 | enclos_fr_648_csl_v1 | mt/_datasets/enclos_fr_saint_germain_csl648_v1 | ? |
| enclos_fr_saint_germain_ld648_v1 | 78_saint_germain_marly | 2026-08-16 | ld | 4/3/2 | enclos_circulaire 12 | enclos_fr_648_v1, enclos_frie_graduel_648_v1 | mt/_datasets/enclos_fr_saint_germain_ld648_v1 | non |
| enclos_ie_boyne_valley_crim648_v1 | ie_boyne_valley | 2026-08-13 | crim | 7/3/1 | enclos 14 | enclos_ie_648_crim_v1 | mt/_datasets/enclos_ie_boyne_valley_crim648_v1 | ? |
| enclos_ie_boyne_valley_csl648_v1 | ie_boyne_valley | 2026-08-13 | csl | 7/3/1 | enclos 14 | enclos_ie_648_csl_v1 | mt/_datasets/enclos_ie_boyne_valley_csl648_v1 | ? |
| enclos_ie_boyne_valley_ld648_v1 | ie_boyne_valley | 2026-08-13 | ld | 7/3/1 | enclos 14 | enclos_frie_graduel_648_v1, enclos_ie_648_v1 | mt/_datasets/enclos_ie_boyne_valley_ld648_v1 | non |
| enclos_ie_cork_03_crim648_v1 | ie_cork_03 | 2026-08-13 | crim | 22/6/4 | enclos 37 | enclos_ie_648_crim_v1 | mt/_datasets/enclos_ie_cork_03_crim648_v1 | ? |
| enclos_ie_cork_03_csl648_v1 | ie_cork_03 | 2026-08-13 | csl | 22/6/4 | enclos 37 | enclos_ie_648_csl_v1 | mt/_datasets/enclos_ie_cork_03_csl648_v1 | ? |
| enclos_ie_cork_03_ld648_v1 | ie_cork_03 | 2026-08-13 | ld | 22/6/4 | enclos 37 | enclos_ie_648_v1 | mt/_datasets/enclos_ie_cork_03_ld648_v1 | non |
| enclos_ie_galway_01_crim648_v1 | ie_galway_01 | 2026-08-13 | crim | 98/23/14 | enclos 188 | enclos_ie_648_crim_v1 | mt/_datasets/enclos_ie_galway_01_crim648_v1 | ? |
| enclos_ie_galway_01_csl648_v1 | ie_galway_01 | 2026-08-13 | csl | 98/23/14 | enclos 188 | enclos_ie_648_csl_v1 | mt/_datasets/enclos_ie_galway_01_csl648_v1 | ? |
| enclos_ie_galway_01_ld648_v1 | ie_galway_01 | 2026-08-13 | ld | 98/23/14 | enclos 188 | enclos_frie_graduel_648_v1, enclos_ie_648_v1 | mt/_datasets/enclos_ie_galway_01_ld648_v1 | non |
| enclos_ie_galway_02_crim648_v1 | ie_galway_02 | 2026-08-13 | crim | 84/24/10 | enclos 164 | enclos_ie_648_crim_v1 | mt/_datasets/enclos_ie_galway_02_crim648_v1 | ? |
| enclos_ie_galway_02_csl648_v1 | ie_galway_02 | 2026-08-13 | csl | 84/24/10 | enclos 164 | enclos_ie_648_csl_v1 | mt/_datasets/enclos_ie_galway_02_csl648_v1 | ? |
| enclos_ie_galway_02_ld648_v1 | ie_galway_02 | 2026-08-13 | ld | 84/24/10 | enclos 164 | enclos_frie_graduel_648_v1, enclos_ie_648_v1 | mt/_datasets/enclos_ie_galway_02_ld648_v1 | non |
| enclos_ie_galway_b_01_crim648_v1 | ie_galway_b_01 | 2026-08-13 | crim | 23/7/3 | enclos 38 | enclos_ie_648_crim_v1 | mt/_datasets/enclos_ie_galway_b_01_crim648_v1 | ? |
| enclos_ie_galway_b_01_csl648_v1 | ie_galway_b_01 | 2026-08-13 | csl | 23/7/3 | enclos 38 | enclos_ie_648_csl_v1 | mt/_datasets/enclos_ie_galway_b_01_csl648_v1 | ? |
| enclos_ie_galway_b_01_ld648_v1 | ie_galway_b_01 | 2026-08-13 | ld | 23/7/3 | enclos 38 | enclos_frie_graduel_648_v1, enclos_ie_648_v1 | mt/_datasets/enclos_ie_galway_b_01_ld648_v1 | non |
| enclos_ie_galway_b_02_crim648_v1 | ie_galway_b_02 | 2026-08-13 | crim | 26/8/6 | enclos 51 | enclos_ie_648_crim_v1 | mt/_datasets/enclos_ie_galway_b_02_crim648_v1 | ? |
| enclos_ie_galway_b_02_csl648_v1 | ie_galway_b_02 | 2026-08-13 | csl | 26/8/6 | enclos 51 | enclos_ie_648_csl_v1 | mt/_datasets/enclos_ie_galway_b_02_csl648_v1 | ? |
| enclos_ie_galway_b_02_ld648_v1 | ie_galway_b_02 | 2026-08-13 | ld | 26/8/6 | enclos 51 | enclos_frie_graduel_648_v1, enclos_ie_648_v1 | mt/_datasets/enclos_ie_galway_b_02_ld648_v1 | non |
| enclos_ie_kerry_crim648_v1 | ie_kerry | 2026-08-13 | crim | 32/11/5 | enclos 59 | enclos_ie_648_crim_v1 | mt/_datasets/enclos_ie_kerry_crim648_v1 | ? |
| enclos_ie_kerry_csl648_v1 | ie_kerry | 2026-08-13 | csl | 32/11/5 | enclos 59 | enclos_ie_648_csl_v1 | mt/_datasets/enclos_ie_kerry_csl648_v1 | ? |
| enclos_ie_kerry_ld648_v1 | ie_kerry | 2026-08-13 | ld | 32/11/5 | enclos 59 | enclos_frie_graduel_648_v1, enclos_ie_648_v1 | mt/_datasets/enclos_ie_kerry_ld648_v1 | non |
| enclos_ie_roscommon_crim648_v1 | ie_roscommon | 2026-08-13 | crim | 94/25/11 | enclos 184 | enclos_ie_648_crim_v1 | mt/_datasets/enclos_ie_roscommon_crim648_v1 | ? |
| enclos_ie_roscommon_csl648_v1 | ie_roscommon | 2026-08-13 | csl | 94/25/11 | enclos 184 | enclos_ie_648_csl_v1 | mt/_datasets/enclos_ie_roscommon_csl648_v1 | ? |
| enclos_ie_roscommon_ld648_v1 | ie_roscommon | 2026-08-13 | ld | 94/25/11 | enclos 184 | enclos_frie_graduel_648_v1, enclos_ie_648_v1 | mt/_datasets/enclos_ie_roscommon_ld648_v1 | non |
| enclos_ie_sligo_crim648_v1 | ie_sligo | 2026-08-13 | crim | 163/45/22 | enclos 401 | enclos_ie_648_crim_v1 | mt/_datasets/enclos_ie_sligo_crim648_v1 | ? |
| enclos_ie_sligo_csl648_v1 | ie_sligo | 2026-08-13 | csl | 163/45/22 | enclos 401 | enclos_ie_648_csl_v1 | mt/_datasets/enclos_ie_sligo_csl648_v1 | ? |
| enclos_ie_sligo_ld648_v1 | ie_sligo | 2026-08-13 | ld | 163/45/22 | enclos 401 | enclos_frie_graduel_648_v1, enclos_ie_648_v1 | mt/_datasets/enclos_ie_sligo_ld648_v1 | non |
| fours_charb_25_chailluz_ld648_v1 | 25_besancon_chailluz | 2026-08-21 | ld | 251/83/48 | charbonniere 1806, circular_depression 104 | fours_charbonnieres_648_v1 | mt/_datasets/fours_charb_25_chailluz_ld648_v1 | oui |
| fours_charb_25_haut_doubs_ld648_v1 | 25_haut_doubs | 2026-08-21 | ld | 644/179/101 | charbonniere 8, circular_depression 123, four 1318 | fours_charbonnieres_648_v1 | mt/_datasets/fours_charb_25_haut_doubs_ld648_v1 | oui |
| fours_charb_70_vosges_saonoises_ld648_v1 | 70_vosges_saonoises | 2026-08-21 | ld | 223/70/38 | charbonniere 2704, circular_depression 815, four 14 | fours_charbonnieres_648_v1 | mt/_datasets/fours_charb_70_vosges_saonoises_ld648_v1 | oui |
| fours_charb_41_blois_ld648_v1 | 41_blois | 2026-08-21 | ld | 211/62/33 | charbonniere 681 | fours_charbonnieres_648_v1, ponctuelles_648_v2 | mt/_datasets/fours_charb_41_blois_ld648_v1 | oui |
| fours_charb_57_fenetrange_ld648_v1 | 57_fenetrange | 2026-08-21 | ld | 726/220/117 | charbonniere 304, circular_depression 3514 | fours_charbonnieres_648_v1 | mt/_datasets/fours_charb_57_fenetrange_ld648_v1 | oui |
| fours_charb_78_rambouillet_ld648_v1 | 78_rambouillet | 2026-08-21 | ld | 988/330/136 | charbonniere 5513, circular_depression 688 | fours_charbonnieres_648_v1 | mt/_datasets/fours_charb_78_rambouillet_ld648_v1 | oui |
| fours_charb_30_ales_garrigues_ne_ld648_v1 | 30_ales_garrigues_ne | 2026-08-21 | ld | 1748/486/262 | charbonniere 3014, circular_depression 1047, four 1115 | fours_charbonnieres_648_v1 | mt/_datasets/fours_charb_30_ales_garrigues_ne_ld648_v1 | oui |
| fours_charb_30_la_capelle_ld648_v1 | 30_la_capelle_et_masmolene | 2026-08-21 | ld | 165/54/24 | charbonniere 55, circular_depression 86, four 221 | fours_charbonnieres_648_v1 | mt/_datasets/fours_charb_30_la_capelle_ld648_v1 | oui |
| lineaires_blois_ld_648_v2 | 41_blois | 2026-07-28 | ld | 1256/337/189 | chemin_creux 322, parcellaire 5784, talus_fosse 2588 | lineaires_648_v3 | v2/centre_val_de_loire/41_blois/training/datasets/lineaires_blois_ld_648_v2 | non |
| lineaires_haye_ld_648_v2 | 54_foret_de_haye | 2026-07-28 | ld | 803/231/134 | parcellaire 8734, talus_fosse 153 | lineaires_648_v3 | v2/grand_est/54_foret_de_haye/training/datasets/lineaires_haye_ld_648_v2 | non |
| lineaires_fontainebleau_ld_648_v2 | 77_fontainebleau | 2026-07-28 | ld | 1752/530/243 | chemin_creux 1533, fosse 2863, parcellaire 25475, talus 2688 | lineaires_648_v3 | v2/ile_de_france/77_fontainebleau/training/datasets/lineaires_fontainebleau_ld_648_v2 | non |
| lineaires_rambouillet_ld_648_v2 | 78_rambouillet | 2026-07-28 | ld | 1170/331/211 | chemin_creux 1140, fosse 24, parcellaire 4887, talus 110, talus_fosse 2046, voie 378 | lineaires_648_v3 | v2/ile_de_france/78_rambouillet/training/datasets/lineaires_rambouillet_ld_648_v2 | non |
| lineaires_saint_germain_ld_648_v2 | 78_saint_germain_marly | 2026-07-28 | ld | 409/129/53 | fosse 40, parcellaire 1647, talus 140, voie 550 | lineaires_648_v3 | v2/ile_de_france/78_saint_germain_marly/training/datasets/lineaires_saint_germain_ld_648_v2 | non |
| ponctuelles_25_chailluz_ld648_v2 | 25_besancon_chailluz | 2026-09-03 | ld | 252/82/50 | charbonniere 1806, circular_depression 113 | — | mt/_datasets/ponctuelles_25_chailluz_ld648_v2 | oui |
| ponctuelles_25_chailluz_ld648_v3 | 25_besancon_chailluz | 2026-09-07 | ld | 41/14/9 | charbonniere 215 | ponctuelles_2cl_648_v3 | mt/ponctuelles/ponctuelles_2_classes/_datasets/ponctuelles_25_chailluz_ld648_v3 | oui |
| ponctuelles_25_haut_doubs_ld648_v2 | 25_haut_doubs | 2026-09-04 | ld | 575/161/100 | charbonniere 10, circular_depression 117, four 1287 | ponctuelles_648_v2 | mt/_datasets/ponctuelles_25_haut_doubs_ld648_v2 | oui |
| ponctuelles_25_haut_doubs_ld648_v3 | 25_haut_doubs | 2026-09-07 | ld | 535/141/87 | charbonniere 12, four 1035 | ponctuelles_2cl_648_v3 | mt/ponctuelles/ponctuelles_2_classes/_datasets/ponctuelles_25_haut_doubs_ld648_v3 | oui |
| ponctuelles_70_vosges_saonoises_ld648_v2 | 70_vosges_saonoises | 2026-09-03 | ld | 223/70/38 | charbonniere 2699, circular_depression 815, four 14 | ponctuelles_648_v2 | mt/_datasets/ponctuelles_70_vosges_saonoises_ld648_v2 | oui |
| ponctuelles_70_vosges_saonoises_ld648_v3 | 70_vosges_saonoises | 2026-09-07 | ld | 186/69/29 | charbonniere 2806, four 14 | ponctuelles_2cl_648_v3 | mt/ponctuelles/ponctuelles_2_classes/_datasets/ponctuelles_70_vosges_saonoises_ld648_v3 | oui |
| ponctuelles_41_blois_ld648_v3 | 41_blois | 2026-09-07 | ld | 211/62/33 | charbonniere 681 | ponctuelles_2cl_648_v3 | mt/ponctuelles/ponctuelles_2_classes/_datasets/ponctuelles_41_blois_ld648_v3 | oui |
| ponctuelles_57_fenetrange_ld648_v2 | 57_fenetrange | 2026-09-03 | ld | 726/220/117 | charbonniere 304, circular_depression 3486 | ponctuelles_648_v2 | mt/_datasets/ponctuelles_57_fenetrange_ld648_v2 | oui |
| ponctuelles_57_fenetrange_ld648_v3 | 57_fenetrange | 2026-09-07 | ld | 119/36/17 | charbonniere 304 | ponctuelles_2cl_648_v3 | mt/ponctuelles/ponctuelles_2_classes/_datasets/ponctuelles_57_fenetrange_ld648_v3 | oui |
| ponctuelles_78_rambouillet_ld648_v2 | 78_rambouillet | 2026-09-03 | ld | 988/330/136 | charbonniere 5512, circular_depression 688 | ponctuelles_648_v2 | mt/_datasets/ponctuelles_78_rambouillet_ld648_v2 | oui |
| ponctuelles_78_rambouillet_ld648_v3 | 78_rambouillet | 2026-09-07 | ld | 935/304/122 | charbonniere 5510 | ponctuelles_2cl_648_v3 | mt/ponctuelles/ponctuelles_2_classes/_datasets/ponctuelles_78_rambouillet_ld648_v3 | oui |
| ponctuelles_30_ales_garrigues_ne_ld648_v2 | 30_ales_garrigues_ne | 2026-09-04 | ld | 1620/446/247 | charbonniere 2994, circular_depression 1058, four 1143 | ponctuelles_648_v2 | mt/_datasets/ponctuelles_30_ales_garrigues_ne_ld648_v2 | oui |
| ponctuelles_30_ales_garrigues_ne_ld648_v3 | 30_ales_garrigues_ne | 2026-09-07 | ld | 1391/376/191 | charbonniere 2645, four 971 | ponctuelles_2cl_648_v3 | mt/ponctuelles/ponctuelles_2_classes/_datasets/ponctuelles_30_ales_garrigues_ne_ld648_v3 | oui |
| ponctuelles_30_la_capelle_ld648_v2 | 30_la_capelle_et_masmolene | 2026-09-03 | ld | 167/46/22 | charbonniere 56, circular_depression 80, four 219 | ponctuelles_648_v2 | mt/_datasets/ponctuelles_30_la_capelle_ld648_v2 | oui |
| ponctuelles_30_la_capelle_ld648_v3 | 30_la_capelle_et_masmolene | 2026-09-07 | ld | 134/36/21 | charbonniere 52, four 180 | ponctuelles_2cl_648_v3 | mt/ponctuelles/ponctuelles_2_classes/_datasets/ponctuelles_30_la_capelle_ld648_v3 | oui |
| tranchees_55_verdun_ld648_v1 | 55_verdun | 2026-09-09 | ld | 657/190/104 | tranchees_et_boyaux 18942 | tranchees_648_v1 | mt/crateres_tranchees/tranchees_1_classe/_datasets/tranchees_55_verdun_ld648_v1 | oui |

### Tableau A5 — corpus (manifests/corpus, 14)

| corpus | date | classes | datasets | zones | img train/valid/test | annotations | Drive | runs évalués dessus |
|---|---|---|---|---|---|---|---|---|
| crateres_252_v1 | 2026-09-09 | cratere | 1 | 1 | 5101/1455/732 | cratere 749869 | crateres_tranchees/crateres_1_classe/corpus/crateres_252_v1 (corpus/) | crateres_tranchees/crateres_1_classe/runs/training/crateres_seg_ld_v1 |
| depressions_grandes_648_v1 | 2026-09-08 | depression_circulaire_grande | 4 | 4 | 1285/330/219 | depression_circulaire_grande 5342 | ponctuelles/depressions_grandes/corpus/depressions_grandes_648_v1 (corpus/) | ponctuelles/depressions_grandes/runs/training/depressions_grandes_seg_ld_v1 |
| enclos_fr_648_crim_v1 | 2026-08-31 | enclos_circulaire | 4 | 4 | 164/52/32 | enclos_circulaire 432 | enclos/enclos_fr/dataset/enclos_fr_648_crim_v1 (dataset/) | — |
| enclos_fr_648_csl_v1 | 2026-08-31 | enclos_circulaire | 4 | 4 | 164/52/32 | enclos_circulaire 432 | enclos/enclos_fr/dataset/enclos_fr_648_csl_v1 (dataset/) | — |
| enclos_fr_648_v1 | 2026-08-31 | enclos_circulaire | 4 | 4 | 164/52/32 | enclos_circulaire 432 | enclos/enclos_fr/dataset/enclos_fr_648_v1 (dataset/) | enclos/enclos_fr/runs/training/enclos_fr_seg_v1 |
| enclos_frie_graduel_648_v1 | 2026-08-31 | enclos_circulaire | 12 | 12 | 219/52/32 | enclos_circulaire 522 | enclos/enclos_fr/dataset/enclos_frie_graduel_648_v1 (dataset/) | — |
| enclos_ie_648_crim_v1 | None | enclos | 9 | 9 | 549/152/76 | enclos 1136 | enclos/enclos_ie/dataset/enclos_ie_648_crim_v1 (dataset/) | — |
| enclos_ie_648_csl_v1 | None | enclos | 9 | 9 | 549/152/76 | enclos 1136 | enclos/enclos_ie/dataset/enclos_ie_648_csl_v1 (dataset/) | — |
| enclos_ie_648_v1 | None | enclos | 9 | 9 | 549/152/76 | enclos 1136 | enclos/enclos_ie/dataset/enclos_ie_648_v1 (dataset/) | enclos/enclos_ie/runs/training/enclos_ie_seg_v1 |
| fours_charbonnieres_648_v1 | None | charbonniere, four, circular_depression | 8 | 8 | 4956/1484/759 | circular_depression 6377, charbonniere 14085, four 2668 | ponctuelles/ponctuelles_3_classes/corpus/fours_charbonnieres_648_v1 (corpus/) | ponctuelles/ponctuelles_3_classes/runs/training/fours_charbonnieres_seg_ld_v1 |
| lineaires_648_v3 | 2026-08-31 | parcellaire, talus_fosse, chemin_creux | 5 | 5 | 5390/1558/830 | parcellaire 47455, talus_fosse 10652, chemin_creux 2995 | lineaires/lineaires_3_classes/dataset/lineaires_648_v3 (dataset/) | lineaires/lineaires_3_classes/runs/training/lineaires_seg_v3_1 |
| ponctuelles_2cl_648_v3 | 2026-09-07 | charbonniere, four | 8 | 8 | 3552/1038/509 | charbonniere 12225, four 2200 | ponctuelles/ponctuelles_2_classes/corpus/ponctuelles_2cl_648_v3 (corpus/) | ponctuelles/ponctuelles_2_classes/runs/training/ponctuelles_2cl_det_ld_v1 |
| ponctuelles_648_v2 | 2026-09-04 | charbonniere, four, circular_depression | 7 | 7 | 4510/1335/693 | circular_depression 6244, charbonniere 12256, four 2663 | ponctuelles/ponctuelles_3_classes/corpus/ponctuelles_648_v2 (corpus/) | — |
| tranchees_648_v1 | 2026-09-09 | tranchees_et_boyaux | 1 | 1 | 657/190/104 | tranchees_et_boyaux 18942 | crateres_tranchees/tranchees_1_classe/corpus/tranchees_648_v1 (corpus/) | crateres_tranchees/tranchees_1_classe/runs/training/tranchees_seg_ld_v1 |

### Tableau A6 — runs d'entraînement sur le Drive (model-training/*/runs/training)

| run | Gio | dates | poids | package | metrics.csv | évaluations |
|---|---|---|---|---|---|---|
| crateres_tranchees/crateres_1_classe/runs/training/crateres_seg_ld_v1 | 3.91 | 2026-09-10 → 2026-09-16 | oui | oui | oui | evaluation [iou] crateres_seg_ld_v1 F1 0.6929 @ 0.37 |
| crateres_tranchees/tranchees_1_classe/runs/training/tranchees_seg_ld_v1 | 11.77 | 2026-09-09 → 2026-10-22 | oui | oui | oui | evaluation [iou] tranchees_seg_ld_v1 F1 0.5323 @ 0.345; evaluation_couverture [couverture] tranchees_seg_ld_v1 F1 0.7324 @ 0.25; evaluation_axe [axe] tranchees_seg_ld_v1 F1 0.7563 @ 0.28 |
| enclos/enclos_fr/runs/training/enclos_fr_seg_crim_v1 | 10.12 | 2026-08-21 → 2026-08-21 | oui | oui | oui | **sans mesure** |
| enclos/enclos_fr/runs/training/enclos_fr_seg_csl_v1 | 10.12 | 2026-08-21 → 2026-08-21 | oui | oui | oui | **sans mesure** |
| enclos/enclos_fr/runs/training/enclos_fr_seg_v1 | 10.10 | 2026-08-16 → 2026-09-16 | oui | oui | oui | evaluation [?] enclos_fr_seg_ld_v1 F1 0.4689 @ 0.41 |
| enclos/enclos_ie/runs/training/enclos_ie_seg_crim_v1 | 6.40 | 2026-08-21 → 2026-08-21 | oui | oui | oui | **sans mesure** |
| enclos/enclos_ie/runs/training/enclos_ie_seg_csl_v1 | 6.94 | 2026-08-20 → 2026-08-20 | oui | oui | oui | **sans mesure** |
| enclos/enclos_ie/runs/training/enclos_ie_seg_v1 | 6.89 | 2026-08-13 → 2026-09-16 | oui | oui | oui | evaluation [?] enclos_ie_seg_ld_v1 F1 0.7569 @ 0.42 |
| lineaires/lineaires_3_classes/runs/training/lineaires_seg_v3_1 | 6.26 | 2026-08-31 → 2026-10-22 | oui | oui | oui | evaluation [?] lineaires_seg_v3_1 F1 0.2641 @ 0.28, lineaires_seg_v2_1 F1 0.2572 @ 0.29, formes_lineaires_ld_a15_rmin10_rm_rfdetr_seg_1 F1 0.1051 @ 0.25; evaluation_couverture [couverture] lineaires_seg_v3_1 F1 0.4896 @ 0.185; evaluation_axe [axe] lineaires_seg_v3_1 F1 0.4794 @ 0.145 |
| lineaires/lineaires_5_classes/runs/training/lineaires_seg_v2_1 | 6.63 | 2026-07-28 → 2026-09-01 | oui | oui | oui | **sans mesure** |
| lineaires/lineaires_rambouillet_foret_haye/runs/training/formes_lineaires_ld_a15_rmin10_rm_1024_2 | 2.10 | 2026-02-17 → 2026-02-17 | oui |  |  | **sans mesure** |
| lineaires/lineaires_rambouillet_foret_haye/runs/training/formes_lineaires_ld_a15_rmin10_rm_512_2 | 1.68 | 2026-02-17 → 2026-02-18 | oui |  |  | **sans mesure** |
| lineaires/lineaires_rambouillet_foret_haye/runs/training/formes_lineaires_ld_a15_rmin10_rm_rfdetr_seg_1 | 0.91 | 2026-02-24 → 2026-05-12 | oui |  |  | **sans mesure** |
| ponctuelles/depressions_grandes/runs/training/depressions_grandes_seg_ld_v1 | 4.14 | 2026-09-08 → 2026-09-16 | oui | oui | oui | evaluation [?] depressions_grandes_seg_ld_v1 F1 0.8043 @ 0.395 |
| ponctuelles/ponctuelles_2_classes/runs/training/ponctuelles_2cl_det_ld_v1 | 6.17 | 2026-09-04 → 2026-09-16 | oui | oui | oui | evaluation [?] ponctuelles_2cl_det_ld_v1_ep34 F1 0.6407 @ 0.4 |
| ponctuelles/ponctuelles_3_classes/runs/training/fours_charbonnieres_seg_ld_v1 | 5.69 | 2026-08-21 → 2026-09-08 | oui |  | oui | evaluation [?] fours_charb_seg_ld_v1_ep41 F1 0.6008 @ 0.36 |
| ponctuelles/ponctuelles_3_classes/runs/training/ponctuelles_det_ld_v1_20260904_081858 | 4.82 | 2026-09-04 → 2026-09-04 | oui |  |  | **sans mesure** |
| ponctuelles/ponctuelles_3_classes/runs/training/ponctuelles_det_ld_v1_20260904_131416 | 0.00 | 2026-09-04 → 2026-09-04 | non |  |  | **sans mesure** |
| tranchees/tranchees-instance-segmentation-yolov-11/runs/training/tranchee-instance-segmentation-train-v0 | 0.05 | 2025-08-08 → 2025-08-08 | oui |  |  | **sans mesure** |
| tranchees/tranchees-instance-segmentation-yolov-11/runs/training/tranchee-instance-segmentation-train-v0-added-epochs | 0.05 | 2025-08-08 → 2025-08-08 | oui |  |  | **sans mesure** |
| tranchees/tranchees-semantic-segmentation-segformer/runs/run_tranchees_segformer_1 | 0.72 | 2026-02-03 → 2026-02-03 | non |  |  | **sans mesure** |
| verdun/verdun_1_class/runs/training/verdun_ld_cratere_circulaire | 1.66 | 2026-04-14 → 2026-04-23 | oui |  | oui | **sans mesure** |
| verdun/verdun_1_class/runs/training/verdun_ld_cratere_circulaire_2 | 1.66 | 2026-04-23 → 2026-04-23 | oui |  | oui | **sans mesure** |
| verdun/verdun_all_classes/runs/training/verdun_3_classes_1 | 3.57 | 2026-03-25 → 2026-03-26 | oui |  | oui | **sans mesure** |

### Tableau A7 — modèles (plugin vivant ∪ registre modeles.yaml ∪ évals Drive)

| modèle | installé | statut plugin | statut registre | classes | corpus | F1 / AP50 @ F1-max (critère) | seuil déployé | zones apprises | zones mesurées | fiabilité | fiches |
|---|---|---|---|---|---|---|---|---|---|---|---|
| cratere_circulaire_2 | non | — | retiré du plugin (2026-09-11) | — | — | — | — | 0 | 0 | — | — |
| crateres_seg_ld_v1 | oui | production | production | cratere | crateres_252_v1 | 0.6929 / 0.6515 @ 0.37 (iou) | 0.29 | 1 | 1 | — | oui |
| depressions_grandes_seg_ld_v1 | oui | production | production | depression_circulaire_grande | depressions_grandes_648_v1 | 0.8043 / 0.8236 @ 0.395 (iou?) | 0.29 | 4 | 4 | — | oui |
| enclos_fr_seg_ld_v1 | oui | production | expérimental | enclos | enclos_fr_648_v1 | 0.4689 / 0.4313 @ 0.41 (iou?) | 0.3 | 4 | 4 | — | oui |
| enclos_ie_seg_ld_v1 | oui | production | expérimental | enclos_circulaire | enclos_ie_648_v1 | 0.7569 / 0.7637 @ 0.42 (iou?) | 0.25 | 9 | 9 | — | oui |
| formes_lineaires_ld_a15_rmin10_rm_rfdetr_seg_1 | non | — | production | — | lineaires_648_v3 | 0.1051 / 0.0293 @ 0.25 (iou?) | — | 5 | 5 | — | — |
| fours_charb_seg_ld_v1_ep41 | non | — | expérimental | — | fours_charbonnieres_648_v1 | 0.6008 / 0.5903 @ 0.36 (iou?) | — | 8 | 8 | — | — |
| lineaires_seg_v2_1 | non | — | expérimental | — | lineaires_648_v3 | 0.2572 / 0.1551 @ 0.29 (iou?) | — | 5 | 5 | — | — |
| lineaires_seg_v3_1 | oui | production | expérimental | parcellaire, talus_fosse, chemin_creux | lineaires_648_v3 | 0.2641 / 0.1667 @ 0.28 (iou?) | 0.26 | 5 | 5 | axe | oui |
| ponctuelles_2cl_det_ld_v1 | oui | production | production | charbonniere, four | ponctuelles_2cl_648_v3 | 0.6407 / 0.6437 @ 0.4 (iou?) | 0.29 | 8 | 8 | — | oui |
| ponctuelles_2cl_det_ld_v1_ep34 | non | — | expérimental | — | ponctuelles_2cl_648_v3 | 0.6407 / 0.6437 @ 0.4 (iou?) | — | 8 | 8 | — | — |
| run_rf_detr_1 | non | — | retiré du plugin (2026-09-08) | — | — | — | — | 0 | 0 | — | — |
| tranchees_seg_ld_v1 | oui | production | production | tranchees_et_boyaux | tranchees_648_v1 | 0.5323 / 0.4918 @ 0.345 (iou) | 0.25 | 1 | 1 | axe | oui |
| verdun_3_classes_1 | non | — | retiré du plugin (2026-09-11) | — | — | — | — | 0 | 0 | — | — |

### Tableau A8 — data_regions v1 (gelé) : 23 livraisons

| livraison v1 | Gio | fichiers | dates | zone v2 | nature | valeur pour le backup | écrit après le gel |
|---|---|---|---|---|---|---|---|
| Grand-Est/data_vosges | 80.57 | 24566 | 2025-12-22 → 2026-02-28 | 70_vosges_saonoises | sorties pipeline (RVT + détections formes_lineaires + tuiles) — dérivé régénérable, contient des PRÉDICTIONS | régénérable |  |
| Pays de la Loire/data_Loire_Atlantique | 56.07 | 1336 | 2022-08-03 → 2026-09-22 | 44_loire_atlantique | livraison dept 44 (rapports + rasters) — v2 porte 233 Gio (MNT 1 317 dalles + GPKG + docs) | à comparer avec v2 (56 vs 233 Gio : contenus différents ?) | 2 f, 2 Mio |
| Hauts-de-France/data_bataille_de_la_marne | 49.45 | 6862 | 2025-12-19 → 2025-12-23 | **aucune** | sorties pipeline (SVF + détections tranchée) sur l'Oise (Ermenonville) — aucune zone v2 | régénérable ; zone candidate |  |
| Occitanie/data_Ales_Gard_GuarrigueNE | 33.05 | 11360 | 2025-05-07 → 2025-07-31 | 30_ales_garrigues_ne | tuiles datasets 2025 (MDH/SLO/SVF) + labels + quadrillage — labels repris en v2 raw/ | tuiles régénérables ; labels repris |  |
| Île-de-France/data_Rambouillet | 29.27 | 8945 | 2023-08-21 → 2026-07-28 | 78_rambouillet | sorties pipeline (RVT + détections run_rf_detr_1 / formes_lineaires) + SHP + rapports — SHP et rapports repris en v2 | régénérable ; raw repris | 1 f, 0 Mio |
| Grand-Est/data_foret_de_Hayes | 15.26 | 75 | 2025-03-12 → 2026-02-16 | 54_foret_de_haye | MNT + indices fournis par l'archéologue (15 Gio) + Haye_Shp — MNT_Haye.tif et shp repris, indices non migrés (pointeur) | indices = seule copie cloud (décision 2026-07-22 : pointeur) |  |
| Bourgogne-Franche-Comté/data_foret_de_chailluz | 14.72 | 2 | 2026-02-09 → 2026-02-09 | 25_besancon_chailluz | Download.zip 14,7 Gio (indices SVF/HS/SLOPE/VAT, pas de MNT de base) — vecteurs repris en v2 raw/VECTO, indices non migrés | seule copie cloud des indices livrés |  |
| Île-de-France/data_Saint-Germain_Marly | 10.28 | 2117 | 2018-06-12 → 2026-05-25 | 78_saint_germain_marly | livraison ONF (MNT .asc v1+v2, SHP, rapports, zip) — une version .asc + SHP + rapports repris | doublon partiel (2e version .asc + zip) |  |
| Centre-Val de Loire/data_blois | 9.76 | 191 | 2026-04-14 → 2026-04-22 | 41_blois | sorties pipeline + data_aude (SOLiDAR) — vecteurs et MNT repris en v2 | régénérable ; raw repris |  |
| Occitanie/data_la_capelle_et_masmolene | 5.89 | 817 | 2026-03-22 → 2026-04-26 | 30_la_capelle_et_masmolene | sorties pipeline (détections cratere_circulaire_2) — pas de raw archéologue | régénérable (prédictions) |  |
| Centre-Val de Loire/data_dreux | 3.82 | 1329 | 2025-12-22 → 2026-03-06 | **aucune** | sorties pipeline run_rf_detr_1 + VT_charbonnière_Dreux.gpkg (vérité terrain ?) — aucune zone v2 | à auditer : un GPKG de vérité terrain possible |  |
| Grand-Est/data_Verdun | 3.81 | 65 | 2025-03-12 → 2026-03-27 | 55_verdun | rasters 2013 + Verdun_Shp — repris en v2 (restauration depuis D:) | repris |  |
| Grand-Est/data_fenetrange | 2.76 | 2891 | 2026-02-16 → 2026-04-05 | 57_fenetrange | sorties pipeline (RVT + détections) — pas de raw archéologue ; v2 raw/ ne porte que les dalles LD | régénérable (prédictions) |  |
| Hauts-de-France/data_forêt_de_vimy | 1.03 | 2 | 2026-09-04 → 2026-09-04 | 62_vimy | zip livraison ONF (déposé le 2026-09-04, APRÈS le gel) — extrait en v2 | doublon du raw v2 (zip) | 1 f, 1057 Mio |
| Bourgogne-Franche-Comté/data_mont_de_la_croix | 0.59 | 101 | 2026-01-15 → 2026-01-15 | **aucune** | sorties pipeline (détections charbonnière/four) — emprise recouverte par 25_haut_doubs | régénérable (prédictions) |  |
| Rhône-Alpes/data_hautes_chaumes_forez | 0.20 | 256 | 2026-03-11 → 2026-03-12 | **aucune** | sorties pipeline formes_lineaires — aucune zone v2 | régénérable (prédictions) |  |
| Hauts-de-France/data_forêt_de_mormal | 0.17 | 3 | 2026-08-31 → 2026-08-31 | **aucune** | NOUVELLE livraison 2026-08-31 (rapport PDF 172 Mio + zip données SIG) — aucune zone v2, jamais auditée | À MIGRER / auditer | 2 f, 172 Mio |
| Île-de-France/data_Fontainebleau | 0.05 | 67 | 2026-03-06 → 2026-03-06 | 77_fontainebleau | livraison ONF + thèse (SHP, PDF) — repris en v2 | repris |  |
| Grand-Est/data_foret_de_parroy | 0.00 | 5 | 2026-09-02 → 2026-09-02 | **aucune** | NOUVEAU 2026-09-02 : 3 captures LD + journal pipeline — pas une livraison | sans valeur (captures) | 4 f, 2 Mio |
| Bourgogne-Franche-Comté/data_haut_doubs | 0.00 | 16 | 2025-07-30 → 2025-08-04 | 25_haut_doubs | labels fours à chaux + quadrillage — repris en v2 raw/ | repris |  |
| Bretagne/data_bretagne_1 | 0.00 | 2 | 2026-06-16 → 2026-06-16 | 35_anomalie_lidar_bretagne | zip livraison — extrait en v2 raw/ | doublon (zip) |  |
| Bourgogne-Franche-Comté/data_forêt_de_dracy | 0.00 | 3 | 2026-09-02 → 2026-09-02 | **aucune** | NOUVEAU 2026-09-02 : 2 journaux pipeline — pas une livraison | sans valeur (logs) | 2 f, 0 Mio |
| Bretagne/data_ille_et_vilaine | 0.00 | 2 | 2026-09-04 → 2026-09-04 | **aucune** | NOUVEAU 2026-09-04 : anomalie_<contact>.gpkg — livraison vecteur jamais auditée, pas de zone v2 | À MIGRER / auditer | 1 f, 0 Mio |

### Tableau A9 — incohérences relevées (par code)

| code | n | gravité | constat (premier cas) | objets |
|---|---|---|---|---|
| ZONE_CONVENTION | 47 | faible | plusieurs versions canoniques de GPKG d'entités sans indication de la version courante : 25_haut_doubs_entites_l93_v3.gpkg, 25_haut_doubs_entites_l93_v4.gpkg | 25_besancon_chailluz, 25_haut_doubs, 30_ales_garrigues_ne, 30_la_capelle_et_masmolene, 35_anomalie_lidar_bretagne, 41_blois, 44_loire_atlantique, 54_foret_de_haye … |
| CONFIG_SANS_EQUIV_DRIVE | 23 | moyenne | chemin raster/gpkg local sans équivalent Drive en commentaire (règle 2026-09-09) | enclos_fr_bretagne_ld648_v1.yaml, enclos_fr_fontainebleau_ld648_v1.yaml, enclos_fr_rambouillet_ld648_v1.yaml, enclos_fr_saint_germain_ld648_v1.yaml, enclos_ie_boyne_valley_ld648_v1.yaml, enclos_ie_cork_03_ld648_v1.yaml, enclos_ie_galway_01_ld648_v1.yaml, enclos_ie_galway_02_ld648_v1.yaml … |
| RUN_SANS_EVAL | 14 | moyenne | run avec poids mais sans metriques_eval.json (« sans mesure ») | enclos_fr_seg_crim_v1, enclos_fr_seg_csl_v1, enclos_ie_seg_crim_v1, enclos_ie_seg_csl_v1, formes_lineaires_ld_a15_rmin10_rm_1024_2, formes_lineaires_ld_a15_rmin10_rm_512_2, formes_lineaires_ld_a15_rmin10_rm_rfdetr_seg_1, lineaires_seg_v2_1 … |
| CORPUS_DRIVE_SANS_MANIFEST | 11 | moyenne | corpus/dataset d'entraînement sur le Drive sans manifest versionné dans manifests/corpus/ (génération antérieure ou export Roboflow) | =1.4.0, Fosse_circulaire-semantic_segmentation-3, crack-1, formes_lineaires-2, formes_lineaires_ld_a15_rmin10_rm-1, formes_lineaires_ld_a15_rmin10_rm-2, lineaires_648_v2, rf-detr-seg-large.pt … |
| CORPUS_DOSSIER_NOMMAGE | 8 | faible | corpus déposé sous `dataset/` au lieu de `corpus/` (deux conventions coexistent dans model-training) | enclos_fr_648_crim_v1, enclos_fr_648_csl_v1, enclos_fr_648_v1, enclos_frie_graduel_648_v1, enclos_ie_648_crim_v1, enclos_ie_648_csl_v1, enclos_ie_648_v1, lineaires_648_v3 |
| V1_GELE_MODIFIE | 7 | faible | écriture dans data_regions v1 (GELÉ depuis le 2026-07-16) : 2 fichier(s), 1.8 Mio, dernier le 2026-09-22 | data_Loire_Atlantique, data_Rambouillet, data_foret_de_parroy, data_forêt_de_dracy, data_forêt_de_mormal, data_forêt_de_vimy, data_ille_et_vilaine |
| CONFIG_SANS_MANIFEST | 5 | faible | config de découpe sans manifest de split versionné (dataset jamais découpé ou génération antérieure non manifestée) | lineaires_blois_ld_648_v1.yaml, lineaires_fontainebleau_ld_648_v1.yaml, lineaires_haye_ld_648_v1.yaml, lineaires_rambouillet_ld_648_v1.yaml, lineaires_saint_germain_ld_648_v1.yaml |
| EVAL_SANS_CRITERE | 5 | faible | metriques_eval.json sans champ `critere` (completer_metriques_eval.py non passé ; le plugin lit ce champ depuis le 2026-10-08) | evaluation |
| EVAL_LEGACY_PRESENTE | 5 | info | evaluation_results.json legacy (notebook, seuil fixe 0,3) encore à la racine du modèle — documentaire, mais source de confusion pour un lecteur | depressions_grandes_seg_ld_v1, enclos_fr_seg_ld_v1, enclos_ie_seg_ld_v1, lineaires_seg_v3_1, ponctuelles_2cl_det_ld_v1 |
| STATUT_REGISTRE_VS_PLUGIN | 3 | moyenne | statut registre « expérimental » ≠ statut model_card plugin « production » | enclos_fr_seg_ld_v1, enclos_ie_seg_ld_v1, lineaires_seg_v3_1 |
| V1_NON_REPRIS | 3 | élevée | livraison v1 sans zone v2 : sorties pipeline run_rf_detr_1 + VT_charbonnière_Dreux.gpkg (vérité terrain ?) — aucune zone v2 | data_dreux, data_forêt_de_mormal, data_ille_et_vilaine |
| RUN_SANS_POIDS_NI_EVAL | 2 | moyenne | dossier de run sans poids, sans package, sans évaluation (lancement raté ou run partiel ; règle : à supprimer immédiatement) | ponctuelles_det_ld_v1_20260904_131416, run_tranchees_segformer_1 |
| DATASET_SANS_CORPUS | 1 | faible | dataset découpé qu'aucun corpus versionné ne consomme | ponctuelles_25_chailluz_ld648_v2 |
| MODEL_CARD_SANS_CORPUS | 1 | moyenne | model_card sans nom de corpus explicite (ni description ni seuils_provenance) — jointure corpus↔modèle déduite du chemin de l'éval | enclos_fr_seg_ld_v1 |
| REGISTRE_PRODUCTION_NON_INSTALLE | 1 | élevée | registre « production » pour un modèle absent du plugin vivant | formes_lineaires_ld_a15_rmin10_rm_rfdetr_seg_1 |
| EVAL_NOM_DIFFERENT | 1 | faible | le modèle est mesuré sous le nom « ponctuelles_2cl_det_ld_v1_ep34 » dans son metriques_eval.json (nom de run != nom installé) | ponctuelles_2cl_det_ld_v1 |
| SEUIL_REGISTRE_EST_F1MAX | 1 | faible | evaluation.seuil du registre = F1-max MESURÉ, jamais le seuil DÉPLOYÉ (choisi sous le F1-max depuis le 2026-09-09) : un lecteur du registre ne connaît pas le seuil en service | modeles.yaml |
| GPKG_VERSIONS_NON_CUMULATIVES | 1 | élevée | la dernière version 78_rambouillet_entites_l93_v3.gpkg ne porte pas les couches ['amenagement_militaire', 'anomalie_topographique', 'blaireautiere', 'butte', 'chemin_creux', 'circular_depression_pts', 'cratere', 'enclos'… | 78_rambouillet |
| README_V2_PERIME | 1 | moyenne | le README décrit `transformed/` et `docs/` alors que la convention vivante (CLAUDE.md, index, outils) est `training/` et `raw/docs/` ; il pointe aussi vers le dépôt `archeologia-pre-process` (ancien nom) | README.md |
| INDEX_V2_PERIME | 1 | moyenne | index généré le 2026-09-28 : antérieur au dépôt MNT 44 (2026-10-13) et à la mise à jour du registre (2026-10-22) | index.html |
| REGISTRE_BAK | 1 | faible | fichier de sauvegarde manuel à la racine de v2 (le registre est régénérable par tableau_modeles --registre et l'historique vit dans git/Drive) | modeles.yaml.bak-2026-10-22 |
| A_TRIER_VIDE | 1 | faible | dossier vide (desktop.ini seul) mais toujours documenté dans le README et affiché par l'index |  |
| DESKTOP_INI | 1 | info | 296 fichiers desktop.ini (bruit Explorer, exclus par les outils mais comptés par le Drive) | data_regions_v2 |
| REGISTRE_ZONES_SEMANTIQUE | 1 | moyenne | le champ `zones` du registre est rempli par tableau_modeles --registre avec les zones MESURÉES (par_zone de l'éval), pas les zones apprises ; `evaluation.seuil` = F1-max, pas le seuil déployé ; `statut` et `entites` sont… | modeles.yaml |
| JOINTURE_MULTI_COPIES | 1 | élevée | la jointure vit dans 6 artefacts non synchronisés : configs/*.yaml (zone:), manifests/split (zone:), manifests/corpus (datasets→zone), modeles.yaml (zones courtes), model_card (corpus en texte libre), zones_corpus.json d… | zone↔dataset↔corpus↔modèle |
| DATASETS_TROIS_EMPLACEMENTS | 1 | élevée | trois emplacements Drive coexistent : model-training/_datasets/ (racine), model-training/<famille>/<sous>/_datasets/ et data_regions_v2/<zone>/training/datasets/ (lineaires v2) | datasets découpés |

### Tableau A10 — couches de GPKG d'entités qu'aucun dataset ne consomme

| zone | GPKG | couche | n | géométrie | revue |
|---|---|---|---|---|---|
| 35_anomalie_lidar_bretagne | anomalie_lidar_bretagne_entites_l93.gpkg | enclos | 211 | MultiLineString |  |
| 35_anomalie_lidar_bretagne | anomalie_lidar_bretagne_entites_l93.gpkg | enceinte | 31 | MultiLineString |  |
| 35_anomalie_lidar_bretagne | anomalie_lidar_bretagne_entites_l93.gpkg | enclos_funeraire | 3 | LineString |  |
| 35_anomalie_lidar_bretagne | anomalie_lidar_bretagne_entites_l93.gpkg | fosse | 124 | MultiLineString |  |
| 35_anomalie_lidar_bretagne | anomalie_lidar_bretagne_entites_l93.gpkg | tumulus | 48 | MultiLineString |  |
| 35_anomalie_lidar_bretagne | anomalie_lidar_bretagne_entites_l93.gpkg | parcellaire | 25 | MultiLineString |  |
| 35_anomalie_lidar_bretagne | anomalie_lidar_bretagne_entites_l93.gpkg | motte | 23 | MultiLineString |  |
| 35_anomalie_lidar_bretagne | anomalie_lidar_bretagne_entites_l93.gpkg | voie | 20 | MultiLineString |  |
| 35_anomalie_lidar_bretagne | anomalie_lidar_bretagne_entites_l93.gpkg | mur | 5 | MultiLineString |  |
| 35_anomalie_lidar_bretagne | anomalie_lidar_bretagne_entites_l93.gpkg | eperon_barre | 4 | MultiLineString |  |
| 35_anomalie_lidar_bretagne | anomalie_lidar_bretagne_entites_l93.gpkg | menhir | 3 | LineString |  |
| 35_anomalie_lidar_bretagne | anomalie_lidar_bretagne_entites_l93.gpkg | batiment | 4 | LineString |  |
| 35_anomalie_lidar_bretagne | anomalie_lidar_bretagne_entites_l93.gpkg | gisement_de_surface | 2 | LineString |  |
| 35_anomalie_lidar_bretagne | anomalie_lidar_bretagne_entites_l93.gpkg | megalithe | 2 | LineString |  |
| 35_anomalie_lidar_bretagne | anomalie_lidar_bretagne_entites_l93.gpkg | charbonniere | 1 | LineString |  |
| 35_anomalie_lidar_bretagne | anomalie_lidar_bretagne_entites_l93.gpkg | dolmen | 1 | LineString |  |
| 35_anomalie_lidar_bretagne | anomalie_lidar_bretagne_entites_l93.gpkg | douve | 1 | LineString |  |
| 35_anomalie_lidar_bretagne | anomalie_lidar_bretagne_entites_l93.gpkg | extraction | 1 | MultiLineString |  |
| 54_foret_de_haye | 54_foret_de_haye_entites_l93_v2.gpkg | chaussee | 64 | Polygon |  |
| 54_foret_de_haye | 54_foret_de_haye_entites_l93_v2.gpkg | circular_depression | 177 | Polygon |  |
| 54_foret_de_haye | 54_foret_de_haye_entites_l93_v2.gpkg | tas | 183 | Point |  |
| 54_foret_de_haye | 54_foret_de_haye_entites_l93_v2.gpkg | tranchee_chasse | 7 | Polygon |  |
| 77_fontainebleau | 77_fontainebleau_entites_l93_v2.gpkg | circular_depression | 1091 | Point |  |
| 77_fontainebleau | 77_fontainebleau_entites_l93_v2.gpkg | mare_pts | 214 | Point |  |
| 77_fontainebleau | 77_fontainebleau_entites_l93_v2.gpkg | cratere | 128 | Point |  |
| 77_fontainebleau | 77_fontainebleau_entites_l93_v2.gpkg | butte_pts | 63 | Point |  |
| 77_fontainebleau | 77_fontainebleau_entites_l93_v2.gpkg | chaos_rocheux | 326 | Polygon |  |
| 77_fontainebleau | 77_fontainebleau_entites_l93_v2.gpkg | mare | 219 | Polygon |  |
| 77_fontainebleau | 77_fontainebleau_entites_l93_v2.gpkg | extraction | 197 | MultiPolygon |  |
| 77_fontainebleau | 77_fontainebleau_entites_l93_v2.gpkg | zone_sableuse | 128 | Polygon |  |
| 77_fontainebleau | 77_fontainebleau_entites_l93_v2.gpkg | zone_perturbee | 97 | Polygon |  |
| 77_fontainebleau | 77_fontainebleau_entites_l93_v2.gpkg | indice_archeo | 46 | Polygon |  |
| 77_fontainebleau | 77_fontainebleau_entites_l93_v2.gpkg | forage | 38 | Polygon |  |
| 77_fontainebleau | 77_fontainebleau_entites_l93_v2.gpkg | butte | 15 | Polygon |  |
| 77_fontainebleau | 77_fontainebleau_entites_l93_v2.gpkg | enclos | 11 | Polygon |  |
| 77_fontainebleau | 77_fontainebleau_entites_l93_v2.gpkg | amenagement_militaire | 8 | Polygon |  |
| 77_fontainebleau | 77_fontainebleau_entites_l93_v2.gpkg | parquet | 5 | Polygon |  |
| 78_rambouillet | 78_rambouillet_entites_l93_v2.gpkg | circular_depression_pts | 1148 | Point |  |
| 78_rambouillet | 78_rambouillet_entites_l93_v2.gpkg | structure | 276 | Point |  |
| 78_rambouillet | 78_rambouillet_entites_l93_v2.gpkg | cratere | 247 | Point |  |
| 78_rambouillet | 78_rambouillet_entites_l93_v2.gpkg | butte | 226 | Point |  |
| 78_rambouillet | 78_rambouillet_entites_l93_v2.gpkg | extraction | 531 | Polygon |  |
| 78_rambouillet | 78_rambouillet_entites_l93_v2.gpkg | anomalie_topographique | 234 | Polygon |  |
| 78_rambouillet | 78_rambouillet_entites_l93_v2.gpkg | enclos | 30 | Polygon |  |
| 78_rambouillet | 78_rambouillet_entites_l93_v2.gpkg | blaireautiere | 6 | Polygon |  |
| 78_saint_germain_marly | 78_saint_germain_marly_entites_l93_v2.gpkg | cratere | 2528 | Point |  |
| 78_saint_germain_marly | 78_saint_germain_marly_entites_l93_v2.gpkg | circular_depression_pts | 102 | Point |  |
| 78_saint_germain_marly | 78_saint_germain_marly_entites_l93_v2.gpkg | butte | 49 | Point |  |
| 78_saint_germain_marly | 78_saint_germain_marly_entites_l93_v2.gpkg | circular_depression | 356 | Polygon |  |
| 78_saint_germain_marly | 78_saint_germain_marly_entites_l93_v2.gpkg | extraction | 103 | Polygon |  |
| 78_saint_germain_marly | 78_saint_germain_marly_entites_l93_v2.gpkg | anomalie_relief | 30 | Polygon |  |
| 78_saint_germain_marly | 78_saint_germain_marly_entites_l93_v2.gpkg | enclos | 9 | Polygon |  |

### Tableau A11 — entités canoniques de la taxonomie : entraînées ou non

| entité | morphologie | entraînée | vecteurs disponibles (GPKG canoniques) | zones | catalogue plugin |
|---|---|---|---|---|---|
| cratere | circulaire | dataset + corpus | 734808 | 55_verdun, 77_fontainebleau, 78_rambouillet, 78_saint_germain_marly | oui |
| tranchees_et_boyaux | lineaire | dataset + corpus | 17636 | 55_verdun, 77_fontainebleau | oui |
| abri | circulaire | **non** | 0 | — |  |
| chemin_creux | lineaire | dataset + corpus | 1939 | 41_blois, 77_fontainebleau, 78_rambouillet | oui |
| parcellaire | lineaire | dataset + corpus | 28569 | 35_anomalie_lidar_bretagne, 41_blois, 54_foret_de_haye, 77_fontainebleau, 78_rambouillet, 78_saint_germain_marly | oui |
| talus_fosse | lineaire | dataset + corpus | 2257 | 41_blois, 54_foret_de_haye, 78_rambouillet | oui |
| talus | lineaire | dataset | 1617 | 77_fontainebleau, 78_rambouillet, 78_saint_germain_marly |  |
| fosse | lineaire | dataset | 2058 | 35_anomalie_lidar_bretagne, 77_fontainebleau, 78_rambouillet, 78_saint_germain_marly |  |
| charbonniere | circulaire | dataset + corpus | 11232 | 25_besancon_chailluz, 25_haut_doubs, 70_vosges_saonoises, 35_anomalie_lidar_bretagne, 41_blois, 57_fenetrange, 78_rambouillet, 30_ales_garrigues_ne, 30_la_capelle_et_masmolene | oui |
| four | circulaire | dataset + corpus | 1968 | 25_haut_doubs, 70_vosges_saonoises, 57_fenetrange, 30_ales_garrigues_ne, 30_la_capelle_et_masmolene | oui |
| circular_depression | circulaire | dataset + corpus | 8489 | 25_haut_doubs, 70_vosges_saonoises, 54_foret_de_haye, 57_fenetrange, 77_fontainebleau, 78_rambouillet, 78_saint_germain_marly, 30_ales_garrigues_ne, 30_la_capelle_et_masmolene |  |
| regroupement_crateres | zone | **non** | 0 | — | oui |
| tas | circulaire | **non** | 183 | 54_foret_de_haye |  |
| tranchee_chasse | lineaire | **non** | 7 | 54_foret_de_haye |  |
| rempart | lineaire | **non** | 35 | 54_foret_de_haye |  |
| chaussee | lineaire | **non** | 64 | 54_foret_de_haye |  |
| structure | zone | **non** | 276 | 78_rambouillet |  |
| butte | circulaire | **non** | 353 | 77_fontainebleau, 78_rambouillet, 78_saint_germain_marly |  |
| voie | lineaire | dataset | 465 | 35_anomalie_lidar_bretagne, 78_rambouillet, 78_saint_germain_marly |  |
| amenagement_militaire | zone | **non** | 50 | 77_fontainebleau, 78_rambouillet, 78_saint_germain_marly |  |
| anomalie_topographique | zone | **non** | 234 | 78_rambouillet |  |
| extraction | zone | **non** | 832 | 35_anomalie_lidar_bretagne, 77_fontainebleau, 78_rambouillet, 78_saint_germain_marly |  |
| enclos | lineaire | dataset + corpus | 261 | 35_anomalie_lidar_bretagne, 77_fontainebleau, 78_rambouillet, 78_saint_germain_marly | oui |
| anomalie_relief | zone | **non** | 30 | 78_saint_germain_marly |  |
| batiment | zone | **non** | 4 | 35_anomalie_lidar_bretagne |  |
| tumulus | circulaire | **non** | 48 | 35_anomalie_lidar_bretagne |  |
| enceinte | lineaire | **non** | 31 | 35_anomalie_lidar_bretagne |  |
| motte | circulaire | **non** | 23 | 35_anomalie_lidar_bretagne |  |
| dolmen | circulaire | **non** | 1 | 35_anomalie_lidar_bretagne |  |
| eperon_barre | zone | **non** | 4 | 35_anomalie_lidar_bretagne |  |
| gisement_de_surface | zone | **non** | 2 | 35_anomalie_lidar_bretagne |  |
| menhir | circulaire | **non** | 3 | 35_anomalie_lidar_bretagne |  |
| mur | lineaire | **non** | 5 | 35_anomalie_lidar_bretagne |  |
| megalithe | circulaire | **non** | 2 | 35_anomalie_lidar_bretagne |  |

### Tableau A12 — racines de D: (1,9 Tio, libre 172.06 Gio)

| racine | Gio | éléments | Gio sans jumeau Drive/dépôt/plugin |
|---|---|---|---|
| pipeline_results | 1280.93 | 120375 | 1214.77 |
| data_regions | 116.06 | 10 | 10.29 |
| veille_irlande | 38.90 | 101066 | 38.01 |
| brouillons | 34.93 | 21 | 34.69 |
| training-models | 21.93 | 76 | — |
| ArcheologIA_similar_projects | 17.03 | 100 | 17.03 |
| _chailluz_extract | 14.72 | 21 | 14.72 |
| tests_fonctionnement_plugin | 1.48 | 327 | 1.45 |
| bench | 1.05 | 2531 | 0.27 |
| _staging_add_v2 | 0.29 | 35 | 0.00 |
| conf | 0.23 | 2 | 0.23 |

### Tableau A13 — `D:\training-models` : datasets et corpus locaux vs copie Drive

| nom | type | copie Drive (nom+taille) | fichiers local | fichiers Drive | Mio | sha1 échantillon |
|---|---|---|---|---|---|---|
| 35_anomalie_lidar_bretagne_raw | dataset | absente | 6 | — | 1 | — |
| 35_anomalie_lidar_bretagne_vecteurs | dataset | absente | 1 | — | 1 | — |
| crateres_55_verdun_ld252_v1 | dataset | identique | 7293 | 7293 | 921 | 9/9 IDENTIQUE |
| depressions_25_besancon_chailluz_ld648_v1 | dataset | identique | 275 | 275 | 64 | 9/9 IDENTIQUE |
| depressions_41_blois_ld648_v1 | dataset | identique | 428 | 428 | 118 | 9/9 IDENTIQUE |
| depressions_57_fenetrange_ld648_v1 | dataset | identique | 995 | 995 | 279 | 9/9 IDENTIQUE |
| depressions_70_vosges_saonoises_ld648_v1 | dataset | identique | 156 | 156 | 45 | 9/9 IDENTIQUE |
| enclos_fr_bretagne_crim648_v1 | dataset | identique | 180 | 180 | 134 | 9/9 IDENTIQUE |
| enclos_fr_bretagne_csl648_v1 | dataset | identique | 180 | 180 | 134 | 9/9 IDENTIQUE |
| enclos_fr_bretagne_ld648_v1 | dataset | identique | 181 | 181 | 55 | 9/9 IDENTIQUE |
| enclos_fr_fontainebleau_crim648_v1 | dataset | identique | 23 | 23 | 16 | 9/9 IDENTIQUE |
| enclos_fr_fontainebleau_csl648_v1 | dataset | identique | 23 | 23 | 16 | 9/9 IDENTIQUE |
| enclos_fr_fontainebleau_ld648_v1 | dataset | identique | 24 | 24 | 6 | 9/9 IDENTIQUE |
| enclos_fr_rambouillet_crim648_v1 | dataset | identique | 48 | 48 | 37 | 9/9 IDENTIQUE |
| enclos_fr_rambouillet_csl648_v1 | dataset | identique | 48 | 48 | 37 | 9/9 IDENTIQUE |
| enclos_fr_rambouillet_ld648_v1 | dataset | identique | 49 | 49 | 15 | 9/9 IDENTIQUE |
| enclos_fr_saint_germain_crim648_v1 | dataset | identique | 13 | 13 | 7 | 9/9 IDENTIQUE |
| enclos_fr_saint_germain_csl648_v1 | dataset | identique | 13 | 13 | 7 | 9/9 IDENTIQUE |
| enclos_fr_saint_germain_ld648_v1 | dataset | identique | 14 | 14 | 3 | 9/9 IDENTIQUE |
| enclos_ie_boyne_valley_crim648_v1 | dataset | identique | 15 | 15 | 7 | 9/9 IDENTIQUE |
| enclos_ie_boyne_valley_csl648_v1 | dataset | identique | 15 | 15 | 8 | 9/9 IDENTIQUE |
| enclos_ie_boyne_valley_ld648_v1 | dataset | identique | 16 | 16 | 3 | 9/9 IDENTIQUE |
| enclos_ie_cork_03_crim648_v1 | dataset | identique | 36 | 36 | 20 | 9/9 IDENTIQUE |
| enclos_ie_cork_03_csl648_v1 | dataset | identique | 36 | 36 | 21 | 9/9 IDENTIQUE |
| enclos_ie_cork_03_ld648_v1 | dataset | identique | 37 | 37 | 7 | 9/9 IDENTIQUE |
| enclos_ie_galway_01_crim648_v1 | dataset | identique | 139 | 139 | 91 | 9/9 IDENTIQUE |
| enclos_ie_galway_01_csl648_v1 | dataset | identique | 139 | 139 | 93 | 9/9 IDENTIQUE |
| enclos_ie_galway_01_ld648_v1 | dataset | identique | 140 | 140 | 35 | 9/9 IDENTIQUE |
| enclos_ie_galway_02_crim648_v1 | dataset | identique | 122 | 122 | 81 | 9/9 IDENTIQUE |
| enclos_ie_galway_02_csl648_v1 | dataset | identique | 122 | 122 | 83 | 9/9 IDENTIQUE |
| enclos_ie_galway_02_ld648_v1 | dataset | identique | 123 | 123 | 31 | 9/9 IDENTIQUE |
| enclos_ie_galway_b_01_crim648_v1 | dataset | identique | 37 | 37 | 21 | 9/9 IDENTIQUE |
| enclos_ie_galway_b_01_csl648_v1 | dataset | identique | 37 | 37 | 22 | 9/9 IDENTIQUE |
| enclos_ie_galway_b_01_ld648_v1 | dataset | identique | 38 | 38 | 8 | 9/9 IDENTIQUE |
| enclos_ie_galway_b_02_crim648_v1 | dataset | identique | 44 | 44 | 25 | 9/9 IDENTIQUE |
| enclos_ie_galway_b_02_csl648_v1 | dataset | identique | 44 | 44 | 26 | 9/9 IDENTIQUE |
| enclos_ie_galway_b_02_ld648_v1 | dataset | identique | 45 | 45 | 10 | 9/9 IDENTIQUE |
| enclos_ie_kerry_crim648_v1 | dataset | identique | 52 | 52 | 29 | 9/9 IDENTIQUE |
| enclos_ie_kerry_csl648_v1 | dataset | identique | 52 | 52 | 30 | 9/9 IDENTIQUE |
| enclos_ie_kerry_ld648_v1 | dataset | identique | 53 | 53 | 11 | 9/9 IDENTIQUE |
| enclos_ie_roscommon_crim648_v1 | dataset | identique | 134 | 134 | 80 | 9/9 IDENTIQUE |
| enclos_ie_roscommon_csl648_v1 | dataset | identique | 134 | 134 | 83 | 9/9 IDENTIQUE |
| enclos_ie_roscommon_ld648_v1 | dataset | identique | 135 | 135 | 30 | 9/9 IDENTIQUE |
| enclos_ie_sligo_crim648_v1 | dataset | identique | 234 | 234 | 166 | 9/9 IDENTIQUE |
| enclos_ie_sligo_csl648_v1 | dataset | identique | 234 | 234 | 168 | 9/9 IDENTIQUE |
| enclos_ie_sligo_ld648_v1 | dataset | identique | 235 | 235 | 66 | 9/9 IDENTIQUE |
| fours_charb_25_chailluz_ld648_v1 | dataset | identique | 387 | 387 | 92 | 9/9 IDENTIQUE |
| fours_charb_25_haut_doubs_ld648_v1 | dataset | identique | 929 | 929 | 286 | 9/9 IDENTIQUE |
| fours_charb_30_ales_garrigues_ne_ld648_v1 | dataset | identique | 2501 | 2501 | 764 | 9/9 IDENTIQUE |
| fours_charb_30_la_capelle_ld648_v1 | dataset | identique | 248 | 248 | 78 | 9/9 IDENTIQUE |
| fours_charb_41_blois_ld648_v1 | dataset | identique | 311 | 311 | 87 | 9/9 IDENTIQUE |
| fours_charb_57_fenetrange_ld648_v1 | dataset | identique | 1068 | 1068 | 305 | 9/9 IDENTIQUE |
| fours_charb_70_vosges_saonoises_ld648_v1 | dataset | identique | 336 | 336 | 104 | 9/9 IDENTIQUE |
| fours_charb_78_rambouillet_ld648_v1 | dataset | identique | 1459 | 1459 | 440 | 9/9 IDENTIQUE |
| lineaires_blois_ld_648_v2 | dataset | identique | 1787 | 1787 | 494 | 9/9 IDENTIQUE |
| lineaires_fontainebleau_ld_648_v2 | dataset | identique | 2530 | 2530 | 781 | 9/9 IDENTIQUE |
| lineaires_haye_ld_648_v2 | dataset | identique | 1173 | 1173 | 359 | 9/9 IDENTIQUE |
| lineaires_rambouillet_ld_648_v2 | dataset | identique | 1717 | 1717 | 518 | 9/9 IDENTIQUE |
| lineaires_saint_germain_ld_648_v2 | dataset | identique | 596 | 596 | 181 | 9/9 IDENTIQUE |
| ponctuelles_25_chailluz_ld648_v2 | dataset | identique | 389 | 389 | 92 | 9/9 IDENTIQUE |
| ponctuelles_25_chailluz_ld648_v3 | dataset | identique | 69 | 69 | 15 | 9/9 IDENTIQUE |
| ponctuelles_25_haut_doubs_ld648_v2 | dataset | identique | 841 | 841 | 216 | 9/9 IDENTIQUE |
| ponctuelles_25_haut_doubs_ld648_v3 | dataset | identique | 768 | 768 | 195 | 9/9 IDENTIQUE |
| ponctuelles_30_ales_garrigues_ne_ld648_v2 | dataset | identique | 2318 | 2318 | 586 | 9/9 IDENTIQUE |
| ponctuelles_30_ales_garrigues_ne_ld648_v3 | dataset | identique | 1963 | 1963 | 489 | 9/9 IDENTIQUE |
| ponctuelles_30_la_capelle_ld648_v2 | dataset | identique | 240 | 240 | 62 | 9/9 IDENTIQUE |
| ponctuelles_30_la_capelle_ld648_v3 | dataset | identique | 196 | 196 | 50 | 9/9 IDENTIQUE |
| ponctuelles_41_blois_ld648_v3 | dataset | identique | 311 | 311 | 86 | 9/9 IDENTIQUE |
| ponctuelles_57_fenetrange_ld648_v2 | dataset | identique | 1068 | 1068 | 305 | 9/9 IDENTIQUE |
| ponctuelles_57_fenetrange_ld648_v3 | dataset | identique | 177 | 177 | 49 | 9/9 IDENTIQUE |
| ponctuelles_70_vosges_saonoises_ld648_v2 | dataset | identique | 336 | 336 | 104 | 9/9 IDENTIQUE |
| ponctuelles_70_vosges_saonoises_ld648_v3 | dataset | identique | 289 | 289 | 77 | 9/9 IDENTIQUE |
| ponctuelles_78_rambouillet_ld648_v2 | dataset | identique | 1459 | 1459 | 440 | 9/9 IDENTIQUE |
| ponctuelles_78_rambouillet_ld648_v3 | dataset | identique | 1366 | 1366 | 403 | 9/9 IDENTIQUE |
| tranchees_55_verdun_ld648_v1 | dataset | identique | 956 | 956 | 353 | 9/9 IDENTIQUE |
| veille_irlande | dataset | absente | 2 | — | 58 | — |
| crateres_252_v1 | corpus | identique | 7292 | 7292 | 920 | 9/9 IDENTIQUE |
| depressions_grandes_648_v1 | corpus | identique | 1838 | 1838 | 505 | 9/9 IDENTIQUE |
| enclos_fr_648_crim_v1 | corpus | identique | 252 | 252 | 194 | 9/9 IDENTIQUE |
| enclos_fr_648_csl_v1 | corpus | identique | 252 | 252 | 195 | 9/9 IDENTIQUE |
| enclos_fr_648_v1 | corpus | identique | 252 | 252 | 78 | 9/9 IDENTIQUE |
| enclos_frie_graduel_648_v1 | corpus | identique | 307 | 307 | 93 | 9/9 IDENTIQUE |
| enclos_ie_648_crim_v1 | corpus | identique | 781 | 781 | 521 | 9/9 IDENTIQUE |
| enclos_ie_648_csl_v1 | corpus | identique | 781 | 781 | 533 | 9/9 IDENTIQUE |
| enclos_ie_648_v1 | corpus | identique | 781 | 781 | 201 | 9/9 IDENTIQUE |
| fours_charbonnieres_648_v1 | corpus | identique | 7203 | 7203 | 2155 | 9/9 IDENTIQUE |
| lineaires_648_v3 | corpus | identique | 7782 | 7782 | 2332 | 9/9 IDENTIQUE |
| ponctuelles_2cl_648_v3 | corpus | identique | 5103 | 5103 | 1362 | 9/9 IDENTIQUE |
| ponctuelles_648_v2 | corpus | identique | 6542 | 6542 | 1798 | 9/9 IDENTIQUE |
| tranchees_648_v1 | corpus | identique | 955 | 955 | 353 | 9/9 IDENTIQUE |

### Tableau A14 — `D:\brouillons` : 21 chantiers

| chantier | Gio | fichiers | dates | nature | CHANTIER.md | cloture-ignore | avec jumeau | sans jumeau | sans jumeau : où | verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| optim_pipeline | 30.41 | 3721 | 2026-02-16 → 2026-10-23 | diagnostic plugin | non | non | 29 f / 0.05 Gio | 3692 f / 30.36 Gio | reference 28394 Mio, donnees 2296 Mio, resultats 396 Mio | À DÉPOSER |
| recette_0.18.0 | 2.87 | 935 | 2026-10-26 → 2026-10-27 | recette plugin | oui | non | 9 f / 0.02 Gio | 926 f / 2.85 Gio | sorties 2911 Mio, entrees 6 Mio, (racine) 1 Mio | À DÉPOSER |
| recette_0.17.0 | 0.46 | 457 | 2026-10-21 → 2026-10-23 | recette plugin | non | non | 0 f / 0.00 Gio | 457 f / 0.46 Gio | sorties 460 Mio, entrees_ld2 6 Mio, captures 3 Mio | À DÉPOSER |
| verif_reglages | 0.22 | 710 | 2026-09-03 → 2026-10-23 | diagnostic plugin | non | non | 257 f / 0.00 Gio | 453 f / 0.22 Gio | controle_visuel 116 Mio, entrees 69 Mio, v0141 28 Mio | À DÉPOSER |
| eval_lineaires_2026-10-22 | 0.21 | 36 | 2026-10-22 → 2026-10-22 | chantier modèle (éval) | non | non | 0 f / 0.00 Gio | 36 f / 0.21 Gio | cache 209 Mio, figures 2 Mio, tables 1 Mio | À DÉPOSER |
| conference_2026-09-29_pack_claude_design | 0.15 | 450 | 2026-09-30 → 2026-09-30 | conférence | non | non | 0 f / 0.00 Gio | 450 f / 0.15 Gio | (racine) 82 Mio, assets 60 Mio, rendu_actuel 14 Mio | À DÉPOSER |
| conference_2026-09-29 | 0.12 | 360 | 2026-09-29 → 2026-09-30 | conférence | non | non | 0 f / 0.00 Gio | 360 f / 0.12 Gio | figures 79 Mio, (racine) 23 Mio, qa 15 Mio | À DÉPOSER |
| fiabilite_lineaires_2026-10-22 | 0.10 | 19 | 2026-10-22 → 2026-10-22 | chantier modèle (éval) | non | non | 16 f / 0.09 Gio | 3 f / 0.01 Gio | tranchees_seg_ld_v1 7 Mio, lineaires_seg_v3_1 0 Mio | À DÉPOSER |
| vignettes_candidates | 0.09 | 570 | 2026-09-10 → 2026-09-15 | chantier fiches plugin | non | non | 1 f / 0.01 Gio | 569 f / 0.08 Gio | regroupement_crateres 48 Mio, enclos 13 Mio, cratere 5 Mio | À DÉPOSER |
| indices_prism_city_crim | 0.07 | 28 | 2026-09-17 → 2026-09-17 | indices (test) | non | non | 2 f / 0.00 Gio | 26 f / 0.07 Gio | (racine) 71 Mio, visuels 1 Mio, vignettes 0 Mio | À DÉPOSER |
| recette_0.14.0 | 0.07 | 419 | 2026-10-10 → 2026-10-23 | recette plugin | non | non | 27 f / 0.04 Gio | 392 f / 0.03 Gio | captures 18 Mio, profils_qgis3 4 Mio, profils_qgis4 4 Mio | À DÉPOSER |
| crateres_tranchees_v2 | 0.06 | 121 | 2026-09-09 → 2026-09-15 | chantier modèle | oui | non | 43 f / 0.02 Gio | 78 f / 0.04 Gio | eval_crateres 18 Mio, notebook 14 Mio, eval_tranchees_total 5 Mio | À DÉPOSER |
| recentrage_enclos_ab | 0.03 | 262 | 2026-09-03 → 2026-09-17 | chantier modèle | non | non | 0 f / 0.00 Gio | 262 f / 0.03 Gio | factoriel 27 Mio, fenetrange 2 Mio, cas_0968_6846 2 Mio | À DÉPOSER |
| inference_3_cas | 0.03 | 26 | 2026-09-17 → 2026-09-17 | diagnostic plugin | non | non | 1 f / 0.00 Gio | 25 f / 0.03 Gio | parts 14 Mio, (racine) 11 Mio, __pycache__ 0 Mio | À DÉPOSER |
| equivalence_ovh | 0.01 | 87 | 2026-10-09 → 2026-10-10 | diagnostic OVH | non | non | 0 f / 0.00 Gio | 87 f / 0.01 Gio | niveauA 12 Mio, (racine) 3 Mio, pixels 0 Mio | À DÉPOSER |
| qualite_jpg_flux | 0.01 | 40 | 2026-09-28 → 2026-09-28 | diagnostic plugin | oui | non | 0 f / 0.00 Gio | 40 f / 0.01 Gio | (racine) 11 Mio | À DÉPOSER |
| vignettes_indices | 0.01 | 75 | 2026-09-16 → 2026-09-16 | chantier fiches plugin | non | non | 0 f / 0.00 Gio | 75 f / 0.01 Gio | (racine) 10 Mio | À DÉPOSER |
| enquete_coupures_sahi | 0.00 | 20 | 2026-09-17 → 2026-09-17 | diagnostic plugin | non | non | 1 f / 0.00 Gio | 19 f / 0.00 Gio | ab 1 Mio, (racine) 0 Mio | À DÉPOSER |
| fiches_classes_2026-09-10 | 0.00 | 41 | 2026-09-10 → 2026-09-10 | chantier fiches plugin | non | non | 22 f / 0.00 Gio | 19 f / 0.00 Gio | (racine) 0 Mio, model_cards 0 Mio | À DÉPOSER (résidu < 1 Mio) |
| reco_indices | 0.00 | 14 | 2026-09-17 → 2026-09-17 | indices (test) | non | non | 0 f / 0.00 Gio | 14 f / 0.00 Gio | (racine) 0 Mio | À DÉPOSER (résidu < 1 Mio) |
| sauvegarde_couture_2026-09-17 | 0.00 | 4 | 2026-09-17 → 2026-09-17 | sauvegarde | non | non | 0 f / 0.00 Gio | 4 f / 0.00 Gio | (racine) 0 Mio | À DÉPOSER (résidu < 1 Mio) |

### Tableau A15 — `D:\data_regions` (copie locale historique) et `D:\veille_irlande`

| dossier | Gio | fichiers | dates | jumeau v1 (Gio, livraison) | jumeau v2 (Gio, zone) | sans jumeau Drive | nature |
|---|---|---|---|---|---|---|---|
| Loire Atlantique | 56.07 | 1327 | 2025-02-05 → 2026-09-09 | 43.79 (Pays de la Loire/data_Loire_Atlantique) | 52.20 (pays_de_la_loire/44_loire_atlantique) | 0.00 (0 f) | copie locale de v1/v2 |
| Verdun | 23.14 | 105260 | 2025-03-12 → 2026-04-14 | 3.82 (Grand-Est/data_Verdun, Occitanie/data_Ales_Gard_GuarrigueNE) | 9.27 (grand_est/55_verdun) | 10.06 (105123 f) | contenu partiellement unique |
| 54_la_foret_de_haye | 15.26 | 73 | 2025-03-12 → 2026-08-04 | 15.26 (Grand-Est/data_foret_de_Hayes) | 3.22 (grand_est/54_foret_de_haye) | 0.00 (1 f) | copie locale de v1/v2 |
| 25_Besançon_et_la_foret_de_Chailluz | 14.72 | 1 | 2026-02-09 → 2026-02-09 | 14.72 (Bourgogne-Franche-Comté/data_foret_de_chailluz) | 0.00 () | 0.00 (0 f) | copie locale de v1/v2 |
| data_aude | 4.92 | 54 | 2026-04-14 → 2026-04-14 | 0.00 (Centre-Val de Loire/data_blois) | 4.92 (centre_val_de_loire/41_blois) | 0.00 (0 f) | copie locale de v1/v2 |
| vimy_foret_domaniale | 1.45 | 121 | 2024-12-19 → 2025-06-13 | 0.00 () | 1.45 (hauts_de_france/62_vimy) | 0.00 (0 f) | copie locale de v1/v2 |
| Rambouillet_Archeo | 0.25 | 43 | 2023-08-21 → 2026-02-28 | 0.25 (Île-de-France/data_Rambouillet) | 0.25 (ile_de_france/78_rambouillet) | 0.00 (0 f) | copie locale de v1/v2 |
| Bretagne | 0.23 | 8 | 2026-06-16 → 2026-07-14 | 0.00 (Bretagne/data_bretagne_1) | 0.00 (bretagne/35_anomalie_lidar_bretagne) | 0.23 (2 f) | contenu partiellement unique |
| 78_Foret_domaniale_Saint-Germain | 0.01 | 27 | 2026-03-06 → 2026-03-06 | 0.01 (Île-de-France/data_Saint-Germain_Marly) | 0.01 (ile_de_france/78_saint_germain_marly) | 0.00 (0 f) | copie locale de v1/v2 |
| dropcloud_10_08_2026__11_37_45__6a799be93f070 | 0.00 | 5 | 2026-08-04 → 2026-08-04 | 0.00 () | 0.00 () | 0.00 (5 f) | contenu partiellement unique |

`D:\veille_irlande` — 38.90 Gio, 101066 fichiers :

| dossier | Gio | fichiers | jumeau Drive (Gio) | sans jumeau (Gio) | sous-dossiers (Gio) |
|---|---|---|---|---|---|
| corpus_enclos_fr | 8.25 | 1146 | 0.00 | 8.25 | dem 3.28, output_test_2 2.30, output_test 1.68, ld 0.53 |
| _corbeille | 5.79 | 535 | 0.00 | 5.78 | output_2_intermediaires_et_doublons_mnt 1.62, dalles_sligo_1m_secteur_solde 1.50, output_1_run_3dalles_mauvais_rayons 0.56, zips_galway_02_1m 0.49 |
| venv_adaf | 5.68 | 60161 | 0.00 | 5.68 | Lib 5.65, share 0.03, Scripts 0.01, etc 0.00 |
| adaf_test | 5.35 | 28 | 0.00 | 5.35 | (fichier) 5.34, resultats 0.00 |
| venv_sam | 5.03 | 35902 | 0.00 | 5.03 | Lib 5.03, Scripts 0.00, share 0.00, (fichier) 0.00 |
| dalles | 4.13 | 383 | 0.00 | 4.13 | mnt_galway_b_01_mosaique 0.53, mnt_galway_02_mosaique 0.51, mnt_galway_01_mosaique 0.45, mnt_sligo_mosaique 0.39 |
| indices | 1.91 | 37 | 0.00 | 1.91 | slrm 0.68, ld 0.66, cvat 0.57 |
| adaf_repo | 1.62 | 77 | 0.00 | 1.62 | adaf 1.61, (fichier) 0.01, .git 0.00, installation 0.00 |
| lineaires_eval | 0.70 | 2391 | 0.70 | 0.00 | valid 0.46, test 0.24, (fichier) 0.00 |
| modeles | 0.27 | 9 | 0.13 | 0.13 | enclos_fr_seg_v1 0.13, enclos_ie_seg_v1 0.13 |
| sam_ft | 0.11 | 354 | 0.00 | 0.11 | archive 0.08, (fichier) 0.02, dataset_france 0.01, dataset_bretagne 0.00 |
| (racine) | 0.06 | 9 | 0.05 | 0.00 | (fichier) 0.06 |
| annotations | 0.00 | 9 | 0.00 | 0.00 | (fichier) 0.00 |
| prospection | 0.00 | 1 | 0.00 | 0.00 | (fichier) 0.00 |
| aitlas_inspect | 0.00 | 15 | 0.00 | 0.00 | aitlas 0.00, aitlas-0.0.1.dist-info 0.00 |
| runs_plugin | 0.00 | 4 | 0.00 | 0.00 | sligo 0.00 |

