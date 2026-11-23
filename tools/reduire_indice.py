"""Réduit des dalles d'indice 8 bits (LD, SLRM…) à la résolution d'ENTRAÎNEMENT d'un modèle, EXACTEMENT comme le plugin
réduit une fenêtre de détection prise sur un MNT plus fin : cv2.resize INTER_AREA (src/pipeline/cv/computer_vision_onnx.py
du plugin, « INTER_AREA quand on RÉDUIT »). Le plugin calcule l'indice à la résolution du MNT (LiDAR HD 0,5 m) puis
réduit : le dataset d'entraînement à 1 m doit donc être « indice à 0,5 m, puis INTER_AREA », pas un indice calculé
sur un MNT déjà rééchantillonné (constat 2026-11-23, chantier tumulus).

Usage :
    .venv\\Scripts\\python.exe tools\\reduire_indice.py <dossier|liste.txt de dalles> <sortie> [--gsd 1.0]
Sorties : <sortie>/<dalle> (même emprise, pixel --gsd), <sortie>/indice.vrt vérifié. NoData 255 : un pixel de sortie
dont un pixel source est NoData devient NoData (INTER_AREA mélangerait 255 à la moyenne). Facteur entier exigé.
Reprise idempotente. Auto-contrôle : --demo (dalle réduite = image entière réduite par cv2, au pixel).
"""
import argparse
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
import rasterio
from rasterio.transform import Affine

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mosaique_mnt import gdal_exe  # noqa: E402

NODATA = 255


def reduire(a: np.ndarray, f: int) -> np.ndarray:
    """(bandes, h, w) uint8 -> (bandes, h/f, w/f) par cv2 INTER_AREA ; NoData propagé au bloc."""
    h, w = a.shape[-2] // f, a.shape[-1] // f
    out = np.stack([cv2.resize(b, (w, h), interpolation=cv2.INTER_AREA) for b in a])
    nd = (a[:, :h * f, :w * f] == NODATA).reshape(a.shape[0], h, f, w, f).any(axis=(2, 4))
    out[nd] = NODATA
    return out


def une(src: Path, dst: Path, gsd: float) -> None:
    with rasterio.open(src) as r:
        res = abs(r.res[0])
        f = round(gsd / res)
        if f < 2 or abs(f * res - gsd) > 0.01 * gsd:
            sys.exit(f"{src.name} : facteur {gsd}/{res:g} non entier (>= 2 exigé)")
        a = r.read()
        p = r.profile | {"width": a.shape[2] // f, "height": a.shape[1] // f, "nodata": NODATA, "compress": "deflate",
                         "transform": r.transform * Affine.scale(f), "driver": "GTiff"}
        tags = r.tags()
    o = reduire(a, f)
    tmp = dst.with_suffix(".part.tif")
    with rasterio.open(tmp, "w", **p) as w:
        w.write(o)
        w.update_tags(**tags, REDUCTION=f"cv2 INTER_AREA x{f} (comme le plugin) depuis {res:g} m")
    tmp.replace(dst)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dalles", type=Path)
    ap.add_argument("sortie", type=Path)
    ap.add_argument("--gsd", type=float, default=1.0)
    a = ap.parse_args()
    a.sortie.mkdir(parents=True, exist_ok=True)
    for f in a.sortie.glob("*.part.tif"):
        f.unlink()
    dalles = sorted(Path(l) for l in a.dalles.read_text(encoding="utf-8").split()) if a.dalles.is_file() \
        else sorted(a.dalles.glob("*.tif"))
    for i, d in enumerate(dalles):
        if not (a.sortie / d.name).exists():
            une(d, a.sortie / d.name, a.gsd)
        if (i + 1) % 50 == 0 or i + 1 == len(dalles):
            print(f"  {i + 1}/{len(dalles)} ({100 * (i + 1) // len(dalles)} %)", flush=True)
    faites = sorted(a.sortie.glob("*.tif"))
    liste = a.sortie / "_liste.txt"
    liste.write_text(chr(10).join(map(str, faites)), encoding="utf-8")
    r = subprocess.run([gdal_exe("gdalbuildvrt"), "-overwrite", "-input_file_list", str(liste), str(a.sortie / "indice.vrt")],
                       capture_output=True, text=True)
    texte = (a.sortie / "indice.vrt").read_text(encoding="utf-8")
    bandes = max(1, texte.count("<VRTRasterBand"))
    assert not r.returncode and "Skipping" not in r.stdout + r.stderr and texte.count("<SourceFilename") == bandes * len(faites), \
        "VRT incomplet"
    print(f"{len(faites)} dalles à {a.gsd:g} m -> {a.sortie / 'indice.vrt'}")


def _demo() -> None:
    rng = np.random.default_rng(0)
    img = rng.integers(0, 255, (1, 400, 600), dtype=np.uint8)
    ref = cv2.resize(img[0], (300, 200), interpolation=cv2.INTER_AREA)
    assert np.array_equal(reduire(img, 2)[0], ref), "INTER_AREA x2 != cv2 sur l'image entière"
    img[0, 10, 10] = NODATA
    assert reduire(img, 2)[0, 5, 5] == NODATA, "NoData non propagé"
    print("auto-contrôle réduction (cv2 INTER_AREA, NoData) : OK")


if __name__ == "__main__":
    _demo() if sys.argv[1:] == ["--demo"] else main()
