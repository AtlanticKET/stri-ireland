# STRI Methods Protocol (v0.1) — Small-area Telemedicine Readiness Index for Ireland

## 1. Aim
Construct a small-area composite index of population readiness for virtual care in
Ireland, and classify every area as **feasible**, **fragile**, or at risk of
**deepening inequality**, to inform equitable virtual-care rollout (Sláintecare,
All-Islands Virtual Care).

## 2. Design lineage
Hybrid of: (a) GMCA **DERI** and the Lincolnshire Digital Health Toolkit —
small-area digital-exclusion composites over deprivation/demography/connectivity,
min-max normalised, weighted-sum, factor-analysis weighting variant; (b) **ADII**
conceptual dimensions (access, affordability, ability); (c) **Lam et al. 2020**
telemedicine-unreadiness (disability + inexperience) defining the demand-side
barrier construct; (d) **OECD-JRC** composite-indicator handbook for construction
and uncertainty analysis; (e) **2SFCA/2SVCA** literature for physical-vs-virtual
access equity comparison (v0.2).

## 3. Geography & data
CSO Electoral Divisions 2022 (n=3,420); upgrade path to Small Areas (n=18,919;
Pobal SA scores on licence). Inputs: CSO Census 2022 SAPS (Themes 1, 5, 10, 12, 15),
Pobal HP Deprivation Index 2022 (ED, open), Tailte Éireann ED boundaries. Islands:
retained as own EDs; report separately, never suppressed.

## 4. Framework: 4 readiness domains + separate need axis
| Domain | Indicators (direction) |
|---|---|
| Connectivity | % households broadband (+), % no internet (−) |
| Demographic capability | % 75+ (−), % one-person households (−), % ≤ lower-secondary education (−, skills proxy) |
| Affordability/deprivation | Pobal HP 2022 relative score (+) |
| Remoteness/supply | log population density (+) [v0.2: GP 2SFCA + 2SVCA] |

**Need axis (not in composite):** % bad/very bad self-rated health, % disability, % 75+.
Keeping need out of readiness avoids conflating demand with capability and enables
the equity cross-classification.

## 5. Construction (JRC steps)
Winsorise 1st/99th → min-max 0–100, readiness-oriented → domain = mean of members →
STRI = weighted mean of domains (equal weights default, DERI-style).
Robustness: (i) PCA-derived weights variant; (ii) z-score and rank normalisation
variants; (iii) Monte Carlo — 500 Dirichlet perturbations of weights → per-ED rank
90% interval and class-stability; (iv) geometric-mean aggregation (compensability check).

## 6. Typology
Tertiles of STRI × tertiles of Need:
- **Inequality-deepening risk** = low readiness ∧ high need (double burden);
  *priority* overlay where also HP < −10.
- **Fragile** = low/mid readiness otherwise, **or** any ED with a binding constraint:
  min domain score < 25 or arithmetic−geometric gap > 8 (adequate average masking a
  single point of failure — Liebig logic).
- **Feasible** = high readiness (flagged *feasible-fragile* if binding constraint).
Spatial structure: Local Moran (LISA, queen contiguity, p<0.05) hot/cold clusters.
All thresholds live in `config.yaml` for stakeholder co-design (PPIE).

## 7. Validation & limitations
Validate against HSE virtual-care utilisation (attend-anywhere/virtual OPD volumes;
coarser geography acceptable) and island primary-care experience. Limitations:
no census digital-skills measure (education proxy, as DERI); ecological index — not
individual-level triage; density is a weak supply proxy until v0.2 (GP 2SFCA/2SVCA
with HSE GMS GP list; NBP amber/blue premises; ComReg mobile coverage); Pobal ED
scores are population-weighted SA aggregates; internet access is household-reported.

## 8. Outputs & positioning
National ED maps (STRI choropleth, 4-class typology, bivariate readiness×need, LISA),
open CSV, reproducible pipeline. First national small-area telemedicine readiness
index for Ireland; direct policy hook: no equivalent exists, and Irish evidence
already shows rural broadband coverage rises with affluence — i.e., untargeted
virtual care can be regressive. Candidate venues: JMIR/PLOS Digital Health, BMJ
Open, Int J Health Geographics.
