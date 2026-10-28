"""Contrôle : les masques mis en cache (01) reproduisent-ils l'évaluation livrée ?

1. Recalcule, image par image, le critère COUVERTURE (apparier_couverture de courbes_eval,
   importé tel quel) et le critère IoU 1-1 (même code que courbes_eval.inferer) sur les
   masques du cache, et compare aux appariements.json livrés dans le plugin
   (nombre de prédictions, vraies, fausses, annotations retrouvées, par image).
2. Re-dérive les catégories de fiabilité du model_card (zones déclarées, seuils retenus)
   avec les fonctions de courbes_eval — contrôle de ma lecture de la méthode.

Entrées : cache/preds_*.json, corpus COCO, entrainement/evaluation*/appariements.json,
model_card.yaml. Sortie : tables/00_reproduction.json.
"""
import json
import os
import sys

import numpy as np
from pycocotools import mask as cocomask
from pycocotools.coco import COCO

sys.path.insert(0, "C:/projets/Archeologia/training-models/tools")
import courbes_eval as ce  # noqa: E402

RACINE = "D:/brouillons/eval_lineaires_2026-10-22"
CORPUS = "C:/projets/Archeologia/training-models/corpus/lineaires_648_v3"
MODELE = ("C:/Users/valen/AppData/Roaming/QGIS/QGIS3/profiles/default/python/plugins/"
          "archeologia-pipeline/data/models/lineaires_seg_v3_1")
FUSION = {"talus": "talus_fosse", "fosse": "talus_fosse"}
SEUILS = {"parcellaire": 0.26, "talus_fosse": 0.25, "chemin_creux": 0.245}
ZONES = {"parcellaire": ["grand_est/54_foret_de_haye", "centre_val_de_loire/41_blois"],
         "talus_fosse": ["centre_val_de_loire/41_blois", "ile_de_france/77_fontainebleau"],
         "chemin_creux": ["ile_de_france/78_rambouillet"]}


def charger_cache():
    out = []
    for split in ("valid", "test"):
        with open(f"{RACINE}/cache/preds_{split}.json", encoding="utf-8") as f:
            out += json.load(f)
    return out


def masque(r):
    return cocomask.decode({"size": r["size"], "counts": r["counts"].encode("ascii")}).astype(bool)


def gts_image(coco, cats, img_id):
    objs, cls = [], []
    for a in coco.loadAnns(coco.getAnnIds(imgIds=img_id)):
        c = cats[a["category_id"]]
        objs.append(coco.annToMask(a).astype(bool))
        cls.append(FUSION.get(c, c))
    return objs, cls


def iou_1_1(preds, objs, cls_gt):
    pris = [False] * len(objs)
    matches, fps = [], []
    for conf, c, m in preds:
        meilleur, mi = 0.0, -1
        for j, g in enumerate(objs):
            if pris[j] or cls_gt[j] != c:
                continue
            inter = np.logical_and(m, g).sum()
            iou = inter / np.logical_or(m, g).sum() if inter else 0.0
            if iou > meilleur:
                meilleur, mi = iou, j
        if meilleur >= 0.5:
            pris[mi] = True
            matches.append([conf, float(meilleur), c])
        else:
            fps.append([conf, c])
    return matches, fps


def main():
    cache = charger_cache()
    off_cov = json.load(open(f"{MODELE}/entrainement/evaluation_couverture/appariements.json", encoding="utf-8"))
    off_iou = json.load(open(f"{MODELE}/entrainement/evaluation/appariements.json", encoding="utf-8"))
    enr_cov = off_cov["lineaires_seg_v3_1"]["enregs"]
    enr_iou = off_iou["lineaires_seg_v3_1"]["enregs"]
    assert len(cache) == len(enr_cov) == len(enr_iou) == 2388
    cocos = {s: COCO(os.path.join(CORPUS, s, "_annotations.coco.json")) for s in ("valid", "test")}
    ecarts = {"n_pred": 0, "cov_tp": 0, "cov_fp": 0, "cov_match": 0, "iou_tp": 0, "iou_fp": 0, "images": 0}
    tot = {"n_pred": 0, "cov_tp": 0, "cov_fp": 0, "cov_match": 0, "iou_tp": 0}
    for k, e in enumerate(cache):
        coco = cocos[e["split"]]
        cats = {c["id"]: c["name"] for c in coco.loadCats(coco.getCatIds())}
        objs, cls_gt = gts_image(coco, cats, e["image_id"])
        preds = [(p["conf"], p["cls"], masque(p["rle"])) for p in e["preds"]]
        oc, oi = enr_cov[k], enr_iou[k]
        assert oc["zone"] == e["zone"] and oc["n_gt"] == len(objs), (k, oc["zone"], e["zone"])
        n_off = len(oc["fps"]) + len(oc["tps_pred"])
        m, f, t = ce.apparier_couverture(preds, objs, cls_gt)
        mi, fi = iou_1_1(preds, objs, cls_gt)
        d = {"n_pred": len(preds) != n_off, "cov_tp": len(t) != len(oc["tps_pred"]),
             "cov_fp": len(f) != len(oc["fps"]), "cov_match": len(m) != len(oc["matches"]),
             "iou_tp": len(mi) != len(oi["matches"]), "iou_fp": len(fi) != len(oi["fps"])}
        for kk, v in d.items():
            ecarts[kk] += int(v)
        ecarts["images"] += int(any(d.values()))
        tot["n_pred"] += len(preds); tot["cov_tp"] += len(t); tot["cov_fp"] += len(f)
        tot["cov_match"] += len(m); tot["iou_tp"] += len(mi)
        if k % 300 == 0:
            print(k, ecarts, flush=True)
    # 2. re-dérivation des catégories du model_card
    met = json.load(open(f"{MODELE}/entrainement/evaluation_couverture/metriques_eval.json", encoding="utf-8"))
    pzc = met["modeles"]["lineaires_seg_v3_1"]["par_zone_classe"]
    rederive = {}
    for c, zones in ZONES.items():
        bandes = None
        for z in zones:
            bz = pzc[z][c]["bandes"]
            if bandes is None:
                bandes = [dict(b) for b in bz]
            else:
                for acc, b in zip(bandes, bz):
                    acc["tp"] += b["tp"]; acc["fp"] += b["fp"]
        cats = ce.fiabilite_par_classe(bandes, SEUILS[c], ce.coupures_fiabilite(bandes, SEUILS[c]))
        rederive[c] = cats
    res = {"ecarts_par_image": ecarts, "totaux_cache": tot, "n_images": len(cache),
           "categories_rederivees_model_card": rederive}
    os.makedirs(f"{RACINE}/tables", exist_ok=True)
    json.dump(res, open(f"{RACINE}/tables/00_reproduction.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(json.dumps(res, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
