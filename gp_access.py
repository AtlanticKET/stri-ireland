"""Two-step floating catchment area (2SFCA) GP access score per ED.
Supply = GMS GPs per geocoded practice; demand = ED population at centroid;
Gaussian distance decay, 30 km catchment, straight-line on ITM (v0.3: road times).
Writes data/ed_gp_access.csv with column gp_access.
Run after retry_geocode.py: python3 gp_access.py"""
import re, numpy as np, pandas as pd, geopandas as gpd

D0 = 30_000.0           # catchment (m)
BETA = (D0 / 3) ** 2    # gaussian decay

geo = gpd.read_file("data/cso_ed_2022.geojson")
UUID = re.compile(r"^[0-9a-f]{8}-", re.I)
gcol = next(c for c in geo.columns if geo[c].astype(str).str.match(UUID).mean() > 0.9)
geo = geo.rename(columns={gcol: "GUID"})
geo["GUID"] = geo["GUID"].astype(str).str.lower()

saps = pd.read_csv("data/SAPS_2022_CSOED3270923.csv", encoding="latin-1", low_memory=False,
                   usecols=["GUID", "T1_1AGETT"])
saps["GUID"] = saps["GUID"].astype(str).str.lower()
g = geo.merge(saps, on="GUID", how="inner").to_crs("EPSG:2157")
cent = g.geometry.centroid
E = np.c_[cent.x, cent.y]
pop = g["T1_1AGETT"].to_numpy(float)

pr = pd.read_csv("gp_practices_geo.csv").dropna(subset=["lat", "lon"])
pr = pr[pr["geo_quality"].isin(["full", "town", "partial"])]     # exclude county/lho-level
gpts = gpd.GeoSeries(gpd.points_from_xy(pr["lon"], pr["lat"]), crs="EPSG:4326").to_crs("EPSG:2157")
P = np.c_[gpts.x, gpts.y]
S = pr["n_gps"].to_numpy(float)
print(f"practices used: {len(pr)} ({S.sum():.0f} GPs) | EDs: {len(g)}")

# pairwise distances in blocks (3420 x ~2000 fits easily)
d = np.sqrt(((E[:, None, :] - P[None, :, :]) ** 2).sum(-1))
W = np.exp(-(d ** 2) / BETA) * (d <= D0)

Rj = S / np.maximum((W * pop[:, None]).sum(0), 1)     # step 1: GP-per-person at practice
Ai = (W * Rj[None, :]).sum(1)                          # step 2: sum accessible ratios
out = pd.DataFrame({"ed_id": g["GUID"], "gp_access": Ai * 1e5})  # GPs per 100k, decay-weighted
out.to_csv("data/ed_gp_access.csv", index=False)
print("zero-access EDs:", int((out.gp_access == 0).sum()),
      "| median:", round(out.gp_access.median(), 1), "-> data/ed_gp_access.csv")
