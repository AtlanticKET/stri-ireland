"""Run the full STRI pipeline. Uses real files in data/ if present; otherwise
runs on the synthetic fixture so every step stays verified end-to-end.
Usage: python run_all.py [--outdir outputs]"""
import argparse, os, sys, yaml
import pandas as pd, geopandas as gpd
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))
import build_indicators as BI, build_index as BX, typology as TY, maps as MP

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", default=os.path.join(os.path.dirname(__file__), "outputs"))
    a = ap.parse_args()
    os.makedirs(a.outdir, exist_ok=True)
    cfg = yaml.safe_load(open(os.path.join(os.path.dirname(__file__), "config.yaml")))
    dd = {k: os.path.join(os.path.dirname(__file__), v) for k, v in cfg["data"].items()
          if isinstance(v, str) and v.startswith("data/")}

    real = all(os.path.exists(p) for p in dd.values())
    if real:
        print("== REAL DATA MODE ==")
        saps = pd.read_csv(dd["saps_ed_csv"], low_memory=False, encoding="latin-1")
        pf = dd["pobal_ed_file"]
        pobal = pd.read_excel(pf) if pf.endswith((".xlsx", ".xls")) else pd.read_csv(pf, encoding="latin-1")
        geo = gpd.read_file(dd["ed_boundaries"])
        gk = next(c for c in ["GEOGID","ED_GUID","GUID","CSOED_34_1","ED_ID"] if c in geo.columns)
        geo = geo.rename(columns={gk: "GEOGID"})
        geo["GEOGID"] = geo["GEOGID"].astype(str)
        saps = saps.set_index(saps[cfg["data"]["join_key_saps"]].astype(str)) \
                   .loc[geo["GEOGID"]].reset_index(drop=True)  # align rows to geometry
    else:
        print("== FIXTURE MODE (no real files in data/) ==")
        from make_fixture import make
        saps, pobal, geo = make()

    df, log = BI.build(saps, pobal, cfg, geo=geo)
    import os as _os
    if _os.path.exists("data/ed_gp_access.csv"):
        _a = pd.read_csv("data/ed_gp_access.csv"); _a["ed_id"]=_a["ed_id"].astype(str)
        df["ed_id_l"]=df["ed_id"].astype(str).str.lower()
        df = df.merge(_a, left_on="ed_id_l", right_on="ed_id", how="left", suffixes=("","_y")).drop(columns=["ed_id_y","ed_id_l"])
        log.append("remoteness_supply: GP 2SFCA (30km gaussian) replaces density proxy")
    df, D, w = BX.build(df, cfg)
    df["need"] = BX.need_score(df, cfg)
    df = TY.classify(df, cfg)

    mc = BX.monte_carlo(D, w, cfg)
    df["rank_p5"], df["rank_p95"] = mc["rank_p5"], mc["rank_p95"]
    pw = BX.pca_weights(D)
    df["stri_pca"] = (D * pw).sum(axis=1).round(1)
    rank_shift = (df["stri"].rank() - df["stri_pca"].rank()).abs()

    gdf = geo.merge(df, left_on="GEOGID", right_on="ed_id", how="left")
    ls = TY.lisa(gdf, "stri")
    if ls is not None: gdf["lisa_stri"] = ls

    o = a.outdir
    df.to_csv(f"{o}/stri_ed.csv", index=False)
    MP.choropleth(gdf, "stri", "Small-area Telemedicine Readiness Index (0-100)", f"{o}/map_stri.png")
    MP.typology_map(gdf, cfg, f"{o}/map_typology.png")
    MP.bivariate_map(gdf, f"{o}/map_bivariate.png")
    if "lisa_stri" in gdf: MP.lisa_map(gdf, f"{o}/map_lisa.png")
    MP.interactive(gdf, cfg, f"{o}/stri_interactive.html")

    with open(f"{o}/REPORT.md", "w") as f:
        f.write(f"# STRI run report ({'real' if real else 'fixture'} data)\n\n")
        f.write(f"EDs: {len(df)} | domain weights: {dict(w.round(3))}\n\n")
        f.write("## Typology\n" + TY.summary(df).to_markdown(index=False) + "\n\n")
        f.write(f"PCA-weight variant: {dict(pw.round(3))}; median |rank shift| vs equal "
                f"weights = {rank_shift.median():.0f} of {len(df)} "
                f"(p90 = {rank_shift.quantile(.9):.0f})\n\n")
        f.write(f"Fragility-flagged EDs: {int(df['fragility_flag'].sum())} "
                f"({100*df['fragility_flag'].mean():.0f}%)\n\n")
        f.write("## Column resolution log\n" + "\n".join(f"- {l}" for l in log) + "\n")
    print(f"Done -> {o}/ (REPORT.md, stri_ed.csv, 4 maps, interactive html)")

if __name__ == "__main__":
    main()
