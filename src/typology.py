"""Classify EDs: readiness x need tertile grid + fragility flags -> 4-class
typology; optional LISA (Local Moran) hot/cold-spot clusters on the STRI."""
import numpy as np
import pandas as pd

def tertile(s, cuts):
    q = s.quantile(cuts).values
    return pd.cut(s, [-np.inf, *q, np.inf], labels=["low", "mid", "high"])

def classify(df: pd.DataFrame, cfg: dict):
    t = cfg["typology"]
    r = tertile(df["stri"], t["readiness_tertiles"])
    n = tertile(df["need"], t["need_tertiles"])
    out = df.copy()
    out["readiness_band"], out["need_band"] = r, n

    cls = pd.Series(index=df.index, dtype=object)
    cls[(r == "low") & (n == "high")] = "Inequality-deepening risk"
    cls[cls.isna() & r.isin(["low", "mid"])] = "Fragile"
    cls[cls.isna() & (r == "high") & df["fragility_flag"]] = "Feasible - fragile"
    cls[cls.isna()] = "Feasible"
    out["typology"] = cls

    # deprivation-priority overlay: inequality-risk EDs that are also deprived
    if "hp_index_2022" in out:
        out["priority"] = (cls == "Inequality-deepening risk") & (out["hp_index_2022"] < -10)
    return out

def lisa(gdf, col="stri", alpha=0.05, seed=42):
    try:
        from libpysal.weights import Queen
        from esda.moran import Moran_Local
    except ImportError:
        return None
    w = Queen.from_dataframe(gdf, use_index=True, silence_warnings=True)
    w.transform = "r"
    ml = Moran_Local(gdf[col].fillna(gdf[col].mean()).values, w, seed=seed)
    lab = np.array(["ns", "High-High", "Low-High", "Low-Low", "High-Low"])[ml.q]
    lab[ml.p_sim >= alpha] = "ns"
    return pd.Series(lab, index=gdf.index, name="lisa_stri")

def summary(df: pd.DataFrame):
    rows = []
    for c, g in df.groupby("typology", observed=True):
        rows.append({
            "class": c, "n_eds": len(g),
            "mean_stri": round(g["stri"].mean(), 1),
            "mean_need": round(g["need"].mean(), 1),
            "mean_hp": round(g["hp_index_2022"].mean(), 1) if "hp_index_2022" in g else None,
        })
    return pd.DataFrame(rows).sort_values("mean_stri")
