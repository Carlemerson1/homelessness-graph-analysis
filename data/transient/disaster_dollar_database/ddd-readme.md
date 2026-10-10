# Disaster Dollar Database (DDD) Dataset

## Overview

Disaster Dollar Database is a program led by Sarah Labowitz through the Carnegie Endowment for International Peace. This dataset tracks federal disaster declarations and associated funding allocations across multiple programs: FEMA Individuals and Households Program (IHP), FEMA Public Assistance (PA), HUD’s Community Development Block Grant-Disaster Recovery (CDBG-DR) program, and the Small Business Administration’s (SBA) Disaster Loan Program. FEMA data was accessed through OpenFEMA. HUD data was collected through the Federal Register. SBA data was accessed through the SBA Office of Disaster Assistance disaster loan dataset.

## Data Structure

The dataset is organized by incident, with each row representing a unique event.

### Key Columns

#### Event Information

- `year`: Year of the disaster event **Note** *(2018-2024)*
- `event`: Name/description of the disaster event; formatted based on FEMA’s typical event name on its individual incident websites  
- `incident_number`: Unique FEMA identifier for the disaster incident  
- `incident_start`: Start date of the incident (YYYY-MM-DD) as determined by FEMA  
- `incident_end`: End date of the incident (YYYY-MM-DD) as determined by FEMA  
- `declaration_date`: Date of presidential disaster declaration (YYYY-MM-DD)  
- `days_to_declaration_from_start`: Number of days between the incident start date and the presidential disaster declaration date  
- `days_to_declaration_from_end`: Number of days between the incident end date and the presidential disaster declaration date. This value can be negative when a declaration is issued before the incident’s official end date, which is common for ongoing events.  
- `declaration_url`: Link to the official FEMA incident website. Note that FEMA is not consistent in posting websites in English or Spanish; some pages may be in Spanish.  
- `state`: State abbreviation where the incident occurred. Note that the same event may impact multiple jurisdictions (e.g. Hurricane Isabel in North Carolina, Virginia, Maryland, District of Columbia, Delaware, and West Virginia); FEMA assigns individual incident numbers to each jurisdiction.   
- `incident_type`: Type of event (e.g., hurricane, flood) as determined by FEMA **Note** *(kept incidents that can cause mass displacement)*

#### Assistance Programs

**Note** *IHP is the only funding type that measures household level damage/need, which is what would plausibly inform us regarding CoC-level transient homelessness drivers. PA may be helpful, but this is government level funding, and doesnt tell us much about displacement (think debris/road/utilities damage). SBA Loans depend on creditworthiness, skews to higher income individuals. HUG CDBG-DR is allocated to states and localities, not to CoCs, and flows 1-3+ years after disaster (measures recovery effort as opposed to impact).*

*See about pulling county level housing assistance program data (OpenFEMA?)*

- `valid_ihp_applications`: Number of valid FEMA Individual and Household Program applications  
- `eligible_ihp_applications`: Number of approved FEMA IHP applications   
- `ihp_eligibility_rate`: Percentage of FEMA IHP applications approved (eligible applications divided by valid applications)  
- `ihp_average_award`: Average amount awarded per eligible FEMA IHP application (USD) (total IHP divided by eligible applications)  
- `ihp_total`: Total FEMA IHP funding allocated (USD). Note that FEMA pushes updates to its individual incident websites on a rolling basis; there may be discrepancies between this dataset and the “funding obligations” section of FEMA incident websites between dataset updates, especially for recent incidents.  

*I kept these aggregate counts below, but I dont think they are necessary for our research*

- `pa_total`: Total FEMA Public Assistance funding allocated (USD)  
- `pa_projects_count`: Number of FEMA Public Assistance projects  
- `cdbg_dr_allocation`: Sum of all HUD Community Development Block Grant-Disaster Recovery allocation amounts (USD) for the incident
- `sba_total_approved_loan_amount`: Total Small Business Administration disaster loan funding approved for the incident (USD), including both home and business loans. See the SBA section below for the years covered.

**DID NOT KEEP COLUMNS LISTED BELOW THIS POINT**

#### Federal Register Notices (FRN)

Congress appropriates funding to HUD for individual incidents on an emergency basis; HUD publishes its allocations to jurisdictions in the Federal Register. Based on the number of Congressional appropriations for an individual disaster, there are up to four Federal Register Notices (FRN1-FRN4) for an incident:

- `frn{n}_date`: Publication date of the nth Federal Register Notice  
- `frn{n}_url`: URL to access the Federal Register Notice  
- `frn1_days_since_disaster`: Days between the presidential disaster declaration and the first FRN. This field is provided for FRN1 only.

For each FRN, multiple grantees may be listed for an individual incident: up to 9 for FRN1, up to 4 each for FRN2 and FRN3, and 1 for FRN4. For example, for 2011 Alabama Severe Storms, Tornadoes, Straight-line Winds, and Flooding (1971), there are four grantees in FRN1: State of Alabama, City of Tuscaloosa, Jefferson County, and City of Birmingham. Each grantee received CDBG-DR funding to recover from the incident.

- `frn{n}_grantee{m}_name`: Name of the mth grantee for FRN n  
- `frn{n}_grantee{m}_url`: Associated URL for the grantee  
- `frn{n}_grantee{m}_amount`: Amount allocated to the grantee (USD). Note that HUD often allocates funding to an individual grantee for multiple incidents. The original amount in the FRN is divided equally across the incidents in the dataset. Refer to the FRN to identify the original allocation amount. 

#### Small Business Administration Disaster Loan Data

SBA loan data has been aggregated to reflect the total dollar amount of approved disaster loan per FEMA incident. Information on the breakdown between SBA disaster business loans and disaster home/residential loans are provided in years where such reporting was made available (FY2020-2022). SBA loan data currently extends up to FY 2022; incidents after FY 2022 show $0 in the SBA columns. 

- `sba_loan_count`: Total number of SBA disaster loans approved for the incident
- `sba_home_approved_loan_amount`: Total SBA disaster loan funding approved for home/residential loans (USD). Data available for fiscal years 2020-2022; other years show $0 as the home/business breakdown was not tracked
- `sba_home_loan_count`: Number of SBA disaster loans approved for home/residential purposes. Data available for fiscal years 2020-2022; other years show 0
- `sba_business_approved_loan_amount`: Total SBA disaster loan funding approved for business loans (USD). Data available for fiscal years 2020-2022; other years show $0 as the home/business breakdown was not tracked
- `sba_business_loan_count`: Number of SBA disaster loans approved for business purposes. Data available for fiscal years 2020-2022; other years show 0

## Data Formats

- Dates: ISO 8601 format (YYYY-MM-DD)  
- Missing Values: Represented as `NA`  
- Monetary Values: All amounts in USD, stored as numbers without currency symbols or thousand separators  
- Percentages: Stored as decimal numbers without percentage sign (e.g., 47.8 for 47.8%)

## Usage Notes

1. Some disasters may not have all FRNs or grantees  
2. Some disasters may not have IHP and or PA  
3. Monetary values should be treated as historical amounts from time of allocation  
4. URLs should be verified before use as they may change over time  
5. Carnegie’s Sustainability, Climate, and Geopolitics program maintains backup copies of OpenFEMA and relevant Federal Register Notices. 

## Data Update Frequency

The current version shows data up to May 31, 2026.

## Contact Information

Please contact Sarah Labowitz at [sarah.labowitz@ceip.org](mailto:sarah.labowitz@ceip.org) with any inquiries.  
