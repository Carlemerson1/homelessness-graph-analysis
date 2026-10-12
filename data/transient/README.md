# Transient Homelessness Drivers

## Overview
This folder contains transient homelessness driver data. Documentation of changes/notes here.

---

## Change Log
*Newest changes go at the top.*

*   **[2026-10-12]** - **[Carl]**
    *   *What changed:* Cleaned Disaster Dollar Database (DDD) disaster records.
        *   Filtered on `incident_start` year 2018–2024 (2018 = lead year), not `year`; fixed the earlier 2018–2026 range.
        *   Mapped incident types to NRI hazard codes (`hrcn`, `ifld`, `wfir`, `trnd`, `erqk`, `cold`) so DDD joins directly to NRI. Added Coastal Storm to `hrcn`.
        *   Dropped PA columns (PA funds government infrastructure, not households) and derived ratios (`ihp_eligibility_rate`, `ihp_average_award`), which get recomputed after aggregation.
        *   **Limitation:** DDD reports each disaster per state, not per county. County-level IHP will come from OpenFEMA Housing Assistance (Owners/Renters) data; DDD supplies event metadata, response speed and state-level CDBG-DR/SBA.
    *   *Affected files:* `ddd_clean.R`, `ddd_disasteraid_state_2018-2024.csv`

*   **[2026-10-10]** - **[Carl]**
    *   *What changed:* [e.g., imported disaster dollar data for US 2018-2024, filtered out some disaster types & funding program data. Details in data dictionary.]
    *   *Affected files:* `ddd_national_2015-2026.csv`

<!-- Example template

*   **[YYYY-MM-DD]** - **[Name]**
    *   *What changed:* [e.g., updated fema risk index]
    *   *Affected files:* `file.csv`

--->

---

## Naming Conventions
To keep tracking simple across different sources, use this lowercase, snake_case format:
`[source]_[metric/indicator]_[geography/year(s)].[ext]`

**Examples:**
*   `mit_livingwage_nc_2026.csv` (MIT Living Wage data for North Carolina)
*   `ipums_cps_housing_2025.dat` (IPUMS Current Population Survey housing variables)
*   `hud_pit_counts_national_2019-2024.xlsx` (HUD Point-in-Time counts)