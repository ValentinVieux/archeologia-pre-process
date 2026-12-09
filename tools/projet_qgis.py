"""Écrit un projet QGIS (.qgs) prêt à ouvrir pour un jugement humain (règle utilisateur 2026-11-16 : toujours
un projet .qgs, les dalles regroupées en UNE couche).

Usage (Python de QGIS, PAS le venv) :
    C:\\OSGeo4W\\bin\\python-qgis.bat tools\\projet_qgis.py <sortie.qgs>
        [--dalles <nom>=<dossier|glob> ...]        # dalles raster -> UN VRT (gdalbuildvrt) à côté du projet
        [--raster <nom>=<fichier> ...]             # raster/VRT déjà fait
        [--vecteur <nom>=<gpkg>:<couche>[@<champ étiquette>][#<champ catégorie>][!<valeur>] ...]  # !valeur = couche simple à la couleur de cette catégorie (même couleur partout dans le projet)
              # points = petit point plein à liseré blanc (choix utilisateur 2026-11-16, pas de cercles creux),
              # lignes/polygones = contour rouge ; #champ = une couleur par valeur (légende par catégorie)
        [--ligne <nom>=<gpkg>:<couche> ...]         # trait jaune épais (limites, axes)

Ordre d'affichage : vecteurs au-dessus, rasters en dessous, regroupés dans le groupe « Indices » à cocher un seul à la
fois (groupe mutuellement exclusif ; le premier --dalles/--raster est en haut et coché).
Chemins enregistrés RELATIFS au projet. Refus si le .qgs existe. Le VRT est vérifié : nb de sources =
nb de dalles (gdalbuildvrt saute en silence les dalles incompatibles, cf. CLAUDE.md § Rasters externes).
"""
import argparse
import glob
import shutil
import subprocess
import sys
from pathlib import Path

from qgis.core import (Qgis, QgsApplication, QgsCategorizedSymbolRenderer, QgsFillSymbol, QgsLineSymbol,
                       QgsMarkerSymbol, QgsPalLayerSettings, QgsProject, QgsRasterLayer, QgsRendererCategory,
                       QgsSingleSymbolRenderer, QgsVectorLayer, QgsVectorLayerSimpleLabeling)

# palette des catégories : valeurs connues d'abord, puis couleurs distinctes dans l'ordre
PALETTE = {"halde": "240,140,30", "pinge": "40,110,220", "entree_galerie": "150,60,190", "tranchee_verhau": "40,160,70",
           "puits": "120,70,30", "autre": "150,150,150", "tumulus": "255,140,0", "motte": "0,190,200"}
SUITE = ["255,220,0", "0,190,200", "200,60,130", "90,90,220", "120,180,40", "255,120,120", "60,60,60"]  # jamais le rouge : réservé aux couches simples


_attribuees = {}


def couleur_de(valeur: str) -> str:
    """Couleur d'une valeur, LA MÊME dans tout le projet (catégories d'une couche, couches simples marquées !valeur) :
    palette connue, sinon couleurs de SUITE dans l'ordre de première rencontre."""
    if valeur in PALETTE:
        return PALETTE[valeur]
    return _attribuees.setdefault(valeur, SUITE[len(_attribuees) % len(SUITE)])


def symbole(geom, couleur):
    if geom == Qgis.GeometryType.Point:
        return QgsMarkerSymbol.createSimple({"name": "circle", "color": couleur, "outline_color": "255,255,255",
                                             "outline_width": "0.25", "size": "2.2"})
    if geom == Qgis.GeometryType.Line:
        return QgsLineSymbol.createSimple({"line_color": couleur, "line_width": "0.6"})
    return QgsFillSymbol.createSimple({"color": "0,0,0,0", "outline_color": couleur, "outline_width": "0.6"})


def paire(s: str):
    nom, _, val = s.partition("=")
    if not val:
        sys.exit(f"attendu nom=valeur : {s}")
    return nom, val


def vrt(nom: str, motif: str, dossier: Path) -> Path:
    p = Path(motif)
    fichiers = sorted(glob.glob(str(p / "*.tif"))) if p.is_dir() else sorted(glob.glob(motif))
    if not fichiers:
        sys.exit(f"aucune dalle pour {nom} : {motif}")
    liste = dossier / f"{nom}_dalles.txt"
    liste.write_text("\n".join(fichiers), encoding="utf-8")
    sortie = dossier / f"{nom}.vrt"
    exe = shutil.which("gdalbuildvrt") or r"C:\OSGeo4W\bin\gdalbuildvrt.exe"
    r = subprocess.run([exe, "-overwrite", "-input_file_list", str(liste), str(sortie)], capture_output=True, text=True)
    if r.returncode or "Skipping" in r.stdout + r.stderr:
        sys.exit(f"gdalbuildvrt {nom} : {r.stdout}{r.stderr}")
    texte = sortie.read_text(encoding="utf-8")
    bandes = max(1, texte.count("<VRTRasterBand"))  # une source par dalle ET par bande (MSTP, CVAT : 3 bandes)
    n = texte.count("<SourceFilename") // bandes
    assert n * bandes == texte.count("<SourceFilename") and n == len(fichiers), f"VRT {nom} : {n} sources pour {len(fichiers)} dalles"
    liste.unlink()
    print(f"{nom}.vrt : {n} dalles")
    return sortie


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sortie", type=Path)
    ap.add_argument("--dalles", action="append", default=[])
    ap.add_argument("--raster", action="append", default=[])
    ap.add_argument("--vecteur", action="append", default=[])
    ap.add_argument("--ligne", action="append", default=[])
    a = ap.parse_args()
    if a.sortie.exists():
        sys.exit(f"refus : {a.sortie} existe")
    a.sortie.parent.mkdir(parents=True, exist_ok=True)

    qgs = QgsApplication([], False); qgs.initQgis()
    pr = QgsProject.instance()
    pr.setCrs(__import__("qgis.core", fromlist=["QgsCoordinateReferenceSystem"]).QgsCoordinateReferenceSystem("EPSG:2154"))
    rasters = [(n, vrt(n, m, a.sortie.parent)) for n, m in map(paire, a.dalles)] + [(n, Path(f)) for n, f in map(paire, a.raster)]
    couches = []
    for nom, val in map(paire, a.vecteur):
        val, _, comme = val.partition("!")  # !valeur : couche simple à la couleur de cette valeur
        val, _, categorie = val.partition("#")
        src, _, etiq = val.partition("@")
        gpkg, _, couche = src.rpartition(":")
        v = QgsVectorLayer(f"{gpkg}|layername={couche}", nom, "ogr")
        assert v.isValid(), f"couche invalide : {src}"
        # style selon la géométrie (un symbole de polygone n'affiche RIEN sur des points : vu au rendu 2026-11-16)
        g = v.geometryType()
        if categorie:
            assert categorie in v.fields().names(), f"champ de catégorie absent : {categorie}"
            valeurs = sorted({str(x) for x in v.uniqueValues(v.fields().indexOf(categorie))})
            cats = [QgsRendererCategory(val_, symbole(g, couleur_de(val_)),
                                        f"{val_} ({sum(1 for f in v.getFeatures() if str(f[categorie]) == val_)})")
                    for val_ in valeurs]
            # catégorie « toutes les autres valeurs » (valeur vide) : une entité DESSINÉE pendant la revue, champ de
            # catégorie vide, resterait invisible sinon (vécu 2026-11-24 : ajout « disparu » à l'enregistrement)
            cats.append(QgsRendererCategory("", symbole(g, "255,255,255"), "autres / ajouts (champ vide)"))
            v.setRenderer(QgsCategorizedSymbolRenderer(categorie, cats))
        else:
            v.setRenderer(QgsSingleSymbolRenderer(symbole(g, couleur_de(comme) if comme else "230,30,30")))
        if etiq:
            s = QgsPalLayerSettings(); s.fieldName = etiq; s.isExpression = not v.fields().names().count(etiq)
            f = s.format(); p = f.font(); p.setFamily("Arial"); f.setFont(p); s.setFormat(f)  # hors écran la police par défaut est Helvetica, absente de Windows (avertissement à chaque ouverture)
            v.setLabeling(QgsVectorLayerSimpleLabeling(s)); v.setLabelsEnabled(True)
        couches.append(v)
    for nom, val in map(paire, a.ligne):
        gpkg, _, couche = val.rpartition(":")
        v = QgsVectorLayer(f"{gpkg}|layername={couche}", nom, "ogr")
        assert v.isValid(), f"couche invalide : {val}"
        v.setRenderer(QgsSingleSymbolRenderer(QgsLineSymbol.createSimple({"line_color": "255,210,0", "line_width": "0.8"})))
        couches.append(v)
    rcouches = []
    for nom, f in rasters:
        r = QgsRasterLayer(str(f), nom)
        assert r.isValid(), f"raster invalide : {f}"
        rcouches.append(r)
    # chaque ajout passe AU-DESSUS des précédents : vecteurs en haut ; rasters dans le groupe « Indices » en bas,
    # MUTUELLEMENT EXCLUSIF (règle utilisateur 2026-11-18 : un seul indice coché à la fois, le premier --dalles/--raster)
    for c in couches:
        pr.addMapLayer(c)
    if rcouches:
        groupe = pr.layerTreeRoot().addGroup("Indices")
        for r in rcouches:
            pr.addMapLayer(r, False)
            groupe.addLayer(r)
        groupe.setIsMutuallyExclusive(True, 0)
    ordre = [n.name() for n in pr.layerTreeRoot().findLayers()]
    attendu = [c.name() for c in reversed(couches)] + [r.name() for r in rcouches]
    assert ordre == attendu, f"ordre inattendu : {ordre}"
    coches = [n.name() for n in pr.layerTreeRoot().findLayers() if n.itemVisibilityChecked() and n.layer() in rcouches]
    assert len(coches) == min(1, len(rcouches)), f"indices cochés : {coches}"
    couches = rcouches + couches
    pr.setFilePathStorage = None
    pr.writeEntry("Paths", "/Absolute", False)  # chemins relatifs au projet
    assert pr.write(str(a.sortie)), "écriture du projet impossible"
    print(f"projet : {a.sortie} ({len(couches)} couches)")
    qgs.exitQgis()


if __name__ == "__main__":
    main()
