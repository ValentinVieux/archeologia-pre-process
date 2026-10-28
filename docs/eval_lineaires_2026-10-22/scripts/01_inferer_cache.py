"""Inférence du modèle lineaires_seg_v3_1 sur valid+test du corpus lineaires_648_v3,
au plancher 0,05, EXACTEMENT comme tools/courbes_eval.py:inferer (même chargement,
même predict, même ordre d'images), mais en gardant les MASQUES prédits (RLE COCO)
pour pouvoir rejouer les critères d'appariement hors GPU.

Sortie : cache/preds_<split>.json — une entrée par image, dans l'ordre coco.getImgIds().
Entrées : poids du plugin (weights/best.pth @648), corpus COCO de training-models.
Usage : D:\veille_irlande\venv_adaf\Scripts\python.exe 01_inferer_cache.py
"""
import json
import os
import sys
import time
import warnings

warnings.filterwarnings("ignore")
import numpy as np
from PIL import Image
from pycocotools import mask as cocomask
from pycocotools.coco import COCO
from rfdetr import RFDETR

POIDS = ("C:/Users/valen/AppData/Roaming/QGIS/QGIS3/profiles/default/python/plugins/"
         "archeologia-pipeline/data/models/lineaires_seg_v3_1/weights/best.pth")
CORPUS = "C:/projets/Archeologia/training-models/corpus/lineaires_648_v3"
OUT = "D:/brouillons/eval_lineaires_2026-10-22/cache"
NOMS = ["parcellaire", "talus_fosse", "chemin_creux"]
DECAL = 0          # class_offset du sidecar best.json
PLANCHER = 0.05
RESOLUTION = 648


def rle(mask):
    r = cocomask.encode(np.asfortranarray(mask.astype(np.uint8)))
    return {"size": r["size"], "counts": r["counts"].decode("ascii")}


def main():
    os.makedirs(OUT, exist_ok=True)
    modele = RFDETR.from_checkpoint(POIDS, resolution=RESOLUTION)
    assert getattr(modele.model_config, "segmentation_head", False)
    modele.optimize_for_inference()
    for split in ("valid", "test"):
        dossier = os.path.join(CORPUS, split)
        coco = COCO(os.path.join(dossier, "_annotations.coco.json"))
        entrees, t0 = [], time.time()
        ids = coco.getImgIds()
        for k, img_id in enumerate(ids):
            info = coco.loadImgs(img_id)[0]
            im = Image.open(os.path.join(dossier, info["file_name"])).convert("RGB")
            d = modele.predict(im, threshold=PLANCHER)
            preds = []
            if len(d):
                assert d.mask is not None
                for i in np.argsort(-d.confidence):
                    idx = int(d.class_id[i]) - DECAL
                    if not (0 <= idx < len(NOMS)):
                        continue
                    preds.append({"conf": float(d.confidence[i]), "cls": NOMS[idx],
                                  "rle": rle(d.mask[i].astype(bool))})
            entrees.append({"split": split, "zone": info.get("zone", ""), "image_id": img_id,
                            "file_name": info["file_name"], "preds": preds})
            if k % 100 == 0:
                print(f"{split} {k}/{len(ids)} {time.time() - t0:.0f}s", flush=True)
        with open(os.path.join(OUT, f"preds_{split}.json"), "w", encoding="utf-8") as f:
            json.dump(entrees, f)
        print(f"{split} : {len(entrees)} images, {sum(len(e['preds']) for e in entrees)} prédictions, "
              f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
