"""Contrôleur indépendant (venv, geopandas) : nouvelles versions = anciennes, à l'exception EXACTE de l'arbitrage."""
import hashlib
import geopandas as gpd
import pyogrio
from shapely import affinity, normalize

B = "D:/brouillons/arbitrage_paires_2026-11/"
H = lambda g: hashlib.sha1(normalize(g).wkb).hexdigest()
pb = []


def comparer(ancien, nouveau, attendu):
    la, ln = {n for n, _ in pyogrio.list_layers(ancien)}, {n for n, _ in pyogrio.list_layers(nouveau)}
    if ln - la != set(attendu.get("nouvelles", [])) or la - ln:
        pb.append(f"{nouveau} : couches en plus {ln - la}, en moins {la - ln}")
    for c in sorted(la & ln):
        a, b = gpd.read_file(ancien, layer=c), gpd.read_file(nouveau, layer=c)
        fn = attendu.get(c)
        if fn:
            fn(a, b, c)
        elif sorted(map(H, a.geometry)) != sorted(map(H, b.geometry)) or not a.drop(columns="geometry").astype(str).equals(b.drop(columns="geometry").astype(str)):
            pb.append(f"{nouveau}:{c} modifiée alors qu'elle ne devait pas")
    print(f"{nouveau.split('/')[-1]} : {len(ln)} couches contrôlées")


SUP = ["train:9644", "train:10485", "train:9851"]
def ramb(a, b, c):
    if sorted(b.uid) != sorted(a.uid[~a.uid.isin(SUP)]): pb.append("Rambouillet charbonniere : uids inattendus")
    keep = a[~a.uid.isin(SUP)]
    if sorted(map(H, keep.geometry)) != sorted(map(H, b.geometry)): pb.append("Rambouillet charbonniere : géométries restantes modifiées")
    s = gpd.read_file(B + "78_rambouillet_entites_l93_v5.gpkg", layer="charbonniere_supprimees")
    if sorted(s.uid) != sorted(SUP) or set(s.motif) != {"arbitrage_paire_2026-11-16"}: pb.append("charbonniere_supprimees incorrecte")
    if sorted(map(H, s.geometry)) != sorted(map(H, a[a.uid.isin(SUP)].geometry)): pb.append("géométries supprimées non conservées")
    print(f"  charbonniere {len(a)} -> {len(b)} ; supprimées {list(s.uid)}")

def vosges(a, b, c):
    if sorted(a.uid) != sorted(b.uid): pb.append("Vosges charbonniere : uids changés")
    a2, b2 = a.set_index("uid"), b.set_index("uid")
    autres = [u for u in a2.index if u != "train:2003"]
    if sorted(map(H, a2.loc[autres].geometry)) != sorted(map(H, b2.loc[autres].geometry)): pb.append("Vosges : autres charbonnières modifiées")
    ga, gb = a2.loc["train:2003"].geometry, b2.loc["train:2003"].geometry
    dx, dy = gb.centroid.x - ga.centroid.x, gb.centroid.y - ga.centroid.y
    if not affinity.translate(ga, dx, dy).equals_exact(gb, 1e-6): pb.append("Vosges train:2003 : pas une simple translation")
    edit = gpd.read_file(B + "arbitrage_paires.gpkg", layer="annotations_70_vosges_saonoises").set_index("uid").loc["train:2003"].geometry
    audit = gpd.read_file("G:/Mon Drive/Archeologia/Archeologia_Shared/model-training/ponctuelles/_audits/audit_final_2026-09-04/gt_paires_residuelles.gpkg").set_index("uid").loc["train:2003"].geometry
    ex, ey = edit.centroid.x - audit.centroid.x, edit.centroid.y - audit.centroid.y
    if abs(dx - ex) > 0.01 or abs(dy - ey) > 0.01: pb.append("Vosges : translation différente de l'édition de Valentin")
    print(f"  train:2003 translatée de ({dx:.2f}, {dy:.2f}) m, édition QGIS ({ex:.2f}, {ey:.2f}) m, aire {ga.area:.1f} -> {gb.area:.1f} m²")

comparer(B + "sources_drive/78_rambouillet_entites_l93_v4.gpkg", B + "78_rambouillet_entites_l93_v5.gpkg", {"charbonniere": ramb, "nouvelles": ["charbonniere_supprimees"]})
comparer(B + "sources_drive/70_vosges_saonoises_entites_l93_v3.gpkg", B + "70_vosges_saonoises_entites_l93_v4.gpkg", {"charbonniere": vosges})
print("VERDICT :", "CONFORME" if not pb else "NON CONFORME\n  - " + "\n  - ".join(pb))
