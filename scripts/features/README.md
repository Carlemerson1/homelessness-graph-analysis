# Feature Blocks

## Overview
Each script in this folder builds one feature block at the county level and writes it to `data/features/`. Blocks are joined, transformed and standardized in `fv_assemble.R` (not here), so all blocks get identical treatment and block weights live in one place.

## Methodology: One Graph Per Year, Cumulative Features (PROPOSAL)
We build one similarity graph per year (2019–2024) and combine them, so the typology can reflect *when* communities were hit (as opposed to whether or not). Every transient feature in year t measures how far a county has drifted from its baseline by year t. Event-type shocks (disasters) are summed from 2018 through t; continuous shocks (rent, unemployment) are the level in t minus the 2019 level. The persistent block is the 2019 baseline and is the same in every year's graph.

Cumulative values only go up, so a shock persists as a signal instead of flashing for one year and then reversing (+X then −X) the way year-over-year differences do. Two counties hit by similar hurricanes in 2020 and 2021 look alike from 2021 onward, and the year they converge marks when the shock arrived. Dropping a graph year (e.g., 2020, where ACS is interpolated) loses no disaster information, because later years still include those events.

Two consequences to handle in `fv_assemble.R`: (1) cumulative totals grow over time, so standardize within each year, otherwise later graphs mostly reflect overall magnitude; (2) earlier shocks appear in more yearly graphs, so a simple average of the yearly graphs weights them more heavily. That's defensible (a longer time since a shock means more time to affect homelessness), but year weights should be a deliberate choice. Cumulative features never go down, so they can't show recovery; recovery is the outcome (PIT counts) and stays out of the features by design.

---

## Transient: Natural Disasters (`fv_transient_disaster.R`)

**Unit:** county (`stcofips`) × graph year (2019–2024)
**Study window:** events from 2018–2024 (`yrs`, 2018 = lead year); graph years set by `graph_yrs`. Source files may contain 2018–2026; everything outside `yrs` is dropped, and events are dated by incident start.

**Outputs:**
*   `data/features/outputs/fv_transient_disaster_county_year.csv` — tier 1, one row per county × graph year (graph input)
*   `data/features/outputs/fv_transient_disaster_tier2_county.csv` — tier 2, one row per exposed county (sub-clustering input)
*   `data/features/outputs/panel_disaster_county_year.csv` — raw yearly (not cumulative) values, 2018–2024 (effect layer)

**Inputs:**
*   `nri_hazardrisk_county.csv` — FEMA NRI **Dec 2025 release**; supplies population (2020 Census) and building value (denominators)
*   `fema_ihp_housing_county_2018-2024.csv` — FEMA Housing Assistance (renters + owners)
*   `fema_declarations_county_2018-2024.csv` — FEMA declarations (DR, our hazards)
*   `nyfed_disasterloss_county_2018-2024.csv` — NOAA-based property damage (Housing weights)

### Tier 1: Cumulative exposure (all counties, each graph year)
Every value is cumulative from 2018 through `year`.

| Feature | Definition | Source |
|---|---|---|
| `dis_severe_renter_pk` | Renters with major/substantial damage per 1k residents | IHP renters / NRI pop |
| `dis_ha_pc` | Housing assistance $ (renter rental + owner repair/rental) per capita | IHP / NRI pop |
| `dis_dmg_rate` | Realized property damage / building value, excluding cold hazards | NY Fed / NRI |
| `dis_n_ia_decl` | Number of IA-declared disasters | DDS |
| `dis_cold_events_py` | NOAA cold events per year elapsed since 2018 | NY Fed |

### Tier 2: Shock character + response (exposed counties only)
One row per county that received any FEMA housing assistance in 2018–2024. Use it only to sub-cluster within exposed counties; never fill it with zeros or imputed values for the full sample. It summarizes the whole window, so don't attach it to individual graph years: in the 2019 graph it would leak information from later years.

| Feature | Definition | Captures |
|---|---|---|
| `dis_recency` | 2024 − housing-assistance-weighted mean incident year | Early vs. recent shock |
| `dis_peak_share` | Largest single-year housing assistance ÷ total | One catastrophe vs. repeated hits |
| `dis_renter_share` | Renter share of FEMA registrations | Who was hit |
| `dis_aid_coverage` | Owner housing assistance ÷ FEMA-verified owner damage | Response generosity |
| `dis_days_to_decl` | Mean days from incident start to declaration | Response speed |

### Design notes
*   **Denominators come from NRI** (2020 Census population and building value), so this block doesn't depend on ACS.
*   **Hazards are pooled.** Hazard identity is already in the NRI persistent block; splitting here would add about 20 sparse columns.
*   **DDD is not used.** It's state-level, and the FEMA county files replace it.
*   **No transforms here.** Dollar and rate features are heavily skewed and zero-inflated; apply `log(x + c)` (c = half the smallest positive value) and standardize within each year in `fv_assemble.R`.

### Limitations
*   **Response features are mediators:** aid coverage and declaration speed partly depend on damage severity. Fine for describing types; don't treat them as exogenous causes in the effect layer.
*   **Declaration speed** mostly reflects state request timing and the federal process, not local capacity.
*   **Aid coverage is owners only;** renters have no FEMA damage $ to divide by.
*   **NOAA damages** are rough National Weather Service estimates. Read zeros as "not reported", not "no damage".
*   **No earthquakes in NOAA;** earthquake exposure only shows up through FEMA declarations and IHP.
*   **Denominator vintage:** NRI building value comes from the Dec 2025 release, so it reflects building stock after the study window, including rebuilding after 2018–2024 disasters. `dis_dmg_rate` is therefore slightly understated in counties that rebuilt larger. Population is fixed at the 2020 Census, mid-window.

---

## Change Log
*Newest changes go at the top.*

*   **[2026-10-12]** - **Carl**
    *   *What changed:* Added an explicit 2018–2024 filter (`yrs`) in the feature script, since source files run through 2026. Cold events per year and recency now derive from `yrs` instead of hardcoded 7 / 2024. Documented the NRI Dec 2025 vintage of the denominators.
    *   *Affected files:* `fv_transient_disaster.R`, `README.md`

*   **[2026-10-12]** - **Carl**
    *   *What changed:* Built the natural-disaster transient block. Tier 1 (exposure, all counties) + tier 2 (shock character + response, exposed counties only), plus a county × year panel.
    *   *Affected files:* `fv_transient_disaster.R`, `fv_transient_disaster_county.csv`, `panel_disaster_county_year.csv`