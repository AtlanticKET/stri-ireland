# STRI Methods Protocol (v0.3) — Structural Telemedicine Readiness Index, Ireland

Authoritative methods live in the manuscript; this file mirrors it for the repository.

## 1. Aim
ED-level composite index of structural readiness for virtual care, classifying every
Electoral Division as feasible, fragile, or at risk of deepening inequality.

## 2. Design lineage
DERI/Lincolnshire (small-area digital-exclusion composites), Lam et al. 2020 and ADII
(demand-side capability constructs), 2SFCA/2SVCA (spatial accessibility), OECD-JRC
handbook (construction, uncertainty). Access framing: Levesque et al.

## 3. Geography & data
CSO Electoral Divisions 2022 (n = 3,420; not CSO Small Areas). Inputs: Census 2022 SAPS
(Themes 1, 5, 10, 12, 15; internet = T15_2_BB/T15_2_NO), Pobal HP 2022 ED relative
scores (join: ID then normalised name; coverage 99.9%), Tailte Éireann generalised
boundaries, HSE PCRS GMS register (2,722 GPs; 2,299 practices; 1,964 retained at
street/town geocode precision). Islands retained, never suppressed.

## 4. Framework
Readiness domains: connectivity; demographic capability (75+, one-person households,
low education as skills proxy); deprivation (Pobal HP, affordability proxy);
service/fallback capacity (GP 2SFCA: 30 km Gaussian decay, straight-line ITM distances,
geometric ED centroids, total-population demand, contract-headcount supply).
Need axis (held out): bad/very-bad health, disability, 75+.

## 5. Construction
Winsorise 1st/99th → min-max 0–100, readiness-oriented → domain = mean of members →
STRI = equal-weight mean of 4 domains. Fragility: min domain < 15 OR arithmetic−geometric
gap > 12 (thresholds pragmatic; 3×3 alternative grid reported in manuscript).

## 6. Typology
Tertiles of STRI × Need. Inequality-deepening risk = low readiness ∧ high need; priority
overlay = also HP < −10 (≈ most-deprived decile; alternative cutoffs reported). Fragile =
low/mid readiness otherwise; Feasible (± fragile flag) = high readiness. LISA: local
Moran's I, queen contiguity, 999 permutations, p < 0.05; neighbourless islands unclassified.

## 7. Sensitivity & robustness (all reproducible via sensitivity_checks.py et al.)
Domain composition (no-GP variant), age-75 overlap (readiness/need), quartile/quintile
schemes, fragility grid (10/15/20 × 8/12/15), HP cutoffs (−7.5/−10/−15/decile),
geometric aggregation, PCA weights (EVR ≥ 10%), Monte Carlo (500 Dirichlet draws,
α = 20), catchment size (15/45 km), road-network OSRM replication (ferry links as
represented in OSM, no schedules), manual geocode validation (30-case seeded sample,
locality-level criterion).

## 8. Limitations (abridged)
Ecological; household-reported broadband (no speed/latency/tariffs/devices); education
as skills proxy; geometric centroids; straight-line primary distances; GMS headcount ≠
WTE ≠ provider telehealth capability; partial-tier geocodes 60% locality accuracy.
