"""Extrait le MNT (terrain nu) d'une emprise depuis les services LiDAR OUVERTS (11 pays + 5 territoires italiens).

But : vignettes de tumulus de plusieurs pays pour la galerie, puis secteurs
d'entraînement. Une emprise (dans n'importe quel CRS) -> UN GeoTIFF float32 compressé,
NoData estampillé, CRS estampillé (jamais absent), dans le CRS NATIF du service et sur
sa grille native (emprise élargie au pixel entier) ; `--l93` reprojette en EPSG:2154 à
`--res` m en une seule passe bilinéaire (grille alignée, comme tools/mosaique_mnt.py) —
France et existant seulement : une NOUVELLE zone étrangère reste dans le CRS natif (règle
2026-11-16 ; L93 déforme hors de France et le rééchantillonnage lisse le micro-relief).

Backends (--pays) et accès (vérifiés le 2026-10-29) :
  fr     IGN MNT LiDAR HD 0,5 m, WMS-R GetMap image/geotiff (couche
         IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93), EPSG:2154, Etalab 2.0
  gb-eng Environment Agency, WCS 2.0.1 LIDAR Composite DTM 2022 1 m, EPSG:27700, OGL v3
  gb-wls DataMapWales, COG national DTM 1 m 2020-23 (/vsicurl/), EPSG:27700, OGL v3
  gb-sct Scottish Remote Sensing Portal, bucket S3 public srsp-open-data (dalles DTM
         par programme ; priorité : programme national 50 cm, côtier, phases 6->3,
         Orkney, Hébrides, HES, phases 2-1 à 1 m), EPSG:27700, OGL v3
  ie     GSI, dalles DTM zippées de l'index D:/veille_irlande/irlande_lidar_dalles_index.gpkg
         (logique de tools/telecharger_dalles_gsi.py, cache D:/veille_irlande/dalles/),
         EPSG:2157, CC BY 4.0
  de-sh  LVermGeo Schleswig-Holstein DGM1, dalles XYZ 1 km (index de masse GeoJSON),
         EPSG:25832, CC BY 4.0 (certificat incomplet côté serveur : truststore/Windows)
  nl     PDOK AHN DTM 0,5 m, WCS 2.0.1 dtm_05m, EPSG:28992, CC0
  be-vl  Digitaal Vlaanderen DHMV II DTM 1 m, WCS 2.0.1 (réponse multipart), EPSG:31370,
         Modellicentie Gratis Hergebruik
  no     Kartverket NHM DTM 1 m, WCS 1.0.0 nhm_dtm_topo_25833 (0 = mer/hors couverture),
         EPSG:25833, CC BY 4.0
  dk     SDFI DHM/Terræn 0,4 m, WCS Datafordeler dhm_wcs : clé GRATUITE exigée, variable
         d'environnement DATAFORDELER_APIKEY (compte à créer sur portal.datafordeler.dk)
  se     Lantmäteriet Markhöjdmodell 1 m, STAC stac-hojd collection dtm-cog : COG en
         Basic auth, compte Geotorget GRATUIT exigé, variables LANTMATERIET_USER et
         LANTMATERIET_PASSWORD ; EPSG:3006, CC BY 4.0
  it-toscana  Regione Toscana, Geoscopio cartoteca « Lidar 1:2000 » (RT/MATTM 2004-2017, ~11 300
         dalles 1,6 x 1,2 km, 1 m sauf 1 056 à 2 m ; lien lu par GetFeatureInfo), EPSG:3003,
         CC BY 4.0 (dalles RT) / CC BY-SA 3.0 IT (dalles MATTM). Le LiDAR 2019-2021 (Italian
         Remote Sensing, couche lidar2k_noRT) N'EST PAS ouvert : réservé aux organismes publics
  it-fvg  IRDAT Friuli Venezia Giulia, DTM Protezione Civile 1 m (LiDAR 2006-2010), un zip par
         élément CTRN 5K (index WFS GRIGLIEGEO:QU_5000), EPSG:6708, IODL 2.0 ; le 0,5 m
         2017-2020 passe par le panier eagleFVG (validation e-mail) : non scriptable
  it-sardegna  RAS, WCS DTM_CENTRI_SAR 1 m (côte 2008, centres urbains 2013, MATTM 2010 ;
         couverture PARTIELLE, 0 = trou), EPSG:32632, CC BY 4.0
  it-piemonte  Regione Piemonte, WCS 1.0 DTM ICE 2009-2011 (LiDAR) à 5 m seulement, EPSG:32632,
         CC BY 4.0
  it-bolzano  Provincia di Bolzano, WCS DTM 0,5 m (zones habitées), EPSG:25832, CC0
Italie sans backend (2026-10-30) : LiDAR PST du MASE (WMS image ; appli de téléchargement en
maintenance), Lombardia (sur demande), Veneto (WMS image, WCS désactivé), Liguria, Lazio,
Umbria, Marche, Abruzzo, Molise, Campania, Puglia, Basilicata, Calabria (pas de LiDAR
régional ouvert ; au mieux des MNT photogrammétriques 5-8 m), Emilia-Romagna (RER 2023-24 sans
accès trouvé ; DTM fluvial 2023 0,5 m en WCS, licence non relue), Trento (LiDAR 0,5 m CC BY 4.0
ouvert mais service « merge » asynchrone, non intégré), Sicilia (MDT 2 m en ImageServer,
origine LiDAR et licence à confirmer).
Chaque sortie porte les tags GDAL SOURCES (dalles/services lus) et LICENCE.

Refus (exit 2, message) : emprise > --max-km2 (défaut 25), service qui exige un compte
(variables absentes, HTTP 401/403), fenêtre vide ou partielle (part de pixels valides
< --min-valide, comptée en PLEINE résolution native, avant toute reprojection ; altitudes
hors [-500 ; 9000] m = NoData non tagué par le service).

Usage :
  .venv\\Scripts\\python.exe tools\\telecharger_mnt_fenetre.py --pays gb-eng
      --emprise 411500 141000 412000 141500 --crs 27700 sortie.tif [--l93] [--res 1.0]
Import : from telecharger_mnt_fenetre import telecharger ;
  telecharger("nl", (xmin, ymin, xmax, ymax), 4326, "x.tif", l93=False, res=1.0) -> Path
"""
from __future__ import annotations

import argparse
import email
import http.client
import json
import math
import os
import re
import ssl
import sys
import tempfile
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import rasterio
from rasterio.crs import CRS
from rasterio.merge import merge
from rasterio.transform import array_bounds
from rasterio.warp import (Resampling, aligned_target, calculate_default_transform,
                           reproject, transform_bounds)

NODATA = -9999.0
ALT_MIN, ALT_MAX = -500.0, 9000.0  # hors de là = NoData non tagué (±3,4e38, -32767...)
BLOC_PX = 2000  # requêtes WMS/WCS découpées en blocs de 2000 px au plus
CACHE = Path(os.environ.get("MNT_FENETRE_CACHE", r"D:/training-models/_cache_mnt_fenetre"))
GDAL_ENV = {"GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR",
            "CPL_VSIL_CURL_ALLOWED_EXTENSIONS": ".tif",
            "GDAL_HTTP_MAX_RETRY": "3", "GDAL_HTTP_RETRY_DELAY": "2"}
try:  # magasin de certificats Windows : geodaten.schleswig-holstein.de n'envoie pas sa chaîne
    import truststore
    _CTX = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
except ImportError:  # pragma: no cover
    _CTX = None


class Refus(Exception):
    """Refus motivé (exit 2) : compte exigé, emprise trop grande, fenêtre vide/partielle."""


# ---------------------------------------------------------------- HTTP
def _get(url: str) -> tuple[bytes, str]:
    req = urllib.request.Request(url, headers={"User-Agent": "archeologia-training-models"})
    # 5 essais : le WMS IGN coupe des transferts en cours de lecture (IncompleteRead, 2 carrés de suite le
    # 2026-12-14) ; une connexion réinitialisée ou expirée se retente comme une erreur 5xx.
    essais = 5
    for essai in range(essais):
        try:
            with urllib.request.urlopen(req, timeout=300, context=_CTX) as r:
                return r.read(), r.headers.get("Content-Type", "")
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                raise Refus(f"{url.split('?')[0]} : HTTP {e.code} — le service exige un compte ou un jeton")
            if e.code < 500 or essai == essais - 1:
                raise
        except (urllib.error.URLError, http.client.IncompleteRead, ConnectionError, TimeoutError):
            if essai == essais - 1:
                raise
        time.sleep(5 * (essai + 1))
    raise AssertionError("inatteignable")


def _ecrire_image(corps: bytes, ctype: str, dest: Path, url: str) -> None:
    """Écrit l'image d'une réponse WMS/WCS (multipart accepté) ; XML/HTML = erreur du service."""
    if ctype.startswith("multipart"):
        msg = email.message_from_bytes(f"Content-Type: {ctype}\r\n\r\n".encode() + corps)
        parts = [p for p in msg.walk() if p.get_content_type().startswith("image/")]
        if not parts:
            raise RuntimeError(f"réponse multipart sans image : {url}")
        corps = parts[0].get_payload(decode=True)
    if corps[:4] not in (b"II*\x00", b"MM\x00*", b"II+\x00", b"MM\x00+"):
        texte = re.sub(r"<[^>]+>", " ", corps[:2000].decode("utf-8", "replace"))
        raise RuntimeError(f"le service n'a pas renvoyé de GeoTIFF ({' '.join(texte.split())[:300]}) — {url}")
    dest.write_bytes(corps)


# ---------------------------------------------------------------- grilles
def caler(bbox, res: float, off: float = 0.0):
    """Élargit bbox au pixel entier de la grille native (bords = off + k*res)."""
    xmin, ymin, xmax, ymax = bbox
    f = lambda v: math.floor(round((v - off) / res, 6)) * res + off
    c = lambda v: math.ceil(round((v - off) / res, 6)) * res + off
    return f(xmin), f(ymin), c(xmax), c(ymax)


def blocs(bbox, res: float, max_px: int = BLOC_PX):
    """Découpe bbox (calée) en blocs d'au plus max_px pixels de côté."""
    xmin, ymin, xmax, ymax = bbox
    pas = max_px * res
    x = xmin
    while x < xmax - res / 2:
        y = ymin
        while y < ymax - res / 2:
            yield x, y, min(x + pas, xmax), min(y + pas, ymax)
            y += pas
        x += pas


def _par_blocs(gabarit: str, nodata_source: float | None = None):
    """Backend WMS/WCS : une requête GetMap/GetCoverage par bloc, gabarit au format str.format."""
    def sources(bbox, res, tmp: Path) -> list[str]:
        out = []
        for i, (x0, y0, x1, y1) in enumerate(blocs(bbox, res)):
            url = gabarit.format(xmin=_n(x0), ymin=_n(y0), xmax=_n(x1), ymax=_n(y1),
                                 w=round((x1 - x0) / res), h=round((y1 - y0) / res),
                                 **os.environ)
            dest = tmp / f"bloc_{i:03d}.tif"
            _ecrire_image(*_get(url), dest, url)
            if nodata_source is not None:
                with rasterio.open(dest, "r+") as d:
                    d.nodata = nodata_source
            out.append(str(dest))
        return out
    return sources


def _n(v: float) -> str:
    return f"{v:.3f}".rstrip("0").rstrip(".")


# ---------------------------------------------------------------- backends particuliers
def _exiger_env(*noms: str, message: str) -> None:
    manquants = [n for n in noms if not os.environ.get(n)]
    if manquants:
        raise Refus(f"compte exigé : {message} (variables d'environnement manquantes : {', '.join(manquants)})")


def _dk(bbox, res, tmp):
    # 2026-12-06 : le DHM a quitté dataforsyningen.dk (INSPIRE/HVD déplacés le 2026-10-29) pour Datafordeler
    _exiger_env("DATAFORDELER_APIKEY", message="compte GRATUIT à créer par l'utilisateur sur "
                "portal.datafordeler.dk (IT-system puis API-Key, active ~15 min après), clé dans DATAFORDELER_APIKEY")
    return _par_blocs(
        "https://wcs.datafordeler.dk/DHMNedboer/dhm_wcs/1.0.0/WCS?service=WCS&version=1.0.0&request=GetCoverage"
        "&coverage=dhm_terraen&CRS=EPSG:25832&BBOX={xmin},{ymin},{xmax},{ymax}"
        "&WIDTH={w}&HEIGHT={h}&FORMAT=GTiff&apikey={DATAFORDELER_APIKEY}")(bbox, res, tmp)


def _se(bbox, res, tmp):
    _exiger_env("LANTMATERIET_USER", "LANTMATERIET_PASSWORD",
                message="compte GRATUIT Geotorget (geotorget.lantmateriet.se) à créer par l'utilisateur, "
                        "abonnement « Markhöjdmodell Nedladdning »")
    b = transform_bounds(CRS.from_epsg(3006), CRS.from_epsg(4326), *bbox, densify_pts=21)
    url = ("https://api.lantmateriet.se/stac-hojd/v1/search?collections=dtm-cog&limit=100&bbox="
           + ",".join(f"{v:.6f}" for v in b))
    feats = json.loads(_get(url)[0])["features"]
    return ["/vsicurl/" + f["assets"]["data"]["href"] for f in feats]


_SCT_PRIORITE = ["national-lidar-programme", "coastal", "phase-6", "phase-5", "phase-4", "phase-3",
                 "orkney", "outer-hebrides", "hes", "phase-2", "phase-1"]
_SCT_S3 = "https://srsp-open-data.s3.eu-west-2.amazonaws.com/"


def osgb_bornes(ref: str):
    """Référence de grille OS ('NS16NE', 'HY20', 'NG2004') -> (xmin, ymin, xmax, ymax) EPSG:27700."""
    m = re.fullmatch(r"([A-HJ-Z]{2})(\d*)(NE|NW|SE|SW)?", ref.upper())
    if not m or len(m[2]) % 2:
        raise ValueError(f"référence OS invalide : {ref}")
    l1, l2 = (ord(ch) - 65 for ch in m[1])
    l1, l2 = l1 - (l1 > 7), l2 - (l2 > 7)  # pas de lettre I
    e = ((l1 - 2) % 5) * 5 + l2 % 5
    n = (19 - (l1 // 5) * 5) - l2 // 5
    k = len(m[2]) // 2
    taille = 100_000 / 10 ** k
    x = e * 100_000 + (int(m[2][:k]) * taille if k else 0)
    y = n * 100_000 + (int(m[2][k:]) * taille if k else 0)
    if m[3]:
        taille /= 2
        x += taille * (m[3][1] == "E")
        y += taille * (m[3][0] == "N")
    return x, y, x + taille, y + taille


def _sct_cles() -> list[str]:
    """Clés des dalles DTM du bucket (listing S3 anonyme, ~12 000 clés, cache 30 jours)."""
    cache = CACHE / "gb-sct_cles.json"
    if cache.exists() and time.time() - cache.stat().st_mtime < 30 * 86400:
        return json.loads(cache.read_text(encoding="utf-8"))
    cles, jeton = [], None
    while True:
        q = {"list-type": "2", "prefix": "lidar/"} | ({"continuation-token": jeton} if jeton else {})
        t = _get(_SCT_S3 + "?" + urllib.parse.urlencode(q))[0].decode()
        cles += [k for k in re.findall(r"<Key>([^<]*)</Key>", t)
                 if "/dtm/" in k.lower() and k.lower().endswith(".tif")]
        m = re.search(r"<NextContinuationToken>([^<]*)</NextContinuationToken>", t)
        if not m:
            break
        jeton = m[1]
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(cles), encoding="utf-8")
    return cles


def _sct(bbox, res, tmp):
    def rang(k):
        return next((i for i, p in enumerate(_SCT_PRIORITE) if f"lidar/{p}" in k), len(_SCT_PRIORITE))
    retenues = []
    for k in _sct_cles():
        try:
            x0, y0, x1, y1 = osgb_bornes(k.rsplit("/", 1)[1].split("_")[0])
        except ValueError:
            continue
        if x0 < bbox[2] and x1 > bbox[0] and y0 < bbox[3] and y1 > bbox[1]:
            retenues.append(k)
    return ["/vsicurl/" + _SCT_S3 + k for k in sorted(retenues, key=rang)]


def _ie(bbox, res, tmp):
    """Dalles GSI de l'index, de la plus fine à la plus grossière, jusqu'à couvrir l'emprise."""
    import geopandas as gpd
    import pyogrio
    from shapely.geometry import box
    from shapely.ops import unary_union
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import telecharger_dalles_gsi as gsi

    emprise = box(*transform_bounds(CRS.from_epsg(2157), CRS.from_epsg(4326), *bbox, densify_pts=21))
    cand = []
    for ordre, (couche, _) in enumerate(pyogrio.list_layers(gsi.INDEX)):
        if "dsm" in couche.lower():  # photogrammetrie_dsm_25cm : surface, pas terrain nu
            continue
        g = gpd.read_file(gsi.INDEX, layer=couche, bbox=emprise.bounds)
        for _, d in g[g.intersects(emprise)].iterrows():
            cand.append((float(d.RESOLUTION or 99), ordre, couche, str(d.DATA_NAME), d.DATA_URL, d.geometry))
    retenues, couvert = [], None
    for c in sorted(cand, key=lambda c: c[:2]):
        retenues.append(c)
        couvert = unary_union([couvert, c[5]]) if couvert else c[5]
        if couvert.buffer(1e-7).covers(emprise):
            break
    sources = []
    for _, _, couche, nom, url, _ in retenues:
        dossier = Path(gsi.DONNEES) / "dalles" / couche
        tif = dossier / f"{nom}.tif"
        # réutiliser une dalle déjà convertie ailleurs (dalles/<secteur>/) SI elle tombe au bon endroit
        # (les DATA_NAME ne sont pas uniques d'une couche à l'autre : OPW_16 nasc != OPW_16 cork)
        deja = [t for t in [tif, *(Path(gsi.DONNEES) / "dalles").glob(f"*/{nom}.tif")]
                if t.exists() and _intersecte(t, bbox)]
        if deja:
            sources.append(str(deja[0]))
            continue
        (dossier / "_zips").mkdir(parents=True, exist_ok=True)
        zp = dossier / "_zips" / f"{nom}.zip"
        gsi.telecharger_zip(url, str(zp), prefixe=nom)
        gsi.extraire_dtm_en_tif(str(zp), nom, str(tif), str(dossier))
        sources.append(str(tif))
    return sources


def _intersecte(tif: Path, bbox) -> bool:
    with rasterio.open(tif) as r:
        b = r.bounds
    return b.left < bbox[2] and b.right > bbox[0] and b.bottom < bbox[3] and b.top > bbox[1]


_SH_INDEX = ("https://geodaten.schleswig-holstein.de/gaialight-sh/_apps/dladownload/"
             "single.php?file=DGM1_SH__Massendownload.geojson&id=4")


def _sh(bbox, res, tmp):
    """DGM1 SH : dalles XYZ 1 km (centres de pixel à .5 m) converties en GeoTIFF dans le cache."""
    idx = CACHE / "de-sh_index.geojson"
    if not idx.exists() or time.time() - idx.stat().st_mtime > 30 * 86400:
        idx.parent.mkdir(parents=True, exist_ok=True)
        idx.write_bytes(_get(_SH_INDEX)[0])
    sources = []
    for f in json.loads(idx.read_text(encoding="utf-8"))["features"]:
        co = np.array(f["geometry"]["coordinates"][0][0])
        x0, y0, x1, y1 = (round(v) for v in (co[:, 0].min(), co[:, 1].min(), co[:, 0].max(), co[:, 1].max()))
        if not (x0 < bbox[2] and x1 > bbox[0] and y0 < bbox[3] and y1 > bbox[1]):
            continue
        url = f["properties"]["link_data"]
        tif = CACHE / "de-sh" / (re.search(r"file=([^&]+)\.xyz", url)[1] + ".tif")
        if not tif.exists():
            tif.parent.mkdir(parents=True, exist_ok=True)
            v = np.array(_get(url)[0].split(), dtype=np.float64).reshape(-1, 3)
            a = np.full((y1 - y0, x1 - x0), NODATA, dtype=np.float32)
            a[(y1 - v[:, 1]).astype(int), (v[:, 0] - x0).astype(int)] = v[:, 2]
            _ecrire(tif.with_suffix(".part"), a, rasterio.transform.from_origin(x0, y1, 1, 1), 25832)
            tif.with_suffix(".part").replace(tif)
        sources.append(str(tif))
    return sources


def _asc_vers_tif(asc_vsi: str, tif: Path, epsg: int) -> None:
    """Grille ASCII (souvent sans .prj) -> GeoTIFF du cache, CRS estampillé, NoData normalisé."""
    with rasterio.open(asc_vsi) as s:
        a, tr = s.read(1).astype(np.float32), s.transform
    a[~valides(a)] = NODATA
    tif.parent.mkdir(parents=True, exist_ok=True)
    _ecrire(tif.with_suffix(".part"), a, tr, epsg)
    tif.with_suffix(".part").replace(tif)


_TOSC = "https://www502.regione.toscana.it/wmsraster/com.rt.wms.RTmap/wms?map=wmscartoteca"


def _points(bbox, pas: float = 1000.0):
    """Coins (rentrés de 0,5 m) + grille au pas : touche toute dalle de côté > pas qui coupe bbox."""
    xs = np.unique(np.r_[np.arange(bbox[0] + 0.5, bbox[2] - 0.5, pas), bbox[2] - 0.5])
    ys = np.unique(np.r_[np.arange(bbox[1] + 0.5, bbox[3] - 0.5, pas), bbox[3] - 0.5])
    return [(x, y) for x in xs for y in ys]


def _toscana(bbox, res, tmp):
    """Cartoteca Geoscopio « Lidar 1:2000 » : dalles 1,6 x 1,2 km (EPSG:3003, 1 m ou 2 m, 2004-2017).

    Le nom de chaque zip porte son MD5 : le lien ne se lit que dans le GetFeatureInfo (pas dans le WFS).
    Le propriétaire (Regione Toscana -> CC BY 4.0, MATTM -> CC BY-SA 3.0 IT) va dans le nom du cache."""
    liens = {}
    for x, y in _points(bbox):
        html = _get(f"{_TOSC}&service=WMS&version=1.1.1&request=GetFeatureInfo&layers=rt_cartoteca.lidar2k"
                    f"&query_layers=rt_cartoteca.lidar2k&styles=&srs=EPSG:3003&bbox={x - 1},{y - 1},{x + 1},{y + 1}"
                    f"&width=3&height=3&x=1&y=1&info_format=text/html&feature_count=50")[0].decode("latin-1")
        for bloc in html.split("Strato:")[1:]:
            m = re.search(r"href=(https://\S+?/lidar/dtm/(\w+?)_[0-9A-Fa-f]{32}\.zip)>", bloc)
            proprio = re.search(r"Proprieta'?\s*:\s*(?:<[^>]+>\s*)*([^<]+)", bloc)
            if m:
                liens[m[2]] = (m[1], re.sub(r"\W+", "_", proprio[1].strip()) if proprio else "inconnu")

    def rang(nom):  # 1 m avant 2 m, puis le plus récent
        r, an = re.search(r"_(\d)x\d_dtm_\d+_(\d{4})", nom).groups()
        return int(r), -int(an)
    sources = []
    for nom in sorted(liens, key=rang):
        url, proprio = liens[nom]
        tif = CACHE / "it-toscana" / f"{nom}__{proprio}.tif"
        if not tif.exists():
            zp = tmp / f"{nom}.zip"
            zp.write_bytes(_get(url)[0])
            asc = next(n for n in zipfile.ZipFile(zp).namelist() if n.lower().endswith(".asc"))
            _asc_vers_tif(f"/vsizip/{zp.as_posix()}/{asc}", tif, 3003)
        if _intersecte(tif, bbox):
            sources.append(str(tif))
    return sources


_FVG_QU = ("https://serviziogc.regione.fvg.it/geoserver/GRIGLIEGEO/wfs?service=WFS&version=1.1.0&request=GetFeature"
           "&typeName=GRIGLIEGEO:QU_5000&outputFormat=application/json&srsName=EPSG:6708"
           "&bbox={xmin},{ymin},{xmax},{ymax},EPSG:6708")


def _fvg(bbox, res, tmp):
    """IRDAT DTM Protezione Civile 1 m (LiDAR 2006-2010) : un zip par élément CTRN 5K (index WFS QU_5000),
    4 quarts .asc sans .prj, grille Gauss-Boaga dont l'en-tête a été translaté en RDN2008/TM33."""
    # ponytail: chaque quart a sa propre origine non entière ; merge les cale au pixel près (<= 0,5 m)
    q = json.loads(_get(_FVG_QU.format(xmin=_n(bbox[0]), ymin=_n(bbox[1]), xmax=_n(bbox[2]), ymax=_n(bbox[3])))[0])
    sources = []
    for f in q["features"]:
        code = f["properties"]["COD_ELEMENTO"]
        dossier = CACHE / "it-fvg" / code
        if not dossier.exists():
            zp = tmp / f"{code}.zip"
            try:
                zp.write_bytes(_get("https://irdat.regione.fvg.it/cartogdownload/DTM_PCR/1M/6708/"
                                    f"DTM01_PCR_{code}_RDN2008_TM33.zip")[0])
            except urllib.error.HTTPError as e:
                if e.code != 404:
                    raise
                dossier.mkdir(parents=True)  # élément sans DTM 1 m publié : dossier vide = absent
                continue
            for n in zipfile.ZipFile(zp).namelist():
                if n.lower().endswith(".asc"):
                    _asc_vers_tif(f"/vsizip/{zp.as_posix()}/{n}", dossier / (Path(n).stem + ".tif"), 6708)
        sources += [str(t) for t in sorted(dossier.glob("*.tif")) if _intersecte(t, bbox)]
    return sources


# ---------------------------------------------------------------- registre
BACKENDS: dict[str, dict] = {
    "fr": dict(epsg=2154, res=0.5, off=0.25, licence="Licence Ouverte Etalab 2.0 (IGN)",
               sources=_par_blocs(
                   "https://data.geopf.fr/wms-r?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap"
                   "&LAYERS=IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93&STYLES="
                   "&FORMAT=image/geotiff&CRS=EPSG:2154&BBOX={xmin},{ymin},{xmax},{ymax}"
                   "&WIDTH={w}&HEIGHT={h}")),
    "gb-eng": dict(epsg=27700, res=1.0, off=0.0, licence="Open Government Licence v3 (Environment Agency)",
                   sources=_par_blocs(
                       "https://environment.data.gov.uk/spatialdata/lidar-composite-digital-terrain-model-"
                       "dtm-1m-2022/wcs?service=WCS&version=2.0.1&request=GetCoverage&CoverageId="
                       "13787b9a-26a4-4775-8523-806d13af58fc__Lidar_Composite_Elevation_DTM_1m"
                       "&subset=E({xmin},{xmax})&subset=N({ymin},{ymax})&format=image/tiff")),
    "gb-wls": dict(epsg=27700, res=1.0, off=0.0, licence="Open Government Licence v3 (Welsh Government)",
                   sources=lambda b, r, t: ["/vsicurl/https://dmwproductionblob.blob.core.windows.net/"
                                            "cogs/lidar/wales_dtm_32bit_cog.tif"]),
    "gb-sct": dict(epsg=27700, licence="Open Government Licence v3 (Scottish Government / JNCC)",
                   sources=_sct),
    "ie": dict(epsg=2157, licence="CC BY 4.0 (Geological Survey Ireland et co-producteurs)", sources=_ie),
    "de-sh": dict(epsg=25832, res=1.0, off=0.0, licence="CC BY 4.0 (LVermGeo SH)", sources=_sh),
    "nl": dict(epsg=28992, res=0.5, off=0.0, licence="CC0 1.0 (Rijkswaterstaat/PDOK, AHN)",
               sources=_par_blocs(
                   "https://service.pdok.nl/rws/ahn/wcs/v1_0?service=WCS&version=2.0.1&request=GetCoverage"
                   "&coverageid=dtm_05m&subset=x({xmin},{xmax})&subset=y({ymin},{ymax})&format=image/tiff")),
    "be-vl": dict(epsg=31370, res=1.0, off=0.0, licence="Modellicentie Gratis Hergebruik v1.0 (Digitaal Vlaanderen)",
                  sources=_par_blocs(
                      "https://geo.api.vlaanderen.be/DHMV/wcs?service=WCS&version=2.0.1&request=GetCoverage"
                      "&coverageid=DHMVII_DTM_1m&subset=x({xmin},{xmax})&subset=y({ymin},{ymax})"
                      "&format=image/tiff")),
    "no": dict(epsg=25833, res=1.0, off=0.0, licence="CC BY 4.0 (Kartverket)",
               # ponytail: 0 m = mer/hors couverture (non tagué) ; une altitude exacte de 0,000 est perdue
               sources=_par_blocs(
                   "https://wcs.geonorge.no/skwms1/wcs.hoyde-dtm-nhm-25833?service=WCS&version=1.0.0"
                   "&request=GetCoverage&coverage=nhm_dtm_topo_25833&CRS=EPSG:25833"
                   "&BBOX={xmin},{ymin},{xmax},{ymax}&WIDTH={w}&HEIGHT={h}&FORMAT=GeoTIFF", nodata_source=0.0)),
    "dk": dict(epsg=25832, res=0.4, off=0.0, licence="CC BY 4.0 (SDFI, Danmarks Højdemodel) — jeton gratuit",
               sources=_dk),
    "se": dict(epsg=3006, res=1.0, off=0.0, licence="CC BY 4.0 (Lantmäteriet) — compte Geotorget gratuit",
               sources=_se),
    "it-toscana": dict(epsg=3003, licence="CC BY 4.0 (dalles Regione Toscana) ou CC BY-SA 3.0 IT (dalles MATTM) : "
                                          "propriétaire dans le nom de la dalle (tag SOURCES)", sources=_toscana),
    "it-fvg": dict(epsg=6708, licence="IODL 2.0 (Regione Autonoma Friuli Venezia Giulia, IRDAT)", sources=_fvg),
    "it-sardegna": dict(epsg=32632, res=1.0, off=0.0, licence="CC BY 4.0 (Regione Autonoma della Sardegna)",
                        # ponytail: grille native à x+0,05 m, calée sur l'entier (5 cm) ; 0 = trou non tagué
                        sources=_par_blocs(
                            "https://webgis.regione.sardegna.it/geoserver/ows?service=WCS&version=2.0.1"
                            "&request=GetCoverage&coverageId=dbu__DTM_CENTRI_SAR&format=image/tiff"
                            "&subset=E({xmin},{xmax})&subset=N({ymin},{ymax})", nodata_source=0.0)),
    "it-piemonte": dict(epsg=32632, res=5.0, off=0.0, licence="CC BY 4.0 (Regione Piemonte, ICE 2009-2011)",
                        sources=_par_blocs(
                            "https://geomap.reteunitaria.piemonte.it/ws/taims/rp-01/taimsdtmwcs/"
                            "wcs_ice_2009_2011_dtm?service=WCS&version=1.0.0&request=GetCoverage&coverage=DTM"
                            "&crs=EPSG:32632&bbox={xmin},{ymin},{xmax},{ymax}&width={w}&height={h}"
                            "&format=image/tiff")),
    "it-bolzano": dict(epsg=25832, res=0.5, off=0.25, licence="CC0 1.0 (Provincia autonoma di Bolzano)",
                       sources=_par_blocs(
                           "https://geoservices9.civis.bz.it/geoserver/ows?service=WCS&version=2.0.1"
                           "&request=GetCoverage&coverageId=p_bz-Elevation__DigitalTerrainModel-0.5m"
                           "&format=image/tiff&subset=E({xmin},{xmax})&subset=N({ymin},{ymax})")),
}


# ---------------------------------------------------------------- cœur
def _ecrire(chemin: Path, a: np.ndarray, transform, epsg: int) -> None:
    with rasterio.open(chemin, "w", driver="GTiff", width=a.shape[1], height=a.shape[0], count=1,
                       dtype="float32", crs=CRS.from_epsg(epsg), transform=transform, nodata=NODATA,
                       compress="deflate", predictor=3, tiled=True, blockxsize=256, blockysize=256,
                       BIGTIFF="IF_SAFER") as d:
        d.write(a.astype(np.float32), 1)


def valides(a: np.ndarray) -> np.ndarray:
    """Masque des pixels valides : fini, != NODATA, altitude plausible."""
    return np.isfinite(a) & (a != NODATA) & (a >= ALT_MIN) & (a <= ALT_MAX)


def bbox_native(pays: str, emprise, crs, max_km2: float):
    b = BACKENDS[pays]
    xmin, ymin, xmax, ymax = (float(v) for v in emprise)
    if xmin >= xmax or ymin >= ymax:
        raise Refus(f"emprise dégénérée : {emprise}")
    nat = transform_bounds(CRS.from_user_input(crs), CRS.from_epsg(b["epsg"]),
                           xmin, ymin, xmax, ymax, densify_pts=21)
    km2 = (nat[2] - nat[0]) * (nat[3] - nat[1]) / 1e6
    if km2 > max_km2:
        raise Refus(f"emprise de {km2:.1f} km² > --max-km2 {max_km2:g} : découper en fenêtres plus petites")
    return nat


def assembler(sources: list[str], bbox, res: float, env: dict | None = None):
    """Fenêtre bbox (calée) à res depuis les sources par ordre de priorité -> (array, transform)."""
    with rasterio.Env(**GDAL_ENV, **(env or {})):
        dss = [rasterio.open(s) for s in sources]
        try:
            arr, tr = merge(dss, bounds=bbox, res=res, nodata=NODATA, dtype="float32",
                            resampling=Resampling.bilinear)
        finally:
            for d in dss:
                d.close()
    a = arr[0]
    a[~valides(a)] = NODATA
    return a, tr


def telecharger(pays: str, emprise, crs, sortie, l93: bool = False, res: float = 1.0,
                max_km2: float = 25.0, min_valide: float = 0.99) -> Path:
    """Extrait le MNT de `emprise` (xmin, ymin, xmax, ymax dans `crs`) -> GeoTIFF `sortie`.

    Lève Refus (compte exigé, emprise trop grande, fenêtre vide ou partielle)."""
    if pays not in BACKENDS:
        raise Refus(f"pays inconnu {pays!r} ; connus : {', '.join(BACKENDS)}")
    b = BACKENDS[pays]
    sortie = Path(sortie)
    nat = bbox_native(pays, emprise, crs, max_km2)
    env = {}
    if pays == "se" and os.environ.get("LANTMATERIET_USER"):
        env = {"GDAL_HTTP_AUTH": "BASIC", "GDAL_HTTP_USERPWD":
               f"{os.environ['LANTMATERIET_USER']}:{os.environ.get('LANTMATERIET_PASSWORD', '')}"}
    sortie.parent.mkdir(parents=True, exist_ok=True)
    # temporaires À CÔTÉ de la sortie, jamais dans le TEMP système (C: plein, 2026-10-29)
    with tempfile.TemporaryDirectory(prefix="_tmp_mnt_fenetre_", dir=sortie.parent) as tmp:
        if "res" in b:
            bbox = caler(nat, b["res"], b["off"])
            sources, rn = b["sources"](bbox, b["res"], Path(tmp)), b["res"]
        else:  # résolution et grille de la source prioritaire (gb-sct, ie)
            sources = b["sources"](nat, None, Path(tmp))
            if sources:
                with rasterio.Env(**GDAL_ENV), rasterio.open(sources[0]) as s0:
                    rn = round(s0.res[0], 6)
                    off = round(s0.transform.c % rn, 6)
                bbox = caler(nat, rn, off)
        if not sources:
            raise Refus(f"{pays} : aucune donnée publiée sur l'emprise {tuple(round(v) for v in nat)} "
                        f"(EPSG:{b['epsg']})")
        a, tr = assembler(sources, bbox, rn, env)
    part = valides(a).mean()
    if part < min_valide:
        raise Refus(f"{pays} : fenêtre {'VIDE' if part == 0 else 'PARTIELLE'} — {part:.1%} de pixels "
                    f"valides (< {min_valide:.0%}) sur {a.shape[1]}x{a.shape[0]} px à {rn:g} m")
    sortie.parent.mkdir(parents=True, exist_ok=True)
    if not l93:
        _ecrire(sortie, a, tr, b["epsg"])
    else:
        src_crs = CRS.from_epsg(b["epsg"])
        dt, w, h = calculate_default_transform(src_crs, CRS.from_epsg(2154), a.shape[1], a.shape[0],
                                               *array_bounds(*a.shape, tr), resolution=res)
        dt, w, h = aligned_target(dt, w, h, res)
        dst = np.full((h, w), NODATA, dtype=np.float32)
        reproject(a, dst, src_transform=tr, src_crs=src_crs, src_nodata=NODATA, dst_transform=dt,
                  dst_crs=CRS.from_epsg(2154), dst_nodata=NODATA, resampling=Resampling.bilinear)
        _ecrire(sortie, dst, dt, 2154)
    with rasterio.open(sortie, "r+") as d:  # provenance : dalles/services lus + licence
        ascii_ = lambda v: unicodedata.normalize("NFKD", v).encode("ascii", "ignore").decode()  # tag TIFF = ASCII
        d.update_tags(SOURCES=ascii_(";".join(Path(x).name for x in sources)), LICENCE=ascii_(b["licence"]))
    with rasterio.open(sortie) as v:  # auto-contrôle : CRS et NoData estampillés
        assert v.crs is not None and v.crs.to_epsg() == (2154 if l93 else b["epsg"]), v.crs
        assert v.nodata == NODATA
    print(f"{pays} : {sortie} — {a.shape[1]}x{a.shape[0]} px natifs à {rn:g} m, EPSG:{b['epsg']}"
          f"{f' -> EPSG:2154 à {res:g} m' if l93 else ''}, {part:.1%} valides, "
          f"altitudes {a[valides(a)].min():.2f} à {a[valides(a)].max():.2f} m — licence {b['licence']}")
    return sortie


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("sortie", type=Path, help="GeoTIFF à produire")
    p.add_argument("--pays", required=True, choices=sorted(BACKENDS), help="backend (cf. liste ci-dessus)")
    p.add_argument("--emprise", required=True, nargs=4, type=float, metavar=("XMIN", "YMIN", "XMAX", "YMAX"))
    p.add_argument("--crs", required=True, help="CRS de l'emprise (code EPSG : 4326, 2154, EPSG:27700...)")
    p.add_argument("--l93", action="store_true", help="reprojeter en EPSG:2154 (bilinéaire, une passe) — France et existant "
                   "seulement : une NOUVELLE zone étrangère reste dans son CRS natif (règle 2026-11-16)")
    p.add_argument("--res", type=float, default=1.0, help="résolution de la sortie --l93 en m (défaut 1)")
    p.add_argument("--max-km2", type=float, default=25.0, help="refus au-delà (défaut 25 km²)")
    p.add_argument("--min-valide", type=float, default=0.99,
                   help="part minimale de pixels valides en pleine résolution (défaut 0,99)")
    a = p.parse_args(argv)
    crs = a.crs.split(":")[-1]
    try:
        telecharger(a.pays, a.emprise, int(crs) if crs.isdigit() else a.crs, a.sortie, a.l93, a.res,
                    a.max_km2, a.min_valide)
    except Refus as e:
        print(f"REFUS : {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
