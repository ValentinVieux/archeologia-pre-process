"""78_rambouillet_entites_l93_v4.gpkg = UNE version courante qui porte tout (décision utilisateur 2026-11-16).
v2 (17 couches : linéaires recalés + geom_origine, ponctuelles d'origine) + v3 (revue des ponctuelles, boîtes).
Conflits de noms : v2 charbonniere (points) -> charbonniere_pts ; v2 circular_depression (contours) ->
circular_depression_contours (+ retenue_revue = contour apparié à une boîte revue v3, IoU >= 0,3)."""
import sys
from pathlib import Path
import geopandas as gpd
import pyogrio

B = Path("D:/brouillons/rambouillet_gpkg_courant")
V2, V3 = B / "sources/78_rambouillet_entites_l93_v2.gpkg", B / "sources/78_rambouillet_entites_l93_v3.gpkg"
OUT = B / "78_rambouillet_entites_l93_v4.gpkg"
RENOMME_V2 = {"charbonniere": "charbonniere_pts", "circular_depression": "circular_depression_contours"}
IOU_MIN = 0.3

if OUT.exists():
    sys.exit(f"refus : {OUT} existe")
iou = lambda a, b: a.intersection(b).area / a.union(b).area
boites = gpd.read_file(V3, layer="circular_depression")
for nom, _ in pyogrio.list_layers(V2):
    g = gpd.read_file(V2, layer=nom)
    if nom == "circular_depression":
        # retenu = apparié à une boîte revue (IoU >= 0,3) OU contenu dans une boîte agrandie/fusionnée à la revue
        # (point représentatif dans la boîte : 4 cas, ids 195, 602, 631, 1288, vérifiés le 2026-11-16)
        g["retenue_revue"] = [any(iou(p, b) >= IOU_MIN or b.contains(p.representative_point())
                                  for b in boites.geometry[boites.intersects(p)]) for p in g.geometry]
    g.to_file(OUT, layer=RENOMME_V2.get(nom, nom), driver="GPKG")
for nom, _ in pyogrio.list_layers(V3):
    gpd.read_file(V3, layer=nom).to_file(OUT, layer=nom, driver="GPKG")
for nom, typ in pyogrio.list_layers(OUT):
    print(f"{nom:30s} {pyogrio.read_info(OUT, layer=nom)['features']:6d} {typ}")
