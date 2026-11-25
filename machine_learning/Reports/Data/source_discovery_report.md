# Source Discovery and Verification Report

Research date: 2026-12-29

Total sources investigated: 12

| ID | Source | Provider | Coverage | Unit | Access | Result |
|---|---|---|---|---|---|---|
| S01 | Agriculture Marketing Information Service (AMIS), Punjab | Market Committee Layyah (District Layyah) via AMIS daily entry | Daily market reports from 2007-05-09 to present (verified with queries for 2007-05-09, 201 | PKR per 100 kg | None | SELECTED as primary source. Daily collection pipeline implemented and executed. |
| S02 | Agriculture Marketing Information Service (AMIS), Punjab | AMIS Punjab | 1991-2007 historical reports for 5 major cities (Faisalabad, Gujranwala, Lahore, Multan, S | PKR per 100 kg | None | Not usable for target: Layyah not covered; older report viewer returns configuration error. |
| S03 | PakDataHub | AMIS Punjab (directorate) and Sindh agriculture department | Markets metadata reports Layyah: first_date 2007-05-09, last_date 2026-12-25; Wheat commod | PKR per 100 kg | API key (free account signup or paid plan) | Marker verified without key; prices blocked pending user-provided API key. |
| S04 | MandiOye.com | AMIS Punjab (aggregator) | 48 embedded daily points for Layyah wheat: 2026-08-28 to 2026-10-27 (page history window) | Rs/100 kg | None | Used as cross-check only; too short for training. |
| S05 | AgriBazaar Pakistan | AgriBazaar | Current day rate displayed (29 Dec 2026: PKR 6,280 per 40 kg); no historical archive found | PKR per 40 kg | None | Inspected only; history not available in public page; current quote differs from AMIS-based values - not used. |
| S06 | KissanMarket.pk | KissanMarket (aggregator) | 7 reported observations; latest 8 Sep 2026 (average Rs 4,553/maund, range 4,500-4,610) | PKR per 40 kg (maund) | None | Inspected; too few observations for modelling. |
| S07 | KisanKaPakistan.com.pk | Aggregator referencing AMIS | Recent daily rates page (2026 dates present, ~20 distinct quote dates) | PKR per maund / 40 kg | None | Inspected; short history; not used for training. |
| S08 | Agriculture Department, Government of Punjab | Agripunjab portal | Portal reachable; general agriculture information and policy documents. No Layyah daily wh | Mixed | None | Investigated as potential policy/context source; no daily price series extracted. |
| S09 | Pakistan Bureau of Statistics / Bureau of Statistics Punjab / opendata.com.pk / api.gov.pk | Government of Pakistan / Punjab portals | Reachable portals; national/provincial statistics (CPI, prices) and policy notices. No Lay | Index / PKR | Some datasets may need registration | Context leads only; not used for target series. |
| S10 | National / international open data (FAO, WFP, World Bank, HDX, Kaggle, GitHub, Zenodo) | Various | Not exhaustively searched. These sources generally carry national/provincial wheat product | USD or PKR, various | None for most | Listed as research leads only; no data downloaded. Not a genuine Layyah daily wheat source. |
| S11 | Agriculture Policy Institute (API), Government of Pakistan | API monthly wholesale price reports | Reported to publish monthly wholesale prices by market; not verified in this session | PKR per 40 kg / 100 kg (to verify) | Unknown | Not accessible/verified during this session; listed as follow-up lead for pre-2007 monthly coverage. |
| S12 | AMIS 'Markets in the Punjab' and AMIS statistics pages | AMIS Punjab | Market list and agricultural statistics; holding for future supporting market research | Various | None | AMIS DistrictCities page used to verify Layyah market id 16 and map district markets (Fatehpur id 77 etc.). |

## Notes
- S01 (official AMIS Punjab daily market page) is the primary source. It gives genuine Layyah Mandi wheat wholesale quotes (Min, Max, FQP, quantity) for any selected date since 2007-05-09.
- AMIS historical archive before May 2007 covers only five major cities. Layyah is not in it, so genuine Layyah daily data before 2007-05-09 could not be found in this session.
- S03 (PakDataHub) mirrors AMIS daily prices including Layyah since 2007-05-09; its prices endpoint needs an API key. A free key covers only the last year; full history needs a paid plan.