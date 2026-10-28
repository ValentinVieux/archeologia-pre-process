"""Schémas SVG des critères d'appariement, dessinés à la main (chiffres géométriques exacts
pour des bandes infinies : masque de largeur 7 m, prédiction de largeur w décalée de d)."""

JAUNE, BLEU, ROUGE, GRIS, VERT = "#eda100", "#2a78d6", "#e34948", "#8a8984", "#1baf7a"
ECH = 9  # px par mètre


def _bande(x, y, long, larg, coul, op=0.35, dash=""):
    return (f'<rect x="{x}" y="{y - larg / 2:.1f}" width="{long}" height="{larg:.1f}" fill="{coul}" '
            f'fill-opacity="{op}" stroke="{coul}" stroke-width="1.5" {dash}/>')


def _axe(x, y, long, coul=JAUNE):
    return f'<line x1="{x}" y1="{y}" x2="{x + long}" y2="{y}" stroke="{coul}" stroke-width="1.2" stroke-dasharray="4 3"/>'


def _txt(x, y, s, taille=11, coul="#0b0b0b", anc="start", gras=False):
    return (f'<text x="{x}" y="{y}" font-size="{taille}" fill="{coul}" text-anchor="{anc}" '
            f'font-family="system-ui, sans-serif"{" font-weight=600" if gras else ""}>{s}</text>')


def iou_vs_couverture():
    """Trois situations, trois verdicts : IoU, couverture, distance à l'axe."""
    larg_gt = 7 * ECH
    cas = [  # (titre, largeur pred m, décalage m, longueur fraction)
        ("prédiction fine (3 m), bien centrée", 3, 0, 1.0),
        ("même largeur, décalée de 3 m", 7, 3, 1.0),
        ("fragment : moitié de la longueur", 7, 0, 0.5),
        ("prédiction large (14 m), centrée", 14, 0, 1.0),
    ]
    pas = 150
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 {len(cas) * pas + 60}" width="100%" '
           f'style="max-width:960px;font-family:system-ui,sans-serif">']
    out.append(_txt(10, 18, "Masque annoté (jaune, 7 m de large, axe en pointillé) et prédiction (bleu) — verdict de chaque critère", 12, gras=True))
    for n, (titre, w, d, lf) in enumerate(cas):
        y = 100 + n * pas
        x0, long = 20, 300
        out.append(_bande(x0, y, long, larg_gt, JAUNE, 0.30))
        out.append(_axe(x0, y, long))
        yp = y + d * ECH
        out.append(_bande(x0 if lf == 1 else x0 + long * (1 - lf) / 2, yp, long * lf, w * ECH, BLEU, 0.30))
        haut = max(larg_gt / 2, w * ECH / 2 - d * ECH)   # bord supérieur le plus haut des deux bandes
        out.append(_txt(x0, y - haut - 8, titre, 11, gras=True))
        # calculs exacts pour des bandes infinies (fragment : l'IoU se calcule sur l'objet entier)
        inter = max(0.0, min(7 / 2, d + w / 2) - max(-7 / 2, d - w / 2)) * lf
        union = 7 + w * lf - inter
        iou = inter / union
        cov = inter / (w * lf)             # part de la prédiction dans le masque
        cov_gt = inter / 7                 # part du masque couverte
        axe = 100 if d <= 5 else 0
        verdict = lambda v, s: (f'<tspan fill="{VERT}" font-weight="600">vraie</tspan>' if v >= s
                                else f'<tspan fill="{ROUGE}" font-weight="600">fausse</tspan>')
        xt = 350
        out.append(_txt(xt, y - 22, f"IoU = {iou:.2f} → " + verdict(iou, 0.5) + " (seuil 0,5)", 11.5))
        out.append(_txt(xt, y - 2, f"couverture de la prédiction = {cov:.2f} → " + verdict(cov, 0.5)
                        + f" ; masque couvert à {cov_gt:.2f} → {'retrouvé' if cov_gt >= 0.5 else 'manqué'}", 11.5))
        out.append(_txt(xt, y + 18, f"distance à l'axe = {d} m → " + ("vraie" if d <= 5 else "fausse")
                        + " à 5 m de tolérance, quelle que soit la largeur", 11.5))
        if n == 1:
            out.append(_txt(xt, y + 38, "les bords du masque décident, pas la position de l'axe", 10.5, GRIS))
        if n == 2:
            out.append(_txt(xt, y + 38, "deux fragments = deux « vraies » à la couverture, zéro à l'IoU", 10.5, GRIS))
        if n == 3:
            out.append(_txt(xt, y + 38, "la largeur annotée (7 m, fixe) n'est pas mesurée : ce verdict ne dit rien de l'objet", 10.5, GRIS))
    out.append("</svg>")
    return "\n".join(out)


def sensibilite_largeur():
    """Courbes exactes IoU et couverture en fonction de la largeur de la prédiction (centrée)
    et du décalage (même largeur), masque de 7 m."""
    W, H, m = 460, 230, 44
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {2 * W} {H + 20}" width="100%" style="max-width:920px;font-family:system-ui,sans-serif">']

    def panneau(ox, titre, xs, f_iou, f_cov, xlab, xmax):
        out.append(_txt(ox + m, 16, titre, 11.5, gras=True))
        # axes
        out.append(f'<line x1="{ox + m}" y1="{H - m}" x2="{ox + W - 10}" y2="{H - m}" stroke="#b8b7b1"/>')
        out.append(f'<line x1="{ox + m}" y1="{H - m}" x2="{ox + m}" y2="{30}" stroke="#b8b7b1"/>')
        sx = lambda v: ox + m + (v / xmax) * (W - m - 10)
        sy = lambda v: H - m - v * (H - m - 30)
        out.append(f'<line x1="{ox + m}" y1="{sy(0.5):.1f}" x2="{ox + W - 10}" y2="{sy(0.5):.1f}" stroke="{GRIS}" stroke-dasharray="3 3"/>')
        out.append(_txt(ox + W - 12, sy(0.5) - 4, "seuil 0,5", 9.5, GRIS, "end"))
        for coul, f, nom, dy in ((BLEU, f_iou, "IoU", 14), ("#eb6834", f_cov, "couverture", -6)):
            pts = " ".join(f"{sx(x):.1f},{sy(f(x)):.1f}" for x in xs)
            out.append(f'<polyline points="{pts}" fill="none" stroke="{coul}" stroke-width="2"/>')
            xl = xs[len(xs) * 2 // 3]
            out.append(_txt(sx(xl), sy(f(xl)) + dy, nom, 10, coul, "middle"))
        for v in (0, 0.5, 1):
            out.append(_txt(ox + m - 4, sy(v) + 4, f"{v:g}".replace(".", ","), 9.5, GRIS, "end"))
        for x in range(0, int(xmax) + 1, 2 if xmax <= 10 else 4):
            out.append(_txt(sx(x), H - m + 14, str(x), 9.5, GRIS, "middle"))
        out.append(_txt(ox + (W + m) / 2, H - 4, xlab, 10, GRIS, "middle"))

    # largeur de la prédiction w (centrée) : inter = min(7, w)
    xs = [x / 2 for x in range(1, 41)]
    panneau(0, "Prédiction centrée, de largeur w (masque de 7 m)", xs,
            lambda w: min(7, w) / (7 + w - min(7, w)), lambda w: min(7, w) / w, "largeur de la prédiction (m)", 20)
    # décalage d, même largeur 7
    xs = [x / 2 for x in range(0, 15)]
    panneau(W, "Prédiction de 7 m décalée de d", xs,
            lambda d: max(0, 7 - d) / (7 + d), lambda d: max(0, 7 - d) / 7, "décalage latéral (m)", 7)
    out.append("</svg>")
    return "\n".join(out)


def critere_axe():
    """Le critère par distance à l'axe : corridor de tolérance, squelettes."""
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 200" width="100%" style="max-width:960px;font-family:system-ui,sans-serif">']
    out.append(_txt(10, 18, "Critère par distance à l'axe : on compare des lignes, pas des surfaces", 12, gras=True))
    y = 100
    # corridor de tolérance t autour de l'axe annoté
    out.append(_bande(20, y, 420, 2 * 5 * ECH, JAUNE, 0.12, 'stroke-dasharray="5 4"'))
    out.append(_axe(20, y, 420))
    out.append(_txt(24, y - 5 * ECH - 6, "corridor de tolérance t = 5 m de part et d'autre de l'axe annoté", 10.5, GRIS))
    # squelette prédit : décalé de 3 m sur la première moitié, puis à 8 m
    out.append(f'<polyline points="30,{y + 3 * ECH} 230,{y + 3 * ECH}" fill="none" stroke="{BLEU}" stroke-width="2.5"/>')
    out.append(f'<polyline points="250,{y + 3 * ECH} 300,{y + 8 * ECH} 430,{y + 8 * ECH}" fill="none" stroke="{ROUGE}" stroke-width="2.5"/>')
    out.append(_txt(30, y + 3 * ECH + 16, "squelette prédit à 3 m : dans le corridor", 10.5, BLEU))
    out.append(_txt(300, y + 8 * ECH + 16, "à 8 m : hors corridor", 10.5, ROUGE))
    out.append(_txt(470, 60, "prédiction vraie si ≥ 50 % de la longueur de son squelette est à ≤ t m d'un axe annoté", 11.5))
    out.append(_txt(470, 82, "annotation retrouvée si ≥ 50 % de la longueur de son axe est à ≤ t m d'un squelette prédit", 11.5))
    out.append(_txt(470, 104, "rappel en longueur = longueur d'axe annoté couverte / longueur totale annotée", 11.5))
    out.append(_txt(470, 126, "ni la largeur du masque ni celle de la prédiction n'entrent dans le verdict ;", 11.5, GRIS))
    out.append(_txt(470, 144, "seul t (en mètres) traduit l'imprécision admise sur la position de l'axe.", 11.5, GRIS))
    out.append("</svg>")
    return "\n".join(out)


def fusion_groupe():
    """Ce que fait le plugin : fragments fusionnés, confiance moyennée."""
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 190" width="100%" style="max-width:960px;font-family:system-ui,sans-serif">']
    out.append(_txt(10, 18, "Fusion du plugin : fragments de même classe à ≤ 0,5 m → un polygone, confiance = moyenne pondérée par l'aire", 12, gras=True))
    y = 90
    out.append(_bande(20, y, 440, 7 * ECH, JAUNE, 0.25))
    out.append(_axe(20, y, 440))
    frags = [(24, 150, 0.62), (178, 70, 0.17), (252, 120, 0.19), (376, 80, 0.21)]
    for x, l, c in frags:
        out.append(_bande(x, y, l, 5 * ECH, BLEU, 0.35))
        out.append(_txt(x + l / 2, y + 4, f"{c:.2f}".replace(".", ","), 10.5, "#0b0b0b", "middle", True))
    aires = [l * 5 for _, l, _ in frags]
    moy = sum(a * c for a, (_, _, c) in zip(aires, frags)) / sum(aires)
    out.append(_txt(480, 62, f"quatre fragments : 0,62 · 0,17 · 0,19 · 0,21 (seuil de run 0,16)", 11.5))
    out.append(_txt(480, 84, f"un seul polygone après fusion, confiance moyenne pondérée = {moy:.2f}".replace(".", ","), 11.5, gras=True))
    out.append(_txt(480, 106, "→ affiché « possible » alors que le fragment de 0,62 serait « très probable »", 11.5, ROUGE))
    out.append(_txt(480, 128, "max = 0,62 · médiane = 0,20 · moyenne pondérée = " + f"{moy:.2f}".replace(".", ","), 11, GRIS))
    out.append(_txt(480, 150, "au seuil 0,26 les trois petits fragments n'existaient pas : le même objet était « très probable »", 11, GRIS))
    out.append("</svg>")
    return "\n".join(out)
