#!/usr/bin/env bash
# Fetch the three inputs into stri/data/ . Run from the stri/ directory.
set -e; mkdir -p data

# 1. CSO Census 2022 SAPS, Electoral Division level (3,420 EDs) — verified URL
curl -L -o data/SAPS_2022_CSOED3270923.csv \
  "https://www.cso.ie/en/media/csoie/census/census2022/SAPS_2022_CSOED3270923.csv"

# Glossary (variable definitions), for reference
curl -L -o data/SAPS_2022_glossary.xlsx \
  "https://www.cso.ie/en/media/csoie/census/census2022/Glossary_Saps_2022_REVISED_21102024.xlsx"

# 2. Pobal HP Deprivation Index 2022, ED level — grab the CSV/XLSX resource from:
#    https://data.gov.ie/dataset/pobal-hp-deprivation-index-scores-2022
#    Save it as data/pobal_hp_ed_2022.csv (or .xlsx and update config.yaml)
echo ">> Download Pobal ED file manually from data.gov.ie (link above) -> data/pobal_hp_ed_2022.csv"

# 3. ED boundaries: Tailte Éireann Open Data Portal, 'CSO Electoral Divisions -
#    National Statistical Boundaries - 2022' (use the GENERALISED version; export GeoJSON):
#    https://data-osi.opendata.arcgis.com/  -> save as data/cso_ed_2022.geojson
echo ">> Download ED boundaries (generalised GeoJSON) from data-osi.opendata.arcgis.com -> data/cso_ed_2022.geojson"

# Optional (v0.2): SA-level SAPS incl. 6-way Urban/Rural classification
# curl -L -o data/SAPS_2022_SA.csv "https://www.cso.ie/en/media/csoie/census/census2022/SAPS_2022_Small_Area_UR_171024.csv"

echo "Then: python run_all.py"
