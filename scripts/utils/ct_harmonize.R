#CT fips map - updated on 6/6/2022

# hartford (09003) + tolland (09013) -> merged to capital (09110)

#FORMAT: "input_fips" = "output_fips"

ct_map <- c(
  #legay counties
  "09001" = "09001", "09003" = "09003", "09005" = "09005", "09007" = "09007",
  "09009" = "09009", "09011" = "09011", "09013" = "09003", "09015" = "09015",
  #planning regions
  "09110" = "09003", "09120" = "09001", "09130" = "09007", "09140" = "09009", "09150" = "09015",
  "09160" = "09005", "09170" = "09009", "09180" = "09011", "09190" = "09001"
)

ct_harmonize <- \(fips) coalesce(unname(ct_map[fips]), fips)

# HOW TO USE: 

# source("scrips/utils/ct_harmonize.R")
#
# data |>
#   mutate(fips = ct_harmonize(fips))
