"""Compare des indices de visualisation sur des annotations (choix des indices d'un dataset) : pour chaque objet et
chaque indice, le CONTRASTE intérieur / anneau autour et la NETTETÉ du contour, chacun comparé à un TÉMOIN AU HASARD
(même forme posée ailleurs dans l'emprise des dalles, règle 2026-11-18 : on n'annonce que l'écart au témoin), plus
des planches de vignettes (une par indice, tous les objets) pour le jugement visuel.

Mesures (indice multibande : écarts standardisés de chaque bande combinés en norme / racine du nombre de bandes) :
  contraste = |moyenne intérieur - moyenne anneau| / écart-type de l'anneau ; intérieur = objet érodé de 1 m,
              anneau = de 2 m à max(10 m, 1/2 diamètre) autour de l'objet ;
  contour   = gradient moyen le long du contour / gradient moyen de l'anneau ;
  AUC       = probabilité que l'objet batte un de ses témoins (0,5 = l'indice ne distingue rien) — par classe.

Usage :
    .venv\\Scripts\\python.exe tools\\comparer_indices.py <annotations.gpkg> --couche <c> --champ <classe>
        --indice <nom>=<raster|vrt> [--indice ...] --out <dossier> [--temoins 5] [--seed 0] [--vignette 96]
Sorties : <out>/mesures.csv (objet x indice x témoin), <out>/synthese.json (AUC et médianes par indice x classe),
<out>/planche_<indice>.png (vignettes de tous les objets, contour tracé). Rasters lus à leur résolution native.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from rasterio import features
from rasterio.windows import from_bounds
from shapely import affinity
from shapely.geometry import box

NODATA = 255


def lire(src, geom, marge):
    """Fenêtre du raster autour de geom (+ marge m) -> (tableau bandes x h x w float, transform) ; None si hors raster."""
    x0, y0, x1, y1 = geom.bounds
    w = from_bounds(x0 - marge, y0 - marge, x1 + marge, y1 + marge, src.transform).round_offsets().round_lengths()
    a = src.read(window=w, boundless=True, fill_value=src.nodata if src.nodata is not None else NODATA).astype("float32")
    nd = src.nodata if src.nodata is not None else NODATA
    a[a == nd] = np.nan
    return a, src.window_transform(w)


def mesurer(src, geom, diam):
    """(contraste, contour) d'une forme sur un indice ; None si données insuffisantes."""
    r_anneau = max(10.0, diam / 2)
    a, tr = lire(src, geom, r_anneau + 2)
    h, w = a.shape[1:]
    m = lambda g: features.rasterize([(g, 1)], out_shape=(h, w), transform=tr, fill=0, all_touched=False).astype(bool) \
        if g is not None and not g.is_empty else np.zeros((h, w), bool)
    dedans = m(geom.buffer(-1.0)) if geom.buffer(-1.0).area > 4 else m(geom)
    anneau = m(geom.buffer(r_anneau)) & ~m(geom.buffer(2.0))
    bord = m(geom.boundary.buffer(abs(tr.a)))
    if dedans.sum() < 4 or anneau.sum() < 20 or np.isnan(a[:, dedans]).mean() > 0.2 or np.isnan(a[:, anneau]).mean() > 0.2:
        return None
    d = [(np.nanmean(b[dedans]) - np.nanmean(b[anneau])) / (np.nanstd(b[anneau]) + 1e-6) for b in a]
    contraste = float(np.linalg.norm(d) / np.sqrt(len(d)))
    g = [np.hypot(*np.gradient(np.nan_to_num(b, nan=np.nanmean(b)))) for b in a]
    contour = float(np.mean([gi[bord].mean() / (gi[anneau].mean() + 1e-6) for gi in g]))
    return contraste, contour


def emprise_donnees(chemin):
    """Union des emprises des dalles d'un VRT (un jeu de dalles clairsemé n'occupe qu'une petite part de son enveloppe :
    tirer les témoins dans l'enveloppe les mettrait hors données — constat 2026-11-24, 0 témoin pour les mottes)."""
    import re
    from shapely.ops import unary_union
    p = Path(chemin)
    if p.suffix.lower() != ".vrt":
        with rasterio.open(p) as r:
            return box(*r.bounds)
    sources = re.findall(r'<SourceFilename relativeToVRT="(\d)">([^<]+)</SourceFilename>', p.read_text(encoding="utf-8"))
    boites = []
    for rel, f in dict.fromkeys(sources):
        s = p.parent / f if rel == "1" else Path(f)
        if s.suffix.lower() == ".vrt":  # VRT de VRT (combinaison -separate) : emprise des dalles, pas de l'enveloppe
            boites.append(emprise_donnees(s))
            continue
        with rasterio.open(s) as r:
            boites.append(box(*r.bounds))
    return unary_union(boites)


def temoins(geom, emprise, autres, n, rng):
    """n copies de la forme posées au hasard DANS l'emprise des données, sans toucher une annotation."""
    out, essais = [], 0
    x0, y0, x1, y1 = emprise.bounds
    c = geom.centroid
    while len(out) < n and essais < 200 * n:
        essais += 1
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        g = affinity.translate(geom, x - c.x, y - c.y)
        if emprise.contains(g.buffer(30)) and not autres.intersects(g.buffer(10)):
            out.append(g)
    return out


def auc(objets, temoins_):
    o, t = np.asarray(objets)[:, None], np.asarray(temoins_)[None, :]
    return float(((o > t).mean() + 0.5 * (o == t).mean())) if o.size and t.size else float("nan")


def planche(src, objets, chemin, cote):
    """Vignettes (une par objet, contour en jaune) -> PNG ; affichage 3 bandes en couleur, 1 bande en gris."""
    import cv2
    vignettes = []
    for _, r in objets.iterrows():
        diam = 2 * np.sqrt(r.geometry.area / np.pi)
        a, tr = lire(src, r.geometry, max(20.0, diam))
        b = a[:3] if a.shape[0] >= 3 else a[:1].repeat(3, 0)
        if src.dtypes[0] != "uint8":  # MNT et autres flottants : étirement 2-98 % par vignette (affichage seulement)
            lo, hi = np.nanpercentile(b, [2, 98])
            b = (b - lo) / (hi - lo + 1e-6) * 255
        img = np.clip(np.nan_to_num(b, nan=0).transpose(1, 2, 0), 0, 255).astype(np.uint8)[:, :, ::-1].copy()
        ext = [np.array([~tr * xy for xy in p.exterior.coords], np.int32) for p in getattr(r.geometry, "geoms", [r.geometry])]
        cv2.polylines(img, ext, True, (0, 230, 255), 1)
        img = cv2.resize(img, (cote, cote), interpolation=cv2.INTER_AREA)
        cv2.putText(img, str(r["etiquette"]), (2, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (255, 255, 255), 1, cv2.LINE_AA)
        vignettes.append(img)
    col = 12
    vignettes += [np.zeros_like(vignettes[0])] * (-len(vignettes) % col)
    lignes = [np.hstack(vignettes[i:i + col]) for i in range(0, len(vignettes), col)]
    cv2.imwrite(str(chemin), np.vstack(lignes))


def mesurer_indice(nom, chemin, obj, autres, a, lignes) -> None:
    """Mesures objet x témoins d'un indice (ajoutées à `lignes`) + sa planche."""
    with rasterio.open(chemin) as src:
        emprise = emprise_donnees(chemin)
        rng = np.random.default_rng(a.seed)  # mêmes témoins pour tous les indices : comparaison appariée
        for i, r in obj.iterrows():
            diam = float(2 * np.sqrt(r.geometry.area / np.pi))
            v = mesurer(src, r.geometry, diam)
            tem = [mesurer(src, t, diam) for t in temoins(r.geometry, emprise, autres, a.temoins, rng)]
            lignes.append({"indice": nom, "objet": r["etiquette"], "classe": r[a.champ], "diam_m": round(diam, 1),
                           "contraste": v and v[0], "contour": v and v[1],
                           "temoins_contraste": [t[0] for t in tem if t], "temoins_contour": [t[1] for t in tem if t]})
        planche(src, obj, a.out / f"planche_{nom}.png", a.vignette)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("annotations", type=Path)
    ap.add_argument("--couche", required=True)
    ap.add_argument("--champ", required=True, help="champ de classe")
    ap.add_argument("--indice", action="append", required=True, metavar="NOM=RASTER")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--temoins", type=int, default=5)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--vignette", type=int, default=96)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    obj = gpd.read_file(a.annotations, layer=a.couche).reset_index(drop=True)
    obj["etiquette"] = [f"{c[0].upper()}{i}" for i, c in enumerate(obj[a.champ])]
    autres = obj.geometry.union_all()
    indices = dict(i.split("=", 1) for i in a.indice)
    lignes, synthese = [], {}
    for k, (nom, chemin) in enumerate(indices.items(), 1):
        # CACHE (2026-11-25) : mesures + planche d'un indice réutilisées tant que raster, annotations et réglages sont
        # les mêmes -> ajouter une variante ne recalcule que la variante (ne jamais vider --out pour relancer)
        cle = hashlib.sha1("|".join(map(str, [Path(chemin).resolve(), Path(chemin).stat().st_mtime_ns, a.annotations.resolve(),
                                               a.annotations.stat().st_mtime_ns, a.couche, a.champ, a.temoins, a.seed, a.vignette]))
                           .encode()).hexdigest()[:16]
        cache = a.out / f"cache_{nom}_{cle}.json"
        if cache.exists() and (a.out / f"planche_{nom}.png").exists():
            lignes += json.loads(cache.read_text(encoding="utf-8"))
            print(f"  {k}/{len(indices)} {nom} : cache", flush=True)
        else:
            avant = len(lignes)
            mesurer_indice(nom, chemin, obj, autres, a, lignes)
            cache.write_text(json.dumps(lignes[avant:], ensure_ascii=False), encoding="utf-8")
        for classe in sorted(obj[a.champ].unique()):
            L = [l for l in lignes if l["indice"] == nom and l["classe"] == classe and l["contraste"] is not None]
            synthese.setdefault(nom, {})[classe] = {
                "n": len(L),
                "auc_contraste": auc([l["contraste"] for l in L], [t for l in L for t in l["temoins_contraste"]]),
                "auc_contour": auc([l["contour"] for l in L], [t for l in L for t in l["temoins_contour"]]),
                "contraste_median": float(np.median([l["contraste"] for l in L])) if L else None,
                "temoin_contraste_median": float(np.median([t for l in L for t in l["temoins_contraste"]])) if L else None,
                "contour_median": float(np.median([l["contour"] for l in L])) if L else None,
            }
        print(f"  {k}/{len(indices)} {nom} : " + " | ".join(
            f"{c} AUC {s['auc_contraste']:.2f}/{s['auc_contour']:.2f}" for c, s in synthese[nom].items()), flush=True)
    import csv
    with open(a.out / "mesures.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(lignes[0]))
        w.writeheader()
        w.writerows(lignes)
    (a.out / "synthese.json").write_text(json.dumps(synthese, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Sorties : {a.out}")


if __name__ == "__main__":
    sys.exit(main())
