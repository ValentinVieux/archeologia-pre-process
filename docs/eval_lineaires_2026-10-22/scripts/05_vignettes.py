"""Vignettes réelles : prédictions du modèle contre vérité terrain, tirées des zones
d'évaluation (tuiles LD 648 px du corpus, 0,5 m/px). Sélection automatique par les
mesures de 03 (records.pkl), à conf >= seuil déployé de la classe :
  bonne        : IoU 1-1 >= 0,7
  fragmentee   : annotation retrouvée à 50 % de couverture par >= 3 prédictions, mais
                 aucune n'atteint l'IoU 0,5
  decalee      : couverture < 50 % mais >= 50 % du squelette prédit à <= 5 m de l'axe
                 (médiane entre 3 et 8 m)
  fausse       : couverture 0 et squelette à > 10 m de tout axe annoté
  fine_dans_masque : prédiction entièrement dans le masque (couverture >= 0,9) mais IoU < 0,5
                 — le masque de 7 m est plus large que l'objet détecté
  large_sur_axe : centrée sur l'axe (>= 80 % du squelette à <= 2 m) mais couverture < 0,5
                 — la prédiction déborde du masque de 7 m
Rendu : fond LD, masque annoté en jaune (contour + voile), prédiction en bleu (vraie au
critère couverture) ou rouge (fausse), confiance en étiquette. Sortie : figures/vignette_*.png
et figures/fig_vignettes.png (planche). Entrées : cache/preds_*.json, cache/records.pkl, corpus.
"""
import json
import os
import pickle

import numpy as np
from PIL import Image
from pycocotools import mask as cocomask
from pycocotools.coco import COCO

RACINE = "D:/brouillons/eval_lineaires_2026-10-22"
CORPUS = "C:/projets/Archeologia/training-models/corpus/lineaires_648_v3"
FUSION = {"talus": "talus_fosse", "fosse": "talus_fosse"}
SEUILS = {"parcellaire": 0.26, "talus_fosse": 0.25, "chemin_creux": 0.245}
ZONES = {"parcellaire": ["grand_est/54_foret_de_haye", "centre_val_de_loire/41_blois"],
         "talus_fosse": ["centre_val_de_loire/41_blois", "ile_de_france/77_fontainebleau"],
         "chemin_creux": ["ile_de_france/78_rambouillet"]}
JAUNE, BLEU, ROUGE = "#eda100", "#2a78d6", "#e34948"


def masque(r):
    return cocomask.decode({"size": r["size"], "counts": r["counts"].encode("ascii")}).astype(bool)


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    R = pickle.load(open(f"{RACINE}/cache/records.pkl", "rb"))
    P, G, images, CLASSES, K_M, T_M = R["preds"], R["gts"], R["images"], R["CLASSES"], R["K_M"], R["T_M"]
    cache = []
    for split in ("valid", "test"):
        cache += json.load(open(f"{RACINE}/cache/preds_{split}.json", encoding="utf-8"))
    cocos = {s: COCO(os.path.join(CORPUS, s, "_annotations.coco.json")) for s in ("valid", "test")}
    zone_img = np.array([i["zone"] for i in images])
    k0, t2, t5, t10 = K_M.index(0), T_M.index(2), T_M.index(5), T_M.index(10)
    rng = np.random.default_rng(7)

    def gts_img(k):
        e = cache[k]
        coco = cocos[e["split"]]
        cats = {c["id"]: c["name"] for c in coco.loadCats(coco.getCatIds())}
        out = []
        for a in coco.loadAnns(coco.getAnnIds(imgIds=e["image_id"])):
            c = cats[a["category_id"]]
            out.append((FUSION.get(c, c), coco.annToMask(a).astype(bool)))
        return out

    def preds_img(k, c):
        e = cache[k]
        return [(p["conf"], masque(p["rle"])) for p in e["preds"] if p["cls"] == c]

    def choisir(masque_sel, n=1):
        idx = np.nonzero(masque_sel)[0]
        return [int(i) for i in rng.choice(idx, size=min(n, len(idx)), replace=False)] if len(idx) else []

    selection = []  # (titre, classe, img, centre (y, x), mise en avant)
    for c in ("parcellaire", "talus_fosse", "chemin_creux"):
        ic = CLASSES.index(c)
        s = SEUILS[c]
        base = (P["cls"] == ic) & (P["conf"] >= s) & np.isin(zone_img[P["img"]], ZONES[c])
        cov, fa, iou = P["cov"][:, k0], P["frac_axe"], P["iou_max"]
        cas = {
            "bonne": base & P["iou_ok"][:, k0] & (iou >= 0.7) & (P["conf"] >= 0.45),
            "decalee": base & (cov < 0.5) & (fa[:, t5] >= 0.5) & (P["med_axe_m"] >= 3) & (P["med_axe_m"] <= 8) & (P["aire"] >= 400),
            "fausse": base & (cov == 0) & (fa[:, t10] == 0) & (P["conf"] >= 0.40) & (P["aire"] >= 400),
            "fine_dans_masque": base & (cov >= 0.9) & (iou < 0.5) & (P["aire"] >= 300) & (P["conf"] >= 0.35),
            "large_sur_axe": base & (cov < 0.5) & (fa[:, t2] >= 0.6) & (P["aire"] >= 300),
        }
        n_par_cas = {"bonne": 1, "decalee": 1, "fausse": 1, "fine_dans_masque": 1, "large_sur_axe": 1} if c == "parcellaire" else {"bonne": 1, "fausse": 0, "decalee": 0, "fine_dans_masque": 0, "large_sur_axe": 0}
        for nom, m in cas.items():
            for i in choisir(m, n_par_cas[nom]):
                selection.append((nom, c, int(P["img"][i]), float(P["conf"][i]), i))
        # fragmentée : annotation retrouvée à la couverture (>= s), pas à l'IoU, >= 3 prédictions dessus
        if c == "parcellaire":
            cands = [g for g in G if g["cls"] == ic and zone_img[g["img"]] in ZONES[c]
                     and np.isnan(g["iou_conf"][k0]) and not np.isnan(g["attain"][k0, 1]) and g["attain"][k0, 1] >= s
                     and g["len_axe"] >= 120]
            rng.shuffle(cands)
            for g in cands[:40]:
                gm = [m for cc, m in gts_img(g["img"]) if cc == c]
                pm = [(cf, m) for cf, m in preds_img(g["img"], c) if cf >= s]
                # l'annotation précise : celle de même aire
                gts = [m for cc, m in gts_img(g["img"]) if cc == c and int(m.sum()) == g["aire"]]
                if not gts:
                    continue
                n_sur = sum(1 for cf, m in pm if (m & gts[0]).sum() >= 0.5 * m.sum())
                if n_sur >= 3:
                    selection.append(("fragmentee", c, g["img"], None, ("gt", g["aire"])))
                    break

    fig, axes = plt.subplots(2, 4, figsize=(13, 8.0))
    axes = axes.ravel()
    legendes = {"bonne": "bonne (IoU ≥ 0,7)", "fragmentee": "fragmentée (vraie à la couverture, fausse à l'IoU)",
                "decalee": "décalée (axe à 3–8 m, fausse aux deux critères)", "fausse": "fausse (loin de tout axe annoté)",
                "fine_dans_masque": "prédiction fine dans un masque de 7 m (IoU < 0,5)",
                "large_sur_axe": "prédiction large, centrée sur l'axe (couverture < 0,5)"}
    meta = []
    for n, (nom, c, k, conf, ref) in enumerate(selection[:8]):
        ax = axes[n]
        e = cache[k]
        im = np.asarray(Image.open(os.path.join(CORPUS, e["split"], e["file_name"])).convert("L"))
        gts = [m for cc, m in gts_img(k) if cc == c]
        if isinstance(ref, tuple):
            cible = [m for m in gts if int(m.sum()) == ref[1]][0]
            preds = [(cf, m) for cf, m in preds_img(k, c) if cf >= SEUILS[c] and (m & cible).sum() >= 0.5 * m.sum()]
            centre = np.argwhere(cible).mean(axis=0)
        else:
            pm = masque(e["preds"][[j for j, p in enumerate(e["preds"]) if p["cls"] == c and abs(p["conf"] - conf) < 1e-6][0]]["rle"])
            preds = [(conf, pm)]
            centre = np.argwhere(pm).mean(axis=0)
        cy, cx = int(centre[0]), int(centre[1])
        demi = 110
        y0, x0 = int(np.clip(cy - demi, 0, 648 - 2 * demi)), int(np.clip(cx - demi, 0, 648 - 2 * demi))
        w = (slice(y0, y0 + 2 * demi), slice(x0, x0 + 2 * demi))
        ax.imshow(im[w], cmap="gray", vmin=0, vmax=255)
        for g in gts:
            if g[w].any():
                ax.contour(g[w].astype(float), levels=[0.5], colors=[JAUNE], linewidths=1.4)
                ax.imshow(np.ma.masked_where(~g[w], g[w]), cmap=matplotlib.colors.ListedColormap([JAUNE]), alpha=0.18)
        for cf, m in preds:
            union_gt = np.zeros_like(m)
            for g in gts:
                union_gt |= g
            vraie = (m & union_gt).sum() >= 0.5 * m.sum()
            ax.contour(m[w].astype(float), levels=[0.5], colors=[BLEU if vraie else ROUGE], linewidths=1.6)
            yy, xx = np.argwhere(m[w]).mean(axis=0) if m[w].any() else (10, 10)
            ax.text(xx, yy, f"{cf:.2f}", color="white", fontsize=7, ha="center", va="center",
                    bbox=dict(boxstyle="round,pad=0.15", fc=(BLEU if vraie else ROUGE), ec="none", alpha=0.9))
        ax.set_xticks([]); ax.set_yticks([])
        import textwrap
        ax.set_title("\n".join(textwrap.wrap(f"{c} — {legendes[nom]}", 46)), fontsize=7.6, loc="left")
        ax.plot([8, 8 + 40], [2 * demi - 10, 2 * demi - 10], color="white", lw=2)
        ax.text(8, 2 * demi - 14, "20 m", color="white", fontsize=7)
        meta.append({"cas": nom, "classe": c, "image": e["file_name"], "zone": e["zone"], "split": e["split"],
                     "conf": conf, "n_preds_affichees": len(preds)})
        ext = fig.canvas.get_renderer() if False else None
    for ax in axes[len(selection[:8]):]:
        ax.axis("off")
    fig.suptitle("Prédictions (bleu = vraie au critère couverture, rouge = fausse) contre masques annotés (jaune, tampon de 7 m) — fenêtres de 110 m",
                 fontsize=9, x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.96), h_pad=3.5)
    fig.savefig(f"{RACINE}/figures/fig_vignettes.png", dpi=130)
    json.dump(meta, open(f"{RACINE}/tables/06_vignettes.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(json.dumps(meta, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
