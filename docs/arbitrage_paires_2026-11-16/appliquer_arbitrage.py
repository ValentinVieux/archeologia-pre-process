"""Applique l'arbitrage des paires (corrections de Valentin dans arbitrage_paires.gpkg, 2026-11-16) sur des COPIES
des GPKG courants, en place via OGR (le reste du fichier n'est pas réécrit). Python de QGIS (osgeo.ogr).
  Rambouillet v4 -> v5 : charbonniere train:9644, train:10485 (P3), train:9851 (P4 ouest) déplacées vers
                         charbonniere_supprimees (champ motif).
  Vosges v3 -> v4      : charbonniere train:2003 (P1 est) translatée du déplacement fait par Valentin (2,8 m)."""
import shutil
from osgeo import ogr

B = "D:/brouillons/arbitrage_paires_2026-11/"
ARB = B + "arbitrage_paires.gpkg"
AUDIT = "G:/Mon Drive/Archeologia/Archeologia_Shared/model-training/ponctuelles/_audits/audit_final_2026-09-04/gt_paires_residuelles.gpkg"
MOTIF = "arbitrage_paire_2026-11-16"
ogr.UseExceptions()


def geom_par_uid(chemin, couche, uid):
    ds = ogr.Open(chemin); l = ds.GetLayerByName(couche); l.SetAttributeFilter(f"uid = '{uid}'")
    f = l.GetNextFeature(); return f.GetGeometryRef().Clone() if f else None


# --- Rambouillet
src, dst = B + "sources_drive/78_rambouillet_entites_l93_v4.gpkg", B + "78_rambouillet_entites_l93_v5.gpkg"
shutil.copyfile(src, dst)
ds = ogr.Open(dst, update=1)
l = ds.GetLayerByName("charbonniere")
sup = ds.CreateLayer("charbonniere_supprimees", l.GetSpatialRef(), l.GetGeomType())
defn = l.GetLayerDefn()
for i in range(defn.GetFieldCount()):
    sup.CreateField(defn.GetFieldDefn(i))
sup.CreateField(ogr.FieldDefn("motif", ogr.OFTString))
for uid in ["train:9644", "train:10485", "train:9851"]:
    l.SetAttributeFilter(f"uid = '{uid}'")
    f = l.GetNextFeature(); assert f, uid
    n = ogr.Feature(sup.GetLayerDefn())
    for i in range(defn.GetFieldCount()):
        n.SetField(defn.GetFieldDefn(i).GetName(), f.GetField(i))
    n.SetField("motif", MOTIF); n.SetGeometry(f.GetGeometryRef())
    sup.CreateFeature(n); l.DeleteFeature(f.GetFID())
    print("Rambouillet : supprimée", uid)
l.SetAttributeFilter(None)
ds = None

# --- Vosges
src, dst = B + "sources_drive/70_vosges_saonoises_entites_l93_v3.gpkg", B + "70_vosges_saonoises_entites_l93_v4.gpkg"
shutil.copyfile(src, dst)
avant = geom_par_uid(AUDIT, "paires_residuelles", "train:2003").Centroid()
apres = geom_par_uid(ARB, "annotations_70_vosges_saonoises", "train:2003").Centroid()
dx, dy = apres.GetX() - avant.GetX(), apres.GetY() - avant.GetY()
ds = ogr.Open(dst, update=1); l = ds.GetLayerByName("charbonniere"); l.SetAttributeFilter("uid = 'train:2003'")
f = l.GetNextFeature(); vieux = f.GetGeometryRef().GetGeometryRef(0)
anneau = ogr.Geometry(ogr.wkbLinearRing)
for i in range(vieux.GetPointCount()):
    anneau.AddPoint_2D(vieux.GetX(i) + dx, vieux.GetY(i) + dy)
g = ogr.Geometry(ogr.wkbPolygon); g.AddGeometry(anneau)
f.SetGeometry(g); l.SetFeature(f)
print(f"Vosges : train:2003 translatée de ({dx:.2f}, {dy:.2f}) m = {(dx * dx + dy * dy) ** 0.5:.2f} m")
ds = None
