# Disaster Dollar Database - cleaning
library(tidyverse)

d <- read_csv("data/transient/disaster_dollar_database/disaster_dollar_database_2026_05_31.csv")

# FEMA incident type -> NRI hazard code (matches nri_hazardrisk_county.csv)
hazard_map <- c(
  "Hurricane" = "hrcn", "Tropical Storm" = "hrcn", "Tropical Depression" = "hrcn", "Coastal Storm" = "hrcn",
  "Flood" = "ifld", "Dam/Levee Break" = "ifld",
  "Fire" = "wfir", "Tornado" = "trnd", "Earthquake" = "erqk",
  "Winter Storm" = "cold", "Snowstorm" = "cold", "Severe Ice Storm" = "cold", "Freezing" = "cold"
)

ddd <- d |>
  mutate(hazard = unname(hazard_map[incident_type]),
         incident_start = as.Date(incident_start)) |>
  filter(!is.na(hazard), year(incident_start) %in% 2018:2026) |>
  select(incident_number, event, state, incident_type, hazard,
         incident_start, incident_end, declaration_date, days_to_declaration_from_start,
         valid_ihp_applications, eligible_ihp_applications, ihp_total,
         cdbg_dr_allocation, sba_total_approved_loan_amount)

stopifnot(!anyDuplicated(select(ddd, incident_number, state)))

write_csv(ddd, "data/transient/disaster_dollar_database/ddd_disasteraid_state_2018-2026.csv")