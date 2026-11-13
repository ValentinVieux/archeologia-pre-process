"""Auto-test de tools/inventaire_donnees.py sur un mini-arbre fabriqué dans un tmp : 2 zones (manifest à notes
typées, GPKG minuscule écrit par pyogrio), un dépôt temporaire (1 manifest de split, 1 de corpus, 1 config,
taxonomie), un model-training temporaire (dataset, corpus, run évalué) et un plugin temporaire (1 model_card).

Vérifie : exit 0 avec --verif (CONFORME), schéma (clés attendues), jointures zone -> dataset -> corpus -> modèle,
masquage des noms personnels, `v1` vide, rejeu du cache au second lancement.

Lancement : .venv\\Scripts\\python.exe tests\\test_inventaire_donnees.py
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTIL = ROOT / "tools" / "inventaire_donnees.py"


def ecrire(p: Path, contenu: str | bytes) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(contenu, bytes):
        p.write_bytes(contenu)
    else:
        p.write_text(contenu, encoding="utf-8")


def fabriquer(tmp: Path) -> dict:
    import geopandas as gpd
    from shapely.geometry import Polygon

    zones = tmp / "zones"; repo = tmp / "repo"; mt = tmp / "model-training"; plugin = tmp / "plugin" / "data"
    za = "region_a/01_zone_a"; zb = "region_b/02_zone_b"
    ecrire(zones / za / "manifest.yaml", (
        "zone_id: 01_zone_a\nregion: region_a\ndepartement: 1\ncreated: '2026-10-01'\n"
        "source:\n  contact: Jean Dupont\n  organisme: ONF\n  licence: ''\n  lien_drive_source: https://drive.google.com/x\n"
        "localisation: 12 Rue des Lilas, 01000 Bourg\nroboflow:\n  tags: [01_zone_a, region_a]\n"
        "notes:\n- 'DÉCISION 2026-10-01: GPKG créé.'\n- 'TODO: demander à M. Dupont la v2.'\n- 'ATTENTION: dalles en marge.'\n- info libre\n"))
    ecrire(zones / za / "raw" / "data_Jean_Dupont" / "livraison.shp", b"\x00" * 100)
    ecrire(zones / za / "raw" / "MNT" / "mnt.tif", b"\x00" * 2048)
    ecrire(zones / za / "raw" / "docs" / "rapport.pdf", b"%PDF-1.4 test")
    gdf = gpd.GeoDataFrame({"decision_humaine": ["inchangé"], "geom_origine": [None]}, geometry=[Polygon([(0, 0), (10, 0), (10, 10), (0, 10)])], crs="EPSG:2154")
    gpkg = zones / za / "training" / "vecteurs" / "01_zone_a_entites_l93_v1.gpkg"; gpkg.parent.mkdir(parents=True, exist_ok=True)
    gdf.to_file(gpkg, layer="four", driver="GPKG")
    gpd.GeoDataFrame({"a": [1, 2]}, geometry=[Polygon([(0, 0), (1, 0), (1, 1)]), Polygon([(2, 2), (3, 2), (3, 3)])], crs="EPSG:2154").to_file(gpkg, layer="tas", driver="GPKG", mode="a")
    ecrire(zones / zb / "manifest.yaml", "zone_id: 02_zone_b\nregion: region_b\ncreated: '2026-10-02'\nsource: {}\nnotes: []\n")
    ecrire(zones / zb / "raw" / "docs" / "r.pdf", b"%PDF")
    ecrire(zones / "README.md", "# zones\n"); ecrire(zones / "_inbox" / "data_x" / "x.gpkg", b"\x00")
    ecrire(zones / "modeles.yaml", "schema_version: 1\nmodeles:\n- nom: four_det_v1\n  statut: production\n  zones: [01_zone_a]\n  evaluation: {f1: 0.5, seuil: 0.4}\n")
    ds = "fours_01_zone_a_ld648_v1"; corpus = "fours_648_v1"
    ecrire(repo / "manifests" / "split" / f"{ds}.yaml", (
        f"dataset: {ds}\nzone: {za}\nseed: 42\ngenere_le: '2026-10-03'\nconfig:\n  gpkg: D:/x.gpkg\n  raster: D:/x.tif\n  tuile_px: 648\n  bloc_m: 2000\n"
        "  couches:\n    four: {classe: four}\n    tas: {ignorer: true}\ngrille: {gsd_m_px: [0.5, 0.5]}\ncomptes:\n  train: {four: 2}\n  valid: {four: 1}\n"
        "tuiles:\n- {nom: a.png, split: train, n_annotations: 2}\n- {nom: b.png, split: valid, n_annotations: 1}\n"))
    ecrire(repo / "manifests" / "corpus" / f"{corpus}.yaml", (
        f"corpus: {corpus}\ngenere_le: '2026-10-04'\noutil_commit: abc\nclasses: [four]\nfusions: {{}}\ndatasets:\n  {ds}:\n    zone: {za}\n    splits:\n      train: {{images: 1, annotations: {{four: 2}}}}\n      valid: {{images: 1, annotations: {{four: 1}}}}\n"))
    ecrire(repo / "configs" / f"{ds}.yaml", f"dataset: {ds}\nzone: {za}\nraster: D:/x.tif  # = Drive zones/{za}/raw/MNT/mnt.tif\ngpkg: D:/x.gpkg  # = Drive zones/{za}/training/vecteurs/01_zone_a_entites_l93_v1.gpkg\ncouches:\n  four: {{classe: four}}\n")
    ecrire(repo / "taxonomy" / "entities.yaml", "entities:\n- {id: four, label_fr: Four, status: canonical, morphology: circulaire}\n- {id: tas, label_fr: Tas, status: canonical, morphology: circulaire}\n- {id: abri, label_fr: Abri, status: canonical, morphology: zone}\n")
    ecrire(mt / "_datasets" / ds / "split_manifest.yaml", "dataset: x\n"); ecrire(mt / "_datasets" / ds / "train" / "a.png", b"\x89PNG")
    ecrire(mt / "fours" / "fours_1cl" / "corpus" / corpus / "corpus_manifest.yaml", f"corpus: {corpus}\ngenere_le: '2026-10-04'\nclasses: [four]\ndatasets:\n  {ds}: {{}}\n")
    ecrire(mt / "fours" / "fours_1cl" / "corpus" / corpus / "train" / "a.png", b"\x89PNG")
    evalj = {"critere": "iou", "genere_le": "2026-10-05T10:00:00", "dataset": {"chemin": f"C:/x/corpus/{corpus}", "splits": ["valid"], "n_images": 1, "n_gt": 1},
             "modeles": {"four_det_v1": {"global": {"F1": 0.5, "P": 0.5, "R": 0.5, "AP50": 0.4, "seuil_f1max": 0.4, "n_gt": 1}, "par_classe": {"four": {"F1": 0.5, "seuil_f1max": 0.4}}, "par_zone_classe": {za: {"four": {}}}}}}
    run = mt / "fours" / "fours_1cl" / "runs" / "training" / "four_det_v1"
    ecrire(run / "evaluation" / "metriques_eval.json", json.dumps(evalj)); ecrire(run / "checkpoint_best_ema.pth", b"\x00" * 10); ecrire(run / "metrics.csv", "epoch\n1\n"); ecrire(run / "package" / "model_card.yaml", "id: four_det_v1\n")
    pm = plugin / "models" / "four_det_v1"
    ecrire(pm / "model_card.yaml", f"id: four_det_v1\ndisplay_name: Fours\nstatus: production\ntask: detection\ndescription: 'corpus {corpus}'\nclasses:\n- {{id: 0, name: four, label_fr: Four, fiche: {{resume: x}}}}\nthresholds:\n  confidence_default: 0.3\n  confidence_per_class: {{four: 0.3}}\n")
    ecrire(pm / "entrainement" / "evaluation" / "metriques_eval.json", json.dumps(evalj)); ecrire(pm / "weights" / "best.pth", b"\x00" * 10)
    ecrire(plugin / "zones_corpus.json", json.dumps({"zones": {za: {"pays": "france"}}})); ecrire(plugin / "entities_catalog.json", json.dumps({"entities": [{"id": "four"}]}))
    return {"zones": zones, "repo": repo, "mt": mt, "plugin": plugin / "models", "za": za, "ds": ds, "corpus": corpus}


def lancer(f: dict, tmp: Path, *extra: str) -> tuple[subprocess.CompletedProcess, dict]:
    out = tmp / "inventaire.json"
    cmd = [sys.executable, str(OUTIL), "--zones", str(f["zones"]), "--model-training", str(f["mt"]), "--plugin", str(f["plugin"]), "--repo", str(f["repo"]), "--out", str(out), "--cache", str(tmp / "cache"), "--sans-d", "--verif", *extra]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    return r, (json.loads(out.read_text(encoding="utf-8")) if out.exists() else {})


def main() -> None:
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td); f = fabriquer(tmp)
        r, inv = lancer(f, tmp)
        assert r.returncode == 0, f"exit {r.returncode}\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}"
        assert "verdict --verif : CONFORME" in r.stdout, r.stdout[-800:]
        # schéma
        for k in ("genere_le", "racines", "totaux", "v2_racine", "model_training", "plugin", "taxonomie", "zones", "datasets", "corpus", "runs", "modeles", "incoherences", "non_utilise", "v1", "chemins_codes_en_dur", "local_d", "genere_le_local"):
            assert k in inv, k
        assert inv["v1"] == [] and inv["racines"]["v1"] is None and inv["local_d"] is None
        assert inv["totaux"]["zones"] == 2 and inv["totaux"]["datasets"] == 1 and inv["totaux"]["corpus"] == 1 and inv["totaux"]["runs"] == 1
        # jointures
        za = next(z for z in inv["zones"] if z["zone"] == f["za"])
        assert za["datasets_decoupes"] == [f["ds"]] and za["corpus"] == [f["corpus"]] and za["modeles_appris"] == ["four_det_v1"], (za["datasets_decoupes"], za["corpus"], za["modeles_appris"])
        assert za["etapes"]["modele_installe_appris"] and za["etapes"]["gpkg_revu"] and za["gpkg_courant"] == "01_zone_a_entites_l93_v1.gpkg"
        assert za["manifest"]["notes_typees"] == {"DÉCISION": 1, "TODO": 1, "ATTENTION": 1, "info": 1}, za["manifest"]["notes_typees"]
        assert za["manifest"]["contact_present"] is True and za["manifest"]["lien_drive_source"] is True and "contact" not in za["manifest"]
        assert za["manifest"]["autres_cles"]["localisation"] == "01000 Bourg", za["manifest"]["autres_cles"]
        couches = {c["nom"]: c for g in za["gpkg_entites"] for c in g["couches"]}
        assert couches["four"]["n"] == 1 and couches["four"]["revue_humaine"] and couches["tas"]["n"] == 2, couches
        # emprise (carte du site) : L93 (0,0)-(10,10) reprojeté en degrés, source = GPKG d'entités ; zone sans vecteur = non localisée
        e = za["emprise"]; assert e["source"] == "training/vecteurs" and e["fichiers"] == ["01_zone_a_entites_l93_v1.gpkg"], e
        assert abs(e["bbox"][0] + 1.3631) < 1e-3 and abs(e["bbox"][1] + 5.9839) < 1e-3 and e["bbox"][0] <= e["bbox"][2] and e["bbox"][1] <= e["bbox"][3], e
        assert e["bbox"][0] <= e["centre"][0] <= e["bbox"][2] and e["bbox"][1] <= e["centre"][1] <= e["bbox"][3], e
        assert next(z for z in inv["zones"] if z["zone"] == "region_b/02_zone_b")["emprise"] is None
        d = inv["datasets"][0]; assert d["zone"] == f["za"] and d["corpus"] == [f["corpus"]] and d["emplacements_drive"] == [f"model-training/_datasets/{f['ds']}"] and d["config_equivalent_drive_commente"] is True, d
        c = inv["corpus"][0]; assert c["runs_drive"] == ["fours/fours_1cl/runs/training/four_det_v1"] and c["drive"][0]["dossier"] == "corpus", c
        m = next(x for x in inv["modeles"] if x["nom"] == "four_det_v1")
        assert m["installe_plugin"] and m["corpus"] == [f["corpus"]] and m["zones_apprises"] == [f["za"]] and m["zones_mesurees"] == [f["za"]] and m["seuil_deploye"] == 0.3 and m["eval_reference"]["F1"] == 0.5, m
        assert m["statut_registre"] == "production" and m["registre_zones"] == ["01_zone_a"]
        # non utilisé / incohérences
        nu = inv["non_utilise"]
        # `tas` est en `ignorer:` dans la config : consommée comme masque, donc PAS « non consommée » (sémantique de l'audit)
        assert nu["zones_sans_dataset"] == ["region_b/02_zone_b"] and nu["couches_gpkg_non_consommees"] == [], nu
        assert {e["id"]: e["entrainee"] for e in nu["entites_bilan"]} == {"four": True, "tas": False, "abri": False}
        codes = {i["code"] for i in inv["incoherences"]}
        assert "SEUIL_REGISTRE_EST_F1MAX" in codes and "DESKTOP_INI" not in codes, codes
        assert inv["inbox"] == ["data_x"]
        # masquage
        txt = json.dumps(inv, ensure_ascii=False)
        assert "Dupont" not in txt and "data_<contact>" in txt and "[contact]" in txt, [l for l in txt.split(",") if "Dupont" in l][:3]
        # second lancement : cache rejoué
        r2, inv2 = lancer(f, tmp)
        assert r2.returncode == 0 and inv2["cache"]["zones"]["rejoues"] >= 2 and inv2["cache"]["zones"]["rescannes"] == 0, inv2["cache"]
        r3, inv3 = lancer(f, tmp, "--sans-model-training")
        assert r3.returncode == 0 and inv3["cache"]["model_training"]["sans_scan"] and inv3["totaux"]["runs"] == 1
        # --complet reparcourt
        r4, inv4 = lancer(f, tmp, "--complet")
        assert r4.returncode == 0 and inv4["cache"]["zones"]["rescannes"] >= 2
    print("test_inventaire_donnees : OK")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
