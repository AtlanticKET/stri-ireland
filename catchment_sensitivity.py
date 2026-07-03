"""Catchment sensitivity: rerun 2SFCA at 15/30/45 km, report inequality-risk
class retention vs the published 30 km result. Run in stri/: python3 catchment_sensitivity.py"""
import re, numpy as np, pandas as pd, geopandas as gpd

def access(E, pop, P, S, d0):
    beta = (d0/3)**2
    d = np.sqrt(((E[:,None,:]-P[None,:,:])**2).sum(-1))
    W = np.exp(-(d**2)/beta)*(d<=d0)
    Rj = S/np.maximum((W*pop[:,None]).sum(0),1)
    return (W*Rj[None,:]).sum(1)*1e5

def mm(s):
    s = pd.Series(s).clip(*np.nanpercentile(s,[1,99]))
    return 100*(s-s.min())/(s.max()-s.min())

geo = gpd.read_file("data/cso_ed_2022.geojson")
gcol = next(c for c in geo.columns if geo[c].astype(str).str.match(r"^[0-9a-f]{8}-",case=False).mean()>0.9)
geo["gid"] = geo[gcol].astype(str).str.lower()
saps = pd.read_csv("data/SAPS_2022_CSOED3270923.csv", encoding="latin-1", low_memory=False,
                   usecols=["GUID","T1_1AGETT"])
saps["gid"] = saps["GUID"].astype(str).str.lower()
g = geo.merge(saps, on="gid").to_crs("EPSG:2157")
cent = g.geometry.centroid; E = np.c_[cent.x, cent.y]; pop = g["T1_1AGETT"].to_numpy(float)

pr = pd.read_csv("gp_practices_geo.csv").dropna(subset=["lat","lon"])
pr = pr[pr.geo_quality.isin(["full","town","partial"])]
pts = gpd.GeoSeries(gpd.points_from_xy(pr.lon, pr.lat), crs="EPSG:4326").to_crs("EPSG:2157")
P = np.c_[pts.x, pts.y]; S = pr.n_gps.to_numpy(float)

d = pd.read_csv("outputs/stri_ed.csv")
d["gid"] = d.ed_id.astype(str).str.lower()
base = set(d.index[(d.readiness_band=="low")&(d.need_band=="high")])
others = d[["dom_connectivity","dom_demographic_capability","dom_affordability_deprivation"]]

for km in [15, 30, 45]:
    a = pd.DataFrame({"gid": g.gid, "acc": access(E, pop, P, S, km*1000.0)})
    m = d.merge(a, on="gid", how="left")
    stri = pd.concat([others, mm(m.acc.values).rename("cap")], axis=1).mean(axis=1)
    r = pd.qcut(stri, 3, labels=["low","mid","high"])
    ineq = set(d.index[(r=="low")&(d.need_band=="high")])
    msg = f"{km} km: ineq n={len(ineq)}, retention of baseline={100*len(ineq&base)/len(base):.0f}%"
    if "gp_access" in d.columns:
        msg += f", Spearman vs published={m.acc.corr(d.gp_access, method='spearman'):.3f}"
    print(msg)
