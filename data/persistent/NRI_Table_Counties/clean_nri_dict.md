# Data Dictionary: `nri_hazardrisk_county.csv`

**Source:** FEMA National Risk Index (NRI), county table (`NRI_Table_Counties.csv`), Dec 2025 release
**Produced by:** `nri_clean.R`
**Unit:** one row per U.S. county (50 states + DC; territories excluded)
**Key:** `stcofips`

> **Note:** NRI values are long-run climatological expectations, not realized 2019–2024 events. The Dec 2025 release includes some events from inside our study window, so treat these as persistent (baseline) features only.

## Variables

| Variable | Type | Units | Definition | NRI source column(s) | Role |
|---|---|---|---|---|---|
| `stcofips` | chr | — | 5-digit state+county FIPS, zero-padded | `STCOFIPS` | key |
| `nri_ver` | chr | — | NRI release version | `NRI_VER` | metadata |
| `population` | dbl | persons | County population (2020 Census) | `POPULATION` | denominator |
| `buildvalue` | dbl | USD | Total building value | `BUILDVALUE` | denominator |
| `ealb_hrcn` | dbl | USD/yr | Expected annual building loss, hurricane + coastal flooding | `HRCN_EALB` + `CFLD_EALB` | component |
| `ealb_ifld` | dbl | USD/yr | Expected annual building loss, inland flooding | `IFLD_EALB` | component |
| `ealb_wfir` | dbl | USD/yr | Expected annual building loss, wildfire | `WFIR_EALB` | component |
| `ealb_trnd` | dbl | USD/yr | Expected annual building loss, tornado | `TRND_EALB` | component |
| `ealb_erqk` | dbl | USD/yr | Expected annual building loss, earthquake | `ERQK_EALB` | component |
| `alrb_hrcn` | dbl | share/yr | Building loss rate, hurricane + coastal: `ealb_hrcn / buildvalue` | derived | **feature** |
| `alrb_ifld` | dbl | share/yr | Building loss rate, inland flood: `ealb_ifld / buildvalue` | derived | **feature** |
| `alrb_wfir` | dbl | share/yr | Building loss rate, wildfire: `ealb_wfir / buildvalue` | derived | **feature** |
| `alrb_trnd` | dbl | share/yr | Building loss rate, tornado: `ealb_trnd / buildvalue` | derived | **feature** |
| `alrb_erqk` | dbl | share/yr | Building loss rate, earthquake: `ealb_erqk / buildvalue` | derived | **feature** |
| `afreq_cold` | dbl | events/yr | Annualized frequency, winter weather + cold wave + ice storm | `WNTW_AFREQ` + `CWAV_AFREQ` + `ISTM_AFREQ` | **feature** |
| `resl_value` | dbl | index | Community resilience, raw value (higher = more resilient) | `RESL_VALUE` | **feature** |

## Notes
- **Transform before clustering:** `alrb_*` values are tiny fractions (often around 1e-5), so `log1p` does almost nothing to them. Use `log(x + c)` with `c` = half the smallest positive value for each hazard, then standardize all features.
- **Zeros:** NA hazard losses are set to 0 (the hazard doesn't apply, e.g. hurricane in inland counties). Expect many zeros in `alrb_hrcn` and `alrb_erqk`.
- **Missing values:** `resl_value` NAs are left as NA; impute or drop before building the graph.
- **Connecticut:** check whether `stcofips` uses the 2022 planning regions (`091xx`) or the legacy counties (`09001`–`09015`), and match whatever ACS and the other sources use.
- **Excluded:** scores, ratings and percentiles (rank-based, and the state percentiles can't be compared across states); SOVI (built from ACS variables we already have); composite risk/EAL; avalanche, landslide, lightning, strong wind, tsunami, heat wave, volcanic, hail and drought.