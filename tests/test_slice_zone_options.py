"""Auto-test des options 2026-12-05 de slice_zone (zones revues par carrés) : split_impose, min_part_objet,
ecarter_tuile, prefixe_tuiles — et de leur contrôle par verif_dataset. Données jouets : 2x2 tuiles de 648 m."""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
import yaml
from affine import Affine
from shapely.geometry import Point, box

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "tools"))
from slice_zone import charger_config, run_slicing  # noqa: E402

tmp = Path(tempfile.mkdtemp(prefix="slice_zone_options_"))
try:
    X0, Y0 = 500000, 6800000
    raster = tmp / "ld.tif"
    with rasterio.open(raster, "w", driver="GTiff", width=1296, height=1296, count=1, dtype="uint8", crs="EPSG:2154",
                       transform=Affine(1, 0, X0, 0, -1, Y0)) as dst:
        dst.write(np.random.default_rng(0).integers(1, 255, (1296, 1296), dtype="uint8"), 1)
    gpkg = tmp / "entites.gpkg"
    ronds = [Point(X0 + 300, Y0 - 300).buffer(20),   # A : entier dans la tuile (0,0)
             Point(X0 + 640, Y0 - 100).buffer(20),   # B : à cheval, ~75 % dans (0,0), ~25 % dans (0,1)
             Point(X0 + 1000, Y0 - 1000).buffer(20)]  # C : dans (1,1), tuile exclue par le long
    gpd.GeoDataFrame(geometry=ronds, crs=2154).to_file(gpkg, layer="ronds", driver="GPKG")
    gpd.GeoDataFrame(geometry=[box(X0 + 800, Y0 - 900, X0 + 880, Y0 - 880)], crs=2154).to_file(gpkg, layer="longs", driver="GPKG")
    cfg_p = tmp / "cfg.yaml"
    cfg_p.write_text(yaml.safe_dump({
        "dataset": "jouet", "zone": "pays/zone_jouet", "raster": raster.as_posix(), "gpkg": gpkg.as_posix(),
        "couches": {"ronds": {"classe": "tumulus"}, "longs": {"ecarter_tuile": True}},
        "tuile_px": 648, "bloc_m": 2000, "split": {"train": 70, "valid": 20, "test": 10},
        "negatifs_pct": 1000, "split_impose": "test", "min_part_objet": 0.4, "prefixe_tuiles": "jouet_nw"}), encoding="utf-8")
    cfg = charger_config(cfg_p)
    assert cfg["couches"]["longs"]["ignorer"] and cfg["couches"]["longs"]["ecarter_tuile"]
    out = tmp / "ds"
    stats = run_slicing(cfg, out)
    man = yaml.safe_load((out / "split_manifest.yaml").read_text(encoding="utf-8"))
    tuiles = {(t["row"], t["col"]): t for t in man["tuiles"]}
    # (0,0) : A + B (75 % visible) ; (0,1) : bout de B < 40 % -> ni annotée ni négative ; (1,0) : négative ; (1,1) : exclue
    assert set(tuiles) == {(0, 0), (1, 0)}, sorted(tuiles)
    assert tuiles[(0, 0)]["n_annotations"] == 2 and tuiles[(1, 0)]["n_annotations"] == 0
    assert {t["split"] for t in man["tuiles"]} == {"test"}, "split_impose non appliqué"
    assert all(t["nom"].startswith("jouet_nw_r") for t in man["tuiles"]), "prefixe_tuiles non appliqué"
    assert stats["ecartees_exclusion"] == 1 and stats["par_split"] == {"train": 0, "valid": 0, "test": 2}
    r = subprocess.run([sys.executable, str(RACINE / "tools/verif_dataset.py"), str(out)], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    assert r.returncode == 0 and "CONFORME" in r.stdout, r.stdout + r.stderr

    # sans les options : comportement historique (4 tuiles vues, bout de B annoté, tuile du long seulement non négative)
    brut = yaml.safe_load(cfg_p.read_text(encoding="utf-8"))
    for k in ("split_impose", "min_part_objet", "prefixe_tuiles"):
        brut.pop(k)
    brut["couches"]["longs"] = {"ignorer": True}
    cfg_p.write_text(yaml.safe_dump(brut), encoding="utf-8")
    run_slicing(charger_config(cfg_p), out)
    man = yaml.safe_load((out / "split_manifest.yaml").read_text(encoding="utf-8"))
    n = {(t["row"], t["col"]): t["n_annotations"] for t in man["tuiles"]}
    assert n == {(0, 0): 2, (0, 1): 1, (1, 0): 0, (1, 1): 1}, n
    assert all(t["nom"].startswith("zone_jouet_r") for t in man["tuiles"])

    # garde : split_impose invalide refusé
    brut["split_impose"] = "essai"
    cfg_p.write_text(yaml.safe_dump(brut), encoding="utf-8")
    try:
        charger_config(cfg_p)
        raise AssertionError("split_impose invalide accepté")
    except SystemExit:
        pass
    print("ALL OK — options slice_zone (split_impose, min_part_objet, ecarter_tuile, prefixe_tuiles)")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
