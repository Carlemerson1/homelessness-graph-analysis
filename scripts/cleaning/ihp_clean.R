# FEMA IHP Housing Assistance (renters + owners) - cleaning
library(tidyverse)

# disaster x county lookup: declarations use the same FEMA county naming as the HA files
dds <- read_csv("data/transient/fema_dds/fema_declarations_county_2018-2026.csv",
                col_types = cols(stcofips = "c"))
lookup   <- dds |> distinct(disasterNumber, state, designatedArea, stcofips)
incident <- dds |> summarise(incident_begin = min(incidentBeginDate), .by = disasterNumber)

# zip -> county totals, restricted to our cleaned declarations (DR, 2018-2024, our hazards)
read_ha <- function(path, ...) {
  read_csv(path, col_types = cols(zipCode = "c")) |>
    semi_join(dds, by = "disasterNumber") |>
    summarise(..., .by = c(disasterNumber, state, county)) |>
    left_join(lookup, by = c("disasterNumber", "state", "county" = "designatedArea"))
}

renters <- read_ha("data/transient/fema_ihp/HousingAssistanceRenters.csv",
  reg_renter    = sum(validRegistrations, na.rm = TRUE),
  severe_renter = sum(totalWithMajorDamage, na.rm = TRUE) + sum(totalWithSubstantialDamage, na.rm = TRUE),
  ha_renter     = sum(rentalAmount, na.rm = TRUE))

owners <- read_ha("data/transient/fema_ihp/HousingAssistanceOwners.csv",
  reg_owner    = sum(validRegistrations, na.rm = TRUE),
  severe_owner = sum(femaInspectedDamageGreaterThan30000, na.rm = TRUE),
  damage_owner = sum(totalDamage, na.rm = TRUE),
  ha_owner     = sum(repairReplaceAmount, na.rm = TRUE) + sum(rentalAmount, na.rm = TRUE))

# county names that failed to match -- inspect before trusting the output
bind_rows(renters, owners) |> filter(is.na(stcofips)) |> distinct(disasterNumber, state, county) |> print(n = 50)

ha <- full_join(renters |> filter(!is.na(stcofips)) |> select(-state, -county),
                owners  |> filter(!is.na(stcofips)) |> select(-state, -county),
                by = c("disasterNumber", "stcofips")) |>
  mutate(across(-c(disasterNumber, stcofips), \(x) replace_na(x, 0))) |>
  left_join(incident, by = "disasterNumber") |>
  relocate(disasterNumber, stcofips, incident_begin)

source("scripts/utils/ct_harmonize.R")
ha <- ha |> mutate(stcofips = ct_harmonize(stcofips))

stopifnot(!anyDuplicated(select(ha, disasterNumber, stcofips)))

write_csv(ha, "data/transient/fema_ihp/fema_ihp_housing_county_2018-2026.csv")