"""Génère l'indice LD (Local Dominance) 8 bits d'un MNT, paramétré PAR RÉSOLUTION.

Règle actée (mesures Sligo 2026-08-05) : l'opérateur LD travaille en PIXELS mais
doit couvrir un anneau MÉTRIQUE constant de 5-10 m — celui de la chaîne française
(0,5 m/px -> Rmin10/Rmax20). Les rayons sont donc calculés depuis la résolution du
raster : rmin = round(5/res), rmax = round(10/res) — 1 m/px -> 5/10 ; 2 m/px -> 3/5
(validé par mesure, distribution alignée sur la référence française). Refus si
rmin < 2 px (résolution trop grossière pour l'anneau).

Rendu = CHAÎNE DU PLUGIN chargée telle quelle depuis le 2026-11-18 (dominance_locale + float_to_8bit du rvt
embarqué + reclass_rvt_byte) : angular_res 15°, observateur 1,7 m, VE 1, étirement 8 bits FIXE 0,5-1,8, NoData 255,
valides saturés 254. Les datasets produits AVANT le 2026-11-18 ont été faits par l'ancienne conversion maison
(arrondi au lieu de troncature : ±1 sur ~40 % des pixels) — écart sans effet mesurable, non régénérés. Traitement
par tuiles de 4096 px avec marge rmax (les grosses mosaïques passent en RAM bornée).
Auto-vérification : taille/CRS identiques à l'entrée, médiane des valeurs valides
dans la gamme attendue (90-110), impression CONFORME.

Usage : .venv\\Scripts\\python.exe tools\\generer_ld.py <mnt.tif> <sortie_ld.tif>

Dépendance : le plugin archeologia-pipeline du profil QGIS (modules purs numpy).
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import rasterio
import rasterio.windows

PLUGIN = Path.home() / "AppData/Roaming/QGIS/QGIS3/profiles/default/python/plugins/archeologia-pipeline/src"


@__import__("functools").lru_cache(None)
def chaine_ld_plugin():
    """La chaîne LD du PLUGIN, chargée telle quelle (pas de copie) : moteur_indices.dominance_locale, puis la
    conversion 8 bits de son rvt embarqué (normalize_image « ld » 0,5-1,8 + byte_scale, = float_to_8bit), puis
    tilespec.reclass_rvt_byte (NoData du MNT -> 255, valides saturés -> 254). Parité vérifiée au pixel contre un
    LD produit par le plugin (tests/test_ld_par_dalles_vs_plugin.py). Modules sans GDAL, chargés hors paquet."""
    import importlib.util
    d = {}
    for nom, chemin in (("moteur", "pipeline/ign/products/moteur_indices.py"), ("vis", "pipeline/ign/products/rvt_embarque/vis.py"),
                        ("blend_func", "pipeline/ign/products/rvt_embarque/blend_func.py"), ("tilespec", "pipeline/tilespec.py")):
        spec = importlib.util.spec_from_file_location(f"_plugin_{nom}", PLUGIN / chemin)
        m = importlib.util.module_from_spec(spec); sys.modules[spec.name] = m  # dataclasses : module enregistré avant exécution
        spec.loader.exec_module(m); d[nom] = m
    return d


@__import__("functools").lru_cache(None)
def version_plugin() -> str:
    """« <branche>@<commit>[+modifié] » du clone du plugin dont la chaîne est chargée : nos outils lisent le clone
    tel qu'il est au moment du calcul, et sa branche change (constat 2026-11-23 : LD du 44 calculé le 17/11 sur
    une autre branche, ±1-2 niveaux sur ~80 % des px vs le plugin de dev). Écrit dans chaque sortie (tag PLUGIN)."""
    import subprocess
    git = lambda *a: subprocess.run(["git", "-C", str(PLUGIN.parent), *a], capture_output=True, text=True).stdout.strip()
    modifie = "+modifié" if git("status", "--porcelain", "--", "src/pipeline") else ""
    return f"{git('branch', '--show-current') or 'détaché'}@{git('rev-parse', '--short', 'HEAD')}{modifie}"


def ld_plugin(z, nodata, rmin, rmax):
    """MNT (bloc avec marge) -> LD 8 bits exactement comme le plugin (NaN et `nodata` = NoData 255)."""
    c = chaine_ld_plugin()
    invalide = ~np.isfinite(z) | ((z == nodata) if nodata is not None else False)
    arr = c["moteur"].dominance_locale(z.copy(), min_rad=rmin, max_rad=rmax, rad_inc=1, angular_res=15,
                                       observer_height=1.7, ve_factor=1, no_data=nodata)
    norm = c["blend_func"].normalize_image(visualization="ld", image=arr, min_norm=0.5, max_norm=1.8, normalization="value")
    octets = c["vis"].byte_scale(data=norm, no_data=np.nan, c_min=0, c_max=1)
    return c["tilespec"].reclass_rvt_byte(octets, invalide)


@__import__("functools").lru_cache(None)
def _module_plugin(chemin):
    import importlib.util
    spec = importlib.util.spec_from_file_location(f"_plugin_{Path(chemin).stem}", PLUGIN / chemin)
    m = importlib.util.module_from_spec(spec); sys.modules[spec.name] = m
    spec.loader.exec_module(m)
    return m


def mstp_plugin(z, nodata, res, lightness=None):
    """MNT (bloc avec marge) -> MSTP 8 bits 3 bandes comme le plugin (moteur_indices.calculer_mstp : vis.mstp puis
    float_to_8bit « mstp » = normalize_image value 0-1 + byte_scale, puis reclass_rvt_byte) ; échelles = défauts
    MÉTRIQUES du plugin (indices_metres.en_px, large 50-200 m) et luminosité de rvt_naming.mstp_settings.
    float_to_8bit recomposé (default.py du rvt embarqué importe osgeo, absent du venv) : parité 100 % au pixel
    vérifiée par tests/test_mstp_vs_plugin.py. `lightness` None = défaut du plugin (0,9 au 2026-11-18 ; les runs
    passés par Processing/rvt-qgis tronquaient à l'entier : « Li1p2 » = luminosité 1 effective)."""
    c = chaine_ld_plugin()
    px = _module_plugin("app/services/indices_metres.py").en_px({}, res)["mstp"]
    reg = _module_plugin("pipeline/ign/products/rvt_naming.py").mstp_settings({})
    ech = [tuple(int(px[f"{e}_scale_{k}"]) for k in ("min", "max", "step")) for e in ("local", "meso", "broad")]
    invalide = ~np.isfinite(z) | ((z == nodata) if nodata is not None else False)
    arr = c["vis"].mstp(dem=z.astype("float32").copy(), local_scale=ech[0], meso_scale=ech[1], broad_scale=ech[2],
                        lightness=float(reg["lightness"] if lightness is None else lightness), ve_factor=float(reg["ve_factor"]), no_data=nodata)
    norm = c["blend_func"].normalize_image(visualization="mstp", image=arr, min_norm=0.0, max_norm=1.0, normalization="value")
    octets = c["vis"].byte_scale(data=norm, no_data=np.nan, c_min=0, c_max=1)
    return np.stack([c["tilespec"].reclass_rvt_byte(b, invalide) for b in octets]), ech


TUILE = 4096
ANNEAU_M = (5.0, 10.0)          # anneau métrique constant (chaîne française)
ETIREMENT = (0.5, 1.8)          # bornes FIXES du 8 bits (jamais par scène)
NODATA_OUT = 255


def _tuile_ld(spec):
    """Calcule UNE tuile (identique au chemin séquentiel — parité exigée).

    spec = (chemin, cl, rl, ch, rh, r0, c0, h, w, rmin, rmax, nodata_src).
    Ouvre le raster dans le worker (un handle par process, spawn Windows).
    """
    chemin, cl, rl, ch, rh, r0, c0, h, w, rmin, rmax, nodata_src = spec
    with rasterio.open(chemin) as src:
        bloc = src.read(1, window=rasterio.windows.Window(cl, rl, ch - cl, rh - rl)).astype("float32")
    # NoData float64-max : inf apres cast float32, echappe au == (bug vu
    # sur les SLRM galway_b_*) — neutraliser tout non-fini d'abord
    bloc[~np.isfinite(bloc)] = np.nan
    if nodata_src is not None:
        bloc[bloc == np.float32(nodata_src)] = np.nan
    if not np.isfinite(bloc).any():
        sortie = np.full((h, w), NODATA_OUT, dtype="uint8")
    else:
        b = ld_plugin(bloc, None, rmin, rmax)  # chaîne du plugin (2026-11-18 ; avant : arrondi maison, ±1 sur ~40 % des px)
        sortie = b[r0 - rl:r0 - rl + h, c0 - cl:c0 - cl + w].astype("uint8")
    return c0, r0, w, h, sortie


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mnt", type=Path)
    ap.add_argument("sortie", type=Path)
    ap.add_argument("--procs", type=int, default=1,
                    help="processus parallèles (tuiles indépendantes, sortie identique "
                         "au séquentiel ; ~1,5 Go RAM par process — les canevas géants "
                         "type Alès 11,6 Gpx passent de ~24 h à ~5 h avec 4)")
    a = ap.parse_args()

    src = rasterio.open(a.mnt)
    res = abs(src.res[0])
    # arrondi du PLUGIN (px_de_m : demi vers le haut), pas round() bancaire — à 0,4 m : Rmin13, pas 12 (constat 2026-12-09)
    import importlib.util
    spec = importlib.util.spec_from_file_location("_plugin_indices_metres", PLUGIN / "app/services/indices_metres.py")
    im = importlib.util.module_from_spec(spec); sys.modules[spec.name] = im; spec.loader.exec_module(im)
    rmin, rmax = im.px_de_m(ANNEAU_M[0], res), max(im.px_de_m(ANNEAU_M[1], res), 2)
    if rmin < 2:
        sys.exit(f"résolution {res} m/px trop grossière : rmin={rmin} px < 2 (anneau 5-10 m) — "
                 "générer le LD n'aurait pas de sens, sur-échantillonner le MNT d'abord")
    print(f"MNT {src.width}x{src.height} px à {res:g} m/px -> LD Rmin{rmin}/Rmax{rmax} px "
          f"(anneau {rmin*res:g}-{rmax*res:g} m)")

    # blocs 256 imposés : un MNT en bandes (blockysize 1, ex. Verdun 2013) fait planter l'écriture tuilée
    profil = src.profile | {"dtype": "uint8", "nodata": NODATA_OUT, "count": 1, "compress": "deflate",
                            "tiled": True, "blockxsize": 256, "blockysize": 256, "BIGTIFF": "IF_SAFER"}
    a.sortie.parent.mkdir(parents=True, exist_ok=True)
    marge = rmax + 1
    specs = []
    for r0 in range(0, src.height, TUILE):
        for c0 in range(0, src.width, TUILE):
            h = min(TUILE, src.height - r0)
            w = min(TUILE, src.width - c0)
            rl, cl = max(0, r0 - marge), max(0, c0 - marge)
            rh = min(src.height, r0 + h + marge)
            ch = min(src.width, c0 + w + marge)
            specs.append((str(a.mnt), cl, rl, ch, rh, r0, c0, h, w, rmin, rmax, src.nodata))
    with rasterio.open(a.sortie, "w", **profil) as dst:
        dst.update_tags(PLUGIN=version_plugin(), ANNEAU_M=f"{rmin * res:g}-{rmax * res:g}")
        if a.procs <= 1:
            for i, spec in enumerate(specs):
                c0, r0, w, h, sortie = _tuile_ld(spec)
                dst.write(sortie, 1, window=rasterio.windows.Window(c0, r0, w, h))
                if (i + 1) % 16 == 0 or i + 1 == len(specs):
                    print(f"  tuiles {i + 1}/{len(specs)}", flush=True)
        else:
            import concurrent.futures
            with concurrent.futures.ProcessPoolExecutor(max_workers=a.procs) as pool:
                for i, (c0, r0, w, h, sortie) in enumerate(pool.map(_tuile_ld, specs,
                                                                    chunksize=1)):
                    dst.write(sortie, 1, window=rasterio.windows.Window(c0, r0, w, h))
                    if (i + 1) % 16 == 0 or i + 1 == len(specs):
                        print(f"  tuiles {i + 1}/{len(specs)}", flush=True)

    # auto-vérification
    with rasterio.open(a.sortie) as v:
        assert (v.width, v.height) == (src.width, src.height), "taille sortie != entrée"
        assert v.crs == src.crs, "CRS sortie != entrée"
        ech = v.read(1, out_shape=(max(1, v.height // 8), max(1, v.width // 8)))
        valides = ech[ech != NODATA_OUT]
        med = float(np.median(valides)) if valides.size else float("nan")
        assert valides.size and 80 <= med <= 120, f"médiane LD {med} hors gamme attendue (80-120)"
    print(f"CONFORME — {a.sortie} : Rmin{rmin}/Rmax{rmax}, médiane {med:.0f}, NoData {NODATA_OUT}, CRS {src.crs.to_epsg()}")


if __name__ == "__main__":
    main()
