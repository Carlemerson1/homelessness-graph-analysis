# DTGFI - see DTGFI.qmd for documentation
library(tidyverse)

nri   <- read_csv("data/persistent/NRI_Table_Counties/nri_hazardrisk_county_2025.csv",
                  col_types = cols(stcofips = "c")) |> select(stcofips, population)
panel <- read_csv("data/features/panel_disaster_county_year.csv", col_types = cols(stcofips = "c"))

dtgfi <- panel |>
  arrange(stcofips, year) |>
  mutate(ha_cum = cumsum(ha), .by = stcofips) |>   # running total from 2018
  filter(year >= 2019) |>                           # match ACS 2019-2024 years
  left_join(nri, by = "stcofips") |>
  transmute(FULLFIP = stcofips, year, DTGFI = log1p(ha_cum / population))

write_csv(dtgfi, "data/features/dtgfi_county_year.csv")