"""Geocode gp_practices.csv via OSM Nominatim (free, 1 req/s -> ~40 min for 2,299).
Run on your machine: python3 geocode.py
Writes gp_practices_geo.csv (adds lat/lon + match quality). Caches to .geocache.json
so it's resumable. Failures fall back to last address tokens (town, county).
"""
import csv, json, os, re, time, urllib.parse, urllib.request

CACHE = ".geocache.json"
cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}

def query(q):
    if q in cache: return cache[q]
    url = ("https://nominatim.openstreetmap.org/search?format=json&limit=1&countrycodes=ie&q="
           + urllib.parse.quote(q))
    req = urllib.request.Request(url, headers={"User-Agent": "STRI-research/0.1 (HIVE Lab, Univ. Galway)"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            j = json.loads(r.read().decode())
        cache[q] = [float(j[0]["lat"]), float(j[0]["lon"])] if j else None
    except Exception:
        cache[q] = None
    time.sleep(1.1)
    return cache[q]

rows = list(csv.DictReader(open("gp_practices.csv")))
out = []
for i, r in enumerate(rows):
    addr = re.sub(r"\s+", " ", r["address"])
    hit, quality = query(addr), "full"
    if not hit:  # fallback: last 2-3 comma tokens (town/county)
        toks = [t.strip() for t in addr.split(",") if t.strip()]
        hit, quality = query(", ".join(toks[-3:])), "town"
    if not hit:
        hit, quality = query(", ".join(toks[-2:])), "county"
    r["lat"], r["lon"] = (hit or [None, None])
    r["geo_quality"] = quality if hit else "failed"
    out.append(r)
    if i % 25 == 0:
        print(f"{i}/{len(rows)}  ok={sum(1 for x in out if x['lat'])}")
        json.dump(cache, open(CACHE, "w"))

json.dump(cache, open(CACHE, "w"))
with open("gp_practices_geo.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
    w.writeheader(); w.writerows(out)
print("done ->", "gp_practices_geo.csv",
      "| failed:", sum(1 for x in out if not x["lat"]))
