"""LD dalle par dalle SANS COUTURE : chaque dalle MNT est calculée avec une marge lue chez ses voisines (VRT de
toutes les dalles), puis rognée à son emprise exacte. Reprise idempotente, journal, VRT final vérifié.

Remplace « generer_ld.py sur chaque dalle isolée » (bords faux sur ~10 m) et « generer_ld.py sur une mosaïque
géante clairsemée » (canevas de dizaines de Gpx surtout vide). Même LD que generer_ld (rayons selon la
résolution, étirement fixe, NoData 255) : c'est son _tuile_ld qui calcule.

Usage :
    .venv\\Scripts\\python.exe tools\\ld_par_dalles.py <dossier_dalles_mnt> <dossier_sortie> [--procs 6] [--marge-m 20]
        [--indice ld|ombrage|relief|svf|cvat]
--indice (2026-11-17, défaut ld) : les autres indices des galeries de jugement, mêmes recettes que
galerie_audit.planche (ombrage 315°/45°, relief local MNT - moyenne 10 m ±0,5 m, SVF r 10 m 0,7-1, VAT combiné) ;
sorties <indice>_<dalle>.tif + <indice>.vrt, 8 bits 0-254 (NoData 255) ; marge portée à 30 m pour svf/cvat (rayon 20 m).
Sorties : <sortie>/ld_<dalle>.tif (même grille que la dalle), <sortie>/ld.vrt, <sortie>/journal.txt
(OK / MEDIANE_HORS_PLAGE avec la médiane : le relief pentu éclaircit le LD, mesuré 2026-11-16 sur les Vosges —
ce n'est PAS un défaut du fichier ; ECHEC = fichier retiré).
"""
import argparse
import concurrent.futures
import subprocess
import sys
from pathlib import Path

import numpy as np
import rasterio
from rasterio.windows import from_bounds

sys.path.insert(0, str(Path(__file__).resolve().parent))
from generer_ld import ANNEAU_M, NODATA_OUT, _tuile_ld  # noqa: E402
from mosaique_mnt import gdal_exe  # noqa: E402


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


def ld_plugin(z, nodata, rmin, rmax):
    """MNT (bloc avec marge) -> LD 8 bits exactement comme le plugin."""
    c = chaine_ld_plugin()
    invalide = ~np.isfinite(z) | ((z == nodata) if nodata is not None else False)
    arr = c["moteur"].dominance_locale(z.copy(), min_rad=rmin, max_rad=rmax, rad_inc=1, angular_res=15,
                                       observer_height=1.7, ve_factor=1, no_data=nodata)
    norm = c["blend_func"].normalize_image(visualization="ld", image=arr, min_norm=0.5, max_norm=1.8, normalization="value")
    octets = c["vis"].byte_scale(data=norm, no_data=np.nan, c_min=0, c_max=1)
    return c["tilespec"].reclass_rvt_byte(octets, invalide)


def indice_01(nom, z, res):
    """Image [0,1] d'un indice des galeries (recettes de galerie_audit, importées à la demande : rvt est lourd)."""
    import galerie_audit as ga
    if nom == "ombrage":
        return ga.ombrage(z, res)
    if nom == "relief":
        return ga.relief_local(z, res)
    if nom == "svf":
        sv = ga.rvt.vis.sky_view_factor(dem=z.copy(), resolution=res, compute_svf=True, svf_n_dir=16,
                                        svf_r_max=max(2, round(10 / res)), svf_noise=0, ve_factor=1)["svf"]
        return np.clip((sv - 0.7) / 0.3, 0, 1)
    if nom == "cvat":
        return ga.cvat(z, res)
    raise ValueError(f"indice inconnu : {nom}")


def une_dalle(args):
    vrt, dalle, sortie, marge_m, indice = args
    try:
        with rasterio.open(dalle) as d:
            b, res, prof = d.bounds, abs(d.res[0]), d.profile
        rmin, rmax = max(round(ANNEAU_M[0] / res), 1), max(round(ANNEAU_M[1] / res), 2)
        with rasterio.open(vrt) as v:
            w = from_bounds(b.left - marge_m, b.bottom - marge_m, b.right + marge_m, b.top + marge_m, v.transform)
            w = w.round_offsets().round_lengths()
            tmp = sortie.with_suffix(".mnt_marge.tif")
            bloc = v.read(1, window=w, boundless=True, fill_value=v.nodata if v.nodata is not None else -99999)
            p = v.profile | {"driver": "GTiff", "width": bloc.shape[1], "height": bloc.shape[0],
                             "transform": v.window_transform(w), "count": 1}
            with rasterio.open(tmp, "w", **p) as t:
                t.write(bloc, 1)
        with rasterio.open(tmp) as t:
            h, wd = t.height, t.width
            if indice == "ld":  # chaîne du plugin (2026-11-17 ; generer_ld arrondissait au lieu de tronquer : ±1)
                ld = ld_plugin(t.read(1), t.nodata, rmin, rmax)
            else:
                z = t.read(1).astype("float64")
                bad = ~np.isfinite(z) | (z < -1000) | ((z == t.nodata) if t.nodata is not None else False)
                z[bad] = np.nanmean(z[~bad]) if (~bad).any() else 0.0
                ld = np.round(indice_01(indice, z.astype("float32"), res) * 254)
                ld[bad] = NODATA_OUT
            # rognage à l'emprise exacte de la dalle
            fen = from_bounds(*b, t.transform).round_offsets().round_lengths()
            r0, c0 = int(fen.row_off), int(fen.col_off)
            ld = ld[r0:r0 + prof["height"], c0:c0 + prof["width"]]
        tmp.unlink()
        assert ld.shape == (prof["height"], prof["width"]), f"forme {ld.shape} != dalle"
        out = prof | {"dtype": "uint8", "nodata": NODATA_OUT, "count": 1, "compress": "deflate", "driver": "GTiff"}
        tmp_out = sortie.with_suffix(".part.tif")
        with rasterio.open(tmp_out, "w", **out) as o:
            o.write(ld.astype("uint8"), 1)
        tmp_out.replace(sortie)  # écriture atomique : une dalle présente est une dalle complète
        val = ld[ld != NODATA_OUT]
        med = float(np.median(val)) if val.size else float("nan")
        if indice != "ld":
            return f"OK {indice} {dalle.name} {med:.0f}"
        return f"{'OK' if 80 <= med <= 120 else 'MEDIANE_HORS_PLAGE'} {dalle.name} {med:.0f}"
    except Exception as e:  # noqa: BLE001
        for f in (sortie, sortie.with_suffix(".part.tif"), sortie.with_suffix(".mnt_marge.tif")):
            f.unlink(missing_ok=True)
        return f"ECHEC {dalle.name} {type(e).__name__}: {str(e)[:120]}"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dalles", type=Path)
    ap.add_argument("sortie", type=Path)
    ap.add_argument("--procs", type=int, default=6)
    ap.add_argument("--marge-m", type=float, default=20.0, help="marge lue chez les voisines (≥ rayon max 10 m)")
    ap.add_argument("--indice", default="ld", choices=["ld", "ombrage", "relief", "svf", "cvat"])
    a = ap.parse_args()
    a.sortie.mkdir(parents=True, exist_ok=True)
    for f in a.sortie.glob("*.part.tif"):
        f.unlink()  # restes d'une coupure
    for f in a.sortie.glob("*.mnt_marge.tif"):
        f.unlink()
    dalles = sorted(a.dalles.glob("*.tif"))
    if not dalles:
        sys.exit(f"aucune dalle .tif dans {a.dalles}")
    liste = a.sortie / "_dalles_mnt.txt"
    liste.write_text("\n".join(map(str, dalles)), encoding="utf-8")
    vrt = a.sortie / "_mnt.vrt"
    r = subprocess.run([gdal_exe("gdalbuildvrt"), "-overwrite", "-input_file_list", str(liste), str(vrt)],
                       capture_output=True, text=True)
    if r.returncode or "Skipping" in r.stdout + r.stderr:
        sys.exit(f"VRT MNT : {r.stdout}{r.stderr}")
    marge = max(a.marge_m, 30.0) if a.indice in ("svf", "cvat") else a.marge_m
    a_faire = [(str(vrt), d, a.sortie / f"{a.indice}_{d.name}", marge, a.indice) for d in dalles
               if not (a.sortie / f"{a.indice}_{d.name}").exists()]
    print(f"{len(dalles)} dalles, {len(dalles) - len(a_faire)} déjà faites, {len(a_faire)} à calculer ({a.procs} process)", flush=True)
    with open(a.sortie / "journal.txt", "a", encoding="utf-8") as j, \
            concurrent.futures.ProcessPoolExecutor(max_workers=a.procs) as pool:
        for i, ligne in enumerate(pool.map(une_dalle, a_faire, chunksize=1)):
            j.write(ligne + "\n"); j.flush()
            if (i + 1) % 25 == 0 or i + 1 == len(a_faire):
                print(f"  {i + 1}/{len(a_faire)}", flush=True)
    faites = sorted(a.sortie.glob(f"{a.indice}_*.tif"))
    (a.sortie / f"_{a.indice}.txt").write_text("\n".join(map(str, faites)), encoding="utf-8")
    r = subprocess.run([gdal_exe("gdalbuildvrt"), "-overwrite", "-input_file_list", str(a.sortie / f"_{a.indice}.txt"),
                        str(a.sortie / f"{a.indice}.vrt")], capture_output=True, text=True)
    n = (a.sortie / f"{a.indice}.vrt").read_text(encoding="utf-8").count("<SourceFilename")
    assert not r.returncode and "Skipping" not in r.stdout + r.stderr and n == len(faites), "VRT LD incomplet"
    echecs = [l for l in (a.sortie / "journal.txt").read_text(encoding="utf-8").splitlines() if l.startswith("ECHEC")]
    print(f"{a.indice.upper()} : {len(faites)}/{len(dalles)} dalles, {a.indice}.vrt = {n} sources ; échecs au journal : {len(echecs)}")


def _demo() -> None:
    """Auto-contrôle sans couture : deux dalles voisines d'un plan incliné, LD rogné = LD d'un bloc unique."""
    import tempfile
    from rasterio.transform import from_origin
    with tempfile.TemporaryDirectory() as t:
        t = Path(t); (t / "m").mkdir()
        yy, xx = np.mgrid[0:400, 0:800]
        z = (0.05 * xx + 3 * np.sin(xx / 7.0) * np.cos(yy / 9.0)).astype("float32")
        p = {"driver": "GTiff", "dtype": "float32", "count": 1, "crs": "EPSG:2154", "nodata": -99999,
             "height": 400, "width": 400}
        for k in range(2):
            with rasterio.open(t / "m" / f"d{k}.tif", "w", **p, transform=from_origin(1000 + 200 * k, 5000, 0.5, 0.5)) as d:
                d.write(z[:, 400 * k:400 * (k + 1)], 1)
        with rasterio.open(t / "bloc.tif", "w", **(p | {"width": 800}), transform=from_origin(1000, 5000, 0.5, 0.5)) as d:
            d.write(z, 1)
        sys.argv = ["x", str(t / "m"), str(t / "o"), "--procs", "1"]
        main()
        subprocess.run([sys.executable, str(Path(__file__).with_name("generer_ld.py")), str(t / "bloc.tif"),
                        str(t / "bloc_ld.tif")], capture_output=True)
        ref = rasterio.open(t / "bloc_ld.tif").read(1)
        a0, a1 = (rasterio.open(t / "o" / f"ld_d{k}.tif").read(1) for k in range(2))
        colle = np.hstack([a0, a1])
        coeur = (slice(30, -30), slice(30, -30))  # bords EXTÉRIEURS du bloc exclus (pas de voisines)
        assert np.array_equal(colle[coeur], ref[coeur]), "couture : LD par dalles != LD du bloc"
        print("auto-contrôle sans couture : OK")


if __name__ == "__main__":
    if sys.argv[1:] == ["--demo"]:
        _demo()
    else:
        main()
