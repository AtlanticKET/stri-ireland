"""Build ED-level indicator table from CSO SAPS 2022 + Pobal HP 2022.
Column names are resolved against candidate lists (2022 first, 2016 fallback);
everything resolved/unresolved is logged so mismatches are visible, not silent.
"""
import re, sys
import numpy as np
import pandas as pd

LOG = []
def log(msg): LOG.append(msg); print(f"[indicators] {msg}")

def _find(cols, cands):
    for c in cands:
        if c in cols: return c
    # case-insensitive fallback
    low = {c.lower(): c for c in cols}
    for c in cands:
        if c.lower() in low: return low[c.lower()]
    return None

def _sum_cols(df, cand_groups, label):
    """cand_groups: list of candidate-lists; each contributes one resolved column, summed."""
    out, used = 0, []
    for grp in cand_groups:
        col = _find(df.columns, grp)
        if col is None:
            log(f"WARN: no column for {label} among {grp}")
            continue
        out = out + pd.to_numeric(df[col], errors="coerce")
        used.append(col)
    if not used:
        return None
    log(f"{label}: {' + '.join(used)}")
    return out

def _ratio(df, spec, label):
    num = _sum_cols(df, spec["candidates_num"], f"{label} num")
    den = _sum_cols(df, spec["candidates_den"], f"{label} den")
    if num is None or den is None: return None
    return 100 * num / den.replace(0, np.nan)

def _age_share(df, min_age, label):
    """Sum T1_1AGE* T-suffix columns whose band lower-bound >= min_age, over T1_1AGETT."""
    tot = _find(df.columns, ["T1_1AGETT"])
    if tot is None:
        log("WARN: no T1_1AGETT total-age column"); return None
    pat = re.compile(r"^T1_1AGE(\d+)(?:_(\d+))?(?:GE)?T$|^T1_1AGEGE_?(\d+)T$|^T1_1AGE(\d+)PT$")
    picks = []
    for c in df.columns:
        m = pat.match(c)
        if not m: continue
        lo = next(g for g in m.groups() if g is not None)
        if int(lo) >= min_age: picks.append(c)
    if not picks:
        log(f"WARN: no age columns >= {min_age}"); return None
    log(f"{label}: sum({len(picks)} cols {picks[:3]}...)/{tot}")
    s = df[picks].apply(pd.to_numeric, errors="coerce").sum(axis=1)
    return 100 * s / pd.to_numeric(df[tot], errors="coerce").replace(0, np.nan)

def _resolve_pobal(pobal: pd.DataFrame):
    score = None
    for c in pobal.columns:
        if re.search(r"(hp|index|rel).*(2022)|(2022).*(rel|hp|index)", str(c), re.I):
            v = pd.to_numeric(pobal[c], errors="coerce")
            if v.notna().mean() > 0.9 and -60 < v.min() and v.max() < 60:
                score = c; break
    if score is None:  # last resort: any numeric col in HP range
        for c in pobal.columns:
            v = pd.to_numeric(pobal[c], errors="coerce")
            if v.notna().mean() > 0.9 and -60 < v.min() < -5 and 5 < v.max() < 60:
                score = c; break
    idc = next((c for c in pobal.columns if re.search(r"(guid|ed[_ ]?id|geogid|code)", str(c), re.I)), pobal.columns[0])
    log(f"Pobal: score column='{score}', id column='{idc}'")
    return idc, score

def build(saps: pd.DataFrame, pobal: pd.DataFrame, cfg: dict, geo=None):
    ind, need = {}, {}
    for domain, items in cfg["indicators"].items():
        for name, spec in items.items():
            if spec.get("source") == "pobal" or spec.get("source") == "derived":
                continue
            v = _age_share(saps, spec["age_band_min"], name) if "age_band_min" in spec \
                else _ratio(saps, spec, name)
            if v is not None: ind[name] = v
    for name, spec in cfg["need"].items():
        v = _age_share(saps, spec["age_band_min"], name) if "age_band_min" in spec \
            else _ratio(saps, spec, name)
        if v is not None: need[name] = v

    key = _find(saps.columns, [cfg["data"]["join_key_saps"], "GUID", "ED_GUID", "GEOGID"])
    out = pd.DataFrame(ind); out.insert(0, "ed_id", saps[key].astype(str))
    namec = _find(saps.columns, ["GEOGDESC", "ED_ENGLISH", "GEOG_DESC"])
    out.insert(1, "ed_name", saps[namec] if namec else "")
    for k, v in need.items(): out[k] = v

    # Pobal join: id match, else normalised-name match
    idc, score = _resolve_pobal(pobal)
    p = pobal[[idc, score]].copy(); p.columns = ["p_id", "hp_index_2022"]
    p["p_id"] = p["p_id"].astype(str)
    m = out.merge(p, left_on="ed_id", right_on="p_id", how="left").drop(columns="p_id")
    if m["hp_index_2022"].isna().mean() > 0.2 and namec:
        log("Pobal id-join weak; retrying on normalised ED name")
        norm = lambda s: re.sub(r"[^a-z0-9]", "", str(s).lower())
        p2 = pobal.copy(); p2["nk"] = p2[idc].map(norm)
        namecol = next((c for c in pobal.columns if re.search(r"name|ed_e|desc", str(c), re.I)), idc)
        p2["nk"] = p2[namecol].map(norm)
        m["nk"] = m["ed_name"].map(norm)
        m = m.drop(columns="hp_index_2022").merge(
            p2[["nk", score]].rename(columns={score: "hp_index_2022"}).drop_duplicates("nk"),
            on="nk", how="left").drop(columns="nk")
    log(f"Pobal join coverage: {100*m['hp_index_2022'].notna().mean():.1f}%")

    # remoteness proxy: log population density (needs geometry + total pop)
    if geo is not None:
        tot = _find(saps.columns, ["T1_1AGETT"])
        pop = pd.to_numeric(saps[tot], errors="coerce")
        area = geo.to_crs(cfg["data"]["crs_equal_area"]).geometry.area / 1e6
        dens = (pop.values / np.maximum(area.values, 1e-3))
        m["log_pop_density"] = np.log10(np.maximum(dens, 0.1))
        log("remoteness_supply: log10(pop/km2) from boundaries")
    return m, LOG
