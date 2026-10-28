"""Le site des données se génère depuis l'inventaire et rend chaque vue sans erreur.

1. génération dans un tmp depuis docs/audit_donnees_2026-10-28/inventaire.json (gelé, commité) ;
2. marqueur remplacé, JSON incrusté relisible, pas de `</script` dans le blob ;
3. si playwright + Edge sont là : chaque vue rend du contenu et la console est vide d'erreurs
   (sinon cette partie est annoncée sautée, le test reste vert).

Lancement : .venv\\Scripts\\python.exe tests\\test_build_site_donnees.py
"""
from __future__ import annotations

import json
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build_site_donnees as bsd  # noqa: E402

INV = ROOT / "docs" / "audit_donnees_2026-10-28" / "inventaire.json"
VUES = ["tableau", "matrice", "zones", "zones/41_blois", "datasets", "corpus", "modeles", "non-utilise", "incoherences"]


def test_generation(tmp: Path) -> Path:
    out = tmp / "index.html"
    r = bsd.generer(INV, out)
    html = out.read_text(encoding="utf-8")
    assert bsd.MARQUEUR not in html
    assert r["zones"] == 24 and r["datasets"] == 73, r
    m = re.search(r'<script id="inv" type="application/json">(.*?)</script>', html, re.DOTALL)
    assert m, "bloc JSON incrusté introuvable"
    blob = m.group(1)
    assert "</script" not in blob
    d = json.loads(blob.replace("<\\/", "</"))
    assert len(d["zones"]) == 24 and d["site"]["inventaire"] == "inventaire.json"
    print(f"  génération OK : {r['octets'] / 1024:.0f} Ko")
    return out


def test_navigateur(page_html: Path) -> None:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("  playwright absent : partie navigateur SAUTÉE")
        return
    with sync_playwright() as p:
        try:
            nav = p.chromium.launch(channel="msedge", headless=True)
        except Exception as e:  # noqa: BLE001
            print(f"  Edge indisponible ({str(e)[:60]}) : partie navigateur SAUTÉE")
            return
        pg = nav.new_page(viewport={"width": 1400, "height": 900})
        erreurs: list[str] = []
        pg.on("pageerror", lambda e: erreurs.append(str(e)))
        pg.on("console", lambda m: erreurs.append(m.text) if m.type == "error" else None)
        pg.goto(page_html.as_uri())
        for vue in VUES:
            pg.goto(page_html.as_uri() + "#/" + vue)
            pg.wait_for_timeout(150)
            texte = pg.inner_text("#app")
            assert len(texte) > 200, f"vue {vue} vide ({len(texte)} caractères)"
        assert not erreurs, "erreurs JS : " + " | ".join(erreurs[:3])
        nav.close()
    print(f"  navigateur OK : {len(VUES)} vues rendues, 0 erreur console")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        out = test_generation(Path(tmp))
        test_navigateur(out)
    print("OK")
