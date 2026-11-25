"""Construit le GPKG d'entités d'une zone (training/vecteurs) depuis sa livraison
auditée, piloté par un YAML de mapping (configs/vecteurs_<zone>.yaml).

Généralisation de build_fontainebleau_gpkg.py (règle de trois : Haye, Fontainebleau,
Rambouillet). Une couche par entité ; quand une entité existe en points ET dans une
autre géométrie, les points partent en couche `_pts`. Géométries invalides réparées
par make_valid (compte rapporté), attributs + type_source conservés, aucune
transformation de géométrie.

Format du YAML de mapping :
    gpkg_nom: <nom>.gpkg
    crs: 2154                      # CRS attendu des sources (contrôle strict)
    sources:
      <fichier.shp>:
        champ: <nom du champ de classe>
        valeurs: { "<valeur brute>": <entity_id>, ... }   # aliases.yaml fait foi
        exclure: ["<valeur ignorée>", ...]                # optionnel (ex. "Autre")
      <fichier2.shp>:
        entite: <entity_id>            # couche entière -> une entité (pas de champ)
        exploser: true                 # optionnel : multipolygone dissous -> une entité par
                                       # partie (les attributs décrivent le tout, pas les
                                       # parties : écartés, seul type_source est posé)

Usage :
    .venv\\Scripts\\python.exe tools\\build_zone_gpkg.py <mapping.yaml> <dossier_source> [--out <dossier>]
"""
import argparse
import sys
from collections import Counter
from pathlib import Path

import geopandas as gpd
import yaml
from shapely import make_valid


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mapping", help="configs/vecteurs_<zone>.yaml")
    p.add_argument("source", help="dossier de la livraison (copie locale)")
    p.add_argument("--out", default=None, help="dossier de sortie (défaut : source)")
    args = p.parse_args()

    cfg = yaml.safe_load(Path(args.mapping).read_text(encoding="utf-8"))
    source = Path(args.source)
    sortie = Path(args.out) if args.out else source
    sortie.mkdir(parents=True, exist_ok=True)
    gpkg = sortie / cfg["gpkg_nom"]
    if gpkg.exists():
        gpkg.unlink()  # reconstruit intégralement (sorties régénérables)

    # géométries par entité pour décider des suffixes _pts (conflit points/autre)
    geoms_par_entite = {}
    donnees = {}
    for fichier, spec in cfg["sources"].items():
        gdf = gpd.read_file(source / fichier)
        if gdf.crs is None or gdf.crs.to_epsg() != cfg["crs"]:
            sys.exit(f"{fichier} : CRS {gdf.crs} inattendu (EPSG:{cfg['crs']} requis)")
        if spec.get("exploser"):  # cas Verdun : couche_regroupee = 1 MultiPolygon de 731 905 cratères
            n0 = len(gdf)
            gdf = gdf[["geometry"]].explode(index_parts=False).reset_index(drop=True)
            print(f"  éclaté : {fichier} — {n0} entité(s) -> {len(gdf)} parties")
        if "entite" in spec:  # couche entière -> une entité (pas de champ de classe)
            donnees[fichier] = (gdf, spec)
            est_point = gdf.geom_type.iloc[0] in ("Point", "MultiPoint") if len(gdf) else False
            geoms_par_entite.setdefault(spec["entite"], set()).add(
                "point" if est_point else "autre")
            continue
        valeurs = set(gdf[spec["champ"]].dropna())
        exclues = set(spec.get("exclure", []))
        for v in exclues & valeurs:
            n = int((gdf[spec["champ"]] == v).sum())
            print(f"  exclu : {fichier}/{v} — {n} entité(s) (ignorée par l'audit)")
        inconnues = valeurs - set(spec["valeurs"]) - exclues
        if inconnues:
            sys.exit(f"{fichier} : valeurs non mappées {sorted(inconnues)} — "
                     "compléter le mapping (aliases.yaml fait foi) ou re-auditer")
        donnees[fichier] = (gdf, spec)
        est_point = gdf.geom_type.iloc[0] in ("Point", "MultiPoint") if len(gdf) else False
        for entite in list(spec["valeurs"].values()) + list((spec.get("reclasser") or {}).values()):
            geoms_par_entite.setdefault(entite, set()).add(
                "point" if est_point else "autre")

    total, reparees, nulles_ecartees = 0, 0, 0
    recap = Counter()
    details = {}
    couches_ecrites = set()
    for fichier, (gdf, spec) in donnees.items():
        est_point = gdf.geom_type.iloc[0] in ("Point", "MultiPoint") if len(gdf) else False
        # reclasser : {n° d'entité de la source (ordre de lecture, = fid de la galerie) : entite} — décision humaine
        # entité par entité (ré-audit Bretagne 2026-11-25 : « autres/divers » qui sont des enclos) ; type_source garde la
        # valeur livrée, le champ `reclasse` trace la décision
        reclasser = {int(k): v for k, v in (spec.get("reclasser") or {}).items()}
        if "entite" in spec:
            selections = [(Path(fichier).stem, spec["entite"], None)]
        else:
            selections = [(b, e, None) for b, e in spec["valeurs"].items()]
            selections += [(str(gdf.at[i, spec["champ"]]), e, i) for i, e in reclasser.items()]
        for brut, entite, idx in selections:
            if idx is not None:
                sel = gdf.loc[[idx]].copy()
                sel["reclasse"] = f"{brut} -> {entite}"
            else:
                sel = (gdf.copy() if "entite" in spec
                       else gdf[(gdf[spec["champ"]] == brut) & ~gdf.index.isin(list(reclasser))].copy())
                if reclasser:  # même schéma dans toutes les couches de la source (ajout d'un reclassé à une couche)
                    sel["reclasse"] = None
            n_nulles = int((sel.geometry.isna() | sel.geometry.is_empty).sum())
            if n_nulles:  # géométries vidées par l'édition (cas Haye parcellaire v2)
                sel = sel[sel.geometry.notna() & ~sel.geometry.is_empty]
                nulles_ecartees += n_nulles
                print(f"  attention : {fichier}/{brut} — {n_nulles} géométrie(s) "
                      "nulle(s) écartée(s)")
            if sel.empty:
                continue
            n_invalides = int((~sel.geometry.is_valid).sum())
            if n_invalides:
                sel["geometry"] = sel.geometry.apply(
                    lambda g: g if g.is_valid else make_valid(g))
                reparees += n_invalides
            sel["type_source"] = brut
            conflit = geoms_par_entite[entite] == {"point", "autre"}
            couche = f"{entite}_pts" if (est_point and conflit) else entite
            mode = "a" if couche in couches_ecrites else "w"
            sel.to_file(gpkg, layer=couche, driver="GPKG", mode=mode)
            couches_ecrites.add(couche)
            recap[couche] += len(sel)
            details.setdefault(couche, []).append(f"{brut} {len(sel)}" + (f" (reclassé n° {idx})" if idx is not None else ""))
            total += len(sel)

    # fossés qui doublent le contour d'un objet (même fossé tracé deux fois : limite de l'enclos + « fossé »,
    # ré-audit Bretagne 2026-11-25) -> champ double_contour = type de l'objet, vide sinon ; on n'écarte rien ici
    for fichier, (_, spec) in donnees.items():
        dc = spec.get("doubles_contour")
        if not dc or dc["couche"] not in couches_ecrites:
            continue
        f = gpd.read_file(gpkg, layer=dc["couche"])
        objets = [(o, gpd.read_file(gpkg, layer=o)) for o in dc["objets"] if o in couches_ecrites]
        val = []
        for g in f.geometry:
            trouve = ""
            for nom, og in objets:
                for cand in og.geometry[og.sindex.query(g.buffer(dc["tolerance_m"]))]:
                    bord = cand.boundary if cand.geom_type.endswith("Polygon") else cand
                    if g.length and g.intersection(bord.buffer(dc["tolerance_m"])).length / g.length > dc["seuil"]:
                        trouve = nom
                        break
                if trouve:
                    break
            val.append(trouve)
        f["double_contour"] = val
        f.to_file(gpkg, layer=dc["couche"], driver="GPKG", mode="w")
        print(f"  {dc['couche']} : {sum(bool(v) for v in val)} / {len(val)} doublent le contour d'un objet "
              f"({', '.join(f'{k} {val.count(k)}' for k in sorted(set(val) - {''}))})")

    for couche in sorted(recap):
        print(f"  {couche:26s} {recap[couche]:6d}  ({' + '.join(details[couche])})")
    print(f"\n{gpkg}  —  {len(recap)} couches, {total} entités, "
          f"{reparees} géométrie(s) réparée(s), {nulles_ecartees} nulle(s) écartée(s), "
          f"EPSG:{cfg['crs']}")
    print(f"Sorties : {gpkg}")


if __name__ == "__main__":
    main()
