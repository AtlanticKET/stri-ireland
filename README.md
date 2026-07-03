# STRI — Small-area Telemedicine Readiness Index for Ireland (v0.1)

ED-level (n=3,420) composite readiness index + virtual-care typology
(**Feasible / Fragile / Inequality-deepening risk**), built to international best
practice: DERI/Lincolnshire small-area digital-exclusion composites, ADII domain
structure, Lam et al. telemedicine-unreadiness construct, OECD-JRC composite-indicator
methodology, 2SVCA-style equity mapping. See `PROTOCOL.md`.

## Run
```bash
pip install pandas numpy scipy geopandas libpysal esda mapclassify folium pyyaml scikit-learn openpyxl
bash download_data.sh        # CSO SAPS auto; Pobal + boundaries: 2 manual clicks (URLs in script)
python run_all.py            # no data present? runs on synthetic fixture (pipeline self-verifies)
```

## Outputs (`outputs/`)
- `stri_ed.csv` — per-ED: 5 indicators + need measures, 4 domain scores, STRI (0-100),
  fragility metrics (min-domain, arith-geom gap), Monte-Carlo rank CI, typology class
- `map_stri.png`, `map_typology.png`, `map_bivariate.png` (readiness x need 3x3), `map_lisa.png`
- `stri_interactive.html` — folium map with ED tooltips
- `REPORT.md` — class summary, weight-sensitivity, column-resolution log (audit trail)

## Structure
- `config.yaml` — indicators, directions, weights, fragility thresholds, class rules (the co-design surface)
- `src/build_indicators.py` — SAPS/Pobal parsing with candidate-list column resolution + logging
- `src/build_index.py` — winsorise, normalise, aggregate; PCA weight variant; Dirichlet Monte Carlo
- `src/typology.py` — tertile grid classification, fragility flags, LISA clusters
- `src/maps.py`, `src/make_fixture.py`, `run_all.py`

## Known v0.1 limits (see PROTOCOL.md §7)
Remoteness domain = log population density (v0.2: GP 2SFCA/2SVCA with HSE GMS GP list +
NBP amber/blue premises). No digital-skills measure exists in the Irish census — low
education is the proxy (as in DERI). Pobal join is id-then-name with coverage reported;
inspect `REPORT.md` after first real run.
