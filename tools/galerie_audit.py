# -*- coding: utf-8 -*-
"""Galerie de jugement d'un audit : des exemples de chaque valeur d'un champ, découpés sur le relief
(planche d'indices), suivis d'exemples de la ou des classes de rapprochement, pris dans les autres zones.

Usage :
    .venv\\Scripts\\python.exe tools\\galerie_audit.py <vecteur> --champ <Type> --mnt <dalles|raster>
        [--propositions <json>] [--references-auto <racine zones>] [--references <json>]
        [--out <dossier>] [--n 3] [--ref-n 2] [--ref-zones 2] [--fenetre 300] [--fenetre-max 1000]
        [--indices ombrage relief svf ld cvat] [--couche <nom>] [--legende <champ> ...] [--valeurs <v> ...] [--ouvrir]
        [--zone <zone_id auditée>] [--ensembles 20]

Pour chaque valeur distincte du champ (effectif décroissant) : N exemples pris à intervalles réguliers
dans l'ordre des entités (déterministe, sans tirage), puis, si une proposition existe pour la valeur,
jusqu'à ref-n exemples de chaque entité de rapprochement dans jusqu'à ref-zones zones. Un exemple =
une PLANCHE d'indices calculés sur la fenêtre du MNT, dans l'ordre standard : ombrage 315°/45°,
relief local (MNT - moyenne glissante 10 m, ±0,5 m), SVF (r = 10 m, 0,7-1), LD (anneau 5-10 m,
étirement fixe 0,5-1,8 de generer_ld) et VAT combiné (recette CVAT de repeindre_dataset, radii en
mètres) ; l'annotation est un calque SVG MASQUABLE (case « annotations » ou touche A), avec une échelle
de 50 m toujours visible. Un raster 8 bits (LD livré) s'affiche tel quel, en un seul panneau.
SVF/LD/VAT exigent la bibliothèque rvt (celle du plugin rvt-qgis du profil QGIS, comme generer_ld) ;
sans elle la planche se limite à ombrage + relief local (signalé).

`--mnt` : dossier (parcouru récursivement) de dalles nommées <prefixe>_<X>_<Y>_… (X, Y en km, coin
NORD-OUEST, convention IGN — noms sans grille : indexés par leurs emprises, 80 au plus) ou raster/VRT.
`--propositions` : JSON {valeur: "entite[|entite_de_reference ...]"} — le premier id est la
proposition affichée en badge, tous servent à chercher des références ; "ignorer" = pas de référence.
`--references-auto` : lit <racine>/inventaire.json (tools/inventaire_donnees.py) et prend, pour chaque
entité, les zones dont le GPKG courant porte une couche de ce nom et qui ont un dossier MNT dans raw/.
`--references` : JSON {entite: [{"vecteur", "couche", "mnt", "zone"}]} pour forcer les références.
`--zone` : id de la zone auditée, exclue des références automatiques (ses entités ne sont pas une référence).
`--ensembles M` (défaut 20 m, 0 = sans) : section des paires de valeurs DIFFÉRENTES dont des entités se touchent
à moins de M m — un même site tracé en plusieurs couches (motte + enceinte + fossé d'un château à motte) —, avec
tous les cas d une paire rare (≤ 6), sinon 3 exemples (1re valeur en rouge, 2e en bleu), lien #e-<a>-<b> par paire : la question de mapping devient « classe d'ensemble ou non ».
Sortie : <out>/index.html + img/ (défaut audits/<nom-normalisé du DOSSIER du vecteur>/galerie_<champ>/).
Lecture seule ; CPU seulement ; étape 3bis obligatoire de /audit-dataset avant toute question de mapping.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import sys
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from html import escape
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from PIL import Image
from rasterio.windows import from_bounds
from pyproj import Transformer
from shapely.geometry import box

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit.scan import normalize  # noqa: E402

CHEMIN_RVT_QGIS = Path.home() / "AppData/Roaming/QGIS/QGIS3/profiles/default/python/plugins/rvt-qgis"
try:
    import rvt.vis
    from rvt.blend_func import blend_images, normalize_image, render_images
except ImportError:
    sys.path.insert(0, str(CHEMIN_RVT_QGIS))
    try:
        import rvt.vis
        from rvt.blend_func import blend_images, normalize_image, render_images
    except ImportError:
        rvt = None

NODATA_MIN = -1000.0
RX_DALLE = re.compile(r"_(\d{3,4})_(\d{4})_")
MAX_INDEX_OUVERTURE = 80  # dalles sans grille dans le nom : on ouvre chacune pour lire son emprise (DriveFS : ~1 s chacune)
LIGNES_REFERENCE = 2000  # entités lues par couche de référence (Verdun : 731 905 cratères, on n'en montre que 2)
ANNEAU_LD_M = (5.0, 10.0)  # generer_ld.ANNEAU_M
ETIREMENT_LD = (0.5, 1.8)  # generer_ld.ETIREMENT
INDICES = ["ombrage", "relief", "svf", "ld", "cvat"]
INDICES_OPTION = ["mstp"]  # --indices ... mstp : MSTP du PLUGIN (generer_ld.mstp_plugin), lu avec MARGE_MSTP_M de marge
MARGE_MSTP_M = 200.0  # échelle large du MSTP du plugin = 50-200 m : sans cette marge, le bord de la vignette est faux
TITRES = {"ombrage": "ombrage 315°/45°", "relief": "relief local ±0,5 m", "svf": "SVF r10 m", "ld": "LD 5-10 m", "cvat": "VAT combiné", "mstp": "MSTP (plugin)", "ld_livre": "LD livré",
          "couverture": "couverture LiDAR (plugin) — rouge < 30 %"}
LARGEUR_PANNEAU = 420


# ---------------------------------------------------------------- MNT : dalles ou raster unique
# lecture archéologique des paires d'ensembles connues (en clair dans la galerie, trouvable par Ctrl+F)
SENS_PAIRES = {
    frozenset(("enceinte", "motte")): "château à motte probable (motte + basse-cour)",
    frozenset(("motte", "fosse")): "motte et son fossé",
    frozenset(("enclos", "fosse")): "fossé d'enclos tracé à part (doublon si « suit le contour ») ou fossé voisin",
    frozenset(("tumulus", "fosse")): "fossé circulaire du tumulus ou fossé voisin",
    frozenset(("enceinte", "fosse")): "fossé de l'enceinte tracé à part",
    frozenset(("enclos", "tumulus")): "tumulus dans un enclos, ou enclos accolé",
    frozenset(("enclos", "enclos_funeraire")): "enclos funéraire accolé à un enclos",
}
RECETTE = "1"  # version des recettes de planche : la monter invalide le cache d'images


class SourceMNT:
    """Une source de relief. Dossier = grille km par le nom (coin NW) ou index par emprises."""

    def __init__(self, chemin: str):
        self.chemin = chemin
        self.grille: dict[tuple[int, int], str] = {}
        self.emprises: list[tuple[tuple, str]] = []
        self.unique: str | None = None
        if os.path.isdir(chemin):
            tifs = [os.path.join(dp, n) for dp, _, fn in os.walk(chemin) for n in fn if n.lower().endswith((".tif", ".tiff"))]
            if not tifs:
                raise SystemExit(f"aucun .tif sous {chemin}")
            with_grid = [t for t in tifs if RX_DALLE.search(os.path.basename(t))]
            pref = [t for t in with_grid if "mnt" in os.path.basename(t).lower()] or with_grid
            if pref:
                for t in pref:
                    m = RX_DALLE.search(os.path.basename(t))
                    self.grille.setdefault((int(m.group(1)), int(m.group(2))), t)
                premier = next(iter(self.grille.values()))
            else:
                cand = [t for t in tifs if "mnt" in os.path.basename(t).lower()] or tifs
                if len(cand) > MAX_INDEX_OUVERTURE:
                    print(f"  {chemin} : {len(cand)} rasters sans grille dans le nom, seuls les {MAX_INDEX_OUVERTURE} premiers sont indexés", flush=True)
                for t in cand[:MAX_INDEX_OUVERTURE]:
                    with rasterio.open(t) as r:
                        self.emprises.append((tuple(r.bounds), t))
                premier = cand[0]
        else:
            self.unique = chemin
            premier = chemin
        with rasterio.open(premier) as r:
            self.res = float(round(r.res[0], 4))
            self.est_ld = r.dtypes[0] in ("uint8", "int8")

    def fichiers(self, minx, miny, maxx, maxy) -> list[str]:
        if self.unique:
            return [self.unique]
        if self.grille:
            out = []
            for X in range(int(minx // 1000), int(maxx // 1000) + 1):
                for Y in range(int(miny // 1000) + 1, int(maxy // 1000) + 2):  # nom = coin NW
                    if (X, Y) in self.grille:
                        out.append(self.grille[(X, Y)])
            return out
        return [t for (l, b, r_, t_), t in self.emprises if not (r_ <= minx or l >= maxx or t_ <= miny or b >= maxy)]

    def lire(self, minx, miny, maxx, maxy) -> np.ndarray | None:
        """Canevas float32 (NaN = absent) couvrant la fenêtre, à la résolution de la source."""
        res = self.res
        w, h = int(round((maxx - minx) / res)), int(round((maxy - miny) / res))
        canevas = np.full((h, w), np.nan, dtype=np.float32)
        for f in self.fichiers(minx, miny, maxx, maxy):
            with rasterio.open(f) as r:
                b = r.bounds
                ix0, iy0, ix1, iy1 = max(minx, b.left), max(miny, b.bottom), min(maxx, b.right), min(maxy, b.top)
                if ix1 <= ix0 or iy1 <= iy0:
                    continue
                win = from_bounds(ix0, iy0, ix1, iy1, r.transform)
                hh, ww = max(1, int(round(win.height))), max(1, int(round(win.width)))
                bloc = r.read(1, window=win, out_shape=(hh, ww)).astype(np.float32)
                if r.nodata is not None:
                    bloc[bloc == r.nodata] = np.nan
                if not self.est_ld:
                    bloc[bloc < NODATA_MIN] = np.nan
                c0, r0 = int(round((ix0 - minx) / res)), int(round((maxy - iy1) / res))
                hh, ww = min(bloc.shape[0], h - r0), min(bloc.shape[1], w - c0)
                if hh > 0 and ww > 0:
                    canevas[r0:r0 + hh, c0:c0 + ww] = bloc[:hh, :ww]
        return None if np.isnan(canevas).all() else canevas


# ---------------------------------------------------------------- indices
def ombrage(z: np.ndarray, res: float, az: float = 315.0, alt: float = 45.0) -> np.ndarray:
    dy, dx = np.gradient(z, res)
    slope = np.arctan(np.hypot(dx, dy))
    aspect = np.arctan2(-dx, dy)
    azr, altr = math.radians(360 - az + 90), math.radians(alt)
    return np.clip(np.sin(altr) * np.cos(slope) + np.cos(altr) * np.sin(slope) * np.cos(azr - aspect), 0, 1)


def relief_local(z: np.ndarray, res: float, rayon_m: float = 10.0, amp: float = 0.5) -> np.ndarray:
    from scipy.ndimage import uniform_filter
    k = max(3, int(rayon_m / res) * 2 + 1)
    return np.clip((z - uniform_filter(z, size=k, mode="nearest") + amp) / (2 * amp), 0, 1)


def cvat(z: np.ndarray, res: float) -> np.ndarray:
    """VAT combiné = VAT general à 50 % sur VAT flat (recette de repeindre_dataset, rayons en mètres)."""
    r10, r20 = max(2, round(10 / res)), max(3, round(20 / res))
    pente = rvt.vis.slope_aspect(dem=z.copy(), resolution_x=res, resolution_y=res, output_units="degree", ve_factor=1)["slope"]
    hs35 = rvt.vis.hillshade(dem=z.copy(), resolution_x=res, resolution_y=res, sun_azimuth=315, sun_elevation=35, ve_factor=1)
    hs15 = rvt.vis.hillshade(dem=z.copy(), resolution_x=res, resolution_y=res, sun_azimuth=315, sun_elevation=15, ve_factor=1)
    d10 = rvt.vis.sky_view_factor(dem=z.copy(), resolution=res, compute_svf=True, compute_opns=True, svf_n_dir=16, svf_r_max=r10, svf_noise=0, ve_factor=1)
    svf10, opns_pos = d10["svf"], d10["opns"]
    svf_flat = rvt.vis.sky_view_factor(dem=z.copy(), resolution=res, compute_svf=True, svf_n_dir=16, svf_r_max=r20, svf_noise=3, ve_factor=1)["svf"]

    def vat(svf_a, svf_lo, opns_lo, opns_hi, pente_hi, hs_a):
        rendu = normalize_image("hillshade", np.clip(hs_a, 0, 1), 0.0, 1.0, "value")
        pente_n = normalize_image("slope gradient", pente, 0.0, pente_hi, "value")
        opns_n = normalize_image("openness - positive", opns_pos, opns_lo, opns_hi, "value")
        svf_n = normalize_image("sky-view factor", svf_a, svf_lo, 1.0, "value")
        rendu = render_images(blend_images("luminosity", pente_n, rendu), rendu, 50)
        rendu = render_images(blend_images("overlay", opns_n, rendu), rendu, 50)
        return render_images(blend_images("multiply", svf_n, rendu), rendu, 25)

    return np.clip(render_images(blend_images("normal", vat(svf10, 0.7, 68.0, 93.0, 50.0, hs35), vat(svf_flat, 0.9, 85.0, 93.0, 15.0, hs15)), vat(svf_flat, 0.9, 85.0, 93.0, 15.0, hs15), 50), 0, 1)


def planche(z: np.ndarray, src: SourceMNT, indices: list[str]) -> list[tuple[str, np.ndarray]]:
    """[(indice, image [0,1])] dans l'ordre standard ; NaN remplis par la moyenne pour le calcul."""
    if src.est_ld:
        return [("ld_livre", np.clip(np.nan_to_num(z, nan=float(np.nanmean(z))) / 255.0, 0, 1))]
    zz = np.where(np.isnan(z), np.nanmean(z), z).astype(np.float32)
    res = src.res
    out = []
    for ind in indices:
        if ind == "ombrage":
            out.append((ind, ombrage(zz, res)))
        elif ind == "relief":
            out.append((ind, relief_local(zz, res)))
        elif rvt is None:
            continue
        elif ind == "svf":
            s = rvt.vis.sky_view_factor(dem=zz.copy(), resolution=res, compute_svf=True, svf_n_dir=16, svf_r_max=max(2, round(10 / res)), svf_noise=0, ve_factor=1)["svf"]
            out.append((ind, np.clip((s - 0.7) / 0.3, 0, 1)))
        elif ind == "ld":
            rmin, rmax = max(1, round(ANNEAU_LD_M[0] / res)), max(2, round(ANNEAU_LD_M[1] / res))
            ld = rvt.vis.local_dominance(dem=zz.copy(), min_rad=rmin, max_rad=rmax, rad_inc=1, angular_res=15, observer_height=1.7, ve_factor=1)
            out.append((ind, np.clip((ld - ETIREMENT_LD[0]) / (ETIREMENT_LD[1] - ETIREMENT_LD[0]), 0, 1)))
        elif ind == "cvat":
            out.append((ind, cvat(zz, res)))
    return out


def png(img01: np.ndarray, sortie: Path) -> tuple[int, int]:
    if img01.ndim == 3:  # MSTP : 3 bandes 8 bits déjà normalisées par la chaîne du plugin
        im = Image.fromarray(np.moveaxis(img01, 0, -1).astype(np.uint8), mode="RGB")
    else:
        im = Image.fromarray((np.nan_to_num(img01, nan=0.5) * 255).round().astype(np.uint8), mode="L")
    if im.width > LARGEUR_PANNEAU:
        im = im.resize((LARGEUR_PANNEAU, int(round(im.height * LARGEUR_PANNEAU / im.width))), Image.LANCZOS)
    im.save(sortie, optimize=True)
    return im.width, im.height


def png_couverture(chemin: str, emp: tuple, W: int, H: int, sortie: Path) -> bool:
    """Panneau COUVERTURE (demande utilisateur 2026-12-03) : produit COUVERTURE du plugin (tools/couverture_lidar.py,
    % de cellules 1 m à >= 1 point sol, uint8, NoData 255) lu sur la fenêtre et rééchantillonné à la taille W x H de la
    planche : gris = pourcentage (blanc = 100 %), rouge = < 30 % (seuil des zones mal couvertes du plugin), bleu nuit =
    hors couverture calculée. Faux si la fenêtre est entièrement hors du raster (rien à montrer)."""
    from rasterio.enums import Resampling
    with rasterio.open(chemin) as r:
        v = r.read(1, window=from_bounds(*emp, transform=r.transform), out_shape=(H, W), boundless=True,
                   fill_value=255, resampling=Resampling.nearest)
    nd = v > 100
    if nd.all():
        return False
    g = (v.clip(0, 100) * 2.55).astype(np.uint8)
    rgb = np.stack([g, g, g], -1)
    rgb[(v < 30) & ~nd] = (220, 40, 40)
    rgb[nd] = (25, 30, 60)
    Image.fromarray(rgb, mode="RGB").save(sortie, optimize=True)
    return True


def svg_geom(geom, emp: tuple, W: int, H: int) -> str:
    minx, miny, maxx, maxy = emp
    sx, sy = W / (maxx - minx), H / (maxy - miny)
    px = lambda x, y: f"{(x - minx) * sx:.1f} {(maxy - y) * sy:.1f}"
    parts = []
    for g in getattr(geom, "geoms", [geom]):
        if g.geom_type == "Polygon":
            parts.append('<path d="M' + " L".join(px(x, y) for x, y in g.exterior.coords) + ' Z"/>')
        elif g.geom_type == "LineString":
            parts.append('<path d="M' + " L".join(px(x, y) for x, y in g.coords) + '"/>')
        elif g.geom_type == "Point":
            parts.append(f'<circle cx="{(g.x - minx) * sx:.1f}" cy="{(maxy - g.y) * sy:.1f}" r="{max(6, 5 * sx):.1f}"/>')
        else:
            parts.append(svg_geom(g, emp, W, H))
    return "".join(parts)


# ---------------------------------------------------------------- sélection, références
def choisir(g: gpd.GeoDataFrame, idx: list, n: int, fenetre_max: float) -> list:
    """N lignes à intervalles réguliers ; les entités plus larges que fenetre_max écartées sauf s'il n'y a qu'elles."""
    if not idx:
        return []
    ext = np.maximum(g.bounds.maxx - g.bounds.minx, g.bounds.maxy - g.bounds.miny)
    petits = [i for i in idx if ext[i] <= fenetre_max] or sorted(idx, key=lambda i: ext[i])[:n]
    k = min(n, len(petits))
    if k <= 1:
        return petits[:1]
    return list(dict.fromkeys(petits[int(round(j * (len(petits) - 1) / (k - 1)))] for j in range(k)))


# ORDRE D'AFFICHAGE (demande utilisateur 2026-12-03) : d'abord les classes déjà entraînées, puis celles les plus
# susceptibles de l'être, le reste ensuite ; à palier égal, par effectif décroissant
EN_PREPARATION = {"tumulus", "motte"}          # chantier tumulus_648_v1 en cours
ENTRAINEES_HORS_TAXO = {"enclos"}              # modèles enclos_fr/ie_seg_ld_v1 (entité plugin enclos_circulaire)
GENERIQUES = {"batiment", "structure", "anomalie_relief", "anomalie_topographique", "gisement_de_surface", "indice_archeo",
              "zone_perturbee", "zone_sableuse", "chaos_rocheux"}
PALIERS = ["déjà entraînée", "en préparation", "à entraîner (classe validée)", "candidate / générique", "ignorée"]


def palier(ent: str | None) -> int:
    """Rang de la classe proposée dans l'ordre d'affichage (0 = déjà entraînée … 4 = ignorée / sans proposition)."""
    if not ent or ent in ("ignorer", "a_classer"):
        return 4
    try:
        tax = palier.tax
    except AttributeError:
        import yaml
        f = Path(__file__).resolve().parents[1] / "taxonomy" / "entities.yaml"
        tax = palier.tax = {e["id"]: e for e in yaml.safe_load(open(f, encoding="utf-8"))["entities"]}
    e = tax.get(ent, {})
    if e.get("plugin_entity_id") or ent in ENTRAINEES_HORS_TAXO:
        return 0
    if ent in EN_PREPARATION:
        return 1
    if e.get("status") == "canonical" and ent not in GENERIQUES:
        return 2
    return 3


def exemples(g: gpd.GeoDataFrame, champ: str, n: int, fenetre_max: float, valeurs):
    col = g[champ].astype(str).str.strip()
    return [(val, int(eff), choisir(g, list(g.index[col == val]), n, fenetre_max))
            for val, eff in col.value_counts().items() if not valeurs or val in valeurs]


def ensembles(g: gpd.GeoDataFrame, champ: str, distance: float) -> list[tuple[str, str, list[tuple]]]:
    """Paires de VALEURS DIFFÉRENTES dont des entités se touchent à moins de `distance` m (château à motte tracé en
    motte + enceinte + fossé, constat 2026-11-24) -> [(val_a, val_b, [(i, j), ...])] par effectif décroissant."""
    col = g[champ].astype(str).str.strip()
    tampon = gpd.GeoDataFrame({"v": col}, geometry=g.geometry.buffer(distance / 2), crs=g.crs)
    j = gpd.sjoin(tampon, tampon, predicate="intersects")
    j = j[(j.index < j["index_right"]) & (j["v_left"] != j["v_right"])]
    paires = {}
    for i, r in j.iterrows():
        a, b = sorted((r["v_left"], r["v_right"]))
        paires.setdefault((a, b), []).append((i, int(r["index_right"])) if a == r["v_left"] else (int(r["index_right"]), i))
    return sorted(((a, b, l) for (a, b), l in paires.items()), key=lambda t: -len(t[2]))


def suit_contour(ga, gb, tolerance: float = 5.0) -> float:
    """Part (0-1) du trait le plus court qui longe l'autre à moins de `tolerance` m (contour pour un polygone) :
    > 0,8 = le même fossé tracé deux fois (limite de l'enclos + « fossé »), constat Bretagne 2026-11-25 (57/105)."""
    la, lb = (g.boundary if g.geom_type.endswith("Polygon") else g for g in (ga, gb))
    court, long_ = (la, lb) if la.length <= lb.length else (lb, la)
    return float(court.intersection(long_.buffer(tolerance)).length / court.length) if court.length else 0.0


def references_auto(racine: str, entites: set[str], ref_zones: int, exclure: str | None = None) -> dict:
    """{entite: [{vecteur, couche, mnt, zone}]} depuis <racine>/inventaire.json ; `exclure` = zone auditée (ses
    propres entités ne sont pas une référence, constat 2026-11-24)."""
    inv = json.load(open(os.path.join(racine, "inventaire.json"), encoding="utf-8"))
    out = {}
    for ent in entites:
        cands = []
        for z in inv.get("zones", []):
            if exclure and exclure in (z.get("zone_id"), z.get("zone"), os.path.basename(str(z.get("zone", "")))):
                continue
            courant = z.get("gpkg_courant") if isinstance(z.get("gpkg_courant"), str) else (z.get("gpkg_courant") or {}).get("fichier")
            gp = next((x for x in z.get("gpkg_entites", []) if x.get("fichier") == courant), None)
            if not gp:
                continue
            couche = next((c for c in gp.get("couches", []) if c.get("nom") == ent and c.get("role", "entites") == "entites"), None)
            if not couche:
                continue
            niv = (z.get("raw") or {}).get("niveau1") or {}
            cles = sorted((k for k in niv if "mnt" in k.lower()),
                          key=lambda k: (0 if "ign" in k.lower() else 1 if k.lower() == "mnt" else 2, k))
            if not cles:
                continue
            cands.append((couche.get("n", 0), {"vecteur": os.path.join(racine, gp["chemin"]), "couche": ent,
                                                "mnt": os.path.join(racine, z["zone"], "raw", cles[0]), "zone": z["zone_id"]}))
        cands.sort(key=lambda t: -t[0])
        out[ent] = [c for _, c in cands[:ref_zones]]
    return out


def vers_wgs84(crs, x: float, y: float):
    """(lat, lon) d'un point du CRS donné, pour la carte de situation ; None sans CRS."""
    if crs is None:
        return None
    lon, lat = Transformer.from_crs(crs, 4326, always_xy=True).transform(x, y)
    return [round(lat, 5), round(lon, 5)] if math.isfinite(lat) and math.isfinite(lon) else None


# ---------------------------------------------------------------- page
LEAFLET = Path(__file__).with_name("vendor") / "leaflet-1.9.4"  # incrusté dans la page, comme build_site_donnees (BSD-2)
CSS = """:root{--bg:#f6f6f3;--pan:#fdfdfc;--bd:#e1e0d9;--tx:#0b0b0b;--tx2:#52514e;--tx3:#898781;--ac:#2a78d6;--acbg:#dfeafb;--ok:#1baf7a;--okbg:#dbf3ea;--hh:60px;--t:380px;color-scheme:light dark}
@media(prefers-color-scheme:dark){:root{--bg:#0d0d0d;--pan:#1a1a19;--bd:#33332f;--tx:#f0efec;--tx2:#c3c2b7;--tx3:#8d8c85;--ac:#4f93e6;--acbg:#16304f;--ok:#35c592;--okbg:#123a2c}}
body{margin:0;background:var(--bg);color:var(--tx);font:14px/1.45 system-ui,-apple-system,"Segoe UI",sans-serif}
header{position:sticky;top:0;background:var(--pan);border-bottom:1px solid var(--bd);padding:6px 16px;z-index:5;display:flex;gap:4px 16px;align-items:center;flex-wrap:wrap}
header h1{font-size:15px;margin:0}header .m{color:var(--tx3);font-size:12px;flex:1 1 320px}
.outils{display:flex;gap:6px 12px;align-items:center;flex-wrap:wrap;font-size:12px;color:var(--tx2)}.outils label{white-space:nowrap;display:inline-flex;align-items:center;gap:4px}
button{font:inherit;font-size:12px;color:var(--tx);background:var(--pan);border:1px solid var(--bd);border-radius:6px;padding:2px 9px;cursor:pointer}
button:hover{border-color:var(--ac)}button[aria-pressed=true]{background:var(--ac);border-color:var(--ac);color:#fff}
.seg{display:inline-flex;flex-wrap:wrap}.seg button{border-radius:0;margin-left:-1px}.seg button:first-child{border-radius:6px 0 0 6px;margin-left:0}.seg button:last-child{border-radius:0 6px 6px 0}
kbd{font:11px ui-monospace,Consolas,monospace;border:1px solid var(--bd);border-bottom-width:2px;border-radius:4px;padding:0 4px;background:var(--bg);color:var(--tx2)}
input:not([type]){font:inherit;font-size:12px;color:var(--tx);background:var(--bg);border:1px solid var(--bd);border-radius:6px;padding:3px 7px;box-sizing:border-box}
.page{display:grid;grid-template-columns:250px minmax(0,1fr)}
.toc{position:sticky;top:var(--hh);height:calc(100vh - var(--hh));overflow-y:auto;box-sizing:border-box;border-right:1px solid var(--bd);background:var(--pan);padding:8px;font-size:12px}
.toc input{width:100%;margin-bottom:6px}
.toc a{display:flex;gap:6px;align-items:baseline;padding:3px 6px;border-radius:5px;color:var(--tx);text-decoration:none;border-left:3px solid transparent}
.toc a[hidden]{display:none}.toc a:hover{background:var(--bg)}.toc a.ici{background:var(--acbg);border-left-color:var(--ac);font-weight:600}
.toc .v{flex:1;min-width:0;overflow-wrap:anywhere}.toc .pr{display:block;color:var(--ac);font-weight:400;font-size:11px}.toc .pr.ign{color:var(--tx3)}
.toc .n{color:var(--tx3);font-weight:400;font-variant-numeric:tabular-nums}
.toc a::before{content:"·";width:10px;color:var(--tx3);font-weight:700}.toc a[data-d=garder]::before{content:"✓";color:var(--ok)}.toc a[data-d=ignorer]::before{content:"✕";color:#e34948}.toc a[data-d=nouvelle]::before{content:"+";color:#f0a020}
main{padding:12px 16px 80vh;min-width:0}
section{margin:0 0 18px;background:var(--pan);border:1px solid var(--bd);border-radius:8px;padding:10px 14px;scroll-margin-top:calc(var(--hh) + 8px)}
section.ici{border-color:var(--ac)}h3[id]{scroll-margin-top:calc(var(--hh) + 8px)}
h2{font-size:17px;margin:0 0 6px}h2 .n{color:var(--tx2);font-weight:400;font-size:13px}
h3{font-size:13px;margin:12px 0 4px;color:var(--tx2);text-transform:uppercase;letter-spacing:.04em}
.pal{margin-left:8px;font-size:12px;font-weight:400;opacity:.75;font-style:italic}
.def{display:inline-block;margin-left:8px;font-size:13px;font-weight:400;vertical-align:middle}.def summary{display:inline-grid;place-items:center;width:20px;height:20px;border-radius:50%;background:var(--acbg);cursor:pointer;list-style:none;font-style:italic;font-weight:700}.def summary::-webkit-details-marker{display:none}.def[open] div{position:absolute;z-index:20;max-width:560px;margin-top:6px;padding:10px 12px;border:1px solid currentColor;border-radius:8px;background:Canvas;color:CanvasText;line-height:1.45;box-shadow:0 4px 18px rgba(0,0,0,.25)}
.prop{display:inline-block;background:var(--acbg);border-radius:10px;padding:1px 8px;font-size:12px;font-weight:400;margin-left:8px}
.ref{display:inline-block;background:var(--okbg);border-radius:10px;padding:1px 8px;font-size:12px;margin-left:6px;text-transform:none;letter-spacing:0}
.dec{display:flex;gap:6px;align-items:center;flex-wrap:wrap;margin:0 0 8px;font-size:12px;color:var(--tx3)}.dec input{flex:1;min-width:160px;max-width:520px}
.dec button[data-d=garder][aria-pressed=true]{background:var(--ok);border-color:var(--ok)}.dec button[data-d=ignorer][aria-pressed=true]{background:#e34948;border-color:#e34948}.dec button[data-d=nouvelle][aria-pressed=true]{background:#f0a020;border-color:#f0a020;color:#111}
.ex{margin:6px 0 12px;min-width:0;display:flex;flex-direction:column;border-left:4px solid var(--ac);padding:2px 0 2px 8px}.ex.refer{border-left-color:var(--ok);background:var(--okbg);padding:6px 8px;border-radius:0 6px 6px 0}
.org{display:inline-block;font-size:10px;font-weight:700;letter-spacing:.05em;border-radius:3px;padding:0 6px;margin-right:6px;color:#fff;background:var(--ac);vertical-align:1px}.org.rf{background:var(--ok);color:#04261a}
h3.hr{color:var(--ok);border-top:2px solid var(--ok);padding-top:6px;margin-top:16px}
.toc .rf{display:block;color:var(--ok);font-weight:400;font-size:11px}
.cap{font-size:12px;color:var(--tx2);margin:0 0 3px}.cap b{color:var(--tx)}.cap .c2{font-size:11px}
.panels{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,calc(var(--t)*.55)),1fr));gap:6px}
.p{position:relative;max-width:640px;cursor:zoom-in}.p[hidden]{display:none}
.p img{width:100%;height:auto;display:block;border:1px solid var(--bd);border-radius:3px;box-sizing:border-box}
.p.refer img{border:2px solid var(--ok)}body.seul .p .o{display:block}body .lv .p .o{display:none}.p .o{display:none;position:absolute;right:4px;top:3px;font-size:10px;font-weight:700;letter-spacing:.04em;background:var(--ok);color:#04261a;padding:0 5px;border-radius:3px}.p svg{position:absolute;left:0;top:0;width:100%;height:100%;pointer-events:none}
.p .t{position:absolute;left:4px;top:3px;font-size:11px;background:rgba(252,252,251,.82);padding:0 4px;border-radius:3px;color:#0b0b0b}
.ann path,.ann circle{fill:none;stroke:#e34948;stroke-width:1.5;vector-effect:non-scaling-stroke}.ann .b path,.ann .b circle{stroke:#2a78d6}.ann .c path,.ann .c circle{stroke:#f0a020;stroke-width:1;stroke-dasharray:4 3}
body.seul .exs{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,var(--t)),1fr));gap:12px;align-items:start}
body.seul .ex{margin:0}body.seul .ex:not(.refer){padding:0 0 0 8px}body.seul .panels{display:block}body.seul .p{max-width:none}body.seul .cap{order:2;margin:3px 0 0}body.seul .p .t{display:none}
.ens td{padding:1px 8px;font-size:13px}.ens .a,.ens .a a{color:#e34948}.ens .bb{color:#2a78d6}
body.sans-ann .ann{display:none}
.vide{color:var(--tx3);font-size:12px}
#carte{margin:0 0 14px;background:var(--pan);border:1px solid var(--bd);border-radius:8px;padding:6px 14px}#carte summary{cursor:pointer;font-weight:600;font-size:13px}#carte summary span{font-weight:400;color:var(--tx2);font-size:12px}
.cw{display:flex;gap:14px;flex-wrap:wrap;margin:6px 0 4px}#cmap{flex:1 1 380px;max-width:640px;height:250px;border:1px solid var(--bd);border-radius:4px;background:var(--bg);z-index:0}.cl{flex:1 1 220px;font-size:12px;color:var(--tx2)}.cl p{margin:0 0 6px}.cl i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:5px;background:var(--ac)}.cl i.rf{background:var(--ok)}.cl i.em{border-radius:0;background:none;border:2px solid var(--ac);box-sizing:border-box}#cmsg{color:#c0392b}
#haut{position:fixed;right:14px;bottom:14px;z-index:4;font-size:16px;padding:4px 11px;opacity:.85}
dialog{border:1px solid var(--bd);border-radius:10px;background:var(--pan);color:var(--tx);padding:14px 18px;max-width:min(760px,92vw)}dialog::backdrop{background:rgba(0,0,0,.6)}
dialog h2{margin-bottom:8px}dialog td{padding:2px 12px 2px 0;font-size:13px;vertical-align:top}dialog form{margin-top:10px;display:flex;gap:8px;justify-content:flex-end}
#exp textarea{width:min(700px,86vw);height:50vh;font:12px/1.4 ui-monospace,Consolas,monospace;background:var(--bg);color:var(--tx);border:1px solid var(--bd)}
#lb{width:100vw;height:100vh;max-width:none;max-height:none;margin:0;border:0;border-radius:0;box-sizing:border-box;padding:8px 14px;flex-direction:column;gap:6px}#lb[open]{display:flex}
#lh{display:flex;gap:6px 14px;align-items:center;flex-wrap:wrap;font-size:12px;color:var(--tx2)}#lh .x{margin-left:auto}
#lz{flex:1;min-height:0;overflow:auto;display:flex;gap:14px;justify-content:center;align-items:flex-start}
.lv{width:min(calc(100vh - 150px),calc(100vw - 40px))}#lz.deux .lv{width:min(calc(100vh - 150px),calc(50vw - 30px))}
.lv{border-top:5px solid var(--ac);padding:4px 8px 6px;box-sizing:border-box}.lv.refer{border-top-color:var(--ok);background:var(--okbg)}.lv .lt{font-weight:600;font-size:14px}.lv .cap .org{display:none}.lv .lp{overflow:hidden;border-radius:3px}
.lv .p{max-width:none;transition:transform .15s}.lv .p.zoom{transform:scale(2.5);cursor:zoom-out}.lv .p .t{display:none}.lv .cap{margin-top:4px}
@media(max-width:900px){.page{display:block}.toc{position:relative;top:0;height:auto;max-height:28vh;border-right:0;border-bottom:1px solid var(--bd)}header .m{display:none}}"""

AIDE = """<dialog id="aide"><h2>Raccourcis</h2><table>
<tr><td>pavé num. <kbd>2</kbd> <kbd>8</kbd></td><td>valeur suivante (bas) / précédente (haut), aussi dans la vue agrandie ; les flèches font défiler la page</td></tr>
<tr><td><kbd>1</kbd>…<kbd>6</kbd></td><td>un seul indice, en grand, pour toute la page (les exemples d'une valeur se rangent côte à côte) · <kbd>0</kbd> = tous les indices</td></tr>
<tr><td><kbd>A</kbd></td><td>afficher / masquer les annotations</td></tr>
<tr><td><kbd>+</kbd> <kbd>-</kbd></td><td>taille des images</td></tr>
<tr><td>clic · <kbd>Entrée</kbd></td><td>agrandir un exemple (Entrée : le 1er de la valeur courante)</td></tr>
<tr><td><kbd>←</kbd> <kbd>→</kbd></td><td>vue agrandie : indice précédent / suivant</td></tr>
<tr><td><kbd>↑</kbd> <kbd>↓</kbd></td><td>vue agrandie : exemple précédent / suivant (références comprises)</td></tr>
<tr><td><kbd>P</kbd></td><td>vue agrandie : épingler l'exemple à gauche pour le comparer aux suivants (une référence, par exemple)</td></tr>
<tr><td>clic sur l'image</td><td>vue agrandie : zoom ×2,5 à l'endroit cliqué</td></tr>
<tr><td><kbd>G</kbd> <kbd>I</kbd> <kbd>N</kbd></td><td>décision de la valeur courante (liseré bleu) : garder la proposition / ignorer / nouvelle classe</td></tr>
<tr><td><kbd>/</kbd></td><td>filtrer la liste des valeurs (nom ou proposition)</td></tr>
<tr><td><kbd>Échap</kbd> · <kbd>?</kbd></td><td>fermer · cette aide</td></tr></table>
<p class="vide">Décisions, commentaires et réglages restent dans ce navigateur (localStorage) ; « décisions » en donne le récapitulatif à copier.</p>
<form method="dialog"><button>Fermer</button></form></dialog>
<dialog id="exp"><h2>Décisions</h2><textarea readonly></textarea><form method="dialog"><button type="button" id="eff">Tout effacer</button><button type="button" id="cop">Copier</button><button>Fermer</button></form></dialog>
<dialog id="lb"><div id="lh"><span class="seg" id="li"></span><span id="ln"></span><button id="lp">épingler <kbd>P</kbd></button><span><kbd>←</kbd><kbd>→</kbd> indice · <kbd>↑</kbd><kbd>↓</kbd> exemple · pavé <kbd>2</kbd><kbd>8</kbd> valeur · <kbd>A</kbd> annotations</span><form method="dialog" class="x"><button>Fermer <kbd>Échap</kbd></button></form></div><div id="lz"></div></dialog>
<button id="haut" title="haut de page">↑</button>"""

JS = r"""const D=document,B=D.body,$=(s,r)=>(r||D).querySelector(s),$$=(s,r)=>[...(r||D).querySelectorAll(s)];
const CLE='galerie_audit:'+location.pathname;let etat={};
try{etat=JSON.parse(localStorage.getItem(CLE))||{}}catch(e){}
etat.dec=etat.dec||{};
const sauver=()=>{try{localStorage.setItem(CLE,JSON.stringify(etat))}catch(e){}};
const ca=$('#ann'),S=$$('main>section'),SV=S.filter(s=>s.dataset.v!==undefined),EX=$$('.ex'),tl=$$('.toc a'),lb=$('#lb');
const IND=[],TIT={};$$('.p').forEach(p=>{if(!TIT[p.dataset.i]){IND.push(p.dataset.i);TIT[p.dataset.i]=$('.t',p).textContent}});
let cur=-1,li=0,lind='',pin=null;
function seg(el,sel,tous){el.replaceChildren(...(tous?['']:[]).concat(IND).map(i=>{const b=D.createElement('button');b.dataset.i=i;
  b.textContent=i?(IND.indexOf(i)+1)+' '+TIT[i]:'0 tous';b.setAttribute('aria-pressed',i===sel);return b}))}
function mode(i,recaler){etat.ind=IND.includes(i)?i:'';B.classList.toggle('seul',!!etat.ind);
  EX.forEach(x=>{const ps=$$('.p',x),ok=ps.some(p=>p.dataset.i===etat.ind);ps.forEach((p,k)=>p.hidden=!!etat.ind&&(ok?p.dataset.i!==etat.ind:k>0))});
  seg($('#seg'),etat.ind,1);sauver();if(recaler&&S[cur])S[cur].scrollIntoView()}
function ann(v){ca.checked=v;B.classList.toggle('sans-ann',!v);etat.ann=v;sauver()}
function taille(v,recaler){v=Math.max(200,Math.min(900,+v||380));$('#taille').value=v;B.style.setProperty('--t',v+'px');etat.t=v;sauver();if(recaler&&S[cur])S[cur].scrollIntoView()}
function espion(){const h=$('header').offsetHeight;B.style.setProperty('--hh',h+'px');let c=0;S.forEach((s,k)=>{if(s.getBoundingClientRect().top<=h+60)c=k});
  if(c===cur)return;cur=c;S.forEach((s,k)=>s.classList.toggle('ici',k===c));
  tl.forEach(a=>a.classList.toggle('ici',a.hash==='#'+S[c].id));const a=$('.toc a.ici'),n=$('.toc');if(a)n.scrollTop=a.offsetTop-n.clientHeight/2}
function aller(k){if(S[k]){S[k].scrollIntoView();espion()}}
// ---- décisions par valeur (localStorage, clé = la valeur)
const LIB={garder:'garder',ignorer:'ignorer',nouvelle:'nouvelle classe'};
function decider(s,d){let o=etat.dec[s.dataset.v]||{};if(d!==undefined){o=etat.dec[s.dataset.v]=o;o.d=o.d===d?'':d;sauver()}
  $$('.dec button',s).forEach(b=>b.setAttribute('aria-pressed',b.dataset.d===o.d));const a=tl.find(a=>a.hash==='#'+s.id);if(a)a.dataset.d=o.d||'';
  $('#bexp').textContent='décisions '+SV.filter(s=>(etat.dec[s.dataset.v]||{}).d).length+'/'+SV.length}
SV.forEach(s=>{const d=D.createElement('div');d.className='dec';d.append('décision :');
  Object.keys(LIB).forEach(c=>{const b=D.createElement('button');b.dataset.d=c;b.textContent=LIB[c];b.onclick=()=>decider(s,c);d.append(b)});
  const i=D.createElement('input');i.placeholder='commentaire';i.value=(etat.dec[s.dataset.v]||{}).c||'';
  i.oninput=()=>{(etat.dec[s.dataset.v]=etat.dec[s.dataset.v]||{}).c=i.value;sauver()};d.append(i);$('h2',s).after(d);decider(s)});
function recap(){return D.title+'\n'+SV.map(s=>{const o=etat.dec[s.dataset.v]||{};
  return s.dataset.v+' ('+s.dataset.n+')'+(s.dataset.p?' → '+s.dataset.p:'')+' : '+(LIB[o.d]||'—')+(o.c?' — '+o.c:'')}).join('\n')}
$('#bexp').onclick=()=>{$('#exp textarea').value=recap();$('#exp').showModal()};
$('#cop').onclick=()=>{const t=$('#exp textarea');(navigator.clipboard?navigator.clipboard.writeText(t.value):Promise.reject()).catch(()=>{t.select();D.execCommand('copy')});$('#cop').textContent='Copié'};
$('#eff').onclick=()=>{if(confirm('Effacer toutes les décisions et tous les commentaires de cette galerie ?')){etat.dec={};sauver();location.reload()}};
// ---- vue agrandie
function vue(x){const ps=$$('.p',x),p=(ps.find(p=>p.dataset.i===lind)||ps[0]).cloneNode(true),d=D.createElement('div'),t=D.createElement('div'),w=D.createElement('div'),
  r=x.classList.contains('refer'),h=x.previousElementSibling||x.parentNode.previousElementSibling;
  d.className='lv'+(r?' refer':'');t.className='lt';w.className='lp';p.hidden=false;
  t.textContent=(x.closest('section').dataset.v||(h&&h.tagName==='H3'?h.textContent:'ensembles'))+' · '+TIT[p.dataset.i];t.prepend($('.org',x).cloneNode(true));
  w.append(p);d.append(t,w,$('.cap',x).cloneNode(true));return d}
function lmaj(){const z=$('#lz');z.replaceChildren(...(pin!==null&&pin!==li?[vue(EX[pin]),vue(EX[li])]:[vue(EX[li])]));z.classList.toggle('deux',z.children.length>1);
  seg($('#li'),lind);$('#ln').textContent='exemple '+(li+1)+' / '+EX.length;$('#lp').setAttribute('aria-pressed',pin!==null)}
function ouvrir(x,i){li=EX.indexOf(x);lind=i||etat.ind||IND[0];lmaj();if(!lb.open)lb.showModal()}
function lpas(d){if(EX[li+d]){li+=d;lmaj()}}
function lsec(d){const s=x=>x.closest('section');let k=li;while(EX[k]&&s(EX[k])===s(EX[li]))k+=d;if(!EX[k])return;
  if(d<0)while(EX[k-1]&&s(EX[k-1])===s(EX[k]))k--;li=k;lmaj()}
function epingler(){pin=pin===null?li:null;lmaj()}
$('main').addEventListener('click',e=>{const p=e.target.closest('.p');if(p)ouvrir(p.closest('.ex'),p.dataset.i)});
$('#li').onclick=e=>{const b=e.target.closest('button');if(b){lind=b.dataset.i;lmaj()}};
$('#lp').onclick=epingler;
$('#lz').onclick=e=>{const p=e.target.closest('.p');if(!p)return;if(!p.classList.contains('zoom')){const r=p.getBoundingClientRect();
  p.style.transformOrigin=(e.clientX-r.left)/r.width*100+'% '+(e.clientY-r.top)/r.height*100+'%'}p.classList.toggle('zoom')};
lb.addEventListener('close',()=>{pin=null;EX[li].scrollIntoView({block:'center'})});
// ---- commandes
$('#seg').onclick=e=>{const b=e.target.closest('button');if(b)mode(b.dataset.i,1)};
ca.onchange=()=>ann(ca.checked);$('#taille').oninput=e=>taille(e.target.value,1);
$('#baide').onclick=()=>$('#aide').showModal();$('#haut').onclick=()=>scrollTo(0,0);
$('#filtre').oninput=e=>{const q=e.target.value.toLowerCase();tl.forEach(a=>a.hidden=!a.textContent.toLowerCase().includes(q))};
D.addEventListener('keydown',e=>{if(e.ctrlKey||e.metaKey||e.altKey)return;const t=e.target,k=e.key.length===1?e.key.toLowerCase():e.key;
  if(/^(INPUT|TEXTAREA)$/.test(t.tagName)&&t.type!=='checkbox'&&t.type!=='range'){if(k==='Escape')t.blur();return}
  if($('#aide').open||$('#exp').open)return;
  if(e.code==='Numpad2'||e.code==='Numpad8'){const s=e.code==='Numpad2'?1:-1;if(lb.open)lsec(s);else aller(cur+s);e.preventDefault();return}  // pavé numérique : 2 = valeur suivante (bas), 8 = précédente (haut) — demande utilisateur 2026-12-03
  const n=IND[+k-1];let f=1;
  if(k==='a')ann(!ca.checked);else if(k==='?')$('#aide').showModal();
  else if(lb.open){const j=IND.indexOf(lind),m=IND.length;
    if(k==='ArrowRight'){lind=IND[(j+1)%m];lmaj()}else if(k==='ArrowLeft'){lind=IND[(j+m-1)%m];lmaj()}
    else if(k==='ArrowDown')lpas(1);else if(k==='ArrowUp')lpas(-1);
    else if(k==='p')epingler();else if(n){lind=n;lmaj()}else f=0}
  else if(k==='0')mode('',1);else if(n)mode(n,1);
  else if(k==='+'||k==='=')taille((etat.t||380)+60,1);else if(k==='-')taille((etat.t||380)-60,1);
  else if(k==='/')$('#filtre').focus();
  else if(k==='Enter'&&t.tagName!=='BUTTON'&&t.tagName!=='A'){const x=S[cur]&&$('.ex',S[cur]);if(x)ouvrir(x)}
  else if({g:'garder',i:'ignorer',n:'nouvelle'}[k]&&S[cur]&&S[cur].dataset.v!==undefined)decider(S[cur],{g:'garder',i:'ignorer',n:'nouvelle'}[k]);
  else f=0;
  if(f)e.preventDefault()});
// ---- carte de situation : Leaflet incrusté, fond en ligne sans clé (Esri, comme le site des zones) ; hors ligne il reste
// les contours et un message — rien ici ne doit pouvoir casser la page
(function(){const c=$('#carte');if(!c)return;const msg=$('#cmsg');
  try{const tx=s=>{const e=D.createElement('span');e.textContent=s;return e},cs=n=>getComputedStyle(D.documentElement).getPropertyValue(n).trim();
    const m=L.map('cmap',{keyboard:false,scrollWheelZoom:false,zoomSnap:.5});m.attributionControl.setPrefix(false);
    L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}',{maxZoom:18,attribution:'fond © Esri, HERE, Garmin, © OpenStreetMap'})
      .on('tileerror',()=>{msg.hidden=false}).addTo(m);
    const e=CARTE.emprise,bb=L.latLngBounds([[e[1],e[0]],[e[3],e[2]]]),tout=L.latLngBounds(bb.getSouthWest(),bb.getNorthEast());
    L.rectangle(bb,{color:cs('--ac'),weight:2,fillOpacity:.06,interactive:false}).addTo(m);
    const pt=(x,coul,txt)=>{tout.extend([x[0],x[1]]);return L.circleMarker([x[0],x[1]],{radius:5,color:'#fff',weight:1.5,fillColor:coul,fillOpacity:1}).addTo(m).bindTooltip(tx(txt))};
    CARTE.refs.forEach(x=>pt(x,cs('--ok'),'RÉFÉRENCE — '+x[2]+' · '+x[3]+' · fid '+x[4]));
    CARTE.ex.forEach(x=>pt(x,cs('--ac'),'ZONE ÉTUDIÉE · '+x[2]+' · fid '+x[3]+' (clic : aller à la valeur)').on('click',()=>{location.hash=x[4]}));
    const cadrer=b=>m.fitBounds(b,{padding:[20,20],maxZoom:11});let pret=false;
    const ouvrir=()=>{m.invalidateSize();if(!pret){pret=true;cadrer(bb)}};
    $('#czone').onclick=()=>cadrer(bb);$('#ctout').onclick=()=>cadrer(tout);$('#ctout').hidden=!CARTE.refs.length;
    m.on('click',()=>m.scrollWheelZoom.enable());m.on('mouseout',()=>m.scrollWheelZoom.disable());
    c.addEventListener('toggle',()=>{etat.carte=c.open;sauver();if(c.open)ouvrir()});
    if(etat.carte===false)c.open=false;else ouvrir();
  }catch(err){msg.hidden=false;msg.textContent='carte indisponible ('+err.message+')'}})();
addEventListener('scroll',espion,{passive:true});addEventListener('resize',espion);
ann(etat.ann!==false);taille(etat.t);mode(etat.ind);espion();
if(location.hash&&$(location.hash))$(location.hash).scrollIntoView();"""


def ex_html(e: dict, ref: bool = False) -> str:
    cap = (f'<b>{escape(e.get("zone", ""))} · ' if ref else "<b>") + f'fid {e["fid"]}</b> · {escape(e["taille"])}'
    cap += "".join(f" · {escape(k)} : {escape(v)}" for k, v in e.get("legende", {}).items() if v)
    # légende de CHAQUE image (demande utilisateur 2026-11-25) : ce que montre chaque couleur
    rouge = escape(e.get("rouge") or "entité")
    leg = [f'<span style="color:#e34948">■ rouge = {rouge} (fid {e["fid"]})</span>']
    if e.get("recadre"):
        leg.append("vue centrée sur le plus petit des deux (l'autre, bien plus grand, déborde du cadre)")
    if e.get("bleu"):
        leg.append(f'<span style="color:#2a78d6">■ bleu = {escape(e["bleu"])}</span>')
    if e.get("vois"):
        det = ", ".join(f"{escape(k)} {n}" for k, n in e.get("vois_types", {}).items())
        leg.append(f'<span style="color:#f0a020">┅ tireté orange = {e["vois"]} autre(s) annotation(s) dans la vue' + (f" ({det})" if det else "") + "</span>")
    # origine évidente au premier coup d'œil (demande utilisateur 2026-12-03) : bleu = zone étudiée, vert = référence d'une autre zone
    org = f'<span class="org rf">RÉFÉRENCE — {escape(e.get("zone", ""))}</span>' if ref else '<span class="org et">ZONE ÉTUDIÉE</span>'
    cap = f'<div class="c1">{org}{cap}</div><div class="c2">{" · ".join(leg)}</div>'
    W, H, bar = e["W"], e["H"], e["bar_px"]
    pans = "".join(
        f'<div class="p{" refer" if ref else ""}" data-i="{p["indice"]}"><img loading="lazy" width="{W}" height="{H}" src="{escape(p["img"])}" alt="">'
        f'<svg class="ann" viewBox="0 0 {W} {H}">{e["svg"]}</svg>'
        f'<svg class="sc" viewBox="0 0 {W} {H}"><rect x="6" y="{H - 10}" width="{bar:.0f}" height="4" fill="#111"/><text x="{6 + bar / 2:.0f}" y="{H - 14}" font-size="11" text-anchor="middle" fill="#111" stroke="#fff" stroke-width="2" paint-order="stroke">50 m</text></svg>'
        f'<span class="t">{escape(TITRES.get(p["indice"], p["indice"]))}</span>'
        + (f'<span class="o">RÉF. {escape(e.get("zone", ""))}</span>' if ref else "") + '</div>' for p in e["panneaux"])
    return f'<div class="ex{" refer" if ref else ""}"><div class="cap">{cap}</div><div class="panels">{pans}</div></div>'


def page(out: Path, vecteur: str, champ: str, sections: list[dict], n: int, props: dict, refs: dict, indices: list[str],
         ens: list[dict] | None = None, distance: float = 0, carte: dict | None = None, defs: dict | None = None,
         couverture: bool = False) -> None:
    # présentation (2026-12-03) : sommaire latéral, un indice à la fois (1-6) ou tous (0), vue agrandie, décisions — tout
    # est dans CSS/JS/AIDE, la page reste autonome (file://, aucun appel réseau)
    # « i » par valeur (demande utilisateur 2026-12-03) : définition + composition, depuis --definitions
    info = lambda v: (f'<details class="def"><summary title="définition de la classe">i</summary>'
                      f'<div>{escape((defs or {}).get(v, "")).replace(chr(10), "<br>")}</div></details>') if (defs or {}).get(v) else ""
    exs_html = lambda l, ref=False: f'<div class="exs">{"".join(ex_html(x, ref) for x in l)}</div>'
    toc = f'<a href="#ensembles"><span class="v"><b>ensembles</b></span><span class="n">{len(ens)}</span></a>' if ens else ""
    body = []
    if ens:
        lignes = "".join(f'<tr><td class="a"><a href="#e-{normalize(e["a"])}-{normalize(e["b"])}">{escape(e["a"])}</a></td><td class="bb">{escape(e["b"])}</td><td>{e["n"]} paire(s)</td><td>{e["suit"]} où l&#39;un suit le contour de l&#39;autre (&gt; 80 %, doublon probable)</td></tr>' for e in ens)
        html = (f'<section id="ensembles"><h2>Ensembles <span class="n">entités de types DIFFÉRENTS à moins de {distance:.0f} m '
                f'(un même site tracé en plusieurs couches ?) — rouge = 1re valeur, bleu = 2e</span></h2><table class="ens">{lignes}</table>')
        for e in ens:
            if e["exemples"]:
                sens = SENS_PAIRES.get(frozenset((normalize(e["a"]), normalize(e["b"]))), "")
                html += (f'<h3 id="e-{normalize(e["a"])}-{normalize(e["b"])}">{escape(e["a"])} + {escape(e["b"])} ({e["n"]})'
                         + (f' — <span style="text-transform:none">{escape(sens)}</span>' if sens else "") + '</h3>') + exs_html(e["exemples"])
        body.append(html + "</section>")
    for s in sections:
        prop = props.get(s["valeur"], "")
        ids = [p.strip() for p in prop.split("|") if p.strip()] if prop else []
        badge = f'<span class="prop">→ {escape(ids[0])}</span>' if ids else ""
        n_ref = sum(len(refs.get(ent) or []) for ent in ids if ent != "ignorer")
        toc += (f'<a href="#{s["id"]}"><span class="v">{escape(s["valeur"])}'
                + (f'<span class="pr{" ign" if ids[0] == "ignorer" else ""}">→ {escape(ids[0])}</span>' if ids else "")
                + (f'<span class="rf">{n_ref} référence(s)</span>' if n_ref else "")
                + f'</span><span class="n">{s["effectif"]}</span></a>')
        exs = exs_html(s["exemples"]) if s["exemples"] else '<p class="vide">aucun exemple lisible (hors MNT ?)</p>'
        html = (f'<section id="{s["id"]}" data-v="{escape(s["valeur"])}" data-n="{s["effectif"]}" data-p="{escape(" | ".join(ids))}">'
                f'<h2>{escape(s["valeur"])} <span class="n">{s["effectif"]} entité(s)</span>{badge}{info(s["valeur"])}<span class="pal">{PALIERS[palier(ids[0] if ids else None)]}</span></h2>{exs}')
        for ent in ids:
            if ent == "ignorer":
                continue
            ex = refs.get(ent) or []
            html += f'<h3 class="hr">référence (autres zones) : {escape(ent)}' + (f' <span class="ref">{", ".join(sorted({escape(e["zone"]) for e in ex}))}</span>' if ex else "") + "</h3>"
            html += exs_html(ex, True) if ex else '<p class="vide">aucune zone n\'a de couche de ce nom avec un MNT (nouvelle catégorie ?)</p>'
        body.append(html + "</section>")
    bloc_carte = scripts = ""
    if carte:  # carte de situation : Leaflet incrusté (aucun fichier à côté), seul le fond de carte demande une connexion
        ljs = (LEAFLET / "leaflet.js").read_text(encoding="utf-8")
        lcss = (LEAFLET / "leaflet.css").read_text(encoding="utf-8")
        assert "</script" not in ljs.lower() and "</style" not in lcss.lower(), "Leaflet : balise fermante dans la bibliothèque incrustée"
        w, s_, e_, n_ = carte["emprise"]
        bloc_carte = (f'<details id="carte" open><summary>Carte de situation <span>— zone étudiée : {(s_ + n_) / 2:.3f}° N, {(w + e_) / 2:.3f}° E'
                      f' · {len(carte["ex"])} exemple(s) · {len(carte["refs"])} référence(s)</span></summary><div class="cw"><div id="cmap"></div><div class="cl">'
                      '<p><i class="em"></i>emprise des entités de la zone étudiée</p><p><i></i>exemples montrés (zone étudiée) — clic : aller à la valeur</p>'
                      '<p><i class="rf"></i>exemples de référence (autres zones du corpus)</p>'
                      '<p><button id="czone">zone étudiée</button> <button id="ctout">tout, références comprises</button></p>'
                      '<p class="vide">Clic dans la carte pour zoomer à la molette.</p>'
                      '<p id="cmsg" hidden>Fond de carte indisponible (hors ligne ?) : seuls les contours et les points sont affichés.</p></div></div></details>')
        scripts = (f'<style>{lcss}</style><script>{ljs}</script>'
                   f'<script>const CARTE={json.dumps(carte, ensure_ascii=False, separators=(",", ":")).replace("</", "<" + chr(92) + "/")}</script>')
    html = (f'<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>Galerie {escape(champ)} — {escape(Path(vecteur).name)}</title><style>{CSS}</style></head><body>'
            f'<header><h1>Galerie de jugement — champ {escape(champ)}</h1><div class="m">{escape(Path(vecteur).name)} · {len(sections)} valeurs · jusqu\'à {n} exemples par valeur · '
            f'contour rouge = entité (touche A) · bandeau bleu = zone étudiée, vert = référence d\'une autre zone · échelle 50 m · '
            + ('panneau « couverture » = qualité du LiDAR (produit COUVERTURE du plugin ; rouge = moins de 30 % de cellules 1 m '
               'avec un point sol, bleu nuit = hors calcul), zone étudiée seulement' if couverture else
               '<b>couverture LiDAR non disponible</b> pour cette zone (pas de nuage de points classé, ou pas encore calculée)')
            + '</div>'
            f'<div class="outils"><span class="seg" id="seg" title="indice affiché : touches 1 à 6, 0 = tous"></span>'
            f'<label><input type="checkbox" id="ann" checked> annotations <kbd>A</kbd></label>'
            f'<label>taille <input type="range" id="taille" min="200" max="900" step="20" value="380"></label>'
            f'<span>pavé num. <kbd>2</kbd><kbd>8</kbd> valeur suivante / précédente</span>'
            f'<button id="bexp">décisions</button><button id="baide" title="raccourcis clavier">? raccourcis</button></div></header>'
            f'<div class="page"><nav class="toc"><input id="filtre" placeholder="filtrer les valeurs ( / )">{toc}</nav><main>{bloc_carte}{"".join(body)}</main></div>'
            f'{AIDE}{scripts}<script>{JS}</script></body></html>')
    (out / "index.html").write_text(html, encoding="utf-8")


# ---------------------------------------------------------------- main
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("vecteur")
    ap.add_argument("--champ", required=True, help="champ dont chaque valeur distincte reçoit sa section")
    ap.add_argument("--mnt", required=True, help="dossier de dalles (nom _<X>_<Y>_, coin NW) ou raster/VRT")
    ap.add_argument("--out", default=None, help="dossier de sortie (défaut audits/<nom du dossier>/galerie_<champ>/)")
    ap.add_argument("--n", type=int, default=3, help="exemples par valeur")
    ap.add_argument("--ref-n", type=int, default=2, help="exemples de référence par zone")
    ap.add_argument("--ref-zones", type=int, default=2, help="zones de référence par entité")
    ap.add_argument("--fenetre", type=float, default=300.0, help="côté minimal de la fenêtre (m)")
    ap.add_argument("--fenetre-max", type=float, default=1000.0, help="côté maximal ; entités plus larges écartées")
    ap.add_argument("--indices", nargs="*", default=INDICES, choices=INDICES + INDICES_OPTION,
                    help="planche, dans l'ordre standard ; « mstp » en plus = MSTP de la chaîne du plugin (lu avec 200 m de marge)")
    ap.add_argument("--couche", default=None)
    ap.add_argument("--legende", nargs="*", default=[], help="champs affichés en légende")
    ap.add_argument("--propositions", default=None, help="JSON {valeur: 'entite[|entite_ref ...]'}")
    ap.add_argument("--definitions", default=None, help="JSON {valeur: 'texte'} : définition affichée par un « i » à côté de chaque valeur")
    ap.add_argument("--references-auto", default=None, help="racine zones (lit inventaire.json)")
    ap.add_argument("--references", default=None, help="JSON {entite: [{vecteur, couche, mnt, zone}]}")
    ap.add_argument("--valeurs", nargs="*", default=None, help="ne traiter que ces valeurs")
    ap.add_argument("--zone", default=None, help="id de la zone auditée : exclue des références automatiques")
    ap.add_argument("--ensembles", type=float, default=20.0, metavar="M",
                    help="section des paires de valeurs différentes à moins de M m (0 = sans)")
    ap.add_argument("--couverture", default=None, help="raster COUVERTURE du plugin (couverture.vrt de tools/couverture_lidar.py, "
                    "même CRS que le vecteur) : panneau « couverture » sur les exemples de la zone étudiée ; absent = la page dit "
                    "« couverture non disponible »")
    ap.add_argument("--paralleles", type=int, default=4)
    ap.add_argument("--max-index", type=int, default=MAX_INDEX_OUVERTURE,
                    help="rasters sans grille dans le nom indexés au plus (fenêtres MNT locales d'une galerie multi-pays : relever)")
    ap.add_argument("--ouvrir", action="store_true", help="ouvrir index.html dans le navigateur")
    a = ap.parse_args(argv)
    if rvt is None and any(i in a.indices for i in ("svf", "ld", "cvat")):
        print("ATTENTION : rvt introuvable (plugin rvt-qgis absent) : planche limitée à ombrage + relief local", flush=True)
    indices = [i for i in INDICES + INDICES_OPTION if i in a.indices]

    g = gpd.read_file(a.vecteur, layer=a.couche) if a.couche else gpd.read_file(a.vecteur)
    if a.champ not in g.columns:
        raise SystemExit(f"champ {a.champ} absent ; champs : {list(g.columns)}")
    globals()["MAX_INDEX_OUVERTURE"] = a.max_index  # lu par SourceMNT (sources de référence comprises)
    src = SourceMNT(a.mnt)
    # défaut : à côté des sorties de `python -m audit` (nom normalisé du DOSSIER de la livraison, pas du fichier)
    out = Path(a.out) if a.out else Path(__file__).resolve().parents[1] / "audits" / (normalize(Path(a.vecteur).resolve().parent.name) or "dataset") / f"galerie_{normalize(a.champ)}"
    (out / "img").mkdir(parents=True, exist_ok=True)
    props = json.load(open(a.propositions, encoding="utf-8")) if a.propositions else {}
    sel = exemples(g, a.champ, a.n, a.fenetre_max, a.valeurs)
    prem = lambda v: ((props.get(v) or "").split("|")[0].strip() or None)
    sel = sorted(sel, key=lambda s: (palier(prem(s[0])), -s[1]))  # tri stable : effectif décroissant à palier égal

    entites = {p.strip() for val, _, _ in sel for p in (props.get(val) or "").split("|") if p.strip() and p.strip() != "ignorer"}
    refs_def = json.load(open(a.references, encoding="utf-8")) if a.references else {}
    if a.references_auto:
        for ent, lst in references_auto(a.references_auto, entites - set(refs_def), a.ref_zones, a.zone).items():
            refs_def[ent] = lst
    sources_ref, taches_ref = {}, []
    for ent, lst in refs_def.items():
        if ent not in entites:
            continue
        for r in lst:
            try:
                gr = gpd.read_file(r["vecteur"], layer=r["couche"], rows=LIGNES_REFERENCE)
                sr = sources_ref.setdefault(r["mnt"], SourceMNT(r["mnt"]))
            except Exception as e:  # noqa: BLE001
                print(f"  référence {ent} / {r.get('zone')} ignorée : {str(e)[:80]}", flush=True)
                continue
            print(f"  référence {ent} / {r['zone']} : {len(gr)} entités lues, MNT {os.path.basename(r['mnt'])}", flush=True)
            for i, fid in enumerate(choisir(gr, list(gr.index), a.ref_n, a.fenetre_max)):
                taches_ref.append((ent, r["zone"], i, gr, fid, sr))
    print(f"{len(taches_ref)} planches de référence à rendre pour {len(entites)} entités", flush=True)

    def rendre(g_, src_, fid, base, legende, autre=None, rouge=None, bleu=None):
        row = g_.loc[fid]
        geom = row.geometry
        b = geom.union(autre).bounds if autre is not None else geom.bounds
        recadre = False
        if autre is not None:  # petit objet dans une très grande emprise (cellule détectée dans un parcellaire de 1,4 km,
            # Veluwe 2026-11-30) : vue centrée sur le PETIT, la grande n'apparaît qu'en partie — sinon illisible
            ext = lambda x: max(x.bounds[2] - x.bounds[0], x.bounds[3] - x.bounds[1])
            petit, grand = (geom, autre) if ext(geom) <= ext(autre) else (autre, geom)
            if ext(grand) > 3 * max(ext(petit), a.fenetre / 1.3):
                b, recadre = petit.bounds, True
        cote = max(a.fenetre, 1.3 * max(b[2] - b[0], b[3] - b[1]))
        if cote > 3 * a.fenetre_max:  # ouvrage de plusieurs km (Danevirke…) : planche ingérable en mémoire, on saute
            print(f"  fid {fid} : entité de {cote / 1.3:.0f} m > 3 × --fenetre-max, planche sautée", flush=True)
            return None
        cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        emp = (cx - cote / 2, cy - cote / 2, cx + cote / 2, cy + cote / 2)
        # CACHE D'IMAGES (2026-11-25) : les pixels ne dépendent que de (MNT, fenêtre, indices, recette) ; contours,
        # couleurs et légendes sont un calque SVG. Une image déjà rendue est réutilisée : régénérer après un changement
        # de mapping, de légende ou d'ensembles ne coûte que la page. Changer une recette d'indice = monter RECETTE.
        cle = hashlib.sha1(f"{os.path.abspath(src_.chemin)}|{','.join(f'{v:.1f}' for v in emp)}|{','.join(indices)}|{RECETTE}"
                           .encode()).hexdigest()[:16]
        meta = out / "img" / f"c_{cle}.json"
        if meta.exists():
            m = json.loads(meta.read_text(encoding="utf-8"))
            if all((out / "img" / f"c_{cle}_{i}.png").exists() for i in m["indices"]):
                pans = [{"indice": i, "img": f"img/c_{cle}_{i}.png"} for i in m["indices"]]
                W, H = m["W"], m["H"]
                base = None
        if base is not None:
            try:
                z = src_.lire(*emp)
                if "mstp" in indices and z is not None and not src_.est_ld:
                    m = MARGE_MSTP_M
                    zg = src_.lire(emp[0] - m, emp[1] - m, emp[2] + m, emp[3] + m)
            except OSError as e:  # DriveFS qui meurt en cours de route : on signale, on continue
                print(f"  lecture MNT impossible pour fid {fid} ({str(e)[:60]})", flush=True)
                return None
            if z is None:  # pas de mise en cache du vide : des dalles peuvent arriver ensuite (vécu 2026-11-26, mines)
                return None
            pans, W, H = [], 0, 0
            rendus = planche(z, src_, [i for i in indices if i != "mstp"])
            if "mstp" in indices and not src_.est_ld and zg is not None:
                import generer_ld  # MSTP = chaîne du plugin chargée telle quelle (parité tests/test_mstp_vs_plugin.py)
                nd = -99999.0
                bloc, _ = generer_ld.mstp_plugin(np.where(np.isnan(zg), nd, zg).astype("float32"), nd, src_.res)
                c = int(round(MARGE_MSTP_M / src_.res))
                rendus.append(("mstp", bloc[:, c:c + z.shape[0], c:c + z.shape[1]]))
            for ind, img in rendus:
                W, H = png(img, out / "img" / f"c_{cle}_{ind}.png")
                pans.append({"indice": ind, "img": f"img/c_{cle}_{ind}.png"})
            meta.write_text(json.dumps({"indices": [p["indice"] for p in pans], "W": W, "H": H}), encoding="utf-8")
        if a.couverture and g_ is g:  # zone étudiée seulement ; cache à part : ajouter la couverture ne refait pas les indices
            cv = hashlib.sha1(f"{os.path.abspath(a.couverture)}|{','.join(f'{v:.1f}' for v in emp)}|{W}x{H}".encode()).hexdigest()[:16]
            fc = out / "img" / f"v_{cv}_couverture.png"
            if fc.exists() or png_couverture(a.couverture, emp, W, H, fc):
                pans = pans + [{"indice": "couverture", "img": f"img/{fc.name}"}]
        leg = {k: str(row[k]) for k in legende if k in row.index and str(row[k]) not in ("None", "nan")}
        # voisines dans la fenêtre : 2 enclos proches = UNE vignette qui montre les deux (demande utilisateur 2026-11-24)
        ivois = [k for k in g_.index[g_.sindex.query(box(*emp))]
                 if k != fid and (autre is None or not g_.geometry[k].equals(autre))]
        vois = [g_.geometry[k] for k in ivois]
        vt = {}
        if a.champ in g_.columns:
            for k in ivois:
                v = str(g_.at[k, a.champ]).strip()
                vt[v] = vt.get(v, 0) + 1
        ctx = f'<g class="c">{"".join(svg_geom(v, emp, W, H) for v in vois)}</g>' if vois else ""
        return {"fid": int(fid), "ll": vers_wgs84(g_.crs, cx, cy), "panneaux": pans, "W": W, "H": H, "vois": len(vois), "vois_types": vt, "rouge": rouge, "bleu": bleu, "recadre": recadre,
                "bar_px": 50.0 / cote * W,
                "svg": ctx + svg_geom(geom, emp, W, H) + (f'<g class="b">{svg_geom(autre, emp, W, H)}</g>' if autre is not None else ""),
                "taille": f"{b[2] - b[0]:.0f} × {b[3] - b[1]:.0f} m", "legende": leg}

    ens = []
    if a.ensembles > 0:
        for va, vb, l in ensembles(g, a.champ, a.ensembles):
            k = len(l) if len(l) <= 6 else 3  # paire rare : tous ses cas (Quédillac manquait parmi les 4 « enceinte + motte »)
            choix = [l[int(round(j * (len(l) - 1) / max(k - 1, 1)))] for j in range(k)]
            n_suit = sum(suit_contour(g.geometry[i], g.geometry[j]) > 0.8 for i, j in l)
            ens.append({"a": va, "b": vb, "n": len(l), "suit": n_suit, "choix": list(dict.fromkeys(choix)), "exemples": []})
        print(f"{len(ens)} paires de valeurs voisines à moins de {a.ensembles:.0f} m", flush=True)
    taches = [(val, i, fid) for val, _, idx in sel for i, fid in enumerate(idx)]
    print(f"{len(taches)} planches à rendre pour {len(sel)} valeurs", flush=True)
    with ThreadPoolExecutor(max_workers=a.paralleles) as ex:
        res = list(ex.map(lambda t: (t[0], rendre(g, src, t[2], f"{normalize(t[0])[:40] or 'vide'}_{t[1]}_{t[2]}", a.legende,
                                                   rouge=t[0])), taches))
        res_ens = list(ex.map(lambda t: (t[0], rendre(g, src, t[1][0], f"ens_{t[0]}_{t[1][0]}_{t[1][1]}", a.legende, g.geometry[t[1][1]],
                                                      rouge=ens[t[0]]["a"], bleu=f'{ens[t[0]]["b"]} (fid {t[1][1]})')),
                              [(k, c) for k, e in enumerate(ens) for c in e["choix"]]))
        res_ref = list(ex.map(lambda t: (t[0], t[1], rendre(t[3], t[5], t[4], f"ref_{normalize(t[0])}_{normalize(t[1])}_{t[2]}_{t[4]}", [],
                                                            rouge=f"{t[0]} (référence {t[1]})")), taches_ref))
    par_val = {}
    for val, e in res:
        par_val.setdefault(val, [])
        if e:
            par_val[val].append(e)
    refs = {}
    for ent, zone, e in res_ref:
        if e:
            refs.setdefault(ent, []).append(dict(zone=zone, **e))
    sections = [{"id": f"v-{k}-{normalize(val)[:50] or 'vide'}", "valeur": val, "effectif": eff, "exemples": par_val.get(val, [])}
                for k, (val, eff, _) in enumerate(sel)]
    for k, e in res_ens:
        if e:
            ens[k]["exemples"].append(e)
    carte = None
    if g.crs is not None and len(g):  # carte de situation en tête de page : emprise des entités, exemples montrés, références
        bx = g.total_bounds
        coins = [vers_wgs84(g.crs, x, y) for x in (bx[0], bx[2]) for y in (bx[1], bx[3])]
        if all(coins):
            carte = {"emprise": [min(c[1] for c in coins), min(c[0] for c in coins), max(c[1] for c in coins), max(c[0] for c in coins)],
                     "ex": [[*e["ll"], s["valeur"], e["fid"], s["id"]] for s in sections for e in s["exemples"] if e.get("ll")],
                     "refs": [[*e["ll"], e["zone"], ent, e["fid"]] for ent, l in refs.items() for e in l if e.get("ll")]}
    page(out, a.vecteur, a.champ, sections, a.n, props, refs, indices, ens, a.ensembles, carte,
         json.load(open(a.definitions, encoding="utf-8")) if a.definitions else None, bool(a.couverture))
    n_img = sum(len(s["exemples"]) for s in sections)
    n_ref = sum(len(v) for v in refs.values())
    print(f"galerie : {out / 'index.html'}\n  {len(sections)} valeurs, {n_img} planches ({len(taches) - n_img} hors MNT), "
          f"{n_ref} planches de référence pour {len(refs)} entités ({len(entites - set(refs))} sans référence) ; indices : {', '.join(TITRES[i] for i in indices if rvt or i in ('ombrage', 'relief'))}")
    if a.ouvrir:
        webbrowser.open((out / "index.html").as_uri())
    return 0


if __name__ == "__main__":
    sys.exit(main())
