"""Produit COUVERTURE du plugin (Le Jeune et al. 2017) sur des dalles LiDAR HD IGN, hors plugin : % de cellules de 1 m
documentées par au moins un point sol dans un disque de 5 cellules, et polygones « zones mal couvertes » (< 30 %).

On n'en duplique PAS le calcul : les modules du plugin `pipeline.coverage_math` (pourcentage) et
`pipeline.coverage_polygons` (vectorisation, fusion, surface minimale 25 m²) sont chargés depuis le plugin installé.
Réglages = ceux du plugin (config_manager) : densité à 1 m, classes 2, 6, 9, 66, 67, seuil 30 %.

Usage :
    .venv\\Scripts\\python.exe tools\\couverture_lidar.py <dossier_dalles_mnt_ou_ld> <sortie> [--plugin <src du plugin>]
        [--procs 4] [--seuil 30]
Les dalles visées = celles du dossier (noms LHD_FXX_<X>_<Y>_…, coin NW). Sorties : <sortie>/laz/ (nuages IGN,
re-téléchargeables), <sortie>/couverture_<dalle>.tif (uint8 %, NoData 255), couverture.vrt, zones_mal_couvertes.gpkg.
PDAL : celui d'OSGeo4W.
"""
import argparse
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import types
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import rasterio
from rasterio.transform import from_origin

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mosaique_mnt import gdal_exe  # noqa: E402

PLUGIN = Path.home() / "AppData/Roaming/QGIS/QGIS3/profiles/default/python/plugins/archeologia-pipeline/src"
CLASSES = (2, 6, 9, 66, 67)  # = filter_expression par défaut du plugin
WFS = ("https://data.geopf.fr/wfs/ows?service=WFS&version=2.0.0&request=GetFeature"
       "&typeName=IGNF_LIDAR-HD_METADONNEE:metadata&outputFormat=application/json&count=1000"
       "&propertyName=coordonnees_nw,url_npl&sortBy=coordonnees_nw")
PDAL = shutil.which("pdal") or r"C:\OSGeo4W\bin\pdal.exe"
MARGE_CELLULES = 2  # rayon du disque de 5 cellules


def modules_plugin(src: Path):
    """Charge pipeline.coverage_math et pipeline.coverage_polygons SANS exécuter pipeline/__init__ (imports QGIS)."""
    pkg = types.ModuleType("pipeline"); pkg.__path__ = [str(src / "pipeline")]; sys.modules["pipeline"] = pkg
    mods = {}
    for nom in ("coverage_math", "coverage_polygons"):
        spec = importlib.util.spec_from_file_location(f"pipeline.{nom}", src / "pipeline" / f"{nom}.py")
        m = importlib.util.module_from_spec(spec); sys.modules[f"pipeline.{nom}"] = m; spec.loader.exec_module(m)
        mods[nom] = m
    return mods["coverage_math"], mods["coverage_polygons"]


def urls_nuages(cellules):
    xs, ys = [c[0] for c in cellules], [c[1] for c in cellules]
    bbox = f"{min(xs) * 1000},{(min(ys) - 1) * 1000},{(max(xs) + 1) * 1000},{max(ys) * 1000}"
    feats, start = [], 0
    while True:
        u = f"{WFS}&bbox={urllib.parse.quote(bbox + ',EPSG:2154')}&startIndex={start}"
        with urllib.request.urlopen(u, timeout=120) as r:
            page = json.load(r)["features"]
        feats += page
        if len(page) < 1000:
            break
        start += 1000
    out = {}
    for f in feats:
        p = f["properties"]
        x, y = (int(v) for v in p["coordonnees_nw"].split("-"))
        if (x, y) in cellules and p.get("url_npl"):
            out[(x, y)] = p["url_npl"]
    return out


def telecharger(arg):
    url, cible = arg
    if cible.exists() and cible.stat().st_size > 0:
        return None
    tmp = cible.with_suffix(".part")
    for essai in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "QGIS-ArcheologiaPipeline/1.0"})  # = plugin ; sans, 403
            with urllib.request.urlopen(req, timeout=600) as r, open(tmp, "wb") as f:
                shutil.copyfileobj(r, f, 1 << 20)
            tmp.replace(cible); return None
        except Exception as e:  # noqa: BLE001
            tmp.unlink(missing_ok=True); err = f"{cible.name} : {e}"
    return err


def couverture_dalle(arg):
    (x, y), laz, sortie, cm = arg
    if sortie.exists():
        return None
    dens = sortie.with_suffix(".densite.tif")
    lim = " || ".join(f"Classification == {c}" for c in CLASSES)
    # nuages voisins présents dans le même dossier : leurs points sur 2 m de marge (rayon du disque), comme le plugin
    # qui calcule sur un LAZ fusionné avec recouvrement — sans eux, la bordure de 2 cellules diffère (93-98 %)
    v = {(dx, dy): laz.parent / laz.name.replace(f"_{x:04d}_{y:04d}_", f"_{x + dx:04d}_{y + dy:04d}_")
         for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (dx, dy) != (0, 0)}
    entrees = [str(laz)] + [str(f) for f in v.values() if f.exists()]
    # marge seulement du côté où un voisin existe ; sinon disque tronqué au bord, comme le plugin sans voisin
    M = MARGE_CELLULES
    mg, md = M * v[(-1, 0)].exists(), M * v[(1, 0)].exists()
    mb, mh = M * v[(0, -1)].exists(), M * v[(0, 1)].exists()
    pipe = entrees + [{"type": "filters.merge"} if len(entrees) > 1 else None,
            {"type": "filters.crop", "bounds": f"([{x * 1000 - mg},{x * 1000 + 1000 + md}],[{y * 1000 - 1000 - mb},{y * 1000 + mh}])"},
            {"type": "filters.expression", "expression": lim},
            {"type": "writers.gdal", "filename": str(dens), "output_type": "count", "resolution": 1.0,
             "origin_x": x * 1000 - mg, "origin_y": y * 1000 - 1000 - mb, "width": 1000 + mg + md, "height": 1000 + mb + mh,  # grille EXACTE de la dalle km + marge (« bounds » en donne une cellule de trop)
             "binmode": True,  # points DANS la cellule (pdal:density) ; sans, chaque point compte dans un rayon de 1,4 m
             "data_type": "uint16",
             "gdalopts": "COMPRESS=DEFLATE", "nodata": 0}]
    pipe = [e for e in pipe if e is not None]
    r = subprocess.run([PDAL, "pipeline", "--stdin"], input=json.dumps(pipe), capture_output=True, text=True)
    if r.returncode or not dens.exists():
        return f"{laz.name} : PDAL {r.stderr.strip()[-200:]}"
    with rasterio.open(dens) as d:
        a = d.read(1)
        prof = d.profile | {"dtype": "uint8", "nodata": cm.COVERAGE_NODATA, "crs": "EPSG:2154", "compress": "deflate",
                            "width": 1000, "height": 1000, "transform": from_origin(x * 1000, y * 1000, 1.0, 1.0)}
    pct = cm.compute_coverage_percent(a.astype("float32"), density_nodata=None)[mh:mh + 1000, mg:mg + 1000]  # ligne 0 = nord
    tmp = sortie.with_suffix(".part.tif")
    with rasterio.open(tmp, "w", **prof) as o:
        o.write(pct, 1)
    tmp.replace(sortie); dens.unlink()
    return None


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dalles", type=Path); ap.add_argument("sortie", type=Path)
    ap.add_argument("--plugin", type=Path, default=PLUGIN); ap.add_argument("--procs", type=int, default=4)
    ap.add_argument("--seuil", type=float, default=30.0)
    a = ap.parse_args()
    cm, cp = modules_plugin(a.plugin)
    cell = set()
    for f in a.dalles.glob("*.tif"):
        m = re.search(r"_(\d{3,4})_(\d{4})_", f.name)
        if m:
            cell.add((int(m.group(1)), int(m.group(2))))
    (a.sortie / "laz").mkdir(parents=True, exist_ok=True)
    urls = urls_nuages(cell)
    print(f"{len(cell)} dalles visées, {len(urls)} nuages publiés par l'IGN", flush=True)
    taches = [(u, a.sortie / "laz" / Path(urllib.parse.urlsplit(u).path).name) for u in urls.values()]
    with ThreadPoolExecutor(a.procs) as pool:
        err = [e for e in pool.map(telecharger, taches) if e]
    print(f"téléchargement : {len(taches) - len(err)} nuages, échecs {err[:3]}", flush=True)
    jobs = [((x, y), a.sortie / "laz" / Path(urllib.parse.urlsplit(u).path).name,
             a.sortie / f"couverture_{x:04d}_{y:04d}.tif", cm) for (x, y), u in urls.items()]
    with ThreadPoolExecutor(a.procs) as pool:  # PDAL tourne en processus séparé : des threads suffisent
        err = [e for e in pool.map(couverture_dalle, [j for j in jobs if j[1].exists()]) if e]
    faites = sorted(a.sortie.glob("couverture_*.tif"))
    (a.sortie / "_liste.txt").write_text("\n".join(map(str, faites)), encoding="utf-8")
    subprocess.run([gdal_exe("gdalbuildvrt"), "-overwrite", "-input_file_list", str(a.sortie / "_liste.txt"),
                    str(a.sortie / "couverture.vrt")], capture_output=True)
    polys = cp.extract_low_coverage_polygons(a.sortie / "couverture.vrt", a.seuil)
    (a.sortie / "zones_mal_couvertes.gpkg").unlink(missing_ok=True)
    cp.write_low_coverage_gpkg(polys, a.sortie / "zones_mal_couvertes.gpkg")
    tot = sum(g.area for g in polys) / 1e6
    print(f"couverture : {len(faites)} dalles (échecs {err[:3]}) ; zones < {a.seuil:g} % : {len(polys)} polygones, {tot:.2f} km²")


if __name__ == "__main__":
    main()
