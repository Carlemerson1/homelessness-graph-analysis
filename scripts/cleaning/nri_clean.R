library(tidyverse)
library(readr)

d <- read_csv("data/persistent/NRI_Table_Counties/NRI_Table_Counties.csv",
              col_types = cols(STATEFIPS = col_character(), STCOFIPS = col_character())) |>
  mutate(STATEFIPS = str_pad(STATEFIPS, 2, pad = "0"),
         STCOFIPS  = str_pad(STCOFIPS, 5, pad = "0"))

# rm US territories (FIPS > 56: AS, GU, MP, PR, VI)
d <- d |> filter(as.integer(STATEFIPS) <= 56)

# hazard suffix key:
# EVNTS - Number of events
# AFREQ - Annualized freq
# EXPB/EXPP/EXPPE/EXPT/EXP_AREA - Exposure (building/pop/pop-equiv/total/area)
# HLRB/HLRP/HLRR - Historic loss ratio (building/pop/rating)
# EALB/EALP/EALPE/EALT - Expected annual loss (building/pop/pop-equiv/total)
# EALS/EALR - EAL score/rating
# ALRB/ALRP - EAL rate (building/pop)
# ALR_NPCTL - EAL rate natl pctl
# RISKV/RISKS/RISKR - Risk value/score/rating

# keep only the summable components: hurricane+coastal flood, inland flood, wildfire,
# tornado, earthquake (building EAL); winter weather+cold wave+ice storm (frequency); resilience.
# rates (EAL / building value) get computed AFTER county -> CoC aggregation
nri <- d |>
  transmute(
    stcofips   = STCOFIPS,
    nri_ver    = NRI_VER,
    population = POPULATION,
    buildvalue = BUILDVALUE,
    ealb_hrcn  = rowSums(cbind(HRCN_EALB, CFLD_EALB), na.rm = TRUE),
    ealb_ifld  = replace_na(IFLD_EALB, 0),
    ealb_wfir  = replace_na(WFIR_EALB, 0),
    ealb_trnd  = replace_na(TRND_EALB, 0),
    ealb_erqk  = replace_na(ERQK_EALB, 0),
    afreq_cold = rowSums(cbind(WNTW_AFREQ, CWAV_AFREQ, ISTM_AFREQ), na.rm = TRUE),
    resl_value = RESL_VALUE
  ) |>
  mutate(across(starts_with("ealb_"), ~ .x / buildvalue,
                .names = "alrb_{str_remove(.col, 'ealb_')}"))

# CT MAPPING UPDATE
source("scripts/utils/ct_harmonize.R")

nri <- nri |>
  mutate(stcofips = ct_harmonize(stcofips)) |>
  summarise(nri_ver = first(nri_ver),
            across(c(afreq_cold, resl_value), \(x) weighted.mean(x, population, na.rm = TRUE)),  # before population is summed
            across(c(population, buildvalue, starts_with("ealb_")), sum),
            .by = stcofips) |>
  mutate(across(starts_with("ealb_"), \(x) x / buildvalue,
                .names = "alrb_{str_remove(.col, 'ealb_')}"))

# sanity checks
stopifnot(!anyDuplicated(nri$stcofips), all(nri$buildvalue > 0, na.rm = TRUE))
nri |> filter(str_starts(stcofips, "09")) |> pull(stcofips)  # CT: old counties or planning regions?

write_csv(nri, "data/persistent/NRI_Table_Counties/nri_hazardrisk_county_2025.csv")