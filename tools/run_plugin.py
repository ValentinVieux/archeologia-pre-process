"""Fait tourner le PIPELINE DU PLUGIN (pas une imitation) hors interface, comme si l'on cochait des structures à
l'étape « Détection » : mêmes indices, même détection, même post-traitement (seuils par classe, fiabilité
douteux/possible/probable/très probable), même GeoPackage de détections et même projet QGIS stylé que le plugin.
Règle utilisateur 2026-11-17 : tout test de détection se rend comme le plugin.

Usage (Python de QGIS 3.44, PAS le venv) :
    C:\\OSGeo4W\\bin\\python-qgis.bat tools\\run_plugin.py --mnt <dossier de dalles MNT> --sortie <dossier>
        --entites charbonniere [enclos ...] [--indices LD SLRM ...|tous] [--cfg rvt_params.slrm.radius_m=15 ...]
        [--plugin <racine du plugin>] [--nom <nom de l'analyse>]
--indices (2026-11-23) : indices cochés à l'étape 2, comme dans l'interface ; « tous » = tous les indices de
visualisation du plugin (+ MNT). Sans --entites : run d'indices seul (détection désactivée), pour choisir les indices
d'un dataset en les regardant dans QGIS.
Mode « MNT existants » du plugin : il calcule lui-même le LD (et les indices des modèles) depuis le MNT fourni.
Amorçage QGIS/Processing hors écran = dev/rendu_hors_ecran.py du plugin (réutilisé, pas copié).
"""
import argparse
import os
import sys
import threading
from pathlib import Path

PLUGIN = Path.home() / "AppData/Roaming/QGIS/QGIS3/profiles/default/python/plugins/archeologia-pipeline"


class Rapporteur:
    """ProgressReporter du plugin : le canal utilisateur part dans le terminal, et TOUT part dans le logger
    « archeologia_pipeline » aux mêmes niveaux que le QtProgressReporter de l'interface, que `file_logging` du
    plugin écrit dans technique/journaux/pipeline_log_<ts>.txt (sans lui : pas de journal détaillé, et le rapport
    du run perd ses avertissements et le nom daté de ses traces — vérif ie_smr du 2026-11-23)."""

    USER_INFO = 25  # = progress_reporter.USER_INFO du plugin

    def __init__(self):
        import logging
        self.erreurs = []
        self._log = logging.getLogger("archeologia_pipeline")

    def _p(self, niveau, m):
        print(f"[{niveau}] {m}", flush=True)

    def info(self, m): self._log.info(m)
    def error(self, m): self.erreurs.append(m); self._log.error(m); self._p("ERREUR", m)
    def user_info(self, m): self._log.log(self.USER_INFO, m); self._p("info", m)
    def user_warning(self, m): self._log.warning(m); self._p("alerte", m)
    def user_success(self, m): self._log.log(self.USER_INFO, m); self._p("ok", m)
    def user_info_transient(self, m, group): pass
    def stage(self, m): self._p("étape", m)
    def progress(self, pct): pass
    def load_layers(self, vrt_paths, shapefile_paths, class_colors=None, qa_paths=None):
        self.couches = (vrt_paths, shapefile_paths, class_colors, qa_paths)  # écrit en projet après le run
    def stage_id(self, s): pass
    def busy(self, a): pass
    def metric(self, c, t, l): pass


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mnt", type=Path, required=True)
    ap.add_argument("--sortie", type=Path, required=True)
    ap.add_argument("--entites", nargs="*", default=[], help="ids d'entités du catalogue (ex. charbonniere)")
    ap.add_argument("--indices", nargs="*", default=[], help="produits du plugin à cocher (LD, SLRM, MSTP…) ou « tous »")
    ap.add_argument("--cfg", action="append", default=[], metavar="CHEMIN=VALEUR",
                    help="réglage de la config du plugin, chemin pointé EXISTANT (ex. rvt_params.ldo.min_radius_m=15, "
                         "processing.tile_overlap=50) ; valeur JSON (nombre, booléen) sinon texte")
    ap.add_argument("--seuil", action="append", default=[], metavar="ENTITE=VALEUR",
                    help="seuil de confiance surchargé pour une entité, comme le réglage avancé de l'interface "
                         "(ex. tumulus=0.05 : voir les détections sous le seuil déployé)")
    ap.add_argument("--plugin", type=Path, default=PLUGIN)
    ap.add_argument("--nom", default="")
    a = ap.parse_args()
    sys.path.insert(0, str(a.plugin / "dev"))
    from rendu_hors_ecran import _app, _processing_hors_ecran  # amorçage du plugin lui-même
    app = _app(1.0)
    _processing_hors_ecran(print)
    from archeo.src.config.config_manager import ConfigManager
    from archeo.src.app.services.model_orchestrator import (discover_installed_models, load_entities_catalog,
                                                             resolve_runs_from_entities)
    from archeo.src.app.run_context import build_run_context
    from archeo.src.app.pipeline_controller import PipelineController
    from archeo.src.app.cancel_token import CancelToken

    installes = discover_installed_models(a.plugin / "data" / "models")
    catalogue = load_entities_catalog(a.plugin / "data" / "entities_catalog.json")
    if not a.entites and not a.indices:
        print("rien à faire : --entites et/ou --indices"); return 2
    seuils = {e: {"confidence_threshold": float(v)} for e, v in (x.split("=") for x in a.seuil)}
    runs = resolve_runs_from_entities(a.entites, {}, installes, catalogue, entity_thresholds=seuils) if a.entites else []
    if a.entites and not runs:
        print(f"aucune analyse pour {a.entites} : entité inconnue ou sans modèle installé"); return 2
    cfg = ConfigManager(a.plugin).default_config()
    cfg["app"]["files"].update({"output_dir": str(a.sortie), "data_mode": "existing_mnt",
                                "existing_mnt_dir": str(a.mnt), "nom_analyse": a.nom or a.sortie.name})
    import json
    for reglage in a.cfg:  # variantes d'indices produites PAR LE PLUGIN (règle « le plugin est la seule référence »)
        chemin, _, brut = reglage.partition("=")
        *parents, cle = chemin.split(".")
        noeud = cfg
        for k in parents:
            noeud = noeud[k]
        if cle not in noeud:
            print(f"--cfg {chemin} : clé inconnue de la config du plugin (connues : {sorted(noeud)})"); return 2
        try:
            noeud[cle] = json.loads(brut)
        except ValueError:
            noeud[cle] = brut
        print(f"réglage : {chemin} = {noeud[cle]!r}", flush=True)
    cfg["computer_vision"].update({"enabled": bool(runs), "runs": runs, "selected_entities": list(a.entites)})
    from archeo.src.app.run_context import _VISUALIZATION_PRODUCTS
    voulus = ["MNT", *_VISUALIZATION_PRODUCTS] if [i.lower() for i in a.indices] == ["tous"] else a.indices
    inconnus = [i for i in voulus if i not in cfg["processing"]["products"]]
    if inconnus:
        print(f"indices inconnus du plugin : {inconnus} (connus : {sorted(cfg['processing']['products'])})"); return 2
    for i in voulus:
        cfg["processing"]["products"][i] = True
    for r in runs:  # l'indice que chaque modèle lit, coché comme à l'étape 2 de l'interface
        cfg["processing"]["products"][r.get("target_rvt") or "LD"] = True
    print("analyses :", [(r["model"], r.get("target_rvt"), r.get("selected_classes")) for r in runs], flush=True)
    a.sortie.mkdir(parents=True, exist_ok=True)
    ctx = build_run_context(cfg)
    rap = Rapporteur()
    from archeo.src.app.pipeline_controller import file_logging
    with file_logging(ctx.output_dir, rap):  # comme run_view de l'interface : journal détaillé du run
        ok = PipelineController().run(ctx, rap, CancelToken(threading.Event()))
    print("RÉSULTAT :", {True: "terminé", False: "échec", None: "annulé"}.get(ok, ok), "| erreurs :", len(rap.erreurs))
    if ok and getattr(rap, "couches", None):
        # livrable/projet.qgs écrit EXACTEMENT comme le fait l'interface en fin de run (run_view._on_load_layers puis
        # _write_validation_project) : mêmes helpers du plugin, même style de fiabilité par classe
        import logging
        from archeo.src.app.services.finalize_service import (build_entity_grouping, build_min_confidence_by_slug,
                                                              crs_du_traitement)
        from archeo.src.app.services.nom_analyse import titre_du_livrable
        from archeo.src.pipeline.output_paths import projet_qgs_path
        from archeo.src.ui.qgs_writer import write_validation_project
        vrt_paths, shapefile_paths, class_colors, qa_paths = rap.couches
        cv = cfg["computer_vision"]
        entity_labels, derived_slugs = build_entity_grouping(cv.get("runs"))
        gcm = class_colors[0] if (class_colors and isinstance(class_colors[0], dict)) else {}
        qgs = projet_qgs_path(a.sortie); qgs.parent.mkdir(parents=True, exist_ok=True)
        ecrit = write_validation_project(
            qgs, list(vrt_paths), list(shapefile_paths), global_color_map=gcm,
            all_classes=sorted({s.split("|layername=")[-1] for s in shapefile_paths if s}),
            confidence_threshold=float(cv.get("confidence_threshold", 0.0) or 0.0),
            entity_labels=entity_labels, derived_slugs=derived_slugs,
            min_conf_by_slug=build_min_confidence_by_slug(cv.get("runs")), qa_paths=list(qa_paths or []),
            coverage_threshold_percent=float(cfg["processing"].get("coverage_threshold_percent", 30.0) or 30.0),
            logger=logging.getLogger("run_plugin"), crs_authid=crs_du_traitement(a.sortie),
            titre_analyse=titre_du_livrable(a.sortie))
        print("PROJET :", ecrit)
    app.exitQgis()
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
