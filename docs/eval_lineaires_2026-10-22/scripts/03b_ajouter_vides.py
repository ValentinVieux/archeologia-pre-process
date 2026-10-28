"""Complète records.pkl avec les prédictions à MASQUE VIDE (aucun pixel), que 03 a laissées de
côté faute de boîte englobante. Dans courbes_eval elles existent et comptent comme FAUSSES
(aire 0 -> couverture 0 ; IoU 0) : il faut les garder pour reproduire les comptes livrés.
Entrées : cache/preds_*.json, cache/records.pkl. Sortie : records.pkl complété (preds_vides ajoutés
à `preds` avec aire 0, couverture 0, squelette vide, non appariées) + `n_vides`."""
import json
import pickle

import numpy as np
from pycocotools import mask as cocomask

RACINE = "D:/brouillons/eval_lineaires_2026-10-22"
VIDE = cocomask.encode(np.asfortranarray(np.zeros((648, 648), np.uint8)))["counts"].decode("ascii")


def main():
    R = pickle.load(open(f"{RACINE}/cache/records.pkl", "rb"))
    P = R["preds"]
    CLASSES = R["CLASSES"]
    cache = []
    for split in ("valid", "test"):
        cache += json.load(open(f"{RACINE}/cache/preds_{split}.json", encoding="utf-8"))
    vides = []
    for k, e in enumerate(cache):
        for p in e["preds"]:
            if p["rle"]["counts"] == VIDE:
                vides.append((k, CLASSES.index(p["cls"]), p["conf"]))
    n_tot = sum(len(e["preds"]) for e in cache)
    assert len(P) + len(vides) == n_tot, (len(P), len(vides), n_tot)
    V = np.zeros(len(vides), P.dtype)
    for n, (k, ic, conf) in enumerate(vides):
        V[n]["img"], V[n]["cls"], V[n]["conf"] = k, ic, conf
        V[n]["med_axe_m"] = np.inf
    R["preds"] = np.concatenate([P, V])
    R["n_vides"] = len(vides)
    R["conf_vides"] = {"mediane": float(np.median(V["conf"])) if len(V) else None,
                       "part_ge_0_26": float((V["conf"] >= 0.26).mean()) if len(V) else None}
    pickle.dump(R, open(f"{RACINE}/cache/records.pkl", "wb"))
    print(f"{len(vides)} prédictions vides ajoutées (total {len(R['preds'])} = {n_tot}) ; conf médiane des vides "
          f"{R['conf_vides']['mediane']:.3f}, part ≥ 0,26 : {R['conf_vides']['part_ge_0_26']:.3f}")


if __name__ == "__main__":
    main()
