"""Parité LD <-> plugin : generer_ld.py (donc ld_par_dalles.py, qui appelle la même fonction — cf. son --demo) recalcule
le LD sur les MNT fusionnés qu'un run du plugin a laissés dans technique/intermediaires/, et le compare au LD que le
plugin a produit sur CES MÊMES MNT (*_merged_LD_*.tif). Référence = intermédiaires, PAS le livrable : un livrable
peut servir un LD mis en cache (constaté 2026-11-17 sur signalement_ilvarra, faux écart de 40 %).
Tolérance : ±1 sur ≤ 0,01 % des pixels (arrondi flottant float32, mesuré 21 px sur 4,8 M). Saute si le banc est absent."""
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import rasterio

I = Path("D:/brouillons/optim_pipeline/reference/v2/lidar_local/passe1/sortie/technique/intermediaires")
DEPOT = Path(__file__).resolve().parents[1]
mnts = sorted(I.glob("*_merged_MNT.tif"))[:3] if I.exists() else []
if not mnts:
    print("SAUTÉ : intermédiaires de référence absents"); sys.exit(0)
ok = True
with tempfile.TemporaryDirectory() as t:
    for m in mnts:
        ref = m.with_name(m.name.replace("_merged_MNT.tif", "_merged_LD_A15_Rmin10_Rmax20_H1p7_V1.tif"))
        out = Path(t) / "ld.tif"
        subprocess.run([sys.executable, str(DEPOT / "tools/generer_ld.py"), str(m), str(out)], check=True, capture_output=True)
        a, b = rasterio.open(ref).read(1).astype(int), rasterio.open(out).read(1).astype(int)
        d = np.abs(a - b)
        print(f"{m.name[:24]} : identiques {(d == 0).mean():.4%} | écart max {d.max()} | px à ±1 {(d == 1).sum()}")
        ok &= d.max() <= 1 and (d > 0).mean() <= 1e-4
print("PARITÉ LD :", "CONFORME" if ok else "ÉCART — à expliquer")
sys.exit(0 if ok else 1)
