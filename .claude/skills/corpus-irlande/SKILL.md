---
name: corpus-irlande
description: >
  Avancer le corpus d'annotations polygones ringforts/enclosures sur LiDAR ouvert
  irlandais : téléchargement des dalles du secteur, mosaïque vérifiée, LD + recalage
  humain des points SMR, propositions hybrides cercle+SAM, consolidation versionnée
  et dépôt Drive. Utiliser quand l'utilisateur dit « on avance le corpus irlandais »,
  « on lance le secteur X », « télécharge kerry », « propose les polygones de X »,
  « où en est le corpus », « next Irish sector », ou livre une couche de points recalés.
argument-hint: <secteur, ex. kerry | cork_03 (cf. suivi_corpus.yaml)>
entrees:
  - "D:\\veille_irlande\\suivi_corpus.yaml (tracker ; copie Drive model-training/enclos/enclos_ie/corpus/_suivi/) + dalles LiDAR GSI du secteur"
sorties:
  - "zones/irlande/ie_<secteur>/ : training/vecteurs/<secteur>_annotations_vN.gpkg (source humain/pipeline) + raw/MNT/ld_<secteur>.tif (LD 1 m, source des datasets)"
  - "suivi_corpus.yaml à jour + copie Drive (_suivi/) ; décodeur SAM et paramètres dans model-training/_poids_base/sam_ft/"
suivant: [corpus-entrainement]
---

# Corpus Irlande (téléchargement → mosaïque → LD + recalage → propositions → dépôt versionné)

Interagir en français. Commandes exactes : CLAUDE.md § Commands. Données, modèles et
tracker : `D:\veille_irlande` (état par secteur dans `suivi_corpus.yaml` — le lire
AVANT toute action, l'écrire après chaque étape). **Copies pérennes sur le Drive depuis le
2026-10-28** (audit : ces fichiers n'existaient que sur D:) — à tenir à jour à chaque
étape : LD 1 m de chaque secteur dans `zones/irlande/ie_<secteur>/raw/MNT/ld_<secteur>.tif`
(cible des `configs/enclos_ie_*.yaml`), décodeur SAM de production + archives +
`split_irlande.yaml` + paramètres dans `model-training/_poids_base/sam_ft/`, tracker +
index des dalles GSI + README dans `model-training/enclos/enclos_ie/corpus/_suivi/`,
prospections dans `model-training/enclos/enclos_ie/runs/inference/`. La mémoire
persistante documente le pipeline et ses pièges. UN secteur en revue humaine à la fois ; le téléchargement
du suivant peut tourner pendant. Vérifier le cumul par classe avant d'ouvrir un
nouveau secteur (objectif dans le tracker).

## Étape 1 — Télécharger le secteur
- Dalles du secteur = liste `dalles:` du tracker. **Vérifier l'espace libre D: avant.**
- `telecharger_dalles_gsi` (reprise idempotente, 4 connexions). Purge des zips après
  conversion OK. Zips GSI : structures hétérogènes (arbo ET géoréférencement — Kerry
  livre des GeoTIFF sans CRS, estampillés ITM d'office) ; garde-fous intégrés aux outils.

## Étape 2 — Mosaïque unique + vérification
- **CRS (règle 2026-11-16)** : un NOUVEAU secteur reste en **ITM EPSG:2157 natif** de bout
  en bout (mosaïque, LD, points recalés, propositions, `_annotations_vN.gpkg`, découpe) —
  plus de L93 (déforme de +8,8 m/km et tourne de 8° à Sligo ; la reprojection lisse le
  micro-relief) ; pas de `telecharger_dalles_gsi --epsg2154`. **Exception historique** : les
  9 secteurs `irlande/ie_*` déjà déposés (GPKG en EPSG:2154, corpus enclos_ie / enclos_fr /
  graduel, splits gelés) restent en L93 et ne se refont pas ; un corpus peut mélanger les
  deux (seul le GSD doit être homogène). Étendre un secteur historique = rester dans SON CRS.
- `mosaique_mnt --crs 2157` vers `dalles\mnt_<secteur>_mosaique\` — **verdict CONFORME obligatoire**
  avant de donner la main. **JAMAIS de reprojection dalle par dalle, jamais de mosaïque
  géante** : les secteurs épars sont déjà découpés en sous-groupes ≤ 60 dalles au tracker.

## Étape 3 — LD automatique + recalage des points [Vous pour le recalage seul]
- LD généré par `generer_ld` (mosaïque → LD 8 bits) : **rayons dérivés de la
  résolution automatiquement** (anneau métrique constant 5-10 m ; refus si trop
  grossier), étirement fixe 0,5-1,8, auto-vérification **CONFORME obligatoire** ; le
  déposer aussitôt dans `zones/irlande/ie_<secteur>/raw/MNT/` (la zone doit porter la
  source de ses datasets).
- Préparer la couche des points SMR du secteur non encore annotés (exclure invisibles
  déjà jugés et polygones existants), triée par score de contraste local sur le LD.
- [Vous] recalage : déplacer chaque point sur sa structure ; **supprimer = invisible**.

## Étape 4 — Propositions hybrides + vérification
- `proposer_polygones_irlande` (⚠ python du venv_sam, pas .venv) sur la couche rendue :
  cercle multi-échelle → boîte → SAM ft4b → post-traitement (trous remplis, lissé).
- **Boucle : `verif_polygones_irlande` jusqu'à CONFORME** avant de livrer à la revue.
- [Vous] revue triée par `a_verifier` puis `accord` croissant ; corrections libres.

## Étape 5 — Consolidation versionnée + dépôt Drive
- Fusionner vérité terrain humaine + propositions acceptées avec champ **`source`**
  (`humain` / `pipeline_vN`) → `<secteur>_annotations_vN.gpkg`. **Jamais d'écrasement :
  chaque extension = nouveau fichier _vN.**
- Dépôt `zones\irlande\ie_<secteur>\` (staging local puis robocopy, hash
  vérifié, note DÉCISION au manifest, double attribution CC-BY SMR+GSI) puis
  `tools\inventaire_donnees.py --verif` puis `tools\build_site_donnees.py`. Mettre à jour
  cumuls et statuts du tracker, et **recopier `suivi_corpus.yaml` dans
  `model-training/enclos/enclos_ie/corpus/_suivi/`** (D: n'a aucune autre sauvegarde —
  point de perte unique constaté à l'audit 2026-08-31, copie créée le 2026-10-28).
- **Passerelle entraînement** : secteur soldé et cumuls atteints → découpe
  (`configs/enclos_ie_<secteur>_ld648_v1.yaml` + slice_zone) puis
  `/corpus-entrainement` (corpus enclos_ie_*).

## Garde-fous
- **Évals gelées 100 % humaines et jamais re-tirées** (`sam_ft/split_irlande.yaml`, copie
  Drive `_poids_base/sam_ft/`) :
  une annotation `source: pipeline_*` n'entre JAMAIS dans une éval.
- Tout recalibrage (rayons, seuils cascade, décodeur) se mesure sur les évals gelées
  avant adoption — jamais de réglage à l'œil.
- Points à moins de 2×Rmax du bord de mosaïque : exclus, jamais annotés coupés.
- Licences : double attribution CC-BY-4.0 (NMS/SMR + GSI) propagée dans chaque GPKG.
- Sorties locales et dalles non commitées ; outils, skill et paramètres YAML, si.
- Idempotence : chaque étape relançable — `suivi_corpus.yaml` et les fichiers _vN
  disent ce qui est fait ; relancer un secteur soldé = re-vérification puis arrêt.
