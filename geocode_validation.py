"""Geocode validation. Step 1: python3 geocode_validation.py
  -> geocode_validation_sample.csv (10 per precision tier, with Google Maps links).
Open it, follow each link, set correct_yn to y/n (correct = pin within the right
town/townland and plausibly at the practice).
Step 2: python3 geocode_validation.py --score  -> accuracy by tier for the manuscript."""
import sys, pandas as pd

F = "geocode_validation_sample.csv"
if "--score" in sys.argv:
    d = pd.read_csv(F)
    d["ok"] = d.correct_yn.astype(str).str.lower().str.startswith("y")
    print(d.groupby("geo_quality").ok.agg(["sum","count"]).assign(pct=lambda x: (100*x["sum"]/x["count"]).round(0)))
    print(f"overall: {100*d.ok.mean():.0f}% ({int(d.ok.sum())}/{len(d)})")
else:
    pr = pd.read_csv("gp_practices_geo.csv").dropna(subset=["lat","lon"])
    s = (pr[pr.geo_quality.isin(["full","partial","town"])]
         .groupby("geo_quality", group_keys=False)
         .apply(lambda g: g.sample(min(10, len(g)), random_state=42)))
    s = s[["address","lho","geo_quality","lat","lon"]].copy()
    s["gmaps"] = "https://www.google.com/maps?q=" + s.lat.astype(str) + "," + s.lon.astype(str)
    s["correct_yn"] = ""
    s.to_csv(F, index=False)
    print(f"wrote {F} ({len(s)} rows) - fill correct_yn, then rerun with --score")
