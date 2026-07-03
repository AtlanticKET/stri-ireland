"""Synthetic 'Ireland-like' fixture: 432 fake EDs on a grid with two urban cores,
a west-coast rural/island fringe, and realistic correlations (rural -> older, less
broadband; urban deprivation pockets). Emits SAPS-style CSV, Pobal-style CSV,
and a GeoDataFrame of square 'ED' polygons, using real 2022 column names."""
import numpy as np, pandas as pd, geopandas as gpd
from shapely.geometry import box

def make(seed=7, nx=24, ny=18):
    rng = np.random.default_rng(seed)
    xs, ys = np.meshgrid(np.arange(nx), np.arange(ny))
    xs, ys = xs.ravel(), ys.ravel(); n = len(xs)

    d_city = np.minimum(np.hypot(xs - 18, ys - 12), np.hypot(xs - 6, ys - 4))  # 2 cores
    rural = (d_city - d_city.min()) / np.ptp(d_city)                # 0 urban -> 1 remote
    west = 1 - xs / (nx - 1)                                       # island fringe on west
    remote = np.clip(0.7 * rural + 0.3 * west + rng.normal(0, .08, n), 0, 1)

    pop = np.round(400 + 6000 * (1 - remote) ** 2.2 + rng.normal(0, 150, n)).clip(120)
    p75 = np.clip(6 + 9 * remote + rng.normal(0, 1.6, n), 2, 22)
    hh = pop / 2.7
    bb = np.clip(92 - 45 * remote + rng.normal(0, 5, n), 25, 97)   # % broadband
    noint = np.clip(3 + 22 * remote + rng.normal(0, 3, n), 1, 40)
    onep = np.clip(18 + 14 * remote + rng.normal(0, 3, n), 8, 45)
    lowed = np.clip(12 + 20 * remote + rng.normal(0, 4, n), 4, 55)
    urb_dep = (remote < 0.25) & (rng.random(n) < 0.28)             # deprived urban pockets
    hp = np.clip(8 - 18 * remote - 26 * urb_dep + rng.normal(0, 6, n), -45, 40)
    lowed = np.clip(lowed + 14 * urb_dep, 4, 60)
    badh = np.clip(1.2 + 3.2 * remote + 3.5 * urb_dep + 0.25 * p75 + rng.normal(0, .8, n), .5, 14)
    disab = np.clip(16 + 5 * urb_dep + 0.5 * p75 + rng.normal(0, 2, n), 8, 35)

    saps = pd.DataFrame({"GEOGID": [f"ED{i:04d}" for i in range(n)],
                         "GEOGDESC": [f"Fixture ED {i:04d}" for i in range(n)],
                         "T1_1AGETT": pop.astype(int)})
    # age columns: only 75+ bands matter; park the remainder in 70_74
    saps["T1_1AGE75_79T"] = (pop * p75 / 100 * .45).astype(int)
    saps["T1_1AGE80_84T"] = (pop * p75 / 100 * .33).astype(int)
    saps["T1_1AGE85PT"] = (pop * p75 / 100 * .22).astype(int)
    saps["T1_1AGE70_74T"] = (pop * .05).astype(int)
    saps["T15_3_T"] = hh.astype(int)
    saps["T15_3_B"] = (hh * bb / 100).astype(int)
    saps["T15_3_N"] = (hh * noint / 100).astype(int)
    saps["T5_2_TP"] = hh.astype(int)
    saps["T5_2_1PP"] = (hh * onep / 100).astype(int)
    adults = (pop * .72).astype(int)
    saps["T10_4_TT"] = adults
    saps["T10_4_NFT"] = (adults * lowed / 100 * .1).astype(int)
    saps["T10_4_PT"] = (adults * lowed / 100 * .5).astype(int)
    saps["T10_4_LST"] = (adults * lowed / 100 * .4).astype(int)
    saps["T12_3_T"] = pop.astype(int)
    saps["T12_3_B"] = (pop * badh / 100 * .8).astype(int)
    saps["T12_3_VB"] = (pop * badh / 100 * .2).astype(int)
    saps["T12_1_T"] = (pop * disab / 100).astype(int)

    pobal = pd.DataFrame({"ED_ID": saps["GEOGID"], "ED_Name": saps["GEOGDESC"],
                          "HP_Index_Relative_2022": np.round(hp, 1)})
    cell = 4000  # 4 km cells in ITM-like metres
    geo = gpd.GeoDataFrame({"GEOGID": saps["GEOGID"]},
            geometry=[box(500000 + x*cell, 700000 + y*cell,
                          500000 + (x+1)*cell, 700000 + (y+1)*cell) for x, y in zip(xs, ys)],
            crs="EPSG:2157")
    return saps, pobal, geo
