import pandas as pd
import numpy as np
from tqdm import tqdm
#import matplotlib.pyplot as plt
#from matplotlib.ticker import FormatStrFormatter, StrMethodFormatter
from ipumspy import readers
import gc
import time

# set working directory to data directory
import os
os.chdir("/Users/Douglas/Desktop/personal_research/data")

def build_partial_df(key_cols:list, ddi_path:str="IPUMS_extract_codebook.xml", data_path:str="usa_00002.dat",
             chunk_size:int=100000, year:int=None):
    print(f"\nReading in Codebook: {ddi_path}")
    ddi_codebook = readers.read_ipums_ddi(ddi_path)
    print("\tCodebook Loaded")
    print("\nConstructing Dataframe")
    start = time.time()

    iter_microdata = readers.read_microdata_chunked(ddi_codebook, data_path, chunksize=chunk_size)
    if year == None:
        ipums_df = pd.concat([df[key_cols] for df in iter_microdata])
    else:
        ipums_df = pd.concat([df[key_cols][df["YEAR"] == year] for df in iter_microdata])

    end = time.time()
    print(f"\nRuntime: {end - start} sec.")

    return ipums_df

# Analyses 1: Cost Burden
def analyses_1(ddi_path:str="IPUMS_extract_codebook.xml", data_path:str="usa_00002.dat",
             chunk_size:int=100000, year:int=None):

    # necessary variables for analyses 1
    key_cols = ["SAMPLE", "SERIAL", "PERNUM", "STATEFIP", "COUNTYFIP", 
                "GQTYPE", "OWNERSHP", "PERWT", "ADJUST", "HHINCOME",
                "FTOTINC", "OWNCOST", "RENTGRS", "POVERTY"]

    # build dataframe
    df = build_partial_df(ddi_path=ddi_path, data_path=data_path,
             chunk_size=chunk_size, year=year, key_cols=key_cols)

    # make county FIPS code variable
    # CE: This wasn't zero-padded, and could result in the same FIPS codes for difference counties,
    #     and generally, a code that isn't 5 digits. The FV's need to be regenerated unfortunately...

    df["FULLFIP"] = df.STATEFIP.astype(int).astype(str).str.zfill(2) + df.COUNTYFIP.astype(int).astype(str).str.zfill(3)
    """
    df["FULLFIP"] = df.STATEFIP.astype(str) + df.COUNTYFIP.astype(str)
    
    CT_FIPS_OldtoNew_map = {9013: 9110, 9003: 9110, 9005: 9160,
                              9007: 9130, 9011: 9180, 9015: 9150}

    CT_FIPS_NewtoOld_map = {9190: 9001, 9120: 9001,
                              9140: 9009, 9170: 9009}

    # check_if_code_in_2024 = {9001, 9009}
    # check = any(item in data_matrix_2024.FULLFIP for item in check_if_code_in_2024)
    # print(check)
    """
    # swap out CT FIPS codes to be approximately comparable
    # copied my ct_harmonize funct to python syntax
    CT_MAP = {"09001": "09001", "09003": "09003", "09005": "09005", "09007": "09007",
            "09009": "09009", "09011": "09011", "09013": "09003", "09015": "09015",
            "09110": "09003", "09120": "09001", "09130": "09007", "09140": "09009", "09150": "09015",
            "09160": "09005", "09170": "09009", "09180": "09011", "09190": "09001"}
    df["FULLFIP"] = df["FULLFIP"].replace(CT_MAP)
    """
    if year < 2022: df["FULLFIP"].replace(CT_FIPS_OldtoNew_map, inplace=True)
    else: df["FULLFIP"].replace(CT_FIPS_NewtoOld_map, inplace=True)
    """
    
    # make household total income (family income for ONI GQs)
    df["HhldUnitInc"] = df["HHINCOME"]
    # sub-out the household income with family income for people in ONI GQs
    df.loc[ df["GQTYPE"] == 9, "HhldUnitInc" ] = df["FTOTINC"] 
    # adjust for in-year currency changes
    df["HhldUnitInc"] = df["HhldUnitInc"] * df["ADJUST"]
    # replace missing value placeholder (9999999) with Nan
    df.loc[ df["HhldUnitInc"] >= 9999998, "HhldUnitInc" ] = np.nan
    # convert to average monthly earnings over the prior year by dividing by 12
    df["HhldUnitInc"] = df["HhldUnitInc"] / 12

    # get monthly household rent / ownership costs
    df["HhldUnitCost"] = df["OWNCOST"]
    # switch out fro gross rent if rented unit
    df.loc[ df["OWNERSHP"] == 2, "HhldUnitCost" ] = df["RENTGRS"]
    # adjust for in-year currency changes
    df["HhldUnitCost"] = df["HhldUnitCost"] * df["ADJUST"]
    # replace missing value placeholder (9999999) with Nan
    df.loc[ df["HhldUnitCost"] >= 99998, "HhldUnitCost" ] = np.nan
    df.loc[ df["HhldUnitCost"] == 0, "HhldUnitCost" ] = np.nan

    # calculate basic cost burden ratio as HhldUnitCost / HhldUnitInc
    df["UnitCostBurden"] = df["HhldUnitCost"] / df["HhldUnitInc"]
    # top-code basic cost burden
    df["UnitCostBurden"] = df["UnitCostBurden"].clip(lower=-10, upper=10) 

    # estimate weighted (by ACS person weights) 80th percentile cost burden per county
    fips_codes = df["FULLFIP"].unique()
    fips_pctile_dict = {}
    print(f"\n{year} Estimating 80th Percentile Cost Burden by County")
    for code in tqdm(fips_codes):
        income_array = df[ df["FULLFIP"] == code ]["UnitCostBurden"]
        pwgt_array = df[ df["FULLFIP"] == code ]["PERWT"]
        fips_pctile = np.nanpercentile(income_array, 80, weights=pwgt_array, method="inverted_cdf").item()
        fips_pctile_dict[code] = fips_pctile

    # create indicator for being above local 80th percentile cost burden
    county_cost_burden_map = lambda fips_code: fips_pctile_dict[fips_code]
    df["HhldBurden80thPctile"] = df["FULLFIP"].apply(county_cost_burden_map)
    df["HhldBurden80thPctileInd"] = df["UnitCostBurden"] >= df["HhldBurden80thPctile"]
    # create boolean indicator while allowing for Nan values
    df["HhldBurden80thPctileInd"] = df["HhldBurden80thPctileInd"].astype("Int64").replace({True: 1, False: 0})

    # estimate person-weighted median cost burden among those at or above the 80th percentile local cost burden by county
    fips_codes = df["FULLFIP"].unique()
    median_fips_top_burden = {}
    print(f"\n{year} Estimating Median Cost Burden Among 80th Percentile Cost Persons Groups by County")
    for code in tqdm(fips_codes):
        cost_burden_array = df[ (df["FULLFIP"] == code) & (df["HhldBurden80thPctileInd"] == 1) ]["UnitCostBurden"]
        pwgt_array = df[ (df["FULLFIP"] == code) & (df["HhldBurden80thPctileInd"] == 1) ]["PERWT"]
        fips_median = np.nanpercentile(cost_burden_array, 50, weights=pwgt_array, method="inverted_cdf").item()
        median_fips_top_burden[code] = fips_median

    # generate indicator variable for whether someone is below the federal poverty threshold
    df["FedPovertyInd"] = (df["POVERTY"] <= 100) & (df["POVERTY"] != 0)
    df["FedPovertyInd"] = df["FedPovertyInd"].astype(int)
    df.loc[ df["POVERTY"] == 0, "FedPovertyInd" ] = np.nan

    # estimate person-weighted median cost burden among those at or above the federal poverty threshold by county
    fips_codes = df["FULLFIP"].unique()
    median_fips_poverty_burden = {}
    for code in fips_codes:
        cost_burden_array = df[ (df["FULLFIP"] == code) & (df["FedPovertyInd"] == 1) ]["UnitCostBurden"]
        pwgt_array = df[ (df["FULLFIP"] == code) & (df["FedPovertyInd"] == 1) ]["PERWT"]
        fips_median = np.nanpercentile(cost_burden_array, 50, weights=pwgt_array, method="inverted_cdf").item()
        median_fips_poverty_burden[code] = fips_median

    # estimate weighted (by ACS person weights) 20th percentile household unit total income
    fips_codes = df["FULLFIP"].unique()
    fips_income_pctile_dict = {}
    print(f"\n{year} Estimating 20th Pctile Earnings Cutoff by County")
    for code in tqdm(fips_codes):
        income_array = df[ df["FULLFIP"] == code ]["HhldUnitInc"]
        pwgt_array = df[ df["FULLFIP"] == code ]["PERWT"]
        fips_pctile = np.nanpercentile(income_array, 20, weights=pwgt_array, method="inverted_cdf").item()
        fips_income_pctile_dict[code] = fips_pctile

    # create indicator for being below local 20th percentile income
    county_income20_map = lambda fips_code: fips_income_pctile_dict[fips_code]
    df["Inc20thPctile"] = df["FULLFIP"].apply(county_income20_map)
    df["Inc20thPctileInd"] = df["HhldUnitInc"] <= df["Inc20thPctile"]
    # create boolean indicator while allowing for Nan values
    df["Inc20thPctileInd"] = df["Inc20thPctileInd"].astype("Int64").replace({True: 1, False: 0})

    # estimate person-weighted median cost burden among those at or above the federal poverty threshold by county
    fips_codes = df["FULLFIP"].unique()
    median_fips_poor20 = {}
    print(f"\n{year} Estimating Median Cost Burden for 20th Pctile Earners")
    for code in tqdm(fips_codes):
        cost_burden_array = df[ (df["FULLFIP"] == code) & (df["Inc20thPctileInd"] == 1) ]["UnitCostBurden"]
        pwgt_array = df[ (df["FULLFIP"] == code) & (df["Inc20thPctileInd"] == 1) ]["PERWT"]
        fips_median = np.nanpercentile(cost_burden_array, 50, weights=pwgt_array, method="inverted_cdf").item()
        median_fips_poor20[code] = fips_median

    # create dataframe of cost burden measures by county
    county_cost_burden_df = pd.DataFrame([median_fips_top_burden, 
                                          median_fips_poor20,
                                          median_fips_poverty_burden]).T.rename({0: "MedBurden80Pctile", 
                                                                                 1: "MedBurdenPoor20",
                                                                                 2: "MedBurdenFedPoor"},
                                                                                 axis=1).reset_index(names="FULLFIP")

    # save outputs loally
    county_cost_burden_df.to_csv(f"ACS_analysis/data/features/cost_burden_vectors_{year}.csv", index=False)

    # generate a household / family size variable for housed individuals
    hhld_size_df = df[['SAMPLE', 'SERIAL', 'PERNUM']]
    hhld_size_df = hhld_size_df.groupby(by=["SAMPLE", "SERIAL"], as_index=False).max()
    hhld_size_df = hhld_size_df.rename({'PERNUM': 'HhldSize'}, axis=1)
    df = pd.merge(df, hhld_size_df, how="left", on=['SAMPLE', 'SERIAL'])

    del hhld_size_df
    gc.collect()

    # generate county size variable
    cty_size_df = df[["FULLFIP", "PERWT"]]
    cty_size_df = cty_size_df.groupby(by=["FULLFIP"], as_index=False).sum()
    cty_size_df = cty_size_df.rename({'PERWT': 'CtySize'}, axis=1)
    df = pd.merge(df, cty_size_df, how="left", on='FULLFIP')

    del cty_size_df
    gc.collect()

    # generate county population below 20th percentile income variable
    poor_cty_size_df = df[["FULLFIP", "PERWT", "Inc20thPctileInd"]]
    poor_cty_size_df["PERWT"] = poor_cty_size_df["PERWT"] * poor_cty_size_df["Inc20thPctileInd"]
    poor_cty_size_df.drop("Inc20thPctileInd", axis=1, inplace=True)
    poor_cty_size_df = poor_cty_size_df.groupby(by=["FULLFIP"], as_index=False).sum()
    poor_cty_size_df = poor_cty_size_df.rename({'PERWT': 'PoorCtySize'}, axis=1)
    df = pd.merge(df, poor_cty_size_df, how="left", on='FULLFIP')

    del poor_cty_size_df
    gc.collect()

    # generate housed (non-GQ) county population below 20th percentile income variable
    poor_housed_cty_size_df = df[["FULLFIP", "PERWT", "Inc20thPctileInd", "GQTYPE"]]
    poor_housed_cty_size_df["nonGQ_ind"] = (poor_housed_cty_size_df["GQTYPE"] == 0).astype(int)
    poor_housed_cty_size_df["PERWT"] = poor_housed_cty_size_df["PERWT"] * poor_housed_cty_size_df["Inc20thPctileInd"] * poor_housed_cty_size_df["nonGQ_ind"]
    poor_housed_cty_size_df.drop(["Inc20thPctileInd", "GQTYPE", "nonGQ_ind"], axis=1, inplace=True)
    poor_housed_cty_size_df = poor_housed_cty_size_df.groupby(by=["FULLFIP"], as_index=False).sum()
    poor_housed_cty_size_df = poor_housed_cty_size_df.rename({'PERWT': 'PoorHousedCtySize'}, axis=1)
    df = pd.merge(df, poor_housed_cty_size_df, how="left", on='FULLFIP')

    del poor_housed_cty_size_df
    gc.collect()

    # create crosswalk from person to key economic measures
    person_econ_xwalk = df[["SAMPLE", "SERIAL", "PERNUM", "FULLFIP", "FedPovertyInd", 
                                       "HhldBurden80thPctileInd", "Inc20thPctileInd", "ADJUST",
                                       "PERWT", "GQTYPE", "HhldUnitInc", "HhldSize", "CtySize", 
                                       "PoorCtySize", "PoorHousedCtySize"]]


    # save outputs loally
    person_econ_xwalk.to_csv(f"ACS_analysis/data/ref_xwalks/ref_data_xwalk_{year}.csv", index=False)

    print(f"\nCOMPLETED ANALYSES 1 FOR {year}")

def gen_cty_ct(df:pd.DataFrame, ind_var:str, poor:bool):
    # generate weighted person counts
    if poor: 
        var_name = f"{ind_var}PoorWgt"
        df[var_name] = df[ind_var] * df["Inc20thPctileInd"] * df["PERWT"]
    else: 
        var_name = f"{ind_var}Wgt"
        df[var_name] = df[ind_var] * df["Inc20thPctileInd"] * df["PERWT"]
    
    # get weighted counts by county
    ct_df = df[["FULLFIP", var_name]]
    ct_df = ct_df.groupby(by=["FULLFIP"], as_index=False).sum()
    
    if poor: ct_df = ct_df.rename({var_name: f"{ind_var}PoorCt"}, axis=1)
    else: ct_df = ct_df.rename({var_name: f"{ind_var}Ct"}, axis=1)
    
    # merge onto original dataframe
    df = pd.merge(df, ct_df, how="left", on='FULLFIP')
    
    return df

# analyses 2: Migration, Labor, and Crowding

# "SAMPLE", "SERIAL", "PERNUM", "YRIMMIG", "MIGRATE1D"
# "AGE", "EMPSTAT", "TRANTIME", "BEDROOMS", "NSUBFAM", "HHWT"

def analyses_2(ddi_path:str="IPUMS_extract_codebook.xml", data_path:str="usa_00002.dat",
               chunk_size:int=100000, year:int=None, 
               person_econ_xwalk_path:str=None):
    
    print("\nLoading in Person-Level Detail Crosswalk")
    if person_econ_xwalk_path == None: person_econ_xwalk_path = f"ACS_analysis/data/ref_xwalks/ref_data_xwalk_{year}"
    person_econ_xwalk = pd.read_csv(person_econ_xwalk_path, dtype={"FULLFIP": str}) # Make sure fips is defined as a string
    print("\tPerson-Level Detail Crosswalk Successfully Loaded")
    
    # necessary variables for analyses 1
    key_cols = ["SAMPLE", "SERIAL", "PERNUM", "YRIMMIG", "MIGRATE1D",
                "AGE", "EMPSTAT", "TRANTIME", "BEDROOMS", "NSUBFAM", "HHWT"]

    # build dataframe
    df = build_partial_df(ddi_path=ddi_path, data_path=data_path,
             chunk_size=chunk_size, year=year, key_cols=key_cols)
    
    df = pd.merge(df, person_econ_xwalk, how="left", on=["SAMPLE", "SERIAL", "PERNUM"])
    
    del person_econ_xwalk
    gc.collect()

    # use indicators to determine what share of the poor (local 20th percentile total income) were immigrants
    df["ImmigInd"] = ( 0 < df["YRIMMIG"] ) & ( df["YRIMMIG"] != 996 )
    df["ImmigInd"] = df["ImmigInd"].astype(int)
    df["PoorImmigInd"] = df["ImmigInd"] * df["Inc20thPctileInd"]
    df["PoorImmigWgt"] = df["PoorImmigInd"] * df["PERWT"]
    df["PoorImmigShare"] = df["PoorImmigWgt"] / df["PoorCtySize"]

    immig_df = df[["FULLFIP", "PoorImmigShare"]]
    immig_df = immig_df.groupby(by=["FULLFIP"], as_index=False).sum()

    # determine what share of poor migrated in last year
    # begin by getting per-county non-missing, poor counts for migration variable
    df["MigrNonMissing"] = ~df["MIGRATE1D"].isin([0, 90])
    df["MigrNonMissing"] = df["MigrNonMissing"].astype(int)
    df["MigrNonMissingPoor"] = df["MigrNonMissing"] * df["Inc20thPctileInd"] * df["PERWT"]

    non_miss_migr_df = df[["FULLFIP", "MigrNonMissingPoor"]]
    non_miss_migr_df = non_miss_migr_df.groupby(by=["FULLFIP"], as_index=False).sum()
    non_miss_migr_df = non_miss_migr_df.rename({"MigrNonMissingPoor": "PoorMigrNonMissCt"}, axis=1)
    df = pd.merge(df, non_miss_migr_df, how="left", on='FULLFIP')

    # next, get weighted migrant counts (someone with reported domestic move in last year)
    df["MigrInd"] = ~df["MIGRATE1D"].isin([0, 90, 10, 20, 40])
    df["MigrInd"] = df["MigrInd"].astype(int)
    df["PoorMigrWgt"] = df["MigrInd"] * df["Inc20thPctileInd"] * df["PERWT"]
    df["PoorMigrShare"] = df["PoorMigrWgt"] / df["PoorMigrNonMissCt"]

    migr_df = df[["FULLFIP", "PoorMigrShare"]]
    migr_df = migr_df.groupby(by=["FULLFIP"], as_index=False).sum()

    migration_features_df = pd.merge(immig_df, migr_df, how="left", on='FULLFIP')
    
    # analyses 3: Labor & Family

    # "SAMPLE", "SERIAL", "PERNUM", "AGE", "EMPSTAT",
    # "TRANTIME", "BEDROOMS", "NSUBFAM", "HHWT"

    # get share of non-missing prime-aged persons who are not employed
        # prime-aged are 25-54 and non-institutionalized (housed, Non-instituional GQ)
        # filter so employment status isn't missing
    df["PrimeAgeNonMiss"] = (25 <= df["AGE"]) & (df["AGE"] <= 54) & (df["GQTYPE"].isin([0, 5, 9])) & (~df["EMPSTAT"].isin([0, 9]))
    df["PrimeAgeNonMiss"] = df["PrimeAgeNonMiss"].astype(int)
    df = gen_cty_ct(df=df, ind_var="PrimeAgeNonMiss", poor=True)

    df["PrimeNotEmployed"] = (25 <= df["AGE"]) & (df["AGE"] <= 54) & (df["GQTYPE"].isin([0, 5, 9])) & (df["EMPSTAT"].isin([2, 3]))
    df["PrimeNotEmployed"] = df["PrimeNotEmployed"].astype(int)
    df = gen_cty_ct(df=df, ind_var="PrimeNotEmployed", poor=True)

    df["PrimeAgeShareNotEmploy"] = df["PrimeNotEmployedPoorCt"] / df["PrimeAgeNonMissPoorCt"]
    employ_df = df[["FULLFIP", "PrimeAgeShareNotEmploy"]]
    employ_df = employ_df.groupby(by=["FULLFIP"], as_index=False).max()

    # get weighted median commmute time of non-missing, prime-aged, employed, lowest quintile hhld unit income persons
    df["PrimeEmployed"] = (25 <= df["AGE"]) & (df["AGE"] <= 54) & (df["GQTYPE"].isin([0, 5, 9])) & (df["EMPSTAT"] == 1)
    df["PrimeEmployed"] = df["PrimeEmployed"].astype(int)
    df["PrimeEmployedWgt"] = df["PrimeEmployed"] * df["PERWT"]

    df["NonMissingCommute"] = ( 0 < df["TRANTIME"] ) & ( df["TRANTIME"] < 888 )
    df["NonMissingCommute"] = df["NonMissingCommute"].astype(int)
    df["ValidEmplCommuteWgt"] = df["PrimeEmployedWgt"] * df["NonMissingCommute"]
    df["ValidCommuteWgtPoor"] = df["ValidEmplCommuteWgt"] * df["Inc20thPctileInd"]

    fips_codes = df["FULLFIP"].unique()
    median_cty_commute_dict = {}
    for code in fips_codes:
        pwgt_array = df[ (df["FULLFIP"] == code) ]["ValidEmplCommuteWgt"] # if restrict to just the poor, median commute is always 0
        commute_time = df[ (df["FULLFIP"] == code) ]["TRANTIME"]
        fips_median = np.nanpercentile(commute_time, 50, weights=pwgt_array, method="inverted_cdf").item()
        median_cty_commute_dict[code] = fips_median

    median_cty_commute_df = pd.DataFrame(median_cty_commute_dict, index=[0]).T.reset_index(names="FULLFIP").rename({0: "MedCtyCommute"}, axis=1)

    # get poor household-level dataset of number of subfamilies, bedrooms, and people (hhldsize)
    hhld_df = df[["GQTYPE", "SAMPLE", "SERIAL", "FULLFIP", "Inc20thPctileInd",
                  "HhldSize", "BEDROOMS", "NSUBFAM", "HHWT"]]
    # filter to just households
    hhld_df = hhld_df[ hhld_df["GQTYPE"] == 0 ]
    hhld_df.drop("GQTYPE", axis=1, inplace=True)

    # Filter to poor households (in bottom quintile of county hhld total income)
    hhld_df = hhld_df[ hhld_df["Inc20thPctileInd"] == 1 ]
    hhld_df.drop("Inc20thPctileInd", axis=1, inplace=True)

    # aggregate to get measures per household
    hhld_df = hhld_df.groupby(by=["SAMPLE", "SERIAL"], as_index=False).max()
    hhld_df["PersonPerBed"] = hhld_df["HhldSize"] / hhld_df["BEDROOMS"]

    # get weighted median number of people per bedroom among poor households
    fips_codes = hhld_df["FULLFIP"].unique()
    median_ct_per_bed_poor20 = {}
    for code in fips_codes:
        hhwgt_array = hhld_df[ (hhld_df["FULLFIP"] == code) ]["HHWT"]
        pers_per_bed = hhld_df[ (hhld_df["FULLFIP"] == code) ]["PersonPerBed"]
        fips_median = np.nanpercentile(pers_per_bed, 50, weights=hhwgt_array, method="inverted_cdf").item()
        median_ct_per_bed_poor20[code] = fips_median

    ct_per_bed_df = pd.DataFrame(median_ct_per_bed_poor20, index=[0]).T.reset_index(names="FULLFIP").rename({0: "MedCtPerBedPoor"}, axis=1)

    # get weighted share of poor households with >= 1 subfamily (measure of crowding)
    subfam_df = hhld_df[["FULLFIP", "NSUBFAM", "HHWT"]]
    subfam_df["MultiFamUnit"] = (0 < subfam_df["NSUBFAM"]).astype(int)
    subfam_df.drop("NSUBFAM", axis=1, inplace=True)
    subfam_df["MultiFamWgt"] = subfam_df["MultiFamUnit"] * subfam_df["HHWT"]
    subfam_df = subfam_df.groupby(by=["FULLFIP"], as_index=False).sum()
    subfam_df["ShareMultiFam"] = subfam_df["MultiFamWgt"] / subfam_df["HHWT"]
    subfam_df = subfam_df[["FULLFIP", "ShareMultiFam"]]

    # merge all the county-level data we've collected
    analyses_2_df = subfam_df.set_index('FULLFIP')
    analyses_2_df = analyses_2_df.join([ct_per_bed_df.set_index('FULLFIP'), 
                                            median_cty_commute_df.set_index('FULLFIP'),
                                            employ_df.set_index('FULLFIP'),
                                            immig_df.set_index('FULLFIP'),
                                            migr_df.set_index('FULLFIP')],
                                        how='left').reset_index()

    # store outputs
    print(f"\nSaving outputs for year: {year}")
    analyses_2_df.to_csv(f"ACS_analysis/data/features/analyses_2_features_{year}.csv", index=False)
    print(f"\nANALYSES 2 & 3 COMPLETE FOR {year}")

def analyses_4(ddi_path:str="IPUMS_extract_codebook.xml", data_path:str="usa_00002.dat",
               chunk_size:int=100000, year:int=None, 
               person_econ_xwalk_path:str=None):
    
    print("\nLoading in Person-Level Detail Crosswalk")
    if person_econ_xwalk_path == None: person_econ_xwalk_path = f"ACS_analysis/data/ref_xwalks/ref_data_xwalk_{year}"
    person_econ_xwalk = pd.read_csv(person_econ_xwalk_path, dtype={"FULLFIP": str}) # Make sure fips is defined as a string
    print("\tPerson-Level Detail Crosswalk Successfully Loaded")
    
    # necessary variables for analyses 1
    key_cols = ["SAMPLE", "SERIAL", "PERNUM", "INCEARN", 
                "INCTOT", "INCRETIR", "FOODSTMP", "INCSUPP", 
                "INCSS", "INCWELFR", "HCOVPRIV"]

    # build dataframe
    df = build_partial_df(ddi_path=ddi_path, data_path=data_path,
             chunk_size=chunk_size, year=year, key_cols=key_cols)
    
    df = pd.merge(df, person_econ_xwalk, how="left", on=["SAMPLE", "SERIAL", "PERNUM"])
    
    del person_econ_xwalk
    gc.collect()
    
    # create crosswalk from household to county
    hhld_cty_xwalk = df[["SAMPLE", "SERIAL", "FULLFIP"]]
    
    # collapse income sources by household
    hhld_inc_df = df[["SAMPLE", "SERIAL", "INCEARN", "INCTOT", "FULLFIP",
                      "Inc20thPctileInd", "INCRETIR", "FOODSTMP",
                      "INCSUPP", "INCSS", "INCWELFR", "PERWT"]]
    
    # restrict to poorest 20th percentile of households by county
    hhld_inc_df = hhld_inc_df[ hhld_inc_df["Inc20thPctileInd"] == 1 ]
    hhld_inc_df.drop("Inc20thPctileInd", axis=1, inplace=True)

    # define new dataframe to estimate weighted median public and informal household total income shares by county
    # remove people with missing total income
    hhld_inc_src_df = hhld_inc_df[ hhld_inc_df["INCTOT"] < 9999998 ]

    # drop FIPS codes and merge them back in after collapsing by household
    hhld_inc_src_df.drop("FULLFIP", axis=1, inplace=True)

    # collapse by household
    hhld_inc_src_df = hhld_inc_src_df.groupby(by=["SAMPLE", "SERIAL"], as_index=False).sum()

    # subtract retirement and wage/business/farm earnings from total income to get public and informal sources
    hhld_inc_src_df['NonPrivFormalInc'] = hhld_inc_src_df["INCTOT"] - hhld_inc_src_df["INCRETIR"] - hhld_inc_src_df["INCEARN"]

    # estimate share of household income from public and informal sources
    hhld_inc_src_df['ShareNonPrivFormInc'] = hhld_inc_src_df['NonPrivFormalInc'] / hhld_inc_src_df["INCTOT"]

    # merge in county variable for each household before collapsing by county
    hhld_inc_src_df = pd.merge(left=hhld_inc_src_df, right=hhld_cty_xwalk,
                               how='left', on=["SAMPLE", "SERIAL"])

    # estimate person-weighted median public and informal household total income shares by county
    fips_codes = hhld_inc_src_df["FULLFIP"].unique()
    median_non_priv_share_dict = {}
    for code in fips_codes:
        pwgt_array = hhld_inc_src_df[ (hhld_inc_src_df["FULLFIP"] == code) ]["PERWT"]
        share_array = hhld_inc_src_df[ (hhld_inc_src_df["FULLFIP"] == code) ]["ShareNonPrivFormInc"]
        fips_median = np.nanpercentile(share_array, 50, weights=pwgt_array, method="inverted_cdf").item()
        median_non_priv_share_dict[code] = fips_median

    median_non_priv_share_df = pd.DataFrame(median_non_priv_share_dict, index=[0]).T.reset_index(names="FULLFIP").rename({0: "MedShareNonPrivFormInc"}, axis=1)

    #del hhld_inc_src_df
    #gc.collect()

    # use hhld_inc_df to get weighted median share of ppl recieving benefits (among those listed)
    # first, remove people with missing benefit receipt, 
        # this biases estimated share upward relative to treating them as non-recipients
        # but benefit receipt literature consistently demonstrates surveys under report program receipt
    # missing codes by program: food stamps: 0; Supp: 99999; SSI: 99999; welfare: 99999

    # drops missing values and convert to boolean for receipt
    hhld_inc_df["FOODSTMP"] = hhld_inc_df["FOODSTMP"] - 1
    hhld_inc_df = hhld_inc_df[ hhld_inc_df["FOODSTMP"] >= 0 ]

    # drop missing values for other programs, which all have same missing code 99999
    hhld_inc_df = hhld_inc_df[ ( hhld_inc_df["INCSUPP"] < 99999 ) & ( hhld_inc_df["INCSS"] < 99999 ) & ( hhld_inc_df["INCWELFR"] < 99999 ) ]

    # Do row sum to check if recieving any of the benefits
    hhld_inc_df["BenefitReceipt"] = hhld_inc_df["FOODSTMP"] + hhld_inc_df["INCSUPP"] + hhld_inc_df["INCSS"] + hhld_inc_df["INCWELFR"]
    hhld_inc_df.loc[ hhld_inc_df["BenefitReceipt"] > 0, "BenefitReceipt" ] = 1

    # collapse indicators by household to get household receipt
    hhld_receipt_df = hhld_inc_df[["SAMPLE", "SERIAL", "BenefitReceipt", "PERWT"]]
    # collapse with sum operation so if 1 person has benefits they extend to household
    hhld_receipt_df = hhld_receipt_df.groupby(by=["SAMPLE", "SERIAL"], as_index=False).sum()
    # clip receipt again to be an indicator
    hhld_receipt_df.loc[ hhld_receipt_df["BenefitReceipt"] > 0, "BenefitReceipt" ] = 1

    # now create a variable tracking person weights for households recieving benefits
    hhld_receipt_df["BenRecWgt"] = hhld_receipt_df["BenefitReceipt"] * hhld_receipt_df["PERWT"]

    # merge in county variable for each household before collapsing by county
    hhld_receipt_df = pd.merge(left=hhld_receipt_df, right=hhld_cty_xwalk,
                               how='left', on=["SAMPLE", "SERIAL"])
    hhld_receipt_df.drop(["SAMPLE", "SERIAL", "BenefitReceipt"], axis=1, inplace=True)

    # collapse with sum operation by county to get weighted counts for total and receiving benefits
    hhld_receipt_df = hhld_receipt_df.groupby(by="FULLFIP", as_index=False).sum()

    # get person-weighted share with any benefits by dividing the remaining columns
    hhld_receipt_df["ShareRecBen"] = hhld_receipt_df["BenRecWgt"] / hhld_receipt_df["PERWT"]
    hhld_receipt_df = hhld_receipt_df[["FULLFIP", "ShareRecBen"]]

    # Lastly, get poor(20th percentile hhld income) share not recieving private health insurance by county
    ins_df = df[["FULLFIP", "Inc20thPctileInd", "HCOVPRIV", "PERWT"]]
    # filter to those below their county's 20th percentile total hhld income
    ins_df = ins_df[ ins_df["Inc20thPctileInd"] == 1 ]
    ins_df.drop("Inc20thPctileInd", axis=1, inplace=True)

    # convert to standard boolean (currently coded as 1 = no reciept, and 2 = reciept)
    ins_df["HCOVPRIV"] = ins_df["HCOVPRIV"] - 1

    # variables are complete (thank God) so can move to aggregation
    ins_df["RecWgt"] = ins_df["HCOVPRIV"] * ins_df["PERWT"]
    ins_df.drop("HCOVPRIV", axis=1, inplace=True)

    # collapse by county and sum person weight variables
    ins_df = ins_df.groupby(by="FULLFIP", as_index=False).sum()
    ins_df["ShareRecPriv"] = ins_df["RecWgt"] / ins_df["PERWT"]

    # now subtract from 1 to get complement: share not receiving private insurance
    ins_df["ShareNoRecPriv"] = 1 - ins_df["ShareRecPriv"]
    ins_df = ins_df[["FULLFIP", "ShareNoRecPriv"]]

    analyses_4_df = ins_df.set_index('FULLFIP')
    analyses_4_df = analyses_4_df.join([hhld_receipt_df.set_index('FULLFIP'), 
                                            median_non_priv_share_df.set_index('FULLFIP')],
                                        how='left').reset_index()
    
    # store outputs
    print(f"\nSaving outputs for year: {year}")
    analyses_4_df.to_csv(f"ACS_analysis/data/features/analyses_4_features_{year}.csv", index=False)
    print(f"\nANALYSES 4 COMPLETE FOR {year}")
    
def run_all_analyses(ddi_path:str="IPUMS_extract_codebook.xml", data_path:str="usa_00002.dat",
                     chunk_size:int=100000, year:int=None, analyses_list:list=[1,2,4]):
    
    if 1 in analyses_list:
        # run anlyses 1 
        analyses_1(ddi_path=ddi_path,
                   data_path=data_path,
                   chunk_size=chunk_size, year=year)
    
    if 2 in analyses_list:
        # run analyses 2 and 3
        analyses_2(ddi_path=ddi_path, data_path=data_path,
                       chunk_size=chunk_size, year=year, 
                       person_econ_xwalk_path=f"ACS_analysis/data/ref_xwalks/ref_data_xwalk_{year}.csv")

    if 4 in analyses_list:
        # run analyses 4 
        analyses_4(ddi_path=ddi_path, data_path=data_path,
                       chunk_size=chunk_size, year=year,
                       person_econ_xwalk_path=f"ACS_analysis/data/ref_xwalks/ref_data_xwalk_{year}.csv")
    
    print(f"\nREQUESTED ANALYSES COMPLETE FOR {year}")
    
def run_all_year_analyses(ddi_path:str="IPUMS_extract_codebook.xml", 
                          data_path:str="usa_00002.dat",
                          chunk_size:int=100000,
                          year_list:list=[2019, 2020, 2021, 2022, 2023, 2024],
                          analyses_list:list=[1,2,4]):
    
    for year in year_list:
        run_all_analyses(ddi_path=ddi_path, data_path=data_path,
                         chunk_size=chunk_size, year=year,
                         analyses_list=analyses_list)
    
