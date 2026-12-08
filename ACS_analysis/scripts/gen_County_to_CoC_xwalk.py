import pandas as pd
import numpy as np

# set working directory to data directory
import os
os.chdir("/Users/Douglas/Desktop/personal_research/data")

# load in 2010 Decennial Census block group populations
data = pd.read_csv("DECENNIALSF12010/DECENNIALSF12010.P1-Data.csv", usecols=["GEO_ID", "NAME", "P001001"]).iloc[1:]

# set population to a numerical variable
data["P001001"] = data["P001001"].astype(int)
data.rename({"P001001": "block_pop"}, axis=1, inplace=True)

# extract geography identifiers
data["block_fips"] = data["GEO_ID"].str[-12:]
data["state_fips"] = data["GEO_ID"].str[-12:-10]
data["county_fips"] = data["GEO_ID"].str[-12:-7]

# get reference col of county populations
    # ignore blocks that don't overlap with any CoCs
cty_pop = data[["county_fips", "block_pop"]]
cty_pop = cty_pop.groupby(by="county_fips", as_index=False).sum()
cty_pop.rename({"block_pop": "matched_county_pop"}, axis=1, inplace=True)

# merge on ref col of county populations
data = pd.merge(left=data, right=cty_pop, how="left", on="county_fips")

# create variable for share of county in block
data["cty_pop_share"] = data["block_pop"] / data["matched_county_pop"]

# load in block-to-CoC crosswalk
    # using largest area overlap assignment, block groups assigned to CoC with largest geographic overlap
block_coc_map = pd.read_csv("Geomatching Results/2010_largest_overlap_final.csv", usecols=["geoid", "hud_num", "unmatched"])

# align column name and data type with Census block population data
block_coc_map.rename({"geoid": "block_fips"}, axis=1, inplace=True)
block_coc_map.block_fips = block_coc_map.block_fips.astype(str)

# pad codes for blocks in states with state fips codes < 10
block_coc_map["fips_len"] = block_coc_map["block_fips"].apply(len)
block_coc_map.loc[ block_coc_map["fips_len"] == 11, "block_fips" ] = "0" + block_coc_map["block_fips"]
block_coc_map.drop("fips_len", axis=1, inplace=True)

# merge the block population reference file onto our CoC map
data_merged = pd.merge(left=data, right=block_coc_map, how="left", on="block_fips", indicator=True)

# there are an extra 21,999 rows which are geographic sub-pieces (chunks of block groups) included in Census file
data_merged = data_merged[ data_merged._merge == "both" ]

# generate indicator for whether a block group overlaps with any CoCs
data_merged["matched_ind"] = (1 - data_merged.unmatched).astype(int)
data_merged.drop(["unmatched", "_merge"], axis=1, inplace=True)

# weight block populations by whether they overlap with any CoCs
data_merged["wgt_cty_pop_share"] = data_merged["cty_pop_share"] * data_merged["matched_ind"]

# get share of population in each non-missing CoC by county
coc_pop = data_merged[["county_fips", "hud_num", "wgt_cty_pop_share"]]

# produces the share of county population contained in each CoC
coc_pop = coc_pop.groupby(by=["county_fips", "hud_num"], as_index=False).sum()

# now find the CoC containing the largest share of the county's population
max_idx = coc_pop.groupby(by="county_fips", as_index=False)["wgt_cty_pop_share"].transform(max) == coc_pop["wgt_cty_pop_share"]
cty_coc_map = coc_pop[max_idx]

# adjust Connecticut county labels
CT_MAP = {"09001": "09001", "09003": "09003", "09005": "09005", "09007": "09007",
            "09009": "09009", "09011": "09011", "09013": "09003", "09015": "09015",
            "09110": "09003", "09120": "09001", "09130": "09007", "09140": "09009", "09150": "09015",
            "09160": "09005", "09170": "09009", "09180": "09011", "09190": "09001"}

cty_coc_map["county_fips"] = cty_coc_map["county_fips"].replace(CT_MAP)

# save crosswalk
cty_coc_map.to_csv("ACS_analysis/data/cty_coc_map.csv", index=False)
