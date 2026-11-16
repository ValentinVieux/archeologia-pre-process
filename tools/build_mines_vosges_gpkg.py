"""Construit raw/67_68_mines_points_l93.gpkg (zone grand_est/67_68_mines_massif_vosges) depuis les
3 tableaux Excel 97 livrés le 2026-11-06 : inventaire de sites miniers des Vosges/Alsace (fiches papier
des années 1990, SRA Alsace).

Piège de la livraison : la colonne s'appelle X(L2E) mais les lignes MÉLANGENT deux systèmes. Le X est
quasi identique, seul le Y les distingue (vérifié sur Sainte-Marie-aux-Mines, pyproj 2026-11-16) :
  Y_Moyen_M dans [1,0 ; 1,2] Mm  -> Lambert I carto       (EPSG:27571)
  Y_Moyen_M dans [2,0 ; 2,6] Mm  -> Lambert II étendu     (EPSG:27572)
Toute autre valeur = aberrante, écartée. Après conversion en EPSG:2154, un point hors de l'emprise
Vosges/Alsace (lon 6,3-8,4, lat 47,4-49,2) est écarté aussi. Chaque ligne écartée va dans la couche
non spatiale `ecartees` (table, n° de ligne, motif, X/Y bruts) ; les lignes sans coordonnées sont comptées.

Couches : sites_miniers, sous_sites, installations_surface (attributs livrés tels quels + `ligne`
= n° de ligne du tableau, `crs_source`). Lecture des .xls par ogr2ogr (pilote XLS de GDAL/OSGeo4W).

Usage :
    .venv\\Scripts\\python.exe tools\\build_mines_vosges_gpkg.py <dossier raw> <sortie.gpkg>
"""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

import geopandas as gpd
import pandas as pd
from pyproj import Transformer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mosaique_mnt import gdal_exe  # noqa: E402

TABLES = {  # couche -> (fichier livré, feuille)
    "sites_miniers": ("Données_Mines.xls", "Inventaire_68_Sites-Miniers"),
    "sous_sites": ("Données_InventaireSousSites.xls", "Inventaire_ssSites"),
    "installations_surface": ("Données_InstallationsSurface.xls", "Feuil1"),  # Feuil3 = liste de colonnes
}
EMPRISE = (6.3, 47.4, 8.4, 49.2)  # lon/lat min-max, Vosges + Alsace
# Corrections SUPPOSÉES de lignes écartées, à juger par l'utilisateur : couche `hypotheses` à part, la ligne
# reste écartée de sa couche tant qu'il n'a pas tranché. (couche, n° de ligne Excel) -> (Y_Moyen_M supposé, motif)
HYPOTHESES = {
    ("sous_sites", 6): (2381339.12, "Y livré 2181339.12 (Suisse) : faute de frappe supposée 2181 -> 2381"),
}
VERS_L93 = {e: Transformer.from_crs(e, 2154, always_xy=True) for e in (27571, 27572)}
VERS_WGS = {e: Transformer.from_crs(e, 4326, always_xy=True) for e in (27571, 27572)}


def nombre(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s.astype(str).str.replace(",", ".").str.replace(" ", ""), errors="coerce")


def crs_par_y(y: float):
    if 1.0e6 <= y <= 1.2e6:
        return 27571
    if 2.0e6 <= y <= 2.6e6:
        return 27572
    return None


def lire(xls: Path, feuille: str, tmp: Path) -> pd.DataFrame:
    csv = tmp / f"{feuille}.csv"
    subprocess.run([gdal_exe("ogr2ogr"), "-f", "CSV", str(csv), str(xls), feuille], check=True)
    df = pd.read_csv(csv, dtype=str, encoding="utf-8")
    df.columns = [c.strip() for c in df.columns]
    return df


def convertir(df: pd.DataFrame, couche: str):
    """-> (GeoDataFrame des points localisés en 2154, lignes écartées, nb sans coordonnées)."""
    x, y = nombre(df["X_Moyen_M"]), nombre(df["Y_Moyen_M"])
    pts, garde, ecart, sans = [], [], [], 0
    for i in df.index:
        if pd.isna(x[i]) or pd.isna(y[i]):
            sans += 1
            continue
        e = crs_par_y(y[i])
        motif = None
        if e is None:
            motif = "Y hors des plages Lambert I carto / Lambert II étendu"
        else:
            lon, lat = VERS_WGS[e].transform(x[i], y[i])
            if not (EMPRISE[0] <= lon <= EMPRISE[2] and EMPRISE[1] <= lat <= EMPRISE[3]):
                motif = f"hors emprise Vosges/Alsace après conversion depuis EPSG:{e} ({lon:.3f}, {lat:.3f})"
        if motif:
            ecart.append({"table": couche, "ligne": int(i) + 2, "motif": motif,
                          "X_Moyen_M": df.at[i, "X_Moyen_M"], "Y_Moyen_M": df.at[i, "Y_Moyen_M"]})
            continue
        pts.append(VERS_L93[e].transform(x[i], y[i]))
        garde.append(i)
    out = df.loc[garde].copy()
    out.insert(0, "ligne", [int(i) + 2 for i in garde])  # n° de ligne Excel (en-tête = 1)
    out["crs_source"] = [f"EPSG:{crs_par_y(y[i])}" for i in garde]
    g = gpd.GeoDataFrame(out, geometry=gpd.points_from_xy([p[0] for p in pts], [p[1] for p in pts]), crs="EPSG:2154")
    return g, ecart, sans


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("raw", type=Path, help="dossier raw/ de la zone (les 3 .xls livrés)")
    ap.add_argument("sortie", type=Path, help="GPKG à produire (refus s'il existe)")
    a = ap.parse_args()
    if a.sortie.exists():
        sys.exit(f"refus : {a.sortie} existe déjà")
    ecartees, hypos = [], []
    with tempfile.TemporaryDirectory() as t:
        for couche, (fichier, feuille) in TABLES.items():
            df = lire(a.raw / fichier, feuille, Path(t))
            for (c, ligne), (y_suppose, motif) in HYPOTHESES.items():
                if c == couche:
                    h = df.loc[[ligne - 2]].copy()
                    h["Y_Moyen_M"] = str(y_suppose)
                    gh, eh, _ = convertir(h, couche)
                    assert len(gh) == 1 and not eh, f"hypothèse {c} ligne {ligne} toujours hors emprise"
                    gh["ligne"], gh["hypothese"] = ligne, motif
                    hypos.append(gh)
            g, ecart, sans = convertir(df, couche)
            assert len(g) + len(ecart) + sans == len(df), "comptes incohérents"
            g.to_file(a.sortie, layer=couche, driver="GPKG")
            ecartees += ecart
            par = g["crs_source"].value_counts().to_dict()
            print(f"{couche:22s} {len(df):5d} lignes : {len(g)} points {par}, {len(ecart)} écartées, {sans} sans coordonnées")
    pd.DataFrame(ecartees, columns=["table", "ligne", "motif", "X_Moyen_M", "Y_Moyen_M"]).pipe(
        lambda d: gpd.GeoDataFrame(d, geometry=[None] * len(d), crs="EPSG:2154")).to_file(a.sortie, layer="ecartees", driver="GPKG")
    if hypos:
        gpd.GeoDataFrame(pd.concat(hypos, ignore_index=True), crs="EPSG:2154").to_file(a.sortie, layer="hypotheses", driver="GPKG")
        print(f"hypotheses             {len(hypos)} point(s) à juger (corrections supposées, hors des couches)")
    for e in ecartees:
        print(f"  écartée : {e['table']} ligne {e['ligne']} — {e['motif']} (X={e['X_Moyen_M']}, Y={e['Y_Moyen_M']})")
    print(f"écrit {a.sortie}")


def _demo() -> None:
    """Auto-contrôle : Sainte-Marie-aux-Mines tombe au même endroit depuis les deux systèmes."""
    ref = Transformer.from_crs(4326, 2154, always_xy=True).transform(7.18, 48.245)
    for e in (27571, 27572):
        xy = Transformer.from_crs(4326, e, always_xy=True).transform(7.18, 48.245)
        assert crs_par_y(xy[1]) == e
        l93 = VERS_L93[e].transform(*xy)
        assert abs(l93[0] - ref[0]) < 1 and abs(l93[1] - ref[1]) < 1, (e, l93, ref)
    assert crs_par_y(54034020.0) is None and crs_par_y(324680.0) is None


if __name__ == "__main__":
    _demo()
    main()
