"""Parité ld_par_dalles.py <-> plugin : LD recalculé sur les MNT d'un livrable du plugin et comparé au LD que le plugin
a produit sur ces mêmes MNT (D:/brouillons/signalement_ilvarra_2026-11-12/livrable/indices). Saute si absent."""
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import rasterio

L = Path("D:/brouillons/signalement_ilvarra_2026-11-12/livrable/indices")
if not L.exists():
    print("SAUTÉ : livrable de référence absent"); sys.exit(0)
DEPOT = Path(__file__).resolve().parents[1]
ok = True
with tempfile.TemporaryDirectory() as t:
    subprocess.run([sys.executable, str(DEPOT / "tools/ld_par_dalles.py"), str(L / "MNT/tif"), t, "--procs", "6"],
                   check=True, capture_output=True)
    for f in sorted(Path(t).glob("ld_*.tif")):
        ref = L / "LD_A15_Rmin10_Rmax20_H1p7_V1/tif" / f.name[3:].replace("MNT_A_0M50_LAMB93_IGN69", "LD_A15_Rmin10_Rmax20_H1p7_V1_A_LAMB93")
        a, b = rasterio.open(ref).read(1).astype(int), rasterio.open(f).read(1).astype(int)
        i = (slice(25, -25), slice(25, -25))  # bords : le plugin voit d'autres voisins selon sa zone de run
        egal, egal_int = (a == b).mean(), (a[i] == b[i]).mean()
        print(f"{f.name[11:20]} : identiques {egal:.4%} | intérieur {egal_int:.4%} | écart max intérieur {np.abs(a[i] - b[i]).max()}")
        ok &= egal_int == 1.0
print("PARITÉ LD :", "CONFORME (intérieur identique)" if ok else "ÉCART")
sys.exit(0 if ok else 1)
