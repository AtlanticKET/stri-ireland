"""STRI composite construction per OECD-JRC composite-indicator practice:
winsorise -> normalise (0-100, readiness-oriented) -> domain scores -> weighted
composite; PCA weight variant; fragility metrics; Monte Carlo weight perturbation.
"""
import numpy as np
import pandas as pd
from scipy import stats

def _winsor(s, p):
    lo, hi = np.nanpercentile(s, [p, 100 - p])
    return s.clip(lo, hi)

def _norm(s, method="minmax"):
    if method == "zscore":
        z = (s - np.nanmean(s)) / np.nanstd(s)
        return 100 * (z - np.nanmin(z)) / (np.nanmax(z) - np.nanmin(z))
    if method == "rank":
        return 100 * stats.rankdata(s, nan_policy="omit") / np.sum(~np.isnan(s))
    return 100 * (s - np.nanmin(s)) / (np.nanmax(s) - np.nanmin(s))

def domain_map(cfg):
    m = {}
    for dom, items in cfg["indicators"].items():
        for name, spec in items.items():
            m[name] = (dom, int(spec["direction"]))
    return m

def build(df: pd.DataFrame, cfg: dict, norm_method=None):
    icfg = cfg["index"]; norm_method = norm_method or icfg["normalisation"]
    dm = domain_map(cfg)
    normed = {}
    for name, (dom, direction) in dm.items():
        if name not in df.columns:  # e.g. missing pobal/density
            continue
        x = _winsor(df[name].astype(float), icfg["winsorize_pct"])
        n = _norm(x.values, norm_method)
        normed[name] = n if direction > 0 else 100 - n
    N = pd.DataFrame(normed, index=df.index)

    domains = sorted({dm[c][0] for c in N.columns})
    D = pd.DataFrame({d: N[[c for c in N.columns if dm[c][0] == d]].mean(axis=1) for d in domains})

    w = pd.Series({d: cfg["index"]["weights"].get(d, 0) for d in domains}, dtype=float)
    w = w / w.sum()
    composite = (D * w).sum(axis=1)

    # fragility: binding constraint + imbalance (arith - geom gap)
    geom = np.exp(np.log(D.clip(lower=1)).mean(axis=1))
    ag_gap = composite - geom
    min_dom = D.min(axis=1)
    frag = (min_dom < cfg["typology"]["fragility"]["min_domain_below"]) | \
           (ag_gap > cfg["typology"]["fragility"]["ag_gap_above"])

    out = df.copy()
    for d in domains: out[f"dom_{d}"] = D[d].round(1)
    out["stri"] = composite.round(1)
    out["stri_geom"] = geom.round(1)
    out["min_domain"] = min_dom.round(1)
    out["ag_gap"] = ag_gap.round(1)
    out["fragility_flag"] = frag
    return out, D, w

def pca_weights(D: pd.DataFrame):
    from sklearn.decomposition import PCA
    X = (D - D.mean()) / D.std()
    p = PCA().fit(X.fillna(X.mean()))
    keep = p.explained_variance_ratio_ >= 0.10   # informative PCs only
    L2 = p.components_[keep] ** 2
    w = (L2 * p.explained_variance_ratio_[keep, None]).sum(axis=0)
    return pd.Series(w / w.sum(), index=D.columns)

def monte_carlo(D: pd.DataFrame, w: pd.Series, cfg: dict, seed=42):
    """Dirichlet perturbation of weights -> rank stability of the composite."""
    mc = cfg["index"]["monte_carlo"]; rng = np.random.default_rng(seed)
    alpha = np.maximum(w.values * mc["dirichlet_alpha"] * len(w), 1e-3)
    ranks = np.empty((mc["runs"], len(D)))
    for i in range(mc["runs"]):
        wi = rng.dirichlet(alpha)
        ranks[i] = stats.rankdata(-(D.values @ wi))
    return pd.DataFrame({
        "rank_median": np.median(ranks, axis=0),
        "rank_p5": np.percentile(ranks, 5, axis=0),
        "rank_p95": np.percentile(ranks, 95, axis=0),
    }, index=D.index)

def need_score(df: pd.DataFrame, cfg: dict):
    cols = [c for c in cfg["need"] if c in df.columns]
    N = pd.DataFrame({c: _norm(_winsor(df[c].astype(float),
                     cfg["index"]["winsorize_pct"]).values) for c in cols}, index=df.index)
    return N.mean(axis=1).round(1)
