"""Découpe d'une zone revue PAR CARRÉS (annotation exhaustive dans des carrés seulement, chantier tumulus 2026-12).

Une config de SÉRIE (configs/tumulus_carres_*.yaml) -> un dataset slice_zone par carré et par grille :
- raster du carré = l'indice 8 bits ROGNÉ exactement au carré (le halo autour n'est ni inventorié ni revu) ;
- deux grilles de tuiles par carré, calées sur le coin NW puis sur le coin SE : une grille seule laisse une bande non
  couverte (5 000 m ne sont pas un multiple de la tuile : 18 % des objets perdus à 1 m) ;
- `gsd_m` plus fin que l'indice source = agrandissement cv2 INTER_LINEAR, EXACTEMENT comme le plugin agrandit une
  fenêtre de détection prise sur un MNT plus grossier que le modèle (computer_vision_onnx._preprocess_image) ;
- chaque carré va EN ENTIER dans un split (`splits:` ; les autres = train) : slice_zone `split_impose` ;
- les options de slice_zone (min_part_objet, couches ecarter_tuile / ignorer) passent telles quelles.
Chaque dataset est produit par slice_zone.run_slicing puis contrôlé par verif_dataset (CONFORME exigé).
Sorties : <out>/<dataset>/ (défaut datasets/), rasters dans `rasters_out`, configs résolues dans <rasters_out>/_configs,
et <rasters_out>/<serie>_corpus_datasets.yaml = la liste `datasets:` à coller dans la recette de corpus (pour les carrés
de valid/test, la 2e grille est restreinte à sa dernière ligne et sa dernière colonne : la bande que la 1re ne couvre pas).
Reprise idempotente : un dataset dont le split_manifest existe est sauté (--refaire pour tout reprendre).

Usage : .venv\\Scripts\\python.exe tools\\slice_carres.py <serie.yaml> [--out <dossier_datasets>] [--refaire] [--carres c1 c2]
"""
import argparse
import subprocess
import sys
from pathlib import Path

import cv2
import geopandas as gpd
import rasterio
import yaml
from rasterio.windows import from_bounds

sys.path.insert(0, str(Path(__file__).resolve().parent))
from slice_zone import _refuser_drive, charger_config, run_slicing  # noqa: E402

RACINE = Path(__file__).resolve().parents[1]
CHAMPS = ("serie", "zone", "gpkg", "couche_carres", "ld", "rasters_out", "gsd_m", "grilles", "couches", "tuile_px",
          "splits", "negatifs_pct", "prefixe")


def raster_carre(ld, bornes, gsd, sortie):
    """Indice rogné à `bornes` (xmin, ymin, xmax, ymax), au GSD demandé. Rend le GSD source."""
    with rasterio.open(ld) as s:
        gsd_src = abs(s.transform.a)
        im = s.read(1, window=from_bounds(*bornes, transform=s.transform))
        prof = s.profile
    cote = round((bornes[2] - bornes[0]) / gsd_src)
    if im.shape != (cote, cote):
        sys.exit(f"{ld} ne couvre pas {bornes} ({im.shape} px lus, {cote} attendus)")
    if gsd < gsd_src:
        n = round((bornes[2] - bornes[0]) / gsd)
        im = cv2.resize(im, (n, n), interpolation=cv2.INTER_LINEAR)  # agrandissement = celui du plugin
    elif gsd > gsd_src:
        sys.exit("gsd_m plus grossier que l'indice : réduire d'abord par tools/reduire_indice.py (INTER_AREA du plugin)")
    prof.update(driver="GTiff", width=im.shape[1], height=im.shape[0], compress="deflate", tiled=True,
                transform=rasterio.transform.from_origin(bornes[0], bornes[3], gsd, gsd))
    tmp = sortie.with_suffix(".part")
    with rasterio.open(tmp, "w", **prof) as d:
        d.write(im, 1)
    tmp.replace(sortie)
    return gsd_src


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("serie")
    ap.add_argument("--out", default=str(RACINE / "datasets"))
    ap.add_argument("--refaire", action="store_true", help="reprendre aussi les datasets déjà produits")
    ap.add_argument("--carres", nargs="*", help="ne traiter que ces carrés (essai sur un échantillon)")
    a = ap.parse_args()
    S = yaml.safe_load(Path(a.serie).read_text(encoding="utf-8"))
    manquants = [c for c in CHAMPS if c not in S]
    if manquants:
        sys.exit(f"série invalide : champs manquants {manquants}")
    out, rasters = Path(a.out), Path(S["rasters_out"])
    for chemin, nom in ((out, "--out"), (rasters, "rasters_out"), (S["gpkg"], "gpkg"), (S["ld"], "ld")):
        _refuser_drive(chemin, nom)
    (rasters / "_configs").mkdir(parents=True, exist_ok=True)
    carres = gpd.read_file(S["gpkg"], layer=S["couche_carres"])
    split_de = {str(c): s for s, cs in S["splits"].items() for c in cs}
    inconnus = set(split_de) - set(carres.carre.astype(str))
    if inconnus:
        sys.exit(f"splits : carrés absents de {S['couche_carres']} : {sorted(inconnus)}")
    cote_m = S["tuile_px"] * S["gsd_m"]
    fragment, bilan = [], []
    liste = [(str(c), g.bounds) for c, g in zip(carres.carre, carres.geometry) if not a.carres or str(c) in a.carres]
    for k, (carre, (x0, y0, x1, y1)) in enumerate(liste, 1):
        n = int((x1 - x0) // cote_m)
        emprise = n * cote_m
        split = split_de.get(carre, "train")
        for grille in S["grilles"]:
            if grille not in ("nw", "se"):
                sys.exit(f"grille inconnue : {grille} (nw ou se)")
            bornes = (x0, y1 - emprise, x0 + emprise, y1) if grille == "nw" else (x1 - emprise, y0, x1, y0 + emprise)
            nom = f"{S['serie'].rsplit('_v', 1)[0]}_{carre}_{grille}_v{S['serie'].rsplit('_v', 1)[1]}"
            dossier = out / nom
            if not (dossier / "split_manifest.yaml").exists() or a.refaire:
                tif = rasters / f"{nom}.tif"
                raster_carre(S["ld"].format(carre=carre), bornes, S["gsd_m"], tif)
                cfg = {"dataset": nom, "zone": S["zone"], "raster": tif.as_posix(), "gpkg": S["gpkg"],
                       "couches": S["couches"], "tuile_px": S["tuile_px"], "bloc_m": 2000,
                       "split": {"train": 70, "valid": 20, "test": 10}, "split_impose": split,
                       "negatifs_pct": S["negatifs_pct"][split], "prefixe_tuiles": f"{S['prefixe']}_{carre}_{grille}"}
                for cle in ("min_part_objet", "min_couverture_valide", "min_visibilite_annotation"):
                    if cle in S:
                        cfg[cle] = S[cle]
                cfg_p = rasters / "_configs" / f"{nom}.yaml"
                cfg_p.write_text(yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False), encoding="utf-8")
                run_slicing(charger_config(cfg_p), dossier)
                r = subprocess.run([sys.executable, str(RACINE / "tools/verif_dataset.py"), str(dossier)],
                                   capture_output=True, text=True, encoding="utf-8", errors="replace")
                if r.returncode != 0 or "CONFORME" not in r.stdout:
                    sys.exit(f"{nom} : verif_dataset NON CONFORME — {(r.stdout + r.stderr).strip()[-400:]}")
            man = yaml.safe_load((dossier / "split_manifest.yaml").read_text(encoding="utf-8"))
            tuiles = man["tuiles"]
            if grille == "se" and split != "train" and "nw" in S["grilles"]:
                # éval : la 2e grille ne sert qu'à couvrir la bande que la 1re laisse (pas de double compte ailleurs)
                gardees = sorted(t["nom"] for t in tuiles if t["row"] == n - 1 or t["col"] == n - 1)
                fragment.append({"nom": nom, "splits": [split], "tuiles": gardees})
                tuiles = [t for t in tuiles if t["nom"] in set(gardees)]
            else:
                fragment.append({"nom": nom, "splits": [split]})
            bilan.append((carre, grille, split, len(tuiles), sum(1 for t in tuiles if t["n_annotations"]),
                          sum(t["n_annotations"] for t in tuiles)))
        print(f"[{k}/{len(liste)} carrés, {k / len(liste):.0%}] {carre} ({split}) : "
              + " ; ".join(f"{g} {nt} tuiles dont {na} annotées, {no} annotations" for c, g, s, nt, na, no in bilan[-len(S['grilles']):]),
              flush=True)
    if not a.carres:
        f = rasters / f"{S['serie']}_corpus_datasets.yaml"
        f.write_text(yaml.safe_dump({"datasets": fragment}, allow_unicode=True, sort_keys=False, width=100000), encoding="utf-8")
        print(f"liste pour la recette de corpus : {f}")
    for s in ("train", "valid", "test"):
        b = [x for x in bilan if x[2] == s]
        print(f"{s:5s} : {len({x[0] for x in b})} carrés, {sum(x[3] for x in b)} tuiles dont {sum(x[4] for x in b)} annotées, "
              f"{sum(x[5] for x in b)} annotations")
    print(f"Sorties : {out}")


if __name__ == "__main__":
    main()
