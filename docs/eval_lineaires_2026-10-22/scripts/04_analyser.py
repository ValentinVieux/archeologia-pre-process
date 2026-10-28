"""Variantes d'appariement rejouées sur les mesures de 03 (sans image ni GPU).

Pour chaque classe et chaque variante, on fabrique les trois listes de confiances que
courbes_eval manipule (prédictions vraies côté précision, prédictions fausses, annotations
retrouvées côté rappel) et on applique SA logique : seuil F1-max, bloc etude_seuil
(F2-max, plateau 95 %, seuil proposé, FP/image, tableau, bandes) — réimplémentée en
numpy (`evaluer`, contrôlée à l'identique contre ce.bloc_metriques sur l'évaluation livrée)
— puis coupures_fiabilite / fiabilite_par_classe importées telles quelles de courbes_eval,
au seuil déployé de la classe et sur ses zones déclarées (model_card).

Variantes :
  iou_k         IoU 1-1 >= 0,5 sur la vérité dilatée/érodée de k m
  couv_k_X      couverture >= X de la prédiction par la vérité (k m) ; annotation retrouvée
                à >= X de sa surface (X = 0,3 / 0,5 / 0,7 ; k != 0 -> X = 0,5)
  axe_t         >= 50 % du squelette prédit à <= t m de l'axe annoté ; annotation retrouvée
                dès que 50 % de son axe est à <= t m d'un squelette prédit
  fusion_s_r    groupes fusionnés comme le plugin (seuil de run s, règle de confiance r),
                vrai = couverture >= 0,5 du masque fusionné ; annotation retrouvée à 50 %
                par les groupes (ordre de la règle)
  fusion_s_r_axe5  idem, vrai = >= 50 % du squelette du groupe à <= 5 m de l'axe
Plus : rappel/précision EN LONGUEUR d'axe (part de l'axe annoté à <= t m d'un squelette
prédit ; part du squelette prédit à <= t m d'un axe annoté), effets 1 et 2 observés le
2026-10-21 (bandes ajoutées sous le seuil, chute de confiance des groupes).

Entrées : cache/records.pkl, appariements.json livré (contrôle). Sorties : tables/*.json,
figures/*.png.
"""
import json
import os
import pickle
import sys

import numpy as np

sys.path.insert(0, "C:/projets/Archeologia/training-models/tools")
import courbes_eval as ce  # noqa: E402

RACINE = "D:/brouillons/eval_lineaires_2026-10-22"
MODELE = ("C:/Users/valen/AppData/Roaming/QGIS/QGIS3/profiles/default/python/plugins/"
          "archeologia-pipeline/data/models/lineaires_seg_v3_1")
SEUILS = {"parcellaire": 0.26, "talus_fosse": 0.25, "chemin_creux": 0.245}
ZONES_FIAB = {"parcellaire": ["grand_est/54_foret_de_haye", "centre_val_de_loire/41_blois"],
              "talus_fosse": ["centre_val_de_loire/41_blois", "ile_de_france/77_fontainebleau"],
              "chemin_creux": ["ile_de_france/78_rambouillet"]}
COUPURES_CARD = {"parcellaire": {"possible": 0.26, "probable": 0.30, "quasi_certain": 0.50},
                 "talus_fosse": {"possible": 0.25, "probable": 0.30, "quasi_certain": 0.75},
                 "chemin_creux": {"probable": 0.245}}
PLANCHER = 0.05
GRILLE = ce.grille(PLANCHER)
PAS_TAB = np.arange(0.05, 0.651, 0.05)
PAL = {"iou": "#2a78d6", "couv": "#eb6834", "axe": "#1baf7a", "fusion": "#6250d6", "autre": "#eda100",
       "gris": "#8a8984"}


# ------------------------------------------------------------------ évaluation vectorisée
def _bandes(conf_tp, conf_fp):
    bords = np.array([round(0.01 * k, 2) - 1e-9 for k in range(5, 100)] + [np.inf])
    htp, _ = np.histogram(conf_tp, bords)
    hfp, _ = np.histogram(conf_fp, bords)
    return [{"lo": round(0.01 * k, 2), "hi": round(0.01 * (k + 1), 2), "tp": int(htp[i]), "fp": int(hfp[i])}
            for i, k in enumerate(range(5, 100))]


def _ge(sorted_vals, s):
    """Nombre de valeurs >= s (comme `m[0] >= s` de courbes_eval)."""
    return len(sorted_vals) - np.searchsorted(sorted_vals, s, side="left")


def evaluer(conf_tp_p, conf_fp, conf_tp_r, ngt, n_img, seuil=None):
    """Équivalent vectorisé de ce.bloc_metriques (sans AP50 ni iou_median)."""
    tp_p, fp, tp_r = np.sort(conf_tp_p), np.sort(conf_fp), np.sort(conf_tp_r)
    TP = np.array([_ge(tp_p, s) for s in GRILLE], float)
    FP = np.array([_ge(fp, s) for s in GRILLE], float)
    TR = np.array([_ge(tp_r, s) for s in GRILLE], float)
    with np.errstate(invalid="ignore", divide="ignore"):
        P = np.where(TP + FP > 0, TP / (TP + FP), 1.0)
        R = TR / ngt if ngt else np.zeros_like(TR)
        F1 = np.where(P + R > 0, 2 * P * R / (P + R), 0.0)
        F2 = np.where(P + R > 0, 5 * P * R / (4 * P + R), 0.0)
    i1, i2 = int(np.argmax(F1)), int(np.argmax(F2))
    plat = {}
    for frac in ce.PLATEAUX_F1:
        ok = np.nonzero(F1 >= frac * F1[i1])[0]
        plat[frac] = (int(ok[0]), int(ok[-1]))
    lo95 = plat[0.95][0]
    ip = max(i2, lo95)
    tp_add, fp_add = TP[ip] - TP[i1], FP[ip] - FP[i1]
    marg = round(tp_add / (tp_add + fp_add), 4) if tp_add + fp_add else None
    tableau = [{"seuil": float(s), "P": round(float(P[i]), 4), "R": round(float(R[i]), 4),
                "F1": round(float(F1[i]), 4), "F2": round(float(F2[i]), 4),
                "fp_img": round(float(FP[i]) / n_img, 4) if n_img else None}
               for i, s in enumerate(GRILLE) if abs(s / 0.05 - round(s / 0.05)) <= 1e-6]
    bandes = _bandes(tp_p, fp)
    sp = float(GRILLE[ip])
    out = {"seuil_f1max": float(GRILLE[i1]), "F1": round(float(F1[i1]), 4),
           "P": round(float(P[i1]), 4), "R": round(float(R[i1]), 4), "n_gt": int(ngt),
           "etude_seuil": {
               "seuil_f2max": float(GRILLE[i2]), "F2": round(float(F2[i2]), 4),
               "P_f2": round(float(P[i2]), 4), "R_f2": round(float(R[i2]), 4),
               "plateau_f1_98": [float(GRILLE[plat[0.98][0]]), float(GRILLE[plat[0.98][1]])],
               "plateau_f1_95": [float(GRILLE[lo95]), float(GRILLE[plat[0.95][1]])],
               "R_max": round(float(R[0]), 4), "n_images": n_img,
               "fp_par_image": {"f1max": round(float(FP[i1]) / n_img, 4), "f2max": round(float(FP[i2]) / n_img, 4),
                                "propose": round(float(FP[ip]) / n_img, 4)},
               "seuil_propose": sp, "P_propose": round(float(P[ip]), 4), "R_propose": round(float(R[ip]), 4),
               "precision_marginale": marg, "tableau": tableau, "bandes": bandes,
               "fiabilite_proposee": ce.fiabilite_par_classe(bandes, sp, ce.coupures_fiabilite(bandes, sp))}}
    if seuil is not None:
        tp, f, tr = _ge(tp_p, seuil), _ge(fp, seuil), _ge(tp_r, seuil)
        p = tp / (tp + f) if tp + f else 1.0
        r = tr / ngt if ngt else 0.0
        out["au_seuil"] = {"seuil": seuil, "P": round(p, 4), "R": round(r, 4),
                           "F1": round(2 * p * r / (p + r), 4) if p + r else 0.0,
                           "tp_p": int(tp), "fp": int(f), "tp_r": int(tr),
                           "fp_img": round(f / n_img, 4), "vrais_par_annotation": round(tp / tr, 2) if tr else None}
    return out


def fiabilite(conf_tp_p, conf_fp, seuil):
    """Catégories au seuil déployé sur les bandes fournies (fonctions de courbes_eval)."""
    b = _bandes(np.sort(conf_tp_p), np.sort(conf_fp))
    cats = ce.fiabilite_par_classe(b, seuil, ce.coupures_fiabilite(b, seuil))
    return b, cats


def part_vrais(conf_tp_p, conf_fp, lo, hi):
    tp = int(((conf_tp_p >= lo - 1e-9) & (conf_tp_p < hi - 1e-9)).sum())
    fp = int(((conf_fp >= lo - 1e-9) & (conf_fp < hi - 1e-9)).sum())
    return {"lo": lo, "hi": hi, "tp": tp, "fp": fp, "part": round(tp / (tp + fp), 3) if tp + fp else None}


# ------------------------------------------------------------------ données
def charger():
    chemin = sys.argv[1] if len(sys.argv) > 1 else f"{RACINE}/cache/records.pkl"
    with open(chemin, "rb") as f:
        R = pickle.load(f)
    return R


def main():
    R = charger()
    images, P, G, GR = R["images"], R["preds"], R["gts"], R["groupes"]
    CLASSES, K_M, T_M, X_COUV, T_GRP = R["CLASSES"], R["K_M"], R["T_M"], list(R["X_COUV"]), R["T_GRP"]
    SEUILS_RUN, REGLES = list(R["SEUILS_RUN"]), list(R["REGLES"])
    n_img = len(images)
    zone_img = np.array([i["zone"] for i in images])
    g_img = np.array([g["img"] for g in G]); g_cls = np.array([g["cls"] for g in G])
    g_len = np.array([g["len_axe"] for g in G], float)
    g_attain = np.stack([g["attain"] for g in G])            # (n, NK, NX)
    g_iou = np.stack([g["iou_conf"] for g in G])             # (n, NK)
    g_grp = np.stack([g["grp_attain"] for g in G])           # (n, NS, NR)
    g_axe50 = np.full((len(G), len(T_M)), np.nan, np.float32)
    for n, g in enumerate(G):
        for ti in range(len(T_M)):
            for conf, frac in g["bp"][ti]:
                if frac >= 0.5:
                    g_axe50[n, ti] = conf
                    break
    os.makedirs(f"{RACINE}/tables", exist_ok=True)
    os.makedirs(f"{RACINE}/figures", exist_ok=True)

    # ---- contrôle : evaluer == ce.bloc_metriques sur l'évaluation livrée (couverture)
    off = json.load(open(f"{MODELE}/entrainement/evaluation_couverture/appariements.json", encoding="utf-8"))
    enr = off["lineaires_seg_v3_1"]["enregs"]
    verif = {}
    for c in CLASSES:
        ref = ce.bloc_metriques(enr, PLANCHER, c)
        tp_p = np.array([t[0] for e in enr for t in e["tps_pred"] if t[2] == c])
        fp = np.array([f[0] for e in enr for f in e["fps"] if f[1] == c])
        tp_r = np.array([m[0] for e in enr for m in e["matches"] if m[2] == c])
        ngt = sum(1 for e in enr for x in e["gt_classes"] if x == c)
        mine = evaluer(tp_p, fp, tp_r, ngt, len(enr))
        cles = ["seuil_f1max", "F1", "P", "R"]
        ok = all(mine[k] == ref[k] for k in cles)
        et, er = mine["etude_seuil"], ref["etude_seuil"]
        ok &= all(et[k] == er[k] for k in ["seuil_f2max", "F2", "plateau_f1_95", "plateau_f1_98", "R_max",
                                           "seuil_propose", "P_propose", "R_propose", "precision_marginale"])
        ok &= et["bandes"] == er["bandes"] and et["tableau"] == er["tableau"]
        ok &= et["fiabilite_proposee"] == er["fiabilite_proposee"]
        verif[c] = {"identique": bool(ok), "seuil_f1max": mine["seuil_f1max"], "ref": ref["seuil_f1max"]}
    json.dump(verif, open(f"{RACINE}/tables/01_verif_vectorise.json", "w"), indent=1)
    print("vérif evaluer vs courbes_eval :", verif, flush=True)

    # ---- jeux de données par variante
    def jeu(vrai_pred, conf_pred, img_pred, cls_pred, conf_gt, c, zones=None):
        ic = CLASSES.index(c)
        mp = cls_pred == ic
        mg = g_cls == ic
        if zones is not None:
            ok_img = np.isin(zone_img, zones)
            mp &= ok_img[img_pred]
            mg &= ok_img[g_img]
        tp_p = conf_pred[mp & vrai_pred]
        fp = conf_pred[mp & ~vrai_pred]
        cg = conf_gt[mg]
        tp_r = cg[~np.isnan(cg)]
        return tp_p, fp, tp_r, int(mg.sum())

    variantes = {}
    for ki, k in enumerate(K_M):
        variantes[f"iou_{k:+d}m"] = (P["iou_ok"][:, ki], g_iou[:, ki], "iou")
        for xi, X in enumerate(X_COUV):
            if k != 0 and X != 0.5:
                continue
            variantes[f"couv_{k:+d}m_{int(X * 100)}"] = (P["cov"][:, ki] >= X, g_attain[:, ki, xi], "couv")
    for ti, t in enumerate(T_M):
        variantes[f"axe_{t}m"] = (P["frac_axe"][:, ti] >= 0.5, g_axe50[:, ti], "axe")
    jeux_pred = {nom: (P["conf"].astype(float), P["img"], P["cls"]) for nom in variantes}
    for si, s in enumerate(SEUILS_RUN):
        for ri, r in enumerate(REGLES):
            sel = GR["s_run"] == si
            variantes[f"fusion_{s}_{r}"] = (GR["cov0"][sel] >= 0.5, g_grp[:, si, ri], "fusion")
            jeux_pred[f"fusion_{s}_{r}"] = (GR["conf"][sel, ri].astype(float), GR["img"][sel], GR["cls"][sel])
            variantes[f"fusion_{s}_{r}_axe5"] = (GR["frac_axe"][sel, T_GRP.index(5)] >= 0.5, g_grp[:, si, ri], "fusion")
            jeux_pred[f"fusion_{s}_{r}_axe5"] = jeux_pred[f"fusion_{s}_{r}"]

    resultats = {c: {} for c in CLASSES}
    for nom, (vrai, conf_gt, fam) in variantes.items():
        conf_pred, img_pred, cls_pred = jeux_pred[nom]
        for c in CLASSES:
            s_c = SEUILS[c]
            tp_p, fp, tp_r, ngt = jeu(vrai, conf_pred, img_pred, cls_pred, conf_gt, c)
            bloc = evaluer(tp_p, fp, tp_r, ngt, n_img, seuil=s_c)
            tz, fz, _, _ = jeu(vrai, conf_pred, img_pred, cls_pred, conf_gt, c, ZONES_FIAB[c])
            bandes_z, cats = fiabilite(tz, fz, s_c)
            # courbes à pas 0,05 pour les figures
            res = {"famille": fam, "seuil_f1max": bloc["seuil_f1max"], "F1max": bloc["F1"],
                   "P_f1max": bloc["P"], "R_f1max": bloc["R"], "n_gt": ngt,
                   "seuil_propose": bloc["etude_seuil"]["seuil_propose"],
                   "plateau_f1_95": bloc["etude_seuil"]["plateau_f1_95"],
                   "seuil_f2max": bloc["etude_seuil"]["seuil_f2max"],
                   "R_max": bloc["etude_seuil"]["R_max"],
                   "fp_img_f1max": bloc["etude_seuil"]["fp_par_image"]["f1max"],
                   "precision_marginale": bloc["etude_seuil"]["precision_marginale"],
                   "au_seuil": bloc["au_seuil"], "tableau": bloc["etude_seuil"]["tableau"],
                   "fiabilite_zones": cats,
                   "fiabilite_proposee": bloc["etude_seuil"]["fiabilite_proposee"],
                   "bandes_zones_005": ce.agreger_bandes(bandes_z),
                   "parts_zones": [part_vrais(tz, fz, 0.10, 0.16), part_vrais(tz, fz, 0.16, s_c),
                                   part_vrais(tz, fz, s_c, 0.30), part_vrais(tz, fz, 0.30, 0.50),
                                   part_vrais(tz, fz, 0.50, 1.01)],
                   "n_pred_zones": int(len(tz) + len(fz))}
            resultats[c][nom] = res
        print("variante", nom, flush=True)
    json.dump(resultats, open(f"{RACINE}/tables/02_variantes.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)

    # ---- rappel / précision en longueur d'axe
    longueur = {}
    for c in CLASSES:
        ic = CLASSES.index(c)
        longueur[c] = {}
        mg = g_cls == ic
        tot_len = g_len[mg].sum()
        for ti, t in enumerate(T_M):
            lignes = []
            for s in PAS_TAB:
                couv = 0.0
                for n in np.nonzero(mg)[0]:
                    f = 0.0
                    for conf, frac in G[n]["bp"][ti]:
                        if conf >= s - 1e-9:
                            f = frac
                        else:
                            break
                    couv += f * g_len[n]
                mp = (P["cls"] == ic) & (P["conf"] >= s - 1e-9)
                nsp = P["n_sp"][mp].astype(float)
                plen = float((nsp * P["frac_axe"][mp, ti]).sum() / nsp.sum()) if nsp.sum() else None
                lignes.append({"seuil": round(float(s), 2), "R_len": round(couv / tot_len, 4) if tot_len else None,
                               "P_len": round(plen, 4) if plen is not None else None})
            longueur[c][f"{t}m"] = lignes
        longueur[c]["longueur_totale_axe_m"] = round(float(tot_len) * 0.5)
    json.dump(longueur, open(f"{RACINE}/tables/03_longueur.json", "w", encoding="utf-8"), indent=1)
    print("longueur ok", flush=True)

    # ---- effets observés le 2026-10-21 : (1) bandes ajoutées sous le seuil ; (2) groupes
    effets = {}
    for c in CLASSES:
        ic = CLASSES.index(c)
        s_c = SEUILS[c]
        ok_img = np.isin(zone_img, ZONES_FIAB[c])
        mp = (P["cls"] == ic) & ok_img[P["img"]]
        vrai = P["cov"][:, K_M.index(0)] >= 0.5
        conf = P["conf"].astype(float)
        e1 = {"fragments": {}, "groupes": {}}
        bornes = [(0.10, 0.16), (0.16, s_c), (s_c, 0.30), (0.30, 0.50), (0.50, 1.01)]
        for lo, hi in bornes:
            e1["fragments"][f"[{lo};{hi})"] = part_vrais(conf[mp & vrai], conf[mp & ~vrai], lo, hi)
        for si, s in enumerate(SEUILS_RUN):
            for ri, r in enumerate(REGLES):
                sel = (GR["s_run"] == si) & (GR["cls"] == ic) & ok_img[GR["img"]]
                cg = GR["conf"][sel, ri].astype(float)
                vg = GR["cov0"][sel] >= 0.5
                e1["groupes"][f"{s}_{r}"] = {f"[{lo};{hi})": part_vrais(cg[vg], cg[~vg], lo, hi) for lo, hi in bornes}
        # effet 2 : catégories des groupes (coupures du model_card) selon le seuil de run et la règle
        coup = COUPURES_CARD[c]
        noms = sorted(coup, key=lambda k: coup[k])
        e2 = {}
        for si, s in enumerate(SEUILS_RUN):
            sel = (GR["s_run"] == si) & (GR["cls"] == ic)
            e2[s] = {"n_groupes": int(sel.sum()), "n_membres_max": int(GR["n"][sel].max()) if sel.any() else 0,
                     "part_groupes_multi": round(float((GR["n"][sel] >= 2).mean()), 3) if sel.any() else None}
            for ri, r in enumerate(REGLES):
                cg = GR["conf"][sel, ri].astype(float)
                vg = GR["cov0"][sel] >= 0.5
                cats = {}
                for i, nm in enumerate(noms):
                    lo = coup[nm]
                    hi = coup[noms[i + 1]] if i + 1 < len(noms) else 1.01
                    m = (cg >= lo - 1e-9) & (cg < hi - 1e-9)
                    cats[nm] = {"n": int(m.sum()), "part_vrais": round(float(vg[m].mean()), 3) if m.any() else None}
                sous = cg < min(coup.values()) - 1e-9
                cats["sous_seuil_classe"] = {"n": int(sous.sum()),
                                             "part_vrais": round(float(vg[sous].mean()), 3) if sous.any() else None}
                e2[s][r] = cats
        # groupes à >= 2 membres au seuil 0,16 : chute de confiance max -> moyenne
        si = SEUILS_RUN.index("s016")
        sel = (GR["s_run"] == si) & (GR["cls"] == ic) & (GR["n"] >= 2)
        cmax, cmoy, cmed = (GR["conf"][sel, REGLES.index("max")], GR["conf"][sel, REGLES.index("moy_aire")],
                            GR["conf"][sel, REGLES.index("mediane")])
        e2["s016_multi"] = {"n": int(sel.sum()),
                            "chute_max_vers_moy_mediane": round(float(np.median(cmax - cmoy)), 3) if sel.any() else None,
                            "part_max_ge_030_moy_lt_030": round(float(((cmax >= 0.30) & (cmoy < 0.30)).sum() / max(1, (cmax >= 0.30).sum())), 3),
                            "part_vrais_si_max_ge_030": round(float((GR["cov0"][sel][cmax >= 0.30] >= 0.5).mean()), 3) if (cmax >= 0.30).any() else None,
                            "part_vrais_si_max_ge_030_et_moy_lt_030": round(float((GR["cov0"][sel][(cmax >= 0.30) & (cmoy < 0.30)] >= 0.5).mean()), 3) if ((cmax >= 0.30) & (cmoy < 0.30)).any() else None,
                            "part_vrais_si_max_lt_030": round(float((GR["cov0"][sel][cmax < 0.30] >= 0.5).mean()), 3) if (cmax < 0.30).any() else None}
        # groupes du run 0,16 : entièrement sous le seuil du modèle (max < s_c) ou non ; vérité par
        # couverture du masque fusionné ET par l'axe (>= 50 % du squelette du groupe à <= 5 m)
        i5 = T_GRP.index(5)
        sel16 = (GR["s_run"] == si) & (GR["cls"] == ic)
        cmax16 = GR["conf"][sel16, REGLES.index("max")]
        cmoy16 = GR["conf"][sel16, REGLES.index("moy_aire")]
        v16, a16 = GR["cov0"][sel16] >= 0.5, GR["frac_axe"][sel16, i5] >= 0.5

        def part(m, x):
            return round(float(x[m].mean()), 3) if m.any() else None
        sous = cmax16 < s_c
        e2["s016_sous_seuil_modele"] = {"n": int(sous.sum()), "part_vrais_couv": part(sous, v16),
                                        "part_vrais_axe5": part(sous, a16),
                                        "part_multi": part(sous, (GR["n"][sel16] >= 2).astype(float))}
        e2["s016_max_ge_seuil"] = {"n": int((~sous).sum()), "part_vrais_couv": part(~sous, v16),
                                   "part_vrais_axe5": part(~sous, a16),
                                   "part_moy_sous_seuil": part(~sous, (cmoy16 < s_c).astype(float))}
        demote = (cmax16 >= 0.30) & (cmoy16 < 0.30)
        e2["s016_multi"]["part_vrais_axe5_si_max_ge_030_et_moy_lt_030"] = part(demote, a16)
        e2["s016_multi"]["part_vrais_axe5_si_max_ge_030"] = part(cmax16 >= 0.30, a16)
        # run déployé : part de vrais par catégorie du model_card, vérité par l'axe à 5 m
        seld = (GR["s_run"] == SEUILS_RUN.index("deploye")) & (GR["cls"] == ic)
        cg = GR["conf"][seld, REGLES.index("moy_aire")].astype(float)
        ag = GR["frac_axe"][seld, i5] >= 0.5
        cats = {}
        for i, nm in enumerate(noms):
            lo = coup[nm]
            hi = coup[noms[i + 1]] if i + 1 < len(noms) else 1.01
            m = (cg >= lo - 1e-9) & (cg < hi - 1e-9)
            cats[nm] = {"n": int(m.sum()), "part_vrais_axe5": part(m, ag)}
        e2["deploye_axe5_moy_aire"] = cats
        effets[c] = {"effet1": e1, "effet2": e2}
    json.dump(effets, open(f"{RACINE}/tables/04_effets.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("effets ok", flush=True)

    # ---- distribution des distances à l'axe des prédictions « fausses » au critère couverture
    dist = {}
    for c in CLASSES:
        ic = CLASSES.index(c)
        s_c = SEUILS[c]
        mp = (P["cls"] == ic) & (P["conf"] >= s_c)
        vrai = P["cov"][mp, K_M.index(0)] >= 0.5
        med = P["med_axe_m"][mp]
        fa = P["frac_axe"][mp]
        larg = (P["aire"][mp] / np.maximum(1, P["n_sp"][mp])) * 0.5   # largeur moyenne prédite (m)
        dist[c] = {"n": int(mp.sum()), "n_fausses_couv": int((~vrai).sum()),
                   "largeur_pred_m": {"mediane": round(float(np.median(larg)), 2), "p10": round(float(np.percentile(larg, 10)), 2),
                                      "p90": round(float(np.percentile(larg, 90)), 2),
                                      "mediane_vraies": round(float(np.median(larg[vrai])), 2) if vrai.any() else None,
                                      "mediane_fausses": round(float(np.median(larg[~vrai])), 2) if (~vrai).any() else None},
                   "longueur_pred_m": {"mediane": round(float(np.median(P["n_sp"][mp]) * 0.5), 1)},
                   "fausses_couv_mais_axe_5m": int(((~vrai) & (fa[:, T_M.index(5)] >= 0.5)).sum()),
                   "fausses_couv_mais_axe_10m": int(((~vrai) & (fa[:, T_M.index(10)] >= 0.5)).sum()),
                   "vraies_couv_mais_axe_5m_non": int((vrai & (fa[:, T_M.index(5)] < 0.5)).sum()),
                   "hist_med_axe_fausses_m": np.histogram(np.clip(med[~vrai], 0, 60), bins=[0, 2, 3.5, 5, 7, 10, 15, 20, 30, 60.01])[0].tolist(),
                   "hist_med_axe_vraies_m": np.histogram(np.clip(med[vrai], 0, 60), bins=[0, 2, 3.5, 5, 7, 10, 15, 20, 30, 60.01])[0].tolist(),
                   "bornes_hist": [0, 2, 3.5, 5, 7, 10, 15, 20, 30, 60]}
    json.dump(dist, open(f"{RACINE}/tables/05_distances.json", "w", encoding="utf-8"), indent=1)
    figures(resultats, longueur, effets, CLASSES, K_M, T_M, SEUILS_RUN, REGLES, GR, P)


# ------------------------------------------------------------------ figures
def figures(resultats, longueur, effets, CLASSES, K_M, T_M, SEUILS_RUN, REGLES, GR, P):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.grid": True, "grid.color": "#e6e5e1", "grid.linewidth": 0.6,
                         "axes.edgecolor": "#b8b7b1", "figure.dpi": 130})
    LAB = {"parcellaire": "parcellaire", "talus_fosse": "talus / fossé", "chemin_creux": "chemin creux"}

    # F1 : P et R selon le seuil, par critère
    series = [("iou_+0m", "IoU 1-1 ≥ 0,5", PAL["iou"], "-"), ("couv_+0m_50", "couverture ≥ 50 %", PAL["couv"], "-"),
              ("axe_3.5m", "axe à ≤ 3,5 m", PAL["axe"], "-"), ("axe_10m", "axe à ≤ 10 m", PAL["axe"], "--"),
              ("fusion_deploye_moy_aire", "groupes fusionnés (moy. aire)", PAL["fusion"], "-")]
    fig, axes = plt.subplots(3, 2, figsize=(9, 9.5), sharex=True)
    for row, c in enumerate(CLASSES):
        for col, mes in enumerate(("P", "R")):
            ax = axes[row, col]
            for nom, lab, coul, ls in series:
                t = resultats[c][nom]["tableau"]
                xs = [l["seuil"] for l in t if l["seuil"] <= 0.65]
                ys = [l[mes] for l in t if l["seuil"] <= 0.65]
                if nom.startswith("fusion"):
                    xs, ys = [x for x in xs if x >= SEUILS[c]], [y for x, y in zip(xs, ys) if x >= SEUILS[c]]
                ax.plot(xs, ys, ls, color=coul, lw=1.8, label=lab if row == 0 and col == 0 else None)
            ax.axvline(SEUILS[c], color="#eda100", lw=1.2, ls=":")
            ax.set_ylim(0, 1); ax.set_xlim(0.05, 0.65)
            ax.set_title(f"{LAB[c]} — {'précision' if mes == 'P' else 'rappel (annotations retrouvées)'}", loc="left", fontsize=9)
            if row == 2:
                ax.set_xlabel("seuil de confiance")
    axes[0, 0].legend(frameon=False, fontsize=8, loc="upper left")
    fig.text(0.5, 0.005, "pointillé orange : seuil déployé de la classe — script 04_analyser.py, tables/02_variantes.json", ha="center", fontsize=7.5, color="#52514e")
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    fig.savefig(f"{RACINE}/figures/fig_pr_criteres.png"); plt.close(fig)

    # F2 : sensibilité à la dilatation / érosion de la vérité, au seuil déployé
    fig, axes = plt.subplots(2, 3, figsize=(10, 5.6), sharex=True)
    for col, c in enumerate(CLASSES):
        for row, fam in enumerate(("iou", "couv")):
            ax = axes[row, col]
            for mes, coul, ls in (("P", PAL[fam], "-"), ("R", PAL[fam], "--")):
                ys = [resultats[c][f"{fam}_{k:+d}m" + ("_50" if fam == "couv" else "")]["au_seuil"][mes] for k in K_M]
                ax.plot(K_M, ys, ls, marker="o", ms=4, color=coul, lw=1.6,
                        label=("précision" if mes == "P" else "rappel"))
                for k, y in zip(K_M, ys):
                    ax.annotate(f"{y:.2f}".replace(".", ","), (k, y), textcoords="offset points", xytext=(0, 6 if mes == "P" else -12),
                                ha="center", fontsize=6.2, color="#52514e")
            ax.set_ylim(0, 1); ax.set_xticks(K_M)
            ax.set_title(f"{LAB[c]}\n{'IoU 1-1 ≥ 0,5' if fam == 'iou' else 'couverture ≥ 50 %'}, au seuil {str(SEUILS[c]).replace('.', ',')}", loc="left", fontsize=8.5)
            if row == 1:
                ax.set_xlabel("vérité érodée (−) / dilatée (+), en m")
            if col == 0:
                ax.legend(frameon=False, fontsize=8, loc="upper left")
    fig.text(0.5, 0.005, "largeur annotée : 7 m (tampon fixe) ; −3 m laisse ~1 m — script 04_analyser.py", ha="center", fontsize=7.5, color="#52514e")
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    fig.savefig(f"{RACINE}/figures/fig_sensibilite_k.png"); plt.close(fig)

    # F3 : part de vrais par bande de 0,05 (zones déclarées) : fragments vs groupes, règles
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.8))
    for col, c in enumerate(CLASSES):
        ax = axes[col]
        b = resultats[c]["couv_+0m_50"]["bandes_zones_005"]
        xs = [bb["lo"] + 0.025 for bb in b if bb["tp"] + bb["fp"] >= 30 and bb["lo"] < 0.8]
        ys = [bb["tp"] / (bb["tp"] + bb["fp"]) for bb in b if bb["tp"] + bb["fp"] >= 30 and bb["lo"] < 0.8]
        ax.plot(xs, ys, "-", color=PAL["couv"], lw=2, label="fragments (évaluation livrée)")
        for r, coul, ls in (("moy_aire", PAL["fusion"], "-"), ("max", PAL["axe"], "-"), ("mediane", PAL["iou"], "--")):
            b = resultats[c][f"fusion_s010_{r}"]["bandes_zones_005"]
            xs = [bb["lo"] + 0.025 for bb in b if bb["tp"] + bb["fp"] >= 30 and bb["lo"] < 0.8]
            ys = [bb["tp"] / (bb["tp"] + bb["fp"]) for bb in b if bb["tp"] + bb["fp"] >= 30 and bb["lo"] < 0.8]
            ax.plot(xs, ys, ls, color=coul, lw=1.6, label={"moy_aire": "groupes, moy. pondérée aire", "max": "groupes, max", "mediane": "groupes, médiane"}[r])
        for niv, lab in ((0.35, "35 %"), (0.60, "60 %"), (0.85, "85 %")):
            ax.axhline(niv, color="#b8b7b1", lw=0.8, ls=":")
            ax.text(0.81, niv + 0.01, lab, fontsize=7, color="#52514e")
        ax.axvline(SEUILS[c], color="#eda100", lw=1.2, ls=":")
        ax.set_ylim(0, 1); ax.set_xlim(0.1, 0.85)
        ax.set_title(f"{LAB[c]}\npart de vrais par bande de score", loc="left", fontsize=9)
        ax.set_xlabel("score (bandes de 0,05, ≥ 30 unités)")
        if col == 0:
            ax.legend(frameon=False, fontsize=7.5, loc="upper left")
    fig.text(0.5, 0.005, "groupes = fusion à ≤ 0,5 m des prédictions ≥ 0,10, zones déclarées du model_card — script 04_analyser.py", ha="center", fontsize=7.5, color="#52514e")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(f"{RACINE}/figures/fig_bandes_groupes.png"); plt.close(fig)

    # F4 : rappel et précision en longueur d'axe
    fig, axes = plt.subplots(2, 3, figsize=(10, 5.8), sharex=True)
    tols = [("2m", "#1baf7a", ":"), ("3.5m", "#1baf7a", "-"), ("5m", "#2a78d6", "-"), ("10m", "#6250d6", "-")]
    for col, c in enumerate(CLASSES):
        for row, mes in enumerate(("R_len", "P_len")):
            ax = axes[row, col]
            for t, coul, ls in tols:
                l = longueur[c][t]
                ax.plot([x["seuil"] for x in l], [x[mes] for x in l], ls, color=coul, lw=1.7, label=f"tolérance {t.replace('m', ' m').replace('.', ',')}")
            ref = resultats[c]["couv_+0m_50"]["tableau"]
            ax.plot([x["seuil"] for x in ref if x["seuil"] <= 0.65], [x["R" if mes == "R_len" else "P"] for x in ref if x["seuil"] <= 0.65],
                    "-", color=PAL["couv"], lw=1.2, alpha=0.8, label="critère couverture (annotations / fragments)")
            ax.axvline(SEUILS[c], color="#eda100", lw=1.2, ls=":")
            ax.set_ylim(0, 1); ax.set_xlim(0.05, 0.65)
            ax.set_title(f"{LAB[c]}\n{'part de la longueur annotée retrouvée' if mes == 'R_len' else 'part de la longueur prédite sur un axe annoté'}", loc="left", fontsize=8.5)
            if row == 1:
                ax.set_xlabel("seuil de confiance")
    poignees, libelles = axes[0, 0].get_legend_handles_labels()
    fig.legend(poignees, libelles, loc="lower center", ncol=5, frameon=False, fontsize=7.5, bbox_to_anchor=(0.5, 0.03))
    fig.text(0.5, 0.005, "longueurs = squelettes des masques (0,5 m/px), toutes zones — script 04_analyser.py, tables/03_longueur.json", ha="center", fontsize=7.5, color="#52514e")
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(f"{RACINE}/figures/fig_longueur.png"); plt.close(fig)

    # F5 : groupes à ≥ 2 membres au seuil 0,16 (parcellaire) : max vs moyenne pondérée
    ic = CLASSES.index("parcellaire")
    si = SEUILS_RUN.index("s016")
    sel = (GR["s_run"] == si) & (GR["cls"] == ic) & (GR["n"] >= 2)
    cmax, cmoy = GR["conf"][sel, REGLES.index("max")], GR["conf"][sel, REGLES.index("moy_aire")]
    vrai = GR["cov0"][sel] >= 0.5
    fig, ax = plt.subplots(figsize=(5.2, 4.6))
    ax.scatter(cmax[~vrai], cmoy[~vrai], s=5, color=PAL["gris"], alpha=0.35, label="groupe faux (couverture < 50 %)")
    ax.scatter(cmax[vrai], cmoy[vrai], s=5, color=PAL["fusion"], alpha=0.45, label="groupe vrai (couverture ≥ 50 %)")
    ax.plot([0.16, 1], [0.16, 1], color="#b8b7b1", lw=0.8)
    for v in (0.26, 0.30, 0.50):
        ax.axhline(v, color="#eda100", lw=0.9, ls=":"); ax.axvline(v, color="#eda100", lw=0.9, ls=":")
    ax.set_xlabel("confiance max du groupe"); ax.set_ylabel("confiance moyenne pondérée par l'aire (règle du plugin)")
    ax.set_xlim(0.16, 1); ax.set_ylim(0.16, 1)
    ax.set_title("parcellaire — groupes fusionnés à ≥ 2 membres, run à 0,16", loc="left", fontsize=9)
    ax.legend(frameon=False, fontsize=7.5, loc="upper left")
    fig.text(0.5, 0.005, "pointillés : coupures du model_card (0,26 / 0,30 / 0,50) — script 04_analyser.py", ha="center", fontsize=7.5, color="#52514e")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(f"{RACINE}/figures/fig_groupes_max_moy.png"); plt.close(fig)
    print("figures ok", flush=True)


if __name__ == "__main__":
    main()
