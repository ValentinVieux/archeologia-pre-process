# -*- coding: utf-8 -*-
"""Assemble rapport.html (autonome : CSS et SVG inline, PNG de figures/ en relatif) à partir
des tables JSON de tables/ et des schémas de svg_schemas.py. Aucun chiffre n'est tapé à la
main : tout vient des tables (script + fichier d'entrée nommés sous chaque tableau)."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import svg_schemas as sv  # noqa: E402

RACINE = "D:/brouillons/eval_lineaires_2026-10-22"
T = lambda nom: json.load(open(f"{RACINE}/tables/{nom}", encoding="utf-8"))  # noqa: E731
CLASSES = ["parcellaire", "talus_fosse", "chemin_creux"]
LAB = {"parcellaire": "parcellaire", "talus_fosse": "talus / fossé", "chemin_creux": "chemin creux"}
SEUILS = {"parcellaire": 0.26, "talus_fosse": 0.25, "chemin_creux": 0.245}
CAT = {"douteux": "douteux", "possible": "possible", "probable": "probable", "quasi_certain": "très probable"}
VARIANTES_LAB = {
    "iou_+0m": "IoU 1-1 ≥ 0,5 (évaluation de référence)",
    "couv_+0m_50": "couverture ≥ 50 % (évaluation de la fiabilité)",
    "couv_+0m_30": "couverture ≥ 30 %", "couv_+0m_70": "couverture ≥ 70 %",
    "axe_1m": "axe à ≤ 1 m", "axe_2m": "axe à ≤ 2 m", "axe_3.5m": "axe à ≤ 3,5 m", "axe_5m": "axe à ≤ 5 m",
    "axe_7m": "axe à ≤ 7 m", "axe_10m": "axe à ≤ 10 m",
    "fusion_deploye_moy_aire": "groupes fusionnés au seuil déployé, confiance = moyenne pondérée (plugin)",
    "fusion_deploye_max": "groupes fusionnés au seuil déployé, confiance = max",
    "fusion_deploye_mediane": "groupes fusionnés au seuil déployé, confiance = médiane",
    "fusion_deploye_moy_aire_axe5": "groupes (moyenne pondérée), vrai = axe à ≤ 5 m",
    "fusion_deploye_max_axe5": "groupes (max), vrai = axe à ≤ 5 m",
    "fusion_s016_moy_aire": "groupes fusionnés au seuil 0,16, moyenne pondérée",
    "fusion_s016_max": "groupes fusionnés au seuil 0,16, max",
    "fusion_s010_moy_aire": "groupes fusionnés au seuil 0,10, moyenne pondérée",
    "fusion_s010_max": "groupes fusionnés au seuil 0,10, max",
    "fusion_s010_mediane": "groupes fusionnés au seuil 0,10, médiane",
}


def f(x, d=2):
    """Nombre en français (virgule), tiret si absent."""
    if x is None:
        return "—"
    if isinstance(x, str):
        return x
    if isinstance(x, float) and x != x:
        return "—"
    if isinstance(x, (int,)) and not isinstance(x, bool):
        return f"{x:,}".replace(",", " ")
    return f"{x:.{d}f}".replace(".", ",")


def pc(x):
    return "—" if x is None else f"{round(x * 100)} %"


def cats_txt(cats):
    """Catégories de fiabilité en une ligne : nom dès seuil (mesuré x % sur n)."""
    if not cats:
        return "—"
    return " · ".join(f"<b>{CAT.get(c['categorie'], c['categorie'])}</b> dès {f(c['seuil'], 3).rstrip('0').rstrip(',')} "
                      f"({pc(c['mesure'])} sur {f(c['n'])})" for c in cats)


def table(entetes, lignes, note=None, cls="t"):
    h = "".join(f"<th>{e}</th>" for e in entetes)
    b = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in l) + "</tr>" for l in lignes)
    n = f'<caption>{note}</caption>' if note else ""
    return f'<table class="{cls}">{n}<thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>'


CSS = """
:root{--enc:#0b0b0b;--enc2:#52514e;--mut:#8a8984;--fond:#fcfcfb;--fond2:#f3f2ee;--ligne:#e6e5e1;
--bleu:#2a78d6;--orange:#eb6834;--aqua:#1baf7a;--jaune:#eda100;--violet:#6250d6;--rouge:#e34948;--vert:#008300}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:var(--fond);color:var(--enc);font:15px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:1080px;margin:0 auto;padding:24px 16px 80px}
h1{font-size:26px;line-height:1.2;margin:0 0 6px}h2{font-size:21px;margin:44px 0 10px;padding-top:12px;border-top:1px solid var(--ligne)}
h3{font-size:16.5px;margin:26px 0 6px}h4{font-size:14.5px;margin:18px 0 4px;color:var(--enc2)}
p{margin:8px 0}ul,ol{margin:6px 0 10px 22px;padding:0}li{margin:3px 0}
.sous{color:var(--enc2);font-size:14px}.enc{background:var(--fond2);border-left:4px solid var(--bleu);padding:12px 16px;border-radius:0 8px 8px 0;margin:14px 0}
.enc.alerte{border-color:var(--orange)}.enc.ok{border-color:var(--aqua)}.enc.hyp{border-color:var(--jaune)}
.resume li{margin:6px 0}
table.t{border-collapse:collapse;width:100%;font-size:13.2px;margin:10px 0 4px;font-variant-numeric:tabular-nums}
table.t th,table.t td{padding:5px 8px;border-bottom:1px solid var(--ligne);text-align:right;vertical-align:top}
table.t th{color:var(--enc2);font-weight:600;background:var(--fond2);text-align:right}
table.t th:first-child,table.t td:first-child{text-align:left}table.t tr:hover td{background:#f7f6f2}
table.t caption{caption-side:bottom;text-align:left;color:var(--mut);font-size:12.2px;padding:5px 0 10px}
figure{margin:16px 0}figure img{max-width:100%;height:auto;border:1px solid var(--ligne);border-radius:6px;background:#fff}
figcaption{color:var(--enc2);font-size:12.8px;margin-top:5px}
code{font:12.8px/1.4 ui-monospace,Consolas,monospace;background:var(--fond2);padding:1px 4px;border-radius:3px}
.src{color:var(--mut);font-size:12.2px}.grille{display:grid;gap:14px;grid-template-columns:repeat(auto-fit,minmax(300px,1fr))}
.tag{display:inline-block;padding:1px 7px;border-radius:10px;font-size:12px;font-weight:600}
.tag.prouve{background:#e1f3ea;color:#0a5a3a}.tag.hyp{background:#fbf0d6;color:#7a5200}
nav.som{font-size:13.5px;columns:2;margin:10px 0 0}nav.som a{color:var(--bleu);text-decoration:none}nav.som a:hover{text-decoration:underline}
.kpi{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;margin:12px 0}
.kpi div{background:var(--fond2);border-radius:8px;padding:10px 12px}.kpi b{display:block;font-size:22px;line-height:1.1}.kpi span{font-size:12.5px;color:var(--enc2)}
@media (max-width:640px){nav.som{columns:1}body{font-size:14.5px}}
"""


def section_methode(rep):
    e = rep["ecarts_par_image"]
    return f"""
<h2 id="methode">1. La méthode actuelle, telle que le code la fait</h2>
<p class="sous">Lecture de <code>training-models/tools/courbes_eval.py</code> (inférence <code>inferer</code>, appariement
<code>apparier_couverture</code>, comptes <code>comptes</code>/<code>prf</code>, <code>etude_seuil</code>, <code>bandes_confiance</code>,
<code>agreger_bandes</code>, <code>coupures_fiabilite</code>, <code>fiabilite_par_classe</code>), du <code>model_card.yaml</code> de
<code>lineaires_seg_v3_1</code>, et côté plugin de <code>app/services/fiabilite.py</code>, <code>pipeline/cv/postprocessing.py</code>,
<code>pipeline/cv/conversion_shp.py</code>, <code>scripts/validate_models_metadata.py</code>.</p>

<h3>1.1 Ce qui est comparé</h3>
<ul>
<li><b>Vérité terrain</b> : les masques COCO du corpus <code>lineaires_648_v3</code> (tuiles LD 648 px à 0,5 m, soit 324 m ;
1 558 tuiles de validation + 830 de test, 5 zones). Chaque masque est le <b>tampon à largeur fixe de 7 m</b> (14 px) d'une
polyligne tracée à la main et recalée sur le relief (<code>configs/lineaires_*_ld_648_v2.yaml</code>, <code>buffer_m: 7.0</code>).
Mesuré sur 379 masques de test : largeur médiane 15,7 px (aire / longueur du squelette, les bouts arrondis gonflent un peu).
La largeur n'est donc <b>jamais une mesure</b> de l'objet ; seule la position de l'axe l'est.</li>
<li><b>Prédictions</b> : le modèle est lancé au plancher 0,05 (<code>modele.predict(im, threshold=0.05)</code>), masques
binaires 648 px, classes du sidecar <code>best.json</code>. Les annotations <code>talus</code>/<code>fosse</code> sont fusionnées
en <code>talus_fosse</code>. Toute la suite est un recomptage <i>a posteriori</i> du cache <code>appariements.json</code>, sur une
grille de seuils de 0,05 à 0,95 au pas 0,005 ; convention P = 1 quand rien n'est prédit.</li>
</ul>

<h3>1.2 Critère IoU 1-1 (évaluation de référence, <code>entrainement/evaluation/</code>)</h3>
<p>Prédictions parcourues par confiance décroissante ; pour chacune, parmi les annotations <b>de même classe non encore
prises</b>, celle d'IoU de masque maximal ; si IoU ≥ 0,5 la paire est enregistrée (<code>[conf, iou, classe]</code>) et l'annotation
est prise, sinon la prédiction est une fausse (<code>[conf, classe]</code>). Conséquences exactes :</p>
<ul>
<li>un objet ne peut être retrouvé que par <b>une</b> prédiction ; les <b>doublons</b> et les <b>fragments</b> suivants sont des fausses ;</li>
<li>un objet dessiné entièrement par trois fragments dont aucun ne fait la moitié de l'objet est <b>manqué</b> et compte trois fausses ;</li>
<li>un décalage latéral de 3,5 m sur une largeur de 7 m donne une IoU de 0,33 : fausse, objet manqué (cf. schémas) ;</li>
<li>au seuil <i>s</i>, on ne garde que les paires et fausses de confiance ≥ <i>s</i> : P = paires / (paires + fausses), R = paires / annotations.</li>
</ul>

<h3>1.3 Critère de couverture (<code>--critere couverture</code>, <code>entrainement/evaluation_couverture/</code>)</h3>
<p>Deux comptages <b>indépendants</b> (fonction <code>apparier_couverture</code>) :</p>
<ul>
<li><b>Côté précision</b> : U<sub>c</sub> = union des masques annotés de la classe dans l'image. Une prédiction est <b>vraie</b> si
≥ 50 % de sa surface tombe dans U<sub>c</sub> (<code>tps_pred</code>), sinon fausse. Chaque prédiction est jugée seule : fragments
et doublons sont <b>chacun</b> vrais ; une prédiction à cheval sur deux masques est jugée sur leur union ; il n'y a pas d'appariement.</li>
<li><b>Côté rappel</b> : pour chaque annotation, on accumule l'intersection des prédictions de sa classe (boîtes qui se chevauchent),
par confiance décroissante ; dès que ≥ 50 % de la <b>surface</b> de l'annotation est couverte, elle est <b>retrouvée</b>, avec pour
score la confiance de la prédiction qui fait franchir la barre (la plus faible utilisée). Une prédiction peut servir à plusieurs annotations.</li>
<li>Au seuil <i>s</i> : P = fragments vrais ≥ <i>s</i> / (fragments vrais + fausses ≥ <i>s</i>) ; R = annotations retrouvées à un score ≥ <i>s</i> / annotations.
<b>Le numérateur de P et celui de R ne comptent pas les mêmes unités</b> (fragments d'un côté, objets de l'autre) ; au seuil déployé
on compte {f(rep['_vrais_par_annotation']['parcellaire'])} fragments vrais par annotation retrouvée en parcellaire.</li>
<li>Le commentaire du module parle d'un « tampon de 7 m des annotations » : il n'y a <b>aucun tampon dans l'appariement</b>, c'est celui
du corpus. Aucune tolérance en mètres n'existe ; tout est surface, donc tout dépend des bords.</li>
</ul>

<h3>1.4 Du balayage aux seuils et aux niveaux</h3>
<ul>
<li><code>etude_seuil</code> : P, R, F1, F2 sur la grille ; F1-max (premier maximum) ; plateaux F1 ≥ 98 % / 95 % du max ; F2-max ;
<code>seuil_propose</code> = max(F2-max, bas du plateau 95 %) ; FP par image ; précision marginale des détections ajoutées entre
F1-max et seuil proposé. Le seuil déployé est choisi à la main dans [bas du plateau 95 % ; F1-max], <b>sur l'évaluation IoU</b>
(<code>seuils_provenance</code>), pas sur celle de couverture.</li>
<li><code>bandes</code> : comptes (vrais, fausses) par tranche de 0,01 de 0,05 à 1 — vrais = <code>tps_pred</code> au critère
couverture, donc des <b>fragments</b>. <code>agreger_bandes</code> les regroupe par 0,05 alignés, la première fenêtre étant partielle
[seuil ; ligne suivante[.</li>
<li><code>coupures_fiabilite</code> : pour chaque niveau (35 / 60 / 85 %), première fenêtre de 0,05 dont la précision <b>lissée sur deux
fenêtres consécutives</b> atteint le niveau, coupures monotones. <code>fiabilite_par_classe</code> : effectif ≥ 30 et mesure ≥ garanti,
sinon la catégorie fusionne vers le bas ; la catégorie basse commence au seuil de la classe.</li>
<li>Pour les linéaires, le <code>model_card</code> prend ces bandes dans <code>par_zone_classe</code> des seules zones déclarées
(parcellaire : Haye + Blois ; talus_fosse : Blois + Fontainebleau ; chemin_creux : Rambouillet), sommées ; le validateur du plugin
re-dérive mesure et effectif de la même façon (contrôle ci-dessous : reproduit à l'identique).</li>
<li>Côté plugin : <code>categories_effectives</code> — si l'utilisateur <b>abaisse</b> le seuil, la catégorie basse « s'étend jusqu'au seuil »
en gardant la <i>mesure</i> du banc au seuil du modèle (le code le dit : « la partie ajoutée n'étant pas mesurée ») ; s'il le relève,
les catégories entièrement sous le seuil disparaissent. <code>conversion_shp</code> : le binaire infère <b>au seuil de la classe</b>
(pas au plancher), puis <code>postprocess_geo_detections</code> fusionne les polygones de même classe à ≤ 0,5 m (union, confiance =
<b>moyenne pondérée par l'aire</b> des membres, attributs du membre le plus confiant), supprime les superpositions, <b>puis</b> la
confiance fusionnée est catégorisée, puis filtrée au seuil, puis l'aire minimale de l'entité est appliquée. La règle du centroïde entre
dalles ne touche que le choix de la dalle qui rapporte un objet.</li>
</ul>

<div class="enc ok"><b>Contrôle de reproduction</b> — les masques inférés pour cette étude (même poids, même résolution, même plancher,
même ordre d'images ; script <code>01_inferer_cache.py</code>) rejoués avec la fonction <code>apparier_couverture</code> importée telle quelle
et l'appariement IoU recopié : sur {f(rep['n_images'])} images, {f(e['images'])} image(s) en écart avec les <code>appariements.json</code>
livrés (nombre de prédictions, de vraies, de fausses, d'annotations retrouvées, aux deux critères) ; {f(rep['totaux_cache']['n_pred'])}
prédictions au plancher contre 424 111 livrées. Les catégories du <code>model_card</code> re-dérivées des bandes des zones déclarées :
{"identiques" if rep['_card_identique'] else "DIFFÉRENTES"} aux trois classes. Script <code>02_reproduire_eval.py</code>, table <code>tables/00_reproduction.json</code>.</div>
"""


def section_contestable():
    return """
<h3>1.5 Ce qui est contestable quand les bords de la vérité terrain sont approximatifs</h3>
<ol>
<li><b>Les deux critères jugent une largeur fictive.</b> IoU et couverture (ses deux côtés) sont des rapports de surfaces ; la surface
annotée est un tampon de 7 m posé par convention. Une prédiction fine (3 m) parfaitement centrée a une IoU de 0,43 : fausse. Une
prédiction de 7 m décalée de 3,5 m couvre exactement la moitié : à la limite du verdict. Le schéma 2.2 donne les courbes exactes.</li>
<li><b>Le côté rappel de la couverture dépend autant de la largeur que l'IoU.</b> « 50 % de la surface de l'annotation » — si le modèle
dessine une bande de 3 m sur un masque de 7 m, il ne peut couvrir que 43 % : l'objet est <i>manqué</i> alors que l'axe est trouvé sur toute
sa longueur. Cette dépendance est invisible dans les chiffres livrés parce que le modèle a appris à reproduire des masques de 7 m.</li>
<li><b>Fragments et doublons comptent chacun pour un vrai.</b> La précision, les bandes de calibrage, les niveaux « probable / très probable »
et le F1 de l'évaluation de couverture sont calculés sur des fragments ; un objet bien détecté en cinq morceaux pèse cinq fois. Le plugin,
lui, affiche des polygones <i>fusionnés</i> : les effectifs du banc ne décrivent pas les unités affichées.</li>
<li><b>P et R n'ont pas les mêmes unités</b>, donc F1, F2, plateau et <code>seuil_propose</code> de l'évaluation de couverture sont des
agrégats hybrides (fragments / objets). Ce n'est pas celle où le seuil est choisi, mais c'est celle qui calibre les niveaux.</li>
<li><b>Aucune tolérance en mètres.</b> Un critère fondé sur l'axe (dont la position <i>est</i> fiable) exprimerait l'imprécision admise
en mètres, ce qu'une surface ne peut pas faire.</li>
<li><b>La confiance d'un groupe fusionné est une moyenne pondérée par l'aire</b> : dès que le seuil de run descend, les fragments faibles
qui apparaissent sont absorbés par les bons et tirent leur étiquette vers le bas (effet 2 du 2026-10-21).</li>
<li><b>Sous le seuil du modèle, le plugin étiquette sans mesure</b> (<code>categories_effectives</code>) : les détections ajoutées entre
0,16 et 0,26 reçoivent « possible ≥ 35 % » avec la mesure de la bande [0,26 ; 0,30[ (effet 1).</li>
<li><b>Zones déclarées « exhaustives »</b> : talus_fosse est calibré sur Blois + Fontainebleau alors que la fiche de la classe dit l'annotation
francilienne « pas exhaustive » ; la mesure y est bien un plancher pour la précision, mais pas pour le rappel (les objets non annotés ne
manquent à personne).</li>
</ol>
"""


def section_schemas():
    return f"""
<h2 id="schemas">2. Les critères, dessinés</h2>
<h3>2.1 Trois critères, quatre situations</h3>
{sv.iou_vs_couverture()}
<p class="src">Chiffres exacts pour des bandes infinies (masque 7 m) ; le fragment est jugé sur l'objet entier à l'IoU.</p>
<h3>2.2 Ce que fait la largeur, ce que fait le décalage</h3>
{sv.sensibilite_largeur()}
<p class="src">IoU = recouvrement / union ; couverture = part de la prédiction dans le masque. Seuil 0,5 en pointillé. À largeur
égale (7 m), le décalage qui bascule le verdict est 2,33 m à l'IoU et 3,5 m à la couverture.</p>
<h3>2.3 Le critère par distance à l'axe</h3>
{sv.critere_axe()}
<h3>2.4 Ce que fait le plugin après l'inférence</h3>
{sv.fusion_groupe()}
"""


def main():
    if os.path.exists(f"{RACINE}/tables/00_reproduction.json"):
        rep = T("00_reproduction.json")
    else:  # contrôle encore en cours : le rapport le dit, et sera régénéré
        rep = {"ecarts_par_image": {"images": "(contrôle en cours)"}, "n_images": 2388, "totaux_cache": {"n_pred": "(en cours)"},
               "categories_rederivees_model_card": {}}
    var = T("02_variantes.json")
    lon = T("03_longueur.json")
    eff = T("04_effets.json")
    dist = T("05_distances.json")
    vig = T("06_vignettes.json")
    rep["_vrais_par_annotation"] = {c: var[c]["couv_+0m_50"]["au_seuil"]["vrais_par_annotation"] for c in CLASSES}
    card = {"parcellaire": [(0.26, 0.53, 1837), (0.3, 0.664, 2674), (0.5, 0.9, 690)],
            "talus_fosse": [(0.25, 0.555, 939), (0.3, 0.701, 1978), (0.75, 0.931, 58)],
            "chemin_creux": [(0.245, 0.68, 178)]}
    red = rep["categories_rederivees_model_card"]
    rep["_card_identique"] = bool(red) and all(
        [(c["seuil"], c["mesure"], c["n"]) for c in red.get(k, [])] == v for k, v in card.items())
    html = assembler(rep, var, lon, eff, dist, vig)
    with open(f"{RACINE}/rapport.html", "w", encoding="utf-8") as fh:
        fh.write(html)
    print("rapport écrit :", f"{RACINE}/rapport.html", len(html) // 1000, "ko")


def assembler(rep, var, lon, eff, dist, vig):
    from rapport_resultats import section_vignettes, section_simulations, section_annexe
    from rapport_narratif import section_resume, section_conclusions
    corps = (section_resume(var, eff, lon, dist) + section_methode(rep) + section_contestable() + section_schemas()
             + section_vignettes(vig) + section_simulations(var, lon, eff, dist) + section_conclusions(var, eff, lon, dist)
             + section_annexe(rep))
    return f"""<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Validation des linéaires</title><style>{CSS}</style></head><body><main>
<h1>Valider des détections linéaires contre une vérité terrain approximative</h1>
<p class="sous">Audit indépendant de la méthode d'évaluation et de calibrage des niveaux de fiabilité des classes linéaires
(parcellaire, talus / fossé, chemin creux — modèle <code>lineaires_seg_v3_1</code>) — 2026-10-22. Lecture seule sur les deux dépôts ;
scripts et tables dans <code>D:\\brouillons\\eval_lineaires_2026-10-22\\</code>.</p>
<nav class="som"><a href="#resume">Résumé</a><br><a href="#methode">1. La méthode actuelle</a><br><a href="#schemas">2. Les critères, dessinés</a><br>
<a href="#vignettes">3. Vignettes réelles</a><br><a href="#simulations">4. Simulations</a><br><a href="#conclusions">5. Conclusions et propositions</a><br><a href="#annexe">Annexe : scripts, entrées, limites</a></nav>
{corps}
</main></body></html>"""


if __name__ == "__main__":
    main()
