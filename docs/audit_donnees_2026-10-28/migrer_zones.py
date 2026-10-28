"""Migration data_regions_v2 -> zones / data_regions -> _backup_data_regions_2025 (plan du 2026-10-28).

Pilotée par plan_migration.json (actions `copier_vers_zones`). Idempotente : chaque étape saute ce qui
est déjà fait. Jamais de suppression ici (la purge est une étape séparée, décision humaine).

  python migrer_zones.py fraicheur            # étape 0 : v1 et sources D: inchangés depuis le plan ?
  python migrer_zones.py renommer [--go]      # étape 1 : les deux renommages sur le Drive
  python migrer_zones.py deplacer [--go] [--test]   # étape 2 : v1 -> zones, déplacement interne Drive
  python migrer_zones.py copier [--go]        # étape 3 : sources D: -> Drive / dépôt
  python migrer_zones.py verifier             # étape 4 : tailles, sha1 des copies, v1 vidé de ses sources
  python migrer_zones.py purge_liste          # ce qui reste dans le backup (liste pour la décision humaine)
  python migrer_zones.py purger [--go]        # étape 5 : suppression (corbeille Drive) après confirmation humaine

Journal : D:/brouillons/migration_zones_2026-10-28/journal.jsonl (chemins complets, non commité).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT_G = "G:/Mon Drive/Archeologia/Archeologia_Shared"
V1_OLD = f"{ROOT_G}/data/data_regions"
V2_OLD = f"{ROOT_G}/data/data_regions_v2"
ZONES = f"{ROOT_G}/data/zones"
BACKUP = f"{ROOT_G}/data/_backup_data_regions_2025"
MT = f"{ROOT_G}/model-training"
REPO = "C:/projets/Archeologia/training-models"
BROUILLON = Path("D:/brouillons/migration_zones_2026-10-28")
# le plan (et completude_zones.md) portent des noms de personnes dans les chemins v1 : hors dépôt
PLAN = str(BROUILLON / "plan_migration.json")
JOURNAL = BROUILLON / "journal.jsonl"
ETAT = BROUILLON / "etat.json"  # sha1 des sources copiées depuis D:
JUNK = {"desktop.ini", "thumbs.db"}
BUF = 16 * 1024 * 1024


def log(etape: str, **kw) -> None:
    BROUILLON.mkdir(parents=True, exist_ok=True)
    rec = {"t": datetime.now().isoformat(timespec="seconds"), "etape": etape, **kw}
    with JOURNAL.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def plan() -> dict:
    return json.load(open(PLAN, encoding="utf-8"))


def v1_actuel() -> str:
    """Racine actuelle de l'ancien v1 (avant ou après renommage)."""
    return BACKUP if os.path.isdir(BACKUP) else V1_OLD


def zones_actuel() -> str:
    return ZONES if os.path.isdir(ZONES) else V2_OLD


def src_actuel(p: str) -> str:
    """Chemin du plan -> chemin courant (les racines ont pu être renommées)."""
    if p.startswith(V1_OLD + "/"):
        return v1_actuel() + p[len(V1_OLD):]
    if p.startswith(V2_OLD + "/"):
        return zones_actuel() + p[len(V2_OLD):]
    return p


def sha1(p: str, partiel: bool = False) -> str:
    h = hashlib.sha1()
    with open(p, "rb") as f:
        if partiel:
            h.update(f.read(BUF))
            f.seek(-min(BUF, os.path.getsize(p)), 2)
            h.update(f.read(BUF))
        else:
            for b in iter(lambda: f.read(BUF), b""):
                h.update(b)
    return h.hexdigest()


def destinations(action: dict) -> list[tuple[str, str, int]]:
    """[(source courante, destination absolue, octets)] pour une action copier_vers_zones."""
    d: str = action["destination"]
    aid: str = action["id"]
    prefix: str = action.get("source_prefixe") or ""
    files = action["fichiers"]
    out = []
    for f in files:
        src, size = f[0], f[1]
        name = os.path.basename(src)
        rel = src[len(prefix) + 1:] if (prefix and src.startswith(prefix + "/")) else name
        if aid.startswith("vi:indices/slrm") or aid.startswith("vi:indices/cvat"):
            # slrm_<site>.tif -> zones/irlande/ie_<site>/raw/MNT/ (indices à plat, convention raw/MNT)
            site = name.split("_", 1)[1].split(".tif")[0]
            if not os.path.isdir(f"{zones_actuel()}/irlande/ie_{site}"):
                print(f"IGNORÉ (pas une zone) : {src}")
                continue
            dst = f"{ZONES}/irlande/ie_{site}/raw/MNT/{name}"
        elif aid.startswith("v1:Île-de-France/data_Fontainebleau/"):
            # PDF -> raw/docs/, sidecars SHP -> à côté de leurs frères dans raw/
            base = f"{ZONES}/ile_de_france/77_fontainebleau/raw/"
            dst = base + ("docs/" + name if name.lower().endswith(".pdf") else rel)
        elif aid.startswith("v1:Île-de-France/data_Saint-Germain_Marly/"):
            # on garde le nom d'origine du dossier (02_MNT_v1) à côté de 02_MNT_v2 déjà en zones
            dst = f"{ZONES}/ile_de_france/78_saint_germain_marly/raw/MNT/" + rel
        elif d.startswith("zones/"):
            base = f"{ROOT_G}/data/" + d
            dst = base + rel if d.endswith("/") else base
        elif d.startswith("model-training/"):
            dst = f"{ROOT_G}/" + d + rel
        elif d.startswith("G:/"):
            dst = d.split(" (")[0].rstrip("/") + "/" + rel
        elif d.startswith("dépôt"):
            if "/cache/" in src.replace("\\", "/"):
                continue
            dst = f"{REPO}/docs/eval_lineaires_2026-10-22/" + rel
        else:
            raise ValueError(f"destination inconnue pour {aid}: {d}")
        out.append((src_actuel(src), dst, size))
    return out


def copier_actions(p: dict, origine: str) -> list[dict]:
    """origine = 'v1' (déplacement interne Drive) ou 'D' (copie depuis le disque)."""
    acts = [a for a in p["actions"] if a["action"] == "copier_vers_zones"]
    if origine == "v1":
        return [a for a in acts if a["id"].startswith("v1:")]
    return [a for a in acts if not a["id"].startswith("v1:")]


# ---------------------------------------------------------------- étapes

def fraicheur(p: dict) -> int:
    """v1 et sources D: identiques aux listes du plan ? (nom + taille)"""
    root = v1_actuel()
    print(f"v1 actuel : {root}")
    # le plan ne liste en entier que les fichiers des groupes à déplacer : on compare
    # (1) ces fichiers un par un, (2) les totaux fichiers/octets par livraison pour tout le reste
    plan_v1 = {}
    plan_liv = {}
    for a in p["actions"]:
        if a["id"].startswith("v1:"):
            liv = "/".join(a["id"][3:].rsplit(":", 1)[0].split("/")[:2])
            t_ = plan_liv.setdefault(liv, [0, 0])
            t_[0] += a["n_fichiers"]
            t_[1] += a["octets"]
            if a["action"] == "copier_vers_zones":
                for f in a["fichiers"]:
                    plan_v1[f[0][len(V1_OLD) + 1:]] = f[1]
    disque = {}
    disque_liv = {}
    t = time.time()
    for dp, dn, fn in os.walk(root):
        for n in fn:
            if n.lower() in JUNK:
                continue
            full = os.path.join(dp, n).replace("\\", "/")
            rel = full[len(root) + 1:]
            size = os.path.getsize(full)
            disque[rel] = size
            t_ = disque_liv.setdefault("/".join(rel.split("/")[:2]), [0, 0])
            t_[0] += 1
            t_[1] += size
    print(f"parcours v1 : {len(disque)} fichiers en {time.time() - t:.0f} s ; plan : {sum(v[0] for v in plan_liv.values())}")
    nouveaux = sorted(f"{k} disque={disque_liv[k]} plan={plan_liv.get(k)}" for k in set(disque_liv) | set(plan_liv)
                      if disque_liv.get(k) != plan_liv.get(k))
    disparus = sorted(k for k in plan_v1 if k not in disque)
    tailles = sorted(k for k in plan_v1 if k in disque and disque[k] != plan_v1[k])
    for nom, lst in (("LIVRAISONS DONT LE TOTAL A CHANGÉ", nouveaux), ("FICHIERS À DÉPLACER DISPARUS", disparus),
                     ("FICHIERS À DÉPLACER DE TAILLE DIFFÉRENTE", tailles)):
        print(f"  {nom} : {len(lst)}")
        for k in lst[:20]:
            print("    ", k)
    # sources D:
    manquants = []
    for a in copier_actions(p, "D"):
        for src, dst, size in destinations(a):
            if not os.path.isfile(src) or os.path.getsize(src) != size:
                manquants.append((a["id"], src, size))
    print(f"  sources D: manquantes ou de taille différente : {len(manquants)}")
    for m in manquants[:20]:
        print("    ", m)
    ok = not (nouveaux or disparus or tailles or manquants)
    print("VERDICT :", "FRAIS" if ok else "À REVOIR")
    log("fraicheur", nouveaux=nouveaux, disparus=disparus, tailles=tailles, manquants=manquants, verdict=ok)
    return 0 if ok else 2


def renommer(p: dict, go: bool) -> int:
    for old, new in ((V2_OLD, ZONES), (V1_OLD, BACKUP)):
        if os.path.isdir(new) and not os.path.isdir(old):
            print(f"déjà fait : {new}")
            continue
        if os.path.isdir(new):
            print(f"REFUS : {new} existe déjà et {old} aussi")
            return 2
        if not os.path.isdir(old):
            print(f"REFUS : {old} introuvable")
            return 2
        print(f"{'RENOMME' if go else 'dry-run'} : {old} -> {new}")
        if go:
            t = time.time()
            os.rename(old, new)
            print(f"  fait en {time.time() - t:.1f} s")
            log("renommer", old=old, new=new, s=round(time.time() - t, 1))
    return 0


def deplacer(p: dict, go: bool, test: bool, prefixe_id: str = "") -> int:
    """v1 -> zones : os.rename sur le même volume DriveFS = déplacement serveur."""
    acts = [a for a in copier_actions(p, "v1") if a["id"].startswith(prefixe_id)]
    if os.path.isdir(V1_OLD) and not os.path.isdir(BACKUP):
        print("ATTENTION : renommage pas encore fait, on déplace depuis", V1_OLD)
    n_fait = n_skip = n_err = 0
    octets = 0
    t0 = time.time()
    for a in acts:
        for src, dst, size in destinations(a):
            if os.path.isfile(dst) and os.path.getsize(dst) == size:
                n_skip += 1
                continue
            if not os.path.isfile(src):
                print("ERREUR source absente :", src)
                n_err += 1
                continue
            if os.path.exists(dst):
                print("ERREUR destination existe avec une autre taille :", dst)
                n_err += 1
                continue
            if not go:
                print(f"dry-run : {src}\n       -> {dst}")
                n_fait += 1
                octets += size
                continue
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            t = time.time()
            os.rename(src, dst)
            dt = time.time() - t
            ok = os.path.isfile(dst) and os.path.getsize(dst) == size and not os.path.exists(src)
            log("deplacer", id=a["id"], src=src, dst=dst, octets=size, s=round(dt, 2), ok=ok)
            n_fait += 1
            octets += size
            if test:
                print(f"TEST : {size} octets déplacés en {dt:.2f} s ; ok={ok}\n  {src}\n  -> {dst}")
                return 0 if ok else 2
            if n_fait % 50 == 0:
                print(f"  {n_fait} déplacés, {octets / 2**30:.2f} Gio, {time.time() - t0:.0f} s")
    print(f"déplacés : {n_fait} ({octets / 2**30:.2f} Gio) ; déjà en place : {n_skip} ; erreurs : {n_err} ; {time.time() - t0:.0f} s")
    return 2 if n_err else 0


def copier(p: dict, go: bool) -> int:
    acts = copier_actions(p, "D")
    etat = json.load(open(ETAT, encoding="utf-8")) if ETAT.exists() else {}
    n_fait = n_skip = n_err = 0
    octets = 0
    t0 = time.time()
    for a in acts:
        for src, dst, size in destinations(a):
            if os.path.isfile(dst) and os.path.getsize(dst) == size and dst in etat:
                n_skip += 1
                continue
            if not os.path.isfile(src):
                print("ERREUR source absente :", src)
                n_err += 1
                continue
            if not go:
                print(f"dry-run : {src}\n       -> {dst}")
                n_fait += 1
                octets += size
                continue
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            t = time.time()
            shutil.copyfile(src, dst)
            shutil.copystat(src, dst)
            h = sha1(src)
            etat[dst] = {"src": src, "sha1": h, "octets": size}
            json.dump(etat, open(ETAT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            log("copier", id=a["id"], src=src, dst=dst, octets=size, sha1=h, s=round(time.time() - t, 2))
            n_fait += 1
            octets += size
    print(f"copiés : {n_fait} ({octets / 2**30:.2f} Gio) ; déjà faits : {n_skip} ; erreurs : {n_err} ; {time.time() - t0:.0f} s")
    return 2 if n_err else 0


def verifier(p: dict) -> int:
    pb = []
    # 1. déplacements : destination présente à la bonne taille, source partie
    n = 0
    for a in copier_actions(p, "v1"):
        for src, dst, size in destinations(a):
            n += 1
            if not (os.path.isfile(dst) and os.path.getsize(dst) == size):
                pb.append(("DEST_MANQUANTE", dst, size))
            if os.path.exists(src):
                pb.append(("SOURCE_ENCORE_LA", src, size))
    print(f"déplacements vérifiés : {n} fichiers, {len(pb)} problèmes")
    # 2. copies D: : sha1 relu depuis la destination
    etat = json.load(open(ETAT, encoding="utf-8")) if ETAT.exists() else {}
    n2 = 0
    t = time.time()
    for a in copier_actions(p, "D"):
        for src, dst, size in destinations(a):
            n2 += 1
            if dst not in etat:
                pb.append(("COPIE_NON_JOURNALISEE", dst, size))
                continue
            if not os.path.isfile(dst) or os.path.getsize(dst) != size:
                pb.append(("COPIE_TAILLE", dst, size))
                continue
            if sha1(dst) != etat[dst]["sha1"]:
                pb.append(("COPIE_SHA1", dst, size))
    print(f"copies vérifiées par sha1 relu : {n2} fichiers en {time.time() - t:.0f} s")
    # 3. plus aucun fichier « à déplacer » dans le backup
    root = v1_actuel()
    a_deplacer = {src_actuel(f[0]) for a in copier_actions(p, "v1") for f in a["fichiers"]}
    restes = [x for x in a_deplacer if os.path.exists(x)]
    print(f"fichiers du plan encore dans {root} : {len(restes)}")
    for x in restes[:10]:
        print("   ", x)
    for x in pb[:30]:
        print("   ", x)
    print("VERDICT :", "CONFORME" if not pb and not restes else "NON CONFORME")
    log("verifier", problemes=pb, restes=restes, conforme=not pb and not restes)
    return 0 if not pb and not restes else 2


def purge_liste(p: dict) -> int:
    """Ce qui reste dans le backup : jumeau (nom, taille) dans zones -> deja_en_zones ; sinon dossier
    d'un groupe `supprimer` du plan -> supprimer ; sinon INCONNU (doit être 0 avant toute purge).
    Le plan ne liste qu'un échantillon des fichiers de ces groupes : on reclasse donc chaque fichier
    du disque par son dossier (l'id du plan = v1:<region>/<livraison>/<sous-dossier ou (fichier)>:<action>)."""
    root = v1_actuel()
    t = time.time()
    jumeaux = set()
    for dp, dn, fn in os.walk(zones_actuel()):
        for n in fn:
            if n.lower() not in JUNK:
                jumeaux.add((n, os.path.getsize(os.path.join(dp, n))))
    print(f"index zones : {len(jumeaux)} (nom, taille) en {time.time() - t:.0f} s")
    groupes = {}  # "<region>/<livraison>/<sous>" ou "<region>/<livraison>/(fichier)" -> {action: n}
    for a in p["actions"]:
        if a["id"].startswith("v1:"):
            chemin, act = a["id"][3:].rsplit(":", 1)
            cle = "/".join(chemin.split("/")[:3])
            groupes.setdefault(cle, {}).setdefault(act, 0)
            groupes[cle][act] += a["n_fichiers"]
    par = {}
    fichiers = []
    t = time.time()
    for dp, dn, fn in os.walk(root):
        for nme in fn:
            if nme.lower() in JUNK:
                continue
            full = os.path.join(dp, nme).replace("\\", "/")
            rel = full[len(root) + 1:]
            size = os.path.getsize(full)
            parts = rel.split("/")
            cle = "/".join(parts[:3]) if len(parts) > 3 else "/".join(parts[:2]) + "/(fichier)"
            if (nme, size) in jumeaux:
                act = "deja_en_zones"
            elif "supprimer" in groupes.get(cle, {}):
                act = "supprimer"
            else:
                act = "INCONNU"
            d = par.setdefault((act, cle), [0, 0])
            d[0] += 1
            d[1] += size
            fichiers.append((act, full, size))
    print(f"parcours backup : {len(fichiers)} fichiers en {time.time() - t:.0f} s")
    tot = {}
    for (act, cle), (n, o) in sorted(par.items()):
        print(f"{act:14} {o / 2**30:8.2f} Gio {n:7d} f  {cle}")
        tt = tot.setdefault(act, [0, 0])
        tt[0] += n
        tt[1] += o
    for act, (n, o) in tot.items():
        print(f"TOTAL {act:14} {o / 2**30:8.2f} Gio {n:7d} f")
    out = BROUILLON / "purge_liste.json"
    json.dump({"genere_le": datetime.now().isoformat(timespec="seconds"), "racine": root,
               "par_dossier": [{"action": a, "dossier": c, "fichiers": n, "octets": o} for (a, c), (n, o) in sorted(par.items())],
               "fichiers": [{"action": a, "chemin": f, "octets": o} for a, f, o in fichiers]},
              open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print("écrit :", out)
    log("purge_liste", totaux={a: {"fichiers": n, "octets": o} for a, (n, o) in tot.items()})
    return 0 if "INCONNU" not in tot else 2


def purger(p: dict, go: bool) -> int:
    """Étape 5 (décision humaine) : supprime du backup les fichiers listés par purge_liste
    (jumeaux de zones + sorties régénérables), puis les dossiers vides, puis la racine du backup.
    Refuse s'il reste un INCONNU. Archive d'abord un résumé par livraison (sans nom de personne)
    dans docs/audit_donnees_2026-10-28/purge_backup.md. Les fichiers vont dans la corbeille Drive."""
    liste = json.load(open(BROUILLON / "purge_liste.json", encoding="utf-8"))
    root = liste["racine"]
    if any(f["action"] == "INCONNU" for f in liste["fichiers"]):
        print("REFUS : des fichiers INCONNU restent dans le backup — relancer purge_liste et examiner")
        return 2
    if root != v1_actuel() or not os.path.isdir(root):
        print("REFUS : racine du backup inattendue", root)
        return 2
    par_liv = {}
    for f in liste["fichiers"]:
        liv = "/".join(f["chemin"][len(root) + 1:].split("/")[:2])
        d = par_liv.setdefault((f["action"], liv), [0, 0])
        d[0] += 1
        d[1] += f["octets"]
    tot = sum(f["octets"] for f in liste["fichiers"])
    print(f"{'PURGE' if go else 'dry-run'} : {len(liste['fichiers'])} fichiers, {tot / 2**30:.2f} Gio, racine {root}")
    for (act, liv), (n, o) in sorted(par_liv.items()):
        print(f"  {act:14} {o / 2**30:8.2f} Gio {n:7d} f  {liv}")
    if not go:
        return 0
    md = [f"# Purge de `_backup_data_regions_2025` — {datetime.now():%Y-%m-%d}", "",
          "Décision utilisateur du 2026-10-28 (après preuve de complétude de `zones`, cf. rapport.md § A.6 et",
          "`D:/brouillons/migration_zones_2026-10-28/`). Chaque fichier était soit un jumeau (nom + taille) d'un",
          "fichier de `zones`, soit une sortie de pipeline 2025 régénérable (RVT, tuiles, prédictions de modèles",
          "retirés). Suppression = corbeille Drive (30 jours).", "",
          "| action | livraison | fichiers | Gio |", "|---|---|---|---|"]
    md += [f"| {act} | {liv} | {n} | {o / 2**30:.2f} |" for (act, liv), (n, o) in sorted(par_liv.items())]
    md += ["", f"**Total : {len(liste['fichiers'])} fichiers, {tot / 2**30:.2f} Gio.**"]
    Path(f"{REPO}/docs/audit_donnees_2026-10-28/purge_backup.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    n_ok = n_err = 0
    t0 = time.time()
    from concurrent.futures import ThreadPoolExecutor

    def _rm(chemin: str) -> str | None:
        try:
            os.remove(chemin)
            return None
        except FileNotFoundError:
            return None  # déjà parti (reprise)
        except OSError as e:
            return f"{chemin} : {e}"

    # ponytail: 6 fils = ~6x plus vite sur les métadonnées DriveFS sans le saturer (mesuré 0,14 s/fichier en séquentiel)
    with ThreadPoolExecutor(max_workers=6) as ex:
        for i, err in enumerate(ex.map(_rm, [f["chemin"] for f in liste["fichiers"]]), 1):
            if err:
                n_err += 1
                print("ERREUR", err)
            else:
                n_ok += 1
            if i % 2000 == 0:
                print(f"  {i} traités, {time.time() - t0:.0f} s", flush=True)
    log("purger", fichiers=n_ok, erreurs=n_err, octets=tot, s=round(time.time() - t0))
    print(f"supprimés : {n_ok} ; erreurs : {n_err} ; {time.time() - t0:.0f} s")
    if n_err:
        return 2
    # dossiers vides, de bas en haut (desktop.ini restants compris), puis la racine
    for dp, dn, fn in os.walk(root, topdown=False):
        for n in fn:
            if n.lower() in JUNK:
                os.remove(os.path.join(dp, n))
        try:
            os.rmdir(dp)
        except OSError as e:
            print("dossier non vide :", dp, e)
    print("backup supprimé :", not os.path.exists(root))
    log("purger_dossiers", backup_supprime=not os.path.exists(root))
    return 0 if not os.path.exists(root) else 2


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("etape", choices=["fraicheur", "renommer", "deplacer", "copier", "verifier", "purge_liste", "purger"])
    ap.add_argument("--go", action="store_true", help="exécuter (sinon dry-run)")
    ap.add_argument("--test", action="store_true", help="deplacer : un seul fichier, chronométré")
    ap.add_argument("--id", default="", help="deplacer : ne traiter que les actions dont l'id commence par ce préfixe")
    args = ap.parse_args()
    for d in ("G:/", "D:/"):
        if not os.path.isdir(d):
            print("REFUS : lecteur absent", d)
            return 2
    p = plan()
    return {"fraicheur": lambda: fraicheur(p), "renommer": lambda: renommer(p, args.go),
            "deplacer": lambda: deplacer(p, args.go, args.test, args.id), "copier": lambda: copier(p, args.go),
            "verifier": lambda: verifier(p), "purge_liste": lambda: purge_liste(p),
            "purger": lambda: purger(p, args.go)}[args.etape]()


if __name__ == "__main__":
    sys.exit(main())
