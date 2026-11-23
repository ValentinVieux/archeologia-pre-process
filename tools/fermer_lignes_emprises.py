"""Fermeture automatique de labellisations LIGNES en emprises pleines.

Semantique : une labellisation = UNE emprise = union remplie de toutes ses cellules
(murs mitoyens absorbes — jonctions en T ecartees de l'anneau). Methodes en cascade :
polygonisation directe -> chainage par extremites (ponts droits, trace preserve) ->
fermeture morphologique a d croissant. Etages de sortie (banc de perforation sur les
anneaux fermes, IoU 0,998 a ponts <= 10 %) : part_ponts <= 10 % = auto ; 10-30 % =
a_verifier ; sinon / infermable / aire hors bornes = a_arbitrer (humain).

CRS : celui de la 1re couche, PROJETÉ en mètres exigé (L93 en France, CRS natif
à l'étranger, règle 2026-11-16) ; les autres couches y sont reprojetées.

Usage : python tools/fermer_lignes_emprises.py <lignes.gpkg> <sortie.gpkg>
        [--couches enclos enceinte] [--aire-min 50] [--aire-max 25000] [--objets-multiples]
--objets-multiples (2026-11-18, tumulus/mottes) : l'archéologue trace parfois plusieurs buttes d'un seul trait ou dans
une seule entité -> chaque brin fermé = un objet, puis coupure aux étranglements (col <= 80 % de la largeur du plus
petit morceau). Auto-contrôle : python tools/fermer_lignes_emprises.py --demo
"""
import collections
import glob
import sys
from pathlib import Path

import geopandas as gpd
from shapely import make_valid
from shapely.geometry import Polygon
from shapely.ops import polygonize, unary_union

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from slice_zone import exiger_crs_metrique  # noqa: E402


def polygones_de(geom):
    """Extraction recursive des Polygon d'une geometrie quelconque."""
    if geom is None or geom.is_empty:
        return []
    if geom.geom_type == "Polygon":
        return [geom]
    if hasattr(geom, "geoms"):
        out = []
        for g in geom.geoms:
            out.extend(polygones_de(g))
        return out
    return []


def emprise_union(geoms):
    propres = [make_valid(g) for g in geoms]
    pleines = [make_valid(Polygon(p.exterior)) for p in polygones_de(unary_union(propres)) if p.exterior]
    return unary_union(pleines) if pleines else None


def fermer_chainage(geom, pont_max=60.0, eps_t=1.0):
    """Chainage par extremites : ponts droits entre brins, murs internes ecartes.

    Un brin dont une extremite touche un AUTRE brin (jonction en T, < eps_t) est un
    mur interne : exclu de l'anneau, il sera absorbe par l'union des cellules.
    Retourne l'emprise ou None.
    """
    from shapely.geometry import LineString
    from shapely.ops import linemerge

    u = unary_union(geom)
    try:
        fusion = linemerge(u)
    except ValueError:
        fusion = u
    brins = [l for l in (fusion.geoms if hasattr(fusion, "geoms") else [fusion])
             if l.geom_type == "LineString" and l.length > 0]
    if not brins:
        return None
    if len(brins) > 40:
        return None  # trace pathologique : le chainage O(n^3) exploserait, repli morpho
    anneau, murs = [], []
    for b in brins:
        p0, p1 = Point(b.coords[0]), Point(b.coords[-1])
        autres = [o for o in brins if o is not b]
        en_t = autres and (min(o.distance(p0) for o in autres) < eps_t
                           or min(o.distance(p1) for o in autres) < eps_t)
        (murs if en_t and len(brins) > 1 else anneau).append(b)
    if not anneau:
        anneau, murs = murs, []
    ponts = []
    travail = list(anneau)
    while len(travail) > 1:
        # paire d'extremites la plus proche entre brins differents
        meilleur = None
        for i in range(len(travail)):
            for j in range(i + 1, len(travail)):
                for ci in (travail[i].coords[0], travail[i].coords[-1]):
                    for cj in (travail[j].coords[0], travail[j].coords[-1]):
                        dist = Point(ci).distance(Point(cj))
                        if meilleur is None or dist < meilleur[0]:
                            meilleur = (dist, i, j, ci, cj)
        dist, i, j, ci, cj = meilleur
        if dist > pont_max:
            return None
        ponts.append(LineString([ci, cj]))
        fusionne = linemerge(unary_union([travail[i], travail[j], ponts[-1]]))
        nouveaux = [l for l in (fusionne.geoms if hasattr(fusionne, "geoms") else [fusionne])]
        avant = len(travail)
        travail = [t for k, t in enumerate(travail) if k not in (i, j)] + nouveaux
        if len(travail) >= avant:
            return None  # la fusion ne reduit pas (geometrie degeneree) : repli morpho
    dernier = travail[0]
    p0, p1 = Point(dernier.coords[0]), Point(dernier.coords[-1])
    if p0.distance(p1) > pont_max:
        return None
    ferme = unary_union([dernier, LineString([dernier.coords[0], dernier.coords[-1]])] + murs)
    faces = list(polygonize(make_valid(ferme)))
    if not faces:
        return None
    return emprise_union(faces)


from shapely.geometry import Point  # noqa: E402  (utilise par fermer_chainage)


def fermer(geom, rayons=(2, 5, 10, 15, 20)):
    """(emprise, methode, d). Directe -> chainage -> morpho."""
    faces = list(polygonize(unary_union(geom)))
    if faces:
        return emprise_union(faces), "directe", 0
    emp = fermer_chainage(geom)
    if emp is not None and not emp.is_empty:
        return emp, "chainage", 0
    for d in rayons:
        gonfle = unary_union(geom).buffer(d, join_style=1)
        interieurs = [Polygon(t) for p in polygones_de(gonfle) for t in p.interiors]
        if interieurs:
            # interieur(s) de l'anneau gonfle + re-degonflage du tout = emprise
            emp = unary_union(interieurs + polygones_de(gonfle)).buffer(-d, join_style=1)
            emp = emprise_union(polygones_de(emp))
            if emp is not None and not emp.is_empty:
                return emp, "morpho", d
    return None, "echec", None


def _rayon_inscrit(p):
    from shapely.ops import polylabel
    return polylabel(p, tolerance=0.1).distance(p.exterior)


def separer_etranglements(p, ratio=0.8, pas=0.25, r_min=3.0):
    """Objets ponctuels tracés d'un seul trait (chapelet de tumulus) : érosion croissante jusqu'à ce que le polygone
    se coupe en morceaux dont chacun est nettement plus large que l'étranglement (demi-largeur du col <= ratio x
    rayon du plus petit morceau, morceaux de rayon >= r_min) ; chaque morceau = son noyau re-dilaté, recoupé par le
    polygone (le col est partagé au plus proche). Récursif (chapelet de 3+). Un ovale sans col n'est jamais coupé."""
    rmax = _rayon_inscrit(p)
    e = pas
    while e < rmax:
        noyaux = [c for c in polygones_de(p.buffer(-e, join_style=1)) if c.area > 0.5]
        if len(noyaux) >= 2:
            rayons = [e + _rayon_inscrit(c) for c in noyaux]
            if min(rayons) >= r_min and e <= ratio * min(rayons):
                # coupe DROITE (demande utilisateur 2026-11-23) : la corde la plus courte du col entre les deux noyaux
                # les plus proches ; chaque moitié est re-examinée (chapelet de 3+)
                a, b = min(((x, y) for i, x in enumerate(noyaux) for y in noyaux[i + 1:]), key=lambda xy: xy[0].distance(xy[1]))
                corde = _corde_du_col(p, a, b)
                if corde is not None:
                    from shapely.ops import split
                    morceaux = [q for q in polygones_de(split(p, corde)) if q.area > 1]
                    if len(morceaux) >= 2:
                        return [s for m in morceaux for s in separer_etranglements(m, ratio, pas, r_min)]
        e += pas
    return [p]


def _corde_du_col(p, a, b, n_pos=29, angles=range(-40, 41, 5)):
    """Segment droit le plus court qui traverse `p` de bord à bord en séparant les noyaux `a` et `b` : positions
    réparties entre leurs centres, orientations jusqu'à ±40° de la perpendiculaire à l'axe. Prolongé de 5 cm de
    chaque côté pour que split() coupe franchement. None si aucune corde ne sépare a et b."""
    import math
    from shapely.geometry import LineString
    from shapely.ops import split
    ca, cb = a.centroid, b.centroid
    ax, ay = cb.x - ca.x, cb.y - ca.y
    L = math.hypot(ax, ay) or 1.0
    ux, uy = ax / L, ay / L
    grand = 4 * math.sqrt(p.area) + L
    meilleure = None
    for k in range(1, n_pos):
        t = k / n_pos
        mx, my = ca.x + t * ax, ca.y + t * ay
        for deg in angles:
            r = math.radians(deg)
            dx, dy = -uy * math.cos(r) - ux * math.sin(r), ux * math.cos(r) - uy * math.sin(r)  # perpendiculaire tournée
            ligne = LineString([(mx - grand * dx, my - grand * dy), (mx + grand * dx, my + grand * dy)])
            inter = ligne.intersection(p)
            segs = [s for s in (inter.geoms if hasattr(inter, "geoms") else [inter]) if s.geom_type == "LineString"]
            if not segs:
                continue
            s = min(segs, key=lambda s: s.distance(Point(mx, my)))
            if meilleure is not None and s.length >= meilleure.length:
                continue
            (x0, y0), (x1, y1) = s.coords[0], s.coords[-1]
            n = s.length or 1.0
            ex, ey = (x1 - x0) / n * 0.05, (y1 - y0) / n * 0.05
            s = LineString([(x0 - ex, y0 - ey), (x1 + ex, y1 + ey)])
            parts = polygones_de(split(p, s))
            if len(parts) >= 2 and not any(q.intersects(a.representative_point()) and q.intersects(b.representative_point()) for q in parts):
                meilleure = s
    return meilleure


def fermer_objets(geom, ecart_max=8.0):
    """Une labellisation peut porter PLUSIEURS objets (buttes) : chaque brin qui se referme sur lui-même (extrémités
    < max(ecart_max, 10 % de sa longueur)) devient son propre polygone, les brins ouverts restants passent par
    fermer() ensemble ; puis chaque polygone est coupé à ses étranglements. -> [(polygone, methode)]."""
    from shapely.geometry import LineString
    brins = [l for l in (geom.geoms if hasattr(geom, "geoms") else [geom]) if l.length > 0]
    out, ouverts = [], []
    for b in brins:
        c = list(b.coords)
        if len(c) >= 4 and Point(c[0]).distance(Point(c[-1])) <= max(ecart_max, 0.1 * b.length):
            out += [(q, "brin_ferme", 0.0) for q in polygones_de(make_valid(Polygon(c)))]
        else:
            ouverts.append(b)
    if ouverts:
        emp, methode, _ = fermer(unary_union(ouverts) if len(ouverts) > 1 else ouverts[0])
        if emp is not None and not emp.is_empty:
            lg = sum(b.length for b in ouverts)
            pp = 0.0 if methode == "directe" else max(0.0, 1.0 - min(1.0, lg / sum(q.exterior.length for q in polygones_de(emp))))
            out += [(q, methode, pp) for q in polygones_de(emp)]
    # un contour DANS un autre de la même labellisation = détail du même objet (plateforme sommitale d'une motte,
    # motte 13 de Bretagne 2026-11-23), pas un objet de plus
    out = [o for o in out if not any(o is not x and x[0].area > o[0].area and o[0].intersection(x[0]).area >= 0.9 * o[0].area
                                     for x in out)]
    res = []
    for q, m, pp in out:
        morceaux = separer_etranglements(q)
        res += [(x, m if len(morceaux) == 1 else m + "+etranglement", pp) for x in morceaux]
    return res


def _demo_separer():
    from shapely.geometry import Point as P
    deux = unary_union([P(0, 0).buffer(10), P(18, 0).buffer(10)])
    trois = unary_union([P(0, 0).buffer(10), P(18, 0).buffer(9), P(34, 2).buffer(8)])
    from shapely import affinity
    ovale = affinity.scale(P(0, 0).buffer(10), 2, 1)
    assert len(separer_etranglements(deux)) == 2
    assert len(separer_etranglements(trois)) == 3
    assert len(separer_etranglements(ovale)) == 1 and len(separer_etranglements(P(0, 0).buffer(15))) == 1
    m = separer_etranglements(deux)
    assert abs(sum(x.area for x in m) - deux.area) < 1 and m[0].intersection(m[1]).area < 0.01
    frontiere = m[0].boundary.intersection(m[1].boundary)  # coupe DROITE : la frontière commune est un segment
    seg = frontiere if frontiere.geom_type == "LineString" else unary_union(frontiere)
    assert seg.length > 0 and abs(seg.length - Point(seg.coords[0]).distance(Point(seg.coords[-1]))) < 0.05, "coupe non droite"
    assert abs(seg.centroid.x - 9) < 1.5, f"coupe hors du col : x={seg.centroid.x:.1f}"
    print("auto-contrôle séparation : OK")


def main():
    import argparse
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("gpkg", help="GPKG source contenant les couches de lignes")
    ap.add_argument("sortie", help="GPKG de sortie (3 couches par etage)")
    ap.add_argument("--couches", nargs="+", required=True)
    ap.add_argument("--aire-min", type=float, default=50)
    ap.add_argument("--aire-max", type=float, default=25000)
    ap.add_argument("--objets-multiples", action="store_true",
                    help="objets PONCTUELS (tumulus, mottes) : une labellisation peut en porter plusieurs (brins fermés "
                         "séparés + coupure aux étranglements, champ `piece`) ; sans l'option : une labellisation = une emprise")
    a = ap.parse_args()

    autos, a_verifier, arbitrage = [], [], []
    multi_cellules, crs = 0, None
    for couche in a.couches:
        g = gpd.read_file(a.gpkg, layer=couche)
        crs = crs or exiger_crs_metrique(g.crs, f"{a.gpkg}:{couche}")
        g = g.to_crs(crs)
        for i, r in g.iterrows():
            if r.geometry is None or r.geometry.is_empty:
                continue
            if len(list(polygonize(unary_union(r.geometry)))) > 1:
                multi_cellules += 1
            if a.objets_multiples:
                pieces = fermer_objets(r.geometry)
                if not pieces:
                    arbitrage.append({"couche": couche, "fid_source": i, "raison": "infermable",
                                      "longueur_m": round(r.geometry.length), "geometry": r.geometry})
                for k, (emp, methode, part_ponts) in enumerate(pieces):
                    rec = {"couche": couche, "fid_source": i, "piece": k, "methode": methode,
                           "part_ponts": round(part_ponts, 3), "aire_m2": round(emp.area), "geometry": emp}
                    if not (a.aire_min <= emp.area <= a.aire_max):
                        arbitrage.append({"couche": couche, "fid_source": i, "raison": f"aire {round(emp.area)} m2 hors bornes",
                                          "longueur_m": round(r.geometry.length), "geometry": r.geometry})
                    elif part_ponts <= 0.10:
                        autos.append(rec)
                    elif part_ponts <= 0.30:
                        a_verifier.append(rec)
                    else:
                        arbitrage.append({"couche": couche, "fid_source": i, "raison": f"ponts {part_ponts:.0%} du perimetre",
                                          "longueur_m": round(r.geometry.length), "geometry": r.geometry})
                continue
            emp, methode, d = fermer(r.geometry)
            if emp is None or emp.is_empty:
                arbitrage.append({"couche": couche, "fid_source": i, "raison": "infermable",
                                  "longueur_m": round(r.geometry.length), "geometry": r.geometry})
                continue
            perim = sum(p.exterior.length for p in polygones_de(emp))
            part_ponts = 0.0 if methode == "directe" else max(
                0.0, 1.0 - min(1.0, r.geometry.length / perim))
            rec = {"couche": couche, "fid_source": i, "methode": methode,
                   "part_ponts": round(part_ponts, 3), "aire_m2": round(emp.area),
                   "geometry": emp}
            if not (a.aire_min <= emp.area <= a.aire_max):
                arbitrage.append({"couche": couche, "fid_source": i,
                                  "raison": f"aire {round(emp.area)} m2 hors bornes",
                                  "longueur_m": round(r.geometry.length), "geometry": r.geometry})
            elif part_ponts <= 0.10:
                autos.append(rec)
            elif part_ponts <= 0.30:
                a_verifier.append(rec)
            else:
                arbitrage.append({"couche": couche, "fid_source": i,
                                  "raison": f"ponts {part_ponts:.0%} du perimetre",
                                  "longueur_m": round(r.geometry.length), "geometry": r.geometry})
    for couche, lignes in (("emprises_fermees_auto", autos), ("fermees_a_verifier", a_verifier), ("a_arbitrer", arbitrage)):
        if lignes:  # étage vide = couche absente (GeoDataFrame([]) sans géométrie plantait)
            gpd.GeoDataFrame(lignes, crs=crs).to_file(a.sortie, layer=couche, driver="GPKG")
    print(f"AUTO (ponts <= 10 %) : {len(autos)} | A VERIFIER (10-30 %) : {len(a_verifier)} "
          f"| ARBITRAGE : {len(arbitrage)} | multi-cellules unifiees : {multi_cellules}")
    print(f"raisons arbitrage : {dict(collections.Counter(x['raison'].split(' ')[0] for x in arbitrage))}")
    print("->", a.sortie)


if __name__ == "__main__":
    if sys.argv[1:] == ["--demo"]:
        _demo_separer()
    else:
        main()
