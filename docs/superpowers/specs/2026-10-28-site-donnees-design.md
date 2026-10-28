# Site des données d'entraînement — conception (2026-10-28)

Cadrage sauté à la demande de l'utilisateur (« part sur ta lecture ») : ce document est MA lecture
du besoin, à corriger. Il remplace `index.html` de `zones` (ex `build_v2_index.py`).

## Intention

Une page que l'utilisateur ouvre d'un double-clic depuis le Drive pour répondre, avant de lancer
un entraînement, à quatre questions : **quelles données existent, lesquelles ont servi, dans quel
modèle, lesquelles n'ont jamais servi** — et, chemin faisant, ce qui est en attente (ARBITRAGE,
TODO, ATTENTION des manifests) et ce qui est incohérent entre les sources.

## Décisions (utilisateur)

- Une seule source : `inventaire.json` généré par `tools/inventaire_donnees.py` (collecte, lecture
  seule, incrémentale, jamais de donnée personnelle), déposé à la racine de `zones`.
- Le site ne lit que ce JSON : il **s'adapte** à son contenu (une zone, un dataset, un modèle de
  plus apparaissent sans toucher au gabarit). Régénérer = relancer l'outil puis le générateur.

## Décisions (miennes, à corriger)

- **Forme** : un `index.html` autonome (HTML/CSS/JS sans dépendance, JSON incrusté), car le
  navigateur refuse de lire un JSON voisin en `file://` depuis le Drive. Générateur :
  `tools/build_site_donnees.py <inventaire.json> [-o index.html]` + gabarit
  `tools/site_donnees_template.html`.
- **Vues** (onglets, routage par `#`) :
  1. *Tableau de bord* — compteurs, fraîcheur de l'inventaire, « à traiter », incohérences par gravité.
  2. *Entités × zones* — LA vue de préparation d'entraînement : matrice entité canonique × zone,
     chaque cellule = annotations disponibles dans le GPKG courant + état : **modèle installé** /
     **corpus** (entraîné, pas installé) / **dataset** (découpé seulement) / **disponible, jamais
     utilisée** / aucune. Clic = détail (couches, datasets, corpus, modèles).
  3. *Zones* — tableau filtrable (chaîne en 9 étapes, GPKG courant, volumes, à traiter) et fiche de
     zone (raw, GPKG et couches, datasets, modèles, notes typées, écarts à la convention).
  4. *Datasets*, 5. *Corpus*, 6. *Modèles* (installés d'abord : seuils déployés, F1/AP50, zones
     apprises, fiche), 7. *Non utilisé* (le bloc `non_utilise`), 8. *Incohérences* (par gravité, code).
- **Jointures** calculées côté page depuis les ids stables du JSON (zone_id court = dernier segment
  du chemin ; fusions de classes des corpus appliquées : `talus`→`talus_fosse`).
- **Design** : palette de référence du skill dataviz (statuts réservés aux états, jamais couleur
  seule : symbole + libellé), mode sombre sélectionné, tableaux triables, recherche globale,
  nombres `fr-FR`, police système.
- **Non-objectifs** : pas de serveur, pas d'édition depuis la page, pas de lecture du Drive au
  rendu, pas de données personnelles.

## Vérification

`tests/test_build_site_donnees.py` : génération depuis l'inventaire du 2026-10-28, marqueurs
présents, puis chargement dans Edge headless (playwright) : aucune erreur console, chaque vue
rend du contenu. Contrôle visuel par capture avant dépôt.
