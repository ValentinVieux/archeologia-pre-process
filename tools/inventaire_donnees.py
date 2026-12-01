"""Inventaire des données d'entraînement -> inventaire.json, SEULE source du site des zones.

Convention (2026-10-28, promotion des scripts de l'audit `docs/audit_donnees_2026-10-28/`) :

Ce que lit l'outil (LECTURE SEULE partout) :
- `<zones>` (défaut `G:/…/data/zones`) : un dossier par zone `<region>/<zone_id>/` avec `manifest.yaml`,
  `raw/` (livraison : vecteurs, `MNT/`, `docs/`), `training/vecteurs/*.gpkg`, `training/roboflow/`,
  `training/datasets/` ; dossiers spéciaux `_inbox/`, `_archives_roboflow/` ; `modeles.yaml`, `README.md`,
  `index.html` à la racine. Les GPKG sont lus par pyogrio (couches, effectifs, CRS, emprise, champs de revue).
- `<model-training>` : `_datasets/<dataset>/`, `_poids_base/`, `<famille>/<sous_famille>/{corpus|dataset,
  _datasets, runs/training/<run>}`, `legacy_2025/` ; les `metriques_eval.json` et `corpus_manifest.yaml` sont lus.
- le dépôt (`--repo`, défaut = ce dépôt) : `manifests/split/*.yaml` (VÉRITÉ des datasets découpés : zone,
  classes, comptes, hashes), `manifests/corpus/*.yaml` (VÉRITÉ des corpus), `configs/*.yaml`,
  `taxonomy/entities.yaml`.
- le plugin VIVANT (`--plugin` = `data/models` du profil QGIS) : `model_card.yaml` (statut, seuils, fiabilité,
  fiches), `entrainement/evaluation*/metriques_eval.json`, et à côté `data/zones_corpus.json`,
  `data/entities_catalog.json`.
- `D:` (sauf `--sans-d`) : `training-models/{datasets,corpus}` (cibles des jonctions du dépôt, comparées
  fichier à fichier à leur copie Drive), `brouillons/`, `veille_irlande/`, `data_regions/` (copie locale
  historique), et les autres racines connues — jumeaux par (nom, taille) contre Drive/dépôt/plugin.

D'où viennent les jointures : zone <- `split_manifest.zone` (manifests/split) ; dataset -> corpus <-
`manifests/corpus.datasets` ; corpus -> run/modèle <- `metriques_eval.json.dataset.chemin` (basename) et
`model_card` (texte « corpus X ») ; modèle -> zones mesurées <- `par_zone_classe` des évals ; zones apprises
= zones des datasets du corpus. Le registre `modeles.yaml` n'est qu'une source confrontée (statut/zones).

Ce qui est dérivé (jamais lu, toujours recalculé) : `etapes` de la chaîne par zone, `gpkg_courant`
(version canonique la plus haute), `non_utilise`, `incoherences` (codes stables), `local_d`.

Schéma : IDENTIQUE à `docs/audit_donnees_2026-10-28/inventaire.json` (ids stables : zone `<region>/<zone_id>`,
nom de dataset, nom de corpus, nom de modèle, chemin de run). On peut AJOUTER des champs, jamais en renommer
ni en retirer ; `v1` reste une liste vide (backup purgé), `racines.v1` = null.

Cache incrémental (`--cache`, défaut `D:/training-models/_cache_inventaire/`) : un JSON par racine, découpé
en blocs (zone, famille/sous-famille, dossier de 1er niveau) ; un bloc est rejoué si sa signature (listing à
2 niveaux : noms + mtimes) est inchangée, `--complet` force tout. Limite assumée : un fichier ajouté à plus de
2 niveaux sous le bloc (ex. une nouvelle éval dans un run existant) n'est vu qu'avec `--complet`.
`--sans-model-training` réutilise le cache de model-training tel quel (27 min de parcours évités).

Données personnelles : jamais `source.contact` ni `lien_drive_source` (booléens de présence seulement) ;
les noms de dossiers/fichiers du type `data_<Prénom>_<Nom>`, `anomalie_m<nom>`, `tests_<Prénom>_<Nom>`, les
« M. X / A. Y » des notes et les adresses de rue des `localisation` sont masqués dans le JSON écrit.

`--verif` : auto-contrôle (totaux, chaque dataset d'un corpus existe, chaque modèle installé a un corpus,
aucun champ `contact`, schéma = clés attendues) -> CONFORME / NON CONFORME (exit 2).

Usage : .venv\\Scripts\\python.exe tools\\inventaire_donnees.py [--zones R] [--model-training R]
        [--plugin data/models] [--repo R] [--out inventaire.json] [--cache D] [--complet]
        [--sans-d] [--sans-model-training] [--sha1] [--verif]
Auto-test : tests/test_inventaire_donnees.py.
"""
from __future__ import annotations

import argparse
import collections
import datetime
import fnmatch
import hashlib
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path

import yaml

DRIVE = "G:/Mon Drive/Archeologia/Archeologia_Shared"
DEF_ZONES = f"{DRIVE}/data/zones"
DEF_MT = f"{DRIVE}/model-training"
DEF_PLUGIN = "C:/Users/valen/AppData/Roaming/QGIS/QGIS3/profiles/default/python/plugins/archeologia-pipeline/data/models"
DEF_REPO = str(Path(__file__).resolve().parents[1])
DEF_CACHE = "D:/training-models/_cache_inventaire"
D_RACINES = ["training-models", "brouillons", "data_regions", "veille_irlande", "_chailluz_extract", "_staging_add_v2",
             "bench", "conf", "tests_fonctionnement_plugin", "ArcheologIA_similar_projects", "pipeline_results"]
JUNK = ("desktop.ini", "Thumbs.db", ".DS_Store")
VERSION_RE = re.compile(r"_v([0-9]+)[.]gpkg$")
EXT_RASTER = {".tif", ".tiff", ".vrt", ".asc", ".img", ".jp2"}
EXT_VECT = {".shp", ".gpkg", ".geojson", ".kml", ".kmz", ".dxf", ".tab", ".sqlite", ".fgb", ".shx", ".dbf", ".prj", ".cpg", ".qpj", ".sbn", ".sbx", ".qix", ".lyr", ".qml", ".qlr"}
EXT_DOC = {".pdf", ".docx", ".doc", ".odt", ".pptx", ".xlsx", ".xls", ".txt", ".md", ".csv"}
EXT_IMG = {".png", ".jpg", ".jpeg"}
EXT_LAZ = {".laz", ".las"}
EXT_ARCH = {".zip", ".7z", ".rar", ".tar", ".gz"}
VEC_EXT_SET = {".shp", ".gpkg", ".geojson", ".kml", ".kmz", ".dxf", ".tab", ".sqlite", ".fgb"}


def log(msg):
    print(msg, flush=True)


# ----------------------------------------------------------------------------------------------------------
# Parcours et cache
# ----------------------------------------------------------------------------------------------------------
def parcourir(root: str, rel_base: str = "") -> tuple[list, list]:
    """os.scandir récursif -> (files [[rel, size, mtime_iso]], dirs [rel]) ; rel = chemin relatif à root."""
    files, dirs = [], []
    base = os.path.join(root, rel_base) if rel_base else root

    def walk(d, rel):
        try:
            with os.scandir(d) as it:
                entries = list(it)
        except OSError:
            return
        for e in entries:
            r = f"{rel}/{e.name}" if rel else e.name
            try:
                if e.is_dir(follow_symlinks=False):
                    dirs.append(r); walk(e.path, r)
                else:
                    st = e.stat(follow_symlinks=False)
                    files.append([r, st.st_size, datetime.datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds")])
            except OSError:
                pass

    walk(base, rel_base)
    return files, dirs


def signature(path: str) -> str:
    """Empreinte d'un listing à 2 niveaux (noms, tailles, mtimes) : change si un fichier/dossier est ajouté,
    retiré ou renommé jusqu'à 2 niveaux sous `path`."""
    items = []
    try:
        with os.scandir(path) as it:
            for e in it:
                try:
                    st = e.stat(follow_symlinks=False); items.append((e.name, int(st.st_mtime), st.st_size if e.is_file() else -1))
                except OSError:
                    continue
                if e.is_dir(follow_symlinks=False):
                    try:
                        with os.scandir(e.path) as it2:
                            for e2 in it2:
                                try:
                                    st2 = e2.stat(follow_symlinks=False); items.append((e.name + "/" + e2.name, int(st2.st_mtime), st2.st_size if e2.is_file() else -1))
                                except OSError:
                                    continue
                    except OSError:
                        pass
    except OSError:
        return "absent"
    return hashlib.sha1(repr(sorted(items)).encode("utf-8")).hexdigest()


def blocs_de(root: str, profondeur_familles: int) -> list[str]:
    """Blocs du cache : entrées de 1er niveau ; celles qui ne commencent pas par `_`/`.` descendent d'un niveau
    si profondeur_familles == 2 (region/zone, famille/sous_famille)."""
    out = []
    try:
        for e in os.scandir(root):
            if not e.is_dir(follow_symlinks=False):
                continue
            if profondeur_familles == 2 and not e.name.startswith(("_", ".")):
                subs = [s.name for s in os.scandir(e.path) if s.is_dir(follow_symlinks=False)]
                out += [f"{e.name}/{s}" for s in subs] if subs else [e.name]
            else:
                out.append(e.name)
    except OSError:
        pass
    return sorted(out)


def scan_racine(root: str, cache_dir: str, slug: str, profondeur: int, complet: bool, sans_scan: bool) -> dict:
    """Liste des fichiers d'une racine, par blocs mis en cache. Retourne {"root", "files", "dirs", "blocs", "duree_s",
    "blocs_rejoues", "blocs_rescannés"}."""
    t0 = time.time()
    cpath = Path(cache_dir) / f"scan_{slug}.json"
    cache = {}
    if cpath.exists():
        try:
            cache = json.loads(cpath.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            cache = {}
    if sans_scan:
        if not cache:
            raise SystemExit(f"--sans-model-training : aucun cache {cpath}")
        files = [f for b in cache.get("blocs", {}).values() for f in b["files"]] + cache.get("racine_files", [])
        dirs = [d for b in cache.get("blocs", {}).values() for d in b["dirs"]] + list(cache.get("blocs", {}).keys())
        return {"root": root, "files": files, "dirs": dirs, "blocs": sorted(cache.get("blocs", {})), "duree_s": 0.0, "blocs_rejoues": len(cache.get("blocs", {})), "blocs_rescannes": 0, "cache": str(cpath), "cache_date": cache.get("genere_le")}
    if not os.path.isdir(root):
        return {"root": root, "files": [], "dirs": [], "blocs": [], "duree_s": 0.0, "blocs_rejoues": 0, "blocs_rescannes": 0, "cache": str(cpath), "absent": True}
    blocs = blocs_de(root, profondeur)
    anciens = cache.get("blocs", {})
    nouveaux = {}
    rejoues = rescannes = 0
    for b in blocs:
        sig = signature(os.path.join(root, b))
        if not complet and b in anciens and anciens[b].get("signature") == sig:
            nouveaux[b] = anciens[b]; rejoues += 1
        else:
            f, d = parcourir(root, b)
            nouveaux[b] = {"signature": sig, "files": f, "dirs": d}; rescannes += 1
            log(f"  bloc {b}: {len(f)} fichiers")
    racine_files = []
    try:
        for e in os.scandir(root):
            if e.is_file(follow_symlinks=False):
                st = e.stat(); racine_files.append([e.name, st.st_size, datetime.datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds")])
    except OSError:
        pass
    cache_out = {"root": root, "genere_le": datetime.datetime.now().isoformat(timespec="seconds"), "blocs": nouveaux, "racine_files": racine_files}
    try:
        Path(cache_dir).mkdir(parents=True, exist_ok=True)
        cpath.write_text(json.dumps(cache_out, ensure_ascii=False), encoding="utf-8")
    except OSError as e:
        log(f"  cache non écrit ({e})")
    files = [f for b in nouveaux.values() for f in b["files"]] + racine_files
    dirs = [d for b in nouveaux.values() for d in b["dirs"]] + blocs
    return {"root": root, "files": files, "dirs": dirs, "blocs": blocs, "duree_s": round(time.time() - t0, 1), "blocs_rejoues": rejoues, "blocs_rescannes": rescannes, "cache": str(cpath)}


# ----------------------------------------------------------------------------------------------------------
# Outils communs
# ----------------------------------------------------------------------------------------------------------
def categorie(rel: str) -> str:
    e = os.path.splitext(rel)[1].lower()
    if e in EXT_RASTER: return "raster"
    if e in EXT_VECT: return "vecteur"
    if e in EXT_DOC: return "doc"
    if e in EXT_IMG: return "image"
    if e in EXT_LAZ: return "laz"
    if e in EXT_ARCH: return "archive"
    if e in {".json", ".yaml", ".yml"}: return "meta"
    return "autre"


def sans_junk(files):
    return [f for f in files if not f[0].endswith(JUNK)]


def lire_yaml(p):
    try:
        return yaml.safe_load(open(p, encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError) as e:
        return {"_erreur": str(e)[:200]}


def lire_json(p):
    try:
        return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError) as e:
        return {"_erreur": str(e)[:200]}


PRENOMS_CONNUS = ("Yann", "Aude", "aude")  # prénoms de contacts rencontrés dans des noms de dossiers (data_<prénom>) — à étendre
MASQUES = [
    (re.compile(r"data_[A-Z][A-Za-zéèëïôû\-]+_[A-Z][A-Za-zéèëïôû\-]+"), "data_<contact>"),
    (re.compile(r"data_(?:" + "|".join(PRENOMS_CONNUS) + r")(?![A-Za-z])"), "data_<contact>"),
    (re.compile(r"tests_[A-Z][a-zéè]+_[A-Z][a-zéè]+"), "tests_<contact>"),
    (re.compile(r"anomalie_m[a-z]+(?=\.gpkg|\b)"), "anomalie_<contact>"),
    (re.compile(r"\bM(?:me|\.) [A-Z][\w\-]+(?: ?/ ?[A-Z]\. [A-Z][\w\-]+)*"), "[contact]"),
]
ADRESSE_RE = re.compile(r"^\s*\d*\s*(?:bis\s*)?(?:Rue|Route|Chemin|Avenue|Impasse|Allée|Lieu-dit|Place|Boulevard)[^,]*,\s*", re.I)


def masquer_texte(t: str) -> str:
    for rx, rep in MASQUES:
        t = rx.sub(rep, t)
    return t


# ----------------------------------------------------------------------------------------------------------
# Zones
# ----------------------------------------------------------------------------------------------------------
def analyser_zones(scan: dict, zones_root: str) -> dict:
    files = scan["files"]
    zones = collections.OrderedDict()
    racine = {"fichiers": [], "dossiers_speciaux": {}}
    training_datasets = {}; upload_manifests = {}; raw_niveau1 = {}; mtime_max = {}; desktop_ini = 0; bak = []
    for rel, size, mtime in files:
        parts = rel.split("/")
        if rel.endswith("desktop.ini"):
            desktop_ini += 1
        if ".bak" in rel:
            bak.append(rel)
        if len(parts) >= 3 and not parts[0].startswith(("_", ".")):
            key = parts[0] + "/" + parts[1]
            z = zones.setdefault(key, {"region": parts[0], "zone_id": parts[1], "octets": 0, "n_fichiers": 0, "sous_dossiers": collections.Counter(), "sous_dossiers_n": collections.Counter(),
                                       "racine_zone": [], "raw_types": collections.Counter(), "raw_top": collections.Counter(), "training_top": collections.Counter(), "gpkg_vecteurs": [],
                                       "roboflow": collections.Counter(), "hors_convention": [], "rasters_hors_raw_mnt": [], "docs_hors_raw_docs": [], "laz": 0})
            z["octets"] += size; z["n_fichiers"] += 1
            if not rel.endswith(JUNK):
                mtime_max[key] = max(mtime_max.get(key, ""), mtime)
            sub = parts[2:]
            if len(sub) == 1:
                z["racine_zone"].append(sub[0])
                if sub[0] != "manifest.yaml" and not rel.endswith(JUNK):
                    z["hors_convention"].append(rel)
            else:
                top = sub[0]; top2 = "/".join(sub[:2]) if len(sub) > 2 else sub[0] + "/(fichier)"
                z["sous_dossiers"][top] += size; z["sous_dossiers_n"][top] += 1; z["sous_dossiers"][top2] += size; z["sous_dossiers_n"][top2] += 1
                c = categorie(rel)
                if top == "raw":
                    z["raw_types"][c] += size; z["raw_top"][sub[1] if len(sub) > 2 else "(fichier)"] += size
                    if c == "raster" and (len(sub) < 3 or sub[1] != "MNT"): z["rasters_hors_raw_mnt"].append(rel)
                    if c == "doc" and os.path.splitext(rel)[1].lower() in {".pdf", ".docx", ".doc", ".odt", ".pptx"} and (len(sub) < 3 or sub[1] != "docs"): z["docs_hors_raw_docs"].append(rel)
                    if c == "laz": z["laz"] += 1
                    if not rel.endswith(JUNK):
                        r = raw_niveau1.setdefault(key, {})
                        k1 = sub[1] if len(sub) > 2 else "(fichier) " + sub[1]
                        e = r.setdefault(k1, {"octets": 0, "n": 0, "ext": collections.Counter()})
                        e["octets"] += size; e["n"] += 1; e["ext"][os.path.splitext(rel)[1].lower()] += 1
                elif top == "training":
                    z["training_top"][sub[1] if len(sub) > 2 else "(fichier)"] += size
                    if len(sub) > 2 and sub[1] == "vecteurs" and rel.lower().endswith(".gpkg"):
                        z["gpkg_vecteurs"].append({"chemin": rel, "octets": size, "mtime": mtime})
                    if len(sub) > 2 and sub[1] == "roboflow":
                        z["roboflow"][sub[2] if len(sub) > 3 else "(fichier)"] += 1
                    if len(sub) > 3 and sub[1] == "datasets" and not rel.endswith(JUNK):
                        ds = training_datasets.setdefault(key, {}); d = ds.setdefault(sub[2], {"octets": 0, "n": 0}); d["octets"] += size; d["n"] += 1
                    if len(sub) == 4 and sub[1] == "roboflow" and sub[3] == "upload_manifest.yaml":
                        m = lire_yaml(f"{zones_root}/{rel}")
                        upload_manifests[f"{key}/{sub[2]}"] = {"n_images": len(m.get("images") or []) if isinstance(m.get("images"), (list, dict)) else None, "source_export": m.get("source_export"), "dispatched": str(m.get("dispatched")), "tags": m.get("tags")}
                    if c == "raster": z["rasters_hors_raw_mnt"].append(rel)
                else:
                    z["hors_convention"].append(rel)
        elif len(parts) == 1:
            racine["fichiers"].append([rel, size, mtime])
        else:
            d = racine["dossiers_speciaux"].setdefault(parts[0], {"octets": 0, "n": 0, "top": collections.Counter()})
            d["octets"] += size; d["n"] += 1; d["top"][parts[1]] += size
    # manifests
    for key, z in zones.items():
        m = lire_yaml(f"{zones_root}/{key}/manifest.yaml")
        src = m.get("source") or {}
        notes = m.get("notes") or []
        typed = collections.Counter(); listed = []
        for n in notes:
            s = str(n); mm = re.match(r"^\s*(ARBITRAGE|TODO|ATTENTION|DÉCISION|DECISION)\b", s)
            t = mm.group(1).replace("DECISION", "DÉCISION") if mm else "info"
            typed[t] += 1
            if t in ("ARBITRAGE", "TODO", "ATTENTION"): listed.append(s[:600])
        autres = {}
        for k, v in m.items():
            if k in ("zone_id", "region", "departement", "source", "created", "roboflow", "notes", "lien_drive_source"):
                continue
            if k == "localisation" and isinstance(v, str):
                v = ADRESSE_RE.sub("", v)
            autres[k] = v if not isinstance(v, (list, dict)) else f"<{type(v).__name__} {len(v)}>"
        z["manifest"] = {"cles": sorted(m.keys()), "zone_id_manifest": m.get("zone_id"), "region_manifest": m.get("region"), "departement": m.get("departement"), "organisme": src.get("organisme"), "licence": src.get("licence"),
                         "date_reception": str(src.get("date_reception")), "lien_drive_source": bool(src.get("lien_drive_source") or m.get("lien_drive_source")), "created": str(m.get("created")), "roboflow_tags": (m.get("roboflow") or {}).get("tags"),
                         "notes_total": len(notes), "notes_typees": dict(typed), "notes_a_traiter": listed, "notes_octets": sum(len(str(n)) for n in notes), "autres_cles": autres, "contact_present": bool(src.get("contact"))}
    for z in zones.values():
        for k in ("sous_dossiers", "sous_dossiers_n", "raw_types", "raw_top", "training_top", "roboflow"):
            z[k] = dict(z[k])
    for d in racine["dossiers_speciaux"].values():
        d["top"] = dict(d["top"])
    for r in raw_niveau1.values():
        for e in r.values():
            e["ext"] = dict(e["ext"].most_common(6))
    index_html = next(({"octets": s, "mtime": m} for r, s, m in racine["fichiers"] if r == "index.html"), None)
    archives = [[r, s, m] for r, s, m in files if r.startswith("_archives_roboflow/") and not r.endswith(JUNK)]
    return {"zones": zones, "racine": racine, "training_datasets": training_datasets, "upload_manifests": upload_manifests, "raw_niveau1": raw_niveau1, "mtime_max": mtime_max,
            "desktop_ini": desktop_ini, "bak": bak, "index_html": index_html, "archives_roboflow": archives}


def emprise_couche(chemin: str, couche: str, crs) -> dict | None:
    """Emprise ROBUSTE d'une couche en degrés : {bbox [ouest, sud, est, nord], centre [lon, lat]} ou None.

    Lue sur les emprises des entités (pyogrio.read_bounds, sans décoder les géométries) : bbox = centiles 1–99,
    centre = médiane. L'emprise totale d'une couche ne convient pas : quelques points aberrants (coordonnées
    nulles, outre-mer d'un inventaire national) suffisent à l'étendre à un hémisphère.
    ponytail: relu à chaque inventaire (~5 min de plus sur le Drive, surtout les inventaires nationaux) ; si ça pèse,
    mettre en cache par (chemin, taille, date) dans --cache.
    """
    try:
        import numpy as np
        import pyogrio
        from pyproj import Transformer
        b = pyogrio.read_bounds(chemin, layer=couche)[1]
        b = b[:, np.isfinite(b).all(axis=0)]
        if crs is None or not b.shape[1]:
            return None
        t = Transformer.from_crs(crs, 4326, always_xy=True)
        w, s = t.transform(b[0], b[1]); e, n = t.transform(b[2], b[3])
        ok = np.isfinite(w) & np.isfinite(s) & np.isfinite(e) & np.isfinite(n) & (np.abs(w) <= 180) & (np.abs(e) <= 180) & (np.abs(s) <= 90) & (np.abs(n) <= 90)
        if not ok.any():
            return None
        w, s, e, n = w[ok], s[ok], e[ok], n[ok]
        r = lambda v: round(float(v), 5)
        return {"bbox": [r(np.percentile(w, 1)), r(np.percentile(s, 1)), r(np.percentile(e, 99)), r(np.percentile(n, 99))],
                "centre": [r(np.median((w + e) / 2)), r(np.median((s + n) / 2))]}
    except Exception:  # noqa: BLE001 - CRS inconnu de pyproj, couche sans géométrie, fichier illisible
        return None


def union_bbox(bbs: list) -> list | None:
    bbs = [b for b in bbs if b]
    return [min(b[0] for b in bbs), min(b[1] for b in bbs), max(b[2] for b in bbs), max(b[3] for b in bbs)] if bbs else None


def lire_gpkgs(scan: dict, zones_root: str) -> dict:
    """Couches des GPKG de training/vecteurs et raw/ (pyogrio) -> {rel: {octets, couches, dans_raw}}.

    Les shapefiles de raw/ ne sont lus (entrée marquée `shp`) que pour les zones sans AUCUN GPKG : ils ne
    servent qu'à situer la zone sur la carte du site.
    """
    try:
        import pyogrio
    except ImportError:
        pyogrio = None
    out = {}
    cle = lambda rel: "/".join(rel.split("/")[:2])
    est_gpkg = lambda rel: rel.lower().endswith(".gpkg") and ("/training/vecteurs/" in rel or "/raw/" in rel)
    avec_gpkg = {cle(rel) for rel, _, _ in scan["files"] if est_gpkg(rel)}
    for rel, size, _ in scan["files"]:
        shp = rel.lower().endswith(".shp") and "/raw/" in rel and cle(rel) not in avec_gpkg
        if not (est_gpkg(rel) or shp):
            continue
        p = f"{zones_root}/{rel}"; d = {"octets": size, "couches": {}, "dans_raw": "/raw/" in rel, "shp": shp}
        if pyogrio is None:
            d["erreur"] = "pyogrio absent"; out[rel] = d; continue
        try:
            for lyr in pyogrio.list_layers(p)[:, 0]:
                try:
                    info = pyogrio.read_info(p, layer=lyr, force_feature_count=True, force_total_bounds=True)
                    props = [str(f) for f in info.get("fields", [])]
                    d["couches"][str(lyr)] = {"n": int(info.get("features", -1)), "crs": str(info.get("crs"))[:30] if info.get("crs") else None, "geom": info.get("geometry_type"),
                                              "bounds": [round(float(b), 1) for b in info["total_bounds"]] if info.get("total_bounds") is not None else None, "champs": props[:40],
                                              "emprise": emprise_couche(p, lyr, info.get("crs")) if int(info.get("features", 0)) > 0 else None,
                                              "decision_humaine": "decision_humaine" in props, "geom_origine": "geom_origine" in props}
                except Exception as e:  # noqa: BLE001 - pyogrio lève des types variés
                    d["couches"][str(lyr)] = {"erreur": str(e)[:200]}
        except Exception as e:  # noqa: BLE001
            d["erreur"] = str(e)[:200]
        out[rel] = d
    return out


# ----------------------------------------------------------------------------------------------------------
# Dépôt, plugin, model-training
# ----------------------------------------------------------------------------------------------------------
def lire_repo(repo: str) -> dict:
    datasets = {}
    for p in sorted(Path(repo, "manifests", "split").glob("*.yaml")):
        m = lire_yaml(p); cfg = m.get("config", {}) or {}; tuiles = m.get("tuiles", []) or []
        par_split = {}
        for t in tuiles:
            d = par_split.setdefault(t.get("split"), {"images": 0, "annotees": 0, "n_annotations": 0}); d["images"] += 1
            na = t.get("n_annotations", 0) or 0; d["n_annotations"] += na
            if na: d["annotees"] += 1
        couches = cfg.get("couches", {}) or {}
        if not m.get("dataset"):
            continue
        datasets[m["dataset"]] = {"dataset": m["dataset"], "zone": m.get("zone"), "genere_le": str(m.get("genere_le")), "seed": m.get("seed"), "split_depuis": m.get("split_depuis"), "gpkg": cfg.get("gpkg"), "raster": cfg.get("raster"),
                                  "tuile_px": cfg.get("tuile_px"), "gsd": (m.get("grille") or {}).get("gsd_m_px"), "bloc_m": cfg.get("bloc_m"),
                                  "classes": sorted({v.get("classe") for v in couches.values() if isinstance(v, dict) and v.get("classe") and not v.get("ignorer")}),
                                  "couches_ignorees": sorted(k for k, v in couches.items() if isinstance(v, dict) and v.get("ignorer")), "couches_source": sorted(couches.keys()),
                                  "comptes": m.get("comptes"), "images_par_split": par_split, "n_tuiles": len(tuiles), "hashes_sha1": m.get("hashes_sha1"), "manifest": f"manifests/split/{p.name}"}
    corpus = {}
    for p in sorted(Path(repo, "manifests", "corpus").glob("*.yaml")):
        m = lire_yaml(p); ds = m.get("datasets", {}) or {}
        if not m.get("corpus"):
            continue
        tot = {}
        for name, d in ds.items():
            for s, sd in ((d or {}).get("splits") or {}).items():
                t = tot.setdefault(s, {"images": 0, "annotations": {}}); t["images"] += sd.get("images", 0) or 0
                for c, n in (sd.get("annotations") or {}).items(): t["annotations"][c] = t["annotations"].get(c, 0) + n
        corpus[m["corpus"]] = {"corpus": m["corpus"], "genere_le": str(m.get("genere_le")), "outil_commit": m.get("outil_commit"), "classes": m.get("classes"), "fusions": m.get("fusions"),
                               "datasets": {k: {"zone": (v or {}).get("zone"), "splits": (v or {}).get("splits"), "gpkg": (v or {}).get("gpkg"), "raster": (v or {}).get("raster"), "genere_le_dataset": str((v or {}).get("genere_le_dataset"))} for k, v in ds.items()},
                               "totaux": tot, "manifest": f"manifests/corpus/{p.name}"}
    configs = {}
    for p in sorted(Path(repo, "configs").glob("*.yaml")):
        try:
            txt = p.read_text(encoding="utf-8"); m = yaml.safe_load(txt)
        except (OSError, yaml.YAMLError) as e:
            configs[p.name] = {"erreur": str(e)[:100]}; continue
        if not isinstance(m, dict):
            continue
        lignes = [l for l in txt.splitlines() if re.match(r"^\s*(raster|gpkg)\s*:", l)]
        configs[p.name] = {"fichier": p.name, "dataset": m.get("dataset"), "zone": m.get("zone"), "gpkg": m.get("gpkg"), "raster": m.get("raster"),
                           "chemins_sans_equivalent_drive": [l.strip() for l in lignes if "Drive" not in l and "G:" not in l and "zones/" not in l],
                           "type": "slice" if m.get("dataset") and m.get("raster") else ("corpus" if m.get("datasets") or m.get("corpus") else "autre")}
    ent = lire_yaml(Path(repo, "taxonomy", "entities.yaml"))
    ents = ent.get("entities", ent) if isinstance(ent, dict) else ent
    entities = []
    if isinstance(ents, list):
        entities = [{k: e.get(k) for k in ("id", "label_fr", "status", "morphology", "plugin_entity_id", "roboflow_classes")} for e in ents if isinstance(e, dict)]
    elif isinstance(ents, dict):
        entities = [{"id": k, **{kk: e.get(kk) for kk in ("label_fr", "status", "morphology", "plugin_entity_id", "roboflow_classes")}} for k, e in ents.items() if isinstance(e, dict)]
    return {"datasets": datasets, "corpus": corpus, "configs": configs, "entities": entities}


def lire_eval(d: str) -> dict | None:
    p = f"{d}/metriques_eval.json"
    if not os.path.exists(p):
        return None
    m = lire_json(p); ds = m.get("dataset") or {}
    r = {"critere": m.get("critere"), "unite": m.get("unite"), "tolerance_m": m.get("tolerance_m"), "genere_le": m.get("genere_le"), "corpus": os.path.basename(str(ds.get("chemin", "")).rstrip("/")),
         "splits": ds.get("splits"), "n_images": ds.get("n_images"), "n_gt": ds.get("n_gt"), "modeles": {}}
    for n, v in (m.get("modeles") or {}).items():
        g = v.get("global") or {}
        r["modeles"][n] = {"F1": g.get("F1"), "P": g.get("P"), "R": g.get("R"), "AP50": g.get("AP50"), "seuil_f1max": g.get("seuil_f1max"), "n_gt": g.get("n_gt"), "etude_seuil": bool(g.get("etude_seuil")), "poids": v.get("poids"),
                           "par_classe": {c: {k: cv.get(k) for k in ("F1", "P", "R", "AP50", "seuil_f1max", "n_gt")} for c, cv in (v.get("par_classe") or {}).items()},
                           "zones": sorted((v.get("par_zone_classe") or v.get("par_zone") or {}).keys()), "classes": sorted((v.get("par_classe") or {}).keys())}
    return r


def lire_plugin(models_dir: str) -> dict:
    P = str(Path(models_dir).parent)  # data/
    out = {"modeles": {}, "zones_corpus": {"zones": [], "modeles": None, "cles": []}, "entities_catalog": None}
    for d in sorted(Path(models_dir).glob("*/")):
        if not (d / "model_card.yaml").exists():
            continue
        nom = d.name; mc = lire_yaml(d / "model_card.yaml"); th = mc.get("thresholds") or {}
        desc = " ".join(str(x) for x in (mc.get("description", ""), th.get("seuils_provenance", ""), (th.get("fiabilite") or {}).get("provenance", "")))
        corpus = sorted(set(re.findall(r"corpus ([a-z0-9_]+_v\d[a-z0-9_]*)", desc)))
        evals = {}
        for sub in ("evaluation", "evaluation_couverture", "evaluation_axe"):
            e = lire_eval(str(d / "entrainement" / sub))
            if e: evals[sub] = e
        dt = mc.get("derived_targets")
        out["modeles"][nom] = {"id": mc.get("id"), "display_name": mc.get("display_name"), "status": mc.get("status"), "version": mc.get("version"), "task": mc.get("task"), "architecture": mc.get("architecture"),
                               "resolution_train": mc.get("resolution_train"), "gsd": ((mc.get("preferred_rvt") or {}).get("params") or {}).get("gsd_m"), "classes": [c.get("name") for c in mc.get("classes") or [] if isinstance(c, dict)],
                               "fiche_presente": all(bool(c.get("fiche")) for c in mc.get("classes") or [] if isinstance(c, dict)), "derived_targets": [t.get("id") or t.get("name") for t in dt] if isinstance(dt, list) else dt,
                               "seuil_defaut": th.get("confidence_default"), "seuil_par_classe": th.get("confidence_per_class"), "seuils_provenance": str(th.get("seuils_provenance", ""))[:500],
                               "fiabilite_source": (th.get("fiabilite") or {}).get("source"), "fiabilite_critere": (th.get("fiabilite") or {}).get("critere"), "corpus_cites": corpus,
                               "poids": sorted([(p.name, p.stat().st_size) for p in (d / "weights").glob("*")]) if (d / "weights").is_dir() else [], "evals": evals,
                               "comparaisons": sorted(p.name for p in (d / "entrainement").glob("comparaison_*/")) if (d / "entrainement").is_dir() else [],
                               "visualizations_present": (d / "visualizations").is_dir(), "evaluation_results_legacy": (d / "evaluation_results.json").exists(),
                               "dossier_entrainement": sorted(os.listdir(d / "entrainement")) if (d / "entrainement").is_dir() else None}
    zc = lire_json(f"{P}/zones_corpus.json") if os.path.exists(f"{P}/zones_corpus.json") else {}
    out["zones_corpus"] = {"zones": sorted((zc.get("zones") or {}).keys()), "modeles": zc.get("modeles"), "cles": sorted(zc.keys())}
    if os.path.exists(f"{P}/entities_catalog.json"):
        ec = lire_json(f"{P}/entities_catalog.json"); ents = ec.get("entities") if isinstance(ec, dict) else ec
        out["entities_catalog"] = sorted((e.get("id") for e in ents if isinstance(e, dict)) if isinstance(ents, list) else list(ents.keys()) if isinstance(ents, dict) else [])
    return out


def analyser_mt(scan: dict, mt_root: str) -> dict:
    files = sans_junk(scan["files"])
    out = {"total_octets": sum(s for _, s, _ in files), "n_fichiers": len(files), "racine_fichiers": [], "poids_base": [], "datasets_racine": {}, "datasets_famille": {}, "corpus": {}, "runs": {}, "inference": {},
           "legacy": {"octets": 0, "n": 0, "top": collections.Counter()}, "familles": collections.OrderedDict(), "autres": collections.Counter()}

    def agg(d, key, size, mtime):
        e = d.setdefault(key, {"octets": 0, "n": 0, "mtime_min": "9", "mtime_max": "", "fichiers": set()})
        e["octets"] += size; e["n"] += 1; e["mtime_min"] = min(e["mtime_min"], mtime); e["mtime_max"] = max(e["mtime_max"], mtime)
        return e

    for rel, size, mtime in files:
        p = rel.split("/")
        if len(p) == 1:
            out["racine_fichiers"].append([rel, size, mtime]); continue
        top = p[0]
        if top == "_poids_base":
            out["poids_base"].append([rel, size, mtime]); continue
        if top == "legacy_2025":
            out["legacy"]["octets"] += size; out["legacy"]["n"] += 1; out["legacy"]["top"][p[1] if len(p) > 2 else "(fichier)"] += size; continue
        if top.startswith("."):
            continue
        if top == "_datasets":
            if len(p) == 2:
                out["autres"]["_datasets/(fichier) " + p[1]] += size; continue
            e = agg(out["datasets_racine"], p[1], size, mtime)
            if len(p) == 3: e["fichiers"].add(p[2])
            continue
        fam = out["familles"].setdefault(top, {"octets": 0, "n": 0, "sous": collections.Counter()})
        fam["octets"] += size; fam["n"] += 1
        if len(p) < 3:
            out["autres"][f"{top}/(fichier) {p[1]}"] += size; continue
        sous = p[1]; fam["sous"][sous] += size
        kind = p[2] if len(p) > 3 else "(fichier)"; rest = p[3:]
        if kind in ("corpus", "dataset", "datasets") and len(rest) >= 2 and not rest[0].startswith(("_", ".")):
            e = agg(out["corpus"], f"{top}/{sous}/{kind}/{rest[0]}", size, mtime); e.update({"famille": top, "sous_famille": sous, "dossier": kind, "nom": rest[0]})
            if len(rest) == 2: e["fichiers"].add(rest[1])
            elif len(rest) > 2: e["fichiers"].add(rest[1] + "/")
        elif kind == "_datasets" and rest:
            e = agg(out["datasets_famille"], f"{top}/{sous}/_datasets/{rest[0]}", size, mtime); e.update({"famille": top, "sous_famille": sous, "nom": rest[0]})
            if len(rest) == 2: e["fichiers"].add(rest[1])
        elif kind == "runs" and len(rest) >= 2 and rest[0] in ("training", "inference", "validation", "segment"):
            if rest[0] == "training":
                e = agg(out["runs"], f"{top}/{sous}/runs/training/{rest[1]}", size, mtime); e.update({"famille": top, "sous_famille": sous, "nom": rest[1]})
                if len(rest) == 3: e["fichiers"].add(rest[2])
                elif len(rest) > 3: e["fichiers"].add(rest[2] + "/")
                if len(rest) >= 4 and rest[2].startswith("evaluation") and rest[3] == "metriques_eval.json": e.setdefault("evals", []).append("/".join(rest[2:]))
                if len(rest) >= 3 and rest[2] == "package": e["package"] = True
                if len(rest) == 3 and rest[2].endswith((".pth", ".pt")): e.setdefault("poids", []).append([rest[2], size])
                if len(rest) >= 4 and rest[2] in ("weights", "checkpoints") and rest[3].endswith((".pth", ".pt")): e.setdefault("poids", []).append([rest[2] + "/" + rest[3], size])
            else:
                agg(out["inference"], f"{top}/{sous}/runs/{rest[0]}/{rest[1]}", size, mtime)
        elif kind == "runs" and rest:
            e = agg(out["runs"], f"{top}/{sous}/runs/{rest[0]}", size, mtime); e.update({"famille": top, "sous_famille": sous, "nom": rest[0], "hors_convention": True})
            if len(rest) == 2: e["fichiers"].add(rest[1])
            elif len(rest) > 2: e["fichiers"].add(rest[1] + "/")
        else:
            out["autres"][f"{top}/{sous}/{kind}"] += size
    for key, e in out["runs"].items():
        e["evals_lues"] = {}
        for ev in e.get("evals", []):
            r = lire_eval(f"{mt_root}/{key}/{os.path.dirname(ev)}")
            e["evals_lues"][ev] = r or {"erreur": "illisible"}
    for key, e in out["corpus"].items():
        for mf in ("corpus_manifest.yaml", "manifest.yaml"):
            if mf in e["fichiers"]:
                m = lire_yaml(f"{mt_root}/{key}/{mf}")
                e["manifest"] = {"corpus": m.get("corpus"), "genere_le": str(m.get("genere_le")), "classes": m.get("classes"), "datasets": sorted((m.get("datasets") or {}).keys()) if isinstance(m.get("datasets"), dict) else m.get("datasets"), "outil_commit": m.get("outil_commit")}
                break
    for k in ("datasets_racine", "datasets_famille", "corpus", "runs", "inference"):
        for e in out[k].values(): e["fichiers"] = sorted(e["fichiers"])[:40]
    out["legacy"]["top"] = dict(out["legacy"]["top"]); out["autres"] = dict(out["autres"])
    for f in out["familles"].values(): f["sous"] = dict(f["sous"])
    return out


# ----------------------------------------------------------------------------------------------------------
# Assemblage (schéma 2026-10-28)
# ----------------------------------------------------------------------------------------------------------
def assembler(zinfo: dict, gp: dict, rs: dict, pl: dict, mt: dict, racines: dict, registre: dict, readme_txt: str) -> tuple[dict, list]:
    ZONES = racines["v2"]; MTR = racines["model_training"]; PLUGIN = racines["plugin"]; REPO = racines["repo"]
    inc = []

    def incoh(code, gravite, objet, constat, preuve):
        inc.append({"code": code, "gravite": gravite, "objet": objet, "constat": constat, "preuve": preuve})

    reg = {m.get("nom"): m for m in (registre or {}).get("modeles", []) if isinstance(m, dict)}
    v2 = zinfo; bis = zinfo
    # datasets
    ds_drive = {}
    for n in mt["datasets_racine"]: ds_drive.setdefault(n, []).append(f"model-training/_datasets/{n}")
    for k, e in mt["datasets_famille"].items(): ds_drive.setdefault(e["nom"], []).append(f"model-training/{k}")
    for z, dd in bis["training_datasets"].items():
        for n in dd: ds_drive.setdefault(n, []).append(f"data_regions_v2/{z}/training/datasets/{n}")
    corpus_of_ds = collections.defaultdict(list)
    for c, v in rs["corpus"].items():
        for d in v["datasets"]: corpus_of_ds[d].append(c)
    cfg_by_ds = {v["dataset"]: v for v in rs["configs"].values() if v.get("dataset")}
    datasets = []
    for n, d in sorted(rs["datasets"].items()):
        mm = re.match(r"^([a-z]+(?:_(?:fr|ie|charb))?)_", n); fam = mm.group(1) if mm else n.split("_")[0]
        ann = {s: sum(v.values()) for s, v in (d["comptes"] or {}).items() if isinstance(v, dict)}
        cfg = cfg_by_ds.get(n, {})
        datasets.append({"nom": n, "zone": d["zone"], "famille": fam, "genere_le": d["genere_le"], "classes": d["classes"], "couches_source": d["couches_source"], "couches_ignorees": d["couches_ignorees"], "tuiles": d["n_tuiles"],
                         "images_par_split": d["images_par_split"], "annotations_par_split_classe": d["comptes"], "annotations_total": sum(ann.values()), "gsd_m": d["gsd"], "tuile_px": d["tuile_px"], "gpkg_source": d["gpkg"],
                         "raster_source": d["raster"], "split_depuis": d["split_depuis"], "config": cfg.get("fichier"), "config_equivalent_drive_commente": (not cfg.get("chemins_sans_equivalent_drive")) if cfg else None,
                         "corpus": sorted(corpus_of_ds.get(n, [])), "emplacements_drive": sorted(ds_drive.get(n, [])), "manifest_repo": d["manifest"], "representation": "crim" if "crim648" in n else ("csl" if "csl648" in n else "ld")})
    ds_by_name = {d["nom"]: d for d in datasets}
    for d in datasets:
        if not d["emplacements_drive"]: incoh("DATASET_SANS_DRIVE", "élevée", d["nom"], "dataset découpé (manifest versionné) sans AUCUNE copie trouvée sur le Drive", d["manifest_repo"])
        if len(d["emplacements_drive"]) > 1: incoh("DATASET_DOUBLON_DRIVE", "faible", d["nom"], "dataset présent à plusieurs emplacements Drive", d["emplacements_drive"])
        if not d["corpus"]: incoh("DATASET_SANS_CORPUS", "faible", d["nom"], "dataset découpé qu'aucun corpus versionné ne consomme", d["manifest_repo"])
    for n in sorted(set(ds_drive) - set(ds_by_name)):
        if n.startswith(("35_anomalie", "veille_irlande")): continue
        incoh("DATASET_DRIVE_SANS_MANIFEST", "moyenne", n, "dossier de dataset sur le Drive sans manifest versionné dans manifests/split/", ds_drive[n])
    for f, c in rs["configs"].items():
        if c.get("type") == "slice" and c["dataset"] not in ds_by_name: incoh("CONFIG_SANS_MANIFEST", "faible", f, "config de découpe sans manifest de split versionné", f"configs/{f}")
        if c.get("chemins_sans_equivalent_drive"): incoh("CONFIG_SANS_EQUIV_DRIVE", "moyenne", f, "chemin raster/gpkg local sans équivalent Drive en commentaire (règle 2026-09-09)", c["chemins_sans_equivalent_drive"])
    # corpus
    corpus_drive = {}
    for k, e in mt["corpus"].items(): corpus_drive.setdefault(e["nom"], []).append({"chemin": f"model-training/{k}", "dossier": e["dossier"], "octets": e["octets"], "n": e["n"], "mtime_max": e["mtime_max"], "manifest": e.get("manifest")})
    runs_by_corpus = collections.defaultdict(list)
    for k, e in mt["runs"].items():
        for ev, r in (e.get("evals_lues") or {}).items():
            if r.get("corpus"): runs_by_corpus[r["corpus"]].append(k)
    corpus = []
    for n, c in sorted(rs["corpus"].items()):
        zones_c = sorted({v["zone"] for v in c["datasets"].values() if v.get("zone")})
        corpus.append({"nom": n, "genere_le": c["genere_le"], "outil_commit": c["outil_commit"], "classes": c["classes"], "fusions": c["fusions"], "datasets": sorted(c["datasets"]), "zones": zones_c, "totaux": c["totaux"],
                       "manifest_repo": c["manifest"], "drive": corpus_drive.get(n, []), "runs_drive": sorted(set(runs_by_corpus.get(n, []))), "famille_drive": sorted({x["chemin"].split("/")[1] for x in corpus_drive.get(n, [])})})
        if not corpus_drive.get(n): incoh("CORPUS_SANS_DRIVE", "élevée", n, "corpus versionné sans copie sur le Drive", c["manifest"])
        for x in corpus_drive.get(n, []):
            if x["dossier"] != "corpus": incoh("CORPUS_DOSSIER_NOMMAGE", "faible", n, f"corpus déposé sous `{x['dossier']}/` au lieu de `corpus/`", x["chemin"])
    for n in sorted(set(corpus_drive) - set(rs["corpus"])):
        incoh("CORPUS_DRIVE_SANS_MANIFEST", "moyenne", n, "corpus/dataset d'entraînement sur le Drive sans manifest versionné dans manifests/corpus/", [x["chemin"] for x in corpus_drive[n]])
    # runs
    runs = []
    for k, e in sorted(mt["runs"].items()):
        evals = [{"dossier": ev, **r} for ev, r in (e.get("evals_lues") or {}).items()]
        runs.append({"chemin": f"model-training/{k}", "famille": e["famille"], "sous_famille": e["sous_famille"], "nom": e["nom"], "octets": e["octets"], "n_fichiers": e["n"], "mtime_min": e["mtime_min"], "mtime_max": e["mtime_max"],
                     "poids": e.get("poids"), "package": bool(e.get("package")), "metrics_csv": "metrics.csv" in e["fichiers"], "evals": evals, "hors_convention": bool(e.get("hors_convention")), "fichiers_racine": e["fichiers"]})
        if not e.get("poids") and not e.get("package") and not evals: incoh("RUN_SANS_POIDS_NI_EVAL", "moyenne", k, "dossier de run sans poids, sans package, sans évaluation (lancement raté ou run partiel)", e["fichiers"][:10])
        elif (e.get("poids") or e.get("package")) and not evals: incoh("RUN_SANS_EVAL", "moyenne", k, "run avec poids mais sans metriques_eval.json (« sans mesure »)", e["fichiers"][:10])
    # modèles
    modeles = []; seuils_divergents = []
    noms = set(pl["modeles"]) | set(reg)
    evals_models = {}
    for r in runs:
        for ev in r["evals"]:
            for mn, mv in (ev.get("modeles") or {}).items():
                evals_models.setdefault(mn, []).append({"run": r["chemin"], "eval": ev["dossier"], "critere": ev.get("critere"), "corpus": ev.get("corpus"), "F1": mv["F1"], "AP50": mv["AP50"], "seuil_f1max": mv["seuil_f1max"], "zones": mv["zones"]})
    noms |= set(evals_models)
    corpus_by_name = {c["nom"]: c for c in corpus}
    for n in sorted(noms):
        p = pl["modeles"].get(n); g = reg.get(n); ev = evals_models.get(n, [])
        corpus_cites = set(p["corpus_cites"]) if p else set()
        if p:
            for e in p["evals"].values():
                if e.get("corpus"): corpus_cites.add(e["corpus"])
        for e in ev:
            if e.get("corpus"): corpus_cites.add(e["corpus"])
        corpus_cites = sorted(corpus_cites)
        zones_apprises = sorted({z for c in corpus_cites for z in corpus_by_name.get(c, {}).get("zones", [])})
        zones_mesurees = set()
        if p:
            for e in p["evals"].values():
                for mm, mv in e["modeles"].items():
                    if mm == n: zones_mesurees |= set(mv["zones"])
        for e in ev: zones_mesurees |= set(e["zones"])
        eval_ref = None; alias = None
        if p and p["evals"].get("evaluation"):
            keys = list(p["evals"]["evaluation"]["modeles"])
            if n not in keys:
                cand = [k for k in keys if k.startswith(n)]
                if len(cand) == 1:
                    alias = cand[0]; incoh("EVAL_NOM_DIFFERENT", "faible", n, f"le modèle est mesuré sous le nom « {alias} » dans son metriques_eval.json", f"{PLUGIN}/{n}/entrainement/evaluation/metriques_eval.json")
            if n in keys or alias:
                x = p["evals"]["evaluation"]["modeles"][n if n in keys else alias]
                eval_ref = {"source": "plugin entrainement/evaluation", "critere": p["evals"]["evaluation"]["critere"], "F1": x["F1"], "AP50": x["AP50"], "seuil_f1max": x["seuil_f1max"]}
                if alias: zones_mesurees |= set(x["zones"])
        if eval_ref is None and ev:
            x = ev[0]; eval_ref = {"source": x["run"] + "/" + x["eval"], "critere": x["critere"], "F1": x["F1"], "AP50": x["AP50"], "seuil_f1max": x["seuil_f1max"]}
        modeles.append({"nom": n, "eval_alias": alias, "installe_plugin": bool(p), "statut_plugin": p["status"] if p else None, "statut_registre": g.get("statut") if g else None, "display_name": p["display_name"] if p else None,
                        "tache": p["task"] if p else (g.get("tache") if g else None), "classes": p["classes"] if p else None, "corpus": corpus_cites, "zones_apprises": zones_apprises, "zones_mesurees": sorted(zones_mesurees),
                        "registre_zones": g.get("zones") if g else None, "registre_evaluation": g.get("evaluation") if g else None, "eval_reference": eval_ref, "seuil_deploye": p["seuil_defaut"] if p else None,
                        "seuil_par_classe": p["seuil_par_classe"] if p else None, "fiabilite_source": p["fiabilite_source"] if p else None, "fiabilite_critere": p["fiabilite_critere"] if p else None,
                        "evals_plugin": {k: {"critere": e["critere"], "corpus": e["corpus"], "n_images": e["n_images"], "n_gt": e["n_gt"], "modeles": e["modeles"]} for k, e in p["evals"].items()} if p else None,
                        "evals_drive": ev, "poids_plugin": p["poids"] if p else None, "fiche_presente": p["fiche_presente"] if p else None, "evaluation_results_legacy": p["evaluation_results_legacy"] if p else None,
                        "dans_registre": bool(g), "registre_notes_present": bool(g and g.get("notes"))})
        if p and g and g.get("statut") and p["status"] != g["statut"]: incoh("STATUT_REGISTRE_VS_PLUGIN", "moyenne", n, f"statut registre « {g['statut']} » ≠ statut model_card plugin « {p['status']} »", f"{ZONES}/modeles.yaml vs {PLUGIN}/{n}/model_card.yaml")
        if g and not p and str(g.get("statut", "")).startswith("production"): incoh("REGISTRE_PRODUCTION_NON_INSTALLE", "élevée", n, "registre « production » pour un modèle absent du plugin vivant", f"{ZONES}/modeles.yaml")
        if p and not g and reg: incoh("PLUGIN_ABSENT_REGISTRE", "élevée", n, "modèle installé au plugin absent du registre modeles.yaml", f"{PLUGIN}/{n}")
        if p and g and g.get("evaluation") and p["seuil_defaut"] is not None and g["evaluation"].get("seuil") != p["seuil_defaut"]: seuils_divergents.append(f"{n} : registre {g['evaluation'].get('seuil')} / déployé {p['seuil_defaut']}")
        if g and g.get("zones") is not None and zones_apprises:
            rz = set(g["zones"]); za = {z.split("/", 1)[-1] for z in zones_apprises}
            if rz != za: incoh("ZONES_REGISTRE_VS_CORPUS", "moyenne", n, f"zones du registre {sorted(rz)} ≠ zones des datasets du corpus {sorted(za)}", f"{ZONES}/modeles.yaml vs manifests/corpus")
        if p and not p["corpus_cites"]: incoh("MODEL_CARD_SANS_CORPUS", "moyenne", n, "model_card sans nom de corpus explicite — jointure corpus↔modèle déduite du chemin de l'éval", f"{PLUGIN}/{n}/model_card.yaml")
        if p:
            for k, e in p["evals"].items():
                if e["critere"] is None: incoh("EVAL_SANS_CRITERE", "faible", f"{n}/{k}", "metriques_eval.json sans champ `critere` (completer_metriques_eval.py non passé)", f"{PLUGIN}/{n}/entrainement/{k}/metriques_eval.json")
            if p["evaluation_results_legacy"]: incoh("EVAL_LEGACY_PRESENTE", "info", n, "evaluation_results.json legacy encore à la racine du modèle", f"{PLUGIN}/{n}/evaluation_results.json")
    if seuils_divergents: incoh("SEUIL_REGISTRE_EST_F1MAX", "faible", "modeles.yaml", "evaluation.seuil du registre = F1-max MESURÉ, jamais le seuil DÉPLOYÉ", seuils_divergents)
    # zones
    ds_by_zone = collections.defaultdict(list)
    for d in datasets: ds_by_zone[d["zone"]].append(d["nom"])
    corpus_by_zone = collections.defaultdict(set)
    for c in corpus:
        for z in c["zones"]: corpus_by_zone[z].add(c["nom"])
    mod_app = collections.defaultdict(set); mod_mes = collections.defaultdict(set)
    for m in modeles:
        for z in m["zones_apprises"]: mod_app[z].add(m["nom"])
        for z in m["zones_mesurees"]: mod_mes[z].add(m["nom"])
    zones = []
    for key, z in v2["zones"].items():
        man = z.get("manifest") or {}; raw1 = bis["raw_niveau1"].get(key, {})
        gpkgs = []
        for g_ in z["gpkg_vecteurs"]:
            info = gp.get(g_["chemin"], {}); couches = []
            for ln, c in (info.get("couches") or {}).items():
                if "erreur" in c: couches.append({"nom": ln, "erreur": c["erreur"]}); continue
                couches.append({"nom": ln, "n": c["n"], "geom": c["geom"], "crs": c["crs"], "revue_humaine": bool(c["decision_humaine"]), "geom_origine": bool(c["geom_origine"]),
                                "role": "supprimees" if ln.endswith("_supprimees") else ("doublons" if ln.endswith("_doublons") else ("sam" if ln.endswith("_sam") else ("ignorer" if "ignorer" in ln else "entites")))})
            # canonique = <zone_id>_<quoi>_vN.gpkg (entités : <zone_id>_entites_l93_vN ; autres couches versionnées : <zone_id>_enclos_emprises_v1…)
            gpkgs.append({"fichier": os.path.basename(g_["chemin"]), "chemin": g_["chemin"], "octets": g_["octets"], "mtime": g_["mtime"], "couches": couches, "nommage_canonique": bool(re.match(rf"^{re.escape(z['zone_id'])}_[a-z0-9_]+_v\d+\.gpkg$", os.path.basename(g_["chemin"])))})
        raw_gpkgs = [{"chemin": rel, "couches": {ln: c.get("n") for ln, c in d["couches"].items()}} for rel, d in gp.items() if d["dans_raw"] and not d.get("shp") and rel.startswith(key + "/")]
        # emprise (carte du site) : GPKG d'entités, sinon autres GPKG de training/vecteurs (emprises annexes : elles débordent parfois de la zone),
        # sinon vecteurs livrés (GPKG, sinon shapefiles) — la première source qui situe
        emprise = None
        de_la_zone = [(rel, d) for rel, d in gp.items() if rel.startswith(key + "/")]
        for source, fichiers in (("training/vecteurs", [x for x in de_la_zone if not x[1]["dans_raw"] and "_entites_" in x[0]]), ("training/vecteurs (hors GPKG d'entités)", [x for x in de_la_zone if not x[1]["dans_raw"]]), ("raw (GPKG livrés)", [x for x in de_la_zone if x[1]["dans_raw"] and not x[1].get("shp")]),
                                 ("raw (shapefiles livrés)", [x for x in de_la_zone if x[1].get("shp")])):
            situees = [(c, rel) for rel, d in fichiers for c in d["couches"].values() if c.get("emprise")]
            if situees:
                # marqueur = centre de la couche la plus fournie ; rectangle = union des couches
                emprise = {"bbox": union_bbox([c["emprise"]["bbox"] for c, _ in situees]), "centre": max(situees, key=lambda x: x[0].get("n", 0))[0]["emprise"]["centre"],
                           "source": source, "fichiers": sorted({os.path.basename(rel) for _, rel in situees})[:6]}
                break
        ecarts = []
        for rel in z["hors_convention"]: ecarts.append(f"fichier hors convention à la racine de la zone : {rel.split('/')[-1]}")
        for k1 in raw1:
            if k1 not in ("MNT", "docs") and not k1.startswith("(fichier)") and any(e in (".tif", ".vrt", ".asc") for e in raw1[k1]["ext"]):
                ecarts.append(f"rasters hors raw/MNT/ : raw/{k1}/ ({raw1[k1]['n']} fichiers, {raw1[k1]['octets']/2**30:.2f} Gio)")
        if z["docs_hors_raw_docs"]: ecarts.append(f"documents hors raw/docs/ : {len(z['docs_hors_raw_docs'])}")
        if "datasets" in z["training_top"]: ecarts.append("training/datasets/ dans la zone (les datasets découpés vivent aussi dans model-training/)")
        non_ascii = [k1 for k1 in raw1 if not k1.startswith("(fichier)") and not re.match(r"^[A-Za-z0-9_]+$", k1)]
        if non_ascii: ecarts.append("sous-dossier de raw/ hors nommage ASCII (accent ou tiret) : " + ", ".join(non_ascii))
        canon = [g_ for g_ in gpkgs if g_["nommage_canonique"] and "_entites_" in g_["fichier"]]
        if len(canon) > 1: ecarts.append("plusieurs versions canoniques de GPKG d'entités sans indication de la version courante : " + ", ".join(g_["fichier"] for g_ in canon))
        if [g_ for g_ in gpkgs if not g_["nommage_canonique"]]: ecarts.append("GPKG hors nommage <zone>_entites_l93_vN : " + ", ".join(g_["fichier"] for g_ in gpkgs if not g_["nommage_canonique"]))
        # ponytail: plus de contrôle roboflow.tags — Roboflow retiré de la chaîne (décision 2026-11-16), les tags restent lus pour mémoire
        raw_present = bool(raw1); raw_vecteurs = any(any(e in (".shp", ".gpkg") for e in v["ext"]) for v in raw1.values()); raw_mnt = any("MNT" in k1 for k1 in raw1)
        gpkg_entites = any(g_["nommage_canonique"] or g_["couches"] for g_ in gpkgs)
        etapes = {"raw_livre": raw_present, "raw_vecteurs": raw_vecteurs, "raw_mnt_ou_indices": raw_mnt, "gpkg_entites": gpkg_entites, "gpkg_revu": any(c.get("revue_humaine") for g_ in gpkgs for c in g_["couches"]),
                  "dataset_decoupe": bool(ds_by_zone.get(key)), "corpus": bool(corpus_by_zone.get(key)), "modele_appris": bool(mod_app.get(key)), "modele_installe_appris": bool({m for m in mod_app.get(key, set()) if pl["modeles"].get(m)})}
        a_faire = []
        if not raw_present and z["region"] != "irlande": a_faire.append("raw/ vide : livraison archéologue jamais déposée")
        if z["region"] == "irlande" and not raw_present: a_faire.append("pas de raw/ (LiDAR GSI + SMR re-téléchargeables) : pointeur attendu dans le manifest")
        if raw_vecteurs and not gpkg_entites: a_faire.append("livraison vecteur sans GPKG d'entités : /audit-dataset puis build_zone_gpkg")
        if raw_present and not raw_vecteurs and z["region"] != "irlande": a_faire.append("raw/ sans vecteurs livrés (MNT/indices seuls) : la livraison vecteur de l'archéologue n'a jamais été déposée")
        if gpkg_entites and not ds_by_zone.get(key): a_faire.append("GPKG d'entités sans dataset découpé : /prepare-zone-training")
        if not raw_mnt and z["region"] != "irlande":
            # ponytail: zone française = numéro de département en tête d'id ; sinon inventaire étranger ou national
            a_faire.append("aucun MNT/indice dans raw/MNT : télécharger les dalles IGN + generer_ld" if z["zone_id"][:2].isdigit()
                           else "inventaire sans MNT : MNT par secteur (tools/telecharger_mnt_fenetre.py) au moment de /prepare-zone-training")
        zones.append({"zone": key, "zone_id": z["zone_id"], "region": z["region"], "pays": "irlande" if z["region"] == "irlande" else "france",
                      "manifest": {k: man.get(k) for k in ("zone_id_manifest", "region_manifest", "departement", "organisme", "licence", "date_reception", "created", "roboflow_tags", "notes_total", "notes_typees", "notes_a_traiter", "notes_octets", "autres_cles", "contact_present", "lien_drive_source", "cles")},
                      "octets": z["octets"], "n_fichiers": z["n_fichiers"], "derniere_modif": bis["mtime_max"].get(key), "sous_dossiers_octets": z["sous_dossiers"], "sous_dossiers_n": z["sous_dossiers_n"],
                      "raw": {"present": raw_present, "niveau1": raw1, "types_octets": z["raw_types"], "laz": z["laz"], "gpkg_livres": raw_gpkgs}, "gpkg_entites": gpkgs,
                      "roboflow_legacy": [{"dataset": k1.split("/")[-1], **v} for k1, v in bis["upload_manifests"].items() if k1.startswith(key + "/")],
                      "datasets_dans_zone": sorted(bis["training_datasets"].get(key, {}).keys()), "datasets_decoupes": sorted(ds_by_zone.get(key, [])), "corpus": sorted(corpus_by_zone.get(key, [])),
                      "modeles_appris": sorted(mod_app.get(key, [])), "modeles_mesures": sorted(mod_mes.get(key, [])), "dans_zones_corpus_plugin": key in set(pl["zones_corpus"]["zones"]),
                      "ecarts_convention": ecarts, "etapes": etapes, "a_faire": a_faire, "gpkg_courant": None, "emprise": emprise})
        # notes périmées (2026-11-18) : une note à traiter dont la condition est déjà remplie induit en erreur
        for n_ in man.get("notes_a_traiter") or []:
            nl = n_.lower()
            for vrai, motif, quoi in ((raw_mnt, r"pas de mnt|sans mnt|aucun mnt|mnt (?:brut )?absent", "raw/MNT existe"),
                                      (gpkg_entites, r"pas de gpkg|sans gpkg|(?:construire|fabriquer|créer) le gpkg", "un GPKG d'entités existe"),
                                      (bool(ds_by_zone.get(key)), r"à découper|reste à découper|/prepare-zone-training", "un dataset découpé existe")):
                if vrai and re.search(motif, nl):
                    incoh("NOTE_PERIMEE", "moyenne", key, f"note à traiter dont la condition est remplie ({quoi}) : la réécrire en « DÉCISION <date>: »", n_[:300])
        for e in ecarts: incoh("ZONE_CONVENTION", "faible" if "GPKG" in e or "manifest" in e else "moyenne", key, e, f"{ZONES}/{key}")
        if man.get("zone_id_manifest") != z["zone_id"] or man.get("region_manifest") != z["region"]: incoh("MANIFEST_ID", "élevée", key, "zone_id/region du manifest ≠ chemin du dossier", f"{ZONES}/{key}/manifest.yaml")
    # non utilisé
    classes_datasets = {c for d in datasets for c in d["classes"]}; classes_corpus = {c for c_ in corpus for c in (c_["classes"] or [])}
    entites_canon = [e for e in rs["entities"] if e.get("status") == "canonical"]
    couches_source_by_zone = collections.defaultdict(set)
    for d in datasets:
        for c in d["couches_source"]: couches_source_by_zone[d["zone"]].add(c)
    couches_non_consommees = []; gpkg_obsoletes = []; entites_vecteurs = collections.defaultdict(lambda: {"n": 0, "zones": []})
    for zz in zones:
        used = couches_source_by_zone.get(zz["zone"], set())
        canon = [g_ for g_ in zz["gpkg_entites"] if g_["nommage_canonique"] and "_entites_" in g_["fichier"]]
        if canon: courant = max(canon, key=lambda g_: int(VERSION_RE.search(g_["fichier"]).group(1)))
        elif [g_ for g_ in zz["gpkg_entites"] if "entites" in g_["fichier"] or "annotations" in g_["fichier"]]: courant = max([g_ for g_ in zz["gpkg_entites"] if "entites" in g_["fichier"] or "annotations" in g_["fichier"]], key=lambda g_: g_["mtime"])
        elif zz["gpkg_entites"]: courant = max(zz["gpkg_entites"], key=lambda g_: g_["mtime"])
        else: courant = None
        zz["gpkg_courant"] = courant["fichier"] if courant else None
        for g_ in zz["gpkg_entites"]:
            if courant and g_ is not courant and not (g_["nommage_canonique"] and "_entites_" not in g_["fichier"]):
                gpkg_obsoletes.append({"zone": zz["zone"], "gpkg": g_["fichier"], "octets": g_["octets"], "mtime": g_["mtime"], "motif": "version antérieure (à vérifier : les versions ne sont pas cumulatives)" if g_["nommage_canonique"] else "nommage non canonique (génération antérieure ou fichier de travail)"})
        if not courant: continue
        sources = canon if canon else [courant]; vus = {}
        for g_ in sorted(sources, key=lambda g_: -int(VERSION_RE.search(g_["fichier"]).group(1)) if VERSION_RE.search(g_["fichier"]) else 0):
            for c in g_["couches"]:
                if c.get("role") != "entites" or not c.get("n") or c["nom"] in vus: continue
                vus[c["nom"]] = g_["fichier"]
                if not (c["nom"] in used or (c["nom"] + "_sam") in used):
                    couches_non_consommees.append({"zone": zz["zone"], "gpkg": g_["fichier"], "couche": c["nom"], "n": c["n"], "geom": c["geom"], "revue_humaine": c.get("revue_humaine")})
                base = re.sub(r"_pts$", "", c["nom"]); entites_vecteurs[base]["n"] += c["n"]; entites_vecteurs[base]["zones"].append(zz["zone"])
        if len(canon) > 1:
            derniere = {c["nom"] for c in courant["couches"] if c.get("role") == "entites"}
            manquantes = sorted({c["nom"] for g_ in canon if g_ is not courant for c in g_["couches"] if c.get("role") == "entites"} - derniere)
            if manquantes:
                zz["gpkg_versions_non_cumulatives"] = manquantes
                incoh("GPKG_VERSIONS_NON_CUMULATIVES", "élevée", zz["zone"], f"la dernière version {courant['fichier']} ne porte pas les couches {manquantes} présentes dans une version antérieure", f"{ZONES}/{zz['zone']}/training/vecteurs/")
    entites_bilan = []
    for e in entites_canon:
        ev_ = entites_vecteurs.get(e["id"], {"n": 0, "zones": []})
        entites_bilan.append({"id": e["id"], "label_fr": e.get("label_fr"), "morphology": e.get("morphology"), "entrainee": e["id"] in classes_datasets or e["id"] in classes_corpus, "classe_dataset": e["id"] in classes_datasets, "classe_corpus": e["id"] in classes_corpus,
                              "annotations_vecteur_gpkg_courants": ev_["n"], "zones_vecteur": sorted(set(ev_["zones"])), "plugin_entity_id": e.get("plugin_entity_id"), "au_catalogue_plugin": e["id"] in set(pl["entities_catalog"] or [])})
    plugin_installed = set(pl["modeles"])
    non_utilise = {"zones_sans_dataset": [zz["zone"] for zz in zones if not zz["datasets_decoupes"]], "zones_raw_sans_gpkg_entites": [zz["zone"] for zz in zones if zz["etapes"]["raw_vecteurs"] and not zz["etapes"]["gpkg_entites"]],
                   "couches_gpkg_non_consommees": couches_non_consommees, "entites_canoniques_sans_annotation": [e["id"] for e in entites_canon if e["id"] not in classes_datasets and e["id"] not in classes_corpus],
                   "entites_bilan": entites_bilan, "gpkg_obsoletes_ou_non_canoniques": gpkg_obsoletes, "datasets_sans_corpus": [d["nom"] for d in datasets if not d["corpus"]], "corpus_sans_run": [c["nom"] for c in corpus if not c["runs_drive"]],
                   "runs_sans_eval": [r["chemin"] for r in runs if (r["poids"] or r["package"]) and not r["evals"]], "evals_sans_modele_installe": sorted({mn for mn in evals_models if mn not in plugin_installed}),
                   "roboflow_legacy_non_reutilises": sorted(bis["upload_manifests"])}
    # transverses (conditionnelles)
    if readme_txt and ("transformed/" in readme_txt or "pre-process" in readme_txt): incoh("README_V2_PERIME", "moyenne", "zones/README.md", "le README décrit `transformed/` ou l'ancien dépôt `archeologia-pre-process`", f"{ZONES}/README.md")
    if bis["index_html"] and bis["mtime_max"] and bis["index_html"]["mtime"] < max(bis["mtime_max"].values()): incoh("INDEX_V2_PERIME", "moyenne", "zones/index.html", f"index généré le {bis['index_html']['mtime'][:10]}, antérieur à la dernière modification d'une zone ({max(bis['mtime_max'].values())[:10]})", f"{ZONES}/index.html")
    for b in bis["bak"]: incoh("REGISTRE_BAK", "faible", b, "fichier de sauvegarde manuel à la racine de zones", f"{ZONES}/{b}")
    if "_a_trier" in v2["racine"]["dossiers_speciaux"] and v2["racine"]["dossiers_speciaux"]["_a_trier"]["n"] <= 1: incoh("A_TRIER_VIDE", "faible", "_a_trier/", "dossier vide", f"{ZONES}/_a_trier")
    if bis["desktop_ini"]: incoh("DESKTOP_INI", "info", "zones", f"{bis['desktop_ini']} fichiers desktop.ini (bruit Explorer)", ZONES)
    if reg:
        incoh("REGISTRE_ZONES_SEMANTIQUE", "info", "modeles.yaml", "le champ `zones` du registre est rempli par tableau_modeles --registre avec les zones MESURÉES ; `evaluation.seuil` = F1-max ; `statut`/`entites` manuels", f"{REPO}/tools/tableau_modeles.py")
        incoh("JOINTURE_MULTI_COPIES", "info", "zone↔dataset↔corpus↔modèle", "la jointure vit dans plusieurs artefacts (configs, manifests/split, manifests/corpus, modeles.yaml, model_card, zones_corpus.json) ; inventaire.json la recalcule depuis manifests/ + model_card", "cette sortie")
    kinds = {("zone" if e.startswith("data_regions_v2/") else ("racine" if e.startswith("model-training/_datasets/") else "famille")) for d in datasets for e in d["emplacements_drive"]}
    if len(kinds) > 1: incoh("DATASETS_TROIS_EMPLACEMENTS", "élevée", "datasets découpés", f"{len(kinds)} emplacements Drive coexistent : {sorted(kinds)}", {k: sum(1 for d in datasets for e in d["emplacements_drive"] if (('zone' if e.startswith('data_regions_v2/') else ('racine' if e.startswith('model-training/_datasets/') else 'famille')) == k)) for k in kinds})
    inv = {"zones": zones, "datasets": datasets, "corpus": corpus, "runs": runs, "modeles": modeles, "non_utilise": non_utilise, "evals_models": evals_models}
    return inv, inc


# ----------------------------------------------------------------------------------------------------------
# Local D:
# ----------------------------------------------------------------------------------------------------------
def index_jumeaux(listes: dict) -> dict:
    """{(basename, size): set(sources)} depuis {source: files}."""
    idx = collections.defaultdict(set)
    for src, files in listes.items():
        for rel, size, _ in files:
            if rel.endswith(JUNK): continue
            if src == "repo" and (rel.startswith((".git/", ".venv/", "datasets/", "corpus/", "audits/")) or "__pycache__" in rel): continue
            if src == "plugin" and (rel.startswith(".git/") or "__pycache__" in rel): continue
            idx[(os.path.basename(rel), size)].add(src)
    return idx


def bilan_jumeaux(files, idx, prefix="", ignorer=None):
    r = {"n": 0, "octets": 0, "avec_jumeau_n": 0, "avec_jumeau_octets": 0, "sans_jumeau_n": 0, "sans_jumeau_octets": 0, "ignores_n": 0, "ignores_octets": 0, "sources": collections.Counter(), "sans_jumeau_exemples": [], "sans_jumeau_par_dossier": collections.Counter()}
    for rel, size, _ in files:
        if rel.endswith(JUNK): continue
        sub = rel[len(prefix):] if prefix and rel.startswith(prefix) else rel
        r["n"] += 1; r["octets"] += size
        srcs = idx.get((os.path.basename(rel), size))
        if srcs:
            r["avec_jumeau_n"] += 1; r["avec_jumeau_octets"] += size
            for s in srcs: r["sources"][s] += 1
        elif ignorer and any(fnmatch.fnmatch(sub, g) or fnmatch.fnmatch(sub, g.rstrip("/") + "/*") or fnmatch.fnmatch(sub, g + "*") for g in ignorer):
            r["ignores_n"] += 1; r["ignores_octets"] += size
        else:
            r["sans_jumeau_n"] += 1; r["sans_jumeau_octets"] += size; r["sans_jumeau_par_dossier"][sub.split("/")[0] if "/" in sub else "(racine)"] += size
            if len(r["sans_jumeau_exemples"]) < 10: r["sans_jumeau_exemples"].append([sub, size])
    r["sources"] = dict(r["sources"]); r["sans_jumeau_par_dossier"] = dict(r["sans_jumeau_par_dossier"].most_common(12))
    return r


def ext_stats(files):
    c = collections.Counter(); n = collections.Counter()
    for rel, size, _ in files:
        e = os.path.splitext(rel)[1].lower(); c[e] += size; n[e] += 1
    return {e: (round(s / 2**30, 2), n[e]) for e, s in c.most_common(8)}


def analyser_local(scans_d: dict, inv: dict, scans_drive: dict, zones_root: str, calc_sha1: bool) -> tuple[dict, list]:
    inc = []

    def incoh(code, gravite, objet, constat, preuve):
        inc.append({"code": code, "gravite": gravite, "objet": objet, "constat": constat, "preuve": preuve})

    usage = shutil.disk_usage("D:/")
    local = {"monte_le": datetime.datetime.now().isoformat(timespec="seconds"), "espace": {"total_octets": usage.total, "libre_octets": usage.free, "utilise_octets": usage.used}, "racines": {}, "datasets_locaux": [], "corpus_locaux": [],
             "brouillons": [], "data_regions_local": [], "veille_irlande": {}, "autres": [], "pipeline_results": {}, "ecart_44": {"resolu": True, "note": "écart 44 résolu le 2026-10-28 (zones = v1 ∪ 6 120 dalles km) ; backup v1 purgé"}, "racine_fichiers": []}
    mtf = scans_drive["mt"]["files"]; zf = scans_drive["zones"]["files"]
    idx_drive = index_jumeaux({"v2": zf, "mt": mtf}); idx_all = index_jumeaux({"v2": zf, "mt": mtf, "repo": scans_drive["repo"]["files"], "plugin": scans_drive["plugin"]["files"]})
    # training-models
    tm = scans_d.get("training-models")
    if tm and not tm.get("absent"):
        def sous_arbre(files, prefix):
            n = len(prefix); return {rel[n:]: size for rel, size, _ in files if rel.startswith(prefix) and not rel.endswith(JUNK)}

        def drive_tree(emp):
            if emp.startswith("model-training/"): return sous_arbre(mtf, emp[len("model-training/"):] + "/")
            if emp.startswith("data_regions_v2/"): return sous_arbre(zf, emp[len("data_regions_v2/"):] + "/")
            return {}

        def comparer(local_t, drive_t):
            seul_loc = [k for k in local_t if k not in drive_t]; seul_drv = [k for k in drive_t if k not in local_t]; diff = [k for k in local_t if k in drive_t and local_t[k] != drive_t[k]]
            return {"n_local": len(local_t), "octets_local": sum(local_t.values()), "n_drive": len(drive_t), "seulement_local": len(seul_loc), "seulement_drive": len(seul_drv), "taille_differente": len(diff), "identique": not seul_loc and not seul_drv and not diff and bool(local_t)}

        def sha1_echantillon(local_dir, drive_dir):
            if not calc_sha1: return None
            sel = [m for m in ("split_manifest.yaml", "corpus_manifest.yaml") if os.path.exists(f"{local_dir}/{m}")]
            for split in ("train", "valid", "test"):
                d = f"{local_dir}/{split}"
                if not os.path.isdir(d): continue
                coco = [f for f in os.listdir(d) if f.endswith(".json")]
                if coco: sel.append(f"{split}/{coco[0]}")
                imgs = sorted(f for f in os.listdir(d) if f.lower().endswith((".png", ".jpg", ".jpeg")))
                if imgs: sel += [f"{split}/{imgs[i]}" for i in sorted({0, len(imgs) // 2, len(imgs) - 1})] if split == "train" else [f"{split}/{imgs[0]}"]
            r = {"fichiers": 0, "identiques": 0, "differents": []}
            for rel in sel:
                try:
                    a = hashlib.sha1(open(f"{local_dir}/{rel}", "rb").read()).hexdigest(); b = hashlib.sha1(open(f"{drive_dir}/{rel}", "rb").read()).hexdigest()
                    r["fichiers"] += 1
                    if a == b: r["identiques"] += 1
                    else: r["differents"].append(rel)
                except OSError:
                    pass
            r["verdict"] = "IDENTIQUE" if r["fichiers"] and not r["differents"] else ("DIVERGENT" if r["differents"] else "INDÉTERMINÉ")
            return r

        local_ds = collections.defaultdict(dict); local_co = collections.defaultdict(dict)
        for rel, size, _ in tm["files"]:
            p = rel.split("/")
            if rel.endswith(JUNK) or len(p) < 3: continue
            if p[0] == "datasets": local_ds[p[1]]["/".join(p[2:])] = size
            elif p[0] == "corpus": local_co[p[1]]["/".join(p[2:])] = size
        manif = {d["nom"]: d for d in inv["datasets"]}; cmanif = {c["nom"]: c for c in inv["corpus"]}
        drive_root = {"model-training/": scans_drive["mt"]["root"], "data_regions_v2/": zones_root}
        for nom, tree in sorted(local_ds.items()):
            d = manif.get(nom); emp = (d["emplacements_drive"] or [None])[0] if d else None
            e = {"nom": nom, "copie_drive": "absente", "dans_manifests": bool(d), "emplacement_drive": emp, "n_local": len(tree), "octets_local": sum(tree.values()), "n_drive": None, "seulement_local": None, "seulement_drive": None, "taille_differente": None, "sha1_echantillon": None}
            if emp:
                cmp = comparer(tree, drive_tree(emp)); e.update({k: cmp[k] for k in ("n_drive", "seulement_local", "seulement_drive", "taille_differente")}); e["copie_drive"] = "identique" if cmp["identique"] else "divergente"
                if cmp["identique"]:
                    pref = next(k for k in drive_root if emp.startswith(k)); e["sha1_echantillon"] = sha1_echantillon(f"{tm['root']}/datasets/{nom}", f"{drive_root[pref]}/{emp[len(pref):]}")
            local["datasets_locaux"].append(e)
            if e["copie_drive"] == "absente" and d: incoh("DATASET_LOCAL_SEUL", "élevée", nom, "dataset découpé présent sur D: sans aucune copie Drive", f"{tm['root']}/datasets/{nom}")
            elif e["copie_drive"] == "absente": incoh("DATASET_LOCAL_HORS_MANIFEST", "faible", nom, "dossier local de datasets\\ qui n'est pas un dataset découpé", f"{tm['root']}/datasets/{nom}")
            elif e["copie_drive"] == "divergente": incoh("DATASET_LOCAL_DIVERGENT", "élevée", nom, f"copie locale ≠ Drive : {e['seulement_local']} seulement local, {e['seulement_drive']} seulement Drive, {e['taille_differente']} tailles différentes", f"{tm['root']}/datasets/{nom}")
            if e["sha1_echantillon"] and e["sha1_echantillon"]["verdict"] == "DIVERGENT": incoh("DATASET_LOCAL_SHA1_DIVERGENT", "élevée", nom, f"sha1 différent sur {e['sha1_echantillon']['differents']}", f"{tm['root']}/datasets/{nom}")
        for d in inv["datasets"]:
            if d["nom"] not in local_ds:
                local["datasets_locaux"].append({"nom": d["nom"], "copie_drive": "drive_seulement", "dans_manifests": True, "emplacement_drive": (d["emplacements_drive"] or [None])[0], "n_local": 0, "octets_local": 0, "n_drive": None, "seulement_local": None, "seulement_drive": None, "taille_differente": None, "sha1_echantillon": None})
        for nom, tree in sorted(local_co.items()):
            c = cmanif.get(nom); ch = c["drive"][0]["chemin"] if c and c["drive"] else None
            e = {"nom": nom, "copie_drive": "absente", "chemin_drive": ch, "n_local": len(tree), "octets_local": sum(tree.values()), "n_drive": None, "sha1_echantillon": None}
            if ch:
                cmp = comparer(tree, drive_tree(ch)); e["n_drive"] = cmp["n_drive"]; e["copie_drive"] = "identique" if cmp["identique"] else "divergente"
                if cmp["identique"]: e["sha1_echantillon"] = sha1_echantillon(f"{tm['root']}/corpus/{nom}", f"{scans_drive['mt']['root']}/{ch[len('model-training/'):]}")
            local["corpus_locaux"].append(e)
            if e["copie_drive"] == "absente": incoh("CORPUS_LOCAL_SEUL", "élevée", nom, "corpus présent sur D: sans copie Drive", f"{tm['root']}/corpus/{nom}")
            if e["copie_drive"] == "divergente": incoh("CORPUS_LOCAL_DIVERGENT", "élevée", nom, "copie locale ≠ Drive (nom+taille)", f"{tm['root']}/corpus/{nom}")
        for c in inv["corpus"]:
            if c["nom"] not in local_co: local["corpus_locaux"].append({"nom": c["nom"], "copie_drive": "drive_seulement", "chemin_drive": c["drive"][0]["chemin"] if c["drive"] else None, "n_local": 0, "octets_local": 0, "n_drive": None, "sha1_echantillon": None})
        tous = local["datasets_locaux"] + local["corpus_locaux"]
        local["racines"]["training-models"] = {"octets": sum(e["octets_local"] or 0 for e in tous), "datasets": len([e for e in local["datasets_locaux"] if e["n_local"]]), "corpus": len([e for e in local["corpus_locaux"] if e["n_local"]]),
                                               "identiques_nom_taille": sum(1 for e in tous if e["copie_drive"] == "identique"), "sha1_identiques": sum(1 for e in tous if e["sha1_echantillon"] and e["sha1_echantillon"]["verdict"] == "IDENTIQUE"),
                                               "sha1_fichiers_compares": sum(e["sha1_echantillon"]["fichiers"] for e in tous if e["sha1_echantillon"])}
    # brouillons
    br = scans_d.get("brouillons")
    if br and not br.get("absent"):
        NATURE = {"conference": "conférence", "recette_": "recette plugin", "eval_": "chantier modèle (éval)", "fiabilite_": "chantier modèle (éval)", "fiches_": "chantier fiches plugin", "vignettes": "chantier fiches plugin", "migration": "migration données", "sauvegarde": "sauvegarde"}
        par = collections.defaultdict(list)
        for rel, size, mtime in br["files"]:
            p = rel.split("/"); par["(racine)" if len(p) == 1 else p[0]].append((rel, size, mtime))
        for ch, files in sorted(par.items()):
            prefix = ch + "/"; noms = {rel[len(prefix):] for rel, _, _ in files}
            ignorer = None
            if "cloture-ignore.txt" in noms:
                try: ignorer = [l.split("#")[0].strip() for l in open(f"{br['root']}/{ch}/cloture-ignore.txt", encoding="utf-8", errors="replace").read().splitlines() if l.split("#")[0].strip()]
                except OSError: ignorer = []
            b = bilan_jumeaux(files, idx_all, prefix, ignorer)
            mt_ = [m for r_, _, m in files if not r_.endswith(JUNK)]
            top = collections.Counter()
            for rel, size, _ in files: top[rel[len(prefix):].split("/")[0] if "/" in rel[len(prefix):] else "(racine)"] += size
            verdict = "CLÔTURABLE" if b["sans_jumeau_n"] == 0 else ("À DÉPOSER" if b["sans_jumeau_octets"] > 2**20 or b["sans_jumeau_n"] > 20 else "À DÉPOSER (résidu < 1 Mio)")
            e = {"chantier": ch, "octets": b["octets"], "n": b["n"], "mtime_min": min(mt_) if mt_ else None, "mtime_max": max(mt_) if mt_ else None, "nature": next((v for k, v in NATURE.items() if ch.startswith(k) or k in ch), "divers" if ch == "(racine)" else "chantier modèle"),
                 "chantier_md": "CHANTIER.md" in noms, "cloture_ignore": ignorer is not None, "avec_jumeau_n": b["avec_jumeau_n"], "avec_jumeau_octets": b["avec_jumeau_octets"], "sans_jumeau_n": b["sans_jumeau_n"], "sans_jumeau_octets": b["sans_jumeau_octets"],
                 "sources_jumeaux": b["sources"], "sans_jumeau_par_dossier": b["sans_jumeau_par_dossier"], "sans_jumeau_exemples": b["sans_jumeau_exemples"], "top": dict(top.most_common(10)), "verdict": verdict, "dans_cloture_2026_09_09": False}
            local["brouillons"].append(e)
            if ch == "(racine)": continue
            if b["sans_jumeau_n"]: incoh("BROUILLON_SANS_JUMEAU", "élevée" if b["sans_jumeau_octets"] > 2**30 else "moyenne", ch, f"{b['sans_jumeau_n']} fichiers / {b['sans_jumeau_octets']/2**30:.2f} Gio sans jumeau (nom+taille) sur Drive/dépôt/plugin et hors cloture-ignore ({e['nature']})", f"{br['root']}/{ch}")
            if not e["chantier_md"]: incoh("BROUILLON_SANS_CHANTIER_MD", "faible", ch, "pas de CHANTIER.md (règle 2026-09-09)", f"{br['root']}/{ch}")
        local["racines"]["brouillons"] = {"octets": sum(e["octets"] for e in local["brouillons"]), "n_chantiers": len([e for e in local["brouillons"] if e["chantier"] != "(racine)"]), "avec_chantier_md": sum(1 for e in local["brouillons"] if e["chantier_md"]),
                                          "avec_cloture_ignore": sum(1 for e in local["brouillons"] if e["cloture_ignore"]), "sans_jumeau_octets": sum(e["sans_jumeau_octets"] for e in local["brouillons"])}
    # data_regions local (copie historique ; v1 Drive purgé -> jumeau_v1 = 0)
    dr = scans_d.get("data_regions")
    if dr and not dr.get("absent"):
        idx_v2 = collections.defaultdict(set)
        for rel, size, _ in zf: idx_v2[(os.path.basename(rel), size)].add("/".join(rel.split("/")[:2]))
        big = {size for rel, size, _ in zf if size >= 2**30}
        par = collections.defaultdict(list)
        for rel, size, mtime in dr["files"]:
            if not rel.endswith(JUNK): par[rel.split("/")[0]].append((rel, size, mtime))
        for top, files in sorted(par.items()):
            j2 = n2 = seul = seul_n = 0; z2 = collections.Counter(); ex = []; taille = {"n": 0, "octets": 0, "fichiers": []}
            for rel, size, _ in files:
                b = idx_v2.get((os.path.basename(rel), size))
                if b: j2 += size; n2 += 1; z2.update(b)
                elif size >= 2**30 and size in big: taille["n"] += 1; taille["octets"] += size; taille["fichiers"].append([rel, size])
                else:
                    seul += size; seul_n += 1
                    if len(ex) < 6: ex.append([rel, size])
            sub = collections.Counter()
            for rel, size, _ in files: sub[rel.split("/")[1] if len(rel.split("/")) > 2 else "(fichier)"] += size
            mt_ = [m for _, _, m in files]; tot = sum(s for _, s, _ in files) or 1
            e = {"dossier": top, "octets": sum(s for _, s, _ in files), "n": len(files), "mtime_min": min(mt_) if mt_ else None, "mtime_max": max(mt_) if mt_ else None, "jumeau_v1_octets": 0, "jumeau_v1_n": 0, "jumeau_v1_livraisons": {},
                 "jumeau_v2_octets": j2, "jumeau_v2_n": n2, "jumeau_v2_zones": dict(z2.most_common(4)), "sans_jumeau_drive_octets": seul, "sans_jumeau_drive_n": seul_n, "exemples_sans_jumeau": ex, "sous_dossiers_octets": dict(sub.most_common(10)),
                 "extensions": ext_stats(files), "jumeau_par_taille_seule": taille if taille["n"] else None, "nature": "copie locale de zones" if seul / tot < 0.02 else "contenu partiellement unique (backup v1 purgé : seule copie restante)"}
            local["data_regions_local"].append(e)
            if seul > 50 * 2**20: incoh("DATA_REGIONS_LOCAL_UNIQUE", "moyenne", top, f"{seul/2**30:.2f} Gio ({seul_n} f) sans jumeau dans zones (backup v1 purgé)", f"{dr['root']}/{top}")
        local["racines"]["data_regions"] = {"octets": sum(e["octets"] for e in local["data_regions_local"]), "n_dossiers": len(local["data_regions_local"]), "sans_jumeau_drive_octets": sum(e["sans_jumeau_drive_octets"] for e in local["data_regions_local"])}
    # veille_irlande
    vi = scans_d.get("veille_irlande")
    if vi and not vi.get("absent"):
        par = collections.defaultdict(list)
        for rel, size, mtime in vi["files"]:
            if not rel.endswith(JUNK): par[rel.split("/")[0] if "/" in rel else "(racine)"].append((rel, size, mtime))
        top = {}
        for k, files in sorted(par.items(), key=lambda kv: -sum(s for _, s, _ in kv[1])):
            b = bilan_jumeaux(files, idx_drive, k + "/"); sub = collections.Counter()
            for rel, size, _ in files: sub[rel.split("/")[1] if len(rel.split("/")) > 2 else "(fichier)"] += size
            top[k] = {"octets": b["octets"], "n": b["n"], "jumeau_drive_octets": b["avec_jumeau_octets"], "sans_jumeau_octets": b["sans_jumeau_octets"], "sous": dict(sub.most_common(8))}
        crit = []
        tailles_emprises = {size for rel, size, _ in zf if rel.endswith("_emprises_v1.gpkg")}  # déposées sous un nom canonique : jumeau par taille
        for rel, size, _ in vi["files"]:
            p = rel.split("/"); name = p[-1]
            if rel.endswith(JUNK): continue
            if (p[0] == "corpus_enclos_fr" and len(p) > 1 and p[1] in ("vecteurs", "ld") and rel.lower().endswith((".gpkg", ".vrt", ".tif"))) or (p[0] == "indices" and len(p) > 1 and p[1] == "ld") or (p[0] == "sam_ft" and rel.lower().endswith((".pt", ".yaml"))) or p[0] in ("modeles", "annotations", "prospection") or (len(p) == 1 and rel.lower().endswith((".gpkg", ".yaml", ".md"))):
                srcs = sorted(idx_drive.get((name, size), [])) or (["v2 (taille)"] if name.endswith("_emprises.gpkg") and size in tailles_emprises else [])
                crit.append([rel, size, srcs])
        dalles = collections.Counter(); cef = collections.Counter()
        for rel, size, _ in vi["files"]:
            if rel.startswith("dalles/"): dalles[rel.split("/")[1] if len(rel.split("/")) > 2 else "(fichier)"] += size
            if rel.startswith("corpus_enclos_fr/"): cef["/".join(rel.split("/")[1:3]) if len(rel.split("/")) > 3 else rel.split("/")[1]] += size
        sans = [[r, s] for r, s, srcs in crit if not srcs]
        local["veille_irlande"] = {"octets": sum(s for _, s, _ in vi["files"] if not _.endswith(JUNK)), "n": sum(1 for f in vi["files"] if not f[0].endswith(JUNK)), "top": top, "dalles_mosaiques": {k: round(v / 2**30, 2) for k, v in dalles.most_common()},
                                   "corpus_enclos_fr": {k: round(v / 2**30, 2) for k, v in cef.most_common(14)}, "fichiers_critiques_sans_jumeau_drive": sans, "fichiers_critiques_avec_jumeau": [[r, s, srcs] for r, s, srcs in crit if srcs]}
        ld_ie = [x for x in sans if x[0].startswith("indices/ld/ld_") and x[0].endswith(".tif") and "test" not in x[0]]; emp = [x for x in sans if x[0].startswith("corpus_enclos_fr/vecteurs/")]; samft = [x for x in sans if x[0].startswith("sam_ft/")]
        if ld_ie or emp: incoh("LOCAL_SEUL_SOURCES_ENCLOS", "élevée", f"{vi['root']}", f"sources des datasets enclos SANS copie Drive : {len(ld_ie)} LD irlandais, {len(emp)} GPKG d'emprises FR", "configs/enclos_*.yaml")
        if samft: incoh("LOCAL_SEUL_SAM_FT", "élevée", f"{vi['root']}/sam_ft", f"décodeur SAM affiné + paramètres : {len(samft)} fichiers sans copie Drive/dépôt/plugin", f"{vi['root']}/sam_ft")
        local["racines"]["veille_irlande"] = {"octets": local["veille_irlande"]["octets"], "n": local["veille_irlande"]["n"], "sans_jumeau_drive_octets": sum(v["sans_jumeau_octets"] for v in top.values())}
    # autres racines + pipeline_results
    for nom in D_RACINES:
        sc = scans_d.get(nom)
        if not sc or sc.get("absent") or nom in ("training-models", "brouillons", "data_regions", "veille_irlande"): continue
        files = sans_junk(sc["files"]); b = bilan_jumeaux(files, idx_all)
        top = collections.Counter()
        for rel, size, _ in files: top[rel.split("/")[0] if "/" in rel else "(racine) " + rel] += size
        mt_ = [m for _, _, m in files]
        e = {"racine": nom, "octets": b["octets"], "n": b["n"], "mtime_min": min(mt_) if mt_ else None, "mtime_max": max(mt_) if mt_ else None, "jumeau_octets": b["avec_jumeau_octets"], "jumeau_n": b["avec_jumeau_n"], "sources": b["sources"],
             "sans_jumeau_octets": b["sans_jumeau_octets"], "sans_jumeau_n": b["sans_jumeau_n"], "top": dict(top.most_common(12)), "extensions": ext_stats(files), "exemples_sans_jumeau": b["sans_jumeau_exemples"][:6]}
        if nom == "pipeline_results":
            sub = collections.Counter(); subn = collections.Counter(); jum = collections.Counter(); laz = collections.Counter()
            for rel, size, _ in files:
                k = rel.split("/")[0] if "/" in rel else "(fichier)"; sub[k] += size; subn[k] += 1
                if idx_drive.get((os.path.basename(rel), size)): jum[k] += size
                if rel.lower().endswith(".laz"): laz[k] += size
            e["par_dossier"] = {k: {"Gio": round(s / 2**30, 2), "n": subn[k], "jumeau_Gio": round(jum[k] / 2**30, 2), "laz_Gio": round(laz[k] / 2**30, 2)} for k, s in sub.most_common()}
            local["pipeline_results"] = e
            local["racines"][nom] = {"octets": e["octets"], "n": e["n"], "sans_jumeau_octets": e["sans_jumeau_octets"], "laz_Gio": round(sum(laz.values()) / 2**30, 1)}
            incoh("PIPELINE_RESULTS_VOLUME", "moyenne", f"{sc['root']}", f"{e['octets']/2**30:.0f} Gio dont {sum(laz.values())/2**30:.0f} Gio de .laz re-téléchargeables, {e['jumeau_octets']/2**30:.0f} Gio jumelés sur le Drive", sc["root"])
        else:
            local["autres"].append(e); local["racines"][nom] = {"octets": e["octets"], "n": e["n"], "sans_jumeau_octets": e["sans_jumeau_octets"]}
    try:
        local["racine_fichiers"] = [[f, os.path.getsize(f"D:/{f}")] for f in os.listdir("D:/") if os.path.isfile(f"D:/{f}")]
    except OSError:
        local["racine_fichiers"] = []
    return local, inc


# ----------------------------------------------------------------------------------------------------------
# Chemins codés en dur, vérification, masquage
# ----------------------------------------------------------------------------------------------------------
def chemins_codes(repo: str) -> dict:
    out = {"repo": [], "plugin_vivant": [], "ovh": [], "claude_plugins": []}
    cibles = {"repo": repo, "ovh": "C:/projets/Archeologia/archeologia-infra", "claude_plugins": "C:/projets/Archeologia/claude-plugins"}
    rx = re.compile(r"data_regions(?:_v2)?\b")
    for k, root in cibles.items():
        if not os.path.isdir(root): continue
        for dp, dn, fn in os.walk(root):
            dn[:] = [d for d in dn if d not in (".git", ".venv", "__pycache__", "node_modules", "datasets", "corpus", "audits", "docs")]
            for f in fn:
                p = os.path.join(dp, f)
                if os.path.splitext(f)[1].lower() not in (".py", ".md", ".yaml", ".yml", ".json", ".html", ".txt", ".ipynb", ".toml", ".cfg", ".ini") or os.path.getsize(p) > 2 * 2**20: continue
                try:
                    if rx.search(open(p, encoding="utf-8", errors="ignore").read()): out[k].append(os.path.relpath(p, root).replace(os.sep, "/"))
                except OSError:
                    pass
    return out


CLES_ATTENDUES = {
    "top": ["genere_le", "racines", "totaux", "v2_racine", "model_training", "plugin", "taxonomie", "zones", "datasets", "corpus", "runs", "modeles", "incoherences", "non_utilise", "v1", "chemins_codes_en_dur", "local_d", "genere_le_local"],
    "zones": ["zone", "zone_id", "region", "pays", "manifest", "octets", "n_fichiers", "derniere_modif", "sous_dossiers_octets", "sous_dossiers_n", "raw", "gpkg_entites", "roboflow_legacy", "datasets_dans_zone", "datasets_decoupes", "corpus", "modeles_appris", "modeles_mesures", "dans_zones_corpus_plugin", "ecarts_convention", "etapes", "a_faire", "gpkg_courant", "emprise"],
    "datasets": ["nom", "zone", "famille", "genere_le", "classes", "couches_source", "couches_ignorees", "tuiles", "images_par_split", "annotations_par_split_classe", "annotations_total", "gsd_m", "tuile_px", "gpkg_source", "raster_source", "split_depuis", "config", "config_equivalent_drive_commente", "corpus", "emplacements_drive", "manifest_repo", "representation"],
    "corpus": ["nom", "genere_le", "outil_commit", "classes", "fusions", "datasets", "zones", "totaux", "manifest_repo", "drive", "runs_drive", "famille_drive"],
    "runs": ["chemin", "famille", "sous_famille", "nom", "octets", "n_fichiers", "mtime_min", "mtime_max", "poids", "package", "metrics_csv", "evals", "hors_convention", "fichiers_racine"],
    "modeles": ["nom", "eval_alias", "installe_plugin", "statut_plugin", "statut_registre", "display_name", "tache", "classes", "corpus", "zones_apprises", "zones_mesurees", "registre_zones", "registre_evaluation", "eval_reference", "seuil_deploye", "seuil_par_classe", "fiabilite_source", "fiabilite_critere", "evals_plugin", "evals_drive", "poids_plugin", "fiche_presente", "evaluation_results_legacy", "dans_registre", "registre_notes_present"],
    "incoherences": ["code", "gravite", "objet", "constat", "preuve"],
    "non_utilise": ["zones_sans_dataset", "zones_raw_sans_gpkg_entites", "couches_gpkg_non_consommees", "entites_canoniques_sans_annotation", "entites_bilan", "gpkg_obsoletes_ou_non_canoniques", "datasets_sans_corpus", "corpus_sans_run", "runs_sans_eval", "evals_sans_modele_installe", "roboflow_legacy_non_reutilises"],
    "local_d": ["monte_le", "espace", "racines", "datasets_locaux", "corpus_locaux", "brouillons", "data_regions_local", "veille_irlande", "autres", "pipeline_results", "ecart_44", "racine_fichiers"],
}


def verifier(inv: dict) -> tuple[bool, list[str]]:
    msgs = []
    for k in CLES_ATTENDUES["top"]:
        if k not in inv: msgs.append(f"clé de 1er niveau manquante : {k}")
    for coll in ("zones", "datasets", "corpus", "runs", "modeles", "incoherences"):
        for i, rec in enumerate(inv.get(coll) or []):
            manq = [k for k in CLES_ATTENDUES[coll] if k not in rec]
            if manq: msgs.append(f"{coll}[{i}] clés manquantes : {manq}"); break
    for k in CLES_ATTENDUES["non_utilise"]:
        if k not in (inv.get("non_utilise") or {}): msgs.append(f"non_utilise.{k} manquant")
    if inv.get("local_d"):
        for k in CLES_ATTENDUES["local_d"]:
            if k not in inv["local_d"]: msgs.append(f"local_d.{k} manquant")
    t = inv.get("totaux") or {}
    for coll in ("zones", "datasets", "corpus", "runs", "modeles"):
        if t.get(coll) != len(inv.get(coll) or []): msgs.append(f"totaux.{coll}={t.get(coll)} ≠ len({coll})={len(inv.get(coll) or [])}")
    if t.get("incoherences") != len(inv.get("incoherences") or []): msgs.append("totaux.incoherences ≠ len(incoherences)")
    if t.get("v2_fichiers") != sum(z["n_fichiers"] for z in inv["zones"]): msgs.append("totaux.v2_fichiers ≠ somme des zones")
    noms_ds = {d["nom"] for d in inv["datasets"]}
    for c in inv["corpus"]:
        for d in c["datasets"]:
            if d not in noms_ds: msgs.append(f"corpus {c['nom']} : dataset {d} sans manifest de split")
    noms_corpus = {c["nom"] for c in inv["corpus"]}
    for m in inv["modeles"]:
        if m["installe_plugin"]:
            if not m["corpus"]: msgs.append(f"modèle installé {m['nom']} sans corpus")
            for c in m["corpus"]:
                if c not in noms_corpus: msgs.append(f"modèle {m['nom']} : corpus {c} inconnu")
    zones_ids = {z["zone"] for z in inv["zones"]}
    for d in inv["datasets"]:
        if d["zone"] not in zones_ids: msgs.append(f"dataset {d['nom']} : zone {d['zone']} absente de zones/")

    def chercher_contact(o, chemin):
        if isinstance(o, dict):
            for k, v in o.items():
                if k == "contact" or (k == "lien_drive_source" and not isinstance(v, bool) and v not in (None, "")): msgs.append(f"donnée personnelle possible : {chemin}.{k}")
                chercher_contact(v, f"{chemin}.{k}")
        elif isinstance(o, list):
            for i, v in enumerate(o[:5000]): chercher_contact(v, f"{chemin}[{i}]")

    chercher_contact(inv, "$")
    txt = json.dumps(inv, ensure_ascii=False)
    for rx, _ in MASQUES:
        m = rx.search(txt)
        if m: msgs.append(f"motif de nom personnel non masqué : {m.group(0)[:40]}")
    return not msgs, msgs


# ----------------------------------------------------------------------------------------------------------
# main
# ----------------------------------------------------------------------------------------------------------
def controler_rasters(zones_root: str, files: list, procs: int = 16) -> list:
    """Ouvre chaque raster de <zone>/raw/ et lit un pixel au centre : un fichier qui ne s'ouvre pas = RASTER_ILLISIBLE
    (2026-11-18 : 4 dalles du 44 à en-tête nul dormaient sur le Drive depuis septembre). Lectures Drive : long."""
    import concurrent.futures
    import rasterio
    from rasterio.windows import Window
    cibles = [r for r, _, _ in files if r.count("/") >= 3 and r.split("/")[2] == "raw" and os.path.splitext(r)[1].lower() in {".tif", ".tiff", ".asc", ".img"}]

    def un(rel):
        try:
            with rasterio.open(f"{zones_root}/{rel}") as d:
                d.read(1, window=Window(d.width // 2, d.height // 2, 1, 1))
            return None
        except Exception as e:  # noqa: BLE001
            return rel, f"{type(e).__name__}: {str(e)[:150]}"
    mauvais = []
    with concurrent.futures.ThreadPoolExecutor(procs) as pool:
        for i, r in enumerate(pool.map(un, cibles)):
            if r: mauvais.append(r)
            if (i + 1) % 500 == 0 or i + 1 == len(cibles): log(f"  rasters raw/ contrôlés {i + 1}/{len(cibles)} ({100 * (i + 1) // max(1, len(cibles))} %), illisibles {len(mauvais)}")
    return [{"code": "RASTER_ILLISIBLE", "gravite": "élevée", "objet": rel.split("/")[0] + "/" + rel.split("/")[1], "constat": f"raster de raw/ illisible ({err}) : redemander le fichier à la source", "preuve": f"{zones_root}/{rel}"} for rel, err in mauvais]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Inventaire des données d'entraînement -> inventaire.json (seule source du site des zones). Lecture seule.", formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog="Exemples :\n  tools\\inventaire_donnees.py --verif\n  tools\\inventaire_donnees.py --sans-model-training --sans-d --out D:\\tmp\\inv.json\n  tools\\inventaire_donnees.py --complet --sha1")
    ap.add_argument("--zones", default=DEF_ZONES, help=f"racine des zones (défaut {DEF_ZONES})")
    ap.add_argument("--model-training", default=DEF_MT, help=f"racine model-training (défaut {DEF_MT})")
    ap.add_argument("--plugin", default=DEF_PLUGIN, help="data/models du plugin VIVANT (défaut : profil QGIS) ; data/zones_corpus.json et entities_catalog.json sont lus à côté")
    ap.add_argument("--repo", default=DEF_REPO, help="dépôt training-models (manifests/, configs/, taxonomy/) ; défaut : ce dépôt")
    ap.add_argument("--out", default=None, help="fichier de sortie (défaut <zones>/inventaire.json)")
    ap.add_argument("--cache", default=DEF_CACHE, help=f"dossier du cache des listes de fichiers (défaut {DEF_CACHE})")
    ap.add_argument("--complet", action="store_true", help="ignore le cache : reparcourt toutes les racines")
    ap.add_argument("--sans-d", action="store_true", help="ne parcourt pas D: (local_d = null)")
    ap.add_argument("--sans-model-training", action="store_true", help="réutilise le cache de model-training sans le reparcourir (27 min)")
    ap.add_argument("--sha1", action="store_true", help="sha1 d'un échantillon (manifest, COCO, 3 images) par dataset/corpus local identique à sa copie Drive (lectures Drive : ~15 min)")
    ap.add_argument("--rasters", action="store_true", help="ouvre chaque raster de raw/ (un pixel lu) : RASTER_ILLISIBLE si illisible ; après chaque dépôt et une fois par mois (lectures Drive : long)")
    ap.add_argument("--verif", action="store_true", help="auto-contrôle du JSON produit : CONFORME / NON CONFORME (exit 2)")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    t_total = time.time(); durees = {}
    zones_root = a.zones.replace("\\", "/").rstrip("/"); mt_root = a.model_training.replace("\\", "/").rstrip("/"); plugin_dir = a.plugin.replace("\\", "/").rstrip("/"); repo = a.repo.replace("\\", "/").rstrip("/")
    cache = a.cache
    if not os.path.isdir(os.path.dirname(cache.rstrip("/\\")) or cache) and not a.sans_d:
        pass
    try:
        Path(cache).mkdir(parents=True, exist_ok=True)
    except OSError:
        cache = os.path.join(os.environ.get("TEMP", "."), "_cache_inventaire"); Path(cache).mkdir(parents=True, exist_ok=True); log(f"cache par défaut indisponible, repli {cache}")
    out = a.out or f"{zones_root}/inventaire.json"
    log(f"zones : {zones_root}")
    sz = scan_racine(zones_root, cache, "zones", 2, a.complet, False); durees["zones"] = sz["duree_s"]
    log(f"  {len(sz['files'])} fichiers en {sz['duree_s']} s (blocs rejoués {sz['blocs_rejoues']}, rescannés {sz['blocs_rescannes']})")
    log(f"model-training : {mt_root}")
    smt = scan_racine(mt_root, cache, "model_training", 2, a.complet, a.sans_model_training); durees["model_training"] = smt["duree_s"]
    log(f"  {len(smt['files'])} fichiers en {smt['duree_s']} s (blocs rejoués {smt['blocs_rejoues']}, rescannés {smt['blocs_rescannes']})")
    t = time.time(); srepo = scan_racine(repo, cache, "repo", 1, a.complet, False); splug = scan_racine(str(Path(plugin_dir).parents[1]), cache, "plugin", 1, a.complet, False); durees["repo_plugin"] = round(time.time() - t, 1)
    t = time.time(); zinfo = analyser_zones(sz, zones_root); gp = lire_gpkgs(sz, zones_root); durees["zones_analyse_gpkg"] = round(time.time() - t, 1)
    rs = lire_repo(repo); pl = lire_plugin(plugin_dir); mt = analyser_mt(smt, mt_root)
    registre = lire_yaml(f"{zones_root}/modeles.yaml") if os.path.exists(f"{zones_root}/modeles.yaml") else {}
    readme = open(f"{zones_root}/README.md", encoding="utf-8", errors="replace").read() if os.path.exists(f"{zones_root}/README.md") else ""
    racines = {"v2": zones_root, "v1": None, "model_training": mt_root, "plugin": plugin_dir, "repo": repo, "D_monte": False, "D_libre_octets": None}
    inv_, inc = assembler(zinfo, gp, rs, pl, mt, racines, registre, readme)
    zones_files = sans_junk(sz["files"])
    inv = {"genere_le": datetime.datetime.now().isoformat(timespec="seconds"), "racines": racines,
           "totaux": {"v2_octets": sum(s for _, s, _ in sz["files"]), "v2_fichiers": sum(z["n_fichiers"] for z in inv_["zones"]), "v1_octets": 0, "v1_fichiers": 0, "model_training_octets": mt["total_octets"], "model_training_fichiers": mt["n_fichiers"],
                      "legacy_2025_octets": mt["legacy"]["octets"], "zones": len(inv_["zones"]), "datasets": len(inv_["datasets"]), "corpus": len(inv_["corpus"]), "runs": len(inv_["runs"]), "modeles": len(inv_["modeles"]), "modeles_installes": len(pl["modeles"]), "incoherences": 0, "local_d_octets": 0},
           "v2_racine": {"fichiers": zinfo["racine"]["fichiers"], "dossiers_speciaux": {k: v for k, v in zinfo["racine"]["dossiers_speciaux"].items() if k.startswith("_")}, "archives_roboflow": zinfo["archives_roboflow"], "index_html": zinfo["index_html"]},
           "model_training": {"racine_fichiers": mt["racine_fichiers"], "poids_base": mt["poids_base"], "familles": mt["familles"], "legacy": mt["legacy"], "autres": mt["autres"], "inference": {k: {"octets": e["octets"], "n": e["n"]} for k, e in mt["inference"].items()}},
           "plugin": {"modeles_installes": sorted(pl["modeles"]), "zones_corpus": pl["zones_corpus"]["zones"], "entities_catalog": pl["entities_catalog"]}, "taxonomie": {"entites": rs["entities"]},
           "zones": inv_["zones"], "datasets": inv_["datasets"], "corpus": inv_["corpus"], "runs": inv_["runs"], "modeles": inv_["modeles"], "incoherences": inc, "non_utilise": inv_["non_utilise"], "v1": [],
           "chemins_codes_en_dur": chemins_codes(repo), "local_d": None, "genere_le_local": None, "durees_s": durees, "cache": {"dossier": cache, "zones": {"rejoues": sz["blocs_rejoues"], "rescannes": sz["blocs_rescannes"]}, "model_training": {"rejoues": smt["blocs_rejoues"], "rescannes": smt["blocs_rescannes"], "sans_scan": a.sans_model_training}},
           "inbox": sorted({r.split("/")[1] for r, _, _ in zones_files if r.startswith("_inbox/") and "/" in r[7:]})}
    if not a.sans_d and os.path.isdir("D:/"):
        t = time.time(); scans_d = {}
        for nom in D_RACINES:
            if os.path.isdir(f"D:/{nom}"):
                scans_d[nom] = scan_racine(f"D:/{nom}", cache, "d_" + re.sub(r"[^a-z0-9]+", "_", nom.lower()), 1, a.complet, False)
                log(f"D:/{nom} : {len(scans_d[nom]['files'])} fichiers en {scans_d[nom]['duree_s']} s")
        local, inc_l = analyser_local(scans_d, inv, {"mt": smt, "zones": sz, "repo": srepo, "plugin": splug}, zones_root, a.sha1)
        inv["local_d"] = local; inv["genere_le_local"] = local["monte_le"]; inv["incoherences"] += inc_l
        inv["racines"]["D_monte"] = True; inv["racines"]["D_libre_octets"] = local["espace"]["libre_octets"]; inv["totaux"]["local_d_octets"] = sum(v["octets"] for v in local["racines"].values())
        durees["local_d"] = round(time.time() - t, 1)
    if a.rasters:
        t = time.time(); inv["incoherences"] += controler_rasters(zones_root, zones_files); durees["rasters"] = round(time.time() - t, 1)
    inv["totaux"]["incoherences"] = len(inv["incoherences"])
    durees["total"] = round(time.time() - t_total, 1)
    texte = masquer_texte(json.dumps(inv, ensure_ascii=False, indent=1, default=str))
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(texte, encoding="utf-8")
    log(f"-> {out} ({len(texte)/2**20:.1f} Mio) en {durees['total']} s ; zones {inv['totaux']['zones']}, datasets {inv['totaux']['datasets']}, corpus {inv['totaux']['corpus']}, runs {inv['totaux']['runs']}, modèles {inv['totaux']['modeles']}, incohérences {inv['totaux']['incoherences']}")
    if a.verif:
        ok, msgs = verifier(json.loads(texte))
        for m in msgs: log("  NON CONFORME : " + m)
        log("verdict --verif : " + ("CONFORME" if ok else "NON CONFORME"))
        return 0 if ok else 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
