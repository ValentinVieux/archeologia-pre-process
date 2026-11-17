"""Parité couverture_lidar.py <-> plugin : sur des dalles dont on a le nuage IGN ET la couverture produite par le plugin
(banc D:/brouillons/banc_mnt_2026-11, sorties p18ref__*_couverture_A_LAMB93.tif), comparer cellule par cellule.
Lancement : .venv\\Scripts\\python.exe tests\\test_couverture_lidar_vs_plugin.py   (saute si le banc est absent)."""
import sys
import tempfile
from pathlib import Path

import numpy as np
import rasterio

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import couverture_lidar as cl  # noqa: E402

BANC = Path("D:/brouillons/banc_mnt_2026-11")
DALLES = ["0827_6648", "0829_6647"]

if not BANC.exists():
    print("SAUTÉ : banc absent"); sys.exit(0)
cm, _ = cl.modules_plugin(cl.PLUGIN)
ok = True
with tempfile.TemporaryDirectory() as t:
    for d in DALLES:
        x, y = (int(v) for v in d.split("_"))
        laz = BANC / "sources" / f"LHD_FXX_{d}_PTS_LAMB93_IGN69.copc.laz"
        ref_f = BANC / "couverture" / f"p18ref__LHD_FXX_{d}_couverture_A_LAMB93.tif"
        out = Path(t) / f"couverture_{d}.tif"
        assert cl.couverture_dalle(((x, y), laz, out, cm)) is None
        with rasterio.open(ref_f) as r, rasterio.open(out) as o:
            assert (r.bounds, r.shape) == (o.bounds, o.shape), f"grille différente : plugin {r.bounds} {r.shape} / outil {o.bounds} {o.shape}"
            a, b = r.read(1).astype(int), o.read(1).astype(int)
        interieur = (slice(2, -2), slice(2, -2))
        egal_int = (a[interieur] == b[interieur]).mean()
        egal_tout = (a == b).mean()
        bord = np.ones_like(a, bool); bord[interieur] = False
        print(f"{d} : identiques intérieur {egal_int:.4%} | partout {egal_tout:.4%} | écart max intérieur "
              f"{np.abs(a[interieur] - b[interieur]).max()} pts | bord (2 cellules) identiques {(a[bord] == b[bord]).mean():.2%}"
              f" | < 30 % plugin {(a < 30).mean():.3%} / outil {(b < 30).mean():.3%}")
        ok &= egal_int == 1.0
# avec les 8 nuages voisins (téléchargés dans un dossier de test) : identité COMPLÈTE, bordure et zones < 30 % comprises
V = Path("D:/brouillons/revue_index_2026-11-17/parite_couverture/laz")
_, cp = cl.modules_plugin(cl.PLUGIN)
for d in DALLES:
    x, y = (int(v) for v in d.split("_"))
    if not all((V / f"LHD_FXX_{x + dx:04d}_{y + dy:04d}_PTS_LAMB93_IGN69.copc.laz").exists() for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
        print(f"{d} avec voisins : SAUTÉ (voisins absents)"); continue
    with tempfile.TemporaryDirectory() as t:
        out = Path(t) / "c.tif"
        assert cl.couverture_dalle(((x, y), V / f"LHD_FXX_{d}_PTS_LAMB93_IGN69.copc.laz", out, cm)) is None
        ref = BANC / "couverture" / f"p18ref__LHD_FXX_{d}_couverture_A_LAMB93.tif"
        a, b = rasterio.open(ref).read(1), rasterio.open(out).read(1)
        from shapely.ops import unary_union
        pa, pb = cp.extract_low_coverage_polygons(ref, 30), cp.extract_low_coverage_polygons(out, 30)
        diff = unary_union(pa).symmetric_difference(unary_union(pb)).area if pa or pb else 0.0
        print(f"{d} avec voisins : identiques {(a == b).mean():.4%} | zones < 30 % {len(pa)} / {len(pb)}, différence {diff:.3f} m²")
        ok &= bool((a == b).all()) and diff < 1e-6
print("PARITÉ :", "CONFORME" if ok else "ÉCART — à expliquer")
sys.exit(0 if ok else 1)
