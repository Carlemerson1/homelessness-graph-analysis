# fema disaster declarations summaries (v2) cleaned
library(tidyverse)

d <- read_csv("data/transient/fema_dds/DisasterDeclarationsSummaries.csv",
              col_types = cols(fipsStateCode = "c", fipsCountyCode = "c", placeCode = "c"))

# designatedIncidentTypes code -> NRI hazard code (matches NRI / DDD / NY Fed)
code_map <- c(H = "hrcn", "4" = "hrcn", "8" = "hrcn", C = "hrcn",
              F = "ifld", K = "ifld", R = "wfir", T = "trnd", E = "erqk",
              "5" = "cold", S = "cold", O = "cold", G = "cold")
# fallback when designatedIncidentTypes is empty: primary incidentType -> code
type_to_code <- c("Hurricane" = "H", "Tropical Storm" = "4", "Tropical Depression" = "8",
                  "Coastal Storm" = "C", "Flood" = "F", "Dam/Levee Break" = "K", "Fire" = "R",
                  "Tornado" = "T", "Earthquake" = "E", "Winter Storm" = "5", "Snowstorm" = "S",
                  "Severe Ice Storm" = "O", "Freezing" = "G")
hz <- c("hrcn", "ifld", "wfir", "trnd", "erqk", "cold")

d <- d |>
  mutate(fipsStateCode  = str_pad(fipsStateCode, 2, pad = "0"),
         fipsCountyCode = str_pad(fipsCountyCode, 3, pad = "0"),
         across(c(declarationDate, incidentBeginDate, incidentEndDate), as.Date)) |>
  filter(declarationType == "DR",
         !tribalRequest,
         as.integer(fipsStateCode) <= 56,
         year(incidentBeginDate) %in% 2018:2026) |>
  mutate(codes = str_split(coalesce(na_if(designatedIncidentTypes, ""),
                                    unname(type_to_code[incidentType])), ",\\s*"))

# one logical flag per hazard; a declaration can carry several
d <- bind_cols(d, map(set_names(hz, paste0("hz_", hz)),
                      \(h) map_lgl(d$codes, \(x) h %in% code_map[x]))) |>
  filter(if_any(starts_with("hz_")))

# expand "Statewide" designations to all counties in the state (county list from NRI)
counties <- read_csv("data/persistent/NRI_Table_Counties/nri_hazardrisk_county_2025.csv", col_types = cols(stcofips = "c")) |>
  distinct(stcofips) |>
  mutate(fipsStateCode = str_sub(stcofips, 1, 2))

statewide <- d |> filter(designatedArea == "Statewide") |> inner_join(counties, by = "fipsStateCode")

dds <- d |>
  filter(designatedArea != "Statewide", !is.na(fipsCountyCode), fipsCountyCode != "000") |>
  mutate(stcofips = paste0(fipsStateCode, fipsCountyCode)) |>
  bind_rows(statewide) |>
  transmute(femaDeclarationString, disasterNumber, state, designatedArea, stcofips, 
            incidentType, declarationTitle, incidentBeginDate, incidentEndDate, declarationDate,
            days_to_declaration = as.integer(declarationDate - incidentBeginDate),
            ia_declared = ihProgramDeclared | iaProgramDeclared,
            pa_declared = paProgramDeclared,
            across(starts_with("hz_"))) |>
  distinct(disasterNumber, stcofips, .keep_all = TRUE)  # amendments can re-list a county

# CT MAPPING UPDATE
source("scripts/utils/ct_harmonize.R")
dds <- dds |> mutate(stcofips = ct_harmonize(stcofips))

# sanity checks
count(dds, year = year(incidentBeginDate), ia_declared)
dds |> filter(!stcofips %in% counties$stcofips) |> distinct(stcofips)  # CT planning regions / AK changes show up here

write_csv(dds, "data/transient/fema_dds/fema_declarations_county_2018-2026.csv")

str(dds)
