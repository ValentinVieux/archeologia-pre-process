# Veille des gisements de données d'entraînement — 2026-10-29

*Périmètre* : Gisements de vérité terrain archéologique exploitables pour entraîner des modèles de détection sur indices LiDAR : inventaires nationaux/régionaux géoréférencés et typés couverts par un LiDAR ouvert ≤ 1 m, et jeux d'entraînement ML publiés — France, Royaume-Uni, Irlande, Benelux, pays nordiques et baltes, Europe centrale et méridionale, Amériques, Japon, Océanie, Asie du Sud-Est.

*Méthode* : Recherche web menée par cinq agents régionaux le 2026-10-29 : chaque inventaire, service LiDAR et licence a été ouvert (WebFetch, requêtes WFS/REST/OAI-PMH de comptage, GetCapabilities, petits échantillons) ; ce qui n'a pu être lu est marqué dans verifie.note et en « supposé » ; les images sont des rendus de services ouverts ou des figures sous licence libre.

Données structurées : [`sources.json`](sources.json) (même contenu, à valider avant affichage sur le site des données).

**70 sources** — priorité 1 : 18, priorité 2 : 24, priorité 3 : 28 ; 30 pays.

## Synthèse

- 70 sources vérifiées dans 30 pays (18 en France), dont 18 de priorité 1 : le précédent irlandais (inventaire national ouvert et typé + LiDAR ouvert + licence claire) est reproductible ailleurs, surtout en Europe du Nord-Ouest.
- Meilleure trouvaille : la cartographie AIM/NMP d'Historic England (OGL, API ArcGIS) fournit 498 295 polygones déjà interprétés sur photos et LiDAR, dont 289 307 en relief, avec des milliers d'objets pour nos cibles prioritaires (tumulus 6 311, parcellaires fossiles 17 447 + lynchets 6 365, chemins creux 5 112, cratères de bombes 3 126, ridge and furrow ≈ 132 000) — l'étape de recalage disparaît.
- Les gisements de tumulus en polygones sous CC0 existent : Danemark (24 550 rundhøje protégés, DHM 0,4 m) et Schleswig-Holstein (2 609 Grabhügel tracés sur l'objet, DGM1 CC BY 4.0) ; la Norvège (NLOD, ≈ 25 000 tertres et ≈ 26 000 cairns en polygones, DTM 1 m CC BY 4.0) complète.
- La France a le meilleur LiDAR ouvert du panorama (LiDAR HD 0,5 m, ≥ 10 pts/m², Licence Ouverte, estompage servi) mais aucun inventaire typé ouvert équivalent : le meilleur gisement ouvert est la couche des servitudes AC1 du Géoportail de l'Urbanisme (polygones, ≈ 100 à 500 objets par classe) ; Mérimée et Wikidata sont mal géolocalisés et la carte archéologique (Patriarche) ne s'ouvre que par convention (code du patrimoine, art. R522-4 à R522-6).
- Presque aucun portail ne publie les indices dont nos modèles ont besoin : ombrages partout, SVF seulement en Flandre (25 cm), relief local gris en Norvège, relief combiné en Bavière, CS立体図 au Japon — LD, SVF et VAT restent à calculer chez nous depuis le MNT, ce que notre chaîne fait déjà.
- Le frein principal n'est plus le LiDAR (ouvert presque partout en Europe, 0,4 à 1 m) mais la licence des inventaires : non commercial en Tchéquie et en Saxe, pas de modification en Bavière, usage interne au Brandebourg, propriétaire pour Archaeoscape (Angkor), ODbL pour OpenStreetMap (attribution à porter dans la documentation du modèle).
- Un nouveau type de gisement apparaît : des détections IA nationales publiées en CC0 (Suède : 305 405 charbonnières, 198 979 fosses de chasse) — des pseudo-labels massifs qui se prêtent à notre revue humaine, sans jamais remplacer une vérité terrain.
- Piège opérationnel découvert en vérifiant le LiDAR HD : la couche WFS IGNF_MNT-LIDAR-HD:dalle n'existe plus sur data.geopf.fr (GetCapabilities du 2026-10-29) ; seule IGNF_LIDAR-HD_METADONNEE:metadata répond — tools/telecharger_dalles_ign.py, qui l'interroge, est à migrer.

## Recommandations classées

### 1. Angleterre : polygones AIM d'Historic England sur le LiDAR EA 1 m

- **Sources** : `gb_he_aim_mapping`, `gb_ea_lidar_programme`, `gb_he_nhle_scheduled_monuments`
- **Classes** : `tumulus`, `parcellaire`, `chemin_creux`, `extraction`, `cratere`, `tranchees_et_boyaux`, `motte`, `fortification`, `nouvelle:ridge_and_furrow`
- **Pourquoi** : Seul gisement trouvé où la vérité est déjà tracée sur le relief (polygones « earthwork »), sous OGL, interrogeable par API, avec des milliers d'objets pour presque toutes nos cibles prioritaires, sur un LiDAR national 1 m ouvert. Superposition vérifiée au mètre près à Normanton Down.
- **Première étape** : Extraire par le FeatureServer HE_AIM_data les polygones EVIDENCE_1 = EARTHWORK d'un projet pilote (Salisbury Plain / Stonehenge), les regrouper par monument, télécharger les dalles EA DTM 1 m correspondantes, générer le LD, passer verif_alignement_ld puis une carte de contrôle avant toute découpe.

### 2. Tumulus en polygones CC0 : Danemark et Schleswig-Holstein

- **Sources** : `dk_fund_og_fortidsminder_dhm`, `de_sh_alsh_denkmalliste_archeo`
- **Classes** : `tumulus`, `dolmen`, `megalithe`, `motte`, `fortification`, `chemin_creux`, `parcellaire`
- **Pourquoi** : Plus gros gisement ouvert de tumulus (≈ 27 000 emprises polygonales de 10-20 m, CC0) sur un LiDAR 0,4-1 m ; les contours tombent sur les tertres (vérifié à Schönberg) : revue humaine seule, sans SAM.
- **Première étape** : Créer un jeton gratuit Dataforsyningen, extraire les fredede rundhøje d'un secteur forestier du Jutland avec le DHM/Terræn 0,4 m ; en parallèle, export JSON de la Denkmalliste SH et dalles DGM1 récentes (≥ 2021) autour de Schönberg ; revue sur LD.

### 3. France : servitudes AC1 sur LiDAR HD, puis convention Patriarche

- **Sources** : `fr_gpu_sup_ac1_monuments`, `fr_ign_lidar_hd`, `fr_patriarche_carte_archeologique`, `fr_arkeogis_bases`
- **Classes** : `tumulus`, `dolmen`, `menhir`, `enceinte`, `eperon_barre`, `motte`, `fortification`
- **Pourquoi** : Données dans le domaine cible (relief et LiDAR HD 0,5 m identiques à la production du plugin) : même modestes (≈ 100 tumulus, 503 dolmens, 75 oppida, 134 mottes, 158 enceintes), elles fournissent l'éval française gelée des nouvelles classes et le fine-tuning ; Patriarche est le seul équivalent français du SMR irlandais.
- **Première étape** : Extraire wfs_sup:generateur_sup_s (suptype = 'ac1') du Géoportail de l'Urbanisme, filtrer par nom, réduire chaque polygone parcellaire à l'objet sur l'estompage LiDAR HD ; en parallèle, préparer une demande au SRA au titre de l'art. R522-5 (recherche scientifique) et contacter les auteurs des bases ArkeoGIS « Tumulus de la forêt de Haguenau – LiDAR ONF 2024 » et « Enceintes de l'âge du Fer ».

### 4. Fortifications : Pays de Galles, Écosse et Atlas des hillforts

- **Sources** : `gb_cadw_scheduled_monuments`, `gb_rcahmw_nmrw`, `gb_hes_canmore`, `gb_sct_remote_sensing_lidar`, `gb_ie_atlas_hillforts`, `si_rkd_evrd_lidar`
- **Classes** : `fortification`, `eperon_barre`, `motte`, `rempart`, `enceinte`, `nouvelle:cairn`, `nouvelle:hut_circle`
- **Pourquoi** : Les fortifications (classe candidate prioritaire) n'existent en nombre que dans les îles Britanniques : 287 hillforts + 228 mottes en polygones Cadw, 390 hillforts NMRW, 1 917 forts Canmore, 4 147 sites dans l'Atlas (CC BY-SA), sur MNT 1 m (Galles, COG national OGL) ou 50 cm (Écosse). La Slovénie (506 gradišče, CC BY 4.0) s'y ajoute dès que la licence du LiDAR est confirmée.
- **Première étape** : Croiser polygones Cadw et points NMRW avec le COG national gallois DTM 1 m (lecture directe par fenêtre), constituer un premier lot hillforts/mottes ; mesurer l'emprise réelle (souvent > 648 px à 1 m : prévoir une GSD plus grossière ou des tuiles plus larges).

### 5. Scandinavie forestière : tertres, fosses de chasse et pseudo-labels

- **Sources** : `no_askeladden_hoydedata`, `se_skogsstyrelsen_dvis_skog_och_historia`, `se_kmr_lamningar_markhojdmodell`, `se_slu_hunting_pits_ml`, `fi_muinaisjaannosrekisteri_mml`
- **Classes** : `tumulus`, `charbonniere`, `chemin_creux`, `nouvelle:fosse_de_chasse`, `nouvelle:four_a_goudron`, `nouvelle:fosse_a_charbon`
- **Pourquoi** : Contexte forestier proche de nos massifs, inventaires nationaux ouverts (NLOD, domaine public, CC0, CC BY) en polygones ou avec rayon d'incertitude, et un jeu annoté prêt (2 519 fosses de chasse, CC0) : de quoi ajouter des classes nouvelles et surtout des confusions utiles pour nos dépressions et charbonnières.
- **Première étape** : Télécharger le jeu SLU (fosses de chasse) et l'évaluer tel quel ; extraire d'Askeladden les gravhauger d'un comté boisé (Vestfold : Larvik vérifié) avec le DTM1 ; réserver les détections IA suédoises à une revue humaine échantillonnée.

### 6. Irlande : autres classes du SMR sur la couverture GSI

- **Sources** : `ie_nms_smr_autres_classes`
- **Classes** : `tumulus`, `motte`, `eperon_barre`, `douve`, `nouvelle:cairn`, `nouvelle:fulacht_fia`, `nouvelle:souterrain`
- **Pourquoi** : Coût marginal quasi nul (même inventaire CC BY 4.0, même outillage /corpus-irlande déjà rodé) : 3 901 barrows, 1 329 moated sites, 578 promontory forts, 433 mottes — mais limité par la couverture LiDAR GSI ouverte, partielle.
- **Première étape** : Croiser les classes du SMR avec l'emprise des dalles GSI déjà téléchargées (D:/veille_irlande) pour compter ce qui est réellement couvert avant de décider.

### 7. Jeux ML prêts à l'emploi pour pré-entraînement et banc

- **Sources** : `mx_chactun_maya_ml`, `us_pa_charcoal_hearths`, `nl_dataversenl_celtic_fields_barrows`, `ro_niculita_burial_mounds`
- **Classes** : `batiment`, `mare`, `charbonniere`, `parcellaire`, `tumulus`, `nouvelle:plateforme`
- **Pourquoi** : Licences ouvertes (CC BY / CC0), annotations utilisables sans travail : Chactún (9 303 bâtiments en masques, SVF/ouverture/pente à 0,5 m) pour tester le transfert, 4 361 charbonnières de Pennsylvanie sur 3DEP (domaine public), Celtic fields de la Veluwe sur AHN (CC0).
- **Première étape** : Télécharger Chactún et le jeu des charbonnières de Pennsylvanie, mesurer notre modèle ponctuelles actuel dessus (courbes_eval) avant tout entraînement.

### 8. Accords à négocier (gisements fermés mais riches)

- **Sources** : `cz_amcr_dmr5g`, `jp_hyogo_kofun`, `us_ct_relict_charcoal_hearths`, `fr_onf_pnr_inventaires_lidar`, `fr_ferriers_terrifer`, `nz_linz_lidar_archsite_pa`
- **Classes** : `tumulus`, `fortification`, `ferrier`, `charbonniere`, `nouvelle:kofun_trou_de_serrure`
- **Pourquoi** : Gisements de qualité dont la licence ou l'accès bloque : AMČR tchèque (CC BY-NC), ≈ 6 000 kofun de Hyōgo (Nabunken), 3 040 polygones de charbonnières du Connecticut, inventaires ONF/PNR, > 5 000 ateliers de réduction du fer en Bourgogne-Franche-Comté (TerriFer), pā néo-zélandais.
- **Première étape** : Priorité aux ferriers (classe candidate sans aucune source ouverte) : contacter le programme TerriFer et l'ONF ; demander à l'AMČR une autorisation écrite d'entraîner et diffuser un modèle.

## Tableau des sources

| Priorité | Pays | Source | Type | Géométrie | Effort |
|---|---|---|---|---|---|
| 1 | FR | IGN LiDAR HD — nuages classés, MNT/MNS/MNH 0,5 m et estompages servis (fiche de référence France) (`fr_ign_lidar_hd`) | lidar_seul | masques raster | faible |
| 1 | FR | Servitudes AC1 (monuments historiques) du Géoportail de l'Urbanisme — polygones générateurs (`fr_gpu_sup_ac1_monuments`) | inventaire+lidar | polygones | moyen |
| 1 | GB | Historic England — Aerial Investigation & Mapping (AIM, ex-National Mapping Programme), cartographie vectorielle détaillée (`gb_he_aim_mapping`) | inventaire+lidar | polygones | moyen |
| 1 | GB | Environment Agency — National LIDAR Programme et LIDAR Composite DTM (Angleterre) (`gb_ea_lidar_programme`) | lidar_seul | masques raster | faible |
| 1 | GB | Canmore / National Record of the Historic Environment (HES, Écosse) — points (`gb_hes_canmore`) | inventaire+lidar | points | moyen |
| 1 | GB | Scottish Remote Sensing Portal — LiDAR public (phases 1-6, HES, Outer Hebrides) et Scottish National LiDAR Programme 2025-2027 (`gb_sct_remote_sensing_lidar`) | lidar_seul | masques raster | faible |
| 1 | GB | Cadw — Scheduled Monuments du Pays de Galles (polygones typés) + LiDAR Wales (`gb_cadw_scheduled_monuments`) | inventaire+lidar | polygones | moyen |
| 1 | GB | National Monuments Record of Wales (RCAHMW / Coflein) — points (`gb_rcahmw_nmrw`) | inventaire+lidar | points | moyen |
| 1 | IE | SMR de la République d'Irlande (National Monuments Service) — classes au-delà de ringfort/enclosure (`ie_nms_smr_autres_classes`) | inventaire+lidar | points | faible |
| 1 | DK | Fund og Fortidsminder (SLKS) + Danmarks Højdemodel 0,4 m (`dk_fund_og_fortidsminder_dhm`) | inventaire+lidar | mixte | faible |
| 1 | DE | Schleswig-Holstein — Denkmalliste unbeweglicher archäologischer Kulturdenkmale (ALSH) + DGM1 LVermGeo SH (`de_sh_alsh_denkmalliste_archeo`) | inventaire+lidar | polygones | faible |
| 1 | NO | Kulturminner – Lokaliteter, Enkeltminner (Riksantikvaren/Askeladden) + Høydedata DTM 1 m (Kartverket) (`no_askeladden_hoydedata`) | inventaire+lidar | polygones | moyen |
| 1 | SE | Kulturmiljöregistret – Kulturhistoriska lämningar (RAÄ) + Markhöjdmodell 1 m (Lantmäteriet) (`se_kmr_lamningar_markhojdmodell`) | inventaire+lidar | mixte | moyen |
| 1 | SE | Skogsstyrelsen : détections IA DVIS (kolbottnar, fångstgropar) + inventaire Skog och historia (`se_skogsstyrelsen_dvis_skog_och_historia`) | inventaire+lidar | mixte | moyen |
| 1 | SE | Detection of hunting pits using ALS and deep learning (SLU, SND 2023-188) (`se_slu_hunting_pits_ml`) | jeu_annote_ml | masques raster | faible |
| 1 | PL | Pologne — ReCHAR : inventaire national des charbonnières relictes (Zenodo) + LiDAR ISOK/GUGiK (`pl_rechar_charbonnieres`) | inventaire+lidar | points | moyen |
| 1 | US | Charbonnières reliques de Pennsylvanie (Carter, Blackadar, Conner) — vérité manuelle + prédictions Mask R-CNN, Zenodo / Open Context (`us_pa_charcoal_hearths`) | jeu_annote_ml | points | faible |
| 1 | MX | Chactún — Machine learning-ready remote sensing data for Maya archaeology (Kokalj et al. 2023, Scientific Data ; défi ECML PKDD 2021) (`mx_chactun_maya_ml`) | jeu_annote_ml | masques raster | faible |
| 2 | FR | Base Mérimée — liste des immeubles protégés au titre des monuments historiques (POP / data.gouv.fr) (`fr_merimee_mh`) | inventaire+lidar | points | moyen |
| 2 | FR | Carte archéologique nationale (Patriarche, futur outil beta.gouv) — accès réglementé (`fr_patriarche_carte_archeologique`) | inventaire+lidar | mixte | élevé |
| 2 | FR | OpenStreetMap France — sites archéologiques, mégalithes, charbonnières, bunkers (`fr_osm_archeologie`) | inventaire+lidar | mixte | moyen |
| 2 | FR | ArkeoGIS / ArkeOpen — bases de chercheurs (tumulus de Haguenau et du Haut-Rhin repérés au LiDAR, enceintes AFEAF, oppida, archéométallurgie) (`fr_arkeogis_bases`) | inventaire+lidar | points | moyen |
| 2 | FR | Atlas des oppida / fortifications celtiques et enceintes protohistoriques (ArkeoGIS, AFEAF) (`fr_oppida_enceintes_atlas`) | inventaire+lidar | points | moyen |
| 2 | FR | Inventaires LiDAR forestiers ONF / PCR / PNR (Haguenau, Haye, Val Suzon, Morvan-Bibracte…) (`fr_onf_pnr_inventaires_lidar`) | inventaire+lidar | mixte | moyen |
| 2 | FR | Ferriers et minières — TerriFer (Bourgogne-Franche-Comté) et bases d'archéométallurgie (`fr_ferriers_terrifer`) | inventaire+lidar | points | élevé |
| 2 | GB | National Heritage List for England — Scheduled Monuments (polygones) (`gb_he_nhle_scheduled_monuments`) | inventaire+lidar | polygones | moyen |
| 2 | GB | Atlas of Hillforts of Britain and Ireland (Oxford / Édimbourg, Lock & Ralston 2017) (`gb_ie_atlas_hillforts`) | inventaire_seul | points | moyen |
| 2 | DE | Brandenburg — Bodendenkmale BLDAM (WFS) + DGM1 LGB (`de_bb_bldam_bodendenkmale`) | inventaire+lidar | mixte | moyen |
| 2 | FI | Muinaisjäännösrekisteri (Museovirasto) + laserscanning MML (`fi_muinaisjaannosrekisteri_mml`) | inventaire+lidar | mixte | moyen |
| 2 | EE | Kultuurimälestiste register (Muinsuskaitseamet) + LiDAR Maa- ja Ruumiamet (`ee_muinsuskaitse_maaamet`) | inventaire+lidar | polygones | élevé |
| 2 | NL | AHN4 (PDOK) + rijksmonumenten archéologiques (RCE) (`nl_ahn_rce_archeologische_rijksmonumenten`) | inventaire+lidar | mixte | moyen |
| 2 | NL | Later prehistoric land-use intensities : base data (Arnoldussen, Verschoof-van der Vaart et al., DataverseNL) (`nl_dataversenl_celtic_fields_barrows`) | jeu_annote_ml | mixte | faible |
| 2 | BE | Inventaris Onroerend Erfgoed (Flandre) + Digitaal Hoogtemodel Vlaanderen II (`be_vl_dhmv_inventaris_onroerend_erfgoed`) | inventaire+lidar | polygones | moyen |
| 2 | CZ | Tchéquie — Archeologická mapa ČR (AMČR, API OAI-PMH) + DMR 5G ČÚZK (`cz_amcr_dmr5g`) | inventaire+lidar | polygones | moyen |
| 2 | SI | Slovénie — Register nepremične kulturne dediščine (RNPD) + eVRD (OPSI) + LiDAR national / CLSS 2023-2025 (`si_rkd_evrd_lidar`) | inventaire+lidar | mixte | moyen |
| 2 | ES | Espagne — Yacimientos arqueológicos de Castilla y León (IDECyL) + PNOA-LiDAR (CNIG) (`es_cyl_yacimientos_pnoa`) | inventaire+lidar | polygones | moyen |
| 2 | IT | Italie — Geoportale Nazionale per l'Archeologia (GNA, MOSI) + LiDAR régionaux (`it_gna_mosi`) | inventaire+lidar | mixte | élevé |
| 2 | US | USGS 3D Elevation Program (3DEP) — LiDAR national + inventaires d'États (SHPO) (`us_usgs_3dep`) | lidar_seul | mixte | moyen |
| 2 | US | Charbonnières reliques du Connecticut (UConn / BTU Cottbus — ARCHMAGE YOLOv4, Johnson & Ouimet) (`us_ct_relict_charcoal_hearths`) | inventaire+lidar | polygones | moyen |
| 2 | JP | Kofun du Japon — LiDAR ouvert de Hyōgo (DEM 0,5-1 m + CS立体図 + « 遺跡立体図 ») et DEM 1 m GSI ; inventaire via 文化財総覧WebGIS (Nabunken) (`jp_hyogo_kofun`) | inventaire+lidar | points | élevé |
| 2 | NZ | Nouvelle-Zélande — LiDAR LINZ (DEM/DSM 1 m, CC BY 4.0) + ArchSite (NZAA) : pā fortifiés (`nz_linz_lidar_archsite_pa`) | inventaire+lidar | points | élevé |
| 2 | KH | Archaeoscape (Angkor, Cambodge) — NeurIPS 2024 Datasets & Benchmarks (`kh_archaeoscape`) | jeu_annote_ml | polygones | moyen |
| 3 | FR | Atlas des patrimoines et zones de présomption de prescription archéologique (ZPPA) (`fr_atlas_patrimoines_zppa`) | inventaire_seul | polygones | faible |
| 3 | FR | Wikidata — tumulus, mottes, oppida, mégalithes localisés en France (`fr_wikidata_sites`) | inventaire_seul | points | moyen |
| 3 | FR | Mottes castrales et maisons fortes — pas de base nationale ouverte (agrégat AC1 / Mérimée / Wikidata / OSM / inventaires régionaux) (`fr_castellologie_mottes`) | inventaire+lidar | mixte | élevé |
| 3 | FR | Guyot et al. 2018/2021 — détection/segmentation des tumulus et mégalithes du Morbihan (Mask R-CNN) (`fr_guyot_morbihan_tumulus_ml`) | jeu_annote_ml | polygones | moyen |
| 3 | FR | Inventaire du patrimoine culturel de Bretagne (patrimoine.bzh / Région Bretagne) et autres inventaires régionaux (Gertrude) (`fr_inventaire_bretagne_patrimoine`) | inventaire_seul | points | moyen |
| 3 | FR | Bases de mégalithes d'amateurs (T4T35, The Megalithic Portal) (`fr_megalithes_bases_privees`) | inventaire_seul | points | élevé |
| 3 | FR | Sites militaires WW1/WW2 (bunkers, Mur de l'Atlantique, cratères) — pas de base nationale ouverte (`fr_ww_bunkers_atlantikwall`) | inventaire_seul | mixte | moyen |
| 3 | FR | Inrap — localisation d'une sélection d'opérations de fouille préventive (`fr_inrap_fouilles`) | inventaire_seul | points | faible |
| 3 | FR | data.gouv.fr — jeux locaux de sites archéologiques (PLU, DDT, Régions) (`fr_datagouv_jeux_locaux`) | inventaire_seul | mixte | faible |
| 3 | GB | Northern Ireland Sites and Monuments Record (Historic Environment Division) (`gb_ni_hed_nismr`) | inventaire_seul | points | élevé |
| 3 | GB | Historic Environment Records (HER) d'Angleterre via Heritage Gateway (`gb_hers_heritage_gateway`) | inventaire_seul | mixte | élevé |
| 3 | GB | Jeux et travaux ML britanniques sur LiDAR (Arran HES/NR, hillforts, New Forest, ArchAI) (`gb_ml_precedents_britanniques`) | jeu_annote_ml | points | élevé |
| 3 | DE | Bavière — Bodendenkmäler BLfD (WMS) + DGM1 et Geländerelief LDBV (`de_by_blfd_bodendenkmal_dgm1_relief`) | inventaire+lidar | polygones | élevé |
| 3 | DE | Saxe — Dataset for object detection of charcoal production sites (TU Dresden, OPARA) (`de_sn_opara_charbonnieres_erzgebirge`) | jeu_annote_ml | masques raster | moyen |
| 3 | LV | Enceintes baltes : hillforts.eu (Lettonie/Lituanie) + LiDAR LĢIA (Lettonie) (`lv_lt_hillforts_lgia`) | inventaire+lidar | points | moyen |
| 3 | BE | Wallonie : MNT LiDAR 2021-2022 50 cm (SPW) + carte archéologique (AWaP) (`be_wal_lidar_carte_archeologique`) | inventaire+lidar | polygones | élevé |
| 3 | LU | Luxembourg : LiDAR 2024 (BD-L-Lidar2024) et LiDAR 2019 (ACT) ; inventaire INRA non ouvert (`lu_lidar2024_inra`) | lidar_seul | points | élevé |
| 3 | CH | Suisse — swissALTI3D + inventaires archéologiques cantonaux (opendata.swiss) (`ch_swissalti3d_inventaires_cantonaux`) | inventaire+lidar | mixte | élevé |
| 3 | AT | Autriche — ALS-Höhenraster DGM/DOM 1 m (BEV) (`at_bev_als_dtm`) | lidar_seul | masques raster | élevé |
| 3 | AT | CHAI — Craters in Historical Aerial Images (TU Wien, WACV 2024) (`at_chai_craters_aerial`) | jeu_annote_ml | mixte | élevé |
| 3 | CZ | Cratères de bombardements 1944-45 du nord-ouest tchèque — imagerie MNT LiDAR multi-résolution (Dolejš & Pacina, Mendeley Data) (`cz_ww2_bomb_craters_dtm`) | jeu_annote_ml | masques raster | moyen |
| 3 | PL | Pologne — Rejestrowe Zabytki Archeologiczne (NID, INSPIRE WMS) (`pl_nid_zabytki_archeologiczne`) | inventaire+lidar | polygones | élevé |
| 3 | PT | Portugal — LiDAR DGT 2024 (MDT 50 cm) + Endovélico / Portal do Arqueólogo (`pt_dgt_lidar_endovelico`) | inventaire+lidar | points | élevé |
| 3 | RO | Tumulus du plateau de Moldavie (Jijia, Roumanie) — délimitations Niculiță 2020, Zenodo (`ro_niculita_burial_mounds`) | jeu_annote_ml | polygones | moyen |
| 3 | BG | Tumulus vérifiés de la province de Yambol (Bulgarie, TRAP) — Sobotkova & Valchev, Zenodo (`bg_yambol_burial_mounds`) | jeu_annote_ml | points | élevé |
| 3 | MX | LiDAR NASA G-LiHT de la péninsule du Yucatán (visualisations 0,33 m, Univ. de Cincinnati, PDDL) (`mx_gliht_yucatan_lidar`) | lidar_seul | masques raster | élevé |
| 3 | BR | Géoglyphes et enclos fossoyés d'Amazonie sud-occidentale (Acre) — listes IPHAN (CC BY), base Jacobs, Peripato et al. 2023 (`br_amazonie_geoglyphes`) | inventaire_seul | points | élevé |
| 3 | AU | Australie — ELVIS (Geoscience Australia) : LiDAR des États et territoires (`au_elvis_lidar`) | lidar_seul | mixte | élevé |

## Détail par pays

## France (FR)

**LiDAR et indices disponibles.** IGN LiDAR HD : nuages COPC/LAZ 1.4 classés (11 classes), MNT, MNS et MNH à 0,5 m, ≥ 10 impulsions/m², vols 2021-2025, Licence Ouverte 2.0 ; 524 687 dalles de 1 km² au WFS de métadonnées `IGNF_LIDAR-HD_METADONNEE:metadata` (l'ancienne couche `IGNF_MNT-LIDAR-HD:dalle` n'existe plus). **Indices servis** : estompage du MNT (`IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW`, WMS en EPSG:3857 seulement et WMTS PM 0-18, https://data.geopf.fr/wms-r/wms), estompages du MNS et du MNH. Pas de SVF, LD, VAT ni SLRM : à calculer (notre chaîne le fait).

### IGN LiDAR HD — nuages classés, MNT/MNS/MNH 0,5 m et estompages servis (fiche de référence France) — `fr_ign_lidar_hd`

Priorité **1** · type lidar_seul · effort faible

- **Objets** : Couverture LiDAR nationale ; aucune annotation archéologique.
- **Effectif** : 524 687 dalles 1 km² au WFS de métadonnées (29/10/2026)
- **Géométrie** : masques raster
- **Précision** : Pas 0,5 m, ≥ 10 impulsions/m² (5/m² au-dessus de 3 200 m), MNT issu des classes sol + eau + points virtuels.
- **Inventaire** : https://www.data.gouv.fr/datasets/nuages-de-points-lidar-hd — format COPC LAZ 1.4 / GeoTIFF 32 bits ; licence : Licence Ouverte v2.0 ; accès : téléchargement
- **LiDAR** : IGN LiDAR HD (programme national) (https://www.data.gouv.fr/datasets/mnt-lidar-hd) — 0.5 m, 10 pts/m² ; produits : LAZ classé (COPC, LAZ 1.4, 11 classes), MNT 0,5 m, MNS 0,5 m, MNH 0,5 m ; années : acquisitions 2021-2025 (ex. dalle 0371-6389 volée le 27/09/2023, éditée le 14/10/2025) ; couverture : France métropolitaine + DROM hors Guyane visés d'ici 2026 ; le WFS de métadonnées IGNF_LIDAR-HD_METADONNEE:metadata recense 524 687 dalles de 1 km² le 29/10/2026 (date_edition jusqu'à 2025-10) ; trous constatés ce jour (aucune dalle MNT à Bibracte/Nièvre ni à Carnac/Morbihan, estompage blanc) ; zones ZICAD = nodata ; licence : Licence Ouverte / Open Licence v2.0 (Etalab) ; accès : téléchargement par dalle 1 km (GeoTIFF MNT/MNS/MNH via GetMap WMS-R LAMB93, URL par dalle dans le WFS de métadonnées ; nuages COPC LAZ sur data.geopf.fr/telechargement) + WMS/WMTS de visualisation
- **Indices publiés** : estompage du MNT LiDAR HD (hillshade monodirectionnel, « Relief du terrain HD ») [WMS | tuiles] https://data.geopf.fr/wms-r/wms?SERVICE=WMS&REQUEST=GetCapabilities (couche IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW, EPSG:3857 seulement) ; WMTS https://data.geopf.fr/wmts (même identifiant, PM_0_18) ; estompage du MNS et du MNH LiDAR HD [WMS | tuiles] https://data.geopf.fr/wms-r/wms (IGNF_LIDAR-HD_MNS_/MNH_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW) ; MNT LiDAR HD teinte hypsométrique (style « hypso ») [WMS] https://data.geopf.fr/wms-r/wms (IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93, style hypso) ; Plan IGN Lidar Terrain (fond cartographique dérivé) [tuiles] https://data.geopf.fr/wmts (PLANIGN.LIDAR.TERRAIN) ; estompage RGE ALTI (flux « Relief/Estompage » historique du Géoportail, pas LiDAR HD) [tuiles] https://data.geopf.fr/wmts (ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW, IGNF_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW) ; SVF / LD / SLRM / openness / VAT [non publiés : à calculer (generer_ld.py, planche_indices.py)]
- **Avec notre chaîne** : Déjà intégré à notre chaîne (telecharger_dalles_ign.py + generer_ld.py). ATTENTION : la couche WFS IGNF_MNT-LIDAR-HD:dalle qu'utilise tools/telecharger_dalles_ign.py répond « Unknown namespace » le 29/10/2026 ; elle est remplacée par IGNF_LIDAR-HD_METADONNEE:metadata (champs url_mnt, url_mns, url_mnh, url_npl, coordonnees_nw, dates d'acquisition et d'édition, capteur) : l'outil est à migrer. L'estompage servi peut alimenter les galeries de jugement, mais on garde nos propres indices (LD, SVF, VAT) pour l'entraînement.
- **Apport** : Socle commun de toutes les fiches France : chaque inventaire ci-dessous trouve son relief 0,5 m ouvert et redistribuable, ce qui en fait l'équivalent (en mieux) du DTM 1 m du GSI irlandais.
- **Risques** : Couverture encore trouée (constat Bibracte, Carnac) ; ZICAD en nodata ; un seul estompage servi (monodirectionnel, EPSG:3857 uniquement) ; le WFS de dalles a changé de nom sans préavis.
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — GetCapabilities WMS-R et WMTS de data.geopf.fr lus (couches SHADOW, titres « Estompage issu du MNT LiDAR HD » / « Relief du terrain HD (MNT LiDAR HD) ») ; GetMap testé (Haguenau, Fontainebleau, Étrun OK ; Bibracte, Carnac blancs) ; WFS de métadonnées interrogé (524 687 dalles, champs) ; fiches data.gouv.fr MNT et nuages lues (licence LO 2.0, densité, 11 classes, MAJ 30/09/2026). Pourcentage exact de couverture non publié : non vérifié.

![Estompage MNT LiDAR HD de l'oppidum dit Camp de César d'Étrun (Pas-de-Calais), centre 3,3018 E 50,2468 N (WGS84), requête GetMap EPSG:3857, emprise ≈ 900 × 900 m, barre = 100 m](images/fr_ign_lidar_hd_1.jpg)

*Estompage MNT LiDAR HD de l'oppidum dit Camp de César d'Étrun (Pas-de-Calais), centre 3,3018 E 50,2468 N (WGS84), requête GetMap EPSG:3857, emprise ≈ 900 × 900 m, barre = 100 m* — IGN — LiDAR HD, Licence Ouverte 2.0 (https://data.geopf.fr/wms-r/wms?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS=IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW&STYLES=&CRS=EPSG:3857&BBOX=366851.00003259664,6488423.774112919,368258.3892675367,6489831.163347859&WIDTH=700&HEIGHT=700&FORMAT=image/png)

### Servitudes AC1 (monuments historiques) du Géoportail de l'Urbanisme — polygones générateurs — `fr_gpu_sup_ac1_monuments`

Priorité **1** · type inventaire+lidar · effort moyen

- **Classes** : `tumulus`, `dolmen`, `menhir`, `megalithe`, `motte`, `enceinte`, `eperon_barre`, `fortification`
- **Objets** : Emprise digitalisée de chaque immeuble protégé MH (couche wfs_sup:generateur_sup_s, suptype='ac1') ; le nom littéral (nomsuplitt) porte le type : Tumulus, Dolmen, Menhir, Oppidum, Motte, Enceinte, Camp…
- **Effectif** : 31 991 polygones AC1 au total (29/10/2026) ; par nom (LIKE, comptes qui se recoupent) : « Tumulus/tumulus » 101, « Dolmen/dolmen » 503, « Menhir/menhir » 391, « Oppidum/oppidum » 75, « Motte/motte » 134, « Enceinte/enceinte » 158, « Camp » 78
- **Géométrie** : polygones
- **Précision** : Digitalisation sur RGE (87 % des 101 tumulus), cadastre (9) ou « plus précis que le cadastre » (5). Variable : au Gros Dognon (Tusson, 16) le polygone épouse le tertre ; ailleurs c'est la parcelle protégée entière (oppidum d'Étrun : le polygone englobe le rempart et des parcelles agricoles) ou un tumulus arasé invisible sur l'estompage (Croconnet, 21). Typologie = texte libre du nom, à classer (un « tumulus » peut porter un dolmen, une « motte » peut être un toponyme).
- **Inventaire** : https://data.geopf.fr/wfs/ows?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature&typeName=wfs_sup:generateur_sup_s&CQL_FILTER=suptype='ac1' — format WFS 2.0 (GeoJSON), schéma CNIG SUP ; licence : Licence Ouverte (CGU du Géoportail de l'Urbanisme, § 3) ; accès : WFS/WMS
- **LiDAR** : IGN LiDAR HD (programme national) (https://www.data.gouv.fr/datasets/mnt-lidar-hd) — 0.5 m, 10 pts/m² ; produits : LAZ classé (COPC, LAZ 1.4, 11 classes), MNT 0,5 m, MNS 0,5 m, MNH 0,5 m ; années : acquisitions 2021-2025 (ex. dalle 0371-6389 volée le 27/09/2023, éditée le 14/10/2025) ; couverture : France métropolitaine + DROM hors Guyane visés d'ici 2026 ; le WFS de métadonnées IGNF_LIDAR-HD_METADONNEE:metadata recense 524 687 dalles de 1 km² le 29/10/2026 (date_edition jusqu'à 2025-10) ; trous constatés ce jour (aucune dalle MNT à Bibracte/Nièvre ni à Carnac/Morbihan, estompage blanc) ; zones ZICAD = nodata ; licence : Licence Ouverte / Open Licence v2.0 (Etalab) ; accès : téléchargement par dalle 1 km (GeoTIFF MNT/MNS/MNH via GetMap WMS-R LAMB93, URL par dalle dans le WFS de métadonnées ; nuages COPC LAZ sur data.geopf.fr/telechargement) + WMS/WMTS de visualisation
- **Indices publiés** : estompage du MNT LiDAR HD (hillshade monodirectionnel, « Relief du terrain HD ») [WMS | tuiles] https://data.geopf.fr/wms-r/wms?SERVICE=WMS&REQUEST=GetCapabilities (couche IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW, EPSG:3857 seulement) ; WMTS https://data.geopf.fr/wmts (même identifiant, PM_0_18) ; estompage du MNS et du MNH LiDAR HD [WMS | tuiles] https://data.geopf.fr/wms-r/wms (IGNF_LIDAR-HD_MNS_/MNH_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW) ; MNT LiDAR HD teinte hypsométrique (style « hypso ») [WMS] https://data.geopf.fr/wms-r/wms (IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93, style hypso) ; Plan IGN Lidar Terrain (fond cartographique dérivé) [tuiles] https://data.geopf.fr/wmts (PLANIGN.LIDAR.TERRAIN) ; estompage RGE ALTI (flux « Relief/Estompage » historique du Géoportail, pas LiDAR HD) [tuiles] https://data.geopf.fr/wmts (ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW, IGNF_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW) ; SVF / LD / SLRM / openness / VAT [non publiés : à calculer (generer_ld.py, planche_indices.py)]
- **Avec notre chaîne** : Extraire par CQL les AC1 dont le nom désigne une structure en relief, classer les noms (alias → taxonomie, validation humaine), recadrer chaque polygone sur le relief (le polygone = protection, pas l'objet : revue humaine + SAM sur la boîte du polygone), jeter les arasés. Petits effectifs par classe mais répartis sur toute la France : bon jeu d'éval « hors zone » et amorce pour oppida/enceintes/mottes.
- **Apport** : Seule source NATIONALE, OUVERTE et en POLYGONES d'objets archéologiques typés : la plus proche du précédent irlandais. Apporte tumulus, mottes, oppida/enceintes (classes cibles prioritaires) avec un relief LiDAR HD redistribuable.
- **Risques** : Effectifs modestes (centaines, pas milliers) et biais vers les monuments spectaculaires ; emprise = parcelle protégée parfois très supérieure à l'objet ; AC1 pas encore versée partout (31 991 polygones pour ~45 000 MH) ; doublons « PDA » (périmètres délimités des abords) à exclure ; certains polygones sont des micro-emprises (Cayla 11 m, Castel-Coz 1 m).
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — WFS data.geopf.fr interrogé (resultType=hits et GetFeature) ; 101 tumulus et 77 oppida téléchargés (quelques ko) et superposés à l'estompage LiDAR HD ; CGU GPU lues (Licence Ouverte). Le nombre exact d'objets en relief après tri n'est pas mesuré.

![Tumulus dit le Gros Dognon (Tusson, Charente) : polygone AC1 (rouge) sur estompage MNT LiDAR HD ; centre 0,0830 E 45,9334 N (WGS84), GetMap EPSG:3857, emprise ≈ 300 × 300 m, barre = 100 m](images/fr_gpu_sup_ac1_monuments_1.jpg)

*Tumulus dit le Gros Dognon (Tusson, Charente) : polygone AC1 (rouge) sur estompage MNT LiDAR HD ; centre 0,0830 E 45,9334 N (WGS84), GetMap EPSG:3857, emprise ≈ 300 × 300 m, barre = 100 m* — IGN LiDAR HD + servitude AC1 (Géoportail de l'Urbanisme / ministère de la Culture), Licence Ouverte (https://data.geopf.fr/wms-r/wms?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS=IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW&STYLES=&CRS=EPSG:3857&BBOX=9025.13184500941,5769460.427924323,9456.4795571183,5769891.775636432&WIDTH=700&HEIGHT=700&FORMAT=image/png)

![Oppidum dit Camp de César d'Étrun (Pas-de-Calais) : polygone AC1 (rouge, parcelles protégées) sur estompage MNT LiDAR HD ; centre 3,3018 E 50,2468 N, emprise ≈ 900 × 900 m, barre = 100 m](images/fr_gpu_sup_ac1_monuments_2.jpg)

*Oppidum dit Camp de César d'Étrun (Pas-de-Calais) : polygone AC1 (rouge, parcelles protégées) sur estompage MNT LiDAR HD ; centre 3,3018 E 50,2468 N, emprise ≈ 900 × 900 m, barre = 100 m* — IGN LiDAR HD + servitude AC1 (GPU), Licence Ouverte (https://data.geopf.fr/wms-r/wms?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS=IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW&STYLES=&CRS=EPSG:3857&BBOX=366849.3433624258,6488430.391554804,368256.7337200679,6489837.781912445&WIDTH=700&HEIGHT=700&FORMAT=image/png)

### Base Mérimée — liste des immeubles protégés au titre des monuments historiques (POP / data.gouv.fr) — `fr_merimee_mh`

Priorité **2** · type inventaire+lidar · effort moyen

- **Classes** : `tumulus`, `dolmen`, `menhir`, `megalithe`, `motte`, `enceinte`, `fortification`
- **Objets** : Notices des immeubles classés/inscrits MH, dont les monuments archéologiques (champ Dénomination).
- **Effectif** : Dénomination contient : « site archéologique » 1 189, dolmen 652, menhir 474, enceinte 194, tumulus 126, camp 96, oppidum 94, allée couverte 84, mine 63, motte 19 (tabular-api data.gouv.fr, 29/10/2026)
- **Géométrie** : points
- **Précision** : Champ « coordonnées au format WGS84 » ; la fiche data.gouv indique une géolocalisation BAN (adresse, commune, INSEE) pour les monuments, donc souvent un point d'adresse/commune. Mesuré sur 100 tumulus : 97 géolocalisés ; ~50 tombent à < 20 m du centroïde du polygone AC1 de même nom (coordonnée reprise de la servitude), ~20 à 50-1 200 m (Carnac), ~25 à plusieurs km (ex. Ibarletta et Ibarnaba, deux notices au même point). Le champ « Précision de la localisation » contient en fait l'ancienne région, pas une précision. Champ Cadastre (parcelles) exploitable pour relocaliser.
- **Inventaire** : https://www.data.gouv.fr/datasets/immeubles-proteges-au-titre-des-monuments-historiques-2 — format CSV (100 Mo) / GeoJSON (223 Mo), MAJ hebdomadaire ; API tabulaire tabular-api.data.gouv.fr ; licence : Licence Ouverte v2.0 ; accès : téléchargement | API
- **LiDAR** : IGN LiDAR HD (programme national) (https://www.data.gouv.fr/datasets/mnt-lidar-hd) — 0.5 m, 10 pts/m² ; produits : LAZ classé (COPC, LAZ 1.4, 11 classes), MNT 0,5 m, MNS 0,5 m, MNH 0,5 m ; années : acquisitions 2021-2025 (ex. dalle 0371-6389 volée le 27/09/2023, éditée le 14/10/2025) ; couverture : France métropolitaine + DROM hors Guyane visés d'ici 2026 ; le WFS de métadonnées IGNF_LIDAR-HD_METADONNEE:metadata recense 524 687 dalles de 1 km² le 29/10/2026 (date_edition jusqu'à 2025-10) ; trous constatés ce jour (aucune dalle MNT à Bibracte/Nièvre ni à Carnac/Morbihan, estompage blanc) ; zones ZICAD = nodata ; licence : Licence Ouverte / Open Licence v2.0 (Etalab) ; accès : téléchargement par dalle 1 km (GeoTIFF MNT/MNS/MNH via GetMap WMS-R LAMB93, URL par dalle dans le WFS de métadonnées ; nuages COPC LAZ sur data.geopf.fr/telechargement) + WMS/WMTS de visualisation
- **Indices publiés** : estompage du MNT LiDAR HD (hillshade monodirectionnel, « Relief du terrain HD ») [WMS | tuiles] https://data.geopf.fr/wms-r/wms?SERVICE=WMS&REQUEST=GetCapabilities (couche IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW, EPSG:3857 seulement) ; WMTS https://data.geopf.fr/wmts (même identifiant, PM_0_18) ; estompage du MNS et du MNH LiDAR HD [WMS | tuiles] https://data.geopf.fr/wms-r/wms (IGNF_LIDAR-HD_MNS_/MNH_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW) ; MNT LiDAR HD teinte hypsométrique (style « hypso ») [WMS] https://data.geopf.fr/wms-r/wms (IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93, style hypso) ; Plan IGN Lidar Terrain (fond cartographique dérivé) [tuiles] https://data.geopf.fr/wmts (PLANIGN.LIDAR.TERRAIN) ; estompage RGE ALTI (flux « Relief/Estompage » historique du Géoportail, pas LiDAR HD) [tuiles] https://data.geopf.fr/wmts (ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW, IGNF_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW) ; SVF / LD / SLRM / openness / VAT [non publiés : à calculer (generer_ld.py, planche_indices.py)]
- **Avec notre chaîne** : Joindre à AC1 (référence PA… ↔ nom/commune) pour récupérer le polygone quand il existe ; pour le reste, relocaliser par parcelle cadastrale (champ Cadastre + API Carto cadastre) puis recalage humain sur le relief (notre chaîne Irlande). Utile surtout pour compléter AC1 là où la servitude n'est pas versée.
- **Apport** : Liste légale complète (R. 621-80) : plus exhaustive que AC1 ; texte riche (datation, description) pour typer finement.
- **Risques** : Points imprécis (BAN) pour une part importante ; data.culture.gouv.fr redirige désormais vers culture.data.gouv.fr (l'ancienne API Opendatasoft ne répond plus) ; parcelles cadastrales historiques (1965 vs 2007).
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — Fiche data.gouv lue via l'API (licence lov2, champs, mention BAN) ; comptes et 100 notices tumulus lus via tabular-api ; distances au polygone AC1 calculées. Comptes « menhir/dolmen » incluent des doublons multi-dénominations.

### Carte archéologique nationale (Patriarche, futur outil beta.gouv) — accès réglementé — `fr_patriarche_carte_archeologique`

Priorité **2** · type inventaire+lidar · effort élevé

- **Classes** : `tumulus`, `motte`, `enceinte`, `eperon_barre`, `charbonniere`, `ferrier`, `parcellaire`, `voie`, `extraction`
- **Objets** : Inventaire national des entités archéologiques (sites et indices de sites) tenu par les SRA, toutes périodes, géolocalisé (points/polygones).
- **Effectif** : Non publié au niveau national (ordre de grandeur : > 10 000 sites pour la seule Alsace d'après une communication citée sur ArkeoGIS/Chronocarto — non vérifié directement).
- **Géométrie** : mixte
- **Précision** : La meilleure typologie et localisation disponibles en France (entités du SRA) mais hétérogène selon l'ancienneté des signalements.
- **Inventaire** : https://www.legifrance.gouv.fr/codes/id/LEGISCTA000024241066 — format base interne Patriarche ; export geopackage/QGIS annoncé par le projet de remplacement ; licence : Non ouverte : art. R522-4 (éléments généraux communiqués sur demande, consultables en DRAC), art. R522-5 (inventaire complet accessible aux agents de l'État, de l'Inrap, des collectivités, aux agréés, aux enseignants-chercheurs « pour l'exercice de leurs missions » et aux personnes justifiant d'une recherche scientifique), art. R522-6 (conventions) ; accès : sur demande
- **LiDAR** : IGN LiDAR HD (programme national) (https://www.data.gouv.fr/datasets/mnt-lidar-hd) — 0.5 m, 10 pts/m² ; produits : LAZ classé (COPC, LAZ 1.4, 11 classes), MNT 0,5 m, MNS 0,5 m, MNH 0,5 m ; années : acquisitions 2021-2025 (ex. dalle 0371-6389 volée le 27/09/2023, éditée le 14/10/2025) ; couverture : France métropolitaine + DROM hors Guyane visés d'ici 2026 ; le WFS de métadonnées IGNF_LIDAR-HD_METADONNEE:metadata recense 524 687 dalles de 1 km² le 29/10/2026 (date_edition jusqu'à 2025-10) ; trous constatés ce jour (aucune dalle MNT à Bibracte/Nièvre ni à Carnac/Morbihan, estompage blanc) ; zones ZICAD = nodata ; licence : Licence Ouverte / Open Licence v2.0 (Etalab) ; accès : téléchargement par dalle 1 km (GeoTIFF MNT/MNS/MNH via GetMap WMS-R LAMB93, URL par dalle dans le WFS de métadonnées ; nuages COPC LAZ sur data.geopf.fr/telechargement) + WMS/WMTS de visualisation
- **Indices publiés** : estompage du MNT LiDAR HD (hillshade monodirectionnel, « Relief du terrain HD ») [WMS | tuiles] https://data.geopf.fr/wms-r/wms?SERVICE=WMS&REQUEST=GetCapabilities (couche IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW, EPSG:3857 seulement) ; WMTS https://data.geopf.fr/wmts (même identifiant, PM_0_18) ; estompage du MNS et du MNH LiDAR HD [WMS | tuiles] https://data.geopf.fr/wms-r/wms (IGNF_LIDAR-HD_MNS_/MNH_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW) ; MNT LiDAR HD teinte hypsométrique (style « hypso ») [WMS] https://data.geopf.fr/wms-r/wms (IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93, style hypso) ; Plan IGN Lidar Terrain (fond cartographique dérivé) [tuiles] https://data.geopf.fr/wmts (PLANIGN.LIDAR.TERRAIN) ; estompage RGE ALTI (flux « Relief/Estompage » historique du Géoportail, pas LiDAR HD) [tuiles] https://data.geopf.fr/wmts (ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW, IGNF_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW) ; SVF / LD / SLRM / openness / VAT [non publiés : à calculer (generer_ld.py, planche_indices.py)]
- **Avec notre chaîne** : Demande motivée au SRA de chaque région (recherche scientifique, R522-5), ou convention de recherche (R522-6) ; extraction par emprise et par type ; données non redistribuables : on ne publierait que le modèle, jamais les points. Puis recalage humain + SAM comme pour l'Irlande.
- **Apport** : C'est le vrai équivalent du SMR irlandais ; à terme (projet « Carte archéologique nationale », V0 sur données reprises de Patriarche, ouverture progressive aux chercheurs annoncée) ce pourrait être LA source France.
- **Risques** : Aucune licence de réutilisation ; la redistribution d'un modèle entraîné dessus doit être couverte par la convention ; sensibilité (pillage) → localisation parfois volontairement dégradée ; délais région par région.
- **Précédents ML** : Guyot et al. 2021 (JCAA, CC-BY) ont entraîné sur 195 polygones du référentiel du SRA Bretagne : https://journal.caa-international.org/articles/10.5334/jcaa.64
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — Articles R522-3 à R522-6 lus sur Légifrance (version en vigueur, R522-4 modifié en 2021) ; fiche beta.gouv « Carte archéologique nationale » lue (en construction depuis le 08/12/2025, ouverture d'abord aux SRA/DRASSM puis progressive, export geopackage + accès QGIS visés, cadre de diffusion à définir avec la SDA). Effectif national non vérifié.

### OpenStreetMap France — sites archéologiques, mégalithes, charbonnières, bunkers — `fr_osm_archeologie`

Priorité **2** · type inventaire+lidar · effort moyen

- **Classes** : `megalithe`, `dolmen`, `menhir`, `tumulus`, `enceinte`, `fortification`, `motte`, `charbonniere`, `amenagement_militaire`, `cratere`, `extraction`
- **Objets** : Objets tagués par les contributeurs (historic=archaeological_site + archaeological_site=*, megalith_type, fortification_type, historic=charcoal_pile, military=bunker, historic=bomb_crater, man_made=mineshaft).
- **Effectif** : Taginfo Geofabrik France (données au 28/10/2026) : historic=archaeological_site 9 742 ; archaeological_site=megalith 6 104, fortification 402, tumulus 306, oppidum 22, earthwork 10 ; megalith_type=menhir 3 915, dolmen 1 643 ; fortification_type=hill_fort 101, motte 37 ; historic=charcoal_pile 4 123 ; military=bunker 9 018 (building=bunker 8 221) ; historic=bomb_crater 260 ; man_made=mineshaft 669
- **Géométrie** : mixte
- **Précision** : Majoritairement des points (archaeological_site : 8 535 nœuds / 1 157 voies) posés par des bénévoles, parfois depuis l'ortho ou le LiDAR, sans contrôle ; typologie souvent fiable pour les mégalithes, très inégale pour fortification/tumulus.
- **Inventaire** : https://taginfo.geofabrik.de/europe:france/ — format PBF/Overpass ; licence : ODbL 1.0 ; accès : téléchargement | API
- **LiDAR** : IGN LiDAR HD (programme national) (https://www.data.gouv.fr/datasets/mnt-lidar-hd) — 0.5 m, 10 pts/m² ; produits : LAZ classé (COPC, LAZ 1.4, 11 classes), MNT 0,5 m, MNS 0,5 m, MNH 0,5 m ; années : acquisitions 2021-2025 (ex. dalle 0371-6389 volée le 27/09/2023, éditée le 14/10/2025) ; couverture : France métropolitaine + DROM hors Guyane visés d'ici 2026 ; le WFS de métadonnées IGNF_LIDAR-HD_METADONNEE:metadata recense 524 687 dalles de 1 km² le 29/10/2026 (date_edition jusqu'à 2025-10) ; trous constatés ce jour (aucune dalle MNT à Bibracte/Nièvre ni à Carnac/Morbihan, estompage blanc) ; zones ZICAD = nodata ; licence : Licence Ouverte / Open Licence v2.0 (Etalab) ; accès : téléchargement par dalle 1 km (GeoTIFF MNT/MNS/MNH via GetMap WMS-R LAMB93, URL par dalle dans le WFS de métadonnées ; nuages COPC LAZ sur data.geopf.fr/telechargement) + WMS/WMTS de visualisation
- **Indices publiés** : estompage du MNT LiDAR HD (hillshade monodirectionnel, « Relief du terrain HD ») [WMS | tuiles] https://data.geopf.fr/wms-r/wms?SERVICE=WMS&REQUEST=GetCapabilities (couche IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW, EPSG:3857 seulement) ; WMTS https://data.geopf.fr/wmts (même identifiant, PM_0_18) ; estompage du MNS et du MNH LiDAR HD [WMS | tuiles] https://data.geopf.fr/wms-r/wms (IGNF_LIDAR-HD_MNS_/MNH_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW) ; MNT LiDAR HD teinte hypsométrique (style « hypso ») [WMS] https://data.geopf.fr/wms-r/wms (IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93, style hypso) ; Plan IGN Lidar Terrain (fond cartographique dérivé) [tuiles] https://data.geopf.fr/wmts (PLANIGN.LIDAR.TERRAIN) ; estompage RGE ALTI (flux « Relief/Estompage » historique du Géoportail, pas LiDAR HD) [tuiles] https://data.geopf.fr/wmts (ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW, IGNF_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW) ; SVF / LD / SLRM / openness / VAT [non publiés : à calculer (generer_ld.py, planche_indices.py)]
- **Avec notre chaîne** : Extraire par Overpass/Geofabrik, filtrer les objets visibles en relief (tumulus, fortification, hill_fort, charcoal_pile, bomb_crater), recalage humain + SAM, revue. Les 4 123 charbonnières sont une piste de renfort direct de notre classe charbonniere (répartition non vérifiée).
- **Apport** : Gros effectifs gratuits, mise à jour continue, couvre des types absents des bases officielles (charbonnières, bunkers, cratères).
- **Risques** : ODbL : selon la ligne directrice d'attribution de l'OSMF (2021), un jeu d'entraînement tiré substantiellement d'OSM est une base dérivée (à publier sous ODbL s'il est utilisé publiquement) et le modèle doit porter l'attribution OSM dans sa documentation ; un modèle capable de recréer la donnée peut être traité en base dérivée. Annotations hétérogènes, doublons avec Mérimée/Wikidata ; les tags de type sont rares (306 tumulus seulement).
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — Comptes lus via l'API taginfo Geofabrik France (data_until 2026-10-28) ; Overpass national trop lent (abandonné) ; ligne directrice OSMF « Attribution » lue (passage ML). Précision géométrique non mesurée.

### ArkeoGIS / ArkeOpen — bases de chercheurs (tumulus de Haguenau et du Haut-Rhin repérés au LiDAR, enceintes AFEAF, oppida, archéométallurgie) — `fr_arkeogis_bases`

Priorité **2** · type inventaire+lidar · effort moyen · Grand Est, Bourgogne-Franche-Comté et national

- **Classes** : `tumulus`, `enceinte`, `eperon_barre`, `fortification`, `parcellaire`, `ferrier`, `extraction`, `motte`
- **Objets** : 171 jeux de données (132 945 sites) dont : « Tumulus de la forêt de Haguenau - LiDAR ONF - 2024 » (Feder, Univ. Strasbourg), « Tumuli protohistoriques du Haut-Rhin (68) repérés sur LiDAR » (Goepfert, Antea 2024), « Structures et parcellaires agraires en forêt de Haguenau - LiDAR ONF - 2024 » (rideaux, murets, épierrements, champs bombés, enclos), « Enceintes de l'âge du Fer en France - AFEAF » (2021), « Oppida, Atlas des fortifications celtiques Europe » (2022), « Sites fortifiés et de hauteur pré- et protohistoriques du Jura - APRAGE », « Sites perchés fortifiés du nord des Vosges » (Walter 2016), « Sites archéologiques de la Lorraine médiévale » (mottes, Morel 2025), « Sites d'archéométallurgie du fer en Lorraine » et « Ouvrages miniers de l'âge des métaux et de l'Antiquité en France » (Disser).
- **Effectif** : Plateforme : 171 jeux, 132 945 sites (page d'accueil 29/10/2026) ; effectifs par base non lus (ArkeOpen injoignable).
- **Géométrie** : points
- **Précision** : Points ; niveau de précision diffusé choisi par chaque auteur (parfois dégradé). Les bases issues du LiDAR (Haguenau, Haut-Rhin) devraient être précises au mètre.
- **Inventaire** : https://arkeogis.org/liste-des-bases-de-donnees/ — format CSV normalisé (export), DOI Nakala pour les bases ouvertes ; licence : Par base (Creative Commons choisie par l'auteur selon la documentation) ; certaines seulement consultables après identification ; accès : téléchargement | sur demande
- **LiDAR** : IGN LiDAR HD (programme national) (https://www.data.gouv.fr/datasets/mnt-lidar-hd) — 0.5 m, 10 pts/m² ; produits : LAZ classé (COPC, LAZ 1.4, 11 classes), MNT 0,5 m, MNS 0,5 m, MNH 0,5 m ; années : acquisitions 2021-2025 (ex. dalle 0371-6389 volée le 27/09/2023, éditée le 14/10/2025) ; couverture : Bas-Rhin/Haut-Rhin : LiDAR HD disponible (estompage vérifié en forêt de Haguenau) ; LiDAR ONF antérieur non ouvert — France métropolitaine + DROM hors Guyane visés d'ici 2026 ; le WFS de métadonnées IGNF_LIDAR-HD_METADONNEE:metadata recense 524 687 dalles de 1 km² le 29/10/2026 (date_edition jusqu'à 2025-10) ; trous constatés ce jour (aucune dalle MNT à Bibracte/Nièvre ni à Carnac/Morbihan, estompage blanc) ; zones ZICAD = nodata ; licence : Licence Ouverte / Open Licence v2.0 (Etalab) ; accès : téléchargement par dalle 1 km (GeoTIFF MNT/MNS/MNH via GetMap WMS-R LAMB93, URL par dalle dans le WFS de métadonnées ; nuages COPC LAZ sur data.geopf.fr/telechargement) + WMS/WMTS de visualisation
- **Indices publiés** : estompage du MNT LiDAR HD (hillshade monodirectionnel, « Relief du terrain HD ») [WMS | tuiles] https://data.geopf.fr/wms-r/wms?SERVICE=WMS&REQUEST=GetCapabilities (couche IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW, EPSG:3857 seulement) ; WMTS https://data.geopf.fr/wmts (même identifiant, PM_0_18) ; estompage du MNS et du MNH LiDAR HD [WMS | tuiles] https://data.geopf.fr/wms-r/wms (IGNF_LIDAR-HD_MNS_/MNH_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW) ; MNT LiDAR HD teinte hypsométrique (style « hypso ») [WMS] https://data.geopf.fr/wms-r/wms (IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93, style hypso) ; Plan IGN Lidar Terrain (fond cartographique dérivé) [tuiles] https://data.geopf.fr/wmts (PLANIGN.LIDAR.TERRAIN) ; estompage RGE ALTI (flux « Relief/Estompage » historique du Géoportail, pas LiDAR HD) [tuiles] https://data.geopf.fr/wmts (ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW, IGNF_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW) ; SVF / LD / SLRM / openness / VAT [non publiés : à calculer (generer_ld.py, planche_indices.py)]
- **Avec notre chaîne** : Créer un compte, lire la licence de chaque base, exporter en CSV ; contacter les auteurs (Feder, Goepfert) pour les points LiDAR précis et l'accord de réutilisation pour entraînement ; recalage + SAM ; revue.
- **Apport** : Les deux bases de tumulus repérés au LiDAR sont exactement notre cas d'usage (classe tumulus, cible prioritaire) dans une région déjà couverte par LiDAR HD ; la base AFEAF des enceintes et l'atlas des oppida couvrent fortification/éperon barré à l'échelle nationale ; la base Haguenau « parcellaires agraires » touche nos linéaires.
- **Risques** : Licence par base à lire une à une (CC-NC possible = incompatible avec un modèle redistribué sans accord) ; ArkeOpen (arkeopen.org) refuse la connexion le 29/10/2026 ; positions éventuellement floutées.
- **Vérifié** : inventaire oui, LiDAR oui, licence non — Accueil et liste des bases arkeogis.org lus par curl (titres, auteurs, années) ; WebFetch bloqué (403) ; arkeopen.org en ECONNREFUSED ; licences individuelles et effectifs NON vérifiés.

### Atlas des oppida / fortifications celtiques et enceintes protohistoriques (ArkeoGIS, AFEAF) — `fr_oppida_enceintes_atlas`

Priorité **2** · type inventaire+lidar · effort moyen

- **Classes** : `enceinte`, `eperon_barre`, `rempart`, `fortification`
- **Objets** : Oppida et enceintes fortifiées de l'âge du Fer (Scholtus, Bonaventure, Féliu, Pierrevelcin 2022 ; base AFEAF Hiriart, Féliu, Walter et al. 2021).
- **Effectif** : Non lu (ArkeOpen injoignable) ; à titre de recoupement : AC1 « Oppidum » 75 polygones, Wikidata oppidum 130, OSM fortification 402 + hill_fort 101.
- **Géométrie** : points
- **Précision** : Points de site (centre), à transformer en emprises de rempart ; typologie experte.
- **Inventaire** : https://arkeogis.org/liste-des-bases-de-donnees/ — format CSV ArkeoGIS ; licence : Par base, non vérifiée ; accès : sur demande
- **LiDAR** : IGN LiDAR HD (programme national) (https://www.data.gouv.fr/datasets/mnt-lidar-hd) — 0.5 m, 10 pts/m² ; produits : LAZ classé (COPC, LAZ 1.4, 11 classes), MNT 0,5 m, MNS 0,5 m, MNH 0,5 m ; années : acquisitions 2021-2025 (ex. dalle 0371-6389 volée le 27/09/2023, éditée le 14/10/2025) ; couverture : France métropolitaine + DROM hors Guyane visés d'ici 2026 ; le WFS de métadonnées IGNF_LIDAR-HD_METADONNEE:metadata recense 524 687 dalles de 1 km² le 29/10/2026 (date_edition jusqu'à 2025-10) ; trous constatés ce jour (aucune dalle MNT à Bibracte/Nièvre ni à Carnac/Morbihan, estompage blanc) ; zones ZICAD = nodata ; licence : Licence Ouverte / Open Licence v2.0 (Etalab) ; accès : téléchargement par dalle 1 km (GeoTIFF MNT/MNS/MNH via GetMap WMS-R LAMB93, URL par dalle dans le WFS de métadonnées ; nuages COPC LAZ sur data.geopf.fr/telechargement) + WMS/WMTS de visualisation
- **Indices publiés** : estompage du MNT LiDAR HD (hillshade monodirectionnel, « Relief du terrain HD ») [WMS | tuiles] https://data.geopf.fr/wms-r/wms?SERVICE=WMS&REQUEST=GetCapabilities (couche IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW, EPSG:3857 seulement) ; WMTS https://data.geopf.fr/wmts (même identifiant, PM_0_18) ; estompage du MNS et du MNH LiDAR HD [WMS | tuiles] https://data.geopf.fr/wms-r/wms (IGNF_LIDAR-HD_MNS_/MNH_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW) ; MNT LiDAR HD teinte hypsométrique (style « hypso ») [WMS] https://data.geopf.fr/wms-r/wms (IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93, style hypso) ; Plan IGN Lidar Terrain (fond cartographique dérivé) [tuiles] https://data.geopf.fr/wmts (PLANIGN.LIDAR.TERRAIN) ; estompage RGE ALTI (flux « Relief/Estompage » historique du Géoportail, pas LiDAR HD) [tuiles] https://data.geopf.fr/wmts (ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW, IGNF_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW) ; SVF / LD / SLRM / openness / VAT [non publiés : à calculer (generer_ld.py, planche_indices.py)]
- **Avec notre chaîne** : Croiser avec AC1 (polygones) et OSM ; segmenter les remparts sur LD/SVF (classe rempart existante) : la cible est la ligne de rempart, pas le point du site.
- **Apport** : Fortifications = cible prioritaire et classe candidate ; corpus national expert, objets de grande taille très lisibles au LiDAR (cf. image Étrun).
- **Risques** : Objets de plusieurs centaines de mètres : dépassent nos tuiles 648 px à 0,5 m (prévoir 1 m ou des tuiles plus grandes) ; licence non vérifiée.
- **Vérifié** : inventaire oui, LiDAR oui, licence non — Existence et auteurs des bases vérifiés sur la liste ArkeoGIS ; contenu non accessible ce jour.

### Inventaires LiDAR forestiers ONF / PCR / PNR (Haguenau, Haye, Val Suzon, Morvan-Bibracte…) — `fr_onf_pnr_inventaires_lidar`

Priorité **2** · type inventaire+lidar · effort moyen

- **Classes** : `tumulus`, `charbonniere`, `parcellaire`, `talus_fosse`, `chemin_creux`, `ferrier`, `extraction`, `enceinte`
- **Objets** : Anomalies topographiques vectorisées par les programmes LiDAR forestiers (ONF maître d'ouvrage, SRA, universités) : tumulus, parcellaires antiques, charbonnières, voies, enclos.
- **Effectif** : Non publiés en open data (exemples : Haguenau tumulus LiDAR ONF 2024 sur ArkeoGIS ; LiDAR ONF Val Suzon 2013 et Haye 2007 « anomalies vectorisées dans un SIG » selon les publications ; Morvan : LiDAR ~50 km² autour du Mont Beuvray, coopération PNR du Morvan / CNRS).
- **Géométrie** : mixte
- **Précision** : Digitalisation experte sur LiDAR (métrique) ; souvent exhaustive sur l'emprise du levé.
- **Inventaire** : https://www.ventsdumorvan.org/pdfs/pdfs/vdm-0751.pdf — format SIG des porteurs de projet ; licence : non ouverte (accord au cas par cas) ; accès : sur demande
- **LiDAR** : IGN LiDAR HD (programme national) (https://www.data.gouv.fr/datasets/mnt-lidar-hd) — 0.5 m, 10 pts/m² ; produits : LAZ classé (COPC, LAZ 1.4, 11 classes), MNT 0,5 m, MNS 0,5 m, MNH 0,5 m ; années : acquisitions 2021-2025 (ex. dalle 0371-6389 volée le 27/09/2023, éditée le 14/10/2025) ; couverture : France métropolitaine + DROM hors Guyane visés d'ici 2026 ; le WFS de métadonnées IGNF_LIDAR-HD_METADONNEE:metadata recense 524 687 dalles de 1 km² le 29/10/2026 (date_edition jusqu'à 2025-10) ; trous constatés ce jour (aucune dalle MNT à Bibracte/Nièvre ni à Carnac/Morbihan, estompage blanc) ; zones ZICAD = nodata ; licence : Licence Ouverte / Open Licence v2.0 (Etalab) ; accès : téléchargement par dalle 1 km (GeoTIFF MNT/MNS/MNH via GetMap WMS-R LAMB93, URL par dalle dans le WFS de métadonnées ; nuages COPC LAZ sur data.geopf.fr/telechargement) + WMS/WMTS de visualisation
- **Indices publiés** : estompage du MNT LiDAR HD (hillshade monodirectionnel, « Relief du terrain HD ») [WMS | tuiles] https://data.geopf.fr/wms-r/wms?SERVICE=WMS&REQUEST=GetCapabilities (couche IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW, EPSG:3857 seulement) ; WMTS https://data.geopf.fr/wmts (même identifiant, PM_0_18) ; estompage du MNS et du MNH LiDAR HD [WMS | tuiles] https://data.geopf.fr/wms-r/wms (IGNF_LIDAR-HD_MNS_/MNH_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW) ; MNT LiDAR HD teinte hypsométrique (style « hypso ») [WMS] https://data.geopf.fr/wms-r/wms (IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93, style hypso) ; Plan IGN Lidar Terrain (fond cartographique dérivé) [tuiles] https://data.geopf.fr/wmts (PLANIGN.LIDAR.TERRAIN) ; estompage RGE ALTI (flux « Relief/Estompage » historique du Géoportail, pas LiDAR HD) [tuiles] https://data.geopf.fr/wmts (ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW, IGNF_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW) ; SVF / LD / SLRM / openness / VAT [non publiés : à calculer (generer_ld.py, planche_indices.py)]
- **Avec notre chaîne** : Démarche déjà rodée chez nous (zones ONF Haye, Fontainebleau, Vimy livrées par les archéologues) : convention ou accord écrit couvrant l'entraînement et la diffusion du modèle, puis /audit-dataset et /prepare-zone-training sur LiDAR HD.
- **Apport** : Annotations les plus proches de notre besoin (faites SUR le LiDAR, exhaustives par zone) ; c'est la filière qui alimente déjà le projet.
- **Risques** : Accord nécessaire pour chaque jeu ; LiDAR ONF ancien (2007-2013) ≠ LiDAR HD : vérifier l'alignement (verif_alignement_ld) avant d'utiliser les tracés.
- **Vérifié** : inventaire non, LiDAR oui, licence non — Existence des programmes vue dans les publications (HAL INRAE Haye/Val Suzon, Vents du Morvan) et la liste ArkeoGIS ; aucune donnée ONF/PNR ouverte trouvée ; le site MSH Dijon « Acquisitions LiDAR » (projet de détection des charbonnières en Côte-d'Or) répondait 503.

### Ferriers et minières — TerriFer (Bourgogne-Franche-Comté) et bases d'archéométallurgie — `fr_ferriers_terrifer`

Priorité **2** · type inventaire+lidar · effort élevé · Bourgogne-Franche-Comté, Lorraine

- **Classes** : `ferrier`, `extraction`, `charbonniere`
- **Objets** : Ateliers de réduction du fer (amas de scories), extractions minières, charbonnières associées.
- **Effectif** : « plus de 5 000 ateliers connus » en BFC (offre de thèse TerriFer, 2022) ; bases ArkeoGIS Disser (archéométallurgie du fer en Lorraine ; ouvrages miniers en France) : effectifs non lus.
- **Géométrie** : points
- **Précision** : Inventaires de prospection pédestre, souvent au point GPS ; TerriFer prévoit un catalogue d'anomalies LiDAR typiques de la métallurgie et un SIG archéométallurgique.
- **Inventaire** : https://www.gmpca.fr/images/GMPCA/doc/2022-Annonce-DoctoratTerriFer.pdf — format SIG de recherche (non publié) ; licence : non ouverte ; accès : sur demande
- **LiDAR** : IGN LiDAR HD (programme national) (https://www.data.gouv.fr/datasets/mnt-lidar-hd) — 0.5 m, 10 pts/m² ; produits : LAZ classé (COPC, LAZ 1.4, 11 classes), MNT 0,5 m, MNS 0,5 m, MNH 0,5 m ; années : acquisitions 2021-2025 (ex. dalle 0371-6389 volée le 27/09/2023, éditée le 14/10/2025) ; couverture : France métropolitaine + DROM hors Guyane visés d'ici 2026 ; le WFS de métadonnées IGNF_LIDAR-HD_METADONNEE:metadata recense 524 687 dalles de 1 km² le 29/10/2026 (date_edition jusqu'à 2025-10) ; trous constatés ce jour (aucune dalle MNT à Bibracte/Nièvre ni à Carnac/Morbihan, estompage blanc) ; zones ZICAD = nodata ; licence : Licence Ouverte / Open Licence v2.0 (Etalab) ; accès : téléchargement par dalle 1 km (GeoTIFF MNT/MNS/MNH via GetMap WMS-R LAMB93, URL par dalle dans le WFS de métadonnées ; nuages COPC LAZ sur data.geopf.fr/telechargement) + WMS/WMTS de visualisation
- **Indices publiés** : estompage du MNT LiDAR HD (hillshade monodirectionnel, « Relief du terrain HD ») [WMS | tuiles] https://data.geopf.fr/wms-r/wms?SERVICE=WMS&REQUEST=GetCapabilities (couche IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW, EPSG:3857 seulement) ; WMTS https://data.geopf.fr/wmts (même identifiant, PM_0_18) ; estompage du MNS et du MNH LiDAR HD [WMS | tuiles] https://data.geopf.fr/wms-r/wms (IGNF_LIDAR-HD_MNS_/MNH_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW) ; MNT LiDAR HD teinte hypsométrique (style « hypso ») [WMS] https://data.geopf.fr/wms-r/wms (IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93, style hypso) ; Plan IGN Lidar Terrain (fond cartographique dérivé) [tuiles] https://data.geopf.fr/wmts (PLANIGN.LIDAR.TERRAIN) ; estompage RGE ALTI (flux « Relief/Estompage » historique du Géoportail, pas LiDAR HD) [tuiles] https://data.geopf.fr/wmts (ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW, IGNF_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW) ; SVF / LD / SLRM / openness / VAT [non publiés : à calculer (generer_ld.py, planche_indices.py)]
- **Avec notre chaîne** : Contacter les porteurs (ArteHis UMR 6298, IRAMAT-LMC UMR 7065) pour un accord ; recalage des points sur LiDAR HD ; classe nouvelle ferrier à créer (candidate).
- **Apport** : Seule piste sérieuse pour la classe candidate ferrier (et minières), avec un effectif potentiel de plusieurs milliers.
- **Risques** : Données de recherche non publiées ; ferriers peu saillants (buttes basses, confusion avec charbonnières/tas) ; dépendance à un projet en cours.
- **Vérifié** : inventaire oui, LiDAR oui, licence non — PDF de l'offre de thèse TerriFer lu (texte extrait) ; bases Disser vues dans la liste ArkeoGIS ; aucune donnée ouverte de ferriers trouvée (Montagne Noire, Puisaye, Morvan).

### Atlas des patrimoines et zones de présomption de prescription archéologique (ZPPA) — `fr_atlas_patrimoines_zppa`

Priorité **3** · type inventaire_seul · effort faible

- **Objets** : Couches patrimoniales du ministère (MH, abords, sites patrimoniaux) et ZPPA = zonages préfectoraux (art. L522-5) où les travaux sont présumés faire l'objet de prescriptions, sans typologie d'objet.
- **Effectif** : ZPPA : par département/région (ex. DDTM de l'Eure, ZPPA Centre-Val de Loire 2025 publiée en WFS sur data.geopf.fr) ; pas de compte national.
- **Géométrie** : polygones
- **Précision** : Zones larges, non typées, pouvant inclure des secteurs « à fort potentiel » sans vestige avéré : inutilisables comme annotations.
- **Inventaire** : http://atlas.patrimoines.culture.fr/atlas/trunk/ — format WMS/WFS par DDT(M) (geo-ide) et data.geopf.fr ; Atlas en maintenance ; licence : Licence Ouverte (jeux ZPPA data.gouv.fr, ex. DDTM 27) ; accès : WFS/WMS
- **LiDAR** : IGN LiDAR HD (programme national) (https://www.data.gouv.fr/datasets/mnt-lidar-hd) — 0.5 m, 10 pts/m² ; produits : LAZ classé (COPC, LAZ 1.4, 11 classes), MNT 0,5 m, MNS 0,5 m, MNH 0,5 m ; années : acquisitions 2021-2025 (ex. dalle 0371-6389 volée le 27/09/2023, éditée le 14/10/2025) ; couverture : France métropolitaine + DROM hors Guyane visés d'ici 2026 ; le WFS de métadonnées IGNF_LIDAR-HD_METADONNEE:metadata recense 524 687 dalles de 1 km² le 29/10/2026 (date_edition jusqu'à 2025-10) ; trous constatés ce jour (aucune dalle MNT à Bibracte/Nièvre ni à Carnac/Morbihan, estompage blanc) ; zones ZICAD = nodata ; licence : Licence Ouverte / Open Licence v2.0 (Etalab) ; accès : téléchargement par dalle 1 km (GeoTIFF MNT/MNS/MNH via GetMap WMS-R LAMB93, URL par dalle dans le WFS de métadonnées ; nuages COPC LAZ sur data.geopf.fr/telechargement) + WMS/WMTS de visualisation
- **Indices publiés** : estompage du MNT LiDAR HD (hillshade monodirectionnel, « Relief du terrain HD ») [WMS | tuiles] https://data.geopf.fr/wms-r/wms?SERVICE=WMS&REQUEST=GetCapabilities (couche IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW, EPSG:3857 seulement) ; WMTS https://data.geopf.fr/wmts (même identifiant, PM_0_18) ; estompage du MNS et du MNH LiDAR HD [WMS | tuiles] https://data.geopf.fr/wms-r/wms (IGNF_LIDAR-HD_MNS_/MNH_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW) ; MNT LiDAR HD teinte hypsométrique (style « hypso ») [WMS] https://data.geopf.fr/wms-r/wms (IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93, style hypso) ; Plan IGN Lidar Terrain (fond cartographique dérivé) [tuiles] https://data.geopf.fr/wmts (PLANIGN.LIDAR.TERRAIN) ; estompage RGE ALTI (flux « Relief/Estompage » historique du Géoportail, pas LiDAR HD) [tuiles] https://data.geopf.fr/wmts (ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW, IGNF_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW) ; SVF / LD / SLRM / openness / VAT [non publiés : à calculer (generer_ld.py, planche_indices.py)]
- **Avec notre chaîne** : Usage indirect seulement : masque d'exclusion pour tirer des tuiles négatives (éviter de prendre comme « fond » une zone archéologique connue), ou priorisation de prospection.
- **Apport** : Aide au tirage des négatifs et à la sélection de zones de test ; pas de classes.
- **Risques** : L'Atlas répond 503 « service en maintenance » le 29/10/2026 et renvoie vers le Géoportail de l'Urbanisme ; pas de WFS public trouvé pour ses couches ; ZPPA dispersées et parfois anciennes (DDTM 27 : 2022).
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — Atlas testé par curl (503 maintenance) ; fiche data.gouv ZPPA DDTM 27 lue (WMS/WFS geo-ide, Atom, lov2) ; couche zppa_cvl_executoire_2025 vue dans le GetCapabilities WFS data.geopf.fr (contenu non téléchargé).

### Wikidata — tumulus, mottes, oppida, mégalithes localisés en France — `fr_wikidata_sites`

Priorité **3** · type inventaire_seul · effort moyen

- **Classes** : `tumulus`, `motte`, `dolmen`, `menhir`, `megalithe`, `eperon_barre`, `fortification`
- **Objets** : Éléments avec P31/P279* d'une classe archéologique, P17=France, coordonnées P625.
- **Effectif** : SPARQL 29/10/2026 : dolmen (Q101659) 1 614, menhir (Q193475) 889, tumulus (Q34023) 176 (dont 134 avec un identifiant Mérimée P380), motte castrale (Q92062) 174, allée couverte (Q1428504) 153, oppidum (Q192601) 130, colline fortifiée (Q744099) 59, éperon barré (Q92086) 4
- **Géométrie** : points
- **Précision** : Coordonnées héritées de Wikipédia/Mérimée, souvent approximatives : « tumulus de Bussy-le-Château » est placé ~16 km à l'ouest du polygone AC1 du même monument.
- **Inventaire** : https://query.wikidata.org/ — format SPARQL (JSON/CSV) ; licence : CC0 1.0 ; accès : API
- **LiDAR** : IGN LiDAR HD (programme national) (https://www.data.gouv.fr/datasets/mnt-lidar-hd) — 0.5 m, 10 pts/m² ; produits : LAZ classé (COPC, LAZ 1.4, 11 classes), MNT 0,5 m, MNS 0,5 m, MNH 0,5 m ; années : acquisitions 2021-2025 (ex. dalle 0371-6389 volée le 27/09/2023, éditée le 14/10/2025) ; couverture : France métropolitaine + DROM hors Guyane visés d'ici 2026 ; le WFS de métadonnées IGNF_LIDAR-HD_METADONNEE:metadata recense 524 687 dalles de 1 km² le 29/10/2026 (date_edition jusqu'à 2025-10) ; trous constatés ce jour (aucune dalle MNT à Bibracte/Nièvre ni à Carnac/Morbihan, estompage blanc) ; zones ZICAD = nodata ; licence : Licence Ouverte / Open Licence v2.0 (Etalab) ; accès : téléchargement par dalle 1 km (GeoTIFF MNT/MNS/MNH via GetMap WMS-R LAMB93, URL par dalle dans le WFS de métadonnées ; nuages COPC LAZ sur data.geopf.fr/telechargement) + WMS/WMTS de visualisation
- **Indices publiés** : estompage du MNT LiDAR HD (hillshade monodirectionnel, « Relief du terrain HD ») [WMS | tuiles] https://data.geopf.fr/wms-r/wms?SERVICE=WMS&REQUEST=GetCapabilities (couche IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW, EPSG:3857 seulement) ; WMTS https://data.geopf.fr/wmts (même identifiant, PM_0_18) ; estompage du MNS et du MNH LiDAR HD [WMS | tuiles] https://data.geopf.fr/wms-r/wms (IGNF_LIDAR-HD_MNS_/MNH_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW) ; MNT LiDAR HD teinte hypsométrique (style « hypso ») [WMS] https://data.geopf.fr/wms-r/wms (IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93, style hypso) ; Plan IGN Lidar Terrain (fond cartographique dérivé) [tuiles] https://data.geopf.fr/wmts (PLANIGN.LIDAR.TERRAIN) ; estompage RGE ALTI (flux « Relief/Estompage » historique du Géoportail, pas LiDAR HD) [tuiles] https://data.geopf.fr/wmts (ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW, IGNF_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW) ; SVF / LD / SLRM / openness / VAT [non publiés : à calculer (generer_ld.py, planche_indices.py)]
- **Avec notre chaîne** : Sert surtout de table de correspondance (P380 Mérimée) et de complément de noms ; chaque point doit être recalé humainement.
- **Apport** : Licence la plus libre ; utile pour croiser et dédoublonner Mérimée/OSM.
- **Risques** : Effectifs faibles pour les classes en relief ; localisation non fiable ; recouvre largement Mérimée.
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — QIDs vérifiés par wbsearchentities puis comptes SPARQL sur query.wikidata.org ; écart Bussy-le-Château mesuré contre AC1.

### Mottes castrales et maisons fortes — pas de base nationale ouverte (agrégat AC1 / Mérimée / Wikidata / OSM / inventaires régionaux) — `fr_castellologie_mottes`

Priorité **3** · type inventaire+lidar · effort élevé

- **Classes** : `motte`, `enceinte`, `douve`, `fortification`
- **Objets** : Mottes castrales, enceintes, plates-formes fossoyées.
- **Effectif** : AC1 « Motte/motte » 134 polygones (dont toponymes) ; Mérimée dénomination « motte » 19 ; Wikidata motte castrale 174 ; OSM fortification_type=motte 37 + castle_type=motte 4 ; dossiers d'inventaire régionaux (Gertrude Pays de la Loire « mottes castrales de l'aire d'étude rivière Mayenne », patrimoine.bzh) en PDF.
- **Géométrie** : mixte
- **Précision** : Bonne pour AC1, variable ailleurs ; aucune base castellologique nationale téléchargeable trouvée.
- **Inventaire** : https://gertrude.paysdelaloire.fr/dossier/pdf/ecc2243f-b56b-4e94-9f80-729e9e888587/les-mottes-castrales-de-l-aire-d-etude-riviere-mayenne.pdf — format PDF (dossiers) + sources ci-dessus ; licence : selon la source (LO pour AC1/Mérimée, CC0 Wikidata, ODbL OSM, dossiers d'inventaire non vérifiés) ; accès : téléchargement
- **LiDAR** : IGN LiDAR HD (programme national) (https://www.data.gouv.fr/datasets/mnt-lidar-hd) — 0.5 m, 10 pts/m² ; produits : LAZ classé (COPC, LAZ 1.4, 11 classes), MNT 0,5 m, MNS 0,5 m, MNH 0,5 m ; années : acquisitions 2021-2025 (ex. dalle 0371-6389 volée le 27/09/2023, éditée le 14/10/2025) ; couverture : France métropolitaine + DROM hors Guyane visés d'ici 2026 ; le WFS de métadonnées IGNF_LIDAR-HD_METADONNEE:metadata recense 524 687 dalles de 1 km² le 29/10/2026 (date_edition jusqu'à 2025-10) ; trous constatés ce jour (aucune dalle MNT à Bibracte/Nièvre ni à Carnac/Morbihan, estompage blanc) ; zones ZICAD = nodata ; licence : Licence Ouverte / Open Licence v2.0 (Etalab) ; accès : téléchargement par dalle 1 km (GeoTIFF MNT/MNS/MNH via GetMap WMS-R LAMB93, URL par dalle dans le WFS de métadonnées ; nuages COPC LAZ sur data.geopf.fr/telechargement) + WMS/WMTS de visualisation
- **Indices publiés** : estompage du MNT LiDAR HD (hillshade monodirectionnel, « Relief du terrain HD ») [WMS | tuiles] https://data.geopf.fr/wms-r/wms?SERVICE=WMS&REQUEST=GetCapabilities (couche IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW, EPSG:3857 seulement) ; WMTS https://data.geopf.fr/wmts (même identifiant, PM_0_18) ; estompage du MNS et du MNH LiDAR HD [WMS | tuiles] https://data.geopf.fr/wms-r/wms (IGNF_LIDAR-HD_MNS_/MNH_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW) ; MNT LiDAR HD teinte hypsométrique (style « hypso ») [WMS] https://data.geopf.fr/wms-r/wms (IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93, style hypso) ; Plan IGN Lidar Terrain (fond cartographique dérivé) [tuiles] https://data.geopf.fr/wmts (PLANIGN.LIDAR.TERRAIN) ; estompage RGE ALTI (flux « Relief/Estompage » historique du Géoportail, pas LiDAR HD) [tuiles] https://data.geopf.fr/wmts (ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW, IGNF_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW) ; SVF / LD / SLRM / openness / VAT [non publiés : à calculer (generer_ld.py, planche_indices.py)]
- **Avec notre chaîne** : Fusionner et dédoublonner les sources, recaler chaque motte, segmenter (motte + fossé) ; quelques centaines d'objets au mieux.
- **Apport** : La classe motte existe déjà dans la taxonomie mais n'a pas de corpus ; ces sources suffisent pour un jeu d'évaluation.
- **Risques** : Effectifs faibles et dispersés ; confusion toponymique (« La Motte ») ; pas de base Normandie/Bourgogne ouverte trouvée.
- **Vérifié** : inventaire oui, LiDAR oui, licence non — Comptes AC1/Mérimée/Wikidata/OSM mesurés ce jour ; recherche web d'une base castellologique nationale ou régionale ouverte : aucune trouvée (non-existence non prouvée).

### Guyot et al. 2018/2021 — détection/segmentation des tumulus et mégalithes du Morbihan (Mask R-CNN) — `fr_guyot_morbihan_tumulus_ml`

Priorité **3** · type jeu_annote_ml · effort moyen · Bretagne (sud Morbihan, Carnac–Rhuys)

- **Classes** : `tumulus`, `megalithe`, `motte`, `eperon_barre`, `moulin`
- **Objets** : 195 polygones du référentiel du SRA Bretagne : 176 structures funéraires néolithiques, 10 protohistoriques, 1 motte, 3 enceintes de promontoire, 5 moulins ruinés ; 150 tuiles eMSTP 512 px.
- **Effectif** : 195 polygones (une seule classe « structure archéologique » à l'entraînement)
- **Géométrie** : polygones
- **Précision** : Polygones experts SRA sur MNT 0,5 m (LiDAR Optech Titan 2016, 14 pts/m²).
- **Inventaire** : https://journal.caa-international.org/articles/10.5334/jcaa.64 — format article CC-BY ; données non diffusées ; licence : Article CC BY 4.0 ; annotations : aucune déclaration de disponibilité ; accès : non ouvert
- **LiDAR** : IGN LiDAR HD (programme national) (https://www.data.gouv.fr/datasets/mnt-lidar-hd) — 0.5 m, 10 pts/m² ; produits : LAZ classé (COPC, LAZ 1.4, 11 classes), MNT 0,5 m, MNS 0,5 m, MNH 0,5 m ; années : acquisitions 2021-2025 (ex. dalle 0371-6389 volée le 27/09/2023, éditée le 14/10/2025) ; couverture : LiDAR du papier (2016) non ouvert ; LiDAR HD ABSENT à Carnac le 29/10/2026 (GetMap blanc, 0 dalle au WFS de métadonnées) — France métropolitaine + DROM hors Guyane visés d'ici 2026 ; le WFS de métadonnées IGNF_LIDAR-HD_METADONNEE:metadata recense 524 687 dalles de 1 km² le 29/10/2026 (date_edition jusqu'à 2025-10) ; trous constatés ce jour (aucune dalle MNT à Bibracte/Nièvre ni à Carnac/Morbihan, estompage blanc) ; zones ZICAD = nodata ; licence : Licence Ouverte / Open Licence v2.0 (Etalab) ; accès : téléchargement par dalle 1 km (GeoTIFF MNT/MNS/MNH via GetMap WMS-R LAMB93, URL par dalle dans le WFS de métadonnées ; nuages COPC LAZ sur data.geopf.fr/telechargement) + WMS/WMTS de visualisation
- **Indices publiés** : estompage du MNT LiDAR HD (hillshade monodirectionnel, « Relief du terrain HD ») [WMS | tuiles] https://data.geopf.fr/wms-r/wms?SERVICE=WMS&REQUEST=GetCapabilities (couche IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW, EPSG:3857 seulement) ; WMTS https://data.geopf.fr/wmts (même identifiant, PM_0_18) ; estompage du MNS et du MNH LiDAR HD [WMS | tuiles] https://data.geopf.fr/wms-r/wms (IGNF_LIDAR-HD_MNS_/MNH_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW) ; MNT LiDAR HD teinte hypsométrique (style « hypso ») [WMS] https://data.geopf.fr/wms-r/wms (IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93, style hypso) ; Plan IGN Lidar Terrain (fond cartographique dérivé) [tuiles] https://data.geopf.fr/wmts (PLANIGN.LIDAR.TERRAIN) ; estompage RGE ALTI (flux « Relief/Estompage » historique du Géoportail, pas LiDAR HD) [tuiles] https://data.geopf.fr/wmts (ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW, IGNF_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW) ; SVF / LD / SLRM / openness / VAT [non publiés : à calculer (generer_ld.py, planche_indices.py)]
- **Avec notre chaîne** : Demander aux auteurs (Univ. Rennes 2, LETG) l'accès aux polygones ou passer par le SRA Bretagne ; attendre la publication LiDAR HD sur le Morbihan.
- **Apport** : Précédent ML français le plus proche de notre classe tumulus ; montre l'intérêt d'une classe unique « tertre » sur cette région.
- **Risques** : Annotations non publiées ; petit effectif ; zone non encore couverte par LiDAR HD.
- **Précédents ML** : Guyot, Lennon, Lorho, Hubert-Moy 2021, JCAA 4(1) : https://journal.caa-international.org/articles/10.5334/jcaa.64 ; Guyot, Hubert-Moy, Lorho 2018, Remote Sensing 10(2):225 (Random Forest) : https://mdpi.com/2072-4292/10/2/225/xml
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — Article lu (zone, LiDAR, effectifs, licence CC BY, absence de déclaration de données) ; figure 1 téléchargée (CC BY).

![Classification / détection / segmentation d'une structure archéologique (tumulus du Moustoir, Carnac) sur visualisation LiDAR — figure 1 de Guyot et al. 2021](images/fr_guyot_morbihan_tumulus_ml_1.png)

*Classification / détection / segmentation d'une structure archéologique (tumulus du Moustoir, Carnac) sur visualisation LiDAR — figure 1 de Guyot et al. 2021* — Guyot, Lennon, Lorho, Hubert-Moy 2021, Journal of Computer Applications in Archaeology, CC BY 4.0 (https://storage.googleapis.com/jnl-up-j-jcaa-files/journals/1/articles/64/submission/proof/64-10-1426-1-17-20210203.png)

### Inventaire du patrimoine culturel de Bretagne (patrimoine.bzh / Région Bretagne) et autres inventaires régionaux (Gertrude) — `fr_inventaire_bretagne_patrimoine`

Priorité **3** · type inventaire_seul · effort moyen · Bretagne (et Pays de la Loire, Occitanie)

- **Classes** : `megalithe`, `tumulus`, `motte`, `amenagement_militaire`
- **Objets** : Édifices et objets étudiés par le service de l'Inventaire depuis 1997 (dossiers selon la méthode de l'Inventaire général), y compris mégalithes, mottes et l'opération en cours sur les héritages militaires (bunkers du Mur de l'Atlantique).
- **Effectif** : Non mesuré (WFS en erreur 502).
- **Géométrie** : points
- **Précision** : « entités points et centroïdes de polygones » (fiche data.gouv) ; dossiers PDF détaillés.
- **Inventaire** : https://www.data.gouv.fr/datasets/inventaire-du-patrimoine-architectural-breton-2 — format WMS/WFS ows.region-bretagne.fr (rb:etude_patrimoine_architecture) ; licence : Licence Ouverte v2.0 ; accès : WFS/WMS
- **LiDAR** : IGN LiDAR HD (programme national) (https://www.data.gouv.fr/datasets/mnt-lidar-hd) — 0.5 m, 10 pts/m² ; produits : LAZ classé (COPC, LAZ 1.4, 11 classes), MNT 0,5 m, MNS 0,5 m, MNH 0,5 m ; années : acquisitions 2021-2025 (ex. dalle 0371-6389 volée le 27/09/2023, éditée le 14/10/2025) ; couverture : France métropolitaine + DROM hors Guyane visés d'ici 2026 ; le WFS de métadonnées IGNF_LIDAR-HD_METADONNEE:metadata recense 524 687 dalles de 1 km² le 29/10/2026 (date_edition jusqu'à 2025-10) ; trous constatés ce jour (aucune dalle MNT à Bibracte/Nièvre ni à Carnac/Morbihan, estompage blanc) ; zones ZICAD = nodata ; licence : Licence Ouverte / Open Licence v2.0 (Etalab) ; accès : téléchargement par dalle 1 km (GeoTIFF MNT/MNS/MNH via GetMap WMS-R LAMB93, URL par dalle dans le WFS de métadonnées ; nuages COPC LAZ sur data.geopf.fr/telechargement) + WMS/WMTS de visualisation
- **Indices publiés** : estompage du MNT LiDAR HD (hillshade monodirectionnel, « Relief du terrain HD ») [WMS | tuiles] https://data.geopf.fr/wms-r/wms?SERVICE=WMS&REQUEST=GetCapabilities (couche IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW, EPSG:3857 seulement) ; WMTS https://data.geopf.fr/wmts (même identifiant, PM_0_18) ; estompage du MNS et du MNH LiDAR HD [WMS | tuiles] https://data.geopf.fr/wms-r/wms (IGNF_LIDAR-HD_MNS_/MNH_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW) ; MNT LiDAR HD teinte hypsométrique (style « hypso ») [WMS] https://data.geopf.fr/wms-r/wms (IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93, style hypso) ; Plan IGN Lidar Terrain (fond cartographique dérivé) [tuiles] https://data.geopf.fr/wmts (PLANIGN.LIDAR.TERRAIN) ; estompage RGE ALTI (flux « Relief/Estompage » historique du Géoportail, pas LiDAR HD) [tuiles] https://data.geopf.fr/wmts (ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW, IGNF_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW) ; SVF / LD / SLRM / openness / VAT [non publiés : à calculer (generer_ld.py, planche_indices.py)]
- **Avec notre chaîne** : Relancer le WFS plus tard, filtrer par dénomination, recalage humain.
- **Apport** : Licence ouverte et typologie de l'Inventaire général ; Bretagne riche en mégalithes et tumulus.
- **Risques** : Centrées sur le bâti ; WFS en 502 le 29/10/2026 ; fiche data.gouv non mise à jour depuis 2016 ; les autres régions (Occitanie) publient surtout des objets mobiliers.
- **Vérifié** : inventaire non, LiDAR oui, licence oui — Fiche data.gouv lue (lov2, points/centroïdes, services) ; WFS interrogé à plusieurs reprises : 502 Bad Gateway ; contenu non vérifié.

### Bases de mégalithes d'amateurs (T4T35, The Megalithic Portal) — `fr_megalithes_bases_privees`

Priorité **3** · type inventaire_seul · effort élevé

- **Classes** : `dolmen`, `menhir`, `megalithe`, `tumulus`
- **Objets** : Fiches par site (photos, localisation GPS) de dolmens, menhirs, tumulus.
- **Effectif** : Non publié (fiches numérotées NumSite > 23 000 sur T4T35).
- **Géométrie** : points
- **Précision** : GPS d'amateurs, généralement bon pour les mégalithes debout.
- **Inventaire** : http://www.t4t35.fr/ — format pages web ; KML membres (Megalithic Portal, d'après un guide de 2011) ; licence : T4T35 : « © Moi Même », aucune licence ; Megalithic Portal : pas de licence de base trouvée, téléchargements complets réservés aux membres (2011) ; accès : non ouvert
- **LiDAR** : IGN LiDAR HD (programme national) (https://www.data.gouv.fr/datasets/mnt-lidar-hd) — 0.5 m, 10 pts/m² ; produits : LAZ classé (COPC, LAZ 1.4, 11 classes), MNT 0,5 m, MNS 0,5 m, MNH 0,5 m ; années : acquisitions 2021-2025 (ex. dalle 0371-6389 volée le 27/09/2023, éditée le 14/10/2025) ; couverture : France métropolitaine + DROM hors Guyane visés d'ici 2026 ; le WFS de métadonnées IGNF_LIDAR-HD_METADONNEE:metadata recense 524 687 dalles de 1 km² le 29/10/2026 (date_edition jusqu'à 2025-10) ; trous constatés ce jour (aucune dalle MNT à Bibracte/Nièvre ni à Carnac/Morbihan, estompage blanc) ; zones ZICAD = nodata ; licence : Licence Ouverte / Open Licence v2.0 (Etalab) ; accès : téléchargement par dalle 1 km (GeoTIFF MNT/MNS/MNH via GetMap WMS-R LAMB93, URL par dalle dans le WFS de métadonnées ; nuages COPC LAZ sur data.geopf.fr/telechargement) + WMS/WMTS de visualisation
- **Indices publiés** : estompage du MNT LiDAR HD (hillshade monodirectionnel, « Relief du terrain HD ») [WMS | tuiles] https://data.geopf.fr/wms-r/wms?SERVICE=WMS&REQUEST=GetCapabilities (couche IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW, EPSG:3857 seulement) ; WMTS https://data.geopf.fr/wmts (même identifiant, PM_0_18) ; estompage du MNS et du MNH LiDAR HD [WMS | tuiles] https://data.geopf.fr/wms-r/wms (IGNF_LIDAR-HD_MNS_/MNH_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW) ; MNT LiDAR HD teinte hypsométrique (style « hypso ») [WMS] https://data.geopf.fr/wms-r/wms (IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93, style hypso) ; Plan IGN Lidar Terrain (fond cartographique dérivé) [tuiles] https://data.geopf.fr/wmts (PLANIGN.LIDAR.TERRAIN) ; estompage RGE ALTI (flux « Relief/Estompage » historique du Géoportail, pas LiDAR HD) [tuiles] https://data.geopf.fr/wmts (ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW, IGNF_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW) ; SVF / LD / SLRM / openness / VAT [non publiés : à calculer (generer_ld.py, planche_indices.py)]
- **Avec notre chaîne** : Ne pas aspirer ; demander un accord écrit si un besoin précis apparaît. OSM (6 104 mégalithes, ODbL) et Mérimée/AC1 couvrent la même cible légalement.
- **Apport** : Couverture fine des mégalithes bretons.
- **Risques** : Aucune licence = réutilisation interdite par défaut ; menhirs/dolmens peu visibles sur un MNT (objets fins, sursol filtré).
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — Accueil t4t35.fr lu (site personnel, version 2006, © Moi Même) ; page Mégalithes bloquée (ModSecurity 455) ; licence Megalithic Portal non trouvée (recherche web).

### Sites militaires WW1/WW2 (bunkers, Mur de l'Atlantique, cratères) — pas de base nationale ouverte — `fr_ww_bunkers_atlantikwall`

Priorité **3** · type inventaire_seul · effort moyen

- **Classes** : `amenagement_militaire`, `cratere`, `tranchees_et_boyaux`, `abri`
- **Objets** : Bunkers et casemates (OSM), inventaires régionaux en cours (Bretagne : opération « héritages militaires »), archives du SHD.
- **Effectif** : OSM : military=bunker 9 018, building=bunker 8 221, bunker_type=pillbox 811, historic=bomb_crater 260 ; aucune base Mur de l'Atlantique ou Maginot ouverte trouvée.
- **Géométrie** : mixte
- **Précision** : OSM : bâtiments souvent digitalisés (4 116 voies) ; bunkers bétonnés = sursol, peu lisibles sur MNT.
- **Inventaire** : https://taginfo.geofabrik.de/europe:france/ — format OSM ; licence : ODbL ; accès : téléchargement
- **LiDAR** : IGN LiDAR HD (programme national) (https://www.data.gouv.fr/datasets/mnt-lidar-hd) — 0.5 m, 10 pts/m² ; produits : LAZ classé (COPC, LAZ 1.4, 11 classes), MNT 0,5 m, MNS 0,5 m, MNH 0,5 m ; années : acquisitions 2021-2025 (ex. dalle 0371-6389 volée le 27/09/2023, éditée le 14/10/2025) ; couverture : France métropolitaine + DROM hors Guyane visés d'ici 2026 ; le WFS de métadonnées IGNF_LIDAR-HD_METADONNEE:metadata recense 524 687 dalles de 1 km² le 29/10/2026 (date_edition jusqu'à 2025-10) ; trous constatés ce jour (aucune dalle MNT à Bibracte/Nièvre ni à Carnac/Morbihan, estompage blanc) ; zones ZICAD = nodata ; licence : Licence Ouverte / Open Licence v2.0 (Etalab) ; accès : téléchargement par dalle 1 km (GeoTIFF MNT/MNS/MNH via GetMap WMS-R LAMB93, URL par dalle dans le WFS de métadonnées ; nuages COPC LAZ sur data.geopf.fr/telechargement) + WMS/WMTS de visualisation
- **Indices publiés** : estompage du MNT LiDAR HD (hillshade monodirectionnel, « Relief du terrain HD ») [WMS | tuiles] https://data.geopf.fr/wms-r/wms?SERVICE=WMS&REQUEST=GetCapabilities (couche IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW, EPSG:3857 seulement) ; WMTS https://data.geopf.fr/wmts (même identifiant, PM_0_18) ; estompage du MNS et du MNH LiDAR HD [WMS | tuiles] https://data.geopf.fr/wms-r/wms (IGNF_LIDAR-HD_MNS_/MNH_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW) ; MNT LiDAR HD teinte hypsométrique (style « hypso ») [WMS] https://data.geopf.fr/wms-r/wms (IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93, style hypso) ; Plan IGN Lidar Terrain (fond cartographique dérivé) [tuiles] https://data.geopf.fr/wmts (PLANIGN.LIDAR.TERRAIN) ; estompage RGE ALTI (flux « Relief/Estompage » historique du Géoportail, pas LiDAR HD) [tuiles] https://data.geopf.fr/wmts (ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW, IGNF_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW) ; SVF / LD / SLRM / openness / VAT [non publiés : à calculer (generer_ld.py, planche_indices.py)]
- **Avec notre chaîne** : Renfort éventuel d'amenagement_militaire ; cratères et tranchées déjà couverts par nos zones Verdun/Vimy.
- **Apport** : Gisement de négatifs/positifs pour amenagement_militaire.
- **Risques** : Classe déjà bien couverte ; ODbL ; bunkers en béton = classés bâtiments/sursol dans le LiDAR HD.
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — Comptes taginfo ; recherche web d'inventaires ouverts Atlantikwall/Maginot : seulement des dossiers PDF (patrimoine.bzh) et archives SHD.

### Inrap — localisation d'une sélection d'opérations de fouille préventive — `fr_inrap_fouilles`

Priorité **3** · type inventaire_seul · effort faible

- **Objets** : Points (Lambert 93) d'opérations de fouille avec périodes et thèmes.
- **Effectif** : 625 opérations (CSV de 117 ko)
- **Géométrie** : points
- **Précision** : Point de l'opération ; vestiges enfouis et généralement détruits par l'aménagement : rien de visible au LiDAR.
- **Inventaire** : https://www.data.gouv.fr/datasets/localisation-des-sites-de-fouille-archeologiques-de-l-inrap-576210 — format CSV ; licence : Licence Ouverte (fr-lo) ; accès : téléchargement
- **LiDAR** : IGN LiDAR HD (programme national) (https://www.data.gouv.fr/datasets/mnt-lidar-hd) — 0.5 m, 10 pts/m² ; produits : LAZ classé (COPC, LAZ 1.4, 11 classes), MNT 0,5 m, MNS 0,5 m, MNH 0,5 m ; années : acquisitions 2021-2025 (ex. dalle 0371-6389 volée le 27/09/2023, éditée le 14/10/2025) ; couverture : France métropolitaine + DROM hors Guyane visés d'ici 2026 ; le WFS de métadonnées IGNF_LIDAR-HD_METADONNEE:metadata recense 524 687 dalles de 1 km² le 29/10/2026 (date_edition jusqu'à 2025-10) ; trous constatés ce jour (aucune dalle MNT à Bibracte/Nièvre ni à Carnac/Morbihan, estompage blanc) ; zones ZICAD = nodata ; licence : Licence Ouverte / Open Licence v2.0 (Etalab) ; accès : téléchargement par dalle 1 km (GeoTIFF MNT/MNS/MNH via GetMap WMS-R LAMB93, URL par dalle dans le WFS de métadonnées ; nuages COPC LAZ sur data.geopf.fr/telechargement) + WMS/WMTS de visualisation
- **Indices publiés** : estompage du MNT LiDAR HD (hillshade monodirectionnel, « Relief du terrain HD ») [WMS | tuiles] https://data.geopf.fr/wms-r/wms?SERVICE=WMS&REQUEST=GetCapabilities (couche IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW, EPSG:3857 seulement) ; WMTS https://data.geopf.fr/wmts (même identifiant, PM_0_18) ; estompage du MNS et du MNH LiDAR HD [WMS | tuiles] https://data.geopf.fr/wms-r/wms (IGNF_LIDAR-HD_MNS_/MNH_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW) ; MNT LiDAR HD teinte hypsométrique (style « hypso ») [WMS] https://data.geopf.fr/wms-r/wms (IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93, style hypso) ; Plan IGN Lidar Terrain (fond cartographique dérivé) [tuiles] https://data.geopf.fr/wmts (PLANIGN.LIDAR.TERRAIN) ; estompage RGE ALTI (flux « Relief/Estompage » historique du Géoportail, pas LiDAR HD) [tuiles] https://data.geopf.fr/wmts (ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW, IGNF_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW) ; SVF / LD / SLRM / openness / VAT [non publiés : à calculer (generer_ld.py, planche_indices.py)]
- **Avec notre chaîne** : Aucun usage d'entraînement ; éventuellement exclusion de négatifs.
- **Apport** : Écarté : ne décrit pas de structures en relief.
- **Risques** : Hors sujet pour la détection sur MNT.
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — CSV téléchargé (117 ko) et lu ; fiche data.gouv lue.

### data.gouv.fr — jeux locaux de sites archéologiques (PLU, DDT, Régions) — `fr_datagouv_jeux_locaux`

Priorité **3** · type inventaire_seul · effort faible

- **Objets** : Sites archéologiques des PLU (CA du Puy-en-Velay, surfaces et points), sites fouillés d'Eure-et-Loir (DDT 28, DRAC, arrêté en 2013), ArcheOcc (Région Occitanie, sites visitables), « Mégalithes (OSM) ».
- **Effectif** : Puy-en-Velay : 7 polygones (WFS) ; ArcheOcc : 35 notices ; recherches « tumulus », « dolmens », « mottes castrales », « oppidum », « ferriers », « blockhaus » : 0 jeu.
- **Géométrie** : mixte
- **Précision** : Variable ; typologie absente ou touristique.
- **Inventaire** : https://www.data.gouv.fr/datasets/sites-archeologiques-surface-plu — format WFS / CSV ; licence : lov2 (ArcheOcc, DDT 28) ; non spécifiée (Puy-en-Velay) ; Mégalithes (OSM) étiqueté fr-lo alors que dérivé d'OSM (ODbL) ; accès : téléchargement | WFS/WMS
- **LiDAR** : IGN LiDAR HD (programme national) (https://www.data.gouv.fr/datasets/mnt-lidar-hd) — 0.5 m, 10 pts/m² ; produits : LAZ classé (COPC, LAZ 1.4, 11 classes), MNT 0,5 m, MNS 0,5 m, MNH 0,5 m ; années : acquisitions 2021-2025 (ex. dalle 0371-6389 volée le 27/09/2023, éditée le 14/10/2025) ; couverture : France métropolitaine + DROM hors Guyane visés d'ici 2026 ; le WFS de métadonnées IGNF_LIDAR-HD_METADONNEE:metadata recense 524 687 dalles de 1 km² le 29/10/2026 (date_edition jusqu'à 2025-10) ; trous constatés ce jour (aucune dalle MNT à Bibracte/Nièvre ni à Carnac/Morbihan, estompage blanc) ; zones ZICAD = nodata ; licence : Licence Ouverte / Open Licence v2.0 (Etalab) ; accès : téléchargement par dalle 1 km (GeoTIFF MNT/MNS/MNH via GetMap WMS-R LAMB93, URL par dalle dans le WFS de métadonnées ; nuages COPC LAZ sur data.geopf.fr/telechargement) + WMS/WMTS de visualisation
- **Indices publiés** : estompage du MNT LiDAR HD (hillshade monodirectionnel, « Relief du terrain HD ») [WMS | tuiles] https://data.geopf.fr/wms-r/wms?SERVICE=WMS&REQUEST=GetCapabilities (couche IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW, EPSG:3857 seulement) ; WMTS https://data.geopf.fr/wmts (même identifiant, PM_0_18) ; estompage du MNS et du MNH LiDAR HD [WMS | tuiles] https://data.geopf.fr/wms-r/wms (IGNF_LIDAR-HD_MNS_/MNH_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW) ; MNT LiDAR HD teinte hypsométrique (style « hypso ») [WMS] https://data.geopf.fr/wms-r/wms (IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93, style hypso) ; Plan IGN Lidar Terrain (fond cartographique dérivé) [tuiles] https://data.geopf.fr/wmts (PLANIGN.LIDAR.TERRAIN) ; estompage RGE ALTI (flux « Relief/Estompage » historique du Géoportail, pas LiDAR HD) [tuiles] https://data.geopf.fr/wmts (ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW, IGNF_ELEVATION.ELEVATIONGRIDCOVERAGE.SHADOW) ; SVF / LD / SLRM / openness / VAT [non publiés : à calculer (generer_ld.py, planche_indices.py)]
- **Avec notre chaîne** : Rien d'exploitable directement ; à surveiller (nouvelles publications SRA/DDT).
- **Apport** : Confirme qu'il n'existe pas sur data.gouv.fr d'inventaire départemental ouvert de tumulus/mottes/mégalithes.
- **Risques** : Jeux minuscules ou non typés ; licences incohérentes.
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — API de recherche data.gouv.fr interrogée (13 requêtes) ; WFS du Puy-en-Velay interrogé (7 entités) ; API data.laregion.fr (ArcheOcc, 35 notices, LO 2.0).

## Royaume-Uni (GB)

**LiDAR et indices disponibles.** Angleterre : National LIDAR Programme de l'Environment Agency (LAZ classé, MNT/MNS 1 m, 2017-2023, OGL v3, https://environment.data.gov.uk/survey) ; **ombrage du MNT composite 1 m servi en WMS** (`Lidar_Composite_Hillshade_DTM_1m`). Pays de Galles : MNT/MNS 1 m 2020-2023 en COG nationaux (OGL v3) + **COG d'ombrage du MNT et ombrage multidirectionnel du MNS téléchargeables**. Écosse : Scottish Remote Sensing Portal, phases 1-6 (2011-2022, 0,5-1 m, partiel) et programme national 2025-2027 (10 pts/m², ≈ 15 % levé en janvier 2026, Arran inclus), bucket S3 public `srsp-open-data` (OGL v3, sauf LAZ phase 2 non commercial) ; le WMS ne sert qu'un MNT en rampe de couleur. Irlande du Nord : ≈ 17 % du territoire (2004-2014) + bande côtière 2021. Aucun SVF/LD/VAT publié.

### Historic England — Aerial Investigation & Mapping (AIM, ex-National Mapping Programme), cartographie vectorielle détaillée — `gb_he_aim_mapping`

Priorité **1** · type inventaire+lidar · effort moyen · Angleterre (≈ 163 zones de projet)

- **Classes** : `tumulus`, `parcellaire`, `talus`, `fosse`, `talus_fosse`, `chemin_creux`, `extraction`, `four`, `charbonniere`, `cratere`, `tranchees_et_boyaux`, `enclos`, `enceinte`, `motte`, `douve`, `nouvelle:ridge_and_furrow`, `nouvelle:rideau_de_culture`
- **Objets** : Tracés interprétés (photo aérienne + LiDAR) de chaque composante de monument : polygones DITCH, BANK, RIDGE_AND_FURROW_AREA/ALIGNMENT, STRUCTURE, EXTENT_OF_FEATURE, SCARP_SLOPE_EDGE, avec MONUMENT_TYPE (thésaurus HE), PERIOD, EVIDENCE (earthwork / cropmark / levelled earthwork…), SOURCE ; couche Monument_Extents (1 polygone d'emprise par monument, sans type) ; couche Project_Area.
- **Effectif** : 498 295 polygones de détail (couche 0, compte API 2026-10-29) dont 289 307 EVIDENCE_1 = EARTHWORK ; 197 372 emprises de monument ; 163 zones de projet (≈ 74 600 km² cumulés, chevauchements possibles). Par type (LIKE, toutes preuves / earthwork seul) : BARROW 15 490 / 6 311 (dont ROUND BARROW 8 950 / 2 994) ; FIELD SYSTEM 31 322 / 17 447 ; LYNCHET 7 743 / 6 365 ; HOLLOW WAY 6 195 / 5 112 ; QUARRY 13 016 / 11 287 ; MINE 11 861 / 9 862 ; BELL PIT 423 / 330 ; LIME KILN 1 234 / 801 ; CHARCOAL 206 / 97 ; HILLFORT 718 / 537 ; MOTTE 285 / 225 ; MOAT 2 259 / 1 438 ; ENCLOSURE 30 923 / 7 423 ; TRENCH 7 895 / 5 125 ; BOMB CRATER 4 130 / 3 126 ; CAIRN 1 552 / 1 345 ; PILLOW MOUND 789 / 699 ; WATER MEADOW 5 923 / 5 111 ; ridge and furrow 69 157 aires + 63 192 alignements.
- **Géométrie** : polygones
- **Précision** : Tracé au 1:2 500 environ, superposition visuellement excellente sur le LiDAR EA (vérifiée sur Normanton Down : fossés et talus des tumulus épousés au mètre). Typologie riche et normalisée (thésaurus HE) mais un polygone = une COMPOSANTE (fossé, talus) et non l'objet entier : il faut regrouper par HE_UID/monument. Beaucoup d'entités sont des cropmarks invisibles sur MNT (filtrer EVIDENCE contient EARTHWORK). Les anciens projets dessinés à la main ne sont PAS en vecteur (raster seulement).
- **Inventaire** : https://services-eu1.arcgis.com/ZOdPfBS3aqqDYPUQ/ArcGIS/rest/services/HE_AIM_data/FeatureServer — format ArcGIS FeatureServer (export csv, shapefile, geoPackage, filegdb, geojson), EPSG:27700 ; aussi via l'Open Data Hub HE ; licence : Open Government Licence v3 (« © Historic England 2026. Released under OGL », Historic England Open Data Hub Terms and Conditions) ; accès : API
- **LiDAR** : Environment Agency National LIDAR Programme (cf. gb_ea_lidar_programme) (https://environment.data.gov.uk/survey) — 1.0 m, 1 pts/m² ; produits : LAZ classé, MNT, MNS, MNS premier retour, intensité ; années : 2017-2023 (+ répétitions) ; couverture : Toute l'Angleterre (302 blocs) ; licence : Open Government Licence ; accès : téléchargement par dalles 5 km + WMS
- **Indices publiés** : ombrage du MNT composite 1 m (Lidar_Composite_Hillshade_DTM_1m) [WMS] https://environment.data.gov.uk/spatialdata/lidar-composite-digital-terrain-model-dtm-1m-2022/wms
- **Avec notre chaîne** : Pas de recalage de points : les polygones sont déjà sur le relief. Requêtes par MONUMENT_TYPE + EVIDENCE earthwork, dissolution des composantes par HE_UID/monument (ou usage direct DITCH/BANK pour les linéaires), contrôle d'alignement sur le MNT EA reprojeté en EPSG:2154 ou gardé en 27700, revue humaine des cas cropmark/levelled, découpe 648 px. SAM inutile sauf pour fermer des anneaux. Annotation NON exhaustive hors zones de projet et selon l'époque du projet : choisir des projets récents « lidar » (91 zones citent le LiDAR dans Sources) pour les négatifs.
- **Apport** : Gisement de très loin le plus riche du périmètre : des dizaines de milliers de tumulus, parcellaires fossiles (field systems, lynchets), chemins creux, minières/carrières, fours à chaux, tranchées et cratères WW2, mottes, douves — en POLYGONES déjà interprétés sur LiDAR, sous OGL, avec un LiDAR national 1 m OGL. Couvre plusieurs cibles prioritaires d'un coup (tumulus, parcellaires, voies/hollow ways, extraction, militaire) et crée ridge and furrow.
- **Risques** : Exhaustivité inégale (projets de 1990 à 2026, méthodes différentes), mélange de preuves aériennes non visibles sur MNT, composantes à agréger, biais paysager anglais (craie, champs ouverts) ; jeu dynamique (versions de service renommées : All_AIM_*_view) : figer une extraction datée. Attribution OGL + mention OS si fond cartographique.
- **Précédents ML** : Kramer et al. 2017 (New Forest, tumulus, CNN LiDAR) https://nfknowledge.org/?p=597074 ; ArchAI (Kramer) détection nationale de terrassements (ridge and furrow pour la Forestry Commission) https://ingenia.org.uk/articles/how-ai-can-unearth-archaeological-sites/
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — Service ArcGIS interrogé directement (couches, champs, comptes, statistiques groupées EVIDENCE_1/LAYER, comptes par MONUMENT_TYPE) ; licence lue dans licenseInfo de l'item ArcGIS e08a1ca270ac4caa8ba5efcb74f86a74 ; extraction de 63 polygones sur Normanton Down superposée au WMS d'ombrage EA (image 1).

![Polygones AIM (rouge) sur l'ombrage du MNT LiDAR EA 1 m — Normanton Down (Wiltshire), cimetière de tumulus (bowl, bell, disc, long barrows) ; emprise EPSG:27700 411000,140900 – 412000,141900. Noter les tracés de cropmarks (aérodrome WW1, fossés arasés) sans relief.](images/gb_he_aim_mapping_1.jpg)

*Polygones AIM (rouge) sur l'ombrage du MNT LiDAR EA 1 m — Normanton Down (Wiltshire), cimetière de tumulus (bowl, bell, disc, long barrows) ; emprise EPSG:27700 411000,140900 – 412000,141900. Noter les tracés de cropmarks (aérodrome WW1, fossés arasés) sans relief.* — © Historic England 2026, OGL v3 ; LiDAR © Environment Agency, OGL v3 (https://services-eu1.arcgis.com/ZOdPfBS3aqqDYPUQ/ArcGIS/rest/services/HE_AIM_data/FeatureServer/0)

### Environment Agency — National LIDAR Programme et LIDAR Composite DTM (Angleterre) — `gb_ea_lidar_programme`

Priorité **1** · type lidar_seul · effort faible · Angleterre

- **Objets** : LiDAR aéroporté national : nuage LAZ classé (sol, végétation basse/moyenne/haute), MNT, MNS, MNS premier retour, intensité ; composites MNT 1 m (2022) et anciens composites 25/50 cm partiels.
- **Effectif** : 302 blocs couvrant toute l'Angleterre ; dalles 5 km alignées sur la grille OS.
- **Géométrie** : masques raster
- **Précision** : Précision verticale des relevés ±15 cm RMSE (fiche du composite 2022) ; densité cible ≥ 1 pt/m² pour le produit 1 m (FAQ EA), moindre sous couvert.
- **Inventaire** : https://www.data.gov.uk/dataset/f0db0249-f17b-4036-9e65-309148c97ce4/national-lidar-programme — format GeoTIFF (dalles 5 km), LAZ, index vectoriels ; licence : Open Government Licence v3 ; accès : téléchargement | WFS/WMS
- **LiDAR** : National LIDAR Programme (https://environment.data.gov.uk/survey) — 1.0 m, 1 pts/m² ; produits : LAZ classé, MNT, MNS, MNS premier retour, intensité ; années : 2017-2023 ; couverture : Angleterre entière (phase 1 2017-2023), répétitions ponctuelles ; licence : Open Government Licence v3 (« © Environment Agency copyright and/or database right 2022 ») ; accès : téléchargement par dalles (portail Defra Survey Data) + WMS
- **Indices publiés** : ombrage du MNT composite 1 m (couche Lidar_Composite_Hillshade_DTM_1m) [WMS] https://environment.data.gov.uk/spatialdata/lidar-composite-digital-terrain-model-dtm-1m-2022/wms ; MNT composite 1 m élévation (Lidar_Composite_Elevation_DTM_1m) [WMS] https://environment.data.gov.uk/spatialdata/lidar-composite-digital-terrain-model-dtm-1m-2022/wms
- **Avec notre chaîne** : Téléchargement des dalles MNT 1 m sur les zones choisies (outil à écrire sur le modèle de telecharger_dalles_ign.py), mosaïque, LD/SVF/VAT par nos outils (aucun SVF/LD publié), contrôle verif_alignement_ld contre le WMS.
- **Apport** : Socle LiDAR ouvert de l'AIM, de la NHLE et de l'Atlas des hillforts en Angleterre : 1 m partout, licence OGL compatible avec entraînement et redistribution du modèle.
- **Risques** : 1 m (et non 0,5 m) : petites structures (charbonnières, fosses) moins nettes ; densité faible sous forêt ; GSD différent de nos LD 0,5 m (rééchantillonner).
- **Précédents ML** : Landauer et al. 2025, JCAA 8(1) : hillforts sur MNT DEFRA 1 m https://journal.caa-international.org/articles/178
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — Fiche data.gov.uk lue (OGL, produits, blocs, dates) ; GetCapabilities du WMS 2022 lu (3 couches dont ombrage) ; GetMap réel sur Normanton Down (image). Densité : FAQ EA citée par recherche, non relue.

![Ombrage du MNT LiDAR composite 1 m (WMS EA) — Normanton Down près de Stonehenge, tumulus ; EPSG:27700 411000,140900 – 412000,141900](images/gb_ea_lidar_programme_1.png)

*Ombrage du MNT LiDAR composite 1 m (WMS EA) — Normanton Down près de Stonehenge, tumulus ; EPSG:27700 411000,140900 – 412000,141900* — © Environment Agency copyright and/or database right, OGL v3 (https://environment.data.gov.uk/spatialdata/lidar-composite-digital-terrain-model-dtm-1m-2022/wms?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS=Lidar_Composite_Hillshade_DTM_1m&CRS=EPSG:27700&BBOX=411000,140900,412000,141900&WIDTH=700&HEIGHT=700&FORMAT=image/png)

### Canmore / National Record of the Historic Environment (HES, Écosse) — points — `gb_hes_canmore`

Priorité **1** · type inventaire+lidar · effort moyen · Écosse

- **Classes** : `tumulus`, `nouvelle:cairn`, `nouvelle:hut_circle`, `nouvelle:shieling`, `enceinte`, `enclos`, `parcellaire`, `nouvelle:ridge_and_furrow`, `extraction`, `four`, `charbonniere`, `motte`, `fortification`
- **Objets** : Index ponctuel de l'inventaire national écossais : SITETYPE (ex. « HUT CIRCLE(S) (PREHISTORIC) »), BROADCLASS, ACCURACY (précision de la NGR : 1 m / 10 m / 100 m / 1 km), lien trove.scot, LICENCE par enregistrement.
- **Effectif** : 314 491 points terrestres (compte API). Par SITETYPE (LIKE) : CAIRN 11 922 (dont CLEARANCE CAIRN 2 313), SHIELING 7 533, RIG AND FURROW 5 978, QUARRY 5 426, HUT CIRCLE 4 242, FIELD SYSTEM 3 830, ENCLOSURE 14 835, FORT 1 917, LIME KILN 1 060, BARROW 865, DUN 798, ROUNDHOUSE 608, MOTTE 353, SHAFT 255, TRENCH 237, CHARCOAL BURNING 152. Arran : ~1 000 sites nouveaux issus du levé LiDAR HES (≈ 100 habitats préhistoriques, ≈ 200 groupes de shielings) versés dans Canmore.
- **Géométrie** : points
- **Précision** : Champ ACCURACY explicite : échantillon de 98 hut circles d'Arran = 88 au mètre, 7 à 10 m, 2 à 100 m, 1 au km (filtrer « nearest 1m »). Les points 1 m tombent sur l'objet (vérifié visuellement à Machrie Moor). Les aires (NRHE Areas) ne sont distribuées que via trove.scot.
- **Inventaire** : https://inspire.hes.scot/arcgis/rest/services/CANMORE/Canmore_Points/MapServer/0 — format ArcGIS MapServer (requête JSON/geojson), WFS, Canmore_Points.zip sur https://portal.historicenvironment.scot/downloads/canmore ; licence : Open Government Licence (champ LICENCE = « Open Government Licence » sur les enregistrements) ; attribution HES + OS ; accès : API | téléchargement
- **LiDAR** : Scottish Remote Sensing Portal — phases 1-6, HES (Arran…), Scottish National LiDAR Programme 2025-2027 (cf. gb_sct_remote_sensing_lidar) (https://remotesensingdata.gov.scot/) — 0.5 m, 10 pts/m² ; produits : LAZ classé, MNT, MNS ; années : 2011-2026 ; couverture : Partielle (phases 2011-2022) ; programme national en cours, ≈ 15 % du pays levé en janv. 2026, 1er lot ≈ 2 000 km² dont Arran ; licence : OGL v3 sauf mention (LAZ phase 2 : licence gouvernementale non commerciale) ; accès : téléchargement (bucket S3 public srsp-open-data, COG) + WMS
- **Indices publiés** : MNT en rampe de couleur (style lidar-dem), pas d'ombrage [WMS] https://srsp-ows.jncc.gov.uk/ows?service=wms&version=1.3.0&request=GetCapabilities
- **Avec notre chaîne** : Chaîne irlandaise telle quelle : filtrer ACCURACY = 1 m et SITETYPE cible, télécharger les dalles MNT 50 cm (S3, COG 1 km nommées NR9032_50cm_DTM_…), générer LD, recalage humain léger des points (souvent déjà au mètre), polygones cercle+SAM, revue. Arran (432 km², levé national 10 pts/m²) = zone pilote idéale hut circles / cairns / shielings.
- **Apport** : Équivalent écossais du SMR irlandais, plus grand et avec une précision de localisation déclarée par point ; classes nouvelles pour nous (hut circles, cairns de défrichement, shielings, rig and furrow) et renfort tumulus / forts / fours à chaux / carrières. LiDAR 50 cm OGL, désormais 10 pts/m² sur les nouvelles zones.
- **Risques** : Couverture LiDAR encore partielle hors programme national ; types très fins à regrouper ; beaucoup de points 10 m-1 km à exclure ; paysages de landes très différents de la France (transfert à évaluer).
- **Précédents ML** : Trier, Cowley & Waldeland 2018, Archaeological Prospection, doi:10.1002/arp.1731 (Arran : 121 roundhouses, 267 shielings, 384 small cairns d'apprentissage, DTM 0,25 m) — article © Wiley, étiquettes non publiées
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — Service inspire.hes.scot interrogé (champs, compte total, comptes par SITETYPE, 98 hut circles d'Arran avec ACCURACY/LICENCE) ; page de téléchargement HES lue ; dalle NR9032 du programme national lue sur S3 et ombrée par nos soins (image). trove.scot renvoie 403 à WebFetch.

![Points Canmore précis au mètre (rouge ; hut circles, cairns, cercles de pierres) sur ombrage multidirectionnel calculé depuis le MNT 50 cm du Scottish National LiDAR Programme — Machrie Moor, île d'Arran ; EPSG:27700 190200,632000 – 191000,632800](images/gb_hes_canmore_1.jpg)

*Points Canmore précis au mètre (rouge ; hut circles, cairns, cercles de pierres) sur ombrage multidirectionnel calculé depuis le MNT 50 cm du Scottish National LiDAR Programme — Machrie Moor, île d'Arran ; EPSG:27700 190200,632000 – 191000,632800* — Canmore © Historic Environment Scotland, OGL ; MNT © Crown copyright Scottish Government 2025 (Remote Sensing Portal, OGL v3) (https://srsp-open-data.s3.eu-west-2.amazonaws.com/lidar/national-lidar-programme/dtm/27700/gridded/NR9032_50cm_DTM_ScotlandNationalLiDAR.tif)

### Scottish Remote Sensing Portal — LiDAR public (phases 1-6, HES, Outer Hebrides) et Scottish National LiDAR Programme 2025-2027 — `gb_sct_remote_sensing_lidar`

Priorité **1** · type lidar_seul · effort faible · Écosse

- **Objets** : MNT/MNS 50 cm (25 cm Outer Hebrides) et nuages LAS/LAZ de 6 phases publiques + levés HES (2010-2017, Luing, Arran) + nouveau programme national (Bluesky, 10 pts/m², DTM/DSM GeoTIFF 50 cm, LAZ).
- **Effectif** : Préfixes S3 : phase-1 … phase-6, hes/ (7 levés), outer-hebrides, orkney, coastal, national-lidar-programme (dtm/dsm/laz, dalles 1 km).
- **Géométrie** : masques raster
- **Précision** : 50 cm ; densité sol Arran phase 1 : 2,75 pts/m² en moyenne (0,43-7,44) ; programme national 10 pts/m².
- **Inventaire** : https://registry.opendata.aws/scottish-lidar — format COG / GeoTIFF, LAS/LAZ ; licence : Open Government Licence v3 « unless otherwise stated » ; LAZ phase 2 sous licence gouvernementale non commerciale ; programme national : licence « Not set » sur data.gov.uk, attribution Crown copyright Scottish Government ; accès : téléchargement
- **LiDAR** : Scottish Public Sector LiDAR + Scottish National LiDAR Programme (https://remotesensingdata.gov.scot/) — 0.5 m, 10 pts/m² ; produits : LAZ classé, MNT, MNS ; années : 2011-2026 ; couverture : Partielle (phases ciblées 2011-2022) ; programme national visant tout le pays à fin 2027 (≈ 15 % levé en janv. 2026) ; licence : OGL v3 (sauf LAZ phase 2 NC) ; accès : bucket S3 public srsp-open-data (eu-west-2, sans compte) + WMS JNCC
- **Indices publiés** : MNT colorisé (lidar-dem / viridis), présence LiDAR [WMS] https://srsp-ows.jncc.gov.uk/ows?service=wms&version=1.3.0&request=GetCapabilities
- **Avec notre chaîne** : Lecture directe des COG par /vsicurl/ (testé), mosaïque, LD ; aucun indice archéo publié (le WMS ne sert que des rampes de couleur, WCS désactivé).
- **Apport** : Rend Canmore exploitable ; 10 pts/m² sur les nouvelles zones = meilleure qualité que l'EA 1 m.
- **Risques** : Licence du programme national à confirmer formellement (registre AWS : OGL par défaut) ; artefacts de bord signalés en phase 5 ; couverture encore lacunaire.
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — Registre AWS lu (OGL v3 sauf LAZ phase 2) ; listing S3 réel ; GetCapabilities WMS JNCC lu ; fiche data.gov.uk du programme 2025 lue ; billet blogs.gov.scot du 2026-01-29 lu ; densité Arran tirée de Trier et al. 2018.

![Ombrage multidirectionnel calculé par nous depuis la dalle MNT 50 cm NR9032 du Scottish National LiDAR Programme (lue directement dans le bucket public srsp-open-data), points Canmore superposés — Machrie Moor, île d'Arran ; EPSG:27700 190200,632000 – 191000,632800 (même rendu que gb_hes_canmore_1)](images/gb_sct_remote_sensing_lidar_1.jpg)

*Ombrage multidirectionnel calculé par nous depuis la dalle MNT 50 cm NR9032 du Scottish National LiDAR Programme (lue directement dans le bucket public srsp-open-data), points Canmore superposés — Machrie Moor, île d'Arran ; EPSG:27700 190200,632000 – 191000,632800 (même rendu que gb_hes_canmore_1)* — MNT © Crown copyright Scottish Government 2025 (Remote Sensing Portal, OGL v3) ; Canmore © HES, OGL (https://srsp-open-data.s3.eu-west-2.amazonaws.com/lidar/national-lidar-programme/dtm/27700/gridded/NR9032_50cm_DTM_ScotlandNationalLiDAR.tif)

### Cadw — Scheduled Monuments du Pays de Galles (polygones typés) + LiDAR Wales — `gb_cadw_scheduled_monuments`

Priorité **1** · type inventaire+lidar · effort moyen · Pays de Galles

- **Classes** : `tumulus`, `nouvelle:cairn`, `fortification`, `eperon_barre`, `motte`, `enclos`, `douve`, `menhir`, `dolmen`, `nouvelle:hut_circle`, `voie`
- **Objets** : Monuments classés avec SiteType, BroadClass, Period (bilingue), polygone d'emprise légale.
- **Effectif** : 4 239 polygones (WFS). Round Barrow 413, Round Cairn 403, Hillfort 287, Standing Stone 248, Enclosure 199, Motte 156 + Motte and Bailey 72, Linear Earthwork 110, Castle 104, Ring Cairn 91, hut circles (enclosed/unenclosed/settlement) 199, Chambered Tomb 74, Moated Site 69, Promontory Fort 109, Ringwork 35, Burnt Mound 29, Lead Mine 27.
- **Géométrie** : polygones
- **Précision** : Typologie structurée (SiteType) ; polygone = aire protégée, englobe l'objet avec marge (Caer Estyn : emprise partielle d'un fort entamé par une carrière).
- **Inventaire** : https://datamap.gov.wales/layers/inspire-wg:Cadw_SAM — format WFS/WMS GeoServer DataMapWales (GeoJSON, CSV, GPKG, SHP) ; licence : Open Government Licence (attribution « Designated Historic Asset GIS Data, The Welsh Historic Environment Service (Cadw) ») ; accès : WFS/WMS
- **LiDAR** : Welsh Government LiDAR 2020-2023 (DataMapWales) (https://datamap.gov.wales/maps/lidar-viewer/) — 1.0 m ; produits : MNT, MNS ; années : 2020-2023 ; couverture : Pays de Galles entier (2020-2023) ; archives NRW plus anciennes ; licence : Open Government Licence v3 (fiche des produits COG) ; accès : COG nationaux (Azure blob) + catalogue de dalles DTM/DSM
- **Indices publiés** : ombrage du MNT 1 m (COG national) [téléchargement] https://dmwproductionblob.blob.core.windows.net/cogs/dtm_1m_wales_hillshade_2020_23_cubic_cog.tif ; ombrage multidirectionnel du MNS 1 m [téléchargement] https://dmwproductionblob.blob.core.windows.net/cogs/wales_lidar_dsm_1m_hillshade_cog.tif ; ombrage pseudo-couleur MNS 2023 [téléchargement] https://dmwproductionblob.blob.core.windows.net/cogs/dsm_hillshade_pseudocolour_2023_cog.tif
- **Avec notre chaîne** : Filtre SiteType → classes ; emprise légale comme boîte de prompt SAM sur LD calculé depuis wales_dtm_32bit_cog.tif ; revue humaine (emprises larges). Combinable avec les points NMRW pour densifier.
- **Apport** : Petit mais propre : typologie structurée en polygones, hillforts/promontory forts (≈ 400) et mottes (≈ 230) — cibles « fortification / éperon barré / motte » —, tumulus et cairns ; MNT 1 m national OGL en COG uniques (lecture fenêtrée testée).
- **Risques** : Emprises légales ≠ contours ; effectifs modestes par classe ; 1 m seulement.
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — WFS interrogé (4 239 entités, CSV des SiteType compté), 287 hillforts extraits ; fiche maps/4419 lue (OGL v3, URL des COG) ; COG d'ombrage MNT lu en fenêtre par HTTP range (image). Licence du catalogue de dalles : non précisée sur sa propre fiche.

![Emprise classée Cadw (rouge) du hillfort de Caer Estyn sur l'ombrage du MNT LiDAR 1 m 2020-23 (COG DataMapWales) ; EPSG:27700 330900,357000 – 331900,358000](images/gb_cadw_scheduled_monuments_1.jpg)

*Emprise classée Cadw (rouge) du hillfort de Caer Estyn sur l'ombrage du MNT LiDAR 1 m 2020-23 (COG DataMapWales) ; EPSG:27700 330900,357000 – 331900,358000* — Cadw, OGL ; LiDAR Welsh Government / DataMapWales, OGL v3 (https://dmwproductionblob.blob.core.windows.net/cogs/dtm_1m_wales_hillshade_2020_23_cubic_cog.tif)

### National Monuments Record of Wales (RCAHMW / Coflein) — points — `gb_rcahmw_nmrw`

Priorité **1** · type inventaire+lidar · effort moyen · Pays de Galles

- **Classes** : `tumulus`, `nouvelle:cairn`, `fortification`, `enclos`, `nouvelle:hut_circle`, `motte`, `parcellaire`, `extraction`, `four`, `charbonniere`, `tranchees_et_boyaux`, `nouvelle:pillow_mound`
- **Objets** : Base de sites de la Commission royale : nprn, name, site_type, period, evidence (Earthwork, Cropmark, Documents…), osgb_ngr, coordonnées, lien Coflein.
- **Effectif** : 121 770 points (compte API). site_type (LIKE) : CAIRN 4 435 (dont CLEARANCE CAIRN 892), QUARRY 4 261, ENCLOSURE 3 596, MINE 2 153, ROUND BARROW 1 177, FIELD SYSTEM 955, HUT CIRCLE 791, LIME KILN 602, HILLFORT 390, PILLOW MOUND 251, MOTTE 231, TRENCH 87, CHARCOAL 12.
- **Géométrie** : points
- **Précision** : NGR à 10 chiffres sur l'échantillon (1 m nominal) mais précision réelle non déclarée ; champ evidence permet d'écarter Documents/Cropmark et de garder Earthwork.
- **Inventaire** : https://services7.arcgis.com/YFaBqL5jL3y8fq7s/arcgis/rest/services/NMRW/FeatureServer — format ArcGIS FeatureServer ; portail Historic Wales (hub ArcGIS) ; licence : Open Government Licence v3 (licenseInfo de l'item ArcGIS ; annonce RCAHMW) ; accès : API
- **LiDAR** : Welsh Government LiDAR 2020-2023 (DataMapWales) (https://datamap.gov.wales/maps/lidar-viewer/) — 1.0 m ; produits : MNT, MNS ; années : 2020-2023 ; couverture : Pays de Galles entier ; licence : OGL v3 ; accès : COG nationaux + dalles
- **Indices publiés** : ombrage du MNT 1 m [téléchargement] https://dmwproductionblob.blob.core.windows.net/cogs/dtm_1m_wales_hillshade_2020_23_cubic_cog.tif
- **Avec notre chaîne** : Chaîne irlandaise : filtre site_type + evidence = Earthwork, LD depuis le COG national, recalage humain des points, cercle+SAM, revue. Précision réelle à mesurer sur un échantillon avant de lancer.
- **Apport** : Analogue gallois du SMR irlandais (120 k sites, OGL) : renfort tumulus/cairns/hillforts et classes extraction (mines de plomb, carrières), fours à chaux, pillow mounds.
- **Risques** : Précision des NGR hétérogène (sites anciens au 100 m possibles), doublons avec Cadw, végétation dense des vallées.
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — Service ArcGIS interrogé (champs, compte, comptes par type, échantillon) ; licence lue dans licenseInfo (recherche ArcGIS Online, propriétaire RCAHMW) et sur https://rcahmw.gov.uk/?p=26453.

![Points NMRW (cercles rouges) sur l'ombrage du MNT LiDAR 1 m 2020-23 du Pays de Galles — hillfort de Caer Estyn (NPRN 92942, « DEFENDED ENCLOSURE », point au centre de la colline entamée par la carrière de Bryn y Gaer) ; un point par site, sans emprise : recalage + SAM nécessaires ; EPSG:27700 330900,357000 – 331900,358000](images/gb_rcahmw_nmrw_1.jpg)

*Points NMRW (cercles rouges) sur l'ombrage du MNT LiDAR 1 m 2020-23 du Pays de Galles — hillfort de Caer Estyn (NPRN 92942, « DEFENDED ENCLOSURE », point au centre de la colline entamée par la carrière de Bryn y Gaer) ; un point par site, sans emprise : recalage + SAM nécessaires ; EPSG:27700 330900,357000 – 331900,358000* — NMRW © RCAHMW, OGL v3 ; LiDAR Welsh Government / DataMapWales, OGL v3 (https://services7.arcgis.com/YFaBqL5jL3y8fq7s/arcgis/rest/services/NMRW/FeatureServer/0)

### National Heritage List for England — Scheduled Monuments (polygones) — `gb_he_nhle_scheduled_monuments`

Priorité **2** · type inventaire+lidar · effort moyen · Angleterre

- **Classes** : `tumulus`, `enceinte`, `motte`, `douve`, `parcellaire`, `nouvelle:cairn`
- **Objets** : Emprises légales des monuments classés (scheduling) ; attributs : ListEntry, Name (titre statutaire), dates, CaptureScale, area_ha — AUCUN champ de type : la typologie se lit dans le nom.
- **Effectif** : 20 002 polygones (service HE) / 20 159 (planning.data.gov.uk). Par mot du nom : barrow 5 487, cairn 1 574, moat 1 343, motte 380, hillfort 370, field system 538, deserted (village) 198.
- **Géométrie** : polygones
- **Précision** : Polygones tracés sur fond OS (CaptureScale renseigné) mais = zone protégée avec marge, souvent plus large que l'objet et parfois multi-objets (« Two bowl barrows… ») ; type déduit du nom par mots-clés.
- **Inventaire** : https://services-eu1.arcgis.com/ZOdPfBS3aqqDYPUQ/ArcGIS/rest/services/National_Heritage_List_for_England_NHLE_v02_VIEW/FeatureServer/6 — format ArcGIS FeatureServer ; CSV/GeoJSON/Parquet sur https://files.planning.data.gov.uk/dataset/scheduled-monument.geojson ; licence : Open Government Licence v3 ; accès : API | téléchargement
- **LiDAR** : Environment Agency National LIDAR Programme (https://environment.data.gov.uk/survey) — 1.0 m, 1 pts/m² ; produits : LAZ classé, MNT, MNS ; années : 2017-2023 ; couverture : Angleterre entière ; licence : OGL v3 ; accès : téléchargement + WMS
- **Indices publiés** : ombrage MNT 1 m [WMS] https://environment.data.gov.uk/spatialdata/lidar-composite-digital-terrain-model-dtm-1m-2022/wms
- **Avec notre chaîne** : Classer par mots du nom (barrow, hillfort, motte…), traiter les polygones comme boîtes de prompt SAM (sam_polygones_bbox) puis revue humaine ; redondant avec l'AIM là où l'AIM existe, utile hors zones AIM.
- **Apport** : Complément national exhaustif pour les monuments majeurs (tumulus, hillforts, mottes) hors couverture AIM, licence OGL.
- **Risques** : Emprises légales ≠ objets ; titres multi-objets ; pas de typologie structurée ; biais vers les monuments bien conservés.
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — Couche 6 du service NHLE interrogée (champs, compte, comptes par mot-clé, échantillon) ; licence et compte lus sur https://www.planning.data.gov.uk/dataset/scheduled-monument.

### Atlas of Hillforts of Britain and Ireland (Oxford / Édimbourg, Lock & Ralston 2017) — `gb_ie_atlas_hillforts`

Priorité **2** · type inventaire_seul · effort moyen · Grande-Bretagne, Irlande, île de Man

- **Classes** : `fortification`, `eperon_barre`, `enceinte`, `rempart`
- **Objets** : Fiche normalisée par hillfort (244 champs : enceintes, nombre de remparts, entrées, surface, topographie, interprétation, état) avec localisation.
- **Effectif** : 4 147 sites (hillforts et hillforts possibles), dont 507 en Irlande (couche du Heritage Council irlandais) ; instantané 2012-oct. 2016, non mis à jour.
- **Géométrie** : points
- **Précision** : Localisation par point de référence (centroïde supposé) + surface et nombre de remparts : bon pour placer un prompt SAM, pas un contour. Classement qualitatif (« possible » inclus).
- **Inventaire** : https://hillforts.arch.ox.ac.uk/ — format Service ArcGIS (maps.arch.ox.ac.uk/server/rest/services/hillforts/Atlas_of_Hillforts/MapServer, cité par JCAA 166) ; reprise nettoyée en Excel en annexe de Middleton 2024 ; licence : CC BY-SA 4.0 ; accès : API
- **LiDAR** : EA (Angleterre 1 m), Wales 1 m, Écosse 50 cm partiel, GSI (Irlande, partiel) (https://environment.data.gov.uk/survey) — 1.0 m ; produits : MNT ; années : 2011-2026 ; couverture : Selon pays (cf. sources LiDAR dédiées) ; licence : OGL / CC BY 4.0 ; accès : téléchargement
- **Avec notre chaîne** : Extraction (service ou annexe Excel), conversion en points EPSG:27700/2157, LD sur fenêtre ~800 m, polygones d'enceinte par SAM guidé par la surface déclarée, revue humaine ; recoupe en Angleterre avec les polygones AIM HILLFORT (537 earthwork).
- **Apport** : Seul inventaire homogène des fortifications de hauteur sur les îles britanniques : cible prioritaire « fortification / éperon barré ». Précédent ML direct (Landauer 2025 : 579 vignettes hillforts, F1 0,38 en Angleterre).
- **Risques** : ShareAlike : statut d'un modèle entraîné à clarifier (la redistribution des données dérivées doit rester CC BY-SA) ; objets de 1 à 20+ ha, mal adaptés aux tuiles 648 px à 0,5 m (≈ 324 m) — prévoir un GSD plus grossier ; instantané 2016 ; service ArcGIS injoignable le 2026-10-29.
- **Précédents ML** : Landauer, Maddison, Fontana & Posluschny 2025, JCAA 8(1):42-58, CC BY 4.0 https://journal.caa-international.org/articles/178 ; Middleton 2024 (Hillforts Primer, données retraitées CC BY-SA) https://journal.caa-international.org/articles/166
- **Vérifié** : inventaire oui, LiDAR non, licence oui — Licence CC BY-SA 4.0 et 4 147 enregistrements/244 champs lus dans JCAA 166 (CC BY 4.0) ; 507 sites irlandais via la couche du Heritage Council (résultat de recherche) ; page Oxford arch.ox.ac.uk/node/692146 en 404 et service maps.arch.ox.ac.uk sans réponse JSON : géométrie exacte non vérifiée.

### Northern Ireland Sites and Monuments Record (Historic Environment Division) — `gb_ni_hed_nismr`

Priorité **3** · type inventaire_seul · effort élevé · Irlande du Nord

- **Classes** : `enclos`, `nouvelle:souterrain`, `nouvelle:fulacht_fia`, `dolmen`, `nouvelle:cairn`, `tumulus`, `fortification`, `motte`, `parcellaire`
- **Objets** : Points SMR avec Edited_Type, General_Type, General_Period, Protection, Grid_Reference, Located/Unlocated ; + Scheduled Zones (polygones indicatifs), Defence Heritage Record (points typés), Industrial Heritage.
- **Effectif** : 18 519 points (compte API). General_Type : ENCLOSURE 2 993, RATH 2 682 (+ RATH & SOUTERRAIN 206), A.P. SITE 1 521, STANDING STONE 781, BURNT MOUND 700, SOUTERRAIN 688, MEGALITHIC TOMB 605, CAIRN 442, MOUND 364, FORTIFICATION 353, CRANNOG 299, CASHEL 151, FIELD SYSTEM 114, BARROW 90.
- **Géométrie** : points
- **Précision** : Grille irlandaise à 10 chiffres + drapeau Located/Unlocated (écarter les « Unlocated »). Classes proches du SMR de la République (rath = ringfort).
- **Inventaire** : https://services2.arcgis.com/BdBkthNLO9mzGAMO/arcgis/rest/services/Historic_Environment_Division_GIS_Data/FeatureServer — format ArcGIS FeatureServer ; ZIP mensuels sur https://www.communities-ni.gov.uk/publications/historic-environment-digital-datasets ; licence : Open Government Licence ; accès : API | téléchargement
- **LiDAR** : OSNI River Basin LiDAR 2004-2014 + NI 3D Coastal Survey 2021 (OpenDataNI) (https://admin.opendatani.gov.uk/dataset/abf2ea3d-0ba2-4235-869c-d2dbcfdfdf4f) — 1.0 m ; produits : MNT, MNS, LAZ (certaines années) ; années : 2004-2021 ; couverture : ≈ 17 % du territoire (bassins fluviaux, villes) + bande côtière ≈ 200 m ; pas de LiDAR national ouvert trouvé ; licence : OGL v3 (Belfast 2006, d'après la notice OpenDataNI) ; accès : téléchargement (ASCII grid par zone)
- **Avec notre chaîne** : Inventaire prêt (même chaîne que l'Irlande) mais LiDAR ouvert lacunaire : seulement les sites tombant dans les zones River Basin ; à reconsidérer si un LiDAR national NI est publié.
- **Apport** : Renfort raths/enclosures transfrontalier du corpus irlandais existant et classes souterrains/burnt mounds ; inventaire OGL propre.
- **Risques** : LiDAR ancien (2004-2014), partiel, au format ASCII ; recouvrement avec les classes déjà couvertes.
- **Vérifié** : inventaire oui, LiDAR non, licence oui — Service HED interrogé (couches, champs, compte, comptes par General_Type) ; licence OGL lue sur la page communities-ni ; LiDAR : seulement résultats de recherche (OpenDataNI répond 403 à WebFetch et à l'API CKAN).

### Historic Environment Records (HER) d'Angleterre via Heritage Gateway — `gb_hers_heritage_gateway`

Priorité **3** · type inventaire_seul · effort élevé · comtés / districts

- **Classes** : `tumulus`, `parcellaire`, `charbonniere`, `four`, `extraction`, `chemin_creux`, `fortification`
- **Objets** : Inventaires locaux (≈ comtés) les plus complets : monuments, interventions, sources ; géométries points/polygones selon les HER.
- **Effectif** : Non agrégé (des dizaines de HER, souvent des dizaines de milliers d'enregistrements chacun).
- **Géométrie** : mixte
- **Précision** : Variable selon HER ; typologie riche (thésaurus FISH).
- **Inventaire** : https://historicengland.org.uk/listing/heritage-gateway/help/ — format Consultation en ligne ; GIS sur demande par HER ; licence : Heritage Gateway : réutilisation commerciale non autorisée ; données HER sous licence locale de 12 mois, payante pour usage commercial (ex. GLHER), licence OS souvent exigée pour le SIG ; accès : sur demande
- **LiDAR** : Environment Agency National LIDAR Programme (https://environment.data.gov.uk/survey) — 1.0 m, 1 pts/m² ; produits : LAZ classé, MNT, MNS ; années : 2017-2023 ; couverture : Angleterre ; licence : OGL v3 ; accès : téléchargement
- **Avec notre chaîne** : Négociation HER par HER (licence, durée, redistribution du modèle) ; inutile tant que l'AIM national OGL n'est pas épuisé.
- **Apport** : Complément local (charbonnières, fours, extraction en forêt) là où l'AIM est muet ; partenaires possibles (Forestry England, National Trust).
- **Risques** : Licences restrictives et temporaires incompatibles en l'état avec la redistribution d'un modèle ; hétérogénéité.
- **Vérifié** : inventaire non, LiDAR oui, licence non — Conditions lues uniquement via résultats de recherche (pages Historic England / GLHER / Leicestershire / Southampton) ; historicengland.org.uk renvoie 403 à WebFetch.

### Jeux et travaux ML britanniques sur LiDAR (Arran HES/NR, hillforts, New Forest, ArchAI) — `gb_ml_precedents_britanniques`

Priorité **3** · type jeu_annote_ml · effort élevé

- **Classes** : `nouvelle:hut_circle`, `nouvelle:shieling`, `nouvelle:cairn`, `fortification`, `tumulus`, `nouvelle:ridge_and_furrow`
- **Objets** : Trier, Cowley & Waldeland 2018 (Arran : roundhouses, shieling huts, small cairns, burial cairns sur LRM du DTM 0,25 m) ; Landauer et al. 2025 (hillforts Atlas sur DEFRA 1 m, vignettes 768 m) ; Kramer et al. 2017 (tumulus New Forest) ; ArchAI (Arran : 200 sites proposés, > 130 validés par HES ; ridge and furrow pour la Forestry Commission).
- **Effectif** : Arran : 121 roundhouses, 267 shielings, 384 small cairns, 6 burial cairns d'apprentissage ; Landauer : 579 hillforts / ≈ 20 000 négatifs (505 / 15 156 après pseudo-étiquetage).
- **Géométrie** : points
- **Précision** : Étiquettes ponctuelles/vignettes de classification, pas de masques.
- **Inventaire** : https://journal.caa-international.org/articles/178 — format articles ; données non déposées (Arran : non publiées ; Landauer : sites = Atlas public, code et données Hesse/Molise sur demande) ; licence : Landauer 2025 : article CC BY 4.0 ; Trier 2018 : © Wiley (non ouvert) ; ArchAI : commercial ; accès : non ouvert
- **Avec notre chaîne** : Pas de jeu réutilisable : servir de référence de performances et de liste de classes ; les vérités terrain équivalentes s'obtiennent via Canmore (Arran) et l'Atlas/AIM (hillforts).
- **Apport** : Montre que hut circles / shielings / cairns (Arran) et hillforts (Angleterre) sont apprenables sur MNT, et fixe des ordres de grandeur (F1 0,38 hillforts, nombreux faux positifs en terrain bosselé).
- **Risques** : Aucune donnée ouverte ; ArchAI concurrent commercial.
- **Précédents ML** : doi:10.1002/arp.1731 ; https://journal.caa-international.org/articles/178 ; https://nfknowledge.org/?p=597074 ; https://ingenia.org.uk/articles/how-ai-can-unearth-archaeological-sites/
- **Vérifié** : inventaire oui, LiDAR non, licence oui — PDF Trier 2018 lu (données Arran, effectifs, © Wiley) ; article Landauer 2025 lu (effectifs, licence, disponibilité) ; New Forest et ArchAI via résultats de recherche seulement (eprints Southampton 403).

## Irlande (IE)

**LiDAR et indices disponibles.** GSI Open Topographic LiDAR : couverture partielle par projets (GSI 1 m, OPW/TII 2 m), 2015-2021, CC BY 4.0 ; ombrages du MNT par fournisseur servis en ArcGIS ImageServer (https://gsi.geodata.gov.ie/imagehost/rest/services/Lidar). Aucun programme national trouvé.

### SMR de la République d'Irlande (National Monuments Service) — classes au-delà de ringfort/enclosure — `ie_nms_smr_autres_classes`

Priorité **1** · type inventaire+lidar · effort faible

- **Classes** : `tumulus`, `nouvelle:cairn`, `dolmen`, `fortification`, `eperon_barre`, `motte`, `parcellaire`, `voie`, `extraction`, `four`, `charbonniere`, `nouvelle:souterrain`, `nouvelle:fulacht_fia`, `nouvelle:hut_circle`, `douve`
- **Objets** : Points SMR (MONUMENT_CLASS, ITM_E/N, liens) — mêmes données que le corpus ringfort, autres classes.
- **Effectif** : 151 308 points, 470 classes. Hors ringfort (rath 26 000, cashel 3 551, unclassified 1 880) et Enclosure (16 621) : Fulacht fia 6 637, Hut site 4 891, Souterrain 4 853, Barrow 3 901 (ring-barrow 1 554, unclassified 928, ditch barrow 741, mound barrow 353, bowl-barrow 156), Earthwork 2 009, Castle - unclassified 2 466, Cairn 1 686, Megalithic tomb 1 617 (wedge 525, court 305, passage 204, portal 150), Ring-ditch 1 483, Field system 1 331, Moated site 1 329, Mound 1 219, Burnt mound 1 165, Road/togher 2 378, Quarry 913, Kiln - lime 584, Promontory fort 578 (côtier 509), Castle - motte 433 (dont motte and bailey 175), Linear earthwork 162, Charcoal-making site 147, Mine 146, Hillfort 78, Booley hut 86.
- **Géométrie** : points
- **Précision** : Points ITM généralement sur l'objet (chaîne de recalage déjà rodée chez nous) ; sur l'exemple de Galway, 3 ring-barrows sur 4 sont visibles, 1 point tombe sur un champ arasé — les classes « arasées » (ring-ditch, fulacht fia, souterrain, togher) sont peu ou pas visibles sur MNT.
- **Inventaire** : https://services-eu1.arcgis.com/HyjXgkV6KGMSF3jt/ArcGIS/rest/services/SMROpenData/FeatureServer — format ArcGIS FeatureServer ; CSV/SHP sur data.gov.ie ; licence : CC BY 4.0 ; accès : API | téléchargement
- **LiDAR** : GSI Open Topographic LiDAR (multi-fournisseurs) (https://data.gov.ie/en_GB/dataset/open-topographic-lidar-data) — 1.0 m ; produits : MNT, MNS ; années : 2015-2021 ; couverture : Partielle, par projets : GSI 1 m (ex. Phase 2 ≈ 488 km² en Galway/Clare), OPW 2 m (villes, côtes Est/Sud-Est), TII 2 m (corridors routiers), DCHG/Discovery Programme 0,13-1 m (sites patrimoniaux), Westmeath 0,25 m, NYU Dublin 1 m — pas de couverture nationale ; licence : CC BY 4.0 (« Contains Irish Public Sector Data (Geological Survey Ireland) ») ; accès : téléchargement (visionneuse ArcGIS) + ImageServer
- **Indices publiés** : ombrages MNT par fournisseur (IE_GSI_LiDAR_DTM_HS_*), ombrage MNS NYU/OPW, ombrage photogrammétrique 25 cm — services ArcGIS ImageServer (exportImage), équivalent WMS [WMS] https://gsi.geodata.gov.ie/imagehost/rest/services/Lidar
- **Avec notre chaîne** : Réutiliser tels quels l'outillage /corpus-irlande (points_a_recaler, proposer_polygones_irlande, SAM) en changeant de couche : barrows (ring/bowl/mound), cairns, mottes, promontory forts, megalithic tomb, moated site, field system ; croiser d'abord les points avec les couvertures GSI (FeatureServer Lidar/IE_GSI_LiDAR_Coverage_*) — 22 barrows seulement à l'intérieur de la couverture Phase 2 à 500 m du bord, d'où l'intérêt des zones DCHG/Discovery Programme.
- **Apport** : Coût marginal minimal (même inventaire, même chaîne, même licence) pour ouvrir tumulus/barrows (≈ 3 900), mottes (433), promontory forts (578), mégalithes (1 617), moated sites (1 329), fours à chaux (584), charbonnières (147).
- **Risques** : Le facteur limitant est la couverture LiDAR ouverte (pas de programme national trouvé) : les effectifs réellement couverts seront une fraction des chiffres ; OPW/TII à 2 m trop grossiers pour les petites structures ; classes arasées à exclure.
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — Statistiques groupées MONUMENT_CLASS sur le service SMROpenData (2026-10-29) ; fiche data.gov.ie LiDAR lue (CC BY 4.0, résolutions par fournisseur, URL) ; ImageServer et couverture Phase 2 interrogés ; exportImage d'ombrage réel + points SMR (image). Pas de LiDAR national irlandais trouvé (recherche Tailte Éireann négative).

![Points SMR (rouge : 4 ring-barrows, 2 enclosures) sur l'ombrage du MNT GSI Phase 2 1 m — Co. Galway (GA114-132/134/137) ; EPSG:2157 548900,711500 – 549700,712300](images/ie_nms_smr_autres_classes_1.jpg)

*Points SMR (rouge : 4 ring-barrows, 2 enclosures) sur l'ombrage du MNT GSI Phase 2 1 m — Co. Galway (GA114-132/134/137) ; EPSG:2157 548900,711500 – 549700,712300* — SMR © National Monuments Service, CC BY 4.0 ; LiDAR Geological Survey Ireland, CC BY 4.0 (https://gsi.geodata.gov.ie/imagehost/rest/services/Lidar/IE_GSI_LiDAR_DTM_HS_GSI_Phase2_1m_IE26_ITM_MH_TIFF/ImageServer)

## Danemark (DK)

**LiDAR et indices disponibles.** Danmarks Højdemodel : LAZ classé, MNT/MNS 0,4 m, 4-5 pts/m² (2014-2015) puis 8 pts/m² (mises à jour depuis 2018), usage libre avec mention (CC BY 4.0 selon des tiers) ; **ombrages MNT et MNS en WMS** sur jeton gratuit (https://api.dataforsyningen.dk/dhm_DAF).

### Fund og Fortidsminder (SLKS) + Danmarks Højdemodel 0,4 m — `dk_fund_og_fortidsminder_dhm`

Priorité **1** · type inventaire+lidar · effort faible

- **Classes** : `tumulus`, `dolmen`, `fortification`, `motte`, `rempart`, `amenagement_militaire`, `chemin_creux`, `parcellaire`, `charbonniere`
- **Objets** : Registre national des sites et monuments (fortidsminder). Monuments protégés (fredede) en points ET en emprises polygonales (areal_fredet = emprise du monument, 10-20 m pour un tertre), plus les sites non protégés en points. Types : rundhøj (tertre rond), langhøj, gravrøse, dysse/jættestue (dolmens), borg/voldsted (mottes, sites fortifiés), skanse/befæstning, forsvarsvold, hulvej (chemins creux), marksystem (parcellaires), kultanlæg…
- **Effectif** : WFS interrogé le 2026-10-29 : 35 170 points protégés + 189 185 points non protégés, 35 181 polygones protégés, 7 473 lignes. Protégés : rundhøj 24 550, langhøj 1 650, gravrøse 983, borg/voldsted 550, skanse 225, dysse ou jættestue 159, befæstning 145, hulvej 115. Non protégés : rundhøj 66 825 (en majorité arasés), marksystem 1 803, hulvej 1 446, langhøj 1 881, borg/voldsted 382.
- **Géométrie** : mixte
- **Précision** : Les monuments protégés ont une emprise polygonale relevée (échantillon : tertres de 10 × 20 m bien centrés), qualité d'Irlande ou mieux. Points non protégés de qualité variable (beaucoup de tertres arasés, invisibles sur le MNT). Typologie normalisée (champ anlaegstype) et datation.
- **Inventaire** : https://www.kulturarv.dk/ffpublic/wfs?service=WFS&version=1.0.0&request=GetCapabilities — format WFS GeoServer (GML, JSON, CSV), couches punkt_fredet / punkt_ikkefredet / areal_fredet / linie_alle…, EPSG:25832 ; licence : CC0 pour les données textuelles et géographiques (page « Rettigheder til data » de SLKS) ; photos et documents CC BY-NC-ND, à ne pas reprendre ; accès : WFS/WMS
- **LiDAR** : Danmarks Højdemodel (DHM/Terræn, DHM/Overflade, nuage de points) (https://dataforsyningen.dk/data/930) — 0.4 m, 8 pts/m² ; produits : LAZ classé, MNT, MNS ; années : 2014-2015 (4-5 pts/m²), puis mises à jour depuis 2018 (8 pts/m²), dont 2023 ; couverture : Danemark entier ; mise à jour par cinquièmes du territoire (le millésime 2023 couvre surtout le sud-est du Jutland, la Fionie, Lolland-Falster et le Djursland) ; licence : Conditions danoises « Vilkår for brug af frie geografiske data » : usage libre, y compris commercial, avec mention de la source (CC BY 4.0 annoncé par des tiers, non lu dans le texte officiel) ; accès : Téléchargement FTP, WMS et WCS Dataforsyningen ; jeton gratuit nécessaire pour GetMap (testé : « User not authorized » sans jeton)
- **Indices publiés** : ombrage du terrain (dhm_terraen_skyggekort, lumière NO) [WMS (jeton gratuit)] https://api.dataforsyningen.dk/dhm_DAF?service=WMS&request=GetCapabilities ; ombrage de surface (dhm_overflade_skyggekort) [WMS (jeton gratuit)] https://api.dataforsyningen.dk/dhm_DAF?service=WMS&request=GetCapabilities
- **Avec notre chaîne** : Filtrer areal_fredet sur anlaegstype (Rundhøj, Langhøj, Dysse, Borg/Voldsted…) : les polygones sont déjà des emprises, donc pas de SAM pour les tertres, seulement une revue de recalage. Télécharger les dalles DHM 0,4 m sur des zones denses en tertres (forêts et landes du Jutland), rééchantillonner à 0,5-1 m et générer le LD. Les points non protégés servent de négatifs difficiles ou d'exclusions (tertres arasés).
- **Apport** : Plus gros gisement ouvert de tumulus vu jusqu'ici (24 550 tertres protégés en polygones, CC0), sur un MNT de 0,4 m. Il couvre la cible prioritaire tumulus et ajoute mottes/voldsteder, chemins creux et parcellaires.
- **Risques** : Les tertres arasés des champs (rundhøj non protégés) ne se voient pas sur le relief : il faut les exclure. Biais de paysage (plaines agricoles danoises, morphologie des tertres de l'âge du bronze). Les emprises polygonales ne couvrent pas toujours exactement le pied du tertre. Jeton Dataforsyningen requis pour le WMS.
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — Interrogation du WFS kulturarv.dk (GetCapabilities ; comptage resultType=hits ; export CSV du champ anlaegstype pour les 224 355 points ; échantillon d'areal_fredet près de 553 650 E / 6 297 150 N EPSG:25832 avec 13 polygones de rundhøj de 10 à 20 m). Licence CC0 lue dans la page « Rettigheder til data » de slks.dk. GetCapabilities du WMS DHM vérifié ; GetMap refusé sans jeton. Densité et années DHM lues dans les résultats de recherche (Klimadatastyrelsen, Dataforsyningen) mais pas sur la fiche produit, qui ne s'est pas rendue (page JavaScript).

## Allemagne (DE)

**LiDAR et indices disponibles.** Länder hétérogènes. Schleswig-Holstein : DGM1 1 m, CC BY 4.0, mosaïque 2005-2025 (index GeoJSON de téléchargement). Brandebourg : LAZ + DGM1, dl-de/by-2-0, **ombrage `dgmshade` en WMS** (https://isk.geobasis-bb.de/mapproxy/dgm/service/wms) et ombrage coloré téléchargeable. Bavière : DGM1 ouvert depuis 2023, **relief oblique et relief combiné en WMS** (https://geoservices.bayern.de/od/wms/dgm/v1/relief). Densités non publiées.

### Schleswig-Holstein — Denkmalliste unbeweglicher archäologischer Kulturdenkmale (ALSH) + DGM1 LVermGeo SH — `de_sh_alsh_denkmalliste_archeo`

Priorité **1** · type inventaire+lidar · effort faible · Schleswig-Holstein

- **Classes** : `tumulus`, `dolmen`, `megalithe`, `motte`, `enceinte`, `fortification`, `parcellaire`, `voie`, `digue`, `nouvelle:tertre_habitat`
- **Objets** : Liste officielle des monuments archéologiques classés du Land (Archäologisches Landesamt SH) : tumulus (Grabhügel), champs de tumulus, tombes mégalithiques (Langbett = long barrow, Rundhügel), mottes castrales (Turmhügelburg), tertres d'habitat (Warft/Fething), enceintes (Ringwall, Abschnittswall), châteaux, voies, champs fossiles (Altacker), digues, Landwehr, Schanzen, épaves, pierres à cupules.
- **Effectif** : 3 669 monuments (export JSON du 2026-08-21), 3 668 avec géométrie : 2 609 Grabhügel + 56 Grabhügelfeld, 221 Megalithgrab (Langbett), 133 Megalithgrab (Rundhügel), 120 Turmhügelburg, 68 Warft + 28 Fething, 35 Ringwall + 4 Abschnittswall, 17 Burg, 12 befestigter Herrensitz, 28 Weg/Straße, 14 Deich, 10 Altacker, 8 Schanze, 4 Landwehr ; non visibles au relief : 52 Schalenstein, 44 Kriegsgrab.
- **Géométrie** : polygones
- **Précision** : MULTIPOLYGON EPSG:25832 dessiné sur l'emprise du monument lui-même (pas une zone tampon) : aire médiane 278 m² pour les Grabhügel (≈ 19 m de diamètre, q25-q75 154-443 m²), 414 m² Langbett, 2 164 m² Turmhügelburg, 14 502 m² Ringwall. Contrôle visuel sur un ombrage du DGM1 2022 (Schönberg, 20 tumulus) : chaque contour épouse un tertre visible. Typologie contrôlée (champ objektbezeichnung), description et justification textuelles par objet.
- **Inventaire** : https://opendata.schleswig-holstein.de/dataset/651d8a33-78a2-43e1-99ad-4308cb130c1f/resource/451993bd-eac1-44e3-8ceb-eab4b310eb91/download/denkmalliste_sh.json — format JSON et CSV (géométrie WKT EWKT SRID=25832), 11 Mo ; déclinaisons par Kreis ; licence : CC0 (Creative Commons Zero, métadonnée DCAT du portail Open Data SH) ; accès : téléchargement
- **LiDAR** : DGM1 Schleswig-Holstein (LVermGeo SH, OpenGBD) (https://geodaten.schleswig-holstein.de/gaialight-sh/_apps/dladownload/dl-dgm1.html) — 1.0 m ; produits : MNT (DGM1, XYZ), DGM5, bDOM (MNS photogrammétrique) ; années : 2005-2025 (mosaïque d'époques) ; couverture : Land entier, dalles de 1 km ; index de téléchargement en masse (GeoJSON) : 3 963 dalles 2025, 3 501 de 2023, 3 331 de 2024, 2 671 de 2022, 548 de 2021, mais 3 550 dalles encore de 2005 (+ ~1 000 de 2006-2007) ; licence : CC BY 4.0 (« © GeoBasis-DE/LVermGeo SH/CC BY 4.0 », page lizenz.html du portail) ; accès : téléchargement libre sans inscription, dalle par dalle (XYZ ASCII ~28 Mo/km²) ou liste de masse GeoJSON
- **Avec notre chaîne** : Polygones utilisables presque tels quels comme masques (pas de recalage de points) : filtrer les types visibles, télécharger les dalles DGM1 couvrant les ~2 900 tumulus/mégalithes (≈ quelques centaines de dalles), generer_ld + slice_zone, revue humaine rapide des contours (quelques contours légèrement décalés ou débordants) ; GPKG direct depuis le JSON (WKT).
- **Apport** : Gisement de tumulus le plus propre trouvé : ~2 900 tumulus/tombes mégalithiques en POLYGONES à l'échelle de l'objet, CC0, plus 120 mottes et 35 enceintes ; corpus tumulus quasi immédiat, comparable voire supérieur au précédent irlandais (pas de SAM nécessaire).
- **Risques** : Près d'un tiers des dalles DGM1 date de 2005 (densité/qualité plus faibles, à vérifier dalle par dalle) ; paysage de plaine nord-allemande (biais de domaine vs forêts françaises) ; inventaire = monuments CLASSÉS (pas exhaustif : tumulus arasés absents, négatifs non garantis) ; Warft/Fething souvent bâtis ; aucun ombrage servi par le portail (à calculer).
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — Inventaire téléchargé (JSON 11 Mo) et analysé : comptes par type, type de géométrie, aires. Licence CC0 lue dans l'API CKAN du portail opendata.schleswig-holstein.de. Portail DGM1 ouvert, page de licence CC BY 4.0 lue, index GeoJSON des dalles téléchargé (dates comptées), une dalle 2022 téléchargée pour la vignette. Densité de points non publiée sur le portail.

![Ombrage multidirectionnel (calculé par nous) du DGM1 2022, dalle 32_596_5948, emprise x 596280-596740 / y 5948520-5948900 EPSG:25832 (Schönberg) ; en rouge les polygones des Grabhügel aKD-ALSH-001037 à 001054 de la Denkmalliste — barre 100 m](images/de_sh_alsh_denkmalliste_archeo_1.png)

*Ombrage multidirectionnel (calculé par nous) du DGM1 2022, dalle 32_596_5948, emprise x 596280-596740 / y 5948520-5948900 EPSG:25832 (Schönberg) ; en rouge les polygones des Grabhügel aKD-ALSH-001037 à 001054 de la Denkmalliste — barre 100 m* — MNT © GeoBasis-DE/LVermGeo SH, CC BY 4.0 (données modifiées : ombrage) ; contours ALSH Denkmalliste, CC0 (https://geodaten.schleswig-holstein.de/gaialight-sh/_apps/dladownload/massen.php?file=dgm1_32_596_5948_1_sh_2022.xyz&id=2&live=2022&km=32590_5940)

### Brandenburg — Bodendenkmale BLDAM (WFS) + DGM1 LGB — `de_bb_bldam_bodendenkmale`

Priorité **2** · type inventaire+lidar · effort moyen · Brandebourg

- **Classes** : `enceinte`, `fortification`, `tumulus`, `motte`, `rempart`
- **Objets** : Monuments archéologiques inscrits à la Denkmalliste du Brandebourg : surfaces des Bodendenkmale numérotés, points des monuments VISIBLES en surface (oberirdisch) avec description complète (ex. Burgwall slave d'Alt-Galow : éperon à trois fossés et rempart circulaire de 50 m), zones de protection de fouille.
- **Effectif** : WFS (comptes numberMatched du 2026-10-29) : 12 370 Bodendenkmal-Flächen, 621 Bodendenkmal-Oberirdisch-Punkte (visibles, décrits), + couche Grabungsschutzgebiete.
- **Géométrie** : mixte
- **Précision** : Points précis (coordonnées EPSG:25833 au cm, placés sur l'objet) pour les 621 monuments visibles ; surfaces = périmètres de protection (souvent plus larges que l'objet). Pas de champ typologique : type à extraire du texte « beschreibung » (Burgwall, Hügelgrab, Turmhügel…).
- **Inventaire** : https://gis-bldam-brandenburg.de/ows/bodendenkmale?Service=WFS&Request=GetCapabilities — format WFS 1.1/2.0 (GML) ; aussi INSPIRE WFS https://gis-bldam-brandenburg.de/inspire/wfs_ps_bodendenkmale ; licence : Conditions d'utilisation BLDAM : usage interne privé/professionnel seulement, transmission à des tiers et publication interdites sans accord écrit préalable du BLDAM ; mention « © Denkmaldaten/BLDAM <année> » ; accès : WFS/WMS
- **LiDAR** : DGM1 Brandenburg (LGB, GEOBROKER) (https://geobasis-bb.de/lgb/de/geodaten/3d-produkte/gelaendemodell/) — 1.0 m ; produits : LAZ, MNT (XYZ, GRID-ASCII, TIFF), ombrage TIFF ; années : 2014-2021 (historique), cycle triennal depuis ; couverture : Land entier, mise à jour tous les 3 ans (DGM historique 2014-2021 figé) ; licence : dl-de/by-2-0 (« © GeoBasis-DE/LGB, dl-de/by-2-0 », lu dans les AccessConstraints du WMS DGM) ; accès : téléchargement gratuit GEOBROKER + WMS/WMTS/WCS
- **Indices publiés** : ombrage du DGM1 (couche dgmshade) [WMS] https://isk.geobasis-bb.de/mapproxy/dgm/service/wms?SERVICE=WMS&REQUEST=GetCapabilities ; Schummerung (ombrage) colorée [téléchargement] https://geobasis-bb.de/lgb/de/geodaten/3d-produkte/gelaendemodell/
- **Avec notre chaîne** : Demander l'accord écrit du BLDAM (entraînement + diffusion d'un modèle) ; extraire les 621 points visibles, typer par mots-clés dans les descriptions, recalage humain sur l'ombrage DGM1 + SAM ; les 12 370 surfaces servent surtout de masque d'exclusion/négatifs à éviter.
- **Apport** : Points visibles bien placés et décrits (enceintes slaves, éperons barrés, tumulus) sur un MNT ouvert d'excellente qualité avec ombrage servi ; Brandebourg = aussi des milliers de charbonnières relictes publiées (Raab, Bonhage).
- **Risques** : Licence de l'inventaire bloquante sans accord (publication interdite) ; typologie en texte libre ; 621 objets toutes classes confondues (effectif par classe modeste) ; surfaces = périmètres juridiques.
- **Précédents ML** : Bonhage et al. 2021, Mask R-CNN pour charbonnières relictes (RCH) sur MNT LiDAR du Brandebourg, Archaeological Prospection 28(2) : https://doi.org/10.1002/arp.1806 (données non publiées)
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — Page Geoinformationen du nœud BLDAM lue (URLs WMS/WFS), GetCapabilities du WFS interrogé, comptes resultType=hits, 3 entités lues ; Nutzungsbedingungen lues intégralement. WMS DGM LGB interrogé (licence dl-de/by-2-0 dans les métadonnées), page produit DGM LGB lue. Densité LiDAR non publiée.

![Couche dgmshade (ombrage DGM1) sur le Burgwall d'Alt-Galow (Uckermark), emprise x 441970-442870 / y 5871040-5871680 EPSG:25833 : éperon barré par trois fossés à l'est (milieu de l'image)](images/de_bb_bldam_bodendenkmale_1.png)

*Couche dgmshade (ombrage DGM1) sur le Burgwall d'Alt-Galow (Uckermark), emprise x 441970-442870 / y 5871040-5871680 EPSG:25833 : éperon barré par trois fossés à l'est (milieu de l'image)* — © GeoBasis-DE/LGB, dl-de/by-2-0 (https://isk.geobasis-bb.de/mapproxy/dgm/service/wms?SERVICE=WMS&VERSION=1.1.1&REQUEST=GetMap&LAYERS=dgmshade&STYLES=&SRS=EPSG:25833&BBOX=441970,5871040,442870,5871680&WIDTH=675&HEIGHT=480&FORMAT=image/png)

### Bavière — Bodendenkmäler BLfD (WMS) + DGM1 et Geländerelief LDBV — `de_by_blfd_bodendenkmal_dgm1_relief`

Priorité **3** · type inventaire+lidar · effort élevé · Bavière

- **Classes** : `tumulus`, `enceinte`, `fortification`, `motte`, `parcellaire`, `voie`
- **Objets** : Cartographie des Bodendenkmäler inscrits à la Denkmalliste bavaroise (BayDSchG), mise à jour quotidienne ; uniquement servie en image (WMS).
- **Effectif** : Non dénombrable : la couche bodendenkmalO n'est servie qu'en WMS (raster), aucun WFS trouvé (le chemin od/wfs renvoie 404).
- **Géométrie** : polygones
- **Précision** : Périmètres de protection en image, sans attributs exploitables hors GetFeatureInfo ; pas de typologie accessible en masse.
- **Inventaire** : https://geoservices.bayern.de/od/wms/gdi/v1/denkmal?SERVICE=WMS&REQUEST=GetCapabilities — format WMS (couches bodendenkmalO, einzeldenkmalO, bauensembleO…) ; licence : CC BY-ND 4.0 (« © BLfD », fiche du géocatalogue) — pas de dérivé ; accès : WFS/WMS
- **LiDAR** : DGM1 Bayern (LDBV, OpenData depuis 2023) (https://geodaten.bayern.de/opengeodata/OpenDataDetail.html?pn=dgm1) — 1.0 m ; produits : MNT (GeoTIFF 1 m) ; années : None ; couverture : Land entier, dalles GeoTIFF 1 km (fichiers metalink par commune, sha-256) ; licence : CC BY 4.0 annoncé pour le WMS relief (AccessConstraints) ; données OpenData bavaroises sous CC BY 4.0 ou CC BY-ND 4.0 selon produit (communiqué du gouvernement) ; accès : téléchargement libre (metalink → download1/2.bayernwolke.de)
- **Indices publiés** : relief oblique (by_relief_schraeglicht) et relief combiné (by_relief_kombiniert) [WMS] https://geoservices.bayern.de/od/wms/dgm/v1/relief?SERVICE=WMS&REQUEST=GetCapabilities
- **Avec notre chaîne** : Inventaire inutilisable en masse (raster, CC BY-ND) : ne servirait qu'à orienter une digitalisation humaine ; le DGM1 et le relief WMS sont en revanche directement exploitables pour toute zone annotée par ailleurs (tumulus, Viereckschanzen, terrasses).
- **Apport** : Grand Land à DGM1 ouvert et relief servi (terrasses agraires, enceintes nettement visibles) ; utile comme réservoir de MNT pour des corpus ultérieurs ou des négatifs.
- **Risques** : Licence ND de l'inventaire ; aucune géométrie vecteur ; WMS relief instable (erreurs intermittentes « Leider ist ein Fehler aufgetreten », réessayer).
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — GetCapabilities du WMS denkmal lu (couches, résumé) ; test WFS 404 ; licence CC BY-ND 4.0 vue dans la fiche du géocatalogue (résultat de recherche, catalogue GDI-DE injoignable en direct). WMS relief interrogé (couches, CC BY 4.0) ; un metalink DGM1 téléchargé (dalles 698_5332 etc.). Page produit DGM1 non lisible (JS) : licence propre du DGM1 non lue.

![WMS relief oblique (by_relief_schraeglicht), emprise lon 11.038-11.062 / lat 50.092-50.105 EPSG:4326, secteur du Staffelberg au NE de Bad Staffelstein : terrasses agraires et rebords de plateau](images/de_by_blfd_bodendenkmal_dgm1_relief_1.png)

*WMS relief oblique (by_relief_schraeglicht), emprise lon 11.038-11.062 / lat 50.092-50.105 EPSG:4326, secteur du Staffelberg au NE de Bad Staffelstein : terrasses agraires et rebords de plateau* — Bayerische Vermessungsverwaltung – www.geodaten.bayern.de, CC BY 4.0 (https://geoservices.bayern.de/od/wms/dgm/v1/relief?SERVICE=WMS&VERSION=1.1.1&REQUEST=GetMap&LAYERS=by_relief_schraeglicht&STYLES=&SRS=EPSG:4326&BBOX=11.038,50.092,11.062,50.105&WIDTH=640&HEIGHT=500&FORMAT=image/png)

### Saxe — Dataset for object detection of charcoal production sites (TU Dresden, OPARA) — `de_sn_opara_charbonnieres_erzgebirge`

Priorité **3** · type jeu_annote_ml · effort moyen · Saxe (Erzgebirgskreis)

- **Classes** : `charbonniere`
- **Objets** : Annotations de places de charbonnage historiques sur dérivés de MNT LiDAR (canaux ombrage, pente, SVF), découpées en train/valid/test, avec poids entraînés et configs MMDetection 2.28.2 et réglages RVT.
- **Effectif** : Non indiqué sur la page (archive de 2,05 Go non téléchargée).
- **Géométrie** : masques raster
- **Précision** : Annotations expertes pour détection d'objets (format exact — boîtes ou polygones — non précisé sur la page).
- **Inventaire** : https://doi.org/10.25532/OPARA-1051 — format ZIP 2,05 Go (images 3 canaux + annotations + poids) + rvt_settings.json ; licence : CC BY-NC-SA 4.0 ; accès : téléchargement
- **Avec notre chaîne** : Convertir les annotations vers notre format, recalculer nos indices (LD) depuis le DGM1 saxon plutôt que réutiliser leurs tuiles 3 canaux ; licence NC-SA à arbitrer avant tout usage.
- **Apport** : Jeu ML prêt d'un domaine montagnard forestier proche des Vosges ; utile comme banc de comparaison externe pour notre classe charbonniere.
- **Risques** : NC-SA incompatible avec un modèle redistribué sans accord ; classe déjà bien couverte chez nous ; effectif non vérifié.
- **Précédents ML** : Rünger, Neubauer, Zamboni, Van der Maaten-Theunissen, Eltner (TU Dresden), données publiées le 2025-12-18 : https://opara.zih.tu-dresden.de/handle/123456789/1914
- **Vérifié** : inventaire oui, LiDAR non, licence oui — Fiche OPARA lue (auteurs, contenu, fichiers, licence CC BY-NC-SA 4.0). Archive non téléchargée (2 Go) : effectif et format d'annotation inconnus ; DGM1 saxon non vérifié.

## Norvège (NO)

**LiDAR et indices disponibles.** Høydedata (Kartverket) : LAZ classé, DTM 1 m CC BY 4.0 sur quasi toute la partie habitée et forestière (projets FKB-Laser depuis ~2010) ; **ombrage (skyggerelieff) et relief local en niveaux de gris en WMS** (https://wms.geonorge.no/skwms1/wms.hoyde-dtm-nhm-25833) — le seul « relief local » publié du panorama.

### Kulturminner – Lokaliteter, Enkeltminner (Riksantikvaren/Askeladden) + Høydedata DTM 1 m (Kartverket) — `no_askeladden_hoydedata`

Priorité **1** · type inventaire+lidar · effort moyen

- **Classes** : `tumulus`, `charbonniere`, `chemin_creux`, `nouvelle:fosse_a_charbon`, `nouvelle:fosse_de_chasse`, `fortification`
- **Objets** : Base nationale des monuments (Askeladden), données ouvertes : localités et monuments individuels (enkeltminner) en polygones, avec type codé (enkeltminneart), datation, protection, description libre et qualité de position (méthode de mesure, précision en cm).
- **Effectif** : Comptes WFS du 2026-10-29 : 476 556 enkeltminner, 295 109 lokaliteter. Par code : 1702 gravhaug (tertre) 24 926 ; 1703 gravrøys (cairn) 25 907 ; 1701 2 320 ; 2322 kullmile (charbonnière en meule) 4 886 ; 2321 kullgrop (fosse à charbon) 40 713 ; 2016 hulvei 2 384. Fosses de chasse non comptées (code non identifié).
- **Géométrie** : polygones
- **Précision** : Emprises polygonales de chaque monument. Précision annoncée par objet (nøyaktighet, échantillon : 0,5 à 10 m ; 200 cm fréquent pour les kullmiler récentes). Description libre riche (diamètre, hauteur).
- **Inventaire** : https://wfs.geonorge.no/skwms1/wfs.kulturminner?service=WFS&request=GetCapabilities&version=2.0.0 — format WFS 2.0 (GML 3.2, EPSG:4258/25832/25833) ; téléchargement Geonorge FGDB, GML, PostGIS, SOSI par fylke/kommune/pays ; licence : NLOD (Norsk lisens for offentlige data) 1.0 d'après la fiche Geonorge ; compatible CC BY 4.0 ; accès : WFS/WMS
- **LiDAR** : Høydedata – DTM1 national (Kartverket, hoydedata.no) (https://data.norge.no/en/datasets/1a7327eb-1fa5-3432-8dea-fc198a5ede13/hoyde-dtm1) — 1.0 m ; produits : LAZ classé, MNT, MNS ; années : projets FKB-Laser depuis ~2010 (FKB-Laser 3.0 depuis 2016) ; couverture : 1 m là où des projets laser existent (quasi toute la partie habitée et forestière) ; DTM 10 m complet ; licence : CC BY 4.0 ; accès : téléchargement hoydedata.no et flux Atom GeoTIFF Geonorge (dalles de 15 km), WMS
- **Indices publiés** : skyggerelieff (ombrage) [WMS] https://wms.geonorge.no/skwms1/wms.hoyde-dtm-nhm-25833?service=WMS&request=GetCapabilities ; relief local en niveaux de gris (Høydedata laser DTM prosjekt, lokal høyde gråtone) [WMS] https://data.norge.no/en/data-services/93a2605f-85df-3693-9d42-5db67b3e504f/hoydedata-laser-digital-terrengmodell-prosjekt-lokal-hoyde-gratone-wms
- **Avec notre chaîne** : Télécharger les enkeltminner (Geonorge par fylke) ; filtrer sur enkeltminneart (1702, 1703, 2322, 2321, 2016, fosses de chasse), synlig = true et nøyaktighet ≤ 500 cm. Les polygones servent de propositions à revoir (pas de SAM pour les tertres bien délimités). DTM 1 m par hoydedata.no, puis LD.
- **Apport** : Dizaines de milliers de tertres et cairns, ~5 000 charbonnières en meule et 40 000 fosses à charbon, en polygones, sous licence ouverte avec un DTM 1 m CC BY : un renfort direct pour tumulus et charbonnière, et une source de fosses (classes nouvelles).
- **Risques** : DTM national à 1 m (dalles 0,25-0,5 m seulement par projet). Beaucoup de cairns sur affleurements rocheux (faux positifs géologiques). Codes enkeltminneart à décoder (liste de codes SOSI non obtenue). La fiche de licence lue est celle de l'instance de test de Geonorge.
- **Précédents ML** : Trier, Reksten & Løseth 2021, Faster R-CNN tertres / fosses de chasse / charbonnières (IJAEOG 95), https://nr.no/publikasjon/1841017/ ; projet CultSearcher (NR), https://www.nr.no/en/projects/cultsearcher
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — WFS geonorge interrogé (comptes resultType=hits, filtres FES par code, échantillon de 500 enkeltminner près de Larvik avec descriptions pour identifier les codes). Licence NLOD lue sur la fiche Geonorge (instance geonetworktest). Licence CC BY 4.0 du DTM1 lue sur data.norge.no. WMS skyggerelieff testé (GetMap PNG OK).

![Ombrage DTM (skyggerelieff) avec les polygones Askeladden de gravhauger (orange), près de Larvik (Vestfold) — emprise 217750,6558850 à 218250,6559350, EPSG:25833, 500 × 500 m](images/no_askeladden_hoydedata_1.jpg)

*Ombrage DTM (skyggerelieff) avec les polygones Askeladden de gravhauger (orange), près de Larvik (Vestfold) — emprise 217750,6558850 à 218250,6559350, EPSG:25833, 500 × 500 m* — Kartverket (CC BY 4.0) ; polygones Riksantikvaren (NLOD) (https://wms.geonorge.no/skwms1/wms.hoyde-dtm-nhm-25833?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS=NHM_DTM_25833:skyggerelieff&STYLES=&CRS=EPSG:25833&BBOX=217750,6558850,218250,6559350&WIDTH=700&HEIGHT=700&FORMAT=image/png)

## Suède (SE)

**LiDAR et indices disponibles.** Lantmäteriet : Markhöjdmodell grille 1 m et Laserdata skog (1-2 pts/m², ~75 % du territoire) en CC0 à redevance nulle ; l'ombrage officiel (Markhöjdmodell Visning) est payant. Le jeu SLU fournit 11 indices précalculés (hillshade, courbures, max elevation deviation…) sur ses zones d'étude.

### Kulturmiljöregistret – Kulturhistoriska lämningar (RAÄ) + Markhöjdmodell 1 m (Lantmäteriet) — `se_kmr_lamningar_markhojdmodell`

Priorité **1** · type inventaire+lidar · effort moyen

- **Classes** : `charbonniere`, `tumulus`, `parcellaire`, `fortification`, `chemin_creux`, `extraction`, `four`, `ferrier`, `nouvelle:fosse_de_chasse`, `nouvelle:four_a_goudron`
- **Objets** : Registre national de tous les vestiges connus (fornlämningar et övriga kulturhistoriska lämningar), sur terre et sous l'eau. Typologie fine (lämningstyp) : kolningsanläggning (charbonnière), röse/hög/stensättning/gravfält (tombes), fångstgrop (fosse de chasse), fossil åker/röjningsröse (parcellaires, épierrements), fornborg (enceinte de hauteur), hålväg/färdväg, gruvhål, blästbrukslämning (sidérurgie), tjärdal (fosse à goudron), kalkugn…
- **Effectif** : Effectif national non compté (fichier national de 2,1 Go non téléchargé, mis à jour chaque nuit). Échantillon de la commune forestière de Skinnskatteberg : 780 vestiges, dont 98 zones minières, 35 gruvhål, 33 hyttområde, 32 kolningsanläggningar, 20 fossil åker et 7 fångstgropar. Ordre de grandeur national : plusieurs centaines de milliers (Skog och historia seul en a documenté ~200 000).
- **Géométrie** : mixte
- **Précision** : Point si le vestige fait moins de 20 m, ligne pour les hålvägar, polygone au-delà. Chaque vestige porte une qualité de position (BRA ≤ 1 m, SÄMRE ≤ 5 m, DÅLIG ≥ 10 m) et un rayon d'incertitude en mètres. Dans les échantillons, l'essentiel est DÅLIG (relevés analogiques de 1938-2005, ±10-20 m), d'où un recalage humain indispensable. La méthode de relevé (GPS, RTK, laserdata) sert de filtre.
- **Inventaire** : https://pub.raa.se/nedladdning/datauttag/lamningar_v1/ — format GeoPackage (pays, län, kommun ; tables lamning, egenskap, point/linestring/polygon, lägesosäkerhet), WMS ; EPSG:3006 ; licence : Domaine public : « omfattas inte av upphovsrätt och är fritt att använda (Public Domain) », citation de RAÄ et de la date souhaitée ; accès : téléchargement
- **LiDAR** : Markhöjdmodell Nedladdning grid 1+ ; Laserdata Nedladdning skog (https://www.lantmateriet.se/oppnadata) — 1.0 m, 1.5 pts/m² ; produits : LAZ classé, MNT ; années : 2009 à aujourd'hui (Laserdata skog depuis 2018, 1-2 pts/m²) ; couverture : Suède entière (grille 1 m) ; Laserdata skog ~75 % du territoire ; licence : CC0 (page Öppna data de Lantmäteriet) ; redevance de 0 kr pour la grille 1 m et pour Laserdata skog (barème du 2026-10-20) ; Laserdata skog soumis à des conditions d'utilisation à accepter ; accès : STAC-API (COG pour le MNT, LAZ COPC pour le nuage), inscription Geotorget requise
- **Indices publiés** : Markhöjdmodell Visning (ombrage en niveaux de gris) [WMS payant (60 500 kr/an), à recalculer nous-mêmes]
- **Avec notre chaîne** : Télécharger les GeoPackage par län ; filtrer sur lämningstyp, placering = « synlig ovan mark », aktualitetstatus = « bekräftad i fält » et inmatningskvalitet (BRA/SÄMRE d'abord). Rapatrier le MNT 1 m par STAC, générer le LD 1 m. Recaler les points DÅLIG à la main comme en Irlande, puis SAM. Croiser avec les détections IA de Skogsstyrelsen (entrée se_skogsstyrelsen_dvis_skog_och_historia) pour proposer les positions.
- **Apport** : Inventaire national exhaustif, typé et dans le domaine public, avec un MNT 1 m en CC0 : idéal pour les charbonnières (déjà couvertes en France, ici sous d'autres climats) et pour des classes nouvelles (fosses de chasse, fosses à goudron, cairns, parcellaires fossiles, fornborgar).
- **Risques** : Précision de position souvent ≥ 10 m. MNT 1 m et 1-2 pts/m² en forêt, plus grossiers que nos 0,5 m (les petits vestiges, fosses de moins de 3 m, sont limites). Typologies scandinaves (cairns de pierre, fångstgropar) différentes des formes françaises. Une partie des descriptions manque selon le län (jusqu'à 75 % en Västerbotten). Accès au MNT après inscription.
- **Précédents ML** : Davis & Lundin 2021, RetinaNet sur charbonnières (Jönköping), https://www.mdpi.com/2072-4292/13/18/3680 ; Lidberg et al. 2024, fosses de chasse (cf. se_slu_hunting_pits_ml)
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — Listing de pub.raa.se (GeoPackage national de 2,1 Go du 2026-10-29, fichiers par län et par kommun). Deux GeoPackage communaux téléchargés (Partille 432 Ko, Skinnskatteberg 3,3 Mo) et lus (schéma, types, qualité de position). Description produit RAÄ du 2025-09-30 lue (licence domaine public, marges d'erreur par méthode). Lantmäteriet : page Öppna data (CC0) et barème PDF (Markhöjdmodell Nedladdning 1 m, 0 kr, COG via STAC ; Laserdata skog 0 kr ; Visning payant).

### Skogsstyrelsen : détections IA DVIS (kolbottnar, fångstgropar) + inventaire Skog och historia — `se_skogsstyrelsen_dvis_skog_och_historia`

Priorité **1** · type inventaire+lidar · effort moyen

- **Classes** : `charbonniere`, `nouvelle:fosse_de_chasse`, `parcellaire`, `tumulus`, `nouvelle:four_a_goudron`
- **Objets** : 1) Projet DVIS / Nationellt skogsdatalabb (Skogsstyrelsen + SLU) : vestiges détectés par IA sur le LiDAR national, en points avec coordonnées : charbonnières (KolbottenAI, non validées, avec une valeur d'indication), fosses de chasse (FangstgropAI, « Valideradpunkt », avec distance au KMR), lignes d'aménagements préhistoriques (« Förhistoriska lägen »). 2) Inventaire de terrain Skog och historia (fin des années 1990-2000) : ~200 000 vestiges en forêt, surtout liés à l'exploitation forestière.
- **Effectif** : Comptes REST du 2026-10-29 : KolbottenAI 305 405 points, FangstgropAI 198 979 points. Skog och historia : 68 292 points, 5 446 lignes, 24 611 polygones, dont 25 438 kolningsanläggningar, 2 776 röjningsrösen, 1 713 fångstgropar, 671 fossil åker et 2 710 sites de « kemisk industri » (fosses à goudron, entre autres).
- **Géométrie** : mixte
- **Précision** : Points IA positionnés sur le LiDAR même (centre de l'objet, quelques mètres), mais ce sont des PRÉDICTIONS : les charbonnières ne sont pas validées, et le statut exact des fosses « validées » reste à confirmer. Skog och historia : positions de terrain de qualité « très variable » selon la notice, données préliminaires non versées au KMR.
- **Inventaire** : https://geodpags.skogsstyrelsen.se/arcgis/rest/services/Geodataportal/GeodataportalVisaDVIS/MapServer — format ArcGIS REST/WMS ; GeoPackage zippé via flux Atom (sksKolbottnar.zip, 21 Mo ; sksSkogoHistoria_gpkg.zip), EPSG:3006 ; licence : CC0 : « Om inget annat anges är Skogsstyrelsens geodata öppna data och är släppta under licensen CC0 » ; flux Atom « no conditions apply » ; accès : téléchargement
- **LiDAR** : Markhöjdmodell 1 m / Laserdata skog (Lantmäteriet) (https://www.lantmateriet.se/oppnadata) — 1.0 m, 1.5 pts/m² ; produits : LAZ classé, MNT ; années : 2018 à aujourd'hui (Laserdata skog) ; couverture : Suède (forêts ~75 % pour Laserdata skog) ; licence : CC0, redevance de 0 kr ; accès : STAC-API après inscription
- **Indices publiés** : aucun ombrage ouvert trouvé chez Skogsstyrelsen ; Markhöjdmodell Visning de Lantmäteriet payant [visionneuse seule]
- **Avec notre chaîne** : Télécharger sksKolbottnar et Skog och historia. Tirer des zones échantillons, faire valider les détections IA par revue humaine sur notre LD (garder les vraies positives, ajouter les oubliées) : c'est notre chaîne auto-labels + revue, déjà rodée sur les dépressions. Croiser avec le KMR (champ KMR_50m) pour séparer les vérités terrain des pseudo-labels.
- **Apport** : Plus de 500 000 pseudo-labels charbonnières et fosses de chasse positionnés sur le relief, en CC0, plus 25 000 charbonnières inventoriées sur le terrain : idéal pour pré-entraîner, puis renforcer les classes charbonnière, fosse et dépression avec des milieux boréaux.
- **Risques** : Ce sont des sorties de modèle : les erreurs systématiques du détecteur suédois passeraient dans le nôtre si on ne les revoit pas (étude Skogssällskapet : premiers résultats SAM/YOLO jugés insuffisants sans post-traitement). MNT 1 m seulement. Le sens exact de « Validerad » pour les fosses n'est pas documenté. Zip de 21 Mo non ouvert, schéma du GeoPackage non vérifié.
- **Précédents ML** : Projet DVIS / Nationellt skogsdatalabb (Skogsstyrelsen-SLU, financement Vinnova), article de presse : https://www.dagensps.se/teknik/100-000-nya-kulturlamningar-hittade-med-ny-ai-teknik/
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — Services ArcGIS REST interrogés (couches, champs, returnCountOnly, statistiques groupées par Sakord pour Skog och historia). Flux Atom kolbottnar.xml lu (GeoPackage EPSG:3006, « ej besökt i fält - resultat av AI-modellering ») ; taille par HEAD : 20 976 262 octets. Licence CC0 lue sur la page villkor de skogsstyrelsen.se. Notice Skog och historia (PDF du 2020-08-20) lue. Effectif « 100 000 kolbottnar » de la presse non retenu : le service en compte 305 405.

### Detection of hunting pits using ALS and deep learning (SLU, SND 2023-188) — `se_slu_hunting_pits_ml`

Priorité **1** · type jeu_annote_ml · effort faible · surtout le nord de la Suède

- **Classes** : `nouvelle:fosse_de_chasse`, `circular_depression`
- **Objets** : Fosses de chasse (fångstgropar) digitalisées sur le LiDAR national, avec puces d'entraînement et de test d'indices topographiques à 0,5 m et 1 m (ombrage, courbures, déviation d'altitude, profondeur de dépression…), masques de segmentation et boîtes, zone de démonstration, données lunaires de pré-entraînement, code.
- **Effectif** : 2 519 fosses de chasse digitalisées (11 variables) ; ~15,3 Go au total
- **Géométrie** : masques raster
- **Précision** : Digitalisation sur le MNT 0,5 m : masques au contour de la fosse, compatibles avec notre segmentation. Une seule classe.
- **Inventaire** : https://researchdata.se/en/catalogue/dataset/2023-188 — format puces raster (indices topographiques 0,5 m et 1 m) + masques/boîtes, DOI 10.5878/en98-1b29 ; licence : CC0 1.0 (jeu de données) ; code et figures du dépôt GitHub sous MIT ; accès : téléchargement
- **LiDAR** : Laserdata / MNT 0,5 m dérivé (Lantmäteriet) (https://www.lantmateriet.se/oppnadata) — 0.5 m, 1.5 pts/m² ; produits : MNT ; années : 2018-2022 (Laserdata skog) ; couverture : zones d'étude, surtout dans le nord de la Suède ; licence : CC0 ; accès : inclus dans le jeu (puces)
- **Indices publiés** : 11 indices topographiques précalculés (hillshade, max elevation deviation, courbures, multiscale elevation percentile, spherical std of normal, depth in sink…) [téléchargement] https://researchdata.se/en/catalogue/dataset/2023-188
- **Avec notre chaîne** : Télécharger seulement les puces 0,5 m et les masques (pas les données lunaires). Convertir masques/boîtes en COCO et refaire un LD depuis le MNT si celui-ci est fourni ; sinon redemander les dalles Laserdata autour des fosses pour garder notre représentation. Vérifier la cohérence géographique (fuite train/test) avant de mélanger avec nos zones.
- **Apport** : Jeu ML prêt, CC0, de structures en creux circulaires de 2-5 m : un analogue direct de nos dépressions, mardelles et charbonnières en fosse, utile comme classe nouvelle (fosse de chasse) ou pour renforcer circular_depression.
- **Risques** : Puces sur les indices de l'auteur, pas sur notre LD : il faut recalculer depuis le MNT. Volume de 15 Go. Biais boréal (sols morainiques). Une seule classe, donc peu de négatifs typés.
- **Précédents ML** : Lidberg, Westphal, Brax, Sandström & Östlund 2024, Journal of Field Archaeology 49(6), https://doi.org/10.1080/00934690.2024.2364428 ; code https://github.com/williamlidberg/Detection-of-hunting-pits-using-airborne-laser-scanning-and-deep-learning
- **Vérifié** : inventaire oui, LiDAR non, licence oui — Fiche researchdata.se lue (CC0, 2 519 cas, fichiers 0,5 m/1 m, 15,3 Go, accès libre). Dépôt GitHub interrogé (licence MIT, README, figures). LiDAR source non vérifié en détail (MNT 0,5 m d'après le README).

![Puce d'entraînement : masque de segmentation, ombrage, courbures et autres indices topographiques, et boîtes de fosses de chasse (MNT 0,5 m) — Figure 2 du README](images/se_slu_hunting_pits_ml_1.jpg)

*Puce d'entraînement : masque de segmentation, ombrage, courbures et autres indices topographiques, et boîtes de fosses de chasse (MNT 0,5 m) — Figure 2 du README* — W. Lidberg et al. (SLU), dépôt GitHub sous licence MIT (https://raw.githubusercontent.com/williamlidberg/Detection-of-hunting-pits-using-airborne-laser-scanning-and-deep-learning/main/images/figure_2.png)

![Cratère lunaire (pré-entraînement) et fosse de chasse dans le MNT suédois — Figure 3 du README](images/se_slu_hunting_pits_ml_2.jpg)

*Cratère lunaire (pré-entraînement) et fosse de chasse dans le MNT suédois — Figure 3 du README* — W. Lidberg et al. (SLU), dépôt GitHub sous licence MIT (https://raw.githubusercontent.com/williamlidberg/Detection-of-hunting-pits-using-airborne-laser-scanning-and-deep-learning/main/images/figure_3.png)

## Finlande (FI)

**LiDAR et indices disponibles.** Maanmittauslaitos : MNT 2 m et nuage éclairci à 0,5 pt/m² en CC BY 4.0 ; le nuage 5 pts/m² (depuis 2020) est sous licence MML interdisant la republication ; ombrage en WMTS avec clé API gratuite. Résolution ouverte insuffisante (2 m) sans recalcul depuis le nuage.

### Muinaisjäännösrekisteri (Museovirasto) + laserscanning MML — `fi_muinaisjaannosrekisteri_mml`

Priorité **2** · type inventaire+lidar · effort moyen

- **Classes** : `nouvelle:four_a_goudron`, `charbonniere`, `nouvelle:fosse_de_chasse`, `tumulus`, `fortification`, `circular_depression`
- **Objets** : Registre des antiquités fixes (kiinteät muinaisjäännökset) et autres sites du patrimoine (muu kulttuuriperintökohde), en points et en polygones, typés par type et sous-type : tervahaudat (fosses à goudron), hiilimiilut (charbonnières), pyyntikuopat (fosses de chasse), hautaröykkiöt (cairns funéraires), asumuspainanteet (dépressions d'habitat), muinaislinnat/linnavuoret (enceintes).
- **Effectif** : WFS du 2026-10-29 : 41 821 points et 35 703 polygones d'antiquités fixes ; 10 457 points et 8 059 polygones d'autres sites. Filtres sur le sous-type (points) : tervahaudat 6 805 (+399 autres sites), pyyntikuopat 2 389, hiilimiilut 1 774 (+110), muinaislinnat 93. Dans les 10 000 premiers points : hautaröykkiöt 954, röykkiöt 900, asumuspainanteet 278.
- **Géométrie** : mixte
- **Précision** : Précision typique ±50 m pour les points anciens, ±15 m pour les relevés GPS récents (métadonnées SYKE) ; champ paikannustarkkuus souvent vide. Recalage humain indispensable. Typologie riche et normalisée.
- **Inventaire** : https://geoserver.museovirasto.fi/geoserver/rajapinta_suojellut/wfs?service=WFS&request=GetCapabilities&version=2.0.0 — format WFS GeoServer (muinaisjaannos_piste/alue, muu_kulttuuriperintokohde_piste/alue…), EPSG:3067 ; plafond de 10 000 objets par requête ; licence : CC BY 4.0 (page des données spatiales de Museovirasto) ; accès : WFS/WMS
- **LiDAR** : Laserkeilausaineisto 5 p / 0,5 p et Korkeusmalli 2 m (Maanmittauslaitos) (https://www.maanmittauslaitos.fi/en/e-services/open-data-file-download-service) — 2.0 m, 5 pts/m² ; produits : LAZ classé, MNT ; années : 2008-2019 (ancien, ~0,5-1 pt/m²) ; 2020 à aujourd'hui (5 pts/m²) ; couverture : Finlande entière (programme national de scannage 5 p depuis 2020, couverture progressive) ; licence : Ouverts en CC BY 4.0 : MNT 2 m et nuage éclairci 0,5 pt/m². Le nuage 5 pts/m² est sous licence MML : libre à l'intérieur de l'organisation, interdit de publication « tel quel ou à précision équivalente » ; accès : service de téléchargement des données ouvertes MML ; 5 p sur licence
- **Indices publiés** : rinnevarjostus (ombrage du MNT 2 m) [WMTS MML (clé API gratuite), couverture partielle]
- **Avec notre chaîne** : Récupérer les points et polygones typés par WFS (pagination par emprise). Pour un LD à 0,5-1 m, il faut le nuage 5 p (licence MML : entraînement interne possible, à vérifier pour la redistribution du modèle). Les 2 m ouverts suffisent tout au plus pour les fosses à goudron (10-20 m) et les enceintes. Recalage humain des points (±15-50 m), puis SAM.
- **Apport** : Gisement unique de fosses à goudron (près de 7 000), plus des charbonnières, fosses de chasse et cairns, en CC BY 4.0. Il couvre la classe nouvelle four_a_goudron et des fosses de chasse.
- **Risques** : Données LiDAR ouvertes trop grossières (2 m ou 0,5 pt/m²). Nuage 5 p sous licence. Précision de localisation faible. Effectifs par sous-type à recompter (plafond de 10 000 par requête ; les filtres CQL ne passent pas avec les caractères accentués).
- **Précédents ML** : Anttiroiko et al. 2023, U-Net fosses à goudron sur ALS haute densité finlandais (Remote Sensing 15(7) 1799), https://doaj.org/article/3b5de5040b0342f0afdd6c2e3632c6cb ; vestiges en toundra de Sápmi (Remote Sensing 13(8) 1599), https://mdpi.com/2072-4292/13/8/1599
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — WFS Museovirasto interrogé (GetCapabilities, totalFeatures, CSV des 10 000 premiers points, filtres CQL par sous-type). Licence CC BY 4.0 de Museovirasto lue dans un résultat de recherche (page kulttuuriympäristön paikkatietoaineistot), pas en ouvrant la page. MML : fiche produit 0,5 p lue (miroir funet, 2021) ; ouverture du MNT 2 m et licence du 5 p lues dans des résultats de recherche (conditions du 10.10.2023), non ouvertes.

## Estonie (EE)

**LiDAR et indices disponibles.** Maa- ja Ruumiamet : LAZ classé et MNT 1 m, vols cycliques depuis 2008, licence ouverte avec attribution (texte complet non lu) ; ombrage (reljeef) en WMS.

### Kultuurimälestiste register (Muinsuskaitseamet) + LiDAR Maa- ja Ruumiamet — `ee_muinsuskaitse_maaamet`

Priorité **2** · type inventaire+lidar · effort élevé

- **Classes** : `tumulus`, `fortification`, `parcellaire`, `ferrier`
- **Objets** : Monuments protégés, dont 6 092 archéologiques, en polygones (zones de protection du monument) : kivikalme (tombes à cairn de pierre), kääbas (tertres), linnus (enceintes), muistsed põllud (champs anciens), rauasulatuskoht (sites de réduction du fer), kultusekivi (pierres à cupules, non visibles sur un MNT).
- **Effectif** : WFS kpo_malestised du 2026-10-29 : 12 520 monuments, dont 6 092 archéologiques ; selon le premier mot du nom : kivikalme 1 823, kultusekivi 1 453, kääbas 939, asulakoht 790, kalmistu 532, linnus 123, muistsed (põllud) 75, rauasulatuskoht 20.
- **Géométrie** : polygones
- **Précision** : Le polygone délimite la zone protégée (souvent plus large que l'objet, voire un groupe de tertres) : utile pour situer, pas comme masque. Typologie seulement dans le nom.
- **Inventaire** : https://gsavalik.envir.ee/geoserver/muinsuskaitse/wfs?service=WFS&request=GetCapabilities&version=2.0.0 — format WFS GeoServer (kpo_malestised…), EPSG:3301 ; registre public register.muinas.ee ; licence : Données ouvertes (mot-clé avaandmed dans la fiche ; WFS sans frais ni contrainte d'accès) ; licence exacte non lue ; accès : WFS/WMS
- **LiDAR** : ALS Maa- ja Ruumiamet (nuage de points, MNT 1 m) (https://geoportaal.maaamet.ee/avaandmete-litsents) — 1.0 m ; produits : LAZ classé, MNT ; années : 2008 à aujourd'hui ; couverture : Estonie entière, vols cycliques depuis 2008 (vols normaux et basse altitude) ; licence : Licence de données ouvertes de Maa-amet (2018) : attribution obligatoire (« Kõrgusandmed: Maa-amet … ») — texte complet non lu ; accès : téléchargement géoportail, WMS
- **Indices publiés** : reljeef (ombrage) [WMS] https://kaart.maaamet.ee/wms/fotokaart?service=WMS&request=GetCapabilities
- **Avec notre chaîne** : Les polygones sont des zones : il faut pointer chaque tertre ou cairn à la main sur le LD (comme pour des points imprécis), puis SAM. Filtrer sur kääbas, kivikalme, linnus et muistsed põllud. Télécharger le MNT 1 m ou le nuage selon la zone.
- **Apport** : Près de 1 000 groupes de tertres (kääbas) et 1 800 cairns, 123 enceintes : de quoi renforcer tumulus et fortification sous un autre faciès (Baltique).
- **Risques** : Zones de protection et non objets. Licence des données du registre non lue. Densité LiDAR non vérifiée. Les kivikalmed sont des aménagements de pierre plats, peu visibles sur un MNT.
- **Vérifié** : inventaire oui, LiDAR oui, licence non — WFS gsavalik.envir.ee interrogé (GetCapabilities : Fees/AccessConstraints « puudub » ; comptes ; export CSV nom + type). Fiche de métadonnées (avaandmed) vue en résultat de recherche. WMS reljeef testé (GetMap OK). Licence Maa-amet : la page redirige vers un PDF (geoportaal.maaruum.ee) non lu ; ouverture du LiDAR depuis 2018 vue dans des résultats de recherche.

![Ombrage Maa-amet (couche reljeef, contraste rehaussé) avec la zone protégée d'un « Kääbaskalmistu » (cimetière à tertres, orange) — emprise 679090,6418377 à 679490,6418777, EPSG:3301 ; le polygone est une zone, pas une emprise d'objet](images/ee_muinsuskaitse_maaamet_1.jpg)

*Ombrage Maa-amet (couche reljeef, contraste rehaussé) avec la zone protégée d'un « Kääbaskalmistu » (cimetière à tertres, orange) — emprise 679090,6418377 à 679490,6418777, EPSG:3301 ; le polygone est une zone, pas une emprise d'objet* — Maa- ja Ruumiamet (données ouvertes, attribution) ; polygone Muinsuskaitseamet (https://kaart.maaamet.ee/wms/fotokaart?SERVICE=WMS&VERSION=1.1.1&REQUEST=GetMap&LAYERS=reljeef&STYLES=&SRS=EPSG:3301&BBOX=679090,6418377,679490,6418777&WIDTH=600&HEIGHT=600&FORMAT=image/png)

## Lettonie (LV)

**LiDAR et indices disponibles.** LĢIA : LAZ classé et MNT, ~4 pts/m², CC BY 4.0 ; aucun indice publié. Lituanie : non vérifié.

### Enceintes baltes : hillforts.eu (Lettonie/Lituanie) + LiDAR LĢIA (Lettonie) — `lv_lt_hillforts_lgia`

Priorité **3** · type inventaire+lidar · effort moyen · Lettonie et Lituanie

- **Classes** : `fortification`, `eperon_barre`, `tumulus`
- **Objets** : Projet associatif hillforts.eu / latvijas-pilskalni.lv : enceintes de hauteur (pilskalni, piliakalniai) de Lettonie et de Lituanie avec coordonnées (KMZ, GeoServer), modèles 3D tirés du LiDAR ouvert, photos. LiDAR national letton (nuage classé) en données ouvertes.
- **Effectif** : Non compté : ~500 modèles 3D d'enceintes lituaniennes annoncés ; KMZ letton de 141 Kio. La Lituanie compterait deux fois plus d'enceintes que la Lettonie (blog du projet).
- **Géométrie** : points
- **Précision** : Points de centre d'enceinte, de précision inconnue ; une enceinte de 50-200 m se recale facilement sur le relief.
- **Inventaire** : https://hillforts.eu/ — format KMZ, XML, GeoServer (geo.hillforts.eu), modèles 3D ; licence : CC BY-SA 4.0 ; accès : téléchargement
- **LiDAR** : LĢIA aerolāzerskenēšana (Lettonie) (https://www.lgia.gov.lv/atvertie-dati) — 1.0 m, 4 pts/m² ; produits : LAZ classé, MNT ; années : 2013-2019 (non vérifié) ; couverture : Lettonie entière ; licence : CC BY 4.0 (données ouvertes LĢIA) ; accès : téléchargement (nuage) ; MNT 1 m listé, ouverture à confirmer
- **Indices publiés** : aucun trouvé [visionneuse seule]
- **Avec notre chaîne** : Récupérer le KMZ letton, recaler chaque enceinte sur un LD calculé depuis le nuage LĢIA, puis SAM. Pour la Lituanie, il faut trouver le LiDAR ouvert (portail geoportal.lt / lidar.chgf.vu.lt, non vérifiés).
- **Apport** : Plusieurs centaines d'enceintes de hauteur et d'éperons barrés (cible fortification) dans un paysage morainique.
- **Risques** : Données associatives en CC BY-SA (le share-alike peut contaminer la redistribution des données dérivées ; à faire valider pour les poids du modèle). GeoServer inaccessible lors du test (HTTP 418). Inventaires officiels (NKMP letton, KVR lituanien) non trouvés en données ouvertes.
- **Vérifié** : inventaire non, LiDAR oui, licence oui — Pages hillforts.eu et opendata.latvijas-pilskalni.lv vues (licence CC BY-SA 4.0 lue). Page des données ouvertes LĢIA lue (CC BY 4.0, ≥ 4 pts/m², MNT 20 m ouvert ; 1 m d'ouverture incertaine). GeoServer geo.hillforts.eu non joignable (418), donc effectifs et géométries non vérifiés ; LiDAR lituanien non vérifié.

## Pays-Bas (NL)

**LiDAR et indices disponibles.** AHN4 (2020-2022) : LAZ classé, MNT/MNS 0,5 m, ~12 pts/m², CC0 ; AHN5 en cours ; le WMS PDOK ne sert qu'une couleur hypsométrique : ombrages et indices à calculer.

### AHN4 (PDOK) + rijksmonumenten archéologiques (RCE) — `nl_ahn_rce_archeologische_rijksmonumenten`

Priorité **2** · type inventaire+lidar · effort moyen

- **Classes** : `tumulus`, `parcellaire`, `motte`, `fortification`, `chemin_creux`
- **Objets** : Monuments nationaux protégés (rijksmonumenten) de catégorie « Archeologie », en points et en contours polygonaux (protection INSPIRE, « mits beschikbaar ») : terrains à tertres (grafheuvels), Celtic fields, mottes, sites fortifiés, etc. La typologie est dans le texte du registre (monumentenregister).
- **Effectif** : 63 073 rijksmonumenten au total, dont ~2 % archéologiques (~1 260, d'après le miroir source.coop) ; échantillon de la Veluwe (emprise 5,70-5,95 E / 52,05-52,25 N) : 81 polygones de rijksmonumenten, dont des dizaines de terrains à tertres (ex. 45170 : « Terrein waarin 3 grafheuvels »).
- **Géométrie** : mixte
- **Précision** : Le polygone est le terrain protégé (il englobe un ou plusieurs tertres) ; la description donne le nombre d'objets. Les tertres sont nets sur l'AHN 0,5 m (image). L'AMK nationale (cartes de valeur archéologique) n'a pas été trouvée en accès ouvert national, seulement des extraits provinciaux en CC0 (Overijssel, Flevoland).
- **Inventaire** : https://api.pdok.nl/rce/beschermde-gebieden-cultuurhistorie/ogc/v1/collections — format OGC API Features (rce_inspire_points, rce_inspire_polygons), GeoParquet (miroir source.coop) ; fiche de chaque monument sur monumentenregister.cultureelerfgoed.nl ; licence : CC0 (miroir source.coop, attribution RCE) ; licence non affichée sur la page OGC API ; accès : API
- **LiDAR** : Actueel Hoogtebestand Nederland AHN4 (AHN5 en cours) (https://data.overheid.nl/dataset/47567-actueel-hoogtebestand-nederland--ahn--dtm) — 0.5 m, 12 pts/m² ; produits : LAZ classé, MNT, MNS ; années : 2020-2022 (AHN4) ; AHN5 2023-2025 en cours ; couverture : Pays-Bas entiers ; licence : CC0 1.0 ; accès : WMS, WCS (DTM 0,5 m), ATOM, téléchargement des nuages LAZ
- **Indices publiés** : aucun ombrage servi (WMS : dtm_05m et dsm_05m en couleur hypsométrique) — à calculer [WMS] https://service.pdok.nl/rws/ahn/wms/v1_0?SERVICE=WMS&request=GetCapabilities&version=1.3.0
- **Avec notre chaîne** : Récupérer les polygones de rijksmonumenten, ne garder que les archéologiques en lisant la fiche de chaque monument (pas d'attribut de type dans l'INSPIRE) ou les données liées RCE, puis pointer chaque tertre dans le polygone sur le LD calculé depuis le WCS DTM 0,5 m (CC0, téléchargement direct par emprise, vérifié), puis SAM.
- **Apport** : MNT 0,5 m CC0 de très bonne qualité, téléchargeable par WCS, et tertres très bien conservés sur la Veluwe et en Drenthe : un renfort tumulus et Celtic fields avec une chaîne simple.
- **Risques** : Effectif modeste (~1 300 terrains archéologiques), typologie non structurée. Les extraits AMK sont provinciaux et de licences diverses. Pas d'ombrage servi.
- **Précédents ML** : WODAN / WODAN2.0 (Verschoof-van der Vaart, Lambers et al. 2020 : tertres, Celtic fields, charbonnières sur la Veluwe), https://www.mdpi.com/2220-9964/9/5/293 ; Heritage Quest (Leiden et Gelderland, science participative Zooniverse), https://universiteitleiden.nl/en/erfgoed-gezocht/veluwe
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — OGC API PDOK interrogée (84 objets dans l'emprise Veluwe, géométries MultiPolygon). Fiche monumentenregister 45170 lue (3 tertres, Hoog Soeren). Licence CC0 de l'AHN DTM lue sur data.overheid.nl ; densité 10-14 pts/m² et produits lus sur ahn.nl (kwaliteitsbeschrijving). WCS testé : DTM 0,5 m de 700 × 700 px téléchargé et ombré localement. Licence CC0 des rijksmonumenten vue seulement sur le miroir source.coop.

![Ombrage multidirectionnel calculé sur l'AHN4 DTM 0,5 m (WCS PDOK), avec le contour du rijksmonument 45170 « Terrein waarin 3 grafheuvels », Pomphul, Hoog Soeren (orange) — emprise RD 188000,469660 à 188350,470010, EPSG:28992](images/nl_ahn_rce_archeologische_rijksmonumenten_1.jpg)

*Ombrage multidirectionnel calculé sur l'AHN4 DTM 0,5 m (WCS PDOK), avec le contour du rijksmonument 45170 « Terrein waarin 3 grafheuvels », Pomphul, Hoog Soeren (orange) — emprise RD 188000,469660 à 188350,470010, EPSG:28992* — AHN / Rijkswaterstaat (CC0) ; contour RCE (https://service.pdok.nl/rws/ahn/wcs/v1_0?SERVICE=WCS&VERSION=2.0.1&REQUEST=GetCoverage&COVERAGEID=dtm_05m&FORMAT=image/tiff&SUBSET=x(188000,188350)&SUBSET=y(469660,470010))

### Later prehistoric land-use intensities : base data (Arnoldussen, Verschoof-van der Vaart et al., DataverseNL) — `nl_dataversenl_celtic_fields_barrows`

Priorité **2** · type jeu_annote_ml · effort faible · 4 zones d'étude de 32,25 km² (Drenthe, Veluwe, Brabant, Limbourg)

- **Classes** : `parcellaire`, `tumulus`
- **Objets** : Couches SIG de l'étude Celtic fields et paléodémographie : Celtic fields cartographiés à la main (polygones) et détections automatiques (YOLOv4, polygones) dans 4 zones, Celtic fields connus, tertres possibles (points ARCHIS et données additionnelles, une couche de polygones), champs d'urnes, habitats.
- **Effectif** : D'après la taille des index .shx : Celtic fields manuels ~72 polygones (4 zones), détections 32fn1 ~660, 12bz1 ~217 ; tertres : ~229 points ARCHIS + ~211 points + 185 polygones additionnels (sur une petite emprise de Drenthe). Facteur ×1,84 sur la surface connue de Celtic fields.
- **Géométrie** : mixte
- **Précision** : Polygones de Celtic fields digitalisés sur l'AHN (cartographie manuelle d'expert), détections issues du modèle. Points de tertres ARCHIS de précision variable.
- **Inventaire** : https://doi.org/10.34894/L7WMNN — format Shapefiles RD New (EPSG:28992) + tableurs, ~3 Mo ; licence : CC0 1.0 ; accès : téléchargement
- **LiDAR** : AHN (PDOK) (https://data.overheid.nl/dataset/47567-actueel-hoogtebestand-nederland--ahn--dtm) — 0.5 m, 12 pts/m² ; produits : LAZ classé, MNT ; années : 2020-2022 (AHN4) ; couverture : Pays-Bas ; licence : CC0 1.0 ; accès : WCS / ATOM
- **Indices publiés** : aucun (à calculer) [WCS]
- **Avec notre chaîne** : Télécharger les shapefiles (quelques Mo), découper l'AHN DTM 0,5 m par WCS sur les 4 zones, générer le LD, revoir les polygones manuels (vérité) et les détections (pseudo-labels), puis découper en tuiles 648 px avec split spatial.
- **Apport** : Rare vérité terrain ouverte de parcellaires fossiles (Celtic fields) en polygones, cible prioritaire, sur un LiDAR CC0 de 0,5 m.
- **Risques** : Petit volume (~70 polygones manuels, mais chacun couvre de nombreuses parcelles). Les détections sont des sorties de modèle. Couverture de 4 × 32 km² seulement. Effectifs estimés à partir de la taille des fichiers, pas en ouvrant les shapefiles.
- **Précédents ML** : Arnoldussen et al. 2023, Archaeological Prospection 30(3), https://doi.org/10.1002/arp.1891 ; WODAN2.0, https://www.mdpi.com/2220-9964/9/5/293
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — API DataverseNL interrogée (licence CC0-1.0, liste et taille des fichiers) ; en-têtes des shapefiles lus par requête Range de 100 octets (type de géométrie, emprise).

## Belgique (BE)

**LiDAR et indices disponibles.** Flandre : DHMV II (2013-2015, 16 pts/m²), LAZ, MNT 1 m, **hillshade et Sky View Factor 25 cm en WMS** (https://geo.api.vlaanderen.be/dhmv/wms) — seul SVF officiel trouvé. Wallonie : LiDAR 2021-2022, LAZ et MNT 0,5 m, CC BY 4.0, ombrages 2013-2014 et 2021-2022 en ArcGIS MapServer.

### Inventaris Onroerend Erfgoed (Flandre) + Digitaal Hoogtemodel Vlaanderen II — `be_vl_dhmv_inventaris_onroerend_erfgoed`

Priorité **2** · type inventaire+lidar · effort moyen · Flandre

- **Classes** : `tumulus`, `motte`, `fortification`, `amenagement_militaire`, `chemin_creux`
- **Objets** : Inventaire du patrimoine immobilier (erfgoedobjecten), avec discipline archéologique, contour polygonal et précision de localisation (ex. « Tot op 15m ») ; couches SIG de l'inventaire scientifique archéologique (gehelen, elementen) ; zones archéologiques établies.
- **Effectif** : 93 660 erfgoedobjecten (toutes disciplines). Recherche plein texte : « grafheuvel » 69 objets, « motte » 625, « schans » 471 (mentions, à trier). Couches SIG : 181 gehelen et 71 elementen archéologiques ; 55 sites archéologiques protégés (ps_bes_arch_site).
- **Géométrie** : polygones
- **Précision** : Contour par objet avec une précision déclarée (exemple à Peer : 5 tertres dans un contour de 2,5 ha, précision 15 m). Les tertres sont nets sur l'ombrage à 25 cm (image).
- **Inventaire** : https://www.vlaanderen.be/datavindplaats/catalogus/wetenschappelijke-inventaris-archeologisch-erfgoed-gehelen — format Shapefile, GeoPackage (Lambert 72/2008), WMS/WFS Mercator ; API JSON inventaris.onroerenderfgoed.be ; licence : Modellicentie voor gratis hergebruik v1.0 (métadonnées de la couche) : réutilisation gratuite, y compris commerciale, avec attribution ; accès : téléchargement
- **LiDAR** : Digitaal Hoogtemodel Vlaanderen II (DHMV II) (https://www.vlaanderen.be/datavindplaats/catalogus/digitaal-hoogtemodel-vlaanderen-ii-dtm-raster-1-m) — 1.0 m, 16 pts/m² ; produits : LAZ classé, MNT, MNS ; années : 2013-2015 ; couverture : Flandre et Bruxelles ; licence : Modellicentie voor gratis hergebruik v1.0 (métadonnées de la DTM 1 m) ; accès : téléchargement (download.vlaanderen.be), WMS, WMTS, WCS
- **Indices publiés** : hillshade 25 cm (DHMV_II_HILL_25cm) [WMS] https://geo.api.vlaanderen.be/dhmv/wms?SERVICE=WMS&REQUEST=GetCapabilities ; Sky View Factor 25 cm (DHMV_II_SVF_25cm) [WMS] https://geo.api.vlaanderen.be/dhmv/wms?SERVICE=WMS&REQUEST=GetCapabilities
- **Avec notre chaîne** : Interroger l'API de l'inventaire par discipline et typologie (tumulus, motte, schans), lire les contours et descriptions, pointer chaque objet sur le LD calculé depuis la DTM 1 m (ou le nuage), puis SAM. L'ombrage et le SVF à 25 cm servent à la revue.
- **Apport** : Mottes, schansen (redoutes) et tertres de Campine, avec SVF et ombrage à 25 cm servis tout prêts et une licence de réutilisation gratuite. Paysage voisin du nord de la France.
- **Risques** : Effectifs modestes, recherche plein texte bruitée. LiDAR 2013-2015 (DHMV III à venir ?). Licence de l'API inventaire non lue (celle de la couche SIG l'a été). Densité de 16 pts/m² tirée d'un guide de 2017.
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — Fiches du catalogue Vlaanderen lues ; licence lue dans le XML des métadonnées (modellicentie-gratis-hergebruik v1.0, pour la DTM et la couche gehelen). WMS DHMV : GetCapabilities (couches HILL_25cm, SVF_25cm) et GetMap testés. API inventaris (objet 88697, contour EPSG:31370, précision 15 m) et comptes Content-Range. WFS Mercator : comptes resultType=hits.

![Hillshade DHMV II 25 cm sur l'objet d'inventaire 88697 « Vijf grafheuvels », Molhemstraat, Peer — emprise 224560,205100 à 224860,205400, EPSG:31370](images/be_vl_dhmv_inventaris_onroerend_erfgoed_1.jpg)

*Hillshade DHMV II 25 cm sur l'objet d'inventaire 88697 « Vijf grafheuvels », Molhemstraat, Peer — emprise 224560,205100 à 224860,205400, EPSG:31370* — Digitaal Vlaanderen (modellicentie gratis hergebruik) (https://geo.api.vlaanderen.be/dhmv/wms?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS=DHMV_II_HILL_25cm&STYLES=&CRS=EPSG:31370&BBOX=224560,205100,224860,205400&WIDTH=600&HEIGHT=600&FORMAT=image/png)

![Sky View Factor DHMV II 25 cm, même emprise (5 tertres de Peer)](images/be_vl_dhmv_inventaris_onroerend_erfgoed_2.jpg)

*Sky View Factor DHMV II 25 cm, même emprise (5 tertres de Peer)* — Digitaal Vlaanderen (modellicentie gratis hergebruik) (https://geo.api.vlaanderen.be/dhmv/wms?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS=DHMV_II_SVF_25cm&STYLES=&CRS=EPSG:31370&BBOX=224560,205100,224860,205400&WIDTH=600&HEIGHT=600&FORMAT=image/png)

### Wallonie : MNT LiDAR 2021-2022 50 cm (SPW) + carte archéologique (AWaP) — `be_wal_lidar_carte_archeologique`

Priorité **3** · type inventaire+lidar · effort élevé · Wallonie

- **Classes** : `structure`, `fortification`
- **Objets** : Carte archéologique légale (CoPat art. 13) : zones de sensibilité archéologique en polygones, sans type. La liste de sauvegarde (PAT_LSTSAV) contient quelques sites archéologiques en polygones.
- **Effectif** : 253 polygones dans la carte archéologique (champs : ID, VERSION, LIENDOC, CODECARTO), sans typologie.
- **Géométrie** : polygones
- **Précision** : Zones larges sans type : inutilisables comme étiquettes. Intérêt surtout pour le LiDAR (négatifs, auto-labels, revue).
- **Inventaire** : https://geoservices.wallonie.be/arcgis/rest/services/AMENAGEMENT_TERRITOIRE/CAW/MapServer — format ArcGIS REST / WMS ; licence : non lue (fiche https://geoportail.wallonie.be/catalogue/a7c3d095-303c-486c-aa5c-7fef94c07db3.html) ; accès : WFS/WMS
- **LiDAR** : Relief Wallonie – MNT 2021-2022 50 cm + nuage LiDAR 2021-2022 (https://geoportail.wallonie.be/catalogue/a004e570-99d6-4fe5-b83d-49b774409278.html) — 0.5 m ; produits : LAZ classé, MNT, MNS ; années : 2021-2022 (du 19/02/2021 au 05/03/2022) ; couverture : Wallonie entière (198 Go en EPSG:3812) ; licence : CC BY 4.0 (source : SPW) ; accès : téléchargement direct par province ou panier, ATOM, WMS, ArcGIS REST
- **Indices publiés** : hillshade MNT 2021-2022 [WMS] https://geoservices.wallonie.be/arcgis/rest/services/RELIEF/WALLONIE_MNT_2021_2022_HILLSHADE/MapServer ; hillshade MNT 2013-2014 [WMS] https://geoservices.wallonie.be/arcgis/rest/services/RELIEF/WALLONIE_MNT_2013_2014_HILLSHADE/MapServer
- **Avec notre chaîne** : Aucune étiquette exploitable : à n'utiliser que comme LiDAR 0,5 m CC BY pour les inférences, les négatifs ou des annotations faites par nous ou par des partenaires wallons.
- **Apport** : MNT de 0,5 m récent, CC BY 4.0, frontalier de nos zones du Nord-Est (Ardenne : charbonnières, enceintes, tertres) : utile pour étendre l'inférence ou annoter avec des archéologues belges.
- **Risques** : Pas d'inventaire typé ouvert (la carte archéologique ne donne que des zones). Licence de la carte archéologique non lue.
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — Fiche du géoportail MNT 2021-2022 lue (CC BY 4.0, 0,5 m, dates, formats). Services ArcGIS RELIEF listés (dont les hillshade). Couche CAW interrogée (253 polygones, champs). La licence vérifiée est celle du LiDAR, pas celle de la carte archéologique.

## Luxembourg (LU)

**LiDAR et indices disponibles.** LiDAR 2024 : LAZ classé ≥ 30 pts/m², MNT/MNS 0,5 m, CC0 ; **ombrages MNT et MNS téléchargeables** (data.public.lu) ; LiDAR 2019 (15 pts/m²) aussi ouvert.

### Luxembourg : LiDAR 2024 (BD-L-Lidar2024) et LiDAR 2019 (ACT) ; inventaire INRA non ouvert — `lu_lidar2024_inra`

Priorité **3** · type lidar_seul · effort élevé

- **Classes** : `tumulus`, `voie`
- **Objets** : LiDAR national très dense. Les sites archéologiques (base LARIS de l'INRA) ne sont pas en données ouvertes ; projet Heritage Quest Luxembourg (lancé en 2026, Zooniverse) sur les tertres et les voies anciennes, dont les résultats iront dans la base nationale.
- **Effectif** : INRA : 148 sites détectés sur MNT LiDAR (rapport 2021), 112 nouveaux sites (2022), non publiés.
- **Géométrie** : points
- **Précision** : Sans objet (pas d'inventaire ouvert).
- **Inventaire** : https://data.public.lu/en/reuses/heritage-quest-luxembourg/ — format aucun jeu de sortie publié ; licence : sans objet ; accès : non ouvert
- **LiDAR** : BD-L-Lidar2024 (ACT) (https://data.public.lu/fr/datasets/lidar-2024-releve-3d-du-territoire-luxembourgeois/) — 0.5 m, 30 pts/m² ; produits : LAZ classé, MNT, MNS ; années : 2024 (et LiDAR 2019 : 15 pts/m², MNT 50 cm) ; couverture : Grand-Duché entier ; licence : CC0 ; accès : téléchargement (dalles LAZ COPC de 500 m, MNT/MNS COG)
- **Indices publiés** : ombrage du MNT (mnt-hillshade-lidar2024.tif) [téléchargement] https://data.public.lu/fr/datasets/lidar-2024-releve-3d-du-territoire-luxembourgeois/ ; ombrage du MNS (mns-hillshade-lidar2024.tif) [téléchargement] https://data.public.lu/fr/datasets/lidar-2024-releve-3d-du-territoire-luxembourgeois/
- **Avec notre chaîne** : À surveiller : demander à l'INRA l'accès à LARIS ou aux sorties de Heritage Quest LU ; le LiDAR 2024 CC0 sert sinon de zone d'inférence ou de négatifs.
- **Apport** : LiDAR de plus de 30 pts/m² en CC0 avec ombrage publié, contigu à la Lorraine ; un futur jeu de tertres et de voies si Heritage Quest LU publie ses résultats.
- **Risques** : Pas d'étiquettes ouvertes aujourd'hui. Projet participatif lancé en 2026 : résultats dans plusieurs années.
- **Précédents ML** : Heritage Quest Luxembourg (Zooniverse), https://www.zooniverse.org/projects/evakap/heritage-quest
- **Vérifié** : inventaire non, LiDAR oui, licence oui — API data.public.lu lue (licence cc-zero, description, fichiers MNT/MNS COG, hillshades, LAZ). Page « reuse » Heritage Quest LU lue. Statut fermé de LARIS déduit des rapports INRA (résultats de recherche), non confirmé auprès de l'INRA.

## Suisse (CH)

**LiDAR et indices disponibles.** swissALTI3D 0,5 m et swissSURFACE3D (LAZ classé), OGD swisstopo avec mention de la source ; **ombrage multidirectionnel en WMS** (https://wms.geo.admin.ch, couche ch.swisstopo.swissalti3d-reliefschattierung) et ombrage monodirectionnel téléchargeable.

### Suisse — swissALTI3D + inventaires archéologiques cantonaux (opendata.swiss) — `ch_swissalti3d_inventaires_cantonaux`

Priorité **3** · type inventaire+lidar · effort élevé

- **Classes** : `enceinte`, `tumulus`, `voie`
- **Objets** : Inventaires cantonaux de sites archéologiques publiés en OGD (Berne ARCHINV, Argovie, Saint-Gall, Zurich zones, Valais, Jura, Fribourg, Thurgovie…) ; typologie générique (habitat, sépulture, voie…).
- **Effectif** : Berne (ARCHINV) : 4 210 points (Siedlung 1 232, Einzelfund 989, Grab/Gräberfeld 515, Sonstiges 396, Gewerbe 278, Sakralbau 249, Verkehr 157…) + 1 196 polygones de protection (aire médiane 1,4 ha). 32 jeux « archäologisch* » sur opendata.swiss.
- **Géométrie** : mixte
- **Précision** : Berne : points de site, précision hétérogène (1,1 % des points sur une grille au km, 12,8 % arrondis à 100 m) ; typologie trop générale pour nos classes (pas de « tumulus » ou « enceinte » distincts).
- **Inventaire** : https://geofiles.be.ch/geoportal/pub/download/ARCHINV/archinv.gpkg.zip — format GPKG/SHP/Parquet (Berne) ; WMS/WFS selon canton ; licence : conditions opendata.swiss « terms_open » ou « terms_by » selon canton (usage libre, source à citer pour by) ; accès : téléchargement
- **LiDAR** : swissALTI3D (swisstopo) + swissSURFACE3D (https://ckan.opendata.swiss/dataset/swissalti3d) — 0.5 m ; produits : MNT, LAZ classé (swissSURFACE3D), MNS ; années : None ; couverture : Suisse entière (0,5 m et 2 m) ; licence : OGD swisstopo « terms_by » (usage libre commercial/non commercial, source « Office fédéral de topographie swisstopo » obligatoire) depuis 2021 ; accès : téléchargement + WMS/WMTS geo.admin.ch
- **Indices publiés** : ombrage multidirectionnel swissALTI3D (ch.swisstopo.swissalti3d-reliefschattierung) [WMS] https://wms.geo.admin.ch/?SERVICE=WMS&REQUEST=GetCapabilities&VERSION=1.3.0 ; ombrage monodirectionnel swissALTI3D [téléchargement] https://ckan.opendata.swiss/dataset/swissalti3d-reliefschattierung-monodirektional ; ombrage multidirectionnel swissSURFACE3D (MNS) [WMS] https://wms.geo.admin.ch/?SERVICE=WMS&REQUEST=GetCapabilities&VERSION=1.3.0
- **Avec notre chaîne** : Typologie à reconstruire site par site (descriptions cantonales, liens urlinf) et points imprécis : effort de recalage et de tri élevé pour un gain faible par canton.
- **Apport** : LiDAR 0,5 m ouvert et ombrage multidirectionnel servi de très bonne qualité (enceintes, chemins creux nets) ; gisement d'indices tout prêts.
- **Risques** : Inventaires fragmentés par canton, typologie générique, précision variable ; résolution 0,5 m non relue sur la page officielle swisstopo (erreur 500).
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — API opendata.swiss interrogée (32 jeux archéologiques, licences par jeu) ; GPKG ARCHINV de Berne téléchargé (1,2 Mo) et analysé (types, arrondis). GetCapabilities WMS geo.admin.ch : couches d'ombrage listées. Licence swissALTI3D (terms_by) vue sur opendata.swiss via recherche ; page produit swisstopo en erreur 500.

![Ombrage multidirectionnel swissALTI3D, emprise E 2586200-2588200 / N 1216500-1217900 EPSG:2056 (Jensberg, BE ; point ARCHINV arrondi au km) : ouvrage ovale fermé et chemins creux sur le versant](images/ch_swissalti3d_inventaires_cantonaux_1.png)

*Ombrage multidirectionnel swissALTI3D, emprise E 2586200-2588200 / N 1216500-1217900 EPSG:2056 (Jensberg, BE ; point ARCHINV arrondi au km) : ouvrage ovale fermé et chemins creux sur le versant* — © swisstopo (Office fédéral de topographie), OGD terms_by (https://wms.geo.admin.ch/?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS=ch.swisstopo.swissalti3d-reliefschattierung&STYLES=&CRS=EPSG:2056&BBOX=2586200,1216500,2588200,1217900&WIDTH=700&HEIGHT=490&FORMAT=image/png)

## Autriche (AT)

**LiDAR et indices disponibles.** BEV : ALS DTM/DSM 1 m, mosaïques annuelles 2019-2025 en COG 50 × 50 km, gratuites (CC BY 4.0 lu seulement pour le DSM) ; aucun indice publié trouvé.

### Autriche — ALS-Höhenraster DGM/DOM 1 m (BEV) — `at_bev_als_dtm`

Priorité **3** · type lidar_seul · effort élevé

- **Objets** : MNT et MNS LiDAR nationaux à 1 m ; pas d'inventaire archéologique ouvert (Bundesdenkmalamt : aucune liste géoréférencée ouverte trouvée).
- **Effectif** : —
- **Géométrie** : masques raster
- **Précision** : MNT 1 m, précision altimétrique ±0,50 m en général (plus en haute montagne) selon la fiche INSPIRE.
- **Inventaire** : None — format None ; licence : None ; accès : non ouvert
- **LiDAR** : ALS DTM / ALS DSM Höhenraster 1 m (BEV) (https://www.bev.gv.at/Services/Produkte/Digitales-Gelaendehoehenmodell/ALS-Hoehenraster.html) — 1.0 m ; produits : MNT, MNS ; années : mosaïques 2019, 2021-2025 ; vols d'âges variés (mise à jour ≤ 10 ans) ; couverture : Autriche entière, 55 dalles 50 × 50 km EPSG:3035 (GeoTIFF/COG), mosaïque annuelle au 15 septembre (ex. https://data.bev.gv.at/download/ALS/DTM/20240915/ALS_DTM_CRS3035RES50000mN2700000E4250000.tif) ; licence : gratuit ; CC BY 4.0 indiqué pour les fiches DSM et par des tiers pour le DTM (page BEV : protégé par le droit d'auteur, pas de licence nommée) ; accès : téléchargement
- **Avec notre chaîne** : Sans inventaire ouvert, il faudrait annoter nous-mêmes (ou obtenir un accord BDA) ; dalles de 50 km lourdes à manipuler.
- **Apport** : MNT 1 m national gratuit : réserve de terrain alpin/préalpin pour négatifs ou futures zones annotées par des partenaires.
- **Risques** : Licence du DTM à confirmer explicitement ; pas de vérité terrain ouverte ; MNT 1 m seulement (pas de 0,5 m national).
- **Vérifié** : inventaire non, LiDAR oui, licence non — Page produit BEV lue (1 m, DTM/DOM, gratuit, UrhG) ; fiches XML data.bev.gv.at lues (URLs de dalles 2024). CC BY 4.0 du DTM non lu dans un texte officiel. Recherche d'une Denkmalliste BDA ouverte infructueuse.

### CHAI — Craters in Historical Aerial Images (TU Wien, WACV 2024) — `at_chai_craters_aerial`

Priorité **3** · type jeu_annote_ml · effort élevé · Autriche et Allemagne

- **Classes** : `cratere`
- **Objets** : Cratères de bombes annotés sur 99 photographies aériennes de reconnaissance alliées 1943-1945
- **Effectif** : 99 images (CHAI-raw) avec masques de ROI ; découpes 960×960 px à 20 % de recouvrement (CHAI-full, CHAI-light) ; nombre de cratères non indiqué sur la page
- **Géométrie** : mixte
- **Précision** : Annotations COCO (train/val/test) sur photos historiques, GSD par image dans un CSV ; pas de LiDAR
- **Inventaire** : https://cvl.tuwien.ac.at/?p=11857 — format PNG + COCO JSON + CSV (https://github.com/mburges-cvl/CHAI-Craters-in-Historical-Aerial-Images) ; licence : usage de recherche non commerciale, formulaire d'accord signé à envoyer à M. Burges ; accès : sur demande
- **Avec notre chaîne** : Modalité différente (photo aérienne, pas MNT) : utile seulement pour géolocaliser des cratères à rechercher ensuite sur LiDAR, pas comme corpus direct.
- **Apport** : Seul jeu de cratères expert et public en imagerie historique ; piste pour du multi-modal ou pour localiser des zones de cratères WW2.
- **Risques** : Non commercial + accord ; pas de LiDAR ; régions partiellement en Allemagne (agent dédié).
- **Précédents ML** : Burges, Zambanini, Pirker 2024, WACV pp. 8256-8265 ; adaptation de domaine arXiv 2209.11299
- **Vérifié** : inventaire oui, LiDAR non, licence oui — Page TU Wien lue (99 images, COCO, accord non commercial, lien GitHub) ; article WACV non lisible (403).

## République tchèque (CZ)

**LiDAR et indices disponibles.** ČÚZK DMR 5G (2009-2013, TIN de points sol, ~1 m), CC BY 4.0 ; **ombrage gris en WMS** (ImageServer dmr5g).

### Tchéquie — Archeologická mapa ČR (AMČR, API OAI-PMH) + DMR 5G ČÚZK — `cz_amcr_dmr5g`

Priorité **2** · type inventaire+lidar · effort moyen

- **Classes** : `tumulus`, `enceinte`, `fortification`, `motte`, `rempart`, `fosse`
- **Objets** : Sites archéologiques « monuments immeubles » (lokalita) : tumulus (mohyla), nécropoles tumulaires (pozůstatek mohylníku), habitats d'élite fortifiés (tvrz/hrádek), châteaux, hillforts (hradiště), remparts (val), fossés (příkop), avec état de conservation (nadzemní relikty = vestiges en relief) et certitude.
- **Effectif** : 11 042 enregistrements « lokalita » listables anonymement (completeListSize OAI-PMH). Sur un échantillon de 93 : druh mohyla 53, pozůstatek mohylníku 45, sídlo elity 33, ohrazení 10, val 9, příkop 8 ; areál pohřebiště 52, tvrz/hrádek 33, hrad 27, výšinné sídliště 22, hradiště 10.
- **Géométrie** : polygones
- **Précision** : Géométrie PIAN (polygone, WKT EPSG:4326 et S-JTSK) avec classe de précision (ex. « odchylka jednotky metrů » = écart de quelques mètres) ; contrôle sur la tvrz de Božešice : le polygone épouse la plate-forme fossoyée visible sur le DMR 5G.
- **Inventaire** : https://api.aiscr.cz/2.1/oai?verb=ListRecords&set=archeologicky_zaznam:lokalita&metadataPrefix=oai_amcr — format OAI-PMH XML (schéma AMČR 2.x), géométries PIAN par GetRecord ; licence : CC BY-NC 4.0 (usage commercial seulement après accord écrit) ; accès : API
- **LiDAR** : DMR 5G (ČÚZK) (https://geoportal.gov.cz/php/micka/record/basic/CZ-CUZK-DMR5G-ETRS89-V?dlang=eng) — None m ; produits : MNT (TIN de points sol XYZ) ; années : 2009-2013 ; couverture : Tchéquie entière (achevé le 30/06/2016), TIN de points sol ; licence : CC BY 4.0, sans frais (fiche de métadonnées ČÚZK) ; accès : téléchargement (ATOM https://atom.cuzk.gov.cz/DMR5G-ETRS89/DMR5G-ETRS89.xml) + WMS/ImageServer
- **Indices publiés** : ombrage gris DMR 5G (dmr5g:GrayscaleHillshade, variantes Z10/Z20) et carte d'exposition [WMS] https://ags.cuzk.gov.cz/arcgis2/services/dmr5g/ImageServer/WMSServer?request=GetCapabilities&service=WMS
- **Avec notre chaîne** : Moissonner l'OAI-PMH (11 042 sites + PIAN), filtrer zachovalost = nadzemní relikty et druh/areál utiles, convertir les PIAN en GPKG ; dériver un MNT raster 1 m depuis le TIN, LD, revue humaine des polygones (souvent emprises de site, à resserrer pour les tumulus individuels).
- **Apport** : Rare inventaire national ouvert avec polygones précisés, typologie riche et état de conservation : tumulus, tvrze (mottes/maisons fortes) et hillforts en nombre, sur un MNT national CC BY 4.0 avec ombrage servi.
- **Risques** : Licence NC : entraîner puis redistribuer un modèle exige un accord écrit (ARÚ Prague/Brno) ; DMR 5G ancien (2009-2013) et en TIN (densité non publiée) ; une partie des enregistrements/champs protégés (accès par rôles) ; polygones parfois à l'échelle du site entier.
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — ListRecords OAI-PMH exécuté (completeListSize 11 042, 93 enregistrements analysés), GetRecord d'un PIAN lu (polygone + précision). Licence CC BY-NC 4.0 lue sur la page API officielle. Fiche DMR 5G lue (CC BY 4.0, 2009-2013, erreurs 0,18/0,3 m) ; GetCapabilities WMS lu, GetMap réalisé.

![Ombrage DMR 5G (WMS ČÚZK), emprise X -732480/-731980, Y -1068740/-1068380 EPSG:5514, tvrziště de Božešice (Benešov) ; en rouge le polygone PIAN P-1244-010585 (précision « quelques mètres ») — barre 100 m](images/cz_amcr_dmr5g_1.png)

*Ombrage DMR 5G (WMS ČÚZK), emprise X -732480/-731980, Y -1068740/-1068380 EPSG:5514, tvrziště de Božešice (Benešov) ; en rouge le polygone PIAN P-1244-010585 (précision « quelques mètres ») — barre 100 m* — DMR 5G © ČÚZK, CC BY 4.0 ; géométrie AMČR (ARÚ AV ČR), CC BY-NC 4.0 (https://ags.cuzk.gov.cz/arcgis2/services/dmr5g/ImageServer/WMSServer?SERVICE=WMS&VERSION=1.1.1&REQUEST=GetMap&LAYERS=dmr5g&STYLES=&SRS=EPSG:5514&BBOX=-732480,-1068740,-731980,-1068380&WIDTH=625&HEIGHT=450&FORMAT=image/png)

### Cratères de bombardements 1944-45 du nord-ouest tchèque — imagerie MNT LiDAR multi-résolution (Dolejš & Pacina, Mendeley Data) — `cz_ww2_bomb_craters_dtm`

Priorité **3** · type jeu_annote_ml · effort moyen · Bohême du nord-ouest (Litvínov, Chomutov, Blatno, Střekov, Větruše…)

- **Classes** : `cratere`
- **Objets** : Champs de cratères de bombes de la Seconde Guerre mondiale (raffinerie de Záluží et alentours), en rasters MNT prétraités
- **Effectif** : 8 sites × 5 résolutions (0,2 / 0,5 / 1 / 1,5 / 2 m), 40 GeoTIFF de ~42 Mo ; AUCUN fichier d'annotation dans le dépôt (liste des fichiers vérifiée)
- **Géométrie** : masques raster
- **Précision** : Rasters géoréférencés (.tfw) ; pas de vérité vectorielle publiée
- **Inventaire** : https://data.mendeley.com/datasets/2g69hgrpvn — format GeoTIFF + world files ; licence : CC BY 4.0 ; accès : téléchargement
- **LiDAR** : ČÚZK DMR 5G (MNT national tchèque) (https://ags.cuzk.cz/arcgis2/services/dmr5g/ImageServer/WMSServer?request=GetCapabilities&service=WMS) — 1.0 m ; produits : MNT (TIN/grille) ; années : 2009-2013 (supposé) ; couverture : Tchéquie entière ; licence : données ouvertes ČÚZK sous CC BY 4.0 (déclaration générale ČÚZK, non rattachée explicitement à ce service) ; accès : WMS ; téléchargement (géoportail ČÚZK)
- **Indices publiés** : ombrage gris (dmr5g:GrayscaleHillshade), aspect [WMS] https://ags.cuzk.cz/arcgis2/services/dmr5g/ImageServer/WMSServer?request=GetCapabilities&service=WMS
- **Avec notre chaîne** : Il faudrait annoter nous-mêmes les cratères (ou demander les vecteurs aux auteurs) ; MNT national CZ ouvert pour étendre.
- **Apport** : Cratères WW2 isolés/en chapelets — morphologie différente des champs WW1 saturés (Verdun) ; complément pour la classe cratere.
- **Risques** : Pas d'annotations ; classe déjà bien couverte en France (Verdun, Vimy) ; Tchéquie peut-être couverte par un autre agent (Europe centrale) — à dédoublonner.
- **Précédents ML** : Dolejš et al. 2020, ISPRS IJGI 9(12):713 (CNN meilleure à 0,5 m)
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — API Mendeley Data interrogée : description, licence CC BY 4.0 (page), liste complète des 95 fichiers (rasters seulement) ; GetCapabilities WMS ČÚZK interrogé (couches dmr5g, GrayscaleHillshade) ; licence ČÚZK CC BY 4.0 tirée des résultats de recherche.

## Pologne (PL)

**LiDAR et indices disponibles.** GUGiK (ISOK) : LAZ classé ~4 pts/m², NMT 1 m, 2011-2020+, gratuits pour tout usage ; ombrage en WMTS du géoportail.

### Pologne — ReCHAR : inventaire national des charbonnières relictes (Zenodo) + LiDAR ISOK/GUGiK — `pl_rechar_charbonnieres`

Priorité **1** · type inventaire+lidar · effort moyen

- **Classes** : `charbonniere`
- **Objets** : Charbonnières relictes (relict charcoal hearths) cartographiées manuellement sur MNT LiDAR ombré dans toutes les forêts de Pologne, avec classe de taille et attributs environnementaux ; 3 types issus d'un clustering.
- **Effectif** : 634 815 charbonnières (points).
- **Géométrie** : points
- **Précision** : Points d'interprétation visuelle sur grille de 500 × 500 m (QGIS 3.18), un point par plate-forme ; classe de taille fournie (permet un cercle de rayon approché) ; uniquement en forêt.
- **Inventaire** : https://doi.org/10.5281/zenodo.15630690 — format Shapefile (2 couches de points, 603 Mo dont DBF d'attributs) + PDF de description ; licence : CC BY 4.0 ; accès : téléchargement
- **LiDAR** : Dane pomiarowe LiDAR + NMT (GUGiK, geoportal.gov.pl) (https://www.geoportal.gov.pl/en/data/lidar-measurements-lidar/) — 1.0 m, 4 pts/m² ; produits : LAZ classé, MNT 1 m, MNPT (MNS) ; années : 2011-2020 (+ mises à jour) ; couverture : Pologne entière (ISOK) ; nuages KRON86 2011-2019 et EVRF2007 2018-2020+ ; licence : gratuit, « can be used for any purpose » (page GUGiK) ; accès : téléchargement par feuille via WMS GetFeatureInfo / index WFS
- **Indices publiés** : ombrage du MNT (WMTS du géoportail utilisé par les auteurs) [WMTS] ; visionneuse de nuages de points [visionneuse seule] https://www.geoportal.gov.pl/en/data/lidar-measurements-lidar/
- **Avec notre chaîne** : Échantillonner quelques dizaines de milliers de points répartis (régions, tailles), télécharger les feuilles LAZ/NMT correspondantes, LD, cercles au rayon de la classe de taille puis SAM et revue humaine sur échantillon ; pas de recalage nécessaire (points posés sur le relief).
- **Apport** : Plus grand inventaire ouvert de charbonnières d'Europe, CC BY 4.0 : renfort/diversité de domaine massif pour notre classe charbonniere (sols sableux, plaines) et réservoir de négatifs ; banc d'évaluation hors France.
- **Risques** : Classe déjà bien couverte en France (gain marginal) ; exhaustivité et faux positifs d'interprétation non quantifiés ; densité LiDAR modeste (~4 pts/m²) ; volumes énormes (échantillonner).
- **Précédents ML** : Słowiński et al. 2026, « Mapping and spatial distribution of relict charcoal hearths across Poland », ESSD 18:493-506 : https://essd.copernicus.org/articles/18/493/2026/
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — Article ESSD et fiche Zenodo lus (effectif, couches, CC BY 4.0, tailles de fichiers). Page LiDAR GUGiK lue (densité, classes, années, gratuité). Données non téléchargées (603 Mo). URL exacte du WMTS d'ombrage non relevée.

![Figure 3 de Słowiński et al. 2026 (ESSD) : exemples de charbonnières sur MNT LiDAR ombré (A-C, profils), coupes pédologiques et répartition nationale des points (réduite à 900 px)](images/pl_rechar_charbonnieres_1.jpg)

*Figure 3 de Słowiński et al. 2026 (ESSD) : exemples de charbonnières sur MNT LiDAR ombré (A-C, profils), coupes pédologiques et répartition nationale des points (réduite à 900 px)* — Słowiński et al. 2026, Earth System Science Data, CC BY 4.0 (https://essd.copernicus.org/articles/18/493/2026/essd-18-493-2026-f03-web.jpg)

### Pologne — Rejestrowe Zabytki Archeologiczne (NID, INSPIRE WMS) — `pl_nid_zabytki_archeologiczne`

Priorité **3** · type inventaire+lidar · effort élevé

- **Classes** : `enceinte`, `tumulus`, `fortification`
- **Objets** : Registre des monuments archéologiques protégés (grodziska/hillforts, kurhany/tumulus, etc.) servi par le Narodowy Instytut Dziedzictwa ; l'AZP (Archeologiczne Zdjęcie Polski) n'est pas ouvert.
- **Effectif** : Non dénombrable (WMS seul, aucun WFS archéologique trouvé).
- **Géométrie** : polygones
- **Précision** : Inconnue (image) ; typologie non accessible en masse.
- **Inventaire** : https://usluga.zabytek.gov.pl/INSPIRE_AMD/service.svc/get?service=WMS&request=GetCapabilities — format WMS INSPIRE (couche Archaeological_Monuments) ; licence : non précisée dans le service ; accès : WFS/WMS
- **LiDAR** : Dane pomiarowe LiDAR + NMT (GUGiK) (https://www.geoportal.gov.pl/en/data/lidar-measurements-lidar/) — 1.0 m, 4 pts/m² ; produits : LAZ classé, MNT ; années : 2011-2020 ; couverture : Pologne entière ; licence : gratuit, tout usage (page GUGiK) ; accès : téléchargement
- **Avec notre chaîne** : Il faudrait obtenir du NID un export vecteur (inspire@nid.pl) ou les registres voïvodaux ; sinon digitalisation à partir du WMS, coûteuse.
- **Apport** : Grodziska et kurhany polonais sont nombreux et bien visibles au LiDAR ; à surveiller si un WFS ouvert apparaît.
- **Risques** : Pas de vecteur ni de licence ; INSPIRE_WFS_AMD n'existe pas (seul le WFS des Pomniki Historii répond).
- **Vérifié** : inventaire oui, LiDAR oui, licence non — GetCapabilities INSPIRE_AMD obtenu (couche Archaeological_Monuments, AccessConstraints vide) ; sondes des chemins WFS (INSPIRE_WFS_AMD/IMD/ZA…) négatives, seul INSPIRE_WFS_MHD répond. LiDAR : page GUGiK lue.

## Slovénie (SI)

**LiDAR et indices disponibles.** LiDAR 2011-2015 et nouveau relevé cyclique CLSS 2023-2025 (publié le 3 juin 2026) : LAZ (GKOT), MNT, MNS, **ombrage analytique PAS téléchargeable par feuille de 1 km** (https://clss.si/) ; licence non lue (CC BY 4.0 rapporté par des tiers pour 2011-2015).

### Slovénie — Register nepremične kulturne dediščine (RNPD) + eVRD (OPSI) + LiDAR national / CLSS 2023-2025 — `si_rkd_evrd_lidar`

Priorité **2** · type inventaire+lidar · effort moyen

- **Classes** : `enceinte`, `fortification`, `tumulus`, `voie`, `nouvelle:terrasse_agraire`
- **Objets** : Registre national du patrimoine immobilier : 3 625 unités « arheološka dediščina » avec mots-clés (GESLA) : gradišče (hillfort), gomilno grobišče (nécropole tumulaire), gomila (tumulus), utrdba, grad, cesta, terase, talilnica (site de fonte), kastel, refugij, kolišče ; eVRD = mêmes unités en POLYGONES d'étendue.
- **Effectif** : RNPD : 31 107 unités dont 3 625 archéologiques ; GESLA : gradišče 506, gomilno grobišče 393, gomila 223, grad 116, utrdba 96, cesta 164, kastel 39, tabor 35, talilnica 27, refugij 24, terase 18. eVRD : 32 341 polygones dont gradišče 523, gomilno grobišče 398, gomila 227.
- **Géométrie** : mixte
- **Précision** : RNPD = point par unité ; eVRD = polygone d'étendue de l'unité (EPSG:3794) : aire médiane 12,6 ha pour les gradišča (cohérent avec l'enceinte), 4,1 ha pour les nécropoles tumulaires et 0,88 ha pour une « gomila » (périmètre englobant, pas le tertre seul).
- **Inventaire** : https://podatki.gov.si/dataset/register-nepremicne-kulturne-dediscine — format SHP/GML/GPKG/CSV/JSON (RNPD 8 Mo zip) ; eVRD https://podatki.gov.si/dataset/varstveni-rezimi-kulturne-dediscine-evrd (SHP 15 Mo) ; licence : CC BY 4.0 (« Priznanje avtorstva (CC BY 4.0) », page OPSI) ; accès : téléchargement
- **LiDAR** : LiDAR Slovénie 2011-2015 (ARSO/GURS) et Ciklično lasersko skeniranje Slovenije 2023-2025 (GURS) (https://clss.si/) — 1.0 m ; produits : LAZ classé (GKOT), MNT (DMR), MNS (DMP), nDMP, ombrage analytique (PAS), orthophotos ; années : 2011-2015 ; 2023-2025 ; couverture : Slovénie entière (CLSS publié le 3 juin 2026), feuilles de 1 km ; licence : non lue (CC BY 4.0 rapporté par des tiers pour le LiDAR 2011-2015 ; aucune mention sur clss.si) ; accès : téléchargement gratuit sans inscription depuis la visionneuse CLSS (10 feuilles à la fois)
- **Indices publiés** : ombrage analytique PAS (.tif) par feuille CLSS [téléchargement] https://clss.si/ ; ombrage LiDAR (geohub TEMELJNE_KARTE LidarTlaZgradbe_D96_obroba) [visionneuse seule]
- **Avec notre chaîne** : Filtrer eVRD sur gradišče/gomila/gomilno grobišče, télécharger les feuilles CLSS (MNT + PAS), LD ; pour les enceintes le polygone eVRD sert de cadre de revue (resserrer sur le rempart), pour les tumulus pointer chaque tertre dans le périmètre (recalage humain + SAM, comme l'Irlande).
- **Apport** : Inventaire national CC BY 4.0 typé avec ~520 hillforts (gradišča) et ~620 unités tumulaires en polygones, sur un LiDAR national récent avec ombrage fourni : candidat sérieux pour les classes enceinte/tumulus ; deviendrait priorité 1 dès que la licence du LiDAR est confirmée.
- **Risques** : Licence du LiDAR non lue dans un texte officiel ; polygones = périmètres de protection (nécropoles multiples à éclater) ; karst (dolines) = faux positifs pour les dépressions ; portail ARSO momentanément indisponible et ombrage geohub sous jeton lors du contrôle.
- **Précédents ML** : Écosystème RVT (Kokalj, ZRC SAZU) ; Štular, Eichert, Lozić 2021, Open LiDAR Toolbox, Remote Sensing 13(16):3225 : https://www.mdpi.com/2072-4292/13/16/3225
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — RNPD (8 Mo) et eVRD (15 Mo) téléchargés et analysés (comptes par mot-clé, aires) ; licence CC BY 4.0 lue sur la page OPSI. LiDAR : annonce officielle gov.si du 3/6/2026 lue (produits, accès gratuit) ; licence LiDAR NON vérifiée (verifie.licence porte sur l'inventaire). Pas d'image : ARSO GIS « temporairement indisponible », service d'ombrage geohub exigeant un jeton.

## Espagne (ES)

**LiDAR et indices disponibles.** PNOA-LiDAR (CNIG) : 2e couverture 2015-2021 (0,5-4 pts/m², MDT 2 m) et 3e couverture 2022-2026 (5 pts/m²), CC BY 4.0 ; le MNT 1 m est à recalculer depuis le LAZ ; aucun ombrage utile servi.

### Espagne — Yacimientos arqueológicos de Castilla y León (IDECyL) + PNOA-LiDAR (CNIG) — `es_cyl_yacimientos_pnoa`

Priorité **2** · type inventaire+lidar · effort moyen · Castille-et-León

- **Classes** : `enceinte`, `fortification`, `dolmen`, `motte`
- **Objets** : Délimitation géoréférencée de tous les sites archéologiques délimités de Castille-et-León (zones archéologiques BIC, sites inventoriés), avec périodes en booléens ; pas de champ typologique (type déductible du nom : Castro, Castillo, Teso, Dolmen, Mota).
- **Effectif** : 23 613 polygones (WFS, 2026-10-29) ; noms contenant CASTRO 520, CASTILLO 449, TESO 248, DOLMEN 38, MOTA 15.
- **Géométrie** : polygones
- **Précision** : Polygones de délimitation de site souvent larges (Castro del Raso : emprise 2,2 × 2,2 km) ; typologie indirecte (nom), périodes fiables ; mise à jour quotidienne.
- **Inventaire** : https://idecyl.jcyl.es/geonetwork/static/api/records/SPAGOBCYLPCUDTSPSYAR — format SHP/GPKG/XLSX (opendata.jcyl.es) + WFS/WMS geoserver patrimoniocultural ; licence : « Uso libre y gratuito. Cita obligada a la propiedad de la fuente : Junta de Castilla y León » (≈ attribution) ; accès : téléchargement
- **LiDAR** : PNOA-LiDAR (IGN/CNIG), 2e et 3e couvertures (https://pnoa.ign.es/resources/archivos/pdf/Procesado_distribucion_nubes_puntos_proyecto_PNOA-LiDAR.pdf) — 2.0 m, 5 pts/m² ; produits : LAZ classé, MNT (MDT 2 m, plus fin à recalculer), MNS ; années : 2015-2026 ; couverture : Espagne entière ; 2e couverture 2015-2021 (0,5-4 pts/m², MDT 2 m), 3e couverture 2022-2026 (5 pts/m²) ; licence : CC BY 4.0 (licence IGN/CNIG, Orden FOM/2807/2015) ; accès : téléchargement gratuit (Centro de Descargas CNIG)
- **Avec notre chaîne** : Filtrer par nom (castros, dolmens, motas), recalculer un MNT 0,5-1 m depuis les LAZ de 3e couverture, LD, revue humaine pour dessiner l'enceinte réelle dans le polygone de délimitation (souvent bien plus large).
- **Apport** : ~520 castros (enceintes de l'âge du Fer) et des châteaux en polygones, licence d'attribution, LiDAR national CC BY 4.0 : nouvelle source pour enceinte/fortification hors France.
- **Risques** : Polygones de protection et non d'objet ; typologie par nom (bruit : « Castro » toponyme) ; MNT diffusé à 2 m (recalcul depuis LAZ obligatoire) ; densité 2e couverture faible ; aucun ombrage utile servi par le WMS MDT (teintes d'altitude seulement).
- **Précédents ML** : Berganzo-Besga et al. 2021, détection de tumulus (Galice, YOLOv3 + MSRM, 10 527 détections), Remote Sensing 13(20):4181 : https://doi.org/10.3390/rs13204181 ; code GEE sur CORA https://doi.org/10.34810/data242 (conditions propres, pas d'annotations)
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — Fiche IDECyL lue (licence, URLs) ; WFS interrogé (23 613 objets, filtres par nom, 3 entités lues, polygone Castro del Raso). Licence IGN CC BY 4.0 lue dans le PDF officiel. Densités/années PNOA issues de présentations IGN (résultats de recherche). WMS MDT testé : rendu en paliers d'altitude, image écartée.

## Portugal (PT)

**LiDAR et indices disponibles.** DGT LiDAR 2024 : LAZ classé ~10 pts/m², MNT/MNS 0,5 m, Portugal continental, CC BY 4.0 (vu dans une présentation, non relu dans le texte officiel).

### Portugal — LiDAR DGT 2024 (MDT 50 cm) + Endovélico / Portal do Arqueólogo — `pt_dgt_lidar_endovelico`

Priorité **3** · type inventaire+lidar · effort élevé

- **Classes** : `tumulus`, `enceinte`, `dolmen`
- **Objets** : LiDAR national 2024 (MNT/MNS 50 cm et 2 m, nuage LAZ) ; inventaire archéologique Endovélico (DGPC/Património Cultural) servi seulement en WMS (mamoas, castros…).
- **Effectif** : Inventaire non dénombrable (WMS) ; pas de jeu ML ouvert trouvé pour les mamoas.
- **Géométrie** : points
- **Précision** : Inconnue côté inventaire.
- **Inventaire** : https://inspire-geoportal.ec.europa.eu/srv/api/records/fe640eb4-b49a-45d2-b5ba-09c5f230d653 — format WMS INSPIRE « Património cultural arqueológico » ; licence : non lue ; accès : WFS/WMS
- **LiDAR** : LiDAR DGT 2024 (PRR) (https://cdd.dgterritorio.gov.pt/dgt-fe) — 0.5 m, 10 pts/m² ; produits : LAZ classé, MNT, MNS ; années : 2024 ; couverture : Portugal continental (relevé 2024, ~90 % traité en juin 2025), dalles 1 × 1 km ; licence : CC BY 4.0 (présentation DGT, non relue dans le texte officiel) ; accès : téléchargement gratuit après inscription (Centro de Dados DGT, API STAC : collections MDT-50cm, MDS-50cm, MDT-2m, MDS-2m, LAZ)
- **Avec notre chaîne** : Sans vecteur ouvert de l'inventaire, il faudrait un accord Património Cultural (export Endovélico) ou une annotation propre des mamoas sur le MNT 50 cm.
- **Apport** : MNT 50 cm récent et dense (10 pts/m²) couvrant le nord-ouest à mamoas et castros ; à surveiller pour un accord de données.
- **Risques** : Inventaire non ouvert en vecteur ; licence LiDAR à confirmer ; inscription requise.
- **Précédents ML** : Canedo et al. (détection de mamoas, nord du Portugal) — données non publiées (non trouvées)
- **Vérifié** : inventaire non, LiDAR oui, licence non — Annonce LiDAR (Instituto Hidrográfico) lue : 2024, 50 cm/2 m, 10 pts/m², gratuit ; collections STAC lues dans le tutoriel GMT ; CC BY 4.0 vu seulement dans un extrait de présentation DGT. Fiche INSPIRE de l'Endovélico vue en résultat de recherche (redirige vers data.europa.eu), URL du WMS non obtenue.

## Italie (IT)

**LiDAR et indices disponibles.** Pas de couverture nationale ouverte vérifiée : LiDAR régionaux (Toscane DTM/DSM 1 m 2019-2021, licence non claire).

### Italie — Geoportale Nazionale per l'Archeologia (GNA, MOSI) + LiDAR régionaux — `it_gna_mosi`

Priorité **2** · type inventaire+lidar · effort élevé

- **Classes** : `enceinte`, `fortification`, `voie`, `parcellaire`, `extraction`, `nouvelle:terrasse_agraire`
- **Objets** : Sites archéologiques MOSI (fiches ICCD de l'archéologie préventive, Censimento, ICCD) : nécropoles, castellieri, fortifications, terrassements, centuriations, routes, mines… avec typologie contrôlée (OGD/OGT), datation et description.
- **Effectif** : 51 622 polygones + 85 166 points + couche linéaire (WFS, 2026-10-29). OGT castelliere 45 polygones / 453 points, fortificazione 665 / 964, terrazzamento 170 / 109, centuriazione 33 / 26, strada 628 / 923, miniera 14 / 20 ; « tumul* » dans la description 167 / 369.
- **Géométrie** : mixte
- **Précision** : Polygones issus de dépouillements bibliographiques ou de terrain, précision variable (champ méthode AMA) ; grande partie de sites enfouis non visibles au relief.
- **Inventaire** : https://gna.cultura.gov.it/ogc/wfs?service=WFS&request=GetCapabilities — format WFS (ms:MOSI_multipolygon, MOSI_multipoint, MOSI_multilinea) + export GeoJSON depuis la carte ; licence : CC BY 4.0, commercial compris (sauf quelques jeux « indagini in concessione » 2019-2021) ; accès : WFS/WMS
- **LiDAR** : LiDAR régionaux (ex. Toscane DTM/DSM 1 m, vols 2019-2021) (https://www502.regione.toscana.it/geonetwork/srv/api/records/r_toscan:f3ff89ee-49fa-4487-89fe-c69ae58ecd0c) — 1.0 m ; produits : MNT, MNS ; années : 2019-2021 (Toscane) ; couverture : hétérogène par région (pas de couverture nationale ouverte vérifiée) ; licence : non vérifiée (fiche toscane intitulée « Lidar non di proprietà RT ») ; accès : téléchargement régional (Geoscopio cartoteca)
- **Avec notre chaîne** : Filtrer OGT (castellieri, fortificazioni, terrazzamenti) dans les régions à LiDAR ouvert, croiser avec la disponibilité LiDAR région par région, revue humaine lourde (beaucoup de sites non visibles en relief).
- **Apport** : Plus grand inventaire archéologique national OUVERT (CC BY 4.0) en polygones avec typologie : castellieri et fortifications de hauteur, terrasses ; complète la couverture méditerranéenne.
- **Risques** : LiDAR fragmenté et à licences régionales incertaines ; forte proportion de sites enfouis/urbains ; qualité géométrique hétérogène ; « tumulus » absent comme type.
- **Vérifié** : inventaire oui, LiDAR non, licence oui — GetCapabilities WFS GNA lu, comptes numberMatched et filtres OGC par typologie exécutés, une entité lue ; licence CC BY 4.0 lue sur disclaimer.html. LiDAR toscan vu seulement en résultat de recherche (dati.toscana.it 403) ; licence et couverture LiDAR non vérifiées.

## Roumanie (RO)

**LiDAR et indices disponibles.** MNT LiDAR 0,5 m (2012) disponible sur demande seulement.

### Tumulus du plateau de Moldavie (Jijia, Roumanie) — délimitations Niculiță 2020, Zenodo — `ro_niculita_burial_mounds`

Priorité **3** · type jeu_annote_ml · effort moyen · Collines de la Jijia, nord-est de la Roumanie

- **Classes** : `tumulus`
- **Objets** : Tumulus (kourganes) délimités à leur base, et segments de bassins versants classés (Random Forest)
- **Effectif** : 130 monticules cartographiés manuellement dont 98 tumulus (69 + 29) sur deux carrés de 100 km²
- **Géométrie** : polygones
- **Précision** : Polygones de la limite basale, saisis sur MNT LiDAR 0,5 m
- **Inventaire** : https://zenodo.org/record/3628794 — format burial_mounds.zip (~1,8 Go, contenu non détaillé) ; licence : CC BY 4.0 ; accès : téléchargement
- **LiDAR** : LiDAR ANCPI/projet 2012 (Leica ALS60) (https://pmc.ncbi.nlm.nih.gov/articles/PMC7070870/) — 0.5 m, 4 pts/m² ; produits : MNT 0,5 m (rééchantillonné à 5 m pour l'analyse) ; années : 2012 ; couverture : 2 × 100 km² ; licence : MNT « available by request » (non ouvert) ; accès : sur demande
- **Avec notre chaîne** : Télécharger le zip (1,8 Go — vérifier s'il contient des dérivés du MNT), demander le MNT à l'auteur ; polygones prêts, revue rapide.
- **Apport** : Polygones de tumulus sous licence ouverte, rares en dehors de nos zones ; tumulus de steppe arasés = cas difficile utile.
- **Risques** : Effectif trop faible (98) pour un corpus ; MNT sur demande seulement ; densité 2-6 pts/m².
- **Précédents ML** : Niculiță 2020, Sensors 20(4):1192, doi:10.3390/s20041192 (CC BY 4.0) ; script R https://zenodo.org/records/3628805
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — Zenodo 3628794 lu (CC BY 4.0, zip 1,8 Go, MNT sur demande) ; article PMC lu (effectifs, 0,5 m, 2012, 2-6 pts/m²). Contenu du zip non vérifié (non téléchargé).

## Bulgarie (BG)

### Tumulus vérifiés de la province de Yambol (Bulgarie, TRAP) — Sobotkova & Valchev, Zenodo — `bg_yambol_burial_mounds`

Priorité **3** · type jeu_annote_ml · effort élevé · Province de Yambol

- **Classes** : `tumulus`
- **Objets** : Tumulus repérés sur les cartes topographiques militaires soviétiques puis visités sur le terrain (2009-2022), avec état de conservation et photos
- **Effectif** : 1 260 entités visitées dont 1 095 classées tumulus (JOAD 2024)
- **Géométrie** : points
- **Précision** : Points vérifiés sur le terrain (GPS) ; typologie terrain fiable
- **Inventaire** : https://zenodo.org/records/14211803 — format YambolMounds.7z (200 Mo) + photos 7z (8,9 Go) ; licence : CC BY-NC-SA 4.0 ; accès : téléchargement
- **Avec notre chaîne** : Pas de LiDAR ouvert connu sur la zone (non vérifié) ; il faudrait un MNT ≤ 1 m. Licence NC-SA incompatible avec un modèle redistribué sans clarification.
- **Apport** : Rare vérité terrain de tumulus (> 1 000) contrôlée sur place, utilisée pour valider des CNN.
- **Risques** : Licence non commerciale + partage à l'identique ; pas de LiDAR ; validation CNN décevante sur imagerie satellite (5-13 % de vrais positifs).
- **Précédents ML** : Sobotkova & Valchev 2024, JOAD doi:10.5334/joad.133 ; Sobotkova et al. 2024, Journal of Documentation (validation de prédictions CNN)
- **Vérifié** : inventaire oui, LiDAR non, licence oui — Licence et fichiers lus via l'API Zenodo (cc-by-nc-sa-4.0) ; effectifs tirés des résultats de recherche (JOAD) ; absence de LiDAR ouvert non vérifiée.

## États-Unis (US)

**LiDAR et indices disponibles.** USGS 3DEP : LAZ classé (QL2 ≥ 2 pts/m² majoritaire), MNT 1 m par projet et MNT sans couture 1 m (S1M, COG), domaine public ; référentiel national déclaré achevé au 30/09/2026 ; **hillshade multidirectionnel, gris, teinté, pente, aspect servis** par l'ImageServer https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer.

### Charbonnières reliques de Pennsylvanie (Carter, Blackadar, Conner) — vérité manuelle + prédictions Mask R-CNN, Zenodo / Open Context — `us_pa_charcoal_hearths`

Priorité **1** · type jeu_annote_ml · effort faible · Pennsylvanie (State Game Lands, Blue Mountain)

- **Classes** : `charbonniere`
- **Objets** : Plates-formes de charbonnage (relict charcoal hearths, RCH) des XVIIIe-XIXe s. en forêt, repérées sur MNT LiDAR : jeu d'entraînement saisi à la main, prédictions d'un Mask R-CNN sur toutes les State Game Lands, faux négatifs d'évaluation, et un inventaire séparé de la Blue Mountain
- **Effectif** : 4 361 points saisis à la main pour l'entraînement (Zenodo 4593622, compté dans le GeoJSON téléchargé : 4 361 entités Point, CRS84) ; 758 charbonnières potentielles sur la Blue Mountain (Open Context) ; l'article AAP 2021 annonce plus de 20 000 RCH détectées (prédictions Zenodo 4593734/4593747, 10 Mo, non comptées)
- **Géométrie** : points
- **Précision** : Points au centre des plates-formes, saisis à l'écran sur le MNT LiDAR (donc pas une localisation communale) ; typologie mono-classe. Les prédictions automatiques incluent des faux positifs (non revues exhaustivement). Points sans emprise : le diamètre est à reconstituer (cercle ~10-15 m puis SAM/revue, comme chez nous).
- **Inventaire** : https://zenodo.org/records/4593622 — format GeoJSON / Shapefile (Zenodo 4593605) ; prédictions GeoJSON/Shapefile ; Blue Mountain GeoJSON + GeoTIFF sur https://opencontext.org/projects/289c201f-837f-4535-b039-5fa1f9b731bd ; licence : CC BY 4.0 (vérité, prédictions, modèle Zenodo 4579946) ; MNT Blue Mountain CC BY-SA 4.0 ; accès : téléchargement
- **LiDAR** : USGS 3DEP (Pennsylvanie, QL2) + PAMAP 2006-2008 (MNT 3,2 ft) (https://www.usgs.gov/3d-elevation-program/about-3dep-products-services) — 1.0 m, 2 pts/m² ; produits : LAZ classé, MNT 1 m, MNT sans couture 1 m (S1M, COG 10 km) ; années : 2006-2008 (PAMAP) ; 2015-2020 (3DEP QL2, supposé) ; couverture : Pennsylvanie entière (référentiel national 3DEP déclaré complet au 30/09/2026) ; licence : domaine public (« free of charge and without use restrictions ») ; accès : téléchargement The National Map / LidarExplorer, service ImageServer 3DEPElevation
- **Indices publiés** : hillshade multidirectionnel, gris, teinté ; pente ; aspect (fonctions raster du service) [WMS | tuiles] https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer
- **Avec notre chaîne** : Télécharger les 4 361 points (1,2 Mo), les dalles 3DEP 1 m de leurs emprises, générer LD ; recalage humain léger (points déjà saisis sur LiDAR), disque ~12 m puis SAM, revue ; split spatial par blocs. Les prédictions >20 000 peuvent servir de négatifs/positifs à revoir mais pas de vérité.
- **Apport** : Gisement prêt à l'emploi, licence ouverte permettant entraînement et redistribution d'un modèle, effectif comparable à l'Irlande ; ajoute une variabilité continentale (Appalaches, LiDAR QL2 ~2 pts/m²) à la classe charbonniere déjà forte en France — utile pour la robustesse aux LiDAR moins denses.
- **Risques** : Classe déjà bien couverte en France (apport marginal) ; densité LiDAR QL2 et PAMAP plus faible que le LiDAR HD IGN ; vérité non exhaustive (d'autres RCH non saisies dans les tuiles → faux négatifs d'annotation) ; morphologie américaine (plates-formes en pente) proche mais pas identique.
- **Précédents ML** : Carter, Blackadar, Conner 2021, « When Computers Dream of Charcoal », Advances in Archaeological Practice, doi:10.1017/aap.2021.17 ; données JOAD doi:10.5334/joad.80 et joad.81 ; modèle Mask R-CNN https://zenodo.org/records/4579946 (CC BY 4.0, 1,9 Go)
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — API Zenodo interrogée (licences cc-by-4.0, tailles) ; GeoJSON 4593622 téléchargé (1,2 Mo) et compté : 4 361 points ; Open Context lu (758 points, CC BY 4.0) ; page USGS 3DEP lue (sans restriction d'usage) ; service ImageServer 3DEP interrogé et image produite. Année/QL du LiDAR 3DEP en Pennsylvanie supposés, non vérifiés.

![Hillshade multidirectionnel 3DEP sur un groupe de 17 charbonnières saisies (bbox WGS84 -77.9241,40.1640,-77.9161,40.1700, rendu EPSG:3857, ~680 m de large)](images/us_pa_charcoal_hearths_1.png)

*Hillshade multidirectionnel 3DEP sur un groupe de 17 charbonnières saisies (bbox WGS84 -77.9241,40.1640,-77.9161,40.1700, rendu EPSG:3857, ~680 m de large)* — USGS 3DEP, domaine public (https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage?bbox=-77.9241,40.1640,-77.9161,40.1700&bboxSR=4326&imageSR=3857&size=680,600&format=png&renderingRule={"rasterFunction":"Hillshade Multidirectional"}&f=image)

![Même emprise, fonction « Slope Map » du service 3DEP : les plates-formes plates des charbonnières ressortent en ovales clairs](images/us_pa_charcoal_hearths_2.png)

*Même emprise, fonction « Slope Map » du service 3DEP : les plates-formes plates des charbonnières ressortent en ovales clairs* — USGS 3DEP, domaine public (https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage?bbox=-77.9241,40.1640,-77.9161,40.1700&bboxSR=4326&imageSR=3857&size=680,600&format=png&renderingRule={"rasterFunction":"Slope Map"}&f=image)

### USGS 3D Elevation Program (3DEP) — LiDAR national + inventaires d'États (SHPO) — `us_usgs_3dep`

Priorité **2** · type lidar_seul · effort moyen

- **Classes** : `tumulus`, `butte`, `charbonniere`, `chemin_creux`, `mur`, `parcellaire`, `enceinte`, `talus`
- **Objets** : LiDAR national ; les inventaires de sites (State Historic Preservation Offices) recensent tertres (Ohio/Mississippi : Adena/Hopewell/Mississippien), enceintes, murs de pierre de Nouvelle-Angleterre, charbonnières, terrasses agricoles, mais ne sont pas ouverts
- **Effectif** : LiDAR : référentiel national (baseline) déclaré achevé au 30/09/2026 (carte de statut USGS). Sites : non applicable (inventaires SHPO non publics).
- **Géométrie** : mixte
- **Précision** : LiDAR QL2 (≥ 2 impulsions/m², espacement ≤ 0,71 m) ou QL1/QL0 (≥ 8 impulsions/m²) ; MNT 1 m. Inventaires SHPO : localisation précise mais confidentielle (protection des sites, lois fédérales/États).
- **Inventaire** : https://www.usgs.gov/3d-elevation-program — format SHPO : bases d'États (souvent SIG), accès chercheur contrôlé ; licence : non ouvert (accès sous convention par État ; sur terres fédérales les localisations sont protégées — ARPA, cf. Gravel-Miguel et al. 2025 qui n'ont pas pu publier leurs terrasses) ; accès : non ouvert
- **LiDAR** : USGS 3DEP (https://www.usgs.gov/3d-elevation-program/about-3dep-products-services) — 1.0 m, 2 pts/m² ; produits : LAZ classé, MNT 1 m par projet (UTM), MNT sans couture 1 m S1M (COG 10×10 km, depuis mi-2025), MNT 1/3 arc-seconde ; années : 2014-2026 (QL2 majoritaire après 2014) ; couverture : États-Unis contigus (référentiel national achevé 2026), Alaska en IfSAR 5 m ; licence : domaine public — « All 3DEP products are available, free of charge and without use restrictions » ; accès : The National Map Download, LidarExplorer, WMS/WCS, ImageServer REST ; nuages aussi sur AWS (non vérifié)
- **Indices publiés** : Hillshade Multidirectional, Hillshade Gray, Gray-Stretch, Elevation Tinted, Slope Map/Degrees, Aspect, contours [WMS | tuiles] https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer
- **Avec notre chaîne** : Le LiDAR est la meilleure source mondiale (domaine public, 1 m, nuages classés) mais il faut une vérité : jeux publiés par des chercheurs (cf. us_pa_charcoal_hearths) ou conventions avec des SHPO (Ohio, Kentucky…) pour des tertres. Pour les grands tertres célèbres (Serpent Mound, Cahokia), une saisie manuelle de quelques dizaines d'exemples est faisable mais trop faible en effectif.
- **Apport** : LiDAR sans aucune contrainte de licence, servi avec hillshade multidirectionnel et pente prêts (images d'exemple immédiates) ; s'associe à n'importe quel inventaire US obtenu.
- **Risques** : Inventaires de sites fermés presque partout ; QL2 (2 pts/m²) moins dense que le LiDAR HD IGN (10 pts/m²) ; tertres américains souvent arasés par les labours.
- **Précédents ML** : Gravel-Miguel et al. 2025, terrasses de coton (Géorgie), AAP doi:10.1017/aap.2025.1 — code MIT sur https://doi.org/10.5281/zenodo.14107060 mais annotations NON publiées (sites fédéraux) ; charbonnières CT/PA (cf. us_ct_relict_charcoal_hearths, us_pa_charcoal_hearths)
- **Vérifié** : inventaire non, LiDAR oui, licence oui — Pages USGS 3DEP (programme, produits) lues : mention « without use restrictions », produits et accès ; service ImageServer 3DEPElevation lu (fonctions raster, pixel 1 m, EPSG:3857) et image produite. Spécifications QL tirées des fiches USGS 2025 (résultats de recherche). Fermeture des SHPO : connaissance générale + article terrasses (données retenues), non vérifiée État par État.

![Serpent Mound (Ohio), hillshade multidirectionnel 3DEP — bbox WGS84 -83.4335,39.0225,-83.4265,39.0280, rendu EPSG:3857, 600×600 px](images/us_usgs_3dep_1.png)

*Serpent Mound (Ohio), hillshade multidirectionnel 3DEP — bbox WGS84 -83.4335,39.0225,-83.4265,39.0280, rendu EPSG:3857, 600×600 px* — USGS 3DEP, domaine public (https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage?bbox=-83.4335,39.0225,-83.4265,39.0280&bboxSR=4326&imageSR=3857&size=600,600&format=png&renderingRule={"rasterFunction":"Hillshade Multidirectional"}&f=image)

### Charbonnières reliques du Connecticut (UConn / BTU Cottbus — ARCHMAGE YOLOv4, Johnson & Ouimet) — `us_ct_relict_charcoal_hearths`

Priorité **2** · type inventaire+lidar · effort moyen · Connecticut (Litchfield County, Huntsville)

- **Classes** : `charbonniere`
- **Objets** : Plates-formes de charbonnage ; base d'entraînement en polygones (Huntsville, 40 km²) et cartographie automatique de tout l'État
- **Effectif** : 3 040 RCH uniques saisies en polygones à Huntsville (dont 2 350 issues de Johnson et al. 2015) ; ~24 000 RCH connues dans l'État selon la carte web publique « Northeastern US Relict Charcoal Hearth » (Ouimet 2019) ; > 20 000 dans 1 170 km² du Litchfield County (Johnson et al. 2015)
- **Géométrie** : polygones
- **Précision** : Polygones à l'emprise maximale de la plate-forme, double saisie experte comparée sous QGIS (méthode décrite) ; boîtes jugées plus grandes que l'objet réel par les auteurs
- **Inventaire** : https://par.nsf.gov/biblio/10425451 — format non publié (polygones) ; carte web ArcGIS Online (non retrouvée) ; licence : article CC BY-NC 4.0 ; données « available from the corresponding author upon reasonable request » ; accès : sur demande
- **LiDAR** : CT ECO / USGS 3DEP (Connecticut) (https://cteco.uconn.edu/data/lidar/index.htm) — 1.0 m ; produits : LAZ classé, MNT ; années : 2011 (Litchfield), 2016 état (supposé) ; couverture : Connecticut entier (12 542 km²) ; licence : domaine public via 3DEP (supposé pour les campagnes CT) ; accès : téléchargement (CT ECO, The National Map)
- **Indices publiés** : hillshade multidirectionnel 3DEP [WMS | tuiles] https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer
- **Avec notre chaîne** : Demander les 3 040 polygones aux auteurs (Bonhage/BTU, Ouimet/UConn) avec une licence explicite autorisant la redistribution d'un modèle ; sinon recaler/annoter nous-mêmes. Une fois obtenus : dalles 3DEP, LD, SAM inutile (polygones), revue.
- **Apport** : Polygones experts déjà sur LiDAR, densité très élevée (vérité quasi exhaustive dans la zone d'entraînement) — meilleur que des points pour la segmentation.
- **Risques** : Accord nécessaire, licence non définie ; classe déjà couverte en France ; l'article note de fortes variations de qualité LiDAR entre campagnes (artefacts d'interpolation pris pour des RCH).
- **Précédents ML** : Verschoof-van der Vaart, Bonhage, Schneider, Ouimet, Raab 2022, Archaeological Prospection doi:10.1002/arp.1889 (F1 0,56 à l'échelle de l'État) ; Suh et al. 2021, Remote Sensing 13(22):4630 (U-Net, Nouvelle-Angleterre)
- **Vérifié** : inventaire oui, LiDAR non, licence oui — PDF de l'article (copie NSF PAR) lu par pdftotext : 3 040 RCH, ~24 000 connues, déclaration de disponibilité « sur demande », licence CC BY-NC. Carte web Ouimet non retrouvée ; page CT ECO ouverte mais contenu non lisible (campagnes/densités non vérifiées).

## Mexique (MX)

**LiDAR et indices disponibles.** Pas de LiDAR national ouvert : Chactún est livré en visualisations figées (SVF, ouverture positive, pente) à 0,5 m ; NASA G-LiHT en transects (visualisations PDDL).

### Chactún — Machine learning-ready remote sensing data for Maya archaeology (Kokalj et al. 2023, Scientific Data ; défi ECML PKDD 2021) — `mx_chactun_maya_ml`

Priorité **1** · type jeu_annote_ml · effort faible · Campeche, Yucatán central (Chactún)

- **Classes** : `batiment`, `nouvelle:plateforme`, `mare`
- **Objets** : Bâtiments mayas (monticules d'effondrement), plates-formes et aguadas (réservoirs artificiels), en masques binaires par tuile
- **Effectif** : 2 094 tuiles de 480×480 px à 0,5 m (240×240 m) dont 1 765 publiées (329 tenues pour le test du défi) ; annotations : 9 303 bâtiments (8 275 dans les tuiles), 2 110 plates-formes (1 996), 95 aguadas (51) ; ALS 220 km², annotations sur 130 km²
- **Géométrie** : masques raster
- **Précision** : Annotations expertes sur VAT (combiné) avec contrôle terrain (2 campagnes) ; masques au pixel 0,5 m ; tuiles non géoréférencées en coordonnées absolues ? (non vérifié). Structures non annotées présentes (signalées par les auteurs, fig. 3).
- **Inventaire** : https://doi.org/10.6084/m9.figshare.22202395 — format ZIP : masques (4,7 Mo), ALS 3 bandes SVF/ouverture positive/pente (1,1 Go), CHM 1 m (218 Mo), Sentinel-1 (507 Mo), Sentinel-2 (356 Mo) ; licence : CC BY 4.0 (jeu Figshare et article) ; accès : téléchargement
- **LiDAR** : ALS Chactún (mission dédiée, fournie sous forme de visualisations) (https://doi.org/10.6084/m9.figshare.22202395) — 0.5 m ; produits : visualisations 3 bandes (SVF, ouverture positive, pente), MNH 1 m ; années : 2016 (supposé, non vérifié) ; couverture : 220 km² (tuiles sur 130 km²) ; licence : CC BY 4.0 ; accès : téléchargement (visualisations uniquement, pas de nuage ni de MNT brut)
- **Indices publiés** : SVF + ouverture positive + pente (composite RVB) [téléchargement] https://doi.org/10.6084/m9.figshare.22202395
- **Avec notre chaîne** : Aucun recalage ni SAM : masques prêts. Conversion masques → COCO instances (composantes connexes) et ré-échantillonnage 648 px ; MAIS l'entrée n'est pas un LD : soit entraîner sur SVF/ouverture/pente (multicanal, cf. chantier csl), soit seulement du pré-entraînement. Pas de MNT pour recalculer un LD.
- **Apport** : Seul jeu ML ALS d'archéologie sous licence pleinement ouverte (CC BY) avec masques par instance et éval comparée publiée (IoU 0,83 au défi) ; utile en pré-entraînement « monticules/plates-formes » (batiment, structure, butte) et comme banc de test de transfert.
- **Risques** : Contexte tropical maya très différent (forêt dense, architecture en pierre) ; entrée = visualisations figées (pas de LD/MNT) ; aguadas trop rares (51) ; la classe « platform » n'a pas d'équivalent direct dans notre taxonomie.
- **Précédents ML** : Kokalj et al. 2023, Sci. Data 10:558, doi:10.1038/s41597-023-02455-x ; actes du défi arXiv 2208.03163 ; comparaison des visualisations Chactún/Veluwe arXiv 2404.05512
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — Licence et fichiers lus via l'API Figshare (CC BY 4.0, 6 fichiers avec tailles) ; effectifs et description des tuiles lus dans l'article PMC10447422 (CC BY 4.0) ; figure 3 téléchargée. Année du vol ALS et géoréférencement des tuiles non vérifiés.

![Fig. 3 de Kokalj et al. 2023 : exemples de bâtiments, plates-formes et aguadas annotés (et structures non annotées) sur visualisations ALS de Chactún](images/mx_chactun_maya_ml_1.jpg)

*Fig. 3 de Kokalj et al. 2023 : exemples de bâtiments, plates-formes et aguadas annotés (et structures non annotées) sur visualisations ALS de Chactún* — Kokalj et al. 2023, Scientific Data, CC BY 4.0 (https://cdn.ncbi.nlm.nih.gov/pmc/blobs/280a/10447422/f1a4f665a9bb/41597_2023_2455_Fig3_HTML.jpg)

### LiDAR NASA G-LiHT de la péninsule du Yucatán (visualisations 0,33 m, Univ. de Cincinnati, PDDL) — `mx_gliht_yucatan_lidar`

Priorité **3** · type lidar_seul · effort élevé · Péninsule du Yucatán (Campeche, Quintana Roo, Yucatán)

- **Classes** : `batiment`, `butte`, `chaussee`, `nouvelle:plateforme`
- **Objets** : Transects LiDAR collectés pour l'inventaire forestier (NASA Goddard G-LiHT), réexploités en archéologie (dont la ville de « Valeriana » révélée en 2024)
- **Effectif** : Pas d'annotations publiques ; une étude JAMT 2025 (Britton et al.) rapporte un modèle CNN multi-régions sur ~35 584 km², une autre 15 745 monticules étiquetés (non publiés)
- **Géométrie** : masques raster
- **Précision** : Sans objet (pas de vérité publiée)
- **Inventaire** : https://scholar.uc.edu/show/rx913r585 — format GeoTIFF de visualisations stratifiées (« 0p33m ») ; licence : Open Data Commons PDDL (domaine public) ; accès : téléchargement
- **LiDAR** : NASA G-LiHT (Goddard LiDAR, Hyperspectral & Thermal) (https://scholar.uc.edu/show/rx913r585) — 0.33 m ; produits : visualisations GeoTIFF ; années : 2013 (supposé) ; couverture : transects sur le sud du Mexique (458 tuiles évaluées en archéologie selon un article) ; licence : PDDL (visualisations UC) ; données NASA G-LiHT publiques (supposé) ; accès : téléchargement
- **Indices publiés** : visualisations stratifiées (layered visualization GeoTIFF) [téléchargement] https://scholar.uc.edu/show/rx913r585
- **Avec notre chaîne** : LiDAR seul, sans vérité : il faudrait annoter nous-mêmes des structures mayas — hors priorité. À surveiller si Britton et al. publient leurs étiquettes.
- **Apport** : Complément au jeu Chactún (même famille d'objets) sous licence domaine public, si des étiquettes apparaissent.
- **Risques** : Contexte maya sans équivalent français ; pas de vérité ; couverture en transects.
- **Précédents ML** : Britton, McLellan, Brewer 2025, J. Archaeol. Method Theory, doi:10.1007/s10816-025-09741-5 (non lu : redirection d'authentification) ; Character et al. 2024, arXiv 2403.05773 (CC BY 4.0, F1 0,80 sur 615 km²)
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — Fiche scholar.uc.edu lue (PDDL, GeoTIFF, créateur B. Britton) ; résolution 0,33 m déduite des noms de fichiers ; article Springer non accessible ; couverture et année non vérifiées.

## Brésil (BR)

### Géoglyphes et enclos fossoyés d'Amazonie sud-occidentale (Acre) — listes IPHAN (CC BY), base Jacobs, Peripato et al. 2023 — `br_amazonie_geoglyphes`

Priorité **3** · type inventaire_seul · effort élevé · Acre, Rondônia, Amazonas

- **Classes** : `enclos`, `fosse`, `chaussee`, `enceinte`
- **Objets** : Enclos géométriques à fossés (cercles, carrés) précolombiens, « zanjas », villages à monticules, chemins encaissés
- **Effectif** : 1 279 enclos géométriques (liste IPHAN, Fairdata, CC BY 4.0) ; > 1 550 géoglyphes/zanjas/villages en avril 2025 (base Excel/KML de J. Q. Jacobs, non vérifiée) ; 306 sites et 410 structures pour l'Acre (liste indicative UNESCO)
- **Géométrie** : points
- **Précision** : Coordonnées par site (PDF IPHAN) ; précision non documentée ; les structures sont grandes (100-300 m), donc un point suffit à les retrouver
- **Inventaire** : https://research.fi/en/results/dataset/27315dd4-e080-4980-8510-e579c64b283a — format PDF de noms + coordonnées (DOI 10.23729/31c411bf-5d94-4cfc-be06-006c16a5c309) ; licence : CC BY 4.0 ; accès : téléchargement
- **Avec notre chaîne** : Pas de LiDAR ouvert dense : les relevés LiDAR (projet EBA, transects de biomasse) sont épars et peu denses ; la plupart des géoglyphes sont en zones déboisées visibles sur image. Il faudrait extraire les coordonnées du PDF, trouver un MNT (rare) et dessiner les emprises.
- **Apport** : Enclos fossoyés de grande taille, bon analogue morphologique des enclos/enceintes ; inventaire réellement ouvert.
- **Risques** : Pas de LiDAR ≤ 1 m couvrant les sites ; ce sont des objets de 100-300 m (hors échelle de nos tuiles 648 px à 0,5-1 m) ; base Jacobs de licence inconnue ; données Peripato (Zenodo 8083287, licence « Other (Open) ») = modèle prédictif, pas de MNT.
- **Précédents ML** : Peripato et al. 2023, Science 382:103-109, doi:10.1126/science.ade2541 — données/code https://zenodo.org/records/8083287 et https://github.com/Vperipato/ade2541 (Earthworks.rds, sorties du modèle IPP)
- **Vérifié** : inventaire oui, LiDAR non, licence oui — Fiche research.fi lue (1 279, CC BY 4.0, PDF) ; Zenodo 8083287 lu (licence Other (Open), zip 20 Mo) ; arborescence GitHub listée (pas de MNT). Base Jacobs et absence de LiDAR dense : résultats de recherche, non vérifiés directement.

## Japon (JP)

**LiDAR et indices disponibles.** Hyōgo : nuage, MNT/MNS 0,5-1 m et **CS立体図 téléchargeables** (réutilisation libre) ; GSI : DEM 1 m sur ~61 % des mailles, **tuiles d'ombrage** (https://cyberjapandata.gsi.go.jp/xyz/hillshademap/{z}/{x}/{y}.png) ; « 遺跡立体図 » (relief des sites) publiés par site à Hyōgo.

### Kofun du Japon — LiDAR ouvert de Hyōgo (DEM 0,5-1 m + CS立体図 + « 遺跡立体図 ») et DEM 1 m GSI ; inventaire via 文化財総覧WebGIS (Nabunken) — `jp_hyogo_kofun`

Priorité **2** · type inventaire+lidar · effort élevé · Préfecture de Hyōgo (et Japon via GSI)

- **Classes** : `tumulus`, `fortification`, `nouvelle:kofun_trou_de_serrure`
- **Objets** : Kofun (tumulus des IIIe-VIIe s., dont tombes en trou de serrure zenpō-kōen-fun et tumulus circulaires en groupes), châteaux de montagne (yamajiro)
- **Effectif** : ≈ 6 000 kofun connus dans Hyōgo utilisés par le Nabunken pour entraîner une IA (page officielle de la préfecture) ; 文化財総覧WebGIS ≈ 610 000 à 668 000 biens culturels nationaux (tous types), effectif kofun national non vérifié (de l'ordre de 160 000, connaissance générale)
- **Géométrie** : points
- **Précision** : WebGIS : points/emprises issus des cartes de sites des collectivités, erreurs de position signalées par le Nabunken lui-même ; jeu « 遺跡立体図 » = rendus par site nommé (zip par site, ex. 五色塚古墳, 玉丘古墳群), sans vecteur visible
- **Inventaire** : https://heritagemap.nabunken.go.jp/ — format WebGIS (consultation) ; pas d'export en masse constaté ; licence : non trouvée (conditions d'utilisation non lisibles) ; cartes de sites des préfectures : conditions propres à chacune ; accès : sur demande
- **LiDAR** : 兵庫県 高精度3次元データ (Hyōgo) + 基盤地図情報 DEM 1 m (GSI) (https://www.geospatial.jp/ckan/dataset/2022-hyougo-geo-potal) — 0.5 m ; produits : nuage de points, MNT (texte x,y,z), MNS, raster d'altitude + CS立体図 (TIF + world file) ; années : 2012-2013, 2019-2022 ; couverture : Hyōgo entier en 1 m, zones de montagne en 0,5 m (levés 2019-2022) ; GSI : ~61 % des mailles tertiaires du Japon en DEM 1 m (oct. 2025, élargi le 31/07/2026) ; licence : Hyōgo : réutilisation secondaire autorisée quel que soit l'usage, simple clause de non-garantie (pas de licence nommée) ; GSI : 公共データ利用規約 PDL 1.0 (compatible CC BY 4.0, compatibilité supposée) ; accès : téléchargement (G空間情報センター) ; tuiles
- **Indices publiés** : CS立体図 0,5 m (Hyōgo) [téléchargement] https://www.geospatial.jp/ckan/dataset/2022-hyougo-geo-potal ; 遺跡立体図 (relief des sites : hauteur relative en couleur + pente en clair/sombre), par site [téléchargement] https://www.geospatial.jp/ckan/dataset/2021-2022-hyogo-shiseki ; 陰影起伏図 (ombrage) GSI [tuiles] https://cyberjapandata.gsi.go.jp/xyz/hillshademap/{z}/{x}/{y}.png ; tuiles d'altitude DEM1 / DSM Hyōgo (GSJ-AIST) [tuiles] https://tiles.gsj.jp/tiles/elev/tiles.html
- **Avec notre chaîne** : LiDAR excellent et ouvert ; la vérité est le verrou : (a) partenariat Nabunken (Takata Yūichi, projet KAKENHI 21K18408, Mask R-CNN sur ~6 000 kofun de Hyōgo) pour obtenir leur jeu ; ou (b) relevé manuel des kofun depuis le WebGIS (positions non garanties) puis recalage humain sur CS立体図/LD + SAM. Les noms de sites du jeu 遺跡立体図 donnent quelques dizaines d'exemples nommés immédiatement.
- **Apport** : Tumulus = cible prioritaire ; les kofun sont nombreux, bien conservés sous forêt, de formes variées (circulaires, trou de serrure) et le LiDAR 0,5 m + CS立体図 est ouvert ; précédent IA national (Nabunken) prouvant la faisabilité.
- **Risques** : Inventaire sans licence claire ni export ; positions imprécises ; forme en trou de serrure propre au Japon (sous-classe ou nouvelle classe) ; textes japonais, contacts en japonais.
- **Précédents ML** : KAKENHI 21K18408 (Takata, Nabunken) : Mask R-CNN sur DEM, ~30 nouveaux kofun trouvés à Tatsuno et Toyooka — https://kaken.nii.ac.jp/report/KAKENHI-PROJECT-21K18408/21K18408seika ; page Hyōgo https://web.pref.hyogo.lg.jp/kk26/3dgeo-utilize.html
- **Vérifié** : inventaire non, LiDAR oui, licence non — Pages Hyōgo (3dgeo, 3dgeo-utilize) et G空間情報センター (2022-hyougo-geo-potal, 2021-2022-hyogo-shiseki) lues : produits, dates, absence de licence nommée ; page GSI 1 m lue (61 %) ; conditions GSI lues (PDL 1.0) ; tuile d'ombrage GSI téléchargée. WebGIS Nabunken : page non lisible, conditions et export non vérifiés ; le chiffre de 6 000 kofun vient de la page de la préfecture, pas d'une publication.

![Kofun de Goshikizuka (五色塚古墳, Kōbe, trou de serrure ~194 m) et petit kofun voisin — tuile 陰影起伏図 GSI z16/57352/26040, emprise WGS84 lon 135.0439-135.0494, lat 34.6287-34.6332](images/jp_hyogo_kofun_1.png)

*Kofun de Goshikizuka (五色塚古墳, Kōbe, trou de serrure ~194 m) et petit kofun voisin — tuile 陰影起伏図 GSI z16/57352/26040, emprise WGS84 lon 135.0439-135.0494, lat 34.6287-34.6332* — 国土地理院 (GSI), 地理院タイル — 公共データ利用規約 PDL 1.0, mention « 出典：国土地理院 » (https://cyberjapandata.gsi.go.jp/xyz/hillshademap/16/57352/26040.png)

## Nouvelle-Zélande (NZ)

**LiDAR et indices disponibles.** LINZ Elevation : MNT/MNS 1 m CC BY 4.0 sur > 80 % du pays (bucket AWS public), ombrage en visionneuse seulement.

### Nouvelle-Zélande — LiDAR LINZ (DEM/DSM 1 m, CC BY 4.0) + ArchSite (NZAA) : pā fortifiés — `nz_linz_lidar_archsite_pa`

Priorité **2** · type inventaire+lidar · effort élevé

- **Classes** : `fortification`, `eperon_barre`, `rempart`, `fosse`, `circular_depression`, `nouvelle:fosse_de_stockage`
- **Objets** : Pā (sites fortifiés maoris : fossés, talus, terrasses sur éperons et collines), fosses de stockage (rua/kūmara pits), terrasses
- **Effectif** : ArchSite : un peu plus de 74 000 sites (dont 74 % d'origine maorie) d'après la NZAA (article non daté, page inaccessible le jour de la vérification) ; Northland seul > 12 000 sites (Bickler & Jones 2021) ; nombre de pā non publié
- **Géométrie** : points
- **Précision** : Points ArchSite souvent faux pour la localisation et l'emprise : Bickler & Jones ont dû redessiner tous les sites d'entraînement (« point locations and areas of many sites from ArchSite could not be relied upon ») ; typologie discutée (noms de types contestés)
- **Inventaire** : https://nzarchaeology.org/?p=15447 — format ArchSite (web) ; export shapefile / file geodatabase en option payante ; licence : abonnement payant ; consultation gratuite au 1:50 000 seulement ; licences des collectivités limitées à l'usage interne, sans rediffusion sans accord écrit NZAA ; accès : sur demande
- **LiDAR** : LINZ Elevation (programme national, PGF) (https://registry.opendata.aws/nz-elevation/) — 1.0 m ; produits : MNT 1 m, MNS 1 m, nuage de points (LDS, pas dans le bucket) ; années : 2013-2025 (supposé) ; couverture : > 80 % du pays (programme PGF) ; licence : CC BY 4.0 (concédants listés dans le STAC de chaque relevé) ; accès : LINZ Data Service ; bucket S3 public nz-elevation (COG LERC + STAC, sans compte AWS)
- **Indices publiés** : hillshade (aperçu LINZ Basemaps / LDS) [visionneuse seule] https://www.linz.govt.nz/products-services/data/types-linz-data/elevation-data
- **Avec notre chaîne** : LiDAR immédiatement utilisable (COG 1 m CC BY) ; vérité = abonnement/accord ArchSite (NZAA) avec clause autorisant l'entraînement et la diffusion d'un modèle, puis redessin complet des emprises (points peu fiables) — ou partenariat avec S. Bickler qui a déjà redessiné des pā du Northland.
- **Apport** : Les pā sont des fortifications de terre (fossés + talus sur éperon) morphologiquement proches de nos éperons barrés/enceintes, très nombreux et lisibles au LiDAR ; fosses de stockage = analogues de petites dépressions.
- **Risques** : Données sensibles (wāhi tapu, consultation iwi indispensable) ; licence ArchSite restrictive et payante ; positions peu fiables ; contexte culturel non transposable sans précaution.
- **Précédents ML** : Bickler & Jones 2021, « Scaling up deep learning to identify earthwork sites in Te Tai Tokerau, Northland », Archaeology in New Zealand (Faster R-CNN ArcGIS Pro, 25-40 vignettes par pā) — https://ref.coastalrestorationtrust.org.nz/site/assets/files/12553/bicklerandjones2021lidar.pdf ; Trier 2024 (conférence Auckland)
- **Vérifié** : inventaire non, LiDAR oui, licence oui — Registre AWS nz-elevation lu (CC BY 4.0, 1 m, COG, bucket) ; page LINZ lue (> 80 %) ; PDF Bickler & Jones lu par pdftotext. Conditions ArchSite : issues des résultats de recherche (NZAA, conditions de licence des conseils de Wellington et Bay of Plenty) — page NZAA en erreur 500, non lue directement.

## Australie (AU)

**LiDAR et indices disponibles.** ELVIS : nuages et MNT 1 m par État, licences variables (non vérifiées), Queensland : récent payant.

### Australie — ELVIS (Geoscience Australia) : LiDAR des États et territoires — `au_elvis_lidar`

Priorité **3** · type lidar_seul · effort élevé

- **Objets** : Portail fédéral de découverte/téléchargement des LiDAR et MNT des États ; les registres du patrimoine aborigène (AHIMS NSW, etc.) sont à accès restreint ; peu de structures en terre comparables à nos classes
- **Effectif** : MNT LiDAR national 5 m issu de 236 relevés (2001-2015), > 245 000 km² ; nuages et MNT 1 m par État
- **Géométrie** : mixte
- **Précision** : Sans objet
- **Inventaire** : https://www.ga.gov.au/scientific-topics/national-location-information/digital-elevation-data — format sans objet ; licence : registres patrimoniaux non ouverts (AHIMS : accès restreint — connaissance générale, non vérifiée) ; accès : non ouvert
- **LiDAR** : ELVIS — Elevation and Depth Foundation Spatial Data (https://elevation.fsdf.org.au/) — 1.0 m ; produits : LAS/LAZ, MNT 1 m, MNT 5 m ; années : 2001-2025 ; couverture : zones peuplées et littorales ; Queensland : LiDAR > 3 ans gratuit, plus récent payant ; licence : variable par État (CC BY pour certains produits GA ; « License Not Specified » sur une fiche NSW) — non vérifiée ; accès : téléchargement à la demande (ELVIS)
- **Avec notre chaîne** : Aucune vérité ouverte exploitable pour nos classes ; à ignorer sauf jeu ML futur.
- **Apport** : Couvre la demande du brief ; aucune piste d'entraînement concrète à ce jour.
- **Risques** : Licences hétérogènes ; patrimoine aborigène sensible et protégé ; pas de typologies proches (hors pierres levées/pièges à poissons).
- **Vérifié** : inventaire non, LiDAR oui, licence non — Page GA « digital elevation data » lue (ELVIS, MNT 5 m, 236 relevés) ; page ELVIS non lisible (application JS) ; licences : résultats de recherche (NSW, Queensland) seulement.

## Cambodge (KH)

**LiDAR et indices disponibles.** Archaeoscape : nDTM 0,5 m fourni avec les annotations (licence EFEO non commerciale).

### Archaeoscape (Angkor, Cambodge) — NeurIPS 2024 Datasets & Benchmarks — `kh_archaeoscape`

Priorité **2** · type jeu_annote_ml · effort moyen · Région d'Angkor

- **Classes** : `butte`, `batiment`, `mare`, `digue`
- **Objets** : Temples, monticules (habitat, digues, ateliers), hydrologie (bassins, canaux, réservoirs) de la période angkorienne
- **Effectif** : 888 km² ; 31 411 entités annotées (chiffres de l'abstract 31 141/31 144 discordants) : Temple 827, Mound 14 400, Hydrology 16 184, Void 3 145 (zones exclues)
- **Géométrie** : polygones
- **Précision** : Polygones experts (EFEO) en GeoPackage rasterisés pour la segmentation ; nDTM 0,5 m + orthophoto ; données distribuées SANS géoréférencement
- **Inventaire** : https://archaeoscape.ai/data/2024/ — format GeoTIFF (nDTM, RGB) + polygones, découpés en parcelles train/val/test ; licence : licence EFEO propriétaire : recherche/enseignement non commercial, interdiction de redistribuer, de partager l'accès et de re-géoréférencer ; diffusion des poids de modèles non traitée ; accès : sur demande
- **LiDAR** : ALS Angkor (consortiums KALC/CALI, supposé) — nDTM fourni (https://archaeoscape.ai/data/2024/) — 0.5 m, 10 pts/m² ; produits : nDTM 0,5 m, orthophoto RGB ; années : 2012-2015 (supposé) ; couverture : 888 km² ; licence : licence EFEO (non commerciale, sans redistribution) ; accès : formulaire + accord individuel
- **Avec notre chaîne** : Demander l'accès (formulaire, chaque utilisateur s'enregistre) ; conversion polygones → COCO, calcul de LD sur le nDTM ; MAIS clarifier par écrit avec l'EFEO la diffusion de poids entraînés dans un plugin public avant tout usage autre que du banc d'essai.
- **Apport** : Plus grand jeu ALS archéologique ouvert à la recherche (4× les autres) ; densité 10-95 pts/m² comparable au LiDAR HD ; classes « monticule » et « hydrologie » proches de butte/tumulus et mare/digue — excellent banc de généralisation.
- **Risques** : Licence non commerciale et sans redistribution : un modèle diffusé dans le plugin pourrait être jugé « dérivé » ; pas de géoréférencement ; contexte tropical.
- **Précédents ML** : Perron, Sydorov, Wijker, Evans, Pottier, Landrieu 2024, NeurIPS D&B, arXiv 2412.05203 (CC BY 4.0) ; code et modèles annoncés sur archaeoscape.ai
- **Vérifié** : inventaire oui, LiDAR oui, licence oui — Page archaeoscape.ai/data/2024 lue (licence EFEO, accès par accréditation, pas de géoréférencement) ; article arXiv HTML lu (effectifs, 0,5 m, 10-95 pts/m², GeoPackage) ; licence arXiv CC BY 4.0 vérifiée ; figure téléchargée. Années du vol supposées.

![Archaeoscape : exemple de la classe Mound sur le nDTM ombré (figure de l'article)](images/kh_archaeoscape_1.jpg)

*Archaeoscape : exemple de la classe Mound sur le nDTM ombré (figure de l'article)* — Perron et al. 2024, arXiv 2412.05203, CC BY 4.0 (figure d'article ; les données elles-mêmes ne sont pas redistribuables) (https://arxiv.org/html/2412.05203v2/extracted/6064058/images/classes/dtm_mound.jpg)

## Bilan par classe

| Classe | Sources | Bilan |
|---|---|---|
| `tumulus` | 42 | Classe la mieux dotée du panorama : polygones CC0 (Danemark ≈ 24 550, Schleswig-Holstein 2 609), polygones AIM anglais (6 311 en relief), NLOD norvégien (≈ 25 000), plus Galles, Écosse, Irlande et AC1 français (≈ 100) — de quoi entraîner un modèle dédié et le valider en France. |
| `fortification` | 34 | Classe candidate prioritaire bien servie par les îles Britanniques (Cadw 287 hillforts, NMRW 390, Canmore 1 917 forts, Atlas 4 147 sites, NHLE 370) et la Slovénie (506 gradišče) ; en France, AC1/OSM/Wikidata ne donnent que quelques centaines d'objets. Emprises souvent plus grandes qu'une tuile 648 px à 1 m. |
| `motte` | 24 | ≈ 230 mottes en polygones au Pays de Galles, 225 dans AIM, 380 au NHLE, 433 en Irlande, 353 en Écosse, 134 en AC1 français : assez pour une classe dès qu'on agrège les îles Britanniques. |
| `enceinte` | 24 | Recoupe fortification : enceintes et camps présents dans AIM, NHLE, AC1 (158) et l'inventaire tchèque ; la frontière enceinte/fortification/enclos sera à arbitrer à l'audit. |
| `parcellaire` | 20 | Parcellaires fossiles (field systems, Celtic fields, lynchets) massivement couverts par AIM (17 447 + 6 365 en relief) et Canmore ; Celtic fields de la Veluwe et Danemark (marksystem 1 803) en complément. |
| `charbonniere` | 19 | Déjà forte chez nous ; les gisements étrangers sont énormes (Pologne ReCHAR 634 815, Suède 305 405 détections IA, Pennsylvanie 4 361 annotées, Norvège 4 886) — utiles pour la robustesse, pas prioritaires. |
| `dolmen` | 12 | Points/polygones en France (AC1 503, Mérimée 652, OSM, Wikidata 1 614) et Schleswig-Holstein (354 tombes mégalithiques) ; un dolmen se voit mal sur un MNT 0,5 m s'il n'a pas de tertre — classe à tester avant d'investir. |
| `extraction` | 12 | Carrières et mines bien inventoriées au Royaume-Uni (AIM 11 287 carrières + 9 862 mines, NMRW 4 261 + 2 153) ; aucun gisement ouvert de minières/puits français trouvé. |
| `eperon_barre` | 11 | Promontory forts irlandais (578) et gallois (109), oppida/éperons français (AC1 75 oppida, base AFEAF des enceintes sur ArkeoGIS) : effectif suffisant en agrégeant, typologie à harmoniser. |
| `voie` | 9 | Peu de sources typées en relief : voies dans les inventaires suisses, slovènes, italiens et irlandais ; à considérer comme renfort marginal. |
| `chemin_creux` | 9 | Hollow ways AIM (5 112 en relief), hulveje danois (1 561), hulvei norvégiens (2 384) : renfort direct de notre classe linéaire forestière. |
| `megalithe` | 8 | Surtout en France (OSM 6 104 mégalithes, AC1, Mérimée) avec une géolocalisation inégale ; valeur pour le LiDAR limitée aux monuments à tertre. |
| `nouvelle:cairn` | 7 | Classe nouvelle très fournie dans les îles Britanniques (Canmore 11 922, NMRW 4 435, Cadw 403, Irlande 1 686) et en Norvège (gravrøys 25 907) ; morphologie proche du tumulus, à fusionner ou distinguer selon l'usage en France. |
| `menhir` | 6 | Points français et gallois ; un menhir isolé est quasi invisible sur un MNT nettoyé de la végétation et des objets hors-sol : classe peu adaptée au LiDAR. |
| `ferrier` | 6 | Classe candidate sans gisement ouvert : seulement des mentions dans les registres suédois et estonien ; en France, TerriFer (> 5 000 ateliers en BFC) et les bases d'archéométallurgie d'ArkeoGIS sont sur demande. |
| `rempart` | 6 | Les remparts viennent avec les fortifications (Atlas des hillforts, Danemark, Brandebourg) : à traiter comme composante de fortification plutôt que comme classe autonome. |
| `four` | 6 | Fours à chaux inventoriés en Angleterre (801 en relief), Écosse (1 060), Galles (602), Irlande (584) : renfort possible de notre classe four. |
| `enclos` | 6 | Enclos britanniques (Canmore 14 835, NMRW 3 596) et raths d'Irlande du Nord (2 682) prolongent notre corpus enclos irlandais. |
| `amenagement_militaire` | 5 | Bunkers et ouvrages via OSM (≈ 9 000 military=bunker en France, ODbL) et inventaires danois/flamands : faisable mais à recaler et trier. |
| `cratere` | 5 | AIM fournit 3 126 cratères de bombes WW2 en relief ; le jeu tchèque de cratères n'a pas d'annotations ; nos cratères WW1 restent la référence. |
| `douve` | 5 | Moated sites nombreux (NHLE 1 343, Irlande 1 329, Cadw 69) : bonne source pour la classe candidate douve. |
| `nouvelle:hut_circle` | 5 | Hut circles très nombreux en Écosse (4 242), au Pays de Galles (791) et en Irlande (hut sites 4 891) ; peu pertinents pour la France. |
| `nouvelle:fosse_de_chasse` | 5 | Classe nouvelle bien documentée en Fennoscandie (Suède 198 979 détections IA + 2 519 annotées CC0, Norvège, Finlande) ; inutile en France mais excellente source de confusions pour nos dépressions. |
| `fosse` | 4 | Fossés isolés présents dans AIM (composantes) et quelques inventaires ; pas de source dédiée. |
| `tranchees_et_boyaux` | 3 | Tranchées WW1/WW2 dans AIM (5 125) et NMRW ; renfort de notre classe existante. |
| `nouvelle:ridge_and_furrow` | 3 | Classe nouvelle à très fort effectif (≈ 132 000 polygones AIM, 5 978 rig and furrow en Écosse) ; existe aussi en France sous forme de billons/crêtes de labour fossiles en forêt. |
| `nouvelle:four_a_goudron` | 3 | Fours à goudron (tar kilns) en Suède et Finlande : classe nouvelle sans équivalent français connu. |
| `circular_depression` | 3 | Fosses de chasse et fosses de stockage (NZ) ressemblent à nos dépressions : à utiliser comme négatifs difficiles ou classes voisines. |
| `batiment` | 3 | Bâtiments mayas (Chactún, 9 303) et khmers (Archaeoscape) : utiles en pré-entraînement, morphologie éloignée des bâtiments ruinés français. |
| `butte` | 3 | Mounds khmers (Archaeoscape 14 400, non commercial) et nord-américains (sans inventaire ouvert) : faible intérêt direct. |
| `talus_fosse` | 2 | Composantes talus/fossé AIM et inventaires ONF/PNR : renfort marginal de notre classe linéaire. |
| `talus` | 2 | Talus présents comme composantes AIM ; pas de source dédiée nouvelle. |
| `nouvelle:shieling` | 2 | Shielings écossais (7 533) : spécifique aux Highlands, faible intérêt pour la France. |
| `nouvelle:souterrain` | 2 | Souterrains irlandais : souvent invisibles en relief ; faible intérêt. |
| `nouvelle:fulacht_fia` | 2 | Fulachtaí fia / burnt mounds irlandais (6 637 + 700 en Irlande du Nord) : spécifiques, faible visibilité LiDAR. |
| `digue` | 2 | Digues en Schleswig-Holstein (Deiche protégés) et à Angkor : effectif faible ou licence restrictive. |
| `nouvelle:terrasse_agraire` | 2 | Terrasses agraires en Slovénie et en Italie (terrazzamento) : piste pour une classe agraire, effectifs modestes. |
| `nouvelle:plateforme` | 2 | Plateformes mayas (Chactún 2 110) : pré-entraînement seulement. |
| `mare` | 2 | Aguadas mayas (95) et réservoirs khmers : pas de gisement européen ouvert de mares trouvé. |
| `chaussee` | 2 | Chaussées amazoniennes et mayas : hors contexte. |
| `moulin` | 1 | Mentionné dans le jeu du Morbihan seulement : pas de gisement. |
| `abri` | 1 | Abris militaires via OSM seulement : à recaler. |
| `nouvelle:rideau_de_culture` | 1 | Lynchets anglais (AIM 6 365 en relief) : rideaux de culture, existent dans le nord de la France. |
| `nouvelle:pillow_mound` | 1 | Garennes artificielles galloises (251) : petite classe, ambiguë avec les tumulus allongés. |
| `nouvelle:fosse_a_charbon` | 1 | Fosses à charbon norvégiennes (kullgrop 40 713) : variante de charbonnière en fosse, utile comme confusion. |
| `structure` | 1 | Seule la carte archéologique wallonne (non typée) y renvoie : inutilisable. |
| `nouvelle:tertre_habitat` | 1 | Warften/tertres d'habitat du Schleswig-Holstein : spécifique aux marais littoraux. |
| `mur` | 1 | Murs de pierre de Nouvelle-Angleterre (3DEP) : pas d'inventaire ouvert. |
| `nouvelle:kofun_trou_de_serrure` | 1 | Kofun en trou de serrure (Hyōgo, ≈ 6 000 kofun) : accès par partenariat seulement. |
| `nouvelle:fosse_de_stockage` | 1 | Fosses de stockage maories (pā) : accès ArchSite payant. |
| `enclos_funeraire` | 0 | Aucune source ouverte en relief trouvée : les enclos funéraires sont surtout connus en photo aérienne (cropmarks), invisibles sur MNT. |
| `depression_circulaire_grande` | 0 | Aucune source étrangère de mardelles trouvée ; notre zone 57_fenetrange reste l'unique gisement. |
| `blaireautiere` | 0 | Aucune source : les blaireautières ne sont pas des sites archéologiques inventoriés. |

## Limites de la recherche

- **Services injoignables le 2026-10-29** (contenu non lu, effectifs ou licences seulement par résultats de recherche) : historicengland.org.uk et trove.scot (403), service ArcGIS de l'Atlas of Hillforts (Oxford), OpenDataNI (403), ArkeOpen/ArkeoGIS (licences et effectifs par base inconnus), WFS de l'inventaire du patrimoine de Bretagne (502), Atlas des patrimoines (503, maintenance), MSH Dijon (503), ARSO Slovénie, hillforts.eu (418), ArchSite NZAA (500), WebGIS du Nabunken.
- **Licences non lues dans le texte officiel** (marquées dans `verifie.note`) : LiDAR slovène, MNT danois (CC BY 4.0 selon des tiers), DTM autrichien, LiDAR portugais, DGM1 bavarois, licence norvégienne lue sur une instance de test, registre finlandais et estonien, CC0 des rijksmonumenten (miroir tiers), ELVIS (Australie).
- **Effectifs approximatifs** : comptes par mot-clé dans les noms ou types (LIKE) — ils se recoupent et ne distinguent pas toujours les sites visibles en relief des sites arasés ; le registre suédois national (2,1 Go) n'a été compté que sur deux communes ; le jeu Celtic fields néerlandais a été estimé par la taille des index .shx.
- **Précision de position** : mesurée seulement sur quelques sites (Normanton Down, Schönberg, Gros Dognon, Étrun, Arran, Larvik, Hoog Soeren, Peer) ; la précision réelle des points NMRW, Canmore hors Arran et Askeladden reste à mesurer sur un échantillon avant tout corpus.
- **Recherches sans résultat** (absence non prouvée) : base ouverte française des mottes castrales, des ferriers, du Mur de l'Atlantique ou de la ligne Maginot ; inventaire ouvert de mares ou de mardelles hors de nos zones ; jeux ML de kofun, de pā ou de hollow ways publiés avec annotations.
- Aucun gros volume n'a été téléchargé : formats confirmés sur de petits échantillons (≤ quelques Mo), images ≤ 400 Ko rendues depuis des services ouverts ou tirées de figures sous licence libre.
- **Hors périmètre de la veille mais découvert** : la couche WFS `IGNF_MNT-LIDAR-HD:dalle` utilisée par `tools/telecharger_dalles_ign.py` n'existe plus (GetCapabilities de https://data.geopf.fr/wfs/ows du 2026-10-29 : seule `IGNF_LIDAR-HD_METADONNEE:metadata` répond).
