"""Fait tourner le PIPELINE DU PLUGIN (pas une imitation) hors interface, comme si l'on cochait des structures à
l'étape « Détection » : mêmes indices, même détection, même post-traitement (seuils par classe, fiabilité
douteux/possible/probable/très probable), même GeoPackage de détections et même projet QGIS stylé que le plugin.
Règle utilisateur 2026-11-17 : tout test de détection se rend comme le plugin.

Usage (Python de QGIS 3.44, PAS le venv) :
    C:\\OSGeo4W\\bin\\python-qgis.bat tools\\run_plugin.py --mnt <dossier de dalles MNT> --sortie <dossier>
        --entites charbonniere [enclos ...] [--plugin <racine du plugin>] [--nom <nom de l'analyse>]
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
    """ProgressReporter du plugin : tout part dans le terminal (et dans le journal que le plugin écrit lui-même)."""

    def __init__(self):
        self.erreurs = []

    def _p(self, niveau, m):
        print(f"[{niveau}] {m}", flush=True)

    def info(self, m): pass  # canal technique : déjà dans le journal du plugin
    def error(self, m): self.erreurs.append(m); self._p("ERREUR", m)
    def user_info(self, m): self._p("info", m)
    def user_warning(self, m): self._p("alerte", m)
    def user_success(self, m): self._p("ok", m)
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
    ap.add_argument("--entites", nargs="+", required=True, help="ids d'entités du catalogue (ex. charbonniere)")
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
    runs = resolve_runs_from_entities(a.entites, {}, installes, catalogue)
    if not runs:
        print(f"aucune analyse pour {a.entites} : entité inconnue ou sans modèle installé"); return 2
    cfg = ConfigManager(a.plugin).default_config()
    cfg["app"]["files"].update({"output_dir": str(a.sortie), "data_mode": "existing_mnt",
                                "existing_mnt_dir": str(a.mnt), "nom_analyse": a.nom or a.sortie.name})
    cfg["computer_vision"].update({"enabled": True, "runs": runs, "selected_entities": list(a.entites)})
    for r in runs:  # l'indice que chaque modèle lit, coché comme à l'étape 2 de l'interface
        cfg["processing"]["products"][r.get("target_rvt") or "LD"] = True
    print("analyses :", [(r["model"], r.get("target_rvt"), r.get("selected_classes")) for r in runs], flush=True)
    a.sortie.mkdir(parents=True, exist_ok=True)
    ctx = build_run_context(cfg)
    rap = Rapporteur()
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
