library(tidyverse)
library(readr)

d <- read_csv("data/transient/NRI_Table_Counties/NRI_Table_Counties.csv")

# rm us territories
d <- d |>
  filter(!STATE %in% c(
    "American Samoa", 
    "Guam", 
    "Northern Mariana Islands", 
    "Puerto Rico", 
    "Virgin Islands"))
