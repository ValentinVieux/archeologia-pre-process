"""milieu_worldcover : nommage des dalles 3°, règle forêt/ouvert/bâti, classement sur une dalle synthétique (hors réseau).

Lancement : .venv\\Scripts\\python.exe tests\\test_milieu_worldcover.py
"""
import sys
import tempfile
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.transform import from_origin
from shapely.geometry import Point

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import milieu_worldcover as mw  # noqa: E402

assert mw.nom_dalle(-1.83, 51.17) == "N51W003"
assert mw.nom_dalle(2.5, 48.9) == "N48E000"
assert mw.nom_dalle(10.2, 54.3) == "N54E009"
assert mw.milieu({10: 60, 40: 40}, 50) == (60, "arbres", "foret")
assert mw.milieu({10: 30, 50: 70}, 50)[2] == "bati"
assert mw.milieu({40: 100}, 50)[2] == "ouvert"
assert mw.milieu({80: 90, 10: 10}, 50)[2] == "eau"

with tempfile.TemporaryDirectory() as d:
    cache = Path(d)
    # dalle N51W003 synthétique : moitié ouest arbres (10), moitié est culture (40), 0,001° par pixel
    a = np.full((3000, 3000), 40, np.uint8)
    a[:, :1500] = 10
    with rasterio.open(cache / "ESA_WorldCover_10m_2021_v200_N51W003_Map.tif", "w", driver="GTiff", width=3000, height=3000,
                       count=1, dtype="uint8", crs="EPSG:4326", transform=from_origin(-3.0, 54.0, 0.001, 0.001)) as w:
        w.write(a, 1)
    g = gpd.GeoDataFrame({"n": ["ouest", "est"]}, geometry=[Point(-2.5, 52.0), Point(-0.5, 52.0)], crs=4326).to_crs(27700)
    out = mw.classer(g, 30, 50, cache)
    assert list(out["milieu"]) == ["foret", "ouvert"], out[["milieu", "wc_arbre_pct"]]
    assert out["wc_arbre_pct"].iloc[0] == 100.0 and out["wc_classe"].iloc[1] == "culture"
print("OK")
