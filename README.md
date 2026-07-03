# STRI — Structural Telemedicine Readiness Index for Ireland (v0.3)

Electoral Division-level (n=3,420) composite readiness index + virtual-care typology
(**Feasible / Fragile / Inequality-deepening risk**) for the Republic of Ireland.
Design lineage: DERI/Lincolnshire small-area digital-exclusion composites, ADII domain
structure, Lam et al. telemedicine-unreadiness, OECD-JRC composite-indicator methodology,
2SFCA/2SVCA accessibility literature. Full methods: `PROTOCOL.md` and the manuscript.

## Domains (v0.3)
1. **Connectivity** — % households broadband (T15_2_BB), % no internet (T15_2_NO)
2. **Demographic capability** — % 75+, % one-person households, % ≤ lower-secondary education
3. **Deprivation (affordability proxy)** — Pobal HP 2022 relative score
4. **Service/fallback capacity** — GP spatial accessibility (2SFCA, 30 km Gaussian decay,
   GMS register supply); replaces the v0.1 population-density proxy

Need axis (held out of the composite): % bad/very bad health, % disability, % 75+.
Fragility flags: minimum domain score < 15 or arithmetic−geometric domain-mean gap > 12.

## Data provenance
| Input | Source | Acquisition |
|---|---|---|
| Census 2022 SAPS (ED) | CSO | auto-download (`download_data.sh`); open |
| Pobal HP 2022 (ED) | data.gov.ie | manual download; open (SA level requires licence) |
| ED boundaries 2022 (generalised 20 m) | Tailte Éireann | manual GeoJSON export; open |
| GMS GP register | HSE PCRS (PDF) | manual download; parsed to CSV in-pipeline |
| OSM Ireland extract | Geofabrik | optional, for road-network sensitivity |

No raw third-party data are redistributed in this repository; derived ED-level outputs are.

## Run
```bash
pip install -r requirements.txt
bash download_data.sh          # + 2 manual downloads (URLs in script)
python3 run_all.py             # index, typology, maps, REPORT.md
python3 interpret.py           # drivers, county table, priority EDs
python3 sensitivity_checks.py  # reproduces all manuscript sensitivity statistics
```
Optional: `catchment_sensitivity.py` (15/45 km), `geocode_validation.py`,
`travel_time_2sfca.py` (road-network 2SFCA via local OSRM; setup in file header).

## Outputs (`outputs/`)
`stri_ed.csv` (per-ED indicators, domain scores, STRI, need, fragility, Monte-Carlo rank
intervals, typology), 5 maps (PNG), interactive HTML map, `REPORT.md` audit trail.

## Cite
Tagged release v0.3 / Zenodo DOI: [add after minting]. Licence: MIT.
