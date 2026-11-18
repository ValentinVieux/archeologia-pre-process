"""Parité MSTP <-> plugin : generer_ld.mstp_plugin (utilisé par ld_par_dalles --indice mstp) recalcule le MSTP sur les
MNT fusionnés d'un run du plugin (technique/intermediaires/*_merged_MNT.tif) et le compare au MSTP que le plugin a
produit sur ces mêmes MNT. Ce run (v1, Processing/rvt-qgis) a tronqué la luminosité 1,2 à 1 : comparé à lightness=1.
Exigé : 100 % identique (mesuré 2026-11-18). Saute si le banc est absent."""
import sys
from pathlib import Path

import numpy as np
import rasterio

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from generer_ld import mstp_plugin  # noqa: E402

I = Path("D:/brouillons/optim_pipeline/reference/v1/mnt_existant/passe1/sortie/technique/intermediaires")
SUFFIXE = "_merged_MSTP_L3-21_M23-203_B100-400_Li1p2.tif"
refs = sorted(I.glob("*" + SUFFIXE))[:2] if I.exists() else []
if not refs:
    print("SAUTÉ : intermédiaires de référence absents"); sys.exit(0)
ok = True
for f in refs:
    with rasterio.open(f.with_name(f.name.replace(SUFFIXE, "_merged_MNT.tif"))) as r:
        o, _ = mstp_plugin(r.read(1), r.nodata, abs(r.res[0]), lightness=1.0)
    d = np.abs(o.astype(int) - rasterio.open(f).read().astype(int))
    print(f"{f.name[:24]} : identiques {(d == 0).mean():.4%} | écart max {d.max()}")
    ok &= d.max() == 0
print("PARITÉ MSTP :", "CONFORME" if ok else "ÉCART — à expliquer")
sys.exit(0 if ok else 1)
