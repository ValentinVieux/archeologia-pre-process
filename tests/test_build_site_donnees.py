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
VUES = ["tableau", "matrice", "zones", "zones/41_blois", "datasets", "corpus", "modeles", "non-utilise", "incoherences",
        "veille", "veille/src_a"]


def veille_synthetique(tmp: Path) -> Path:
    """Veille minimale : 2 sources (une avec image réelle, une avec image absente = ignorée sans casser)."""
    from PIL import Image
    (tmp / "veille" / "images").mkdir(parents=True)
    Image.new("RGBA", (1200, 800), (90, 120, 160, 200)).save(tmp / "veille" / "images" / "src_a_1.png")
    src = lambda i, p, img: {"id": i, "nom": f"Source {i} </script>", "pays": "France", "code_pays": "FR", "region": None,
                             "type": "inventaire+lidar", "classes": ["tumulus", "nouvelle:kofun"], "objets": "tertres", "effectif": "≈ 500",
                             "geometrie": "points", "precision": "m", "inventaire": {"url": "https://exemple.org", "format": "GPKG", "licence": "CC-BY", "acces": "téléchargement"},
                             "lidar": {"nom": "LiDAR HD", "url": "javascript:alert(1)", "resolution_m": 0.5, "produits": ["MNT"], "densite_pts_m2": 10, "annees": "2021-2025",
                                       "couverture": "France", "licence": "Etalab 2.0", "acces": "dalles", "indices_publies": [{"nom": "ombrage", "url": None, "acces": "WMS"}]},
                             "priorite": p, "effort": "faible", "effort_detail": "", "pourquoi": "", "risques": "", "precedents_ml": None,
                             "verifie": {"inventaire": True, "lidar": False, "licence": None, "note": ""}, "images": img}
    v = {"genere_le": "2026-10-29", "perimetre": "test", "methode": "test", "synthese": ["un constat"],
         "recommandations": [{"rang": 1, "titre": "faire", "sources": ["src_a"], "classes": ["tumulus"], "pourquoi": "", "premiere_etape": ""}],
         "sources": [src("src_a", 1, [{"fichier": "images/src_a_1.png", "legende": "l", "credit": "c", "url_origine": "https://exemple.org"}]),
                     src("src_b", 2, [{"fichier": "images/absente.png", "legende": "", "credit": "", "url_origine": None}])],
         "classes": [{"classe": "tumulus", "sources": ["src_a", "src_b"], "bilan": "b"}]}
    (tmp / "veille" / "sources.json").write_text(json.dumps(v, ensure_ascii=False), encoding="utf-8")
    return tmp / "veille" / "sources.json"


def test_generation(tmp: Path) -> Path:
    out = tmp / "index.html"
    r = bsd.generer(INV, out, veille_synthetique(tmp))
    html = out.read_text(encoding="utf-8")
    assert bsd.MARQUEUR not in html
    assert r["zones"] == 24 and r["datasets"] == 73 and r["sources_externes"] == 2, r
    assert html.count("data:image/jpeg;base64,") == 1, "une image incrustée attendue (l'absente est ignorée)"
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
        pg.goto(page_html.as_uri() + "#/veille/src_a")
        pg.wait_for_timeout(150)
        assert pg.eval_on_selector("#src-src_a", "d => d.open"), "lien profond : la source ciblée doit être dépliée"
        assert pg.locator("a[href^='javascript']").count() == 0, "une URL non http ne doit pas devenir un lien"
        assert pg.locator(".figs img").count() == 1
        assert not erreurs, "erreurs JS : " + " | ".join(erreurs[:3])
        nav.close()
    print(f"  navigateur OK : {len(VUES)} vues rendues, 0 erreur console")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        out = test_generation(Path(tmp))
        test_navigateur(out)
    print("OK")
