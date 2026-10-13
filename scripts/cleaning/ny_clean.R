library(tidyverse)
library(arrow) # lazy read

# NOAA Storm Events type -> NRI hazard code (matches nri_hazardrisk_county.csv & DDD)
hazard_map <- c(
  "Hurricane" = "hrcn", "Tropical Storm" = "hrcn", "Tropical Depression" = "hrcn",
  "Storm Surge/Tide" = "hrcn", "Coastal Flood" = "hrcn",
  "Flood" = "ifld", "Flash Flood" = "ifld", "Lakeshore Flood" = "ifld",
  "Wildfire" = "wfir", "Tornado" = "trnd",
  "Winter Storm" = "cold", "Blizzard" = "cold", "Ice Storm" = "cold", "Heavy Snow" = "cold",
  "Lake-Effect Snow" = "cold", "Sleet" = "cold", "Winter Weather" = "cold",
  "Cold/Wind Chill" = "cold", "Extreme Cold/Wind Chill" = "cold"
  # excluded: Frost/Freeze (crop-focused); no earthquakes in NOAA Storm Events
)

nyfed <- open_dataset("data/transient/ny_fed/lnd_full_clean_2025-12-31.csv", format = "csv") |>
  filter(weight_type == "Housing", event_type %in% names(hazard_map)) |>
  select(event_id, episode_id, fips, begin_date, end_date, 
    event_type, damages_property_adj, injuries_direct, injuries_indirect, 
    fatalities_direct, fatalities_indirect) |>
  collect() |>
  mutate(
    fips = str_pad(fips, 5, pad = "0"),
    begin_date = as.Date(begin_date),
    end_date = as.Date(end_date),
    hazard = unname(hazard_map[event_type])
  ) |>
  filter(year(begin_date) %in% 2018:2026)

source("scripts/utils/ct_harmonize.R")
nyfed <- nyfed |> mutate(fips = ct_harmonize(fips))

nyfed <- nyfed |>
  summarise(across(c(damages_property_adj, injuries_direct, injuries_indirect,
                     fatalities_direct, fatalities_indirect), \(x) sum(x, na.rm = TRUE)),
            across(c(episode_id, begin_date, end_date, event_type, hazard), first),
            .by = c(event_id, fips))

# sanity checks
stopifnot(nrow(nyfed) > 0, # catches a "Housing" capitalization mismatch
          !anyNA(nyfed$begin_date), # catches a non-ISO date format
          !anyDuplicated(select(nyfed, event_id, fips)))
count(nyfed, hazard, year = year(begin_date)) # eyeball coverage by hazard-year

write_csv(nyfed, "data/transient/ny_fed/nyfed_disasterloss_county_2018-2026.csv")