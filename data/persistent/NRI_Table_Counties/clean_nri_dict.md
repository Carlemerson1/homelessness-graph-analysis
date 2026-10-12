# Data Dictionary: `nri_hazardloss_county.csv`

**Source:** FEMA National Risk Index (NRI), county table (`NRI_Table_Counties.csv`), Dec 2025 release
**Produced by:** `nri_clean.R`
**Unit:** one row per U.S. county (50 states + DC; territories excluded)
**Key:** `stcofips`

> **Note:** NRI values are long-run climatological expectations, not realized 2019–2024 events. The Dec 2025 release includes some events from inside our study window, so treat these as persistent (baseline) features only. See the change log.

## Variables

| Variable | Type | Units | Definition | NRI source column(s) | CoC aggregation |
|---|---|---|---|---|---|
| `stcofips` | chr | — | 5-digit state+county FIPS, zero-padded | `STCOFIPS` | join key to crosswalk |
| `nri_ver` | chr | — | NRI release version | `NRI_VER` | — |
| `population` | dbl | persons | County population (2020 Census) | `POPULATION` | sum |
| `buildvalue` | dbl | USD | Total building value in county | `BUILDVALUE` | sum |
| `ealb_hrcn` | dbl | USD/yr | Expected annual building loss, hurricane + coastal flooding | `HRCN_EALB` + `CFLD_EALB` | sum |
| `ealb_ifld` | dbl | USD/yr | Expected annual building loss, inland flooding | `IFLD_EALB` | sum |
| `ealb_wfir` | dbl | USD/yr | Expected annual building loss, wildfire | `WFIR_EALB` | sum |
| `ealb_trnd` | dbl | USD/yr | Expected annual building loss, tornado | `TRND_EALB` | sum |
| `ealb_erqk` | dbl | USD/yr | Expected annual building loss, earthquake | `ERQK_EALB` | sum |
| `afreq_cold` | dbl | events/yr | Annualized frequency, winter weather + cold wave + ice storm | `WNTW_AFREQ` + `CWAV_AFREQ` + `ISTM_AFREQ` | population-weighted mean |
| `resl_value` | dbl | index | Community resilience, raw value (higher = more resilient) | `RESL_VALUE` | population-weighted mean |

## Derived features (computed after county → CoC aggregation)

| Feature | Formula | Transform |
|---|---|---|
| `alrb_<hazard>` | Σ `ealb_<hazard>` / Σ `buildvalue` | `log1p` |
| `afreq_cold` | Σ(w · pop · `afreq_cold`) / Σ(w · pop) | none |
| `resl_value` | Σ(w · pop · `resl_value`) / Σ(w · pop) | standardize |

*w = crosswalk allocation weight for county → CoC.*

## Notes
- **Missing values:** NA hazard losses are set to 0 (NRI leaves them NA when a hazard doesn't apply to a county, e.g. coastal flooding inland). `resl_value` NAs are left as NA.
- **Connecticut:** check whether `stcofips` uses the 2022 planning regions (`091xx`) or the legacy counties (`09001`–`09015`). ACS 2019–2021 and most CoC crosswalks use the legacy counties.
- **Rates aren't stored on purpose:** averaging county-level rates across a CoC gives the wrong answer, so rates are always recomputed from summed components.
- **Excluded:** scores, ratings and percentiles (rank-based, and the state percentiles can't be compared across states); SOVI (built from ACS variables we already have); composite risk/EAL (includes hazards we dropped); avalanche, landslide, lightning, strong wind, tsunami, heat wave, volcanic, hail and drought.