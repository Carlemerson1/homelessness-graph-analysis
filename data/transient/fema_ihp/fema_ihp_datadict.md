| Variable | Units | Definition | Source column(s) |
|---|---|---|---|
| `disasterNumber` | — | FEMA disaster number (links to DDS / DDD) | `disasterNumber` |
| `stcofips` | — | 5-digit county FIPS (via DDS name match) | DDS `stcofips` |
| `incident_begin` | date | Incident start date | DDS `incidentBeginDate` |
| `reg_renter` | count | Valid renter registrations | renters `validRegistrations` |
| `severe_renter` | count | Renters with major or substantial damage | `totalWithMajorDamage` + `totalWithSubstantialDamage` |
| `ha_renter` | USD | Renter housing assistance (rental) | renters `rentalAmount` |
| `reg_owner` | count | Valid owner registrations | owners `validRegistrations` |
| `severe_owner` | count | Owners with inspected damage > $30k | `femaInspectedDamageGreaterThan30000` |
| `damage_owner` | USD | FEMA-verified owner damage | owners `totalDamage` |
| `ha_owner` | USD | Owner housing assistance (repair/replace + rental) | `repairReplaceAmount` + `rentalAmount` |