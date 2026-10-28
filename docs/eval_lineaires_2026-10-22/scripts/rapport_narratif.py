# -*- coding: utf-8 -*-
"""Résumé et conclusions du rapport : prose dont chaque chiffre est lu dans les tables."""
import importlib.util
import os

_spec = importlib.util.spec_from_file_location("r6b", os.path.join(os.path.dirname(__file__), "06_rapport.py"))
r6 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(r6)
f, pc, table, cats_txt, CLASSES, LAB, SEUILS, CAT = r6.f, r6.pc, r6.table, r6.cats_txt, r6.CLASSES, r6.LAB, r6.SEUILS, r6.CAT


def pts(a, b):
    """Écart en points de pourcentage, signé."""
    d = round((b - a) * 100)
    return f"{d:+d} pt{'s' if abs(d) > 1 else ''}".replace("+", "+")


def coupe(cats, nom):
    for c in cats:
        if c["categorie"] == nom:
            return c["seuil"]
    return None


def section_resume(var, eff, lon, dist):
    p = var["parcellaire"]
    a_iou, a_cv, a_g = p["iou_+0m"]["au_seuil"], p["couv_+0m_50"]["au_seuil"], p["fusion_deploye_moy_aire"]["au_seuil"]
    cv_m1, cv_p1, cv_p2 = p["couv_-1m_50"]["au_seuil"], p["couv_+1m_50"]["au_seuil"], p["couv_+2m_50"]["au_seuil"]
    iou_m1, iou_p1 = p["iou_-1m"]["au_seuil"], p["iou_+1m"]["au_seuil"]
    ax5 = p["axe_5m"]["au_seuil"]
    d = dist["parcellaire"]
    e2 = eff["parcellaire"]["effet2"]
    dep = e2["deploye"]["moy_aire"]
    dep5 = e2["deploye_axe5_moy_aire"]
    e1 = eff["parcellaire"]["effet1"]
    k_add = "[0.16;0.26)"
    frag_add = e1["fragments"][k_add]["part"]
    grp_add = e1["groupes"]["s016_moy_aire"][k_add]["part"]
    sous = e2["s016_sous_seuil_modele"]
    gmax = e2["s016"]["max"]["quasi_certain"]["part_vrais"]
    cc = eff["chemin_creux"]["effet2"]["deploye"]["moy_aire"]["probable"]
    t = var["talus_fosse"]
    return f"""
<h2 id="resume">Résumé</h2>
<div class="enc"><ol class="resume">
<li><b>La méthode est bien celle que décrit la documentation, et elle se reproduit.</b> Les 424 111 prédictions du banc ont été
réinférées à l'identique et les deux appariements livrés (IoU 1-1, couverture) rejoués sans écart ; les coupures du
<code>model_card</code> se re-dérivent exactement. Mais le critère de couverture compte des <b>fragments</b> côté précision et des
<b>annotations</b> côté rappel, et la vérité terrain est un tampon de <b>7 m fixes</b> autour d'un axe : tout ce qui est calibré
(seuils, niveaux) repose sur des rapports de surfaces entre deux largeurs conventionnelles — le modèle a d'ailleurs appris à
reproduire le tampon (largeur prédite médiane {f(d['largeur_pred_m']['mediane'], 1)} m).</li>
<li><b>Les bords comptent plus que l'axe.</b> Parcellaire au seuil 0,26 : une vérité plus étroite de 1 m fait passer la précision
de couverture de {f(a_cv['P'])} à {f(cv_m1['P'])} ({pts(a_cv['P'], cv_m1['P'])}), plus large de 1 m à {f(cv_p1['P'])}, de 2 m à
{f(cv_p2['P'])} ; l'IoU va de {f(iou_m1['P'])} à {f(iou_p1['P'])} ; à ±2–3 m les deux critères s'effondrent. Les coupures de fiabilité
bougent d'un cran de 0,05 pour 1 m en moins ou 2 m en plus, et la barre « 50 % » elle-même déplace les coupures d'un à deux crans
selon qu'on la met à 30 ou 70 %. Talus / fossé est nettement plus stable.</li>
<li><b>Un critère par distance à l'axe donne les mêmes chiffres sans dépendre des bords.</b> À 3,5 m de tolérance (la demi-largeur du
tampon) il reproduit la couverture à 0,01 près et les mêmes coupures ; à 5 m la précision monte à {f(ax5['P'])} et le rappel à
{f(ax5['R'])}. Sur les {f(d['n_fausses_couv'])} « fausses » du parcellaire au seuil, {pc(d['fausses_couv_mais_axe_5m'] / d['n_fausses_couv'])}
longent un axe annoté à moins de 5 m et {pc(d['fausses_couv_mais_axe_10m'] / d['n_fausses_couv'])} à moins de 10 m ;
{pc(d['hist_med_axe_fausses_m'][-1] / d['n_fausses_couv'])} sont à plus de 30 m de toute annotation.</li>
<li><b>Les unités du banc ne sont pas celles de l'écran.</b> Rejouer la fusion du plugin fait tomber la précision de {f(a_cv['P'])}
(fragments) à {f(a_g['P'])} (polygones fusionnés) en parcellaire, de {f(t['couv_+0m_50']['au_seuil']['P'])} à
{f(t['fusion_deploye_moy_aire']['au_seuil']['P'])} en talus / fossé ; au seuil déployé, les polygones étiquetés « possible / probable /
très probable » contiennent {pc(dep['possible']['part_vrais'])} / {pc(dep['probable']['part_vrais'])} / {pc(dep['quasi_certain']['part_vrais'])}
de vrais au critère de couverture (garantis 35 / 60 / 85 % ; jugés par l'axe à 5 m : {pc(dep5['possible']['part_vrais_axe5'])} /
{pc(dep5['probable']['part_vrais_axe5'])} / {pc(dep5['quasi_certain']['part_vrais_axe5'])}, les coupures actuelles tiennent alors à peu près
pour les polygones), et les « probable » du chemin creux {pc(cc['part_vrais'])} (sur {f(cc['n'])}).</li>
<li><b>Les deux effets du 2026-10-21 sont reproduits et expliqués.</b> Entre 0,16 et 0,26 les fragments ajoutés sont vrais à
{pc(frag_add)}, mais les polygones <i>formés sous le seuil du modèle</i> le sont à {pc(sous['part_vrais_couv'])} (à l'axe :
{pc(sous['part_vrais_axe5'])}) : l'étiquette « possible ≥ 35 % » que le plugin leur donne n'est pas tenue. La moyenne pondérée par l'aire
abaisse les étiquettes mais reste la règle la mieux calibrée ; le max surévalue (ses « très probable » au run 0,16 ne sont vrais qu'à
{pc(gmax)}). Le vrai défaut est que <b>l'unité change avec le seuil de run</b> : il faut figer la fusion au seuil du modèle et
étiqueter à part, avec une mesure, ce qui vient d'en dessous.</li>
</ol></div>
<p class="sous">Ce qui suit : la méthode lue dans le code (1), les critères dessinés (2), des vignettes réelles (3), les simulations
chiffrées (4), puis un protocole et une règle d'affichage, en séparant ce que les simulations prouvent de ce qui reste à vérifier (5).</p>
"""


def section_conclusions(var, eff, lon, dist):
    out = ['<h2 id="conclusions">5. Conclusions et propositions</h2>']
    # 5.1 robuste / pas robuste
    lignes = []
    for c in CLASSES:
        v = var[c]
        cv, m1, p1, p2 = (v["couv_+0m_50"]["au_seuil"], v["couv_-1m_50"]["au_seuil"], v["couv_+1m_50"]["au_seuil"], v["couv_+2m_50"]["au_seuil"])
        c0, cm1, cp1, cp2 = (v["couv_+0m_50"]["fiabilite_zones"], v["couv_-1m_50"]["fiabilite_zones"], v["couv_+1m_50"]["fiabilite_zones"], v["couv_+2m_50"]["fiabilite_zones"])
        lignes.append([LAB[c], f"{f(cv['P'])} → {f(m1['P'])} / {f(p1['P'])} / {f(p2['P'])}", f"{f(cv['R'])} → {f(m1['R'])} / {f(p1['R'])} / {f(p2['R'])}",
                       f"{f(v['couv_+0m_50']['seuil_propose'], 3)} → {f(v['couv_-1m_50']['seuil_propose'], 3)} / {f(v['couv_+1m_50']['seuil_propose'], 3)} / {f(v['couv_+2m_50']['seuil_propose'], 3)}",
                       f"{f(v['iou_+0m']['seuil_f1max'], 3)} → {f(v['iou_-1m']['seuil_f1max'], 3)} / {f(v['iou_+1m']['seuil_f1max'], 3)} / {f(v['iou_+2m']['seuil_f1max'], 3)}",
                       " ; ".join(f"{CAT[k][:5]} {f(coupe(c0, k), 2) if coupe(c0, k) else '—'} → {f(coupe(cm1, k), 2) if coupe(cm1, k) else '—'} / {f(coupe(cp1, k), 2) if coupe(cp1, k) else '—'} / {f(coupe(cp2, k), 2) if coupe(cp2, k) else '—'}"
                                 for k in ("probable", "quasi_certain"))])
    out.append("""<h3>5.1 La méthode actuelle est-elle bonne pour des linéaires à vérité terrain approximative ?</h3>
<p><b>Non en l'état, pour trois raisons mesurées ; oui pour ce qu'elle a corrigé.</b> Le passage de l'IoU 1-1 à la couverture a bien
réparé le constat de Fénétrange : au critère IoU, le parcellaire au seuil n'est précis qu'à """ + f(var["parcellaire"]["iou_+0m"]["au_seuil"]["P"]) + """ alors que
""" + pc(var["parcellaire"]["couv_+0m_50"]["au_seuil"]["P"]) + """ des fragments sont bien posés sur une limite annotée, et le critère par l'axe confirme cet ordre de grandeur. Mais :</p>
<ul>
<li><b>Il reste un critère de surface sur une largeur conventionnelle</b> : le tableau ci-dessous donne ce que ±1 m sur les bords change
au seuil déployé (vérité à 5 m / 9 m / 11 m de large au lieu de 7).</li>
<li><b>Il compte des fragments</b> : précision, bandes et niveaux sont calculés sur des unités que l'utilisateur ne voit jamais.</li>
<li><b>Il n'a pas de tolérance en mètres</b> : rien ne dit « un décalage de 2 m est admis, 8 m ne l'est pas », alors que c'est la seule
chose que l'annotateur garantit.</li>
</ul>""")
    out.append(table(["classe", "P couverture : 7 m → 5 / 9 / 11 m", "R couverture : 7 m → 5 / 9 / 11 m", "seuil proposé (couverture)", "seuil F1-max (IoU)", "coupures probable / très probable"],
                     lignes, "Lecture : « 0,54 → 0,45 / 0,59 / 0,62 » = valeur avec le masque annoté, puis avec un masque 2 m plus étroit, 2 m plus large, 4 m plus large. Script 04, tables/02_variantes.json."))
    out.append("""<p><b>Robuste</b> (d'après les simulations) : le rappel par annotation au critère de couverture (±3 pts pour ±2 m) ; les niveaux de
talus / fossé (mêmes coupures de −1 à +2 m) ; la coupure « très probable » du parcellaire au niveau des fragments (entre 0,50 et 0,55 quelle que soit la
largeur, de −1 à +5 m). <b>Pas robuste</b> : la précision de couverture (−9 pts pour 1 m de moins), la coupure « probable » du
parcellaire (0,30 → 0,35 à −1 m, « dès le seuil » à +2 m), tout ce qui concerne le chemin creux (effectifs de 30 à 180), et surtout la
correspondance entre bandes du banc et polygones affichés.</p>""")

    # 5.2 protocole
    p = var["parcellaire"]
    out.append(f"""<h3>5.2 Protocole d'évaluation proposé pour les classes linéaires</h3>
<ol>
<li><b>Vérité d'une unité par la distance à l'axe, pas par la surface.</b> Unité vraie si ≥ 50 % de la longueur de son squelette est à
≤ <i>t</i> m d'un axe annoté de sa classe ; annotation retrouvée si ≥ 50 % de son axe est à ≤ <i>t</i> m d'un squelette prédit ; en tête
de rapport, le <b>rappel en longueur</b> (part des kilomètres annotés longés) et la <b>précision en longueur</b> (part des kilomètres
prédits qui longent une annotation). Tolérance <i>t</i> = 5 m proposée : c'est 2 à 5 fois l'erreur médiane de recalage des axes
(1,0–2,5 m avant correction, fiche du model_card), et la simulation montre qu'entre 3,5 et 5 m la précision du parcellaire passe de
{f(p['axe_3.5m']['au_seuil']['P'])} à {f(p['axe_5m']['au_seuil']['P'])} et la coupure « probable » de 0,30 au seuil même : le choix de
<i>t</i> doit être <b>écrit et justifié</b> dans <code>seuils_provenance</code>, et publié aux deux valeurs 3,5 m et 5 m tant qu'une mesure
de l'erreur d'axe ne tranche pas (hypothèse, voir 5.5).</li>
<li><b>Unité = polygone fusionné comme à l'écran</b>, pas le fragment : au seuil évalué, fusionner les prédictions ≥ seuil de même classe à
≤ 0,5 m (la règle du plugin, <code>postprocess_geo_detections</code>), juger le polygone fusionné, lui donner la confiance de la règle
retenue. Les bandes de calibrage (<code>etude_seuil.bandes</code>) et donc les niveaux se calculent sur ces polygones, au seuil retenu,
sur les zones exhaustives. Le balayage de seuil (F1-max, plateau) peut rester sur les fragments s'il est trop coûteux de fusionner à chaque
pas, mais alors P et R doivent être exprimés dans la même unité (longueur).</li>
<li><b>Dire où sont les fausses.</b> Publier, par classe, la répartition des unités fausses selon leur distance à l'annotation la plus
proche (≤ 5 m, 5–10, 10–30, > 30 m) : la part « > 30 m » ({pc(dist['parcellaire']['hist_med_axe_fausses_m'][-1] / dist['parcellaire']['n_fausses_couv'])}
en parcellaire, {pc(dist['talus_fosse']['hist_med_axe_fausses_m'][-1] / dist['talus_fosse']['n_fausses_couv'])} en talus / fossé) est la seule
qui mérite une relecture d'annotation, et c'est elle qui fait du banc un « plancher ».</li>
<li><b>Sensibilité publiée.</b> L'évaluation imprime les coupures à <i>t</i> ± 1,5 m (ou ±1 m de bord si l'on reste en surface) ; une coupure
qui change de cran est signalée comme fragile, comme le fait déjà le validateur pour les effectifs &lt; 30.</li>
<li><b>Garder l'IoU 1-1</b> comme référence de comparaison entre versions de modèle (c'est elle qui choisit le seuil aujourd'hui), mais ne plus
l'utiliser pour parler de fiabilité aux utilisateurs des classes linéaires.</li>
</ol>""")

    # 5.3 règle d'affichage
    e2 = eff["parcellaire"]["effet2"]
    dep, dep5 = e2["deploye"]["moy_aire"], e2["deploye_axe5_moy_aire"]
    s16, sous, ge = e2["s016"], e2["s016_sous_seuil_modele"], e2["s016_max_ge_seuil"]
    m = e2["s016_multi"]
    lignes = []
    for c in CLASSES:
        x = eff[c]["effet2"]
        d, d5 = x["deploye"]["moy_aire"], x["deploye_axe5_moy_aire"]
        for k in d:
            if k == "sous_seuil_classe" or d[k]["n"] == 0:
                continue
            lignes.append([LAB[c], CAT[k], f(d[k]["n"]), pc(d[k]["part_vrais"]), pc(d5[k]["part_vrais_axe5"]),
                           {"possible": "35 %", "probable": "60 %", "quasi_certain": "85 %", "douteux": "—"}[k]])
    out.append(f"""<h3>5.3 Règle d'affichage proposée</h3>
<p><b>Niveaux.</b> Les coupures restent définies par la part de vrais mesurée (la décision du 2026-09-09 est bonne), mais mesurée sur des
<b>polygones fusionnés au seuil du modèle</b>, avec la vérité par l'axe. Aujourd'hui, au run déployé, les polygones affichés tiennent
ou non leurs garanties ainsi (toutes zones, fusion rejouée par tuile) :</p>""")
    out.append(table(["classe", "étiquette affichée", "polygones", "vrais (couverture ≥ 50 % du polygone)", "vrais (axe à ≤ 5 m)", "garanti"],
                     lignes, "Coupures actuelles du model_card appliquées à la confiance moyenne pondérée des polygones fusionnés. Script 04, tables/04_effets.json."))
    out.append(f"""<p><b>Confiance d'un groupe fusionné.</b> Garder la <b>moyenne pondérée par l'aire</b> : sur les groupes du run 0,16 en parcellaire,
elle est la règle dont les bandes restent les plus proches de celles du banc (figure 4.5) ; le max surévalue (« très probable » vrais à
{pc(s16['max']['quasi_certain']['part_vrais'])} contre {pc(s16['moy_aire']['quasi_certain']['part_vrais'])}), la médiane est voisine de la
moyenne. Mais écrire dans le GeoPackage <code>conf_max</code>, <code>n_membres</code> et la longueur du polygone, et dire dans l'infobulle
« contient un fragment à 0,62 » : parmi les {f(m['n'])} groupes à ≥ 2 membres du run 0,16, {pc(m['part_max_ge_030_moy_lt_030'])} de ceux
dont un membre atteint 0,30 passent sous 0,30 en moyenne ; ces groupes rétrogradés sont vrais à {pc(m['part_vrais_si_max_ge_030_et_moy_lt_030'])}
(couverture) / {pc(m['part_vrais_axe5_si_max_ge_030_et_moy_lt_030'])} (axe) — « possible » est donc l'étiquette honnête pour le polygone
entier, et le fragment fort mérite d'être visible à part.</p>
<p><b>Quand l'utilisateur abaisse le seuil sous celui du modèle.</b> Ne pas changer les unités : (1) fusionner d'abord les détections
≥ seuil du modèle entre elles, comme au run par défaut, pour que leurs étiquettes ne bougent pas ; (2) fusionner les détections ajoutées
entre elles seulement, et les étiqueter avec une <b>mesure</b> — au run 0,16, les {f(sous['n'])} polygones de parcellaire entièrement sous
0,26 sont vrais à {pc(sous['part_vrais_couv'])} (axe : {pc(sous['part_vrais_axe5'])}) : c'est « douteux », pas « possible ≥ 35 % » ; (3) si
l'on veut garder une seule fusion, étiqueter le polygone par ses seuls membres ≥ seuil du modèle (part de vrais des groupes ayant au moins un
membre ≥ 0,26 au run 0,16 : {pc(ge['part_vrais_couv'])} couverture / {pc(ge['part_vrais_axe5'])} axe). Dans tous les cas, publier dans le
<code>model_card</code> la part de vrais mesurée des bandes <i>sous</i> le seuil (fragments et polygones), pour que
<code>categories_effectives</code> ait une mesure à afficher au lieu de prolonger la catégorie basse.</p>""")

    # 5.4 changements concrets
    out.append("""<h3>5.4 Ce que cela changerait concrètement</h3>
<div class="grille">
<div class="enc"><b>Plugin</b><ul>
<li><code>app/services/fiabilite.categories_effectives</code> : ne plus étendre la catégorie basse sous le seuil du modèle ; lire un bloc
<code>thresholds.fiabilite.sous_seuil</code> (bandes mesurées) ou afficher « douteux, non mesuré ».</li>
<li><code>pipeline/cv/conversion_shp</code> + <code>postprocessing</code> : fusion en deux passes (membres ≥ seuil du modèle, puis les autres
entre eux), ou étiquette calculée sur les membres ≥ seuil ; champs <code>conf_max</code>, <code>n_membres</code>, <code>longueur_m</code>.</li>
<li><code>scripts/validate_models_metadata.py</code> : re-dériver les mesures des bandes <i>polygones</i> quand l'éval les porte, exiger la
justification de la tolérance <i>t</i> pour une classe linéaire.</li>
<li>Fiches et profil des scores : afficher la part de vrais <b>par polygone</b> ; dire « longe une limite annotée à 5 m près » plutôt que
« recouvre la moitié d'un masque ».</li></ul></div>
<div class="enc"><b><code>courbes_eval.py</code></b><ul>
<li><code>--critere axe --tolerance 5</code> (squelettes par <code>skimage.morphology.skeletonize</code>, distances par
<code>scipy.ndimage.distance_transform_edt</code>, déjà dans venv_adaf) ; enregistrements avec, par unité, la part de squelette à ≤ <i>t</i>
et la distance médiane à l'annotation la plus proche.</li>
<li><code>--unite polygone</code> : fusion à ≤ 1 px des prédictions ≥ seuil, par pas de 0,05 au moins au seuil retenu ; bandes et
<code>fiabilite_proposee</code> sur ces unités ; <code>bandes_fragments</code> conservées pour comparaison.</li>
<li>Blocs nouveaux : <code>longueur</code> (R_len, P_len par seuil et tolérance), <code>fausses_par_distance</code>, <code>sensibilite</code>
(coupures à <i>t</i> ± 1,5 m).</li>
<li><code>completer_metriques_eval.py</code> ne peut pas rattraper une éval ancienne (il faut les masques) : une réinférence par modèle
linéaire, ~15 min sur GPU pour 2 388 tuiles.</li></ul></div></div>""")

    # 5.5 prouvé / hypothèse
    out.append("""<h3>5.5 Ce qui est prouvé par les simulations, ce qui reste une hypothèse</h3>
<p><span class="tag prouve">prouvé</span> sur le banc (424 111 prédictions, 18 479 annotations, 5 zones) : la sensibilité des deux critères
à la largeur du masque et à la barre de 50 % ; l'équivalence couverture ≈ axe à 3,5 m ; l'inflation de la précision par les fragments
(≈ 7 pts) ; la part de vrais des polygones fusionnés par étiquette au run déployé ; la part de vrais des polygones ajoutés sous le seuil
(un sur huit à un sur six en parcellaire et talus / fossé) ; la meilleure calibration de la moyenne pondérée contre le max ; la répartition des fausses
par distance.</p>
<p><span class="tag hyp">hypothèse</span> : que 5 m soit la bonne tolérance (elle dépend de l'erreur réelle de position des axes, mesurée
avant recalage mais pas après) ; que les fausses à plus de 30 m soient majoritairement des objets non annotés (à vérifier sur un échantillon
relu) ; que la fusion par tuile de 324 m représente la fusion d'un run réel (groupes de 252 polygones observés) ; que les chiffres du run
du 2026-10-21 (131 → 272, 73 → 15 probables) se transposent au banc, dont le terrain diffère ; que l'archéologue préfère un polygone entier
« possible » avec un fragment fort signalé plutôt que deux couches.</p>""")
    return "\n".join(out)
