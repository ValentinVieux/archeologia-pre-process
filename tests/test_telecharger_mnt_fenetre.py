"""Auto-test de tools/telecharger_mnt_fenetre.py — logique HORS RÉSEAU par défaut.

Couvre : registre des backends, garde-fou de taille, calage sur la grille native, références
de grille OS (Écosse), réponse WCS multipart, refus « compte exigé » sans jeton, refus d'une
fenêtre vide ou partielle et sortie conforme (CRS + NoData estampillés, --l93) sur un raster
synthétique. `--reseau` ajoute un essai réel minimal (gb-eng, 200 m).

Lancement : .venv\\Scripts\\python.exe tests\\test_telecharger_mnt_fenetre.py [--reseau]
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

import numpy as np
import rasterio
from rasterio.transform import from_origin

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import telecharger_mnt_fenetre as t  # noqa: E402

# temporaires sur D: quand il existe (C: saturé, consigne 2026-10-29)
BASE_TMP = "D:/training-models/_tmp_tests" if Path("D:/").exists() else None


def refuse(f, *a, **k) -> str:
    try:
        f(*a, **k)
    except t.Refus as e:
        return str(e)
    raise AssertionError(f"Refus attendu : {f.__name__}{a}")


def test_registre() -> None:
    attendus = {"fr", "gb-eng", "gb-wls", "gb-sct", "ie", "de-sh", "nl", "be-vl", "no", "dk", "se",
                "it-toscana", "it-fvg", "it-sardegna", "it-piemonte", "it-bolzano"}
    assert attendus <= set(t.BACKENDS), set(t.BACKENDS) ^ attendus
    for code, b in t.BACKENDS.items():
        assert b["epsg"] and callable(b["sources"]) and b["licence"], code
    assert "inconnu" in refuse(t.telecharger, "xx", (0, 0, 1, 1), 2154, "x.tif")


def test_taille() -> None:
    assert "km²" in refuse(t.bbox_native, "gb-eng", (0, 0, 6000, 5000), 27700, 25)
    t.bbox_native("gb-eng", (0, 0, 5000, 5000), 27700, 25)  # 25 km² pile : accepté
    # emprise en degrés : ~1,1 x 1,1 km à 51° N -> acceptée, convertie en mètres natifs
    nat = t.bbox_native("gb-eng", (-1.84, 51.165, -1.824, 51.175), 4326, 25)
    assert 900 < nat[2] - nat[0] < 1300 and 1000 < nat[3] - nat[1] < 1300, nat
    assert "dégénérée" in refuse(t.bbox_native, "nl", (5, 5, 5, 6), 28992, 25)


def test_caler_et_blocs() -> None:
    assert t.caler((244000.1, 6738000.3, 244100.0, 6738100.6), 0.5, 0.25) == (
        243999.75, 6738000.25, 244100.25, 6738100.75)
    assert t.caler((10, 20, 30, 40), 1.0) == (10, 20, 30, 40)  # déjà calé : inchangé
    bl = list(t.blocs((0, 0, 2500, 1000), 1.0, max_px=1000))
    assert len(bl) == 3 and bl[-1] == (2000, 0, 2500, 1000), bl


def test_osgb() -> None:
    assert t.osgb_bornes("NS") == (200000, 600000, 300000, 700000)
    assert t.osgb_bornes("HY20") == (320000, 1000000, 330000, 1010000)
    assert t.osgb_bornes("NN70SE") == (275000, 700000, 280000, 705000)
    assert t.osgb_bornes("NG2004") == (120000, 804000, 121000, 805000)
    assert t.osgb_bornes("NH74") == (270000, 840000, 280000, 850000)  # Clava : NH 757 445


def test_compte_exige() -> None:
    sauve = {k: os.environ.pop(k, None) for k in ("DATAFORSYNINGEN_TOKEN", "LANTMATERIET_USER",
                                                   "LANTMATERIET_PASSWORD")}
    try:
        assert "dataforsyningen.dk" in refuse(t.telecharger, "dk", (526000, 6179000, 526500, 6179500),
                                              25832, "x.tif")
        assert "Geotorget" in refuse(t.telecharger, "se", (590500, 6611000, 591000, 6611500), 3006, "x.tif")
    finally:
        os.environ.update({k: v for k, v in sauve.items() if v is not None})


def _tiff(chemin: Path, a: np.ndarray, x0=1000.0, y1=2000.0, epsg=27700) -> None:
    with rasterio.open(chemin, "w", driver="GTiff", width=a.shape[1], height=a.shape[0], count=1,
                       dtype="float32", crs=f"EPSG:{epsg}", transform=from_origin(x0, y1, 1, 1),
                       nodata=-9999.0) as d:
        d.write(a.astype(np.float32), 1)


def test_multipart(tmp: Path) -> None:
    src = tmp / "mp.tif"
    _tiff(src, np.ones((4, 4)))
    corps = (b"--wcs\r\nContent-Type: text/xml\r\n\r\n<gml/>\r\n--wcs\r\nContent-Type: image/tiff\r\n"
             b"Content-Transfer-Encoding: binary\r\n\r\n" + src.read_bytes() + b"\r\n--wcs--\r\n")
    dest = tmp / "mp_out.tif"
    t._ecrire_image(corps, 'multipart/related; boundary="wcs"', dest, "u")
    with rasterio.open(dest) as r:
        assert r.read(1).sum() == 16
    try:
        t._ecrire_image(b"<ServiceExceptionReport>FORMAT invalid</ServiceExceptionReport>", "text/xml", dest, "u")
    except RuntimeError as e:
        assert "FORMAT invalid" in str(e)
    else:
        raise AssertionError("une réponse XML doit lever")


def test_fenetres_synthetiques(tmp: Path) -> None:
    """Backend factice sur un raster synthétique : vide/partielle refusées, pleine écrite conforme."""
    a = np.full((100, 100), 50.0)
    a[40:60, 40:60] += 3  # un « tumulus »
    vide, partielle, pleine = tmp / "vide.tif", tmp / "partielle.tif", tmp / "pleine.tif"
    _tiff(vide, np.full((100, 100), -9999.0))
    p = a.copy()
    p[:, :30] = 3.4e38  # NoData non tagué (WCS AHN) -> invalide
    _tiff(partielle, p)
    _tiff(pleine, a)
    emprise = (1010, 1910, 1090, 1990)
    for nom, src in (("vide", vide), ("partielle", partielle), ("pleine", pleine)):
        t.BACKENDS["_test"] = dict(epsg=27700, res=1.0, off=0.0, licence="test",
                                   sources=lambda b, r, d, s=src: [str(s)])
        sortie = tmp / f"out_{nom}.tif"
        if nom == "pleine":
            t.telecharger("_test", emprise, 27700, sortie)
            with rasterio.open(sortie) as r:
                assert r.crs.to_epsg() == 27700 and r.nodata == t.NODATA and r.dtypes[0] == "float32"
                assert (r.width, r.height) == (80, 80) and tuple(r.bounds) == emprise
                assert r.profile["compress"] == "deflate"
                assert r.read(1).max() == 53.0
                assert r.tags()["SOURCES"] == "pleine.tif" and r.tags()["LICENCE"] == "test"
            l93 = tmp / "out_l93.tif"
            t.telecharger("_test", emprise, 27700, l93, l93=True, res=2.0)
            with rasterio.open(l93) as r:
                assert r.crs.to_epsg() == 2154 and r.res == (2.0, 2.0) and r.nodata == t.NODATA
                assert r.transform.c % 2 == 0 and r.transform.f % 2 == 0  # grille alignée (-tap)
        else:
            msg = refuse(t.telecharger, "_test", emprise, 27700, sortie)
            assert nom.upper() in msg, msg
            assert not sortie.exists()
    t.BACKENDS.pop("_test")
    assert not list(tmp.glob("_tmp_mnt_fenetre_*")), "temporaires non nettoyés"


def test_points_italie() -> None:
    """Échantillonnage GetFeatureInfo (Toscane) : toute dalle de 1,6 x 1,2 km qui coupe l'emprise est touchée."""
    from shapely.geometry import Point, box
    bbox = (1000.0, 2000.0, 1800.0, 2800.0)
    pts = [Point(p) for p in t._points(bbox)]
    assert len(pts) == 4  # 800 m : les 4 coins suffisent
    for dx in range(-1590, 800, 37):
        for dy in range(-1190, 800, 41):  # dalles qui coupent l'emprise, même d'un liseré
            dalle = box(bbox[0] + dx, bbox[1] + dy, bbox[0] + dx + 1600, bbox[1] + dy + 1200)
            assert any(dalle.contains(p) for p in pts), (dx, dy)
    assert len(t._points((0, 0, 5000, 5000))) == 36


def test_asc_sans_prj(tmp: Path) -> None:
    """Grille ASCII sans .prj (Toscane, Frioul) -> GeoTIFF du cache, CRS et NoData estampillés."""
    asc = tmp / "dalle.asc"
    asc.write_text("\n".join(["ncols 3", "nrows 2", "xllcenter 1709600.5", "yllcenter 4712400.5", "cellsize 1",
                              "NODATA_value -9999.000", "1 2 -9999", "4 5 6", ""]), encoding="ascii")
    tif = tmp / "cache" / "dalle.tif"
    t._asc_vers_tif(str(asc), tif, 3003)
    with rasterio.open(tif) as r:
        assert r.crs.to_epsg() == 3003 and r.nodata == t.NODATA and tuple(r.bounds) == (1709600, 4712400, 1709603, 4712402)
        assert t.valides(r.read(1)).sum() == 5


def test_reseau(tmp: Path) -> None:
    sortie = t.telecharger("gb-eng", (411800, 141050, 412000, 141250), 27700, tmp / "eng.tif")
    with rasterio.open(sortie) as r:
        assert r.crs.to_epsg() == 27700 and (r.width, r.height) == (200, 200)
        assert t.valides(r.read(1)).all()


def main() -> None:
    if BASE_TMP:
        Path(BASE_TMP).mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BASE_TMP) as d:
        tmp = Path(d)
        test_registre()
        test_taille()
        test_caler_et_blocs()
        test_osgb()
        test_compte_exige()
        test_multipart(tmp)
        test_fenetres_synthetiques(tmp)
        test_points_italie()
        test_asc_sans_prj(tmp)
        if "--reseau" in sys.argv:
            test_reseau(tmp)
    print("OK — telecharger_mnt_fenetre" + (" (+ réseau)" if "--reseau" in sys.argv else " (hors réseau)"))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
