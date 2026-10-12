# Transient Homelessness Drivers

## Overview
This folder contains transient homelessness driver data. Documentation of changes/notes here.

---

## Change Log
*Newest changes go at the top.*

*   **[2026-10-12]** - **[Carl]**
    *   *What changed:* Cleaned and merged FEMA IHP Housing Assistance (renters + owners) to one row per disaster × county.
        *   Aggregated ZIP-level records to county; matched FEMA county names to FIPS using the cleaned declarations file (same naming per disaster). Updated `dds_clean.R` to keep `state` and `designatedArea` for this.
        *   Kept only disasters in our cleaned declarations (DR, 2018–2024, our hazard set).
        *   Kept housing assistance only (repair/replace + rental); dropped Other Needs Assistance, grant brackets and inspection detail.
        *   Renter and owner severe-damage counts use different FEMA definitions (degree-of-damage rating vs. inspected $ > 30k), so they aren't summed.
    *   *Affected files:* `dds_clean.R`, `ihp_clean.R`, `fema_ihp_housing_county_2018-2024.csv`

*   **[2026-10-12]** - **[Carl]**
    *   *What changed:* Cleaned FEMA Disaster Declarations Summaries (v2) to one row per disaster × county.
        *   Kept major disasters (`DR`) only, consistent with DDD; dropped emergency (`EM`) and fire management (`FM`).
        *   Assigned hazards from `designatedIncidentTypes` (falling back to `incidentType`), so floods/tornadoes declared under a primary "Severe Storm" type are not lost. One `hz_*` flag per hazard, using NRI hazard codes.
        *   `ia_declared` = `ihProgramDeclared | iaProgramDeclared` (FEMA's recommended definition of Individual Assistance).
        *   Expanded "Statewide" designations to all counties in that state (county list from NRI); dropped tribal requests and rows without a county code.
        *   Added `days_to_declaration` (incident start → declaration) as a response-speed measure.
        *   Filtered on incident begin year 2018–2024, territories excluded.
    *   *Affected files:* `dds_clean.R`, `fema_declarations_county_2018-2026.csv`

*   **[2026-10-12]** - **[Carl]**
    *   *What changes:* Added fema disaster declaration summary records
        *   See https://www.fema.gov/openfema-data-page/disaster-declarations-summaries-v2 for data dictionary
    *   *Affected files:* `DisasterDeclarationSummaries.csv`

*   **[2026-10-12]** - **[Carl]**
    *   *What changed:* Cleaned NY Fed records
        *   Built the event-type map from the actual unique values in the data. Excluded wind types (High/Strong/Thunderstorm Wind) to stay consistent with dropping NRI `SWND`.
        *   Reassigned events to `hrcn` when they share an `episode_id` with a tropical system, since NOAA splits hurricane damage across flood, tornado and wind types.
    *   *Affected files:* `ddd_clean.R`, `ny_fed_disasterloss_county_2018-2026.csv`

*   **[2026-10-12]** - **[Carl]**
    *   *What changed:* Cleaned Disaster Dollar Database (DDD) disaster records.
        *   Filtered on `incident_start` year 2018–2024 (2018 = lead year), not `year`; fixed the earlier 2018–2026 range.
        *   Mapped incident types to NRI hazard codes (`hrcn`, `ifld`, `wfir`, `trnd`, `erqk`, `cold`) so DDD joins directly to NRI. Added Coastal Storm to `hrcn`.
        *   Dropped PA columns (PA funds government infrastructure, not households) and derived ratios (`ihp_eligibility_rate`, `ihp_average_award`), which get recomputed after aggregation.
        *   **Limitation:** DDD reports each disaster per state, not per county. County-level IHP will come from OpenFEMA Housing Assistance (Owners/Renters) data; DDD supplies event metadata, response speed and state-level CDBG-DR/SBA.
    *   *Affected files:* `ddd_clean.R`, `ddd_disasteraid_state_2018-2026.csv`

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