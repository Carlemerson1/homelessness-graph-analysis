# Persistent Homelessness Drivers

## Overview
This folder contains persistent homelessness driver data. Documentation of changes/notes here.

---

## Change Log
*Newest changes go at the top.*

*   **[2026-10-12]** - **[Carl]**
    *   *What changed:* Moved the typology to county level, so NRI features are now final at the county level.
        *   Added building loss rates `alrb_<hazard>` = `ealb_<hazard>` / `buildvalue` for each hazard group.
        *   No population weighting: each county is its own unit, so `afreq_cold` and `resl_value` are used as-is. Weighting only comes back if we aggregate counties to CoCs.
        *   Kept the `ealb_*` dollar columns. We need expected loss in dollars as the denominator for the loss-surprise metric (realized / expected).
        *   Renamed the output to `nri_hazardrisk_county.csv` (it now has rates, not just loss components).
        *   PIT counts are still reported by CoC, so the outcome analysis will need a county → CoC mapping!
        * **READ DATA DICTIONARY NOTES - WE PROBABLY NEED TO DO SOME FEATURE TRANSFORMS DURING FV CONSTRUCTION**
    *   *Affected files:* `nri_clean.R`, `nri_hazardrisk_county.csv`

*   **[2026-10-12]** - **[Carl]**
    *   *What changed:* Cleaned FEMA National Risk Index (county table) into hazard features for the persistent partition.
        *   Read `STCOFIPS`/`STATEFIPS` as character and zero-padded them. Numeric parsing was dropping leading zeros (`01001` → `1001`), which would break joins.
        *   Added cold wave (`CWAV_`) back in. Winter exposure is a feature because cold is an exposure risk for unsheltered people, and cold wave belongs in that group with winter weather and ice storm.
        *   Hazard groups: hurricane + coastal flood, inland flood, wildfire, tornado, earthquake. Kept only building expected annual loss (`EALB`), since housing stock damage is our displacement mechanism. `EALP` values deaths and injuries, which is a different mechanism.
        *   Cold exposure is the summed annualized frequency of winter weather, cold wave and ice storm, *not dollar losses*. Cold doesn't damages buildings, but it does expose unsheltered homeless.
        *   Using `RESL_VALUE` (the raw community resilience value) instead of `RESL_SCORE`. The scores, ratings and percentiles are rank transforms, and `SPCTL` ranks within each state, so neither compares cleanly across states.
        *   Dropped SOVI because it's built largely from ACS variables already in our persistent ACS features, so including it would double-count.
        *   Dropped the composite `RISK_*` / `EAL_*` columns because they include hazards we excluded.
        *   Saved summable parts (losses, building value, population) instead of rates. Rates have to be recomputed after the county → CoC crosswalk, because averaging county rates gives the wrong answer.
    *   *Affected files:* `nri_clean.R`, `nri_hazardloss_county.csv`

<!-- Example template

*   **[YYYY-MM-DD]** - **[Name]**
    *   *What changed:* [e.g., updated mit living wage]
    *   *Affected files:* `file.csv`

--->



---

## Naming Conventions
To keep tracking simple across different sources, use this lowercase, snake_case format:
`[source]_[metric/indicator]_[geography/year].[ext]`

**Examples:**
*   `mit_livingwage_nc_2026.csv` (MIT Living Wage data for North Carolina)
*   `ipums_cps_housing_2025.dat` (IPUMS Current Population Survey housing variables)
*   `hud_pit_counts_national_2024.xlsx` (HUD Point-in-Time counts)
