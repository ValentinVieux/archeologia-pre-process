# -*- coding: utf-8 -*-
"""Sections du rapport qui lisent les tables de simulation (04/05). Importé par 06_rapport.py."""
import importlib.util
import os

_spec = importlib.util.spec_from_file_location("r6", os.path.join(os.path.dirname(__file__), "06_rapport.py"))
r6 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(r6)
f, pc, table, cats_txt, CLASSES, LAB, SEUILS, VARIANTES_LAB, CAT = (
    r6.f, r6.pc, r6.table, r6.cats_txt, r6.CLASSES, r6.LAB, r6.SEUILS, r6.VARIANTES_LAB, r6.CAT)


def s_txt(c):
    return f(SEUILS[c], 3).rstrip("0").rstrip(",")


def plateau(v):
    return f"[{f(v[0], 3).rstrip('0').rstrip(',')} ; {f(v[1], 3).rstrip('0').rstrip(',')}]"


def ligne_variante(c, nom, v):
    a = v["au_seuil"]
    if nom.startswith("fusion"):  # les groupes n'existent qu'à partir du seuil de run : pas de balayage sous ce seuil
        return [VARIANTES_LAB.get(nom, nom), f(a["P"]), f(a["R"]), f(a["F1"]), f(a["fp_img"], 1), "—", "—", "—", "—",
                cats_txt(v["fiabilite_zones"])]
    return [VARIANTES_LAB.get(nom, nom), f(a["P"]), f(a["R"]), f(a["F1"]), f(a["fp_img"], 1),
            f(v["seuil_f1max"], 3).rstrip("0").rstrip(","), f(v["F1max"]), plateau(v["plateau_f1_95"]),
            f(v["seuil_propose"], 3).rstrip("0").rstrip(","), cats_txt(v["fiabilite_zones"])]


ENTETES = ["variante", "P au seuil", "R au seuil", "F1 au seuil", "fausses / image", "seuil F1-max", "F1-max",
           "plateau 95 %", "seuil proposé", "niveaux de fiabilité au seuil déployé (zones déclarées)"]


def bloc_classe(c, var, noms, note):
    lignes = [ligne_variante(c, n, var[c][n]) for n in noms if n in var[c]]
    return f"<h4>{LAB[c]} — seuil déployé {s_txt(c)}, {f(var[c]['couv_+0m_50']['n_gt'])} annotations</h4>" + table(ENTETES, lignes, note)


def section_vignettes(vig):
    cas = {"bonne": "bonne", "fragmentee": "fragmentée", "decalee": "décalée", "fausse": "fausse",
           "fine_dans_masque": "fine dans le masque", "large_sur_axe": "large, centrée sur l'axe"}
    lignes = [[cas.get(v["cas"], v["cas"]), LAB[v["classe"]], v["image"], v["zone"].split("/")[-1], v["split"],
               f(v["conf"]) if v["conf"] is not None else "—", f(v["n_preds_affichees"])] for v in vig]
    return f"""
<h2 id="vignettes">3. Vignettes réelles : ce que les critères voient</h2>
<p>Tuiles du corpus d'évaluation (zones déclarées du <code>model_card</code>), prédictions à confiance ≥ seuil déployé. Masque annoté en
jaune (tampon de 7 m), prédiction en bleu si elle est vraie au critère de couverture, rouge sinon. Sélection automatique par les mesures
du script 03 (règles dans l'en-tête de <code>05_vignettes.py</code>), tirage aléatoire à graine fixe parmi les candidates.</p>
<figure><img src="figures/fig_vignettes.png" alt="Vignettes de prédictions contre vérité terrain">
<figcaption>Fenêtres de 110 m. Script <code>05_vignettes.py</code> ; entrées <code>cache/preds_*.json</code>, <code>cache/records.pkl</code>, corpus COCO.</figcaption></figure>
{table(["cas", "classe", "tuile", "zone", "lot", "confiance", "prédictions affichées"], lignes, "tables/06_vignettes.json")}
"""


def section_simulations(var, lon, eff, dist):
    out = ['<h2 id="simulations">4. Simulations</h2>',
           """<p>Toutes les variantes sont rejouées sur les <b>mêmes</b> 424 111 prédictions (plancher 0,05) et les mêmes 18 479 annotations,
avec les fonctions de seuil et de fiabilité de <code>courbes_eval.py</code> (la réimplémentation vectorisée de <code>bloc_metriques</code> est
contrôlée identique à l'original sur l'évaluation livrée, <code>tables/01_verif_vectorise.json</code>). « Au seuil » = au seuil déployé de la
classe ; « seuil F1-max », « plateau 95 % » et « seuil proposé » sont ceux que <code>etude_seuil</code> publierait pour la variante ;
les niveaux de fiabilité sont recalculés au seuil déployé sur les zones déclarées, comme le <code>model_card</code>.
Script <code>04_analyser.py</code>, table <code>tables/02_variantes.json</code>.</p>"""]
    # 4.1 référence : IoU vs couverture vs couverture 30/70
    out.append("<h3>4.1 Les deux évaluations livrées, et la barre de couverture à 30 / 50 / 70 %</h3>")
    noms = ["iou_+0m", "couv_+0m_50", "couv_+0m_30", "couv_+0m_70"]
    for c in CLASSES:
        out.append(bloc_classe(c, var, noms, "Les deux premières lignes reproduisent les évaluations livrées (IoU : seuil F1-max et P/R ; couverture : seuil F1-max et niveaux du model_card)."))
    # 4.2 dilatation / érosion
    out.append("<h3>4.2 Sensibilité à la largeur de la vérité terrain (érosion / dilatation du masque)</h3>")
    out.append("""<p>Le masque de 7 m est remplacé par le même axe tamponné à 1 m (−3), 3 m (−2), 5 m (−1), 9 m (+1), 11 m (+2), 17 m (+5) de large,
puis les deux critères sont rejoués tels quels (les deux côtés : vérité de la prédiction et annotation retrouvée). Une évaluation
robuste à l'imprécision des bords devrait bouger peu entre −1 et +2 m.</p>
<figure><img src="figures/fig_sensibilite_k.png" alt="Sensibilité à la dilatation/érosion"><figcaption>Précision (trait plein) et rappel (tirets) au seuil déployé selon la largeur de la vérité. Script 04, table 02.</figcaption></figure>""")
    ent = ["vérité", "critère", "P au seuil", "R au seuil", "F1 au seuil", "seuil F1-max", "seuil proposé", "niveaux (zones déclarées)"]
    for c in CLASSES:
        lignes = []
        for k in (-3, -2, -1, 0, 1, 2, 5):
            for fam, lab in (("iou", "IoU"), ("couv", "couverture")):
                n = f"{fam}_{k:+d}m" + ("_50" if fam == "couv" else "")
                v = var[c][n]
                largeur = {-3: "1 m", -2: "3 m", -1: "5 m", 0: "7 m (annoté)", 1: "9 m", 2: "11 m", 5: "17 m"}[k]
                lignes.append([f"{k:+d} m → {largeur}", lab, f(v["au_seuil"]["P"]), f(v["au_seuil"]["R"]), f(v["au_seuil"]["F1"]),
                               f(v["seuil_f1max"], 3).rstrip("0").rstrip(","), f(v["seuil_propose"], 3).rstrip("0").rstrip(","),
                               cats_txt(v["fiabilite_zones"])])
        out.append(f"<h4>{LAB[c]}</h4>" + table(ent, lignes, "Script 04_analyser.py, tables/02_variantes.json (variantes iou_k / couv_k_50)."))
    # 4.3 distance à l'axe
    out.append("<h3>4.3 Appariement par distance à l'axe</h3>")
    out.append("""<p>Axe annoté = squelette du masque (il retrouve la polyligne tamponnée) ; squelette de chaque prédiction. Une prédiction est vraie
si ≥ 50 % de la longueur de son squelette est à ≤ <i>t</i> m de l'axe annoté de sa classe ; une annotation est retrouvée dès que ≥ 50 % de
son axe est à ≤ <i>t</i> m d'un squelette prédit (accumulation par confiance décroissante, même logique que la couverture). Aucune
largeur n'intervient.</p>
<figure><img src="figures/fig_pr_criteres.png" alt="P et R selon le seuil, par critère"><figcaption>Précision et rappel selon le seuil de confiance, pour l'IoU, la couverture, l'axe à 3,5 et 10 m, et les groupes fusionnés (à partir du seuil déployé). Chemin creux : au-delà de 0,35 il reste moins de 30 unités, la précision y est du bruit. Script 04, table 02.</figcaption></figure>""")
    noms = ["couv_+0m_50", "axe_1m", "axe_2m", "axe_3.5m", "axe_5m", "axe_7m", "axe_10m"]
    for c in CLASSES:
        out.append(bloc_classe(c, var, noms, "Script 04_analyser.py, tables/02_variantes.json (variantes axe_t)."))
    # distances des fausses
    out.append("<h4>Où sont les prédictions « fausses » au critère de couverture ?</h4>")
    lignes = []
    for c in CLASSES:
        d = dist[c]
        lignes.append([LAB[c], f(d["n"]), f(d["n_fausses_couv"]), f(d["fausses_couv_mais_axe_5m"]),
                       pc(d["fausses_couv_mais_axe_5m"] / d["n_fausses_couv"]) if d["n_fausses_couv"] else "—",
                       f(d["fausses_couv_mais_axe_10m"]), f(d["vraies_couv_mais_axe_5m_non"])])
    out.append(table(["classe", "prédictions ≥ seuil", "fausses (couverture)", "dont axe à ≤ 5 m", "part", "dont axe à ≤ 10 m", "vraies (couverture) mais axe > 5 m"],
                     lignes, "Toutes zones, au seuil déployé. « axe à ≤ t m » = ≥ 50 % du squelette prédit à ≤ t m d'un axe annoté. Script 04, tables/05_distances.json."))
    lignes = []
    b = dist["parcellaire"]["bornes_hist"]
    for c in CLASSES:
        d = dist[c]
        tot_f, tot_v = sum(d["hist_med_axe_fausses_m"]), sum(d["hist_med_axe_vraies_m"])
        lignes.append([LAB[c] + " — fausses"] + [pc(x / tot_f) if tot_f else "—" for x in d["hist_med_axe_fausses_m"]])
        lignes.append([LAB[c] + " — vraies"] + [pc(x / tot_v) if tot_v else "—" for x in d["hist_med_axe_vraies_m"]])
    out.append(table(["distance médiane du squelette prédit à l'axe annoté"] + [f"{f(b[i], 1).rstrip('0').rstrip(',')}–{f(b[i + 1], 1).rstrip('0').rstrip(',')} m" for i in range(len(b) - 1)],
                     lignes, "Répartition des prédictions ≥ seuil déployé selon leur distance médiane à l'axe annoté le plus proche (60 m = au-delà). Script 04, tables/05_distances.json."))
    # 4.4 longueur
    out.append("<h3>4.4 Rappel et précision en longueur d'axe</h3>")
    out.append("""<p>Plutôt que compter des objets ou des fragments : quelle part de la <b>longueur</b> annotée est longée par une prédiction
(à ≤ <i>t</i> m), et quelle part de la longueur prédite longe une annotation. Les fragments ne pèsent que leur longueur, les doublons ne
comptent qu'une fois côté rappel.</p>
<figure><img src="figures/fig_longueur.png" alt="Rappel et précision en longueur"><figcaption>Part de la longueur annotée retrouvée et part de la longueur prédite sur un axe, selon le seuil, pour quatre tolérances ; en orange le critère de couverture livré. Script 04, tables/03_longueur.json.</figcaption></figure>""")
    for c in CLASSES:
        lignes = []
        for t in ("2m", "3.5m", "5m", "10m"):
            l = {x["seuil"]: x for x in lon[c][t]}
            for mes, lab in (("R_len", "rappel en longueur"), ("P_len", "précision en longueur")):
                lignes.append([f"tolérance {t.replace('m', ' m').replace('.', ',')} — {lab}"] + [f(l[s][mes]) for s in (0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.5)])
        ref = {x["seuil"]: x for x in var[c]["couv_+0m_50"]["tableau"]}
        lignes.append(["couverture livrée — rappel (annotations)"] + [f(ref[s]["R"]) for s in (0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.5)])
        lignes.append(["couverture livrée — précision (fragments)"] + [f(ref[s]["P"]) for s in (0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.5)])
        out.append(f"<h4>{LAB[c]} — {f(lon[c]['longueur_totale_axe_m'])} m d'axe annoté</h4>"
                   + table(["mesure \\ seuil", "0,10", "0,15", "0,20", "0,25", "0,30", "0,35", "0,40", "0,50"], lignes, "Script 04_analyser.py, tables/03_longueur.json."))
    # 4.5 fragments vs groupes
    out.append("<h3>4.5 Par fragment, par objet, par groupe fusionné</h3>")
    out.append("""<p>Le plugin ne montre pas les fragments du banc mais des polygones fusionnés (même classe, ≤ 0,5 m). On rejoue la fusion sur
chaque tuile à partir des prédictions ≥ seuil de run, puis on juge chaque <b>groupe</b> (couverture ≥ 50 % de son masque fusionné, ou axe
à ≤ 5 m) avec, pour confiance, la règle du plugin (moyenne pondérée par l'aire), le max ou la médiane des membres. Les annotations sont
retrouvées par l'union des groupes, dans l'ordre de la règle. Limite : la fusion est rejouée par tuile de 324 m, sans halo ni règle du
centroïde entre dalles.</p>""")
    noms = ["couv_+0m_50", "fusion_deploye_moy_aire", "fusion_deploye_max", "fusion_deploye_mediane",
            "fusion_deploye_moy_aire_axe5", "fusion_deploye_max_axe5"]
    for c in CLASSES:
        lignes = [ligne_variante(c, n, var[c][n]) for n in noms]
        a = var[c]["couv_+0m_50"]["au_seuil"]
        g = var[c]["fusion_deploye_moy_aire"]["au_seuil"]
        out.append(f"<h4>{LAB[c]} — {f(a['tp_p'])} fragments vrais pour {f(a['tp_r'])} annotations retrouvées au seuil ({f(a['vrais_par_annotation'])} par annotation) ; "
                   f"{f(g['tp_p'] + g['fp'])} groupes après fusion</h4>" + table(ENTETES, lignes, "Script 04_analyser.py, tables/02_variantes.json (variantes fusion_deploye_*)."))
    out.append("""<figure><img src="figures/fig_bandes_groupes.png" alt="Part de vrais par bande, fragments et groupes"><figcaption>Part de vrais par bande de score de 0,05 (zones déclarées, bandes d'au moins 30 unités) : fragments du banc, et groupes fusionnés au seuil de run 0,10 selon la règle de confiance. Niveaux 35 / 60 / 85 % en pointillé. Script 04, table 02.</figcaption></figure>""")
    # 4.6 effets observés
    out.append("<h3>4.6 Les deux effets du 2026-10-21, rejoués sur le banc</h3>")
    out.append("<h4>Effet 1 — part de vrais dans les bandes que le seuil abaissé ajoute (zones déclarées)</h4>")
    for c in CLASSES:
        e1 = eff[c]["effet1"]
        cles = list(e1["fragments"].keys())
        lignes = [["fragments (banc livré)"] + [f"{pc(e1['fragments'][k]['part'])} ({f(e1['fragments'][k]['tp'] + e1['fragments'][k]['fp'])})" for k in cles]]
        for s, lab in (("s010", "0,10"), ("s016", "0,16"), ("deploye", s_txt(c))):
            for r, rl in (("moy_aire", "moyenne pondérée"), ("max", "max")):
                g = e1["groupes"][f"{s}_{r}"]
                lignes.append([f"groupes, run à {lab}, {rl}"] + [f"{pc(g[k]['part'])} ({f(g[k]['tp'] + g[k]['fp'])})" for k in cles])
        out.append(f"<h4>{LAB[c]}</h4>" + table(["unités \\ bande de score"] + [k.replace(";", " ; ").replace("1.01", "1").replace(".", ",") for k in cles], lignes,
                                                 "Part de vrais (effectif) par bande ; les groupes n'existent qu'à partir de leur seuil de run. Script 04, tables/04_effets.json."))
    out.append("<h4>Effet 2 — ce que devient l'étiquette des groupes quand le seuil de run descend (coupures du model_card, toutes zones)</h4>")
    for c in CLASSES:
        e2 = eff[c]["effet2"]
        cats = [k for k in e2["deploye"]["moy_aire"].keys()]
        lignes = []
        for s, lab in (("deploye", s_txt(c)), ("s016", "0,16"), ("s010", "0,10")):
            for r, rl in (("moy_aire", "moyenne pondérée (plugin)"), ("max", "max"), ("mediane", "médiane")):
                x = e2[s][r]
                lignes.append([f"run à {lab}, {rl}", f(e2[s]["n_groupes"]), f(e2[s]["n_membres_max"]), pc(e2[s]["part_groupes_multi"])]
                              + [f"{f(x[k]['n'])} ({pc(x[k]['part_vrais'])})" for k in cats])
        m = e2["s016_multi"]
        out.append(f"<h4>{LAB[c]}</h4>" + table(["run, règle", "groupes", "membres max", "groupes à ≥ 2 membres"] + [CAT.get(k, "sous le seuil de la classe") for k in cats], lignes,
                                                 f"Effectif (part de vrais à la couverture) par catégorie. Groupes à ≥ 2 membres au run 0,16 : {f(m['n'])} ; chute médiane max → moyenne pondérée {f(m['chute_max_vers_moy_mediane'], 3)} ; "
                                                 f"parmi ceux dont le max atteint 0,30, {pc(m['part_max_ge_030_moy_lt_030'])} passent sous 0,30 en moyenne pondérée ; part de vrais si max ≥ 0,30 : {pc(m['part_vrais_si_max_ge_030'])} "
                                                 f"(dont ceux rétrogradés : {pc(m['part_vrais_si_max_ge_030_et_moy_lt_030'])}) ; si max &lt; 0,30 : {pc(m['part_vrais_si_max_lt_030'])}. Script 04, tables/04_effets.json."))
    out.append("""<figure><img src="figures/fig_groupes_max_moy.png" alt="Groupes : max contre moyenne pondérée"><figcaption>Parcellaire, groupes fusionnés à ≥ 2 membres au run 0,16 : confiance max du groupe contre confiance moyenne pondérée par l'aire ; pointillés aux coupures du model_card. Script 04.</figcaption></figure>""")
    return "\n".join(out)


def section_annexe(rep):
    return f"""
<h2 id="annexe">Annexe — scripts, entrées, limites</h2>
<table class="t"><thead><tr><th>script</th><th>entrées</th><th>sorties</th></tr></thead><tbody>
<tr><td><code>scripts/01_inferer_cache.py</code> (venv_adaf, GPU)</td><td>poids du plugin <code>weights/best.pth</code> @648, corpus COCO <code>lineaires_648_v3/valid,test</code></td><td><code>cache/preds_valid.json</code>, <code>cache/preds_test.json</code> (masques RLE, 424 111 prédictions)</td></tr>
<tr><td><code>scripts/02_reproduire_eval.py</code></td><td>cache, corpus, <code>appariements.json</code> des deux évaluations livrées, <code>metriques_eval.json</code> couverture</td><td><code>tables/00_reproduction.json</code></td></tr>
<tr><td><code>scripts/03_records.py</code> (6 processus)</td><td>cache, corpus</td><td><code>cache/records.pkl</code> (mesures par prédiction, annotation, groupe)</td></tr>
<tr><td><code>scripts/04_analyser.py</code></td><td><code>records.pkl</code>, <code>appariements.json</code> couverture (contrôle), fonctions de <code>courbes_eval.py</code></td><td><code>tables/01…05_*.json</code>, <code>figures/fig_*.png</code></td></tr>
<tr><td><code>scripts/05_vignettes.py</code></td><td>cache, <code>records.pkl</code>, corpus</td><td><code>figures/fig_vignettes.png</code>, <code>tables/06_vignettes.json</code></td></tr>
<tr><td><code>scripts/06_rapport.py</code> + <code>rapport_resultats.py</code> + <code>svg_schemas.py</code></td><td>tables, figures</td><td><code>rapport.html</code></td></tr>
</tbody></table>
<h3>Limites de l'étude</h3>
<ul>
<li>La fusion du plugin est rejouée <b>par tuile de 324 m</b> : pas de halo entre dalles, pas de règle du centroïde, pas de suppression
des superpositions inter-classes ; les groupes réels d'un run (jusqu'à 252 polygones) peuvent être plus gros que ceux d'une tuile.</li>
<li>L'axe annoté est le squelette du masque tamponné, pas la polyligne d'origine ; aux extrémités et aux croisements le squelette diverge de
quelques pixels de la polyligne.</li>
<li>Les dilatations/érosions portent sur le masque annoté ; elles simulent une erreur de largeur, pas une erreur de position de l'axe.</li>
<li>Toutes les mesures portent sur le corpus d'évaluation (validation + test) ; une partie des « fausses » sont des objets non annotés
(annotation non exhaustive, surtout en Île-de-France) : les précisions sont des planchers.</li>
<li>Aucune réinférence du run réel de <code>D:\\pipeline_results\\test</code> ; ses chiffres (131 → 272, 73 → 15) sont ceux des journaux.</li>
</ul>
"""
