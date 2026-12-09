"""Réduit des dalles d'indice 8 bits (LD, SLRM…) à la résolution d'ENTRAÎNEMENT d'un modèle, EXACTEMENT comme le plugin
réduit une fenêtre de détection prise sur un MNT plus fin : cv2.resize INTER_AREA (src/pipeline/cv/computer_vision_onnx.py
du plugin, « INTER_AREA quand on RÉDUIT »). Le plugin calcule l'indice à la résolution du MNT (LiDAR HD 0,5 m) puis
réduit : le dataset d'entraînement à 1 m doit donc être « indice à 0,5 m, puis INTER_AREA », pas un indice calculé
sur un MNT déjà rééchantillonné (constat 2026-11-23, chantier tumulus).

Usage :
    .venv\\Scripts\\python.exe tools\\reduire_indice.py <dossier|liste.txt de dalles> <sortie> [--gsd 1.0]
Sorties : <sortie>/<dalle> (même emprise, pixel --gsd), <sortie>/indice.vrt vérifié. NoData 255 : un pixel de sortie
dont un pixel source est NoData devient NoData (INTER_AREA mélangerait 255 à la moyenne). Facteur entier, ou non entier
si l'emprise de la dalle est un multiple exact de --gsd (0,4 m -> 0,5 / 1 m : carrés danois).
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


def reduire_frac(a: np.ndarray, h: int, w: int) -> np.ndarray:
    """Facteur NON entier (0,4 m -> 0,5 ou 1 m, Danemark 2026-12-09) : cv2 INTER_AREA vers (h, w), le même appel que le
    plugin sur une fenêtre ; NoData = tout pixel de sortie touché par un pixel source NoData (masque réduit de même)."""
    out = np.stack([cv2.resize(b, (w, h), interpolation=cv2.INTER_AREA) for b in a])
    out[np.stack([cv2.resize((b == NODATA).astype(np.uint8) * 255, (w, h), interpolation=cv2.INTER_AREA) for b in a]) > 0] = NODATA
    return out


def une(src: Path, dst: Path, gsd: float) -> None:
    with rasterio.open(src) as r:
        res = abs(r.res[0])
        f = round(gsd / res)
        entier = f >= 2 and abs(f * res - gsd) <= 0.01 * gsd
        w, h = round(r.width * res / gsd), round(r.height * res / gsd)
        if not entier and (gsd <= res or abs(w * gsd - r.width * res) > 1e-6 or abs(h * gsd - r.height * res) > 1e-6):
            sys.exit(f"{src.name} : {res:g} m -> {gsd:g} m impossible (facteur non entier ET emprise non multiple de {gsd:g} m)")
        a = r.read()
        if entier:
            w, h = a.shape[2] // f, a.shape[1] // f
        p = r.profile | {"width": w, "height": h, "nodata": NODATA, "compress": "deflate",
                         "transform": r.transform * Affine.scale(gsd / res if not entier else f), "driver": "GTiff"}
        tags = r.tags()
    o = reduire(a, f) if entier else reduire_frac(a, h, w)
    tmp = dst.with_suffix(".part.tif")
    with rasterio.open(tmp, "w", **p) as wr:
        wr.write(o)
        wr.update_tags(**tags, REDUCTION=f"cv2 INTER_AREA x{gsd / res:g} (comme le plugin) depuis {res:g} m")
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
    img = rng.integers(0, 254, (1, 500, 500), dtype=np.uint8)  # 0,4 m -> 1 m : facteur 2,5
    img[0, 7, 7] = NODATA
    o = reduire_frac(img, 200, 200)
    assert (o[0, 2:4, 2:4] == NODATA).all() and (o == NODATA).sum() == 4, "NoData mal propagé (facteur 2,5 : le pixel 7 touche les sorties 2 et 3)"
    assert abs(float(o[0, 10:, 10:].mean()) - float(img[0, 25:, 25:].mean())) < 0.5, "moyenne non conservée (facteur 2,5)"
    print("auto-contrôle réduction (cv2 INTER_AREA, NoData, facteur entier et non entier) : OK")


if __name__ == "__main__":
    _demo() if sys.argv[1:] == ["--demo"] else main()
