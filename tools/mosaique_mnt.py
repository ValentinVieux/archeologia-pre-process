"""Mosaïque un dossier de dalles MNT téléchargées en UN GeoTIFF (passe unique), EPSG:2154 par défaut.

CRS (règle 2026-11-16) : L93 (défaut) pour la France et l'existant ; pour une NOUVELLE zone
étrangère, `--crs` = le CRS projeté natif des dalles (ex. 2157 ITM, 27700 BNG) — on ne
reprojette plus en L93 hors de France. CRS géographique (degrés) refusé.

Pourquoi : reprojeter les dalles une par une avec une emprise commune (batch QGIS,
veille Irlande 2026-08) donne N rasters portant chacun le canevas union de la zone
(99 % de NoData chacun) et des bandes sombres aux joints des indices RVT. La passe
unique gdalwarp -tap produit une seule mosaïque sur grille propre, sans joints.
Ne JAMAIS reprojeter dalle par dalle : toujours passer par ce script.

Usage : python tools\\mosaique_mnt.py <dossier_dalles> <sortie.tif> [--tr 1.0] [--crs 2154]

La sortie va dans un dossier ne contenant QUE la mosaïque (c'est lui qu'on pointe
en mode « MNT existant » du plugin). Le NoData doit être tagué dans les dalles
sources (gdalwarp le propage) ; sinon le taguer d'abord (gdal_edit -a_nodata).
"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path


def gdal_exe(nom: str) -> str:
    return shutil.which(nom) or rf"C:\OSGeo4W\bin\{nom}.exe"


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("dossier", type=Path, help="dossier des dalles téléchargées (.tif/.asc)")
    p.add_argument("sortie", type=Path, help="GeoTIFF mosaïque à produire")
    p.add_argument("--tr", type=float, default=1.0, help="résolution cible en m (défaut 1)")
    p.add_argument("--crs", type=int, default=2154,
                   help="code EPSG de la sortie, projeté métrique (défaut 2154 = France ; zone étrangère : "
                        "son CRS natif, ex. 2157)")
    p.add_argument("--mono", action="store_true",
                   help="warp mono-thread : gdalwarp -multi corrompt son tas (0xC0000374) "
                        "sur les gros lots (mesuré 3x sur 411 dalles, 2026-09-03) — plus "
                        "lent mais stable ; à utiliser au-delà de ~300 dalles")
    a = p.parse_args()
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from slice_zone import exiger_crs_metrique
    exiger_crs_metrique(a.crs, "--crs")

    dalles = sorted(a.dossier.glob("*.tif")) + sorted(a.dossier.glob("*.asc"))
    if not dalles:
        sys.exit(f"aucune dalle .tif/.asc dans {a.dossier}")
    # une dalle sans CRS ferait "reprojeter" gdalwarp sans transformation (mosaïque
    # étiquetée L93 avec des coordonnées natives fausses, Kerry 2026-08-06) et un
    # CRS sans code EPSG (LOCAL_CS Galway 2026-08-07) fait échouer gdalwarp : refus net.
    import rasterio
    def _crs_ko(d):
        crs = rasterio.open(d).crs
        return crs is None or crs.to_epsg() is None
    sans_crs = [d.name for d in dalles if _crs_ko(d)]
    if sans_crs:
        sys.exit(f"{len(sans_crs)} dalle(s) sans CRS résolvable EPSG ({sans_crs[:3]}...) — "
                 "estampiller d'abord (telecharger_dalles_gsi le fait pour l'ITM) ; refus de mosaïquer")
    a.sortie.parent.mkdir(parents=True, exist_ok=True)

    print(f"{len(dalles)} dalles -> {a.sortie}")
    # sources via --optfile : >300 chemins en argv dépassent la limite de ligne de
    # commande Windows (WinError 206, mesuré sur 411 dalles Haut-Doubs 2026-09-03)
    optfile = a.sortie.with_suffix(".sources.txt")
    optfile.write_text("\n".join(f'"{d}"' for d in dalles), encoding="utf-8")
    subprocess.run(
        [gdal_exe("gdalwarp"), "-overwrite", "-t_srs", f"EPSG:{a.crs}",
         "-tr", str(a.tr), str(a.tr), "-tap", "-r", "bilinear",
         *([] if a.mono else ["-multi", "-wo", "NUM_THREADS=ALL_CPUS"]),
         "-co", "COMPRESS=DEFLATE", "-co", "TILED=YES", "-co", "BIGTIFF=IF_SAFER",
         "--optfile", str(optfile), str(a.sortie)],
        check=True,
    )
    optfile.unlink()

    # auto-vérification : grille propre, CRS cible, NoData propagé
    info = json.loads(subprocess.run(
        [gdal_exe("gdalinfo"), "-json", str(a.sortie)],
        check=True, capture_output=True, text=True).stdout)
    gt = info["geoTransform"]
    assert abs(gt[1] - a.tr) < 1e-9 and abs(gt[5] + a.tr) < 1e-9, f"résolution {gt[1]}"
    with rasterio.open(a.sortie) as r:
        assert r.crs is not None and r.crs.to_epsg() == a.crs, f"CRS {r.crs} != EPSG:{a.crs}"
    nodata = info["bands"][0].get("noDataValue")
    assert nodata is not None, "NoData absent de la sortie (taguer les sources ?)"
    print(f"CONFORME — {info['size'][0]}x{info['size'][1]} px, {a.tr} m/px, "
          f"EPSG:{a.crs}, NoData {nodata}")


if __name__ == "__main__":
    main()
