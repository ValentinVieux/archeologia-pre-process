# -*- coding: utf-8 -*-
"""Galerie de jugement d'un audit : des exemples de chaque valeur d'un champ, découpés sur le relief,
suivis d'exemples de la ou des classes de rapprochement proposées, pris dans les autres zones.

Usage :
    .venv\\Scripts\\python.exe tools\\galerie_audit.py <vecteur> --champ <Type> --mnt <dalles|raster>
        [--propositions <json>] [--references-auto <racine zones>] [--references <json>]
        [--out <dossier>] [--n 3] [--ref-n 2] [--ref-zones 2] [--fenetre 300] [--fenetre-max 1000]
        [--couche <nom>] [--legende <champ> ...] [--valeurs <v> ...] [--ouvrir]

Pour chaque valeur distincte du champ (effectif décroissant) : N exemples pris à intervalles réguliers
dans l'ordre des entités (déterministe, sans tirage), puis, si une proposition existe pour la valeur,
jusqu'à ref-n exemples de chaque entité de rapprochement dans jusqu'à ref-zones zones. Un exemple =
OMBRAGE (azimut 315°, 45°) + RELIEF LOCAL (MNT - moyenne glissante 10 m, ±0,5 m), contour rouge de
l'entité, échelle de 50 m ; un raster 8 bits (LD livré) est affiché tel quel.

`--mnt` : dossier (parcouru récursivement) de dalles nommées <prefixe>_<X>_<Y>_… (X, Y en km, coin
NORD-OUEST, convention IGN — noms sans grille : indexés par leurs emprises) ou raster/VRT unique.
`--propositions` : JSON {valeur: "entite[|entite_de_reference ...]"} — le premier id est la
proposition affichée en badge, tous servent à chercher des références ; "ignorer" = pas de référence.
`--references-auto` : lit <racine>/inventaire.json (tools/inventaire_donnees.py) et prend, pour chaque
entité, les zones dont le GPKG courant porte une couche de ce nom et qui ont un dossier MNT dans raw/.
`--references` : JSON {entite: [{"vecteur", "couche", "mnt", "zone"}]} pour forcer les références.
Sortie : <out>/index.html + img/ (défaut audits/<nom-normalisé-du-vecteur>/galerie_<champ>/).
Lecture seule ; CPU seulement ; étape obligatoire de /audit-dataset avant toute question de mapping.
"""
from __future__ import annotations

import argparse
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
from rasterio.windows import from_bounds

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit.scan import normalize  # noqa: E402

NODATA_MIN = -1000.0
RX_DALLE = re.compile(r"_(\d{3,4})_(\d{4})_")
MAX_INDEX_OUVERTURE = 80  # dalles sans grille dans le nom : on ouvre chacune pour lire son emprise (DriveFS : ~1 s chacune)
LIGNES_REFERENCE = 2000  # entités lues par couche de référence (Verdun : 731 905 cratères, on n'en montre que 2)


# ---------------------------------------------------------------- MNT : dalles ou raster unique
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


# ---------------------------------------------------------------- rendus
def ombrage(z: np.ndarray, res: float, az: float = 315.0, alt: float = 45.0) -> np.ndarray:
    zz = np.where(np.isnan(z), np.nanmean(z), z)
    dy, dx = np.gradient(zz, res)
    slope = np.arctan(np.hypot(dx, dy))
    aspect = np.arctan2(-dx, dy)
    azr, altr = math.radians(360 - az + 90), math.radians(alt)
    hs = np.sin(altr) * np.cos(slope) + np.cos(altr) * np.sin(slope) * np.cos(azr - aspect)
    return np.clip(hs, 0, 1)


def relief_local(z: np.ndarray, res: float, rayon_m: float = 10.0, amp: float = 0.5) -> np.ndarray:
    from scipy.ndimage import uniform_filter
    zz = np.where(np.isnan(z), np.nanmean(z), z)
    k = max(3, int(rayon_m / res) * 2 + 1)
    lrm = zz - uniform_filter(zz, size=k, mode="nearest")
    return np.clip((lrm + amp) / (2 * amp), 0, 1)


def _tracer(ax, geom):
    for g in getattr(geom, "geoms", [geom]):
        if g.geom_type == "Polygon":
            x, y = g.exterior.xy
            ax.plot(x, y, color="#e34948", lw=1.2)
        elif g.geom_type == "LineString":
            x, y = g.xy
            ax.plot(x, y, color="#e34948", lw=1.2)
        elif g.geom_type == "Point":
            ax.plot(g.x, g.y, "o", mfc="none", mec="#e34948", ms=10, mew=1.5)
        else:
            _tracer(ax, g)


def vignette(z: np.ndarray, src: SourceMNT, emprise: tuple, geom, sortie: Path, titre: str) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    minx, miny, maxx, maxy = emprise
    if src.est_ld:
        panneaux = [(np.clip(np.nan_to_num(z, nan=float(np.nanmean(z))) / 255.0, 0, 1), "LD livré")]
    else:
        panneaux = [(ombrage(z, src.res), "ombrage 315°/45°"), (relief_local(z, src.res), "relief local ±0,5 m (r = 10 m)")]
    fig, axes = plt.subplots(1, len(panneaux), figsize=(4 * len(panneaux), 4.15), dpi=100, squeeze=False)
    for ax, (img, nom) in zip(axes[0], panneaux):
        ax.imshow(img, cmap="gray", vmin=0, vmax=1, extent=(minx, maxx, miny, maxy), interpolation="nearest")
        _tracer(ax, geom)
        ax.plot([minx + 10, minx + 60], [miny + 10, miny + 10], color="#111", lw=3)
        ax.text(minx + 35, miny + 16, "50 m", ha="center", va="bottom", fontsize=8, color="#111")
        ax.set_title(nom, fontsize=9)
        ax.set_xticks([]); ax.set_yticks([])
    fig.suptitle(titre, fontsize=9)
    fig.tight_layout()
    fig.savefig(sortie, dpi=100)
    plt.close(fig)


# ---------------------------------------------------------------- sélection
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


def references_auto(racine: str, entites: set[str], ref_zones: int) -> dict:
    """{entite: [{vecteur, couche, mnt, zone}]} depuis <racine>/inventaire.json."""
    inv = json.load(open(os.path.join(racine, "inventaire.json"), encoding="utf-8"))
    out = {}
    for ent in entites:
        cands = []
        for z in inv.get("zones", []):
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
header{position:sticky;top:0;background:#fcfcfb;border-bottom:1px solid #e1e0d9;padding:8px 16px;z-index:3}
header h1{font-size:16px;margin:0}header .m{color:#898781;font-size:12px}
.toc{display:flex;flex-wrap:wrap;gap:4px 10px;padding:8px 16px;font-size:12px;background:#fcfcfb;border-bottom:1px solid #e1e0d9}
.toc a{color:#2a78d6;text-decoration:none;white-space:nowrap}.toc a:hover{text-decoration:underline}
main{padding:12px 16px;max-width:1700px;margin:0 auto}
section{margin:0 0 18px;background:#fcfcfb;border:1px solid #e1e0d9;border-radius:8px;padding:10px 14px}
h2{font-size:16px;margin:0 0 6px}h2 .n{color:#52514e;font-weight:400;font-size:13px}
h3{font-size:13px;margin:10px 0 4px;color:#52514e;text-transform:uppercase;letter-spacing:.04em}
.prop{display:inline-block;background:#dfeafb;border-radius:10px;padding:1px 8px;font-size:12px;margin-left:8px}
.ref{display:inline-block;background:#dbf3ea;border-radius:10px;padding:1px 8px;font-size:12px;margin-left:6px}
.row{display:flex;flex-wrap:wrap;gap:10px}
figure{margin:0;width:800px;max-width:100%}figure.ld{width:400px}figure img{width:100%;display:block;border:1px solid #e1e0d9;border-radius:4px}
figure.refer img{border-color:#1baf7a}
figcaption{font-size:12px;color:#52514e;padding:2px 0 0}figcaption b{color:#0b0b0b}
.vide{color:#898781;font-size:12px}
@media(prefers-color-scheme:dark){body{background:#0d0d0d;color:#f0efec}header,.toc,section{background:#1a1a19;border-color:#2c2c2a}
h2 .n,h3,figcaption{color:#c3c2b7}figcaption b{color:#f0efec}.prop{background:#16304f}.ref{background:#123a2c}}"""


def fig_html(e: dict, ref: bool = False) -> str:
    cls = ("refer " if ref else "") + ("ld" if e.get("ld") else "")
    cap = f'<b>{escape(e.get("zone", ""))} · ' if ref else "<b>"
    cap += f'fid {e["fid"]}</b> · {escape(e["taille"])}' + "".join(f" · {escape(k)} : {escape(v)}" for k, v in e.get("legende", {}).items() if v)
    return f'<figure class="{cls}"><img loading="lazy" src="{escape(e["img"])}" alt=""><figcaption>{cap}</figcaption></figure>'


def page(out: Path, vecteur: str, champ: str, sections: list[dict], n: int, props: dict, refs: dict) -> None:
    toc = "".join(f'<a href="#{s["id"]}">{escape(s["valeur"])} <span style="color:#898781">{s["effectif"]}</span></a>' for s in sections)
    body = []
    for s in sections:
        prop = props.get(s["valeur"], "")
        ids = [p.strip() for p in prop.split("|") if p.strip()] if prop else []
        badge = f'<span class="prop">→ {escape(ids[0])}</span>' if ids else ""
        figs = "".join(fig_html(e) for e in s["exemples"]) or '<p class="vide">aucun exemple lisible (hors MNT ?)</p>'
        html = f'<section id="{s["id"]}"><h2>{escape(s["valeur"])} <span class="n">{s["effectif"]} entité(s)</span>{badge}</h2><div class="row">{figs}</div>'
        for ent in ids:
            if ent == "ignorer":
                continue
            ex = refs.get(ent) or []
            html += f'<h3>référence : {escape(ent)}' + (f' <span class="ref">{", ".join(sorted({escape(e["zone"]) for e in ex}))}</span>' if ex else "") + "</h3>"
            html += f'<div class="row">{"".join(fig_html(e, True) for e in ex)}</div>' if ex else '<p class="vide">aucune zone n\'a de couche de ce nom avec un MNT (nouvelle catégorie ?)</p>'
        body.append(html + "</section>")
    html = (f'<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>Galerie {escape(champ)} — {escape(Path(vecteur).name)}</title><style>{CSS}</style></head><body>'
            f'<header><h1>Galerie de jugement — champ {escape(champ)}</h1><div class="m">{escape(vecteur)} · {len(sections)} valeurs · jusqu\'à {n} exemples par valeur · '
            f'gauche : ombrage, droite : relief local ±0,5 m · contour rouge = entité · échelle 50 m · cadre vert = référence d\'une autre zone</div></header>'
            f'<div class="toc">{toc}</div><main>{"".join(body)}</main></body></html>')
    (out / "index.html").write_text(html, encoding="utf-8")


# ---------------------------------------------------------------- main
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("vecteur")
    ap.add_argument("--champ", required=True, help="champ dont chaque valeur distincte reçoit sa section")
    ap.add_argument("--mnt", required=True, help="dossier de dalles (nom _<X>_<Y>_, coin NW) ou raster/VRT")
    ap.add_argument("--out", default=None, help="dossier de sortie (défaut audits/<nom>/galerie_<champ>/)")
    ap.add_argument("--n", type=int, default=3, help="exemples par valeur")
    ap.add_argument("--ref-n", type=int, default=2, help="exemples de référence par zone")
    ap.add_argument("--ref-zones", type=int, default=2, help="zones de référence par entité")
    ap.add_argument("--fenetre", type=float, default=300.0, help="côté minimal de la fenêtre (m)")
    ap.add_argument("--fenetre-max", type=float, default=1000.0, help="côté maximal ; entités plus larges écartées")
    ap.add_argument("--couche", default=None)
    ap.add_argument("--legende", nargs="*", default=[], help="champs affichés en légende")
    ap.add_argument("--propositions", default=None, help="JSON {valeur: 'entite[|entite_ref ...]'}")
    ap.add_argument("--references-auto", default=None, help="racine zones (lit inventaire.json)")
    ap.add_argument("--references", default=None, help="JSON {entite: [{vecteur, couche, mnt, zone}]}")
    ap.add_argument("--valeurs", nargs="*", default=None, help="ne traiter que ces valeurs")
    ap.add_argument("--paralleles", type=int, default=4)
    ap.add_argument("--ouvrir", action="store_true", help="ouvrir index.html dans le navigateur")
    a = ap.parse_args(argv)

    g = gpd.read_file(a.vecteur, layer=a.couche) if a.couche else gpd.read_file(a.vecteur)
    if a.champ not in g.columns:
        raise SystemExit(f"champ {a.champ} absent ; champs : {list(g.columns)}")
    src = SourceMNT(a.mnt)
    out = Path(a.out) if a.out else Path(__file__).resolve().parents[1] / "audits" / (normalize(Path(a.vecteur).stem) or "dataset") / f"galerie_{normalize(a.champ)}"
    (out / "img").mkdir(parents=True, exist_ok=True)
    props = json.load(open(a.propositions, encoding="utf-8")) if a.propositions else {}
    sel = exemples(g, a.champ, a.n, a.fenetre_max, a.valeurs)

    # références : entités citées par les propositions des valeurs retenues
    entites = {p.strip() for val, _, _ in sel for p in (props.get(val) or "").split("|") if p.strip() and p.strip() != "ignorer"}
    refs_def = json.load(open(a.references, encoding="utf-8")) if a.references else {}
    if a.references_auto:
        for ent, lst in references_auto(a.references_auto, entites - set(refs_def), a.ref_zones).items():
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
    print(f"{len(taches_ref)} vignettes de référence à rendre pour {len(entites)} entités", flush=True)

    def rendre(g_, src_, fid, nom, titre, legende):
        row = g_.loc[fid]
        geom = row.geometry
        b = geom.bounds
        cote = max(a.fenetre, 1.3 * max(b[2] - b[0], b[3] - b[1]))
        cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        emp = (cx - cote / 2, cy - cote / 2, cx + cote / 2, cy + cote / 2)
        z = src_.lire(*emp)
        if z is None:
            return None
        vignette(z, src_, emp, geom, out / "img" / nom, titre)
        leg = {k: str(row[k]) for k in legende if k in row.index and str(row[k]) not in ("None", "nan")}
        return {"fid": int(fid), "img": f"img/{nom}", "taille": f"{b[2] - b[0]:.0f} × {b[3] - b[1]:.0f} m", "legende": leg, "ld": src_.est_ld}

    taches = [(val, i, fid) for val, _, idx in sel for i, fid in enumerate(idx)]
    print(f"{len(taches)} vignettes à rendre pour {len(sel)} valeurs", flush=True)
    with ThreadPoolExecutor(max_workers=a.paralleles) as ex:
        res = list(ex.map(lambda t: (t[0], rendre(g, src, t[2], f"{normalize(t[0])[:40] or 'vide'}_{t[1]}_{t[2]}.png", f"{t[0]} — fid {t[2]}", a.legende)), taches))
        res_ref = list(ex.map(lambda t: (t[0], dict(zone=t[1], **(rendre(t[3], t[5], t[4], f"ref_{normalize(t[0])}_{normalize(t[1])}_{t[2]}_{t[4]}.png", f"référence {t[0]} — {t[1]} — fid {t[4]}", []) or {}))), taches_ref))
    par_val = {}
    for val, e in res:
        par_val.setdefault(val, [])
        if e:
            par_val[val].append(e)
    refs = {}
    for ent, e in res_ref:
        if e.get("img"):
            refs.setdefault(ent, []).append(e)
    sections = [{"id": f"v-{k}-{normalize(val)[:50] or 'vide'}", "valeur": val, "effectif": eff, "exemples": par_val.get(val, [])}
                for k, (val, eff, _) in enumerate(sel)]
    page(out, a.vecteur, a.champ, sections, a.n, props, refs)
    n_img = sum(len(s["exemples"]) for s in sections)
    n_ref = sum(len(v) for v in refs.values())
    print(f"galerie : {out / 'index.html'}\n  {len(sections)} valeurs, {n_img} vignettes ({len(taches) - n_img} hors MNT), "
          f"{n_ref} vignettes de référence pour {len(refs)} entités ({len(entites - set(refs))} sans référence)")
    if a.ouvrir:
        webbrowser.open((out / "index.html").as_uri())
    return 0


if __name__ == "__main__":
    sys.exit(main())
