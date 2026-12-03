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
TITRES = {"ombrage": "ombrage 315°/45°", "relief": "relief local ±0,5 m", "svf": "SVF r10 m", "ld": "LD 5-10 m", "cvat": "VAT combiné", "mstp": "MSTP (plugin)", "ld_livre": "LD livré"}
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


# ---------------------------------------------------------------- page
CSS = """body{margin:0;background:#f9f9f7;color:#0b0b0b;font:14px/1.45 system-ui,-apple-system,"Segoe UI",sans-serif}
header{position:sticky;top:0;background:#fcfcfb;border-bottom:1px solid #e1e0d9;padding:8px 16px;z-index:3;display:flex;gap:16px;align-items:center;flex-wrap:wrap}
header h1{font-size:16px;margin:0}header .m{color:#898781;font-size:12px}header label{font-size:12px;color:#52514e;white-space:nowrap}
.toc{display:flex;flex-wrap:wrap;gap:4px 10px;padding:8px 16px;font-size:12px;background:#fcfcfb;border-bottom:1px solid #e1e0d9}
.toc a{color:#2a78d6;text-decoration:none;white-space:nowrap}.toc a:hover{text-decoration:underline}
main{padding:12px 16px;max-width:2300px;margin:0 auto}
section{margin:0 0 18px;background:#fcfcfb;border:1px solid #e1e0d9;border-radius:8px;padding:10px 14px}
h2{font-size:16px;margin:0 0 6px}h2 .n{color:#52514e;font-weight:400;font-size:13px}
h3{font-size:13px;margin:10px 0 4px;color:#52514e;text-transform:uppercase;letter-spacing:.04em}
.prop{display:inline-block;background:#dfeafb;border-radius:10px;padding:1px 8px;font-size:12px;margin-left:8px}
.ref{display:inline-block;background:#dbf3ea;border-radius:10px;padding:1px 8px;font-size:12px;margin-left:6px}
.ex{margin:6px 0 10px}.ex .cap{font-size:12px;color:#52514e;margin:0 0 3px}.ex .cap b{color:#0b0b0b}
.panels{display:flex;gap:6px;overflow-x:auto}
.p{position:relative;flex:0 0 auto;width:300px}.p img{width:100%;display:block;border:1px solid #e1e0d9;border-radius:3px}
.p.refer img{border-color:#1baf7a}.p svg{position:absolute;left:0;top:0;width:100%;height:100%;pointer-events:none}
.p .t{position:absolute;left:4px;top:3px;font-size:11px;background:rgba(252,252,251,.8);padding:0 4px;border-radius:3px;color:#0b0b0b}
.ann path,.ann circle{fill:none;stroke:#e34948;stroke-width:1.5}.ann .b path,.ann .b circle{stroke:#2a78d6}.ann .c path,.ann .c circle{stroke:#f0a020;stroke-width:1;stroke-dasharray:4 3}
.ens td{padding:1px 8px;font-size:13px}.ens .a{color:#e34948}.ens .bb{color:#2a78d6}
body.sans-ann .ann{display:none}
.vide{color:#898781;font-size:12px}
@media(prefers-color-scheme:dark){body{background:#0d0d0d;color:#f0efec}header,.toc,section{background:#1a1a19;border-color:#2c2c2a}
h2 .n,h3,.ex .cap,header label{color:#c3c2b7}.ex .cap b{color:#f0efec}.prop{background:#16304f}.ref{background:#123a2c}.p .t{background:rgba(26,26,25,.8);color:#f0efec}}"""

JS = """const B=document.body;const ca=document.getElementById('ann');
function maj(){B.classList.toggle('sans-ann',!ca.checked);document.querySelectorAll('input[data-i]').forEach(c=>{document.querySelectorAll('.p[data-i="'+c.dataset.i+'"]').forEach(p=>p.style.display=c.checked?'':'none')})}
ca.addEventListener('change',maj);document.querySelectorAll('input[data-i]').forEach(c=>c.addEventListener('change',maj));
document.addEventListener('keydown',e=>{if(e.key==='a'||e.key==='A'){ca.checked=!ca.checked;maj()}});"""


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
    cap += '<br>' + " · ".join(leg)
    W, H, bar = e["W"], e["H"], e["bar_px"]
    pans = "".join(
        f'<div class="p{" refer" if ref else ""}" data-i="{p["indice"]}"><img loading="lazy" src="{escape(p["img"])}" alt="">'
        f'<svg class="ann" viewBox="0 0 {W} {H}">{e["svg"]}</svg>'
        f'<svg class="sc" viewBox="0 0 {W} {H}"><rect x="6" y="{H - 10}" width="{bar:.0f}" height="4" fill="#111"/><text x="{6 + bar / 2:.0f}" y="{H - 14}" font-size="11" text-anchor="middle" fill="#111" stroke="#fff" stroke-width="2" paint-order="stroke">50 m</text></svg>'
        f'<span class="t">{escape(TITRES.get(p["indice"], p["indice"]))}</span></div>' for p in e["panneaux"])
    return f'<div class="ex"><div class="cap">{cap}</div><div class="panels">{pans}</div></div>'


def page(out: Path, vecteur: str, champ: str, sections: list[dict], n: int, props: dict, refs: dict, indices: list[str],
         ens: list[dict] | None = None, distance: float = 0) -> None:
    toc = ('<a href="#ensembles"><b>ensembles</b></a>' if ens else "") + "".join(f'<a href="#{s["id"]}">{escape(s["valeur"])} <span style="color:#898781">{s["effectif"]}</span></a>' for s in sections)
    body = []
    if ens:
        lignes = "".join(f'<tr><td class="a"><a href="#e-{normalize(e["a"])}-{normalize(e["b"])}">{escape(e["a"])}</a></td><td class="bb">{escape(e["b"])}</td><td>{e["n"]} paire(s)</td><td>{e["suit"]} où l&#39;un suit le contour de l&#39;autre (&gt; 80 %, doublon probable)</td></tr>' for e in ens)
        html = (f'<section id="ensembles"><h2>Ensembles <span class="n">entités de types DIFFÉRENTS à moins de {distance:.0f} m '
                f'(un même site tracé en plusieurs couches ?) — rouge = 1re valeur, bleu = 2e</span></h2><table class="ens">{lignes}</table>')
        for e in ens:
            if e["exemples"]:
                sens = SENS_PAIRES.get(frozenset((normalize(e["a"]), normalize(e["b"]))), "")
                html += (f'<h3 id="e-{normalize(e["a"])}-{normalize(e["b"])}">{escape(e["a"])} + {escape(e["b"])} ({e["n"]})'
                         + (f' — <span style="text-transform:none">{escape(sens)}</span>' if sens else "") + '</h3>') + "".join(ex_html(x) for x in e["exemples"])
        body.append(html + "</section>")
    for s in sections:
        prop = props.get(s["valeur"], "")
        ids = [p.strip() for p in prop.split("|") if p.strip()] if prop else []
        badge = f'<span class="prop">→ {escape(ids[0])}</span>' if ids else ""
        exs = "".join(ex_html(e) for e in s["exemples"]) or '<p class="vide">aucun exemple lisible (hors MNT ?)</p>'
        html = f'<section id="{s["id"]}"><h2>{escape(s["valeur"])} <span class="n">{s["effectif"]} entité(s)</span>{badge}</h2>{exs}'
        for ent in ids:
            if ent == "ignorer":
                continue
            ex = refs.get(ent) or []
            html += f'<h3>référence : {escape(ent)}' + (f' <span class="ref">{", ".join(sorted({escape(e["zone"]) for e in ex}))}</span>' if ex else "") + "</h3>"
            html += "".join(ex_html(e, True) for e in ex) if ex else '<p class="vide">aucune zone n\'a de couche de ce nom avec un MNT (nouvelle catégorie ?)</p>'
        body.append(html + "</section>")
    cases = "".join(f'<label><input type="checkbox" data-i="{i}" checked> {escape(TITRES[i])}</label>' for i in indices if rvt is not None or i in ("ombrage", "relief"))
    html = (f'<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>Galerie {escape(champ)} — {escape(Path(vecteur).name)}</title><style>{CSS}</style></head><body>'
            f'<header><h1>Galerie de jugement — champ {escape(champ)}</h1><div class="m">{escape(Path(vecteur).name)} · {len(sections)} valeurs · jusqu\'à {n} exemples par valeur · '
            f'contour rouge = entité (touche A) · cadre vert = référence d\'une autre zone · échelle 50 m</div>'
            f'<label><input type="checkbox" id="ann" checked> annotations</label>{cases}</header>'
            f'<div class="toc">{toc}</div><main>{"".join(body)}</main><script>{JS}</script></body></html>')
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
    ap.add_argument("--references-auto", default=None, help="racine zones (lit inventaire.json)")
    ap.add_argument("--references", default=None, help="JSON {entite: [{vecteur, couche, mnt, zone}]}")
    ap.add_argument("--valeurs", nargs="*", default=None, help="ne traiter que ces valeurs")
    ap.add_argument("--zone", default=None, help="id de la zone auditée : exclue des références automatiques")
    ap.add_argument("--ensembles", type=float, default=20.0, metavar="M",
                    help="section des paires de valeurs différentes à moins de M m (0 = sans)")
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
        return {"fid": int(fid), "panneaux": pans, "W": W, "H": H, "vois": len(vois), "vois_types": vt, "rouge": rouge, "bleu": bleu, "recadre": recadre,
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
    page(out, a.vecteur, a.champ, sections, a.n, props, refs, indices, ens, a.ensembles)
    n_img = sum(len(s["exemples"]) for s in sections)
    n_ref = sum(len(v) for v in refs.values())
    print(f"galerie : {out / 'index.html'}\n  {len(sections)} valeurs, {n_img} planches ({len(taches) - n_img} hors MNT), "
          f"{n_ref} planches de référence pour {len(refs)} entités ({len(entites - set(refs))} sans référence) ; indices : {', '.join(TITRES[i] for i in indices if rvt or i in ('ombrage', 'relief'))}")
    if a.ouvrir:
        webbrowser.open((out / "index.html").as_uri())
    return 0


if __name__ == "__main__":
    sys.exit(main())
