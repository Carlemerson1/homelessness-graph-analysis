# Data Directory Overview

This directory contains the raw and processed data used for this project. Below is an index of each subfolder, the sources of the data, and the primary data files included.

---

## [Persistent]
*Contains persistent driver data.*

* **Files:**
  * `data/persistent/NRI_Table_Counties/nri_hazardrisk_county_2025.csv` - county level

---

## [Transient]
*Contains transient driver data.*

* **Files:**
  * `disaster_dollar_database/ddd_national_2018-2024.csv` - state level
  * `data/transient/fema_dds/fema_declarations_county_2018-2026.csv` - county level
  * `data/transient/fema_ihp/fema_ihp_housing_county_2018-2026.csv` - county level
  * `data/transient/ny_fed/nyfed_disasterloss_county_2018-2026.csv` - in gitignore, large file, county level
---

## General Notes
* **Data Format:** Most tabular data is stored in `.csv` format using `UTF-8` encoding.
* **Updates:** Look in subfolder readmes
