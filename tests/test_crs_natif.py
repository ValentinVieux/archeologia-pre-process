"""Auto-test de la règle CRS du 2026-11-16 (L93 en France, CRS PROJETÉ natif à l'étranger, jamais de degrés) :
.venv\\Scripts\\python.exe tests\\test_crs_natif.py

Pour chaque outil généralisé, un cas en ITM (EPSG:2157) qui doit passer en restant en 2157, et un cas en
EPSG:4326 qui doit être refusé : slice_zone (raster), inferer_corpus (grille du manifest, une couche par
CRS), fermer_lignes_emprises, mosaique_mnt (--crs), verif_polygones_irlande. deposer_revue_zone et son
contrôleur : cf. tests/test_deposer_revue_zone.py. Fichiers synthétiques dans un dossier temporaire.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import geopandas as gpd
import numpy as np
import pyogrio
import rasterio
import yaml
from rasterio.transform import from_origin
from shapely.geometry import LineString, Point, box

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from slice_zone import charger_config, exiger_crs_metrique, run_slicing  # noqa: E402
import inferer_corpus  # noqa: E402

ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}


def run(script, *args):
    r = subprocess.run([sys.executable, str(ROOT / "tools" / script), *map(str, args)], capture_output=True,
                       text=True, encoding="utf-8", errors="replace", env=ENV)
    return r.returncode, r.stdout + r.stderr


def refuse(f, *a):
    try:
        f(*a)
    except SystemExit as e:
        return str(e)
    raise AssertionError(f"{f.__name__}{a} aurait dû refuser")


def raster(chemin, epsg, x0, y0, n=800, res=1.0, dtype="uint8", valeur=None):
    v = (np.indices((n, n)).sum(axis=0) // 40 % 2 * 200 + 30) if valeur is None else np.full((n, n), valeur)
    with rasterio.open(chemin, "w", driver="GTiff", width=n, height=n, count=1, dtype=dtype, crs=f"EPSG:{epsg}",
                       transform=from_origin(x0, y0, res, res), nodata=None if dtype == "uint8" else -9999) as d:
        d.write(v.astype(dtype), 1)


def main():
    tmp = Path(tempfile.mkdtemp(prefix="test_crs_natif_"))
    try:
        # --- garde commun
        assert exiger_crs_metrique(2157, "x").to_epsg() == 2157 and exiger_crs_metrique("EPSG:2154", "x").to_epsg() == 2154
        assert "PROJETÉ" in refuse(exiger_crs_metrique, 4326, "x") and "PROJETÉ" in refuse(exiger_crs_metrique, None, "x")

        # --- slice_zone : raster ITM -> manifest en 2157, annotations présentes ; raster 4326 refusé
        x0, y0 = 560000.0, 830000.0
        raster(tmp / "ld.tif", 2157, x0, y0)
        pts = [Point(x0 + 100 + 400 * i, y0 - 100 - 400 * j) for i in range(2) for j in range(2)]
        gpd.GeoDataFrame(geometry=pts, crs="EPSG:2157").to_file(tmp / "e.gpkg", layer="enclos", driver="GPKG")
        cfg = {"dataset": "jouet_ie", "zone": "irlande/ie_jouet", "raster": str(tmp / "ld.tif"), "gpkg": str(tmp / "e.gpkg"),
               "couches": {"enclos": {"classe": "enclos", "buffer_m": 15.0}}, "tuile_px": 400, "bloc_m": 400,
               "split": {"train": 50, "valid": 25, "test": 25}, "negatifs_pct": 0}
        (tmp / "c.yaml").write_text(yaml.safe_dump(cfg), encoding="utf-8")
        run_slicing(charger_config(tmp / "c.yaml"), tmp / "ds", seed=1)
        man = yaml.safe_load((tmp / "ds" / "split_manifest.yaml").read_text(encoding="utf-8"))
        assert man["grille"]["crs"] == "EPSG:2157" and sum(sum(c.values()) for c in man["comptes"].values()) == 4, man["comptes"]
        raster(tmp / "ld4326.tif", 4326, -8.5, 54.3, res=1e-5)
        (tmp / "c2.yaml").write_text(yaml.safe_dump({**cfg, "raster": str(tmp / "ld4326.tif")}), encoding="utf-8")
        assert "PROJETÉ" in refuse(run_slicing, charger_config(tmp / "c2.yaml"), tmp / "ds2")

        # --- inferer_corpus : CRS lu dans la grille du manifest, une couche par CRS, 4326 refusé
        mans = tmp / "manifests"
        mans.mkdir()
        for nom, crs in (("ds_itm", "EPSG:2157"), ("ds_l93", "EPSG:2154"), ("ds_deg", "EPSG:4326")):
            (mans / f"{nom}.yaml").write_text(yaml.safe_dump({"grille": {"origine": [x0, y0], "gsd_m_px": [1.0, 1.0],
                                                                         "tuile_px": 648, "crs": crs}}), encoding="utf-8")
        g = inferer_corpus.grille_dataset(str(mans), "ds_itm")
        assert g[5] == "EPSG:2157"
        assert inferer_corpus.px_vers_terrain([(0, 0), (10, 5)], g, 1, 2) == [(x0 + 1296, y0 - 648), (x0 + 1306, y0 - 653)]
        assert "PROJETÉ" in refuse(inferer_corpus.grille_dataset, str(mans), "ds_deg")
        carre = [(x0, y0), (x0 + 10, y0), (x0 + 10, y0 - 10), (x0, y0)]
        lignes = [{"uid": "a", "crs": "EPSG:2157", "coords": carre}]
        assert inferer_corpus.ecrire_gpkg(lignes, str(tmp / "d1.gpkg")) == ["detections"]
        assert pyogrio.read_info(tmp / "d1.gpkg", layer="detections")["crs"] == "EPSG:2157"
        lignes.append({"uid": "b", "crs": inferer_corpus.grille_dataset(str(mans), "ds_l93")[5], "coords": carre})
        assert inferer_corpus.ecrire_gpkg(lignes, str(tmp / "d2.gpkg")) == ["detections_2154", "detections_2157"]
        assert pyogrio.read_info(tmp / "d2.gpkg", layer="detections_2157")["crs"] == "EPSG:2157"

        # --- fermer_lignes_emprises : anneau de 40 m en ITM -> emprise en ITM ; 4326 refusé
        anneau = LineString([(x0, y0), (x0 + 40, y0), (x0 + 40, y0 + 40), (x0, y0 + 40), (x0, y0)])
        gpd.GeoDataFrame(geometry=[anneau], crs="EPSG:2157").to_file(tmp / "l.gpkg", layer="enclos", driver="GPKG")
        code, log = run("fermer_lignes_emprises.py", tmp / "l.gpkg", tmp / "f.gpkg", "--couches", "enclos")
        assert code == 0 and pyogrio.read_info(tmp / "f.gpkg", layer="emprises_fermees_auto")["crs"] == "EPSG:2157", log
        assert pyogrio.read_info(tmp / "f.gpkg", layer="emprises_fermees_auto")["features"] == 1, log
        gpd.GeoDataFrame(geometry=[anneau], crs="EPSG:2157").to_crs(4326).to_file(tmp / "l4.gpkg", layer="enclos", driver="GPKG")
        code, log = run("fermer_lignes_emprises.py", tmp / "l4.gpkg", tmp / "f4.gpkg", "--couches", "enclos")
        assert code != 0 and "PROJETÉ" in log, log

        # --- mosaique_mnt --crs 2157 : deux dalles ITM jointives -> mosaïque ITM ; --crs 4326 refusé
        (tmp / "dalles").mkdir()
        raster(tmp / "dalles" / "a.tif", 2157, x0, y0, n=100, dtype="float32", valeur=50.0)
        raster(tmp / "dalles" / "b.tif", 2157, x0 + 100, y0, n=100, dtype="float32", valeur=60.0)
        code, log = run("mosaique_mnt.py", tmp / "dalles", tmp / "mos" / "m.tif", "--crs", "2157", "--mono")
        assert code == 0 and "CONFORME" in log and "EPSG:2157" in log, log
        with rasterio.open(tmp / "mos" / "m.tif") as r:
            assert r.crs.to_epsg() == 2157 and r.width == 200, (r.crs, r.width)
        code, log = run("mosaique_mnt.py", tmp / "dalles", tmp / "mos4" / "m.tif", "--crs", "4326")
        assert code != 0 and "PROJETÉ" in log, log

        # --- verif_polygones_irlande : propositions ITM CONFORME ; mêmes en 4326 NON CONFORME
        champs = {"ENTITY_ID": ["SMR1"], "classe": ["ringfort"], "methode": ["sam"], "echelle": [1.0], "sc_cercle": [0.5],
                  "sc_sam": [0.9], "accord": [0.9], "a_verifier": [False], "verdict": [""], "note": [""]}
        for epsg, attendu in ((2157, 0), (4326, 1)):
            p, q = tmp / f"pts{epsg}.gpkg", tmp / f"props{epsg}.gpkg"
            gpd.GeoDataFrame({"ENTITY_ID": ["SMR1"]}, geometry=[Point(x0 + 20, y0 + 20)], crs="EPSG:2157").to_crs(epsg).to_file(p, layer="points_a_recaler", driver="GPKG")
            gpd.GeoDataFrame(champs, geometry=[box(x0, y0, x0 + 40, y0 + 40)], crs="EPSG:2157").to_crs(epsg).to_file(q, layer="propositions", driver="GPKG")
            code, log = run("verif_polygones_irlande.py", p, q)
            assert code == attendu and ("CONFORME" in log if attendu == 0 else "projeté en mètres" in log), log
        print("OK test_crs_natif")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
