# -*- coding: utf-8 -*-
"""Génère le site autonome des données d'entraînement (index.html de `zones`) depuis inventaire.json.

Usage :
    .venv\\Scripts\\python.exe tools\\build_site_donnees.py <inventaire.json> [-o <index.html>]

Le site = gabarit `tools/site_donnees_template.html` + JSON incrusté (ouvrable en file:// depuis le
Drive). Il ne lit RIEN d'autre : toute évolution des données passe par `tools/inventaire_donnees.py`
(collecte) puis ce générateur (rendu). Défaut de sortie : `index.html` à côté de l'inventaire.
Conception : docs/superpowers/specs/2026-10-28-site-donnees-design.md.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

TEMPLATE = Path(__file__).with_name("site_donnees_template.html")
MARQUEUR = "__INVENTAIRE_JSON__"


def generer(inventaire: Path, sortie: Path) -> dict:
    data = json.loads(inventaire.read_text(encoding="utf-8"))
    data.setdefault("site", {})["genere_le"] = datetime.now().isoformat(timespec="minutes")
    data["site"]["inventaire"] = inventaire.name
    gabarit = TEMPLATE.read_text(encoding="utf-8")
    assert gabarit.count(MARQUEUR) == 1, "gabarit : marqueur __INVENTAIRE_JSON__ attendu une fois"
    # `</` dans une chaîne JSON fermerait le <script> : on l'échappe (JSON reste valide)
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(gabarit.replace(MARQUEUR, blob), encoding="utf-8")
    return {"zones": len(data.get("zones", [])), "datasets": len(data.get("datasets", [])),
            "corpus": len(data.get("corpus", [])), "modeles": len(data.get("modeles", [])),
            "octets": sortie.stat().st_size}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inventaire", type=Path, help="inventaire.json produit par tools/inventaire_donnees.py")
    ap.add_argument("-o", "--out", type=Path, default=None, help="index.html de sortie (défaut : à côté de l'inventaire)")
    a = ap.parse_args(argv)
    sortie = a.out or a.inventaire.with_name("index.html")
    r = generer(a.inventaire, sortie)
    print(f"site : {sortie}\n  {r['zones']} zones, {r['datasets']} datasets, {r['corpus']} corpus, "
          f"{r['modeles']} modèles ; {r['octets'] / 1024:.0f} Ko")
    return 0


if __name__ == "__main__":
    sys.exit(main())
