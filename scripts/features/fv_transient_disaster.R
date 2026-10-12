# transient natural disaster FV construction
library(tidyverse)

YRS <- 2018:2024 # study window (2018 lead yr) - src files extend to 2026
GRAPH_YRS <- 2019:2024  # one graph per year

rd <- \(path) read_csv(path, col_types = cols(stcofips = "c", fips = "c"))

nri   <- rd("data/persistent/NRI_Table_Counties/nri_hazardrisk_county_2025.csv") |> select(stcofips, population, buildvalue)
ihp   <- rd("data/transient/fema_ihp/fema_ihp_housing_county_2018-2026.csv")
dds   <- rd("data/transient/fema_dds/fema_declarations_county_2018-2026.csv")
nyfed <- rd("data/transient/ny_fed/nyfed_disasterloss_county_2018-2026.csv")

vars <- c("severe_renter", "reg_renter", "reg_owner", "ha_renter", "ha_owner", "damage_owner",
          "n_ia_decl", "dmg", "n_cold")
cum_vars <- c("severe_renter", "ha", "n_ia_decl", "dmg", "n_cold")

# ---- raw county x year panel (effect layer uses this directly) ----
panel <- list(
  ihp |> mutate(year = year(incident_begin)) |>
    summarise(across(c(severe_renter, reg_renter, reg_owner, ha_renter, ha_owner, damage_owner), sum),
              .by = c(stcofips, year)),
  dds |> filter(ia_declared) |> mutate(year = year(incidentBeginDate)) |>
    summarise(n_ia_decl = n_distinct(disasterNumber), .by = c(stcofips, year)),
  nyfed |> mutate(stcofips = fips, year = year(begin_date)) |>
    summarise(dmg    = sum(damages_property_adj[hazard != "cold"], na.rm = TRUE),
              n_cold = n_distinct(event_id[hazard == "cold"]), .by = c(stcofips, year))
) |>
  reduce(full_join, by = c("stcofips", "year")) |>
  filter(year %in% YRS)

panel |> anti_join(nri, by = "stcofips") |> distinct(stcofips) |> print()  # CT / AK mismatches -- resolve, then rerun

panel <- panel |>
  semi_join(nri, by = "stcofips") |>
  complete(stcofips = nri$stcofips, year = YRS) |>  # quiet county-years become explicit zeros
  mutate(across(all_of(vars), \(x) replace_na(x, 0)),
         ha = ha_renter + ha_owner)

# ---- tier 1: cumulative exposure, county x graph year ----
fv <- panel |>
  arrange(stcofips, year) |>
  mutate(across(all_of(cum_vars), cumsum), .by = stcofips) |>
  filter(year %in% GRAPH_YRS) |>
  left_join(nri, by = "stcofips") |>
  transmute(stcofips, year,
            dis_severe_renter_pk = severe_renter / population * 1000,
            dis_ha_pc            = ha / population,
            dis_dmg_rate         = dmg / buildvalue,
            dis_n_ia_decl        = n_ia_decl,
            dis_cold_events_py   = n_cold / (year - min(YRS) + 1))

# ---- tier 2: shock character + response, one row per exposed county ----
tier2 <- panel |>
  filter(ha > 0) |>
  summarise(dis_recency      = max(YRS) - weighted.mean(year, ha),
            dis_peak_share   = max(ha) / sum(ha),
            dis_renter_share = sum(reg_renter) / sum(reg_renter + reg_owner),
            dis_aid_coverage = if_else(sum(damage_owner) > 0, sum(ha_owner) / sum(damage_owner), NA),
            .by = stcofips) |>
  left_join(dds |> filter(ia_declared, year(incidentBeginDate) %in% YRS) |>
              summarise(dis_days_to_decl = mean(days_to_declaration, na.rm = TRUE), .by = stcofips),
            by = "stcofips")

# ---- checks ----
stopifnot(!anyDuplicated(select(fv, stcofips, year)),
          nrow(fv) == n_distinct(nri$stcofips) * length(GRAPH_YRS),
          !anyDuplicated(tier2$stcofips))
nrow(tier2)  # exposed counties available for sub-clustering
fv |> group_split(year) |> map(\(d) round(cor(select(d, starts_with("dis_"))), 2))  # redundancy by year

write_csv(fv,    "data/features/outputs/fv_transient_disaster_county_year.csv")
write_csv(tier2, "data/features/outputs/fv_transient_disaster_tier2_county.csv")
write_csv(panel, "data/features/outputs/panel_disaster_county_year.csv")