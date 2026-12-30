# 03. Data Source Research, Collection and Authentication

Full registry: `Reports/Data/source_registry.json` and
`Reports/Data/source_discovery_report.md` (12 sources S01-S12).

## Sources investigated

| ID | Source | Result |
|---|---|---|
| S01 | AMIS Punjab daily wholesale price list (amis.pk) | **Primary source. Accessible over HTTP.** Layyah market id 16, wheat id 1, modal/FQP price in PKR per 100 kg. Online archive for Layyah starts 2007-05-09. Used. |
| S02 | AMIS Punjab historical prices page | Index only; links to the same daily list. Not independent. |
| S03 | AMIS agricultural statistics (PDF/Excel) | Monthly and annual statistics, not daily quotes. Not used for daily targets. |
| S04 | PakDataHub Agri API | Same AMIS data behind an API key. Needs `PAKDATAHUB_API_KEY`. Free tier: 500 calls/month, last 1 year; full history paid. Not purchased. Importer ready. |
| S05 | MandiOye Layyah wheat page | Aggregator showing the same AMIS quotes. Not independent. |
| S06 | AgriBazaar Layyah wheat | Republished mandi rates, terms restrict scraping. Not used. |
| S07 | Kissan Market Layyah | Republished rates. Not used. |
| S08 | Kissan Pakistan Layyah | Republished rates. Not used. |
| S09 | agripunjab.gov.pk | Policy and agriculture pages, no machine-readable Layyah daily history. |
| S10 | Pakistan Bureau of Statistics | National and provincial statistics, no Layyah daily quotes. |
| S11 | punjab.gov.pk / BOS Punjab | Development statistics, not daily market data. |
| S12 | open data / academic repositories investigated | No verified Layyah Mandi daily wheat series with usable licence. |

The project does not claim that every website on the internet was checked. This is the full
set of sources investigated during development.

## Why AMIS is the primary source

- It is the official Punjab Agricultural Marketing Information System.
- It publishes the Layyah wheat wholesale modal price (FQP) for a given date.
- Other listed sites repeat AMIS numbers. They must not count as independent confirmation.
- The older AMIS historical report (1991-2007) covers only five major cities and excludes Layyah.
  So 2001-2007 Layyah daily data were not found in any accessible official source.

## Collector behaviour (`amis_collector.py`)

- Requests `http://www.amis.pk/ViewPrices.aspx?searchType=1&commodityId=16` and posts the date
  in the AMD date... form field (`ctl00$cphPage$DateTextBox`, format MM/DD/YYYY) with the wheat
  checkbox checked (`ReminderButton=Show prices`).
- Parses the result table row for wheat: min, max, FQP (modal), quantity, in PKR per 100 kg.
- Converts to PKR per 40 kg with `x 0.4`, keeps the original unit and min/max.
- Saves every parsed quote to `raw_quotes` and upserts `daily_observations` with duplicate
  prevention (one row per market, commodity and date).
- Records every checked date in `amis_dates_checked` (persistent checkpoint with `has_data`).
- Sequential request mode (`--workers 1 --reverse --delay 0.1`): newest date first, about
  2-6 seconds per date when the server is healthy.
- Retries with backoff, timeouts and failed-request logging.
- Running 8+ parallel workers caused AMIS 503 errors and timeouts. Parallelism gave no gain, so
  the project defaults to sequential requests.

## Collection result (2026-12-29)

- 281+ date checks saved in the checkpoint; 241 raw Layyah wheat quotes stored.
- Verified observations after quality checks: 233.
- First genuine quote: 2007-05-09. Latest genuine quote: 2026-10-27 (PKR 4,800 / 40 kg).
- The full 2007-2026 range has about 7,000 dates. Collection is resumable and still pending
  because the AMIS server becomes slow or blocks repeated requests. See `NEXT_ACTIONS.md`.

## PakDataHub importer

`Machine_Learning/Data_Collection/API_Collectors/pakdatahub_collector.py` reads
`PAKDATAHUB_API_KEY` from `.env` and calls the documented endpoints. It refuses to run without
a key. No key was purchased. No API key is stored in the source code, logs or reports.

## Ethical and access rules

- No authentication bypass, no CAPTCHA bypass, no paywall bypass.
- TLS verification is never disabled.
- Requests are rate-limited; the server is not flooded.
- Raw data are preserved; corrections are logged in the database.
