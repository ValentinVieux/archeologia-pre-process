# -*- coding: utf-8 -*-
"""Milieu de chaque entité (forêt / ouvert / bâti / eau) d'après ESA WorldCover 2021 (10 m, CC BY 4.0).

Usage :
    .venv\\Scripts\\python.exe tools\\milieu_worldcover.py <entree.gpkg> <sortie.gpkg> [--couche C] [--tampon 30]
        [--seuil-foret 50] [--cache D:/training-models/_cache_worldcover]

Pour chaque entité : tampon de --tampon m autour de la géométrie, part des pixels WorldCover de chaque classe dans ce
tampon. Champs ajoutés : `wc_arbre_pct` (classe 10 « tree cover »), `wc_classe` (classe dominante, libellé FR),
`milieu` = foret si wc_arbre_pct >= --seuil-foret, sinon bati / eau / ouvert selon la classe dominante (ouvert = prairie,
culture, lande, sol nu…), `wc_source`. Dalles 3° x 3° (~110 Mo) téléchargées à la demande dans --cache, jamais deux fois.
Attribution à citer : « © ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by
ESA WorldCover consortium ». Écrit une copie (refuse d'écraser l'entrée).
"""
from __future__ import annotations

import argparse
import math
import sys
import urllib.request
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.windows import from_bounds

URL = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_{t}_Map.tif"
CLASSES = {10: "arbres", 20: "arbustes", 30: "prairie", 40: "culture", 50: "bâti", 60: "sol nu", 70: "neige",
           80: "eau", 90: "zone humide", 95: "mangrove", 100: "mousses/lichens"}


def nom_dalle(lon: float, lat: float) -> str:
    la, lo = math.floor(lat / 3) * 3, math.floor(lon / 3) * 3
    return f"{'N' if la >= 0 else 'S'}{abs(la):02d}{'E' if lo >= 0 else 'W'}{abs(lo):03d}"


def dalle(t: str, cache: Path) -> Path:
    f = cache / f"ESA_WorldCover_10m_2021_v200_{t}_Map.tif"
    if not f.exists():
        cache.mkdir(parents=True, exist_ok=True)
        tmp = f.with_suffix(".part")
        print(f"  téléchargement WorldCover {t}…", flush=True)
        urllib.request.urlretrieve(URL.format(t=t), tmp)
        tmp.replace(f)
    return f


def milieu(pct: dict[int, float], seuil_foret: float) -> tuple[float, str, str]:
    arbre = pct.get(10, 0.0)
    dom = max(pct, key=pct.get) if pct else None
    if arbre >= seuil_foret:
        m = "foret"
    elif dom == 50:
        m = "bati"
    elif dom in (80, 90, 95):
        m = "eau"
    else:
        m = "ouvert"
    return round(arbre, 1), CLASSES.get(dom, "?"), m


def classer(g: gpd.GeoDataFrame, tampon: float, seuil_foret: float, cache: Path) -> gpd.GeoDataFrame:
    metrique = g if g.crs and g.crs.is_projected else g.to_crs(g.estimate_utm_crs())
    zones = metrique.geometry.buffer(tampon).to_crs(4326)
    # ponytail: la dalle est celle du centre du tampon ; une entité à cheval sur deux dalles 3° est lue sur une seule
    tuiles = [nom_dalle(p.x, p.y) for p in metrique.geometry.centroid.to_crs(4326)]
    res = [(None, None, None)] * len(g)
    for t in sorted(set(tuiles)):
        idx = [i for i, x in enumerate(tuiles) if x == t]
        try:
            src = rasterio.open(dalle(t, cache))
        except Exception as e:  # noqa: BLE001 — dalle océanique absente du jeu, réseau…
            print(f"  dalle {t} indisponible ({str(e)[:60]}) : {len(idx)} entités sans milieu", flush=True)
            continue
        with src:
            for i in idx:
                z = zones.iloc[i]
                w = from_bounds(*z.bounds, src.transform).round_offsets().round_lengths()
                a = src.read(1, window=w, boundless=True, fill_value=0)
                if a.size == 0:
                    continue
                dedans = ~geometry_mask([z], out_shape=a.shape, transform=src.window_transform(w), all_touched=True)
                v = a[dedans & (a > 0)]
                if v.size:
                    u, n = np.unique(v, return_counts=True)
                    res[i] = milieu({int(k): 100.0 * c / v.size for k, c in zip(u, n)}, seuil_foret)
    out = g.copy()
    out["wc_arbre_pct"], out["wc_classe"], out["milieu"] = zip(*res) if res else ([], [], [])
    out["wc_source"] = "ESA WorldCover 2021 v200"
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("entree", type=Path)
    ap.add_argument("sortie", type=Path)
    ap.add_argument("--couche", default=None)
    ap.add_argument("--tampon", type=float, default=30.0, help="rayon du tampon autour de l'entité (m)")
    ap.add_argument("--seuil-foret", type=float, default=50.0, help="part d'arbres (%%) à partir de laquelle l'entité est « sous forêt »")
    ap.add_argument("--cache", type=Path, default=Path("D:/training-models/_cache_worldcover"))
    a = ap.parse_args(argv)
    if a.sortie.resolve() == a.entree.resolve():
        sys.exit("refus : la sortie écraserait l'entrée")
    g = gpd.read_file(a.entree, layer=a.couche)
    out = classer(g, a.tampon, a.seuil_foret, a.cache)
    out.to_file(a.sortie, layer=a.couche or "entites", driver="GPKG")
    print(out["milieu"].value_counts(dropna=False).to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
