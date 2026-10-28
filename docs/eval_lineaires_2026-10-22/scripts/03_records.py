"""Mesures géométriques par prédiction, par annotation et par groupe fusionné — une passe
sur les masques du cache (01) ; tout le reste (variantes, courbes, bandes) se rejoue
ensuite sans toucher aux images (04).

Pour chaque image et chaque classe :
  - vérité terrain U = union des masques annotés de la classe ; variantes dilatées /
    érodées de k m (K_M) ; axe annoté = squelette de U (skimage.skeletonize) ;
  - par PRÉDICTION : aire, part de sa surface sur U_k (critère couverture, chaque k),
    squelette de la prédiction et part de ses pixels à <= t m de l'axe annoté (T_M),
    distance médiane à l'axe, appariement IoU 1-1 glouton >= 0,5 pour chaque k, IoU max ;
  - par ANNOTATION : aire, longueur d'axe (px), confiance d'atteinte d'une couverture de
    30/50/70 % de sa surface par l'union des prédictions (ordre de confiance décroissante,
    comme apparier_couverture), pour chaque k ; confiance du match IoU pour chaque k ;
    courbe (confiance, part de l'axe annoté à <= t m d'un squelette prédit) ;
  - GROUPES fusionnés comme le plugin (prédictions >= seuil de run, même classe,
    distance <= 0,5 m = 1 px, union) pour trois seuils de run : effectif, aire,
    couverture du masque fusionné, part du squelette près de l'axe, confiance selon
    trois règles (moyenne pondérée par l'aire / max / médiane) + min ; par annotation,
    la confiance d'atteinte de 50 % par les groupes selon chaque règle.

Résolution 0,5 m/px. Entrées : cache/preds_*.json, corpus COCO. Sortie : cache/records.pkl
(tableaux numpy structurés + listes pour les annotations).
Usage : D:\\veille_irlande\\venv_adaf\\Scripts\\python.exe 03_records.py [n_images_test]
"""
import json
import os
import pickle
import sys
import time
from multiprocessing import Pool

import numpy as np
from pycocotools import mask as cocomask
from pycocotools.coco import COCO
from scipy import ndimage as ndi
from skimage.morphology import skeletonize

RACINE = "D:/brouillons/eval_lineaires_2026-10-22"
CORPUS = "C:/projets/Archeologia/training-models/corpus/lineaires_648_v3"
FUSION = {"talus": "talus_fosse", "fosse": "talus_fosse"}
CLASSES = ["parcellaire", "talus_fosse", "chemin_creux"]
PX = 0.5                                    # m par pixel
K_M = [-3, -2, -1, 0, 1, 2, 5]              # dilatation (+) / érosion (-) de la vérité, en m
T_M = [1, 2, 3.5, 5, 7, 10]                 # tolérances de distance à l'axe, en m
T_GRP = [3.5, 5, 10]
X_COUV = (0.3, 0.5, 0.7)
SEUILS_RUN = {"deploye": {"parcellaire": 0.26, "talus_fosse": 0.25, "chemin_creux": 0.245},
              "s016": {"parcellaire": 0.16, "talus_fosse": 0.16, "chemin_creux": 0.16},
              "s010": {"parcellaire": 0.10, "talus_fosse": 0.10, "chemin_creux": 0.10}}
REGLES = ("moy_aire", "max", "mediane")
S8 = np.ones((3, 3), bool)
NK, NT, NX, NS, NR = len(K_M), len(T_M), len(X_COUV), len(SEUILS_RUN), len(REGLES)

DT_PRED = np.dtype([("img", "i4"), ("cls", "i1"), ("conf", "f4"), ("aire", "i4"), ("n_sp", "i4"),
                    ("cov", "f4", (NK,)), ("frac_axe", "f4", (NT,)), ("med_axe_m", "f4"),
                    ("iou_ok", "?", (NK,)), ("iou_max", "f4")])
DT_GRP = np.dtype([("img", "i4"), ("cls", "i1"), ("s_run", "i1"), ("n", "i4"), ("aire", "i4"),
                   ("cov0", "f4"), ("frac_axe", "f4", (len(T_GRP),)), ("conf", "f4", (NR,)),
                   ("conf_min", "f4")])

_cocos, _cache = {}, None


def px(m):
    return int(round(m / PX))


def masque(r):
    return cocomask.decode({"size": r["size"], "counts": r["counts"].encode("ascii")}).astype(bool)


def bbox(m):
    ys, xs = np.nonzero(m.any(axis=1))[0], np.nonzero(m.any(axis=0))[0]
    if not len(ys):
        return None
    return int(ys[0]), int(ys[-1]) + 1, int(xs[0]), int(xs[-1]) + 1


def fenetre(bb, marge, h=648, w=648):
    return (slice(max(0, bb[0] - marge), min(h, bb[1] + marge)),
            slice(max(0, bb[2] - marge), min(w, bb[3] + marge)))


def chevauche(a, b, marge=0):
    return (a is not None and b is not None and a[0] - marge < b[1] and b[0] - marge < a[1]
            and a[2] - marge < b[3] and b[2] - marge < a[3])


def edt_vers(S):
    """Distance (px) de chaque pixel au pixel True le plus proche de S (inf si S vide)."""
    if not S.any():
        return np.full(S.shape, np.inf, np.float32)
    return ndi.distance_transform_edt(~S)


def variantes(U):
    """{k: U dilaté (k>0) / érodé (k<0) de |k| m}."""
    if not U.any():
        return {k: U for k in K_M}
    d_out = ndi.distance_transform_edt(~U)
    d_in = ndi.distance_transform_edt(U)
    return {k: (d_out <= px(k)) if k > 0 else (d_in > px(-k)) if k < 0 else U for k in K_M}


def conf_regle(confs, aires, regle):
    if regle == "moy_aire":
        return float(np.average(confs, weights=aires))
    if regle == "max":
        return float(max(confs))
    return float(np.median(confs))


def init(cache):
    global _cocos, _cache
    _cache = cache
    _cocos = {s: COCO(os.path.join(CORPUS, s, "_annotations.coco.json")) for s in ("valid", "test")}


def traiter(k_img):
    e = _cache[k_img]
    coco = _cocos[e["split"]]
    cats = {c["id"]: c["name"] for c in coco.loadCats(coco.getCatIds())}
    objs, cls_gt, ids_gt = [], [], []
    for a in coco.loadAnns(coco.getAnnIds(imgIds=e["image_id"])):
        objs.append(coco.annToMask(a).astype(bool))
        cls_gt.append(FUSION.get(cats[a["category_id"]], cats[a["category_id"]]))
        ids_gt.append(a["id"])
    preds = [(p["conf"], p["cls"], masque(p["rle"])) for p in e["preds"]]  # par conf décroissante
    H, W = 648, 648
    bb_gt = [bbox(g) for g in objs]
    bb_pred = [bbox(m) for _, _, m in preds]
    aire_pred = [int(m.sum()) for _, _, m in preds]
    recs_pred = np.zeros(len(preds), DT_PRED)
    garder = np.zeros(len(preds), bool)
    recs_gt, recs_grp = [], []
    for c in CLASSES:
        ic = CLASSES.index(c)
        idx_p = [i for i, p in enumerate(preds) if p[1] == c and bb_pred[i] is not None]
        idx_g = [j for j, g in enumerate(cls_gt) if g == c and bb_gt[j] is not None]
        if not idx_p and not idx_g:
            continue
        U = np.zeros((H, W), bool)
        for j in idx_g:
            U |= objs[j]
        Uk = variantes(U)
        S = skeletonize(U) if U.any() else U
        d_axe = edt_vers(S)
        # --- prédictions
        skel_pred, d_pred = {}, {}
        for i in idx_p:
            conf, _, m = preds[i]
            aire = aire_pred[i]
            w = fenetre(bb_pred[i], 1)
            sp = np.zeros((H, W), bool)
            sp[w] = skeletonize(m[w])
            skel_pred[i] = sp
            # distance au squelette prédit, calculée UNE fois sur sa fenêtre (marge = tolérance max)
            w2 = fenetre(bb_pred[i], px(max(T_M)) + 1)
            d_pred[i] = (w2, edt_vers(sp[w2]).astype(np.float32))
            da = d_axe[sp]
            r = recs_pred[i]
            r["img"], r["cls"], r["conf"], r["aire"], r["n_sp"] = k_img, ic, conf, aire, int(sp.sum())
            mw = m[w]
            r["cov"] = [float((mw & Uk[k][w]).sum()) / aire for k in K_M]
            r["frac_axe"] = [float((da <= px(t)).mean()) if len(da) else 0.0 for t in T_M]
            r["med_axe_m"] = float(np.median(da)) * PX if len(da) else np.inf
            garder[i] = True
        # --- annotations (objets)
        Gk_obj = {}
        for j in idx_g:
            g = objs[j]
            w = fenetre(bb_gt[j], px(max(K_M)) + 1)
            gc = g[w]
            d_out = ndi.distance_transform_edt(~gc)
            d_in = ndi.distance_transform_edt(gc)
            Gk = {k: (d_out <= px(k)) if k > 0 else (d_in > px(-k)) if k < 0 else gc for k in K_M}
            Gk_obj[j] = (w, Gk, {k: int(Gk[k].sum()) for k in K_M})
            sg = skeletonize(gc)
            len_g = int(sg.sum())
            cands = [i for i in idx_p if chevauche(bb_pred[i], bb_gt[j], px(max(K_M)) + 1)]
            attain = np.full((NK, NX), np.nan, np.float32)
            for ki, k in enumerate(K_M):
                ag = Gk_obj[j][2][k]
                if not ag:
                    continue
                acc = np.zeros_like(gc)
                for i in cands:
                    acc |= preds[i][2][w] & Gk[k]
                    f = acc.sum() / ag
                    for xi, X in enumerate(X_COUV):
                        if np.isnan(attain[ki, xi]) and f >= X:
                            attain[ki, xi] = preds[i][0]
                    if not np.isnan(attain[ki, -1]):
                        break
            # axe : part de l'axe annoté à <= t m d'un squelette prédit, selon la confiance
            bp = [[] for _ in T_M]
            if len_g:
                ys, xs = np.nonzero(sg)
                ys, xs = ys + w[0].start, xs + w[1].start          # coordonnées image de l'axe annoté
                couvert = [np.zeros(len_g, bool) for _ in T_M]
                for i in [i for i in idx_p if chevauche(bb_pred[i], bb_gt[j], px(max(T_M)) + 1)]:
                    (wy, wx), di = d_pred[i]
                    dedans = (ys >= wy.start) & (ys < wy.stop) & (xs >= wx.start) & (xs < wx.stop)
                    if not dedans.any():
                        continue
                    d = np.full(len_g, np.inf, np.float32)
                    d[dedans] = di[ys[dedans] - wy.start, xs[dedans] - wx.start]
                    for ti, t in enumerate(T_M):
                        nouveau = (d <= px(t)) & ~couvert[ti]
                        if nouveau.any():
                            couvert[ti] |= nouveau
                            bp[ti].append((float(preds[i][0]), float(couvert[ti].mean())))
            recs_gt.append({"img": k_img, "cls": ic, "ann_id": ids_gt[j], "aire": int(g.sum()),
                            "len_axe": len_g, "attain": attain, "bp": bp,
                            "iou_conf": np.full(NK, np.nan, np.float32),
                            "grp_attain": np.full((NS, NR), np.nan, np.float32)})
        pos_gt = {j: len(recs_gt) - len(idx_g) + n for n, j in enumerate(idx_g)}
        # --- IoU 1-1 glouton, pour chaque k
        for ki, k in enumerate(K_M):
            pris = set()
            for i in idx_p:
                m = preds[i][2]
                meilleur, mj = 0.0, -1
                for j in idx_g:
                    if j in pris or not chevauche(bb_pred[i], bb_gt[j], px(max(K_M)) + 1):
                        continue
                    w, Gk, ag = Gk_obj[j]
                    inter = int((m[w] & Gk[k]).sum())
                    iou = inter / (aire_pred[i] + ag[k] - inter) if inter else 0.0
                    if iou > meilleur:
                        meilleur, mj = iou, j
                if k == 0:
                    recs_pred[i]["iou_max"] = max(float(recs_pred[i]["iou_max"]), float(meilleur))
                if meilleur >= 0.5:
                    pris.add(mj)
                    recs_pred[i]["iou_ok"][ki] = True
                    recs_gt[pos_gt[mj]]["iou_conf"][ki] = preds[i][0]
        # --- groupes fusionnés (plugin : même classe, distance <= 0,5 m)
        for si, (s_nom, seuils) in enumerate(SEUILS_RUN.items()):
            sel = [i for i in idx_p if preds[i][0] >= seuils[c]]
            if not sel:
                continue
            union = np.zeros((H, W), bool)
            for i in sel:
                union |= preds[i][2]
            lab, n = ndi.label(ndi.binary_dilation(union, S8), S8)
            membres = {}
            for i in sel:
                membres.setdefault(int(lab[preds[i][2]][0]), []).append(i)
            groupes = []
            for comp, mem in membres.items():
                gm = np.zeros((H, W), bool)
                for i in mem:
                    gm |= preds[i][2]
                aire = int(gm.sum())
                w = fenetre(bbox(gm), 1)
                sp = np.zeros((H, W), bool)
                sp[w] = skeletonize(gm[w])
                da = d_axe[sp]
                confs = [preds[i][0] for i in mem]
                aires = [aire_pred[i] for i in mem]
                g = np.zeros((), DT_GRP)
                g["img"], g["cls"], g["s_run"], g["n"], g["aire"] = k_img, ic, si, len(mem), aire
                g["cov0"] = float((gm[w] & U[w]).sum()) / aire
                g["frac_axe"] = [float((da <= px(t)).mean()) if len(da) else 0.0 for t in T_GRP]
                g["conf"] = [conf_regle(confs, aires, r) for r in REGLES]
                g["conf_min"] = min(confs)
                groupes.append((g, gm))
                recs_grp.append(g)
            for ri in range(NR):
                ordre = sorted(groupes, key=lambda t: -float(t[0]["conf"][ri]))
                for j in idx_g:
                    w, Gk, ag = Gk_obj[j]
                    if not ag[0]:
                        continue
                    acc = np.zeros_like(Gk[0])
                    for g, gm in ordre:
                        acc |= gm[w] & Gk[0]
                        if acc.sum() / ag[0] >= 0.5:
                            recs_gt[pos_gt[j]]["grp_attain"][si, ri] = g["conf"][ri]
                            break
    return recs_pred[garder], recs_gt, (np.array(recs_grp, DT_GRP) if recs_grp else np.zeros(0, DT_GRP))


def main():
    cache = []
    for split in ("valid", "test"):
        chemin = f"{RACINE}/cache/preds_{split}.json"
        if not os.path.exists(chemin):
            assert len(sys.argv) > 1, f"cache incomplet : {chemin}"  # essai partiel seulement
            continue
        with open(chemin, encoding="utf-8") as f:
            cache += json.load(f)
    n = int(sys.argv[1]) if len(sys.argv) > 1 else len(cache)
    images = [{"zone": e["zone"], "split": e["split"], "file": e["file_name"], "image_id": e["image_id"]}
              for e in cache[:n]]
    t0 = time.time()
    P, G, R = [], [], []
    with Pool(6, initializer=init, initargs=(cache,)) as pool:
        for k, (rp, rg, rr) in enumerate(pool.imap(traiter, range(n), chunksize=4)):
            P.append(rp); G += rg; R.append(rr)
            if k % 200 == 0:
                print(f"{k}/{n} {time.time() - t0:.0f}s", flush=True)
    P, R = np.concatenate(P), np.concatenate(R)
    sortie = f"{RACINE}/cache/records.pkl" if n == len(cache) else f"{RACINE}/cache/records_test{n}.pkl"
    with open(sortie, "wb") as f:
        pickle.dump({"images": images, "preds": P, "gts": G, "groupes": R, "K_M": K_M, "T_M": T_M,
                     "T_GRP": T_GRP, "X_COUV": X_COUV, "CLASSES": CLASSES,
                     "SEUILS_RUN": SEUILS_RUN, "REGLES": REGLES}, f)
    print(f"fini : {len(P)} prédictions, {len(G)} annotations, {len(R)} groupes, {time.time() - t0:.0f}s -> {sortie}")


if __name__ == "__main__":
    main()
