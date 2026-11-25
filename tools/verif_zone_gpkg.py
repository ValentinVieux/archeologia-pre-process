"""Vérification générique d'un GPKG d'entités contre sa livraison (mapping YAML).

Usage : python verif_zone_gpkg.py <mapping.yaml> <dossier_source> <gpkg>
"""
import argparse
import sys
from pathlib import Path

import geopandas as gpd
import pyogrio
import yaml

_ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
_ap.add_argument("mapping", help="configs/vecteurs_<zone>.yaml (mapping de la livraison)")
_ap.add_argument("source", help="dossier de la livraison auditée")
_ap.add_argument("gpkg", help="GPKG d'entités produit par build_zone_gpkg")
_a = _ap.parse_args()
mapping, source, gpkg = Path(_a.mapping), Path(_a.source), Path(_a.gpkg)
cfg = yaml.safe_load(mapping.read_text(encoding="utf-8"))

sources = {}
geoms_par_entite = {}
for fichier, spec in cfg["sources"].items():
    gdf = gpd.read_file(source / fichier)
    if spec.get("exploser"):  # recompte indépendant des parties (multipolygone dissous)
        gdf = gdf[["geometry"]].explode(index_parts=False).reset_index(drop=True)
    sources[fichier] = gdf
    est_point = gdf.geom_type.dropna().iloc[0] in ("Point", "MultiPoint")
    entites = ([spec["entite"]] if "entite" in spec
               else list(spec["valeurs"].values()) + list((spec.get("reclasser") or {}).values()))
    for entite in entites:
        geoms_par_entite.setdefault(entite, set()).add("point" if est_point else "autre")

attendu = {}  # couche -> [(fichier, valeur, n_attendu_hors_nulles)]
for fichier, spec in cfg["sources"].items():
    gdf = sources[fichier]
    est_point = gdf.geom_type.dropna().iloc[0] in ("Point", "MultiPoint")
    if "entite" in spec:  # couche entière -> type_source = nom de fichier (stem)
        paires = [(Path(fichier).stem, spec["entite"], gdf)]
    else:
        recl = {int(k): e for k, e in (spec.get("reclasser") or {}).items()}
        paires = [(brut, entite, gdf[(gdf[spec["champ"]] == brut) & ~gdf.index.isin(list(recl))])
                  for brut, entite in spec["valeurs"].items()]
        paires += [(str(gdf.at[i, spec["champ"]]), e, gdf.loc[[i]]) for i, e in recl.items()]
    for brut, entite, sel in paires:
        n = int((sel.geometry.notna() & ~sel.geometry.is_empty).sum())
        if n == 0:
            continue
        conflit = geoms_par_entite[entite] == {"point", "autre"}
        couche = f"{entite}_pts" if (est_point and conflit) else entite
        attendu.setdefault(couche, []).append((fichier, brut, n))

couches_gpkg = {nom for nom, _ in pyogrio.list_layers(gpkg)}
assert couches_gpkg == set(attendu), f"couches divergentes : {couches_gpkg ^ set(attendu)}"

total = 0
for couche, entrees in sorted(attendu.items()):
    d = gpd.read_file(gpkg, layer=couche)
    n_attendu = sum(n for _, _, n in entrees)
    assert len(d) == n_attendu, f"{couche} : {len(d)} vs {n_attendu} attendus"
    assert d.crs.to_epsg() == cfg["crs"], f"{couche} : CRS {d.crs}"
    assert d.geometry.notna().all() and d.geometry.is_valid.all(), f"{couche} : géom"
    assert set(d["type_source"]) == {b for _, b, _ in entrees}, f"{couche} : type_source"
    if "reclasse" in d.columns:  # chaque reclassement de la config est dans la bonne couche, géométrie identique
        for fichier, spec_f in cfg["sources"].items():
            for i, e in (spec_f.get("reclasser") or {}).items():
                if e == couche:
                    g0 = sources[fichier].geometry[int(i)]
                    assert any(g0.equals(g) for g in d[d["reclasse"].notna()].geometry), f"reclassé n° {i} absent de {couche}"
    for fichier, brut, _ in entrees:  # 1re géométrie valide retrouvée à l'identique
        src = sources[fichier]
        spec_f = cfg["sources"][fichier]
        masque = (src.geometry.notna() & ~src.geometry.is_empty
                  & src.geometry.is_valid)
        if "champ" in spec_f:
            if spec_f["valeurs"].get(brut) not in (couche, couche.removesuffix("_pts")):
                continue  # entrée venue d'un reclassement : contrôlée par le bloc `reclasse` ci-dessous
            recl = [int(k) for k in (spec_f.get("reclasser") or {})]
            masque &= (src[spec_f["champ"]] == brut) & ~src.index.isin(recl)
        cand = src[masque]
        if cand.empty:
            continue
        g0 = cand.geometry.iloc[0]
        sel = d[d["type_source"] == brut]
        assert any(g0.equals(g) for g in sel.geometry.iloc[:3000]), \
            f"{couche}/{brut} : géométrie source introuvable"
    total += len(d)

# double_contour : recalcul INDÉPENDANT (mesure par échantillonnage de points le long du fossé, pas par intersection)
for spec in cfg["sources"].values():
    dc = spec.get("doubles_contour")
    if not dc:
        continue
    f = gpd.read_file(gpkg, layer=dc["couche"])
    assert "double_contour" in f.columns, f"{dc['couche']} : champ double_contour absent"
    objets = {o: gpd.read_file(gpkg, layer=o) for o in dc["objets"] if o in couches_gpkg}
    assert set(f["double_contour"].fillna("")) <= set(objets) | {""}, "double_contour : valeur hors des objets"
    ecarts = 0
    for g, v in zip(f.geometry, f["double_contour"].fillna("")):
        pts = [g.interpolate(t, normalized=True) for t in [i / 49 for i in range(50)]]
        suit = set()
        for nom, og in objets.items():
            bords = [c.boundary if c.geom_type.endswith("Polygon") else c
                     for c in og.geometry[og.sindex.query(g.buffer(dc["tolerance_m"]))]]
            if any(sum(b.distance(p) <= dc["tolerance_m"] for p in pts) / len(pts) > dc["seuil"] for b in bords):
                suit.add(nom)
        ecarts += (v not in suit) if v else bool(suit)
    assert ecarts <= max(1, len(f) // 50), f"double_contour : {ecarts} fossés en désaccord avec le recalcul"
    print(f"  double_contour : {int((f['double_contour'].fillna('') != '').sum())} / {len(f)}, recalcul indépendant "
          f"({ecarts} cas limite)")

print(f"vérification GPKG : CONFORME — {len(attendu)} couches, {total} entités, "
      f"EPSG:{cfg['crs']}")
