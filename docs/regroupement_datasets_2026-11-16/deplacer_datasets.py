"""Regroupe les datasets découpés mal placés dans model-training/_datasets/ (décision utilisateur 2026-11-16).
Déplacement par os.rename (même volume G: = déplacement Drive, aucune copie ; échoue plutôt que de copier).
Avant/après : liste (chemin relatif, taille) de chaque dossier + sha1 du split_manifest ; refus si la cible existe.
--recensement seul : liste TOUS les dossiers à split_manifest.yaml du Drive (oublis / doublons), sans rien déplacer."""
import hashlib, json, os, sys
from pathlib import Path

D = Path("G:/Mon Drive/Archeologia/Archeologia_Shared")
CIBLE = D / "model-training/_datasets"
JOURNAL = Path("D:/brouillons/datasets_regroupement_2026-11/journal.json")


def inventaire(d: Path):
    return sorted((str(p.relative_to(d)).replace("\\", "/"), p.stat().st_size) for p in d.rglob("*") if p.is_file() and p.name != "desktop.ini")


def sha1(p: Path):
    return hashlib.sha1(p.read_bytes()).hexdigest() if p.exists() else None


def recensement():
    trouves = {}
    for racine in (D / "model-training", D / "data/zones"):
        for m in racine.rglob("split_manifest.yaml"):
            trouves.setdefault(m.parent.name, []).append(str(m.parent))
    return trouves


tous = recensement()
hors = {n: [c for c in cs if not Path(c).parent.samefile(CIBLE)] for n, cs in tous.items()}
hors = {n: cs for n, cs in hors.items() if cs}
doublons = {n: cs for n, cs in tous.items() if len(cs) > 1}
print(f"recensement : {len(tous)} datasets à split_manifest sur le Drive, {len(hors)} hors de _datasets, {len(doublons)} noms présents plusieurs fois")
for n, cs in sorted(doublons.items()):
    print("  DOUBLON", n, cs)
if "--recensement" in sys.argv:
    for n, cs in sorted(hors.items()):
        print("  hors _datasets :", cs[0])
    sys.exit(0)
if doublons:
    sys.exit("refus : des doublons de noms existent, à examiner avant tout déplacement")

journal = []
for n, (src,) in sorted(hors.items()):
    src = Path(src); dst = CIBLE / n
    if dst.exists():
        sys.exit(f"refus : {dst} existe déjà")
    avant, s_avant = inventaire(src), sha1(src / "split_manifest.yaml")
    os.rename(src, dst)
    apres, s_apres = inventaire(dst), sha1(dst / "split_manifest.yaml")
    ok = avant == apres and s_avant == s_apres and not src.exists()
    journal.append({"dataset": n, "de": str(src), "vers": str(dst), "fichiers": len(avant), "octets": sum(t for _, t in avant),
                    "split_manifest_sha1": s_avant, "identique": ok})
    print(f"{'OK ' if ok else 'ÉCART'} {n:45s} {len(avant):6d} fichiers {sum(t for _, t in avant) / 2**30:6.2f} Gio  <- {src.parent}")
    if not ok:
        sys.exit("ARRÊT : écart après déplacement")
JOURNAL.write_text(json.dumps(journal, indent=1, ensure_ascii=False), encoding="utf-8")
print(f"{len(journal)} déplacés, tous identiques ; journal {JOURNAL}")
