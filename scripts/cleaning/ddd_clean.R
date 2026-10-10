# Disaster Dollars Data - cleaning

library(tidyverse)
library(readr)

d <- read_csv("data/transient/disaster_dollar_database/ddd_national_2015-2026.csv")

d <- d |> 
  filter(year %in% 2018:2024, incident_type %in% c(
    # hurricane stuff
    "Hurricane", "Tropical Storm", "Tropical Depression",

    # flood stuff
    "Flood", "Dam/Levee Break",

    # winter stuff
    "Winter Storm", "Snowstorm", "Severe Ice Storm", "Freezing",

    # wildfire
    "Fire",

    # earthquake
    "Earthquake",

    # tornado
    "Tornado")
  ) |> 
  select(
  # event info
  "year", "event", "incident_number", "incident_start", "incident_end", "declaration_date",
  "days_to_declaration_from_start", "declaration_url", "state", "incident_type",

  # keep IHP + PA records (columns)
  "valid_ihp_applications", "eligible_ihp_applications", "ihp_eligibility_rate",
  "ihp_average_award", "ihp_total", "pa_total", "pa_projects_count", "cdbg_dr_allocation",
  "sba_total_approved_loan_amount"
)

# collapse incidents into relevant categories
d <- d |>
  mutate(
    incident_type = case_match(
      incident_type,
      c("Winter Storm", "Snowstorm", "Severe Ice Storm", "Freezing") ~ "Winter Storm Severe",
      c("Hurricane", "Tropical Storm", "Tropical Depression") ~ "Hurricane/Tropical",
      c("Flood", "Dam/Levee Break") ~ "Flooding",
      .default = incident_type
    )
  )

write_csv(d, file = "data/transient/disaster_dollar_database/ddd_national_2015-2026.csv")
