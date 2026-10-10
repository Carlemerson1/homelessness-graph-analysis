library(tidyverse)
library(readr)

d <- read_csv("data/transient/NRI_Table_Counties/NRI_Table_Counties.csv")

# rm us territories, unnecessary hazard types
d <- d |>
  filter(!STATE %in% c(
    "American Samoa", 
    "Guam", 
    "Northern Mariana Islands", 
    "Puerto Rico", 
    "Virgin Islands")) |>
  select(!starts_with(c("AVLN_", "LNDS_", "LTNG_", "SWND_", "VLCN_", "TSUN_", "HWAV_", "CWAV_", "HAIL_", "DRGT_")))


