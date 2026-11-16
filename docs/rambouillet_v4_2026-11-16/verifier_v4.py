"""Contrôleur INDÉPENDANT de la v4 : chaque couche = sa source (géométries WKB + attributs), rien en trop ni en moins."""
import hashlib
import geopandas as gpd
import pyogrio
import shapely

B = "D:/brouillons/rambouillet_gpkg_courant/"
V2, V3, V4 = B + "sources/78_rambouillet_entites_l93_v2.gpkg", B + "sources/78_rambouillet_entites_l93_v3.gpkg", B + "78_rambouillet_entites_l93_v4.gpkg"
SOURCES = {n: (V2, n) for n, _ in pyogrio.list_layers(V2)}
SOURCES["charbonniere_pts"] = SOURCES.pop("charbonniere")
SOURCES["circular_depression_contours"] = SOURCES.pop("circular_depression")
SOURCES.update({n: (V3, n) for n, _ in pyogrio.list_layers(V3)})
pb = []
couches_v4 = {n for n, _ in pyogrio.list_layers(V4)}
if couches_v4 != set(SOURCES):
    pb.append(f"couches : en trop {couches_v4 - set(SOURCES)}, manquantes {set(SOURCES) - couches_v4}")
emp = lambda gdf: sorted(hashlib.sha1(shapely.normalize(g).wkb).hexdigest() for g in gdf.geometry)
for nom, (src, ns) in sorted(SOURCES.items()):
    a, b = gpd.read_file(src, layer=ns), gpd.read_file(V4, layer=nom)
    if a.crs != b.crs: pb.append(f"{nom} : CRS {b.crs} != {a.crs}")
    if emp(a) != emp(b): pb.append(f"{nom} : géométries différentes de {ns}")
    champs = [c for c in a.columns if c != "geometry"]
    if [c for c in b.columns if c not in ("geometry", "retenue_revue")] != champs: pb.append(f"{nom} : champs {list(b.columns)} != {champs}")
    elif not a[champs].astype(str).equals(b[champs].astype(str)): pb.append(f"{nom} : attributs différents")
    print(f"{nom:30s} {len(b):6d} = {src.split('_')[-1][:2]}:{ns}")
# retenue_revue recalculée autrement : centre du contour dans une boîte revue OU boîte dont le centre est dans le contour
c = gpd.read_file(V4, layer="circular_depression_contours"); bx = gpd.read_file(V3, layer="circular_depression")
alt = [bool(bx.contains(p.representative_point()).any() or p.contains(bx.centroid).any()) for p in c.geometry]
diff = sum(x != y for x, y in zip(alt, c.retenue_revue))
print(f"retenue_revue : {int(c.retenue_revue.sum())} vrai / {int((~c.retenue_revue).sum())} faux ; désaccords avec le critère alternatif (centres) : {diff}")
if diff: pb.append(f"retenue_revue : {diff} désaccord(s) avec le critère des centres — à examiner")
print("VERDICT :", "CONFORME" if not pb else "NON CONFORME\n  - " + "\n  - ".join(pb))
