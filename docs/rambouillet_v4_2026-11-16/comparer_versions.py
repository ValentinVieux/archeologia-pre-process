"""Compare les GPKG d'entités v1 / v2 / v3 de 78_rambouillet couche par couche (lecture seule)."""
import hashlib
import pyogrio
import geopandas as gpd

B = "D:/brouillons/rambouillet_gpkg_courant/sources/"
V = {"v1": B + "rambouillet_entites_l93.gpkg", "v2": B + "78_rambouillet_entites_l93_v2.gpkg",
     "v3": B + "78_rambouillet_entites_l93_v3.gpkg", "enclos": B + "78_rambouillet_enclos_emprises_v1.gpkg"}
H = lambda g: hashlib.sha1(g.wkb).hexdigest() if g is not None else None
data = {}
for v, f in V.items():
    print(f"\n=== {v} : {f.split('/')[-1]}")
    for nom, typ in pyogrio.list_layers(f):
        g = gpd.read_file(f, layer=nom)
        data[(v, nom)] = g
        champs = [c for c in g.columns if c != "geometry"]
        print(f"  {nom:28s} {len(g):6d} {typ!s:16s} crs={g.crs.to_epsg() if g.crs else None} champs={champs}")

def comparer(a, b, nom_a, nom_b=None):
    nom_b = nom_b or nom_a
    ga, gb = data.get((a, nom_a)), data.get((b, nom_b))
    if ga is None or gb is None:
        return
    ha, hb = set(map(H, ga.geometry)), set(map(H, gb.geometry))
    msg = f"  {a}:{nom_a} ({len(ga)}) vs {b}:{nom_b} ({len(gb)}) : géométries identiques {len(ha & hb)}, seulement {a} {len(ha - hb)}, seulement {b} {len(hb - ha)}"
    if "geom_origine" in gb.columns:
        ho = set(map(H, gpd.GeoSeries.from_wkt(gb["geom_origine"].dropna(), crs=gb.crs))) if gb["geom_origine"].dtype == object else set()
        msg += f" | {a} retrouvées dans geom_origine de {b} : {len(ha & ho)}/{len(ha)}"
    if "decision_humaine" in gb.columns:
        msg += f" | decision_humaine {gb['decision_humaine'].value_counts().to_dict()}"
    print(msg)

print("\n=== v1 -> v2 (même nom)")
for (v, n) in list(data):
    if v == "v1":
        comparer("v1", "v2", n)
print("\n=== v2 -> v3 (même nom ou renommage supposé)")
for n in ["charbonniere", "circular_depression"]:
    comparer("v2", "v3", n)
comparer("v2", "v3", "circular_depression_pts", "depression_pts_ignorer")
print("\n=== v1 -> v3")
for n in ["charbonniere", "circular_depression"]:
    comparer("v1", "v3", n)
