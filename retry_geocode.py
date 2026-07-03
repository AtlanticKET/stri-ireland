"""Re-geocode only the weak rows (failed or county-level) with address cleaning
and LHO-based locality hints. Resumable via same .geocache.json.
Run: python3 retry_geocode.py   (~25 min)"""
import csv, json, os, re, time, urllib.parse, urllib.request

CACHE = ".geocache.json"
cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
FIX = {"DUNLAOGHAIRE": "DUN LAOGHAIRE", "SANYFORD": "SANDYFORD", "ROSCOMMO": "ROSCOMMON",
       "CO.DUBLIN": "CO. DUBLIN", " RD,": " ROAD,", " CTR": " CENTRE", " MED ": " MEDICAL "}
CO = re.compile(r"\b(CO\.?|COUNTY)\s|\bDUBLIN\s?\d|\bCORK\b|\bGALWAY\b|\bLIMERICK\b|\bWATERFORD\b", re.I)

def clean(a, lho):
    a = re.sub(r"\b(UNIT|SUITE|BLOCK)\s*\w{1,4},?\s*", "", a, flags=re.I)
    a = re.sub(r"\b\d?(ST|ND|RD|TH)\s+FLOOR,?\s*", "", a, flags=re.I)
    for k, v in FIX.items(): a = a.replace(k, v)
    if not CO.search(a): a += f", {lho}"
    return re.sub(r"\s+", " ", a).strip(", ")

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

rows = list(csv.DictReader(open("gp_practices_geo.csv")))
todo = [r for r in rows if r["geo_quality"] in ("failed", "county")]
print(f"retrying {len(todo)} of {len(rows)}")
for i, r in enumerate(todo):
    c = clean(r["address"], r["lho"])
    hit, q = query(c), "full"
    if not hit:
        toks = [t.strip() for t in c.split(",") if t.strip()]
        if len(toks) > 1: hit, q = query(", ".join(toks[1:])), "partial"
    if not hit:
        hit, q = query(", ".join(toks[-2:]) if len(toks) > 1 else f"{toks[0]}, {r['lho']}"), "town"
    if not hit:
        hit, q = query(f"{r['lho']}, Ireland"), "lho"
    if hit:
        r["lat"], r["lon"], r["geo_quality"] = hit[0], hit[1], q
    if i % 25 == 0:
        print(f"{i}/{len(todo)}"); json.dump(cache, open(CACHE, "w"))

json.dump(cache, open(CACHE, "w"))
with open("gp_practices_geo.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
from collections import Counter
print("quality now:", dict(Counter(r["geo_quality"] for r in rows)))
