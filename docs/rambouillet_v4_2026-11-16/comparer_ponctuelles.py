"""v2 (points/polygones d'origine) -> v3 (boîtes revues) : qu'est-ce qui a disparu, qu'est-ce qui a perdu ses attributs ?"""
import geopandas as gpd
import shapely

B = "D:/brouillons/rambouillet_gpkg_courant/sources/"
v1 = B + "rambouillet_entites_l93.gpkg"; v2 = B + "78_rambouillet_entites_l93_v2.gpkg"; v3 = B + "78_rambouillet_entites_l93_v3.gpkg"

# 1. v1 entièrement dans v2 ? (couches recalées : geom_origine = géométrie v1, jointure par id)
for c in ["parcellaire", "talus_fosse", "chemin_creux", "voie", "talus", "fosse"]:
    a, b = gpd.read_file(v1, layer=c), gpd.read_file(v2, layer=c)
    o = gpd.GeoSeries.from_wkt(b["geom_origine"]).values
    m = a.merge(b[["id"]].assign(o=o), on="id", how="left")
    d = max(x.hausdorff_distance(y) for x, y in zip(m.geometry, m.o))
    print(f"v1 {c:14s} {len(a)} -> geom_origine v2 : manquants {m.o.isna().sum()}, écart max {d:.4f} m, INTERP identiques {(a.INTERP.values == b.set_index('id').loc[a.id].INTERP.values).all()}")

# 2. charbonnières : 5 063 points v2 -> 5 055 boîtes + 5 doublons v3
pts = gpd.read_file(v2, layer="charbonniere"); bx = gpd.read_file(v3, layer="charbonniere"); dbl = gpd.read_file(v3, layer="charbonniere_doublons")
toutes = gpd.GeoDataFrame(geometry=list(bx.geometry) + list(dbl.geometry), crs=bx.crs)
j = gpd.sjoin(pts, toutes, predicate="within", how="left")
sans = pts[~pts.index.isin(j.dropna(subset=["index_right"]).index)]
print(f"\ncharbonnières : {len(pts)} points v2, {len(bx)}+{len(dbl)} boîtes v3 ; points dans AUCUNE boîte : {len(sans)}")
pb = j.dropna(subset=["index_right"]).groupby("index_right").size()
print(f"  boîtes contenant 0 point : {len(toutes) - len(pb)}, 1 point : {(pb == 1).sum()}, ≥2 points : {(pb >= 2).sum()}")
if len(sans):
    d = sans.geometry.apply(lambda p: toutes.distance(p).min())
    print(f"  points orphelins : distance à la boîte la plus proche {d.round(1).tolist()[:20]}")
    print(f"  INTERP des orphelins : {sans.INTERP.value_counts().to_dict()}")

# 3. dépressions : 662 polygones v2 -> 637 v3 (sans attributs)
a = gpd.read_file(v2, layer="circular_depression"); b = gpd.read_file(v3, layer="circular_depression")
iou = lambda x, y: x.intersection(y).area / x.union(y).area
apparie, sup = {}, []
for i, g in a.iterrows():
    c = b[b.intersects(g.geometry)]
    best = max(((iou(g.geometry, h), k) for k, h in c.geometry.items()), default=(0, None))
    (apparie.setdefault(best[1], []).append((i, best[0])) if best[0] >= 0.3 else sup.append(i))
ious = [x[1] for v in apparie.values() for x in v]
print(f"\ndépressions : {len(a)} v2 -> {len(b)} v3 ; appariées (IoU≥0,3) {len(ious)} (IoU médian {sorted(ious)[len(ious)//2]:.2f}, min {min(ious):.2f}), sans correspondant v3 {len(sup)}, v3 sans origine {len(b) - len(apparie)}")
print(f"  v3 couvrant ≥2 v2 : {sum(len(v) > 1 for v in apparie.values())}")
print(f"  type des v3 : {b.geom_type.value_counts().to_dict()} ; bords parallèles aux axes (boîtes) : {sum(abs(g.minimum_rotated_rectangle.area - g.envelope.area) < 1e-6 and abs(g.area - g.envelope.area) < 1e-6 for g in b.geometry)}/{len(b)}")
print(f"  INTERP des {len(sup)} v2 sans correspondant : {a.loc[sup].INTERP.value_counts().to_dict()}")

# 4. depression_pts_ignorer (1 148 polygones v3) <- circular_depression_pts (1 148 points v2)
p = gpd.read_file(v2, layer="circular_depression_pts"); q = gpd.read_file(v3, layer="depression_pts_ignorer")
k = gpd.sjoin(p, q, predicate="within", how="left")
print(f"\npts dépressions : {len(p)} points v2 -> {len(q)} polygones v3 ; points dans un polygone {k.index_right.notna().sum()}, polygones à 1 point {(k.groupby('index_right').size() == 1).sum()}")
print(f"  taille des polygones v3 : {q.geometry.apply(lambda g: round((g.area) ** 0.5, 1)).describe()[['min', '50%', 'max']].to_dict()} m (côté équivalent)")
