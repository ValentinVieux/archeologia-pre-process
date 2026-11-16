"""GPKG de jugement pour QGIS + LD (MNT IGN) autour de chaque paire. Lecture seule sur le Drive."""
import re, subprocess, sys
from pathlib import Path
import geopandas as gpd
import pandas as pd
import rasterio
from rasterio.merge import merge
from shapely.geometry import LineString

B = Path("D:/brouillons/arbitrage_paires_2026-11")
SRC = "G:/Mon Drive/Archeologia/Archeologia_Shared/model-training/ponctuelles/_audits/audit_final_2026-09-04/gt_paires_residuelles.gpkg"
MNT = {"78_rambouillet": Path("G:/Mon Drive/Archeologia/Archeologia_Shared/data/zones/ile_de_france/78_rambouillet/raw/Rambouillet_MNT_IGN/MNT"),
       "70_vosges_saonoises": B / "dalles_vosges"}
PY = sys.executable
OUT = B / "arbitrage_paires.gpkg"
MARGE = 100  # m autour de la paire

g = gpd.read_file(SRC)
g["zone_id"] = g.zone.str.split("/").str[1]
ordre = list(dict.fromkeys(sorted(g.pair_id, key=lambda k: (not k.startswith("bourgogne"), k))))
noms = {k: f"P{i + 1}" for i, k in enumerate(ordre)}
g["paire"] = g.pair_id.map(noms)
pos = []
for _, r in g.iterrows():
    autre = g[(g.pair_id == r.pair_id) & (g.uid != r.uid)].geometry.iloc[0].centroid
    c = r.geometry.centroid; dx, dy = c.x - autre.x, c.y - autre.y
    pos.append(("est" if dx > 0 else "ouest") if abs(dx) > abs(dy) else ("nord" if dy > 0 else "sud"))
g["position"] = pos
g["aire_m2"] = g.geometry.area.round().astype(int)
g["decision"] = ""  # à remplir : garder / supprimer
cols = ["paire", "position", "uid", "couche", "aire_m2", "ligne_km", "decision", "zone_id", "tuile_dataset", "geometry"]
for z, s in g.groupby("zone_id"):
    s[cols].sort_values(["paire", "position"]).to_file(OUT, layer=f"annotations_{z}", driver="GPKG")
    # lignes km concernées, sur la fenêtre de chaque paire
    lignes = []
    for p, q in s.groupby("paire"):
        x0, y0, x1, y1 = q.total_bounds
        v = q.ligne_km.iloc[0]; k, val = v.split("="); val = float(val)
        lignes.append({"paire": p, "ligne_km": v, "geometry": LineString([(val, y0 - MARGE), (val, y1 + MARGE)]) if k == "x"
                       else LineString([(x0 - MARGE, val), (x1 + MARGE, val)])})
    gpd.GeoDataFrame(lignes, crs=g.crs).to_file(OUT, layer=f"limites_dalles_{z}", driver="GPKG")
    # LD autour de chaque paire depuis les dalles MNT IGN (nom _XXXX_YYYY_ = coin NW en km)
    dalles = {}
    for f in MNT[z].rglob("*.tif"):
        m = re.search(r"_(\d{3,4})_(\d{4})_", f.name)
        if m: dalles[(int(m.group(1)), int(m.group(2)))] = f
    for p, q in s.groupby("paire"):
        x0, y0, x1, y1 = q.total_bounds + [-MARGE, -MARGE, MARGE, MARGE]
        sel = [f for (X, Y), f in dalles.items() if X * 1000 < x1 and X * 1000 + 1000 > x0 and Y * 1000 - 1000 < y1 and Y * 1000 > y0]
        srcs = [rasterio.open(f) for f in sel]
        arr, tr = merge(srcs, bounds=(x0, y0, x1, y1))
        prof = srcs[0].profile | {"height": arr.shape[1], "width": arr.shape[2], "transform": tr, "driver": "GTiff"}
        mnt = B / "ld" / f"mnt_{p}.tif"; mnt.parent.mkdir(exist_ok=True)
        with rasterio.open(mnt, "w", **prof) as d: d.write(arr)
        subprocess.run([PY, "tools/generer_ld.py", str(mnt), str(B / "ld" / f"ld_{p}.tif")], check=True, capture_output=True)
        print(f"{z} {p} : {len(sel)} dalle(s) -> ld/ld_{p}.tif")
print("écrit", OUT)
