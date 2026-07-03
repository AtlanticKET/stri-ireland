"""Road-network (ferry-aware) travel-time 2SFCA via local OSRM.

One-off setup (Docker Desktop running), from stri/:
  curl -L -o ireland.osm.pbf https://download.geofabrik.de/europe/ireland-and-northern-ireland-latest.osm.pbf
  docker run -t -v "$PWD:/data" ghcr.io/project-osrm/osrm-backend osrm-extract -p /opt/car.lua /data/ireland.osm.pbf
  docker run -t -v "$PWD:/data" ghcr.io/project-osrm/osrm-backend osrm-contract /data/ireland.osm.pbf.osrm
  docker run -d -p 5000:5000 -v "$PWD:/data" ghcr.io/project-osrm/osrm-backend osrm-routed --max-table-size 4000 /data/ireland.osm.pbf.osrm

Then: python3 travel_time_2sfca.py          (writes data/ed_gp_access_road.csv + comparison)
      python3 travel_time_2sfca.py --apply  (also overwrites data/ed_gp_access.csv for run_all.py)

Ferries: OSM route=ferry ways are in the car profile, so island crossings are routed
with sailing-time estimates. Pairs OSRM cannot route fall back to 60 km/h equivalent.
T0 = 30 min Gaussian decay catchment (road-time analogue of 30 km).
"""
import json, sys, urllib.request
import numpy as np, pandas as pd, geopandas as gpd

OSRM, T0, CAND_KM = "http://localhost:5001", 30.0, 60.0
BETA = (T0/3)**2

def table(src, dsts):
    coords = ";".join(f"{lo:.6f},{la:.6f}" for lo, la in [src]+dsts)
    dst_idx = ";".join(str(i+1) for i in range(len(dsts)))
    url = f"{OSRM}/table/v1/driving/{coords}?sources=0&destinations={dst_idx}&annotations=duration"
    with urllib.request.urlopen(url, timeout=60) as r:
        return json.load(r)["durations"][0]

geo = gpd.read_file("data/cso_ed_2022.geojson")
gcol = next(c for c in geo.columns if geo[c].astype(str).str.match(r"^[0-9a-f]{8}-",case=False).mean()>0.9)
geo["gid"] = geo[gcol].astype(str).str.lower()
saps = pd.read_csv("data/SAPS_2022_CSOED3270923.csv", encoding="latin-1", low_memory=False,
                   usecols=["GUID","T1_1AGETT"])
saps["gid"] = saps["GUID"].astype(str).str.lower()
g = geo.merge(saps, on="gid")
gm = g.to_crs("EPSG:2157"); cent = gm.geometry.centroid
E = np.c_[cent.x, cent.y]
cw = gpd.GeoSeries(cent, crs="EPSG:2157").to_crs("EPSG:4326")
EL = np.c_[cw.x, cw.y]
pop = g["T1_1AGETT"].to_numpy(float)

pr = pd.read_csv("gp_practices_geo.csv").dropna(subset=["lat","lon"])
pr = pr[pr.geo_quality.isin(["full","town","partial"])].reset_index(drop=True)
pts = gpd.GeoSeries(gpd.points_from_xy(pr.lon, pr.lat), crs="EPSG:4326").to_crs("EPSG:2157")
P = np.c_[pts.x, pts.y]; PL = np.c_[pr.lon, pr.lat]; S = pr.n_gps.to_numpy(float)

try:
    urllib.request.urlopen(OSRM + "/nearest/v1/driving/-6.26,53.35", timeout=3)
except Exception:
    sys.exit("OSRM not reachable on localhost:5001 - run the Docker setup in this file's header first.")

n, k = len(E), len(P)
T = np.full((n, k), np.inf)
for i in range(n):
    d_i = np.sqrt(((P - E[i])**2).sum(1)) / 1000.0
    idx = np.where(d_i <= CAND_KM)[0]
    if len(idx) == 0:
        idx = np.argsort(d_i)[:5]                      # remotest EDs: nearest 5 anyway
    durs = table((EL[i,0], EL[i,1]), [(PL[j,0], PL[j,1]) for j in idx])
    for j, t in zip(idx, durs):
        T[i, j] = (t/60.0) if t is not None else d_i[j]  # fallback ~60 km/h
    if i % 200 == 0: print(f"{i}/{n}")

W = np.exp(-(T**2)/BETA) * (T <= T0)
Rj = S / np.maximum((W*pop[:,None]).sum(0), 1)
Ai = (W*Rj[None,:]).sum(1) * 1e5
out = pd.DataFrame({"ed_id": g.gid, "gp_access": Ai})
out.to_csv("data/ed_gp_access_road.csv", index=False)

d = pd.read_csv("outputs/stri_ed.csv"); d["gid"] = d.ed_id.astype(str).str.lower()
m = d.merge(out.rename(columns={"ed_id":"gid","gp_access":"road"}), on="gid", how="left")
def mm(s):
    s = pd.Series(s).clip(*np.nanpercentile(s,[1,99])); return 100*(s-s.min())/(s.max()-s.min())
others = d[["dom_connectivity","dom_demographic_capability","dom_affordability_deprivation"]]
stri = pd.concat([others, mm(m.road.values).rename("cap")], axis=1).mean(axis=1)
r = pd.qcut(stri, 3, labels=["low","mid","high"])
base = set(d.index[(d.readiness_band=="low")&(d.need_band=="high")])
ineq = set(d.index[(r=="low")&(d.need_band=="high")])
print(f"zero-access EDs: {int((out.gp_access==0).sum())} | Spearman road vs euclidean: "
      f"{m.road.corr(d.gp_access, method='spearman'):.3f}" if "gp_access" in d.columns else "")
print(f"road-time ineq n={len(ineq)}, retention of published class={100*len(ineq&base)/len(base):.0f}%")
if "--apply" in sys.argv:
    out.to_csv("data/ed_gp_access.csv", index=False)
    print("applied -> rerun: python3 run_all.py && python3 interpret.py")
