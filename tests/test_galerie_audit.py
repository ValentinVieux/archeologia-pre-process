"""galerie_audit : grille de dalles par le nom (coin NW), vignettes par valeur, références, page.

Jeu synthétique dans un tmp : 2 dalles km (1 m, 1000 x 1000) avec une butte, 3 polygones sur 2
valeurs de Type, une proposition avec référence explicite et une valeur « ignorer ».

Lancement : .venv\\Scripts\\python.exe tests\\test_galerie_audit.py
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from PIL import Image
from rasterio.transform import from_origin
from shapely.geometry import Polygon, box

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import galerie_audit as ga  # noqa: E402


def dalle(path: Path, x_km: int, y_km_nw: int) -> None:
    z = np.full((1000, 1000), 100.0, dtype=np.float32)
    yy, xx = np.mgrid[0:1000, 0:1000]
    z += 2.0 * np.exp(-(((xx - 500) ** 2 + (yy - 500) ** 2) / (2 * 15.0 ** 2)))  # butte de 2 m
    with rasterio.open(path, "w", driver="GTiff", width=1000, height=1000, count=1, dtype="float32",
                       crs="EPSG:2154", transform=from_origin(x_km * 1000, y_km_nw * 1000, 1.0, 1.0)) as d:
        d.write(z, 1)


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        (t / "dalles").mkdir()
        dalle(t / "dalles" / "LHD_0500_6701_MNT.tif", 500, 6701)  # couvre x 500-501 km, y 6700-6701 km
        dalle(t / "dalles" / "LHD_0501_6701_MNT.tif", 501, 6701)
        src = ga.SourceMNT(str(t / "dalles"))
        assert set(src.grille) == {(500, 6701), (501, 6701)} and src.res == 1.0 and not src.est_ld
        z = src.lire(500_400, 6_700_400, 500_600, 6_700_600)
        assert z is not None and z.shape == (200, 200) and abs(float(z[100, 100]) - 102.0) < 0.05, "butte au centre attendue"
        zc = src.lire(500_900, 6_700_400, 501_100, 6_700_600)  # fenêtre à cheval sur les 2 dalles
        assert zc is not None and not np.isnan(zc).any(), "raccord des deux dalles"
        assert src.fichiers(499_000, 6_699_000, 499_500, 6_699_500) == []

        g = gpd.GeoDataFrame({"Type": ["butte", "butte", "gare", "butte"], "Doute": ["non", "oui", "non", "oui"]},
                             geometry=[box(500_480, 6_700_480, 500_520, 6_700_520), box(501_470, 6_700_470, 501_530, 6_700_530),
                                       Polygon([(500_100, 6_700_100), (500_150, 6_700_100), (500_125, 6_700_140)]),
                                       box(500_530, 6_700_490, 500_545, 6_700_505)], crs="EPSG:2154")  # 4e = voisine de la 1re
        vec = t / "livraison.gpkg"
        g.to_file(vec, driver="GPKG")
        props = t / "props.json"
        props.write_text(json.dumps({"butte": "tumulus|butte", "gare": "ignorer"}), encoding="utf-8")
        refs = t / "refs.json"
        refs.write_text(json.dumps({"tumulus": [{"vecteur": str(vec), "couche": "livraison", "mnt": str(t / "dalles"), "zone": "zone_test"}]}), encoding="utf-8")
        out = t / "galerie"
        ga.main([str(vec), "--champ", "Type", "--mnt", str(t / "dalles"), "--n", "2", "--ref-n", "1", "--fenetre", "100",
                 "--legende", "Doute", "--propositions", str(props), "--references", str(refs), "--out", str(out)])
        html = (out / "index.html").read_text(encoding="utf-8")
        imgs = sorted(p.name for p in (out / "img").glob("*.png"))
        n_ind = len({i.rsplit("_", 1)[1] for i in imgs})  # indices rendus par planche
        assert n_ind >= 2 and (ga.rvt is None or n_ind == 5), imgs
        assert len(imgs) == 3 * n_ind, imgs  # 2 buttes + 1 gare ; la référence (même vecteur) réutilise la fenêtre d une butte
        assert "rouge = tumulus (référence zone_test)" in (out / "index.html").read_text(encoding="utf-8")
        # cache : une 2e génération ne recalcule aucune image (mêmes fichiers, mêmes dates) et redonne la même page
        avant = {p.name: p.stat().st_mtime_ns for p in (out / "img").glob("*.png")}
        html1 = (out / "index.html").read_text(encoding="utf-8")
        ga.main([str(vec), "--champ", "Type", "--mnt", str(t / "dalles"), "--n", "2", "--ref-n", "1", "--fenetre", "100",
                 "--legende", "Doute", "--propositions", str(props), "--references", str(refs), "--out", str(out)])
        assert {p.name: p.stat().st_mtime_ns for p in (out / "img").glob("*.png")} == avant, "le cache n'a pas servi"
        assert (out / "index.html").read_text(encoding="utf-8") == html1
        assert html.count("<section") == 2 and "→ tumulus" in html and "Doute : oui" in html
        assert 'class="ann"' in html and "<path d=" in html and 'id="ann"' in html  # calque annotation masquable
        # nouvelle présentation (2026-12-03) : sommaire latéral, sélecteur d'indice, vue agrandie, décisions par valeur
        assert all(x in html for x in ('<nav class="toc">', 'id="seg"', '<dialog id="lb">', 'id="bexp"')) and 'data-v="butte"' in html
        # page autonome : aucune ressource externe dans le balisage (Leaflet est incrusté ; seul le fond de carte est en ligne)
        import re
        assert not re.search(r'<(script|link|img|iframe)[^>]*(src|href)="(https?:)?//', html), "ressource externe dans la page"
        # origine des exemples : étiquette ZONE ÉTUDIÉE / RÉFÉRENCE — <zone> (légende + image)
        assert html.count('<span class="org et">ZONE ÉTUDIÉE</span>') == 3 and '<span class="org rf">RÉFÉRENCE — zone_test</span>' in html
        assert '<span class="o">RÉF. zone_test</span>' in html and "1 référence(s)" in html
        # carte de situation : repliable, emprise WGS84 (France), un point par exemple et par référence, Leaflet incrusté
        carte = json.loads(re.search(r"<script>const CARTE=(.*?)</script>", html).group(1))
        assert '<details id="carte" open>' in html and "L.map('cmap'" in html and "tileerror" in html
        assert len(carte["ex"]) == 3 and len(carte["refs"]) == 1 and carte["refs"][0][2] == "zone_test", carte
        assert -6 < carte["emprise"][0] < carte["emprise"][2] < 10 and 41 < carte["emprise"][1] < carte["emprise"][3] < 52, carte["emprise"]
        assert "aucune zone n'a de couche" in html  # butte : référence 'butte' non fournie dans refs.json
        assert "référence : ignorer" not in html
        assert 'id="ensembles"' not in html
        assert "1 autre(s) annotation(s) dans la vue (butte 1)" in html and 'class="c"' in html
        assert "rouge = butte (fid" in html and "rouge = tumulus (référence zone_test)" in html  # légende de chaque image  # voisine dessinée sur la vignette de la 1re  # aucune paire de valeurs différentes à moins de 20 m
        assert "couverture LiDAR non disponible" in html and 'data-i="couverture"' not in html

        # couverture (2026-12-03) : raster du plugin (uint8 %, NoData 255), 10 % à l'ouest de x = 500 300 -> panneau en plus
        # sur la zone étudiée seulement, rouge sous 30 %, indices NON recalculés (cache à part)
        cv = np.full((1000, 2000), 80, dtype=np.uint8)
        cv[:, :300] = 10
        with rasterio.open(t / "couv.tif", "w", driver="GTiff", width=2000, height=1000, count=1, dtype="uint8", nodata=255,
                           crs="EPSG:2154", transform=from_origin(500_000, 6_701_000, 1.0, 1.0)) as d:
            d.write(cv, 1)
        ga.main([str(vec), "--champ", "Type", "--mnt", str(t / "dalles"), "--n", "2", "--ref-n", "1", "--fenetre", "100",
                 "--legende", "Doute", "--propositions", str(props), "--references", str(refs), "--out", str(out),
                 "--couverture", str(t / "couv.tif")])
        hc = (out / "index.html").read_text(encoding="utf-8")
        assert hc.count('data-i="couverture"') == 3 and "non disponible" not in hc, "3 exemples étudiés, pas la référence"
        assert all(t_ == avant[k] for k, t_ in ((p.name, p.stat().st_mtime_ns) for p in (out / "img").glob("c_*.png")))
        couv = [np.asarray(Image.open(p)) for p in (out / "img").glob("v_*_couverture.png")]
        assert len(couv) == 3
        assert sum(bool(((c[..., 0] > 200) & (c[..., 1] < 60)).any()) for c in couv) == 1, "seule la gare (x < 500 300) est < 30 %"

        # ensembles : motte + enceinte à 2 m l'une de l'autre (château à motte en 2 couches), tumulus isolé
        g2 = gpd.GeoDataFrame({"Type": ["motte", "enceinte", "tumulus"]},
                              geometry=[box(0, 0, 10, 10), box(12, 0, 40, 30), box(500, 500, 510, 510)], crs="EPSG:2154")
        assert ga.ensembles(g2, "Type", 20.0) == [("enceinte", "motte", [(1, 0)])], ga.ensembles(g2, "Type", 20.0)
        assert ga.ensembles(g2, "Type", 1.0) == []
        # ordre d'affichage : entraînée < en préparation < validée < générique < ignorée
        assert [ga.palier(x) for x in ("charbonniere", "enclos", "tumulus", "talus", "batiment", "ignorer", None)] == [0, 0, 1, 2, 3, 4, 4]
        from shapely.geometry import LineString
        enclos = box(0, 0, 100, 100)
        assert ga.suit_contour(enclos, LineString([(0, 2), (100, 2)])) > 0.95  # fossé le long du bord = doublon
        assert ga.suit_contour(enclos, LineString([(50, 100), (50, 300)])) < 0.05  # fossé qui part de l'enclos

        # ensemble petit objet / très grande emprise : vue recadrée sur le petit (Veluwe 2026-11-30)
        g3 = gpd.GeoDataFrame({"Type": ["champ", "cellule"]},
                              geometry=[box(500_100, 6_700_100, 501_900, 6_700_900), box(500_490, 6_700_490, 500_510, 6_700_510)],
                              crs="EPSG:2154")
        v3 = t / "ens.gpkg"
        g3.to_file(v3, driver="GPKG")
        (t / "defs.json").write_text(json.dumps({"champ": "Grand parcellaire : FIELD SYSTEM 12"}), encoding="utf-8")
        ga.main([str(v3), "--champ", "Type", "--mnt", str(t / "dalles"), "--n", "1", "--fenetre", "100", "--out", str(t / "g3"),
                 "--definitions", str(t / "defs.json")])
        h3 = (t / "g3" / "index.html").read_text(encoding="utf-8")
        assert 'id="ensembles"' in h3 and "vue centrée sur le plus petit" in h3, "recadrage sur le petit objet attendu"
        assert h3.count('class="def"') == 1 and "Grand parcellaire : FIELD SYSTEM 12" in h3, "« i » de définition attendu sur la seule valeur définie"

        # références automatiques : la zone auditée est exclue
        zone = lambda zid: {"zone": f"r/{zid}", "zone_id": zid, "gpkg_courant": "e.gpkg",
                            "gpkg_entites": [{"fichier": "e.gpkg", "chemin": f"r/{zid}/e.gpkg", "couches": [{"nom": "motte", "n": 5}]}],
                            "raw": {"niveau1": {"MNT": {}}}}
        (t / "inventaire.json").write_text(json.dumps({"zones": [zone("35_a"), zone("44_b")]}), encoding="utf-8")
        assert [r["zone"] for r in ga.references_auto(str(t), {"motte"}, 2)["motte"]] == ["35_a", "44_b"]
        assert [r["zone"] for r in ga.references_auto(str(t), {"motte"}, 2, exclure="35_a")["motte"]] == ["44_b"]
    print("OK")


if __name__ == "__main__":
    main()
