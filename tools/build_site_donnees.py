# -*- coding: utf-8 -*-
"""Génère le site autonome des données d'entraînement (index.html de `zones`) depuis inventaire.json.

Usage :
    .venv\\Scripts\\python.exe tools\\build_site_donnees.py <inventaire.json> [-o <index.html>]

Le site = gabarit `tools/site_donnees_template.html` + JSON incrusté (ouvrable en file:// depuis le
Drive). Il ne lit RIEN d'autre : toute évolution des données passe par `tools/inventaire_donnees.py`
(collecte) puis ce générateur (rendu). Défaut de sortie : `index.html` à côté de l'inventaire.
La vue « Carte » (un marqueur par zone à son `emprise`, coloré selon le palier d'avancement) embarque
Leaflet (`tools/vendor/leaflet-1.9.4/`) ; seuls ses fonds de carte demandent une connexion (CARTO, Esri,
ombrage LiDAR HD de l'IGN) — hors ligne, les marqueurs et la liste restent utilisables.
Seule exception : la vue « Sources externes » lit la veille de données ouvertes commitée
(`docs/veille_donnees_<date>/sources.json`, la plus récente par défaut, `--veille` pour une autre) ;
ses images sont réduites et incrustées en data URI (le site reste un seul fichier).
Conception : docs/superpowers/specs/2026-10-28-site-donnees-design.md.
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import sys
from datetime import datetime
from pathlib import Path

TEMPLATE = Path(__file__).with_name("site_donnees_template.html")
MARQUEUR = "__INVENTAIRE_JSON__"
VEILLES = sorted(Path(__file__).resolve().parents[1].glob("docs/veille_donnees_*/sources.json"))
LEAFLET = Path(__file__).with_name("vendor") / "leaflet-1.9.4"  # carte de la vue « Carte », incrustée dans le site (BSD-2, cf. LICENSE)
IMAGE_PX = 720  # ponytail: largeur max des vignettes incrustées ; relever si la lecture l'exige


def _data_uri(chemin: Path) -> str | None:
    """Vignette JPEG (≤ IMAGE_PX de large) en data URI, None si l'image est absente ou illisible."""
    try:
        from PIL import Image
        im = Image.open(chemin)
        im.thumbnail((IMAGE_PX, IMAGE_PX * 2))
        if im.mode != "RGB":
            fond = Image.new("RGB", im.size, "white")
            fond.paste(im, mask=im.convert("RGBA").split()[-1])
            im = fond
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=82, optimize=True)
        return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
    except Exception as e:  # noqa: BLE001 — une image cassée ne bloque pas le site
        print(f"  image ignorée : {chemin.name} ({str(e)[:80]})")
        return None


def charger_veille(chemin: Path) -> dict:
    v = json.loads(chemin.read_text(encoding="utf-8"))
    for s in v.get("sources", []):
        imgs = []
        for im in s.get("images") or []:
            uri = _data_uri(chemin.parent / im.get("fichier", ""))
            if uri:
                imgs.append({**im, "src": uri})
        s["images"] = imgs
    v["fichier"] = f"{chemin.parent.name}/{chemin.name}"
    return v


def generer(inventaire: Path, sortie: Path, veille: Path | None = None) -> dict:
    data = json.loads(inventaire.read_text(encoding="utf-8"))
    data.setdefault("site", {})["genere_le"] = datetime.now().isoformat(timespec="minutes")
    data["site"]["inventaire"] = inventaire.name
    if veille:
        data["veille"] = charger_veille(veille)
    gabarit = TEMPLATE.read_text(encoding="utf-8")
    assert gabarit.count(MARQUEUR) == 1, "gabarit : marqueur __INVENTAIRE_JSON__ attendu une fois"
    # `</` dans une chaîne JSON fermerait le <script> : on l'échappe (JSON reste valide)
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    js = (LEAFLET / "leaflet.js").read_text(encoding="utf-8"); css = (LEAFLET / "leaflet.css").read_text(encoding="utf-8")
    assert "</script" not in js.lower() and "</style" not in css.lower(), "Leaflet : balise fermante dans la bibliothèque incrustée"
    for marqueur, contenu in (("__LEAFLET_CSS__", css), ("__LEAFLET_JS__", js), (MARQUEUR, blob)):  # le JSON en dernier : il peut contenir n'importe quel texte
        assert gabarit.count(marqueur) == 1, f"gabarit : marqueur {marqueur} attendu une fois"
        gabarit = gabarit.replace(marqueur, contenu)
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(gabarit, encoding="utf-8")
    return {"zones": len(data.get("zones", [])), "datasets": len(data.get("datasets", [])),
            "corpus": len(data.get("corpus", [])), "modeles": len(data.get("modeles", [])),
            "sources_externes": len(data.get("veille", {}).get("sources", [])), "octets": sortie.stat().st_size}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inventaire", type=Path, help="inventaire.json produit par tools/inventaire_donnees.py")
    ap.add_argument("-o", "--out", type=Path, default=None, help="index.html de sortie (défaut : à côté de l'inventaire)")
    ap.add_argument("--veille", type=Path, default=VEILLES[-1] if VEILLES else None,
                    help="sources.json de la veille de données ouvertes (défaut : la plus récente de docs/veille_donnees_*)")
    a = ap.parse_args(argv)
    sortie = a.out or a.inventaire.with_name("index.html")
    r = generer(a.inventaire, sortie, a.veille)
    print(f"site : {sortie}\n  {r['zones']} zones, {r['datasets']} datasets, {r['corpus']} corpus, "
          f"{r['modeles']} modèles, {r['sources_externes']} sources externes ; {r['octets'] / 1024:.0f} Ko")
    return 0


if __name__ == "__main__":
    sys.exit(main())
