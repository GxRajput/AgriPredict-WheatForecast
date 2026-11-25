"""Source discovery and verification registry (actual research findings).

Records every source investigated during this development session, with
fields required by the project: publisher, provider, URL, coverage, unit,
frequency, access restrictions, licence, reliability evidence, extraction result
and limitations. Writes JSON + Markdown reports and seeds the SQLite sources table.

Run:
    .venv/Scripts/python.exe Machine_Learning/Data_Collection/Source_Discovery/source_registry.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from Shared import db
from Shared.config import REPORTS
from Shared.utils import pkt_now_iso

RESEARCH_DATE = "2026-12-29"

SOURCES = [
    {
        "source_id": "S01", "publisher": "Agriculture Marketing Information Service (AMIS), Punjab",
        "original_data_provider": "Market Committee Layyah (District Layyah) via AMIS daily entry",
        "access_platform": "Official website (public ASP.NET page)", "source_url": "http://www.amis.pk/ViewPrices.aspx?searchType=1&commodityId=16",
        "historical_coverage": "Daily market reports from 2007-05-09 to present (verified with queries for 2007-05-09, 2010-06-15, 2015-06-15, 2018-05-02, 2019-05-02, 2026-09-08)",
        "market_identity": "Layyah Mandi (AMIS district market id 16)", "commodity_identity": "Wheat (AMIS commodity id 1)",
        "price_definition": "Wholesale auction price: Min, Max, FQP (fair/modal) price", "measurement_unit": "PKR per 100 kg",
        "frequency": "Daily on reporting days (sparse; no quote on some days)", "available_format": "HTML (form per date)",
        "access_restrictions": "None; public page. HTTPS endpoint failed on test network (TLS), plain HTTP works. Server is slow (~2 s/request) and returned 503 briefly after aggressive parallel requests.",
        "authentication_requirements": "None", "cost": "Free", "licence": "Public government publication (AMIS Punjab)",
        "research_date": RESEARCH_DATE, "reliability_evidence": "Official Punjab government market information service; prices entered by market committees",
        "extraction_result": "SELECTED as primary source. Daily collection pipeline implemented and executed.",
        "remaining_limitations": "No API; one request per date; market closed days return no quote; online archive starts 2007-05-09 (not 2001).",
    },
    {
        "source_id": "S02", "publisher": "Agriculture Marketing Information Service (AMIS), Punjab",
        "original_data_provider": "AMIS Punjab", "access_platform": "Official website",
        "source_url": "http://www.amis.pk/HistoricalPrices.aspx",
        "historical_coverage": "1991-2007 historical reports for 5 major cities (Faisalabad, Gujranwala, Lahore, Multan, Sargodha) and 12 major crops",
        "market_identity": "Major cities only - Layyah not included", "commodity_identity": "Wheat",
        "price_definition": "Wholesale monthly prices", "measurement_unit": "PKR per 100 kg",
        "frequency": "Monthly", "available_format": "Report viewer (configuration error on retrieval)",
        "access_restrictions": "Public", "authentication_requirements": "None", "cost": "Free",
        "licence": "Public government publication", "research_date": RESEARCH_DATE,
        "reliability_evidence": "Official AMIS historical archive", "extraction_result": "Not usable for target: Layyah not covered; older report viewer returns configuration error.",
        "remaining_limitations": "Cannot provide genuine Layyah daily prices before 2007-05-09.",
    },
    {
        "source_id": "S03", "publisher": "PakDataHub", "original_data_provider": "AMIS Punjab (directorate) and Sindh agriculture department",
        "access_platform": "REST API", "source_url": "https://api.pakdatahub.com/v1/agri/prices?commodity=1&market=16",
        "historical_coverage": "Markets metadata reports Layyah: first_date 2007-05-09, last_date 2026-12-25; Wheat commodity_id 1, unit pkr_per_100kg",
        "market_identity": "Layyah market_id 16 (verified from public /v1/agri/markets endpoint)", "commodity_identity": "Wheat commodity_id 1 (verified from /v1/agri/commodities)",
        "price_definition": "fqp (fair quality price) plus min/max", "measurement_unit": "PKR per 100 kg",
        "frequency": "Daily", "available_format": "JSON / CSV", "access_restrictions": "Prices endpoint requires X-API-Key (401 'missing API key' without key). Free tier: 500 calls/month, last 1 year of history; paid plans for deeper history.",
        "authentication_requirements": "API key (free account signup or paid plan)", "cost": "Free tier / paid plans",
        "licence": "PakDataHub terms of service", "research_date": RESEARCH_DATE,
        "reliability_evidence": "Independent API that republishes official AMIS data with documented provenance",
        "extraction_result": "Marker verified without key; prices blocked pending user-provided API key.",
        "remaining_limitations": "Requires account/API key; full 2007+ history needs paid plan. Importer ready for authorized use.",
    },
    {
        "source_id": "S04", "publisher": "MandiOye.com", "original_data_provider": "AMIS Punjab (aggregator)",
        "access_platform": "Website", "source_url": "https://mandioye.com/amis/commodity/wheat/layyah",
        "historical_coverage": "48 embedded daily points for Layyah wheat: 2026-08-28 to 2026-10-27 (page history window)",
        "market_identity": "Layyah city", "commodity_identity": "Wheat",
        "price_definition": "Min, Max, FQP as reported by AMIS", "measurement_unit": "Rs/100 kg",
        "frequency": "Daily", "available_format": "HTML (embedded JSON)",
        "access_restrictions": "Public; not affiliated with AMIS", "authentication_requirements": "None", "cost": "Free",
        "licence": "MandiOye terms", "research_date": RESEARCH_DATE,
        "reliability_evidence": "Independent aggregator; data matches AMIS layout; reported a 41,000 Rs/100kg outlier for 2026-11-12",
        "extraction_result": "Used as cross-check only; too short for training.",
        "remaining_limitations": "Short history window; aggregation errors observed (outlier).",
    },
    {
        "source_id": "S05", "publisher": "AgriBazaar Pakistan", "original_data_provider": "AgriBazaar", "access_platform": "Website",
        "source_url": "https://agribazaar.com.pk/mandi-rates/wheat/layyah",
        "historical_coverage": "Current day rate displayed (29 Dec 2026: PKR 6,280 per 40 kg); no historical archive found in page",
        "market_identity": "Layyah Ghalla Mandi", "commodity_identity": "Wheat", "price_definition": "Wholesale rate per maund (40 kg)",
        "measurement_unit": "PKR per 40 kg", "frequency": "Daily", "available_format": "HTML",
        "access_restrictions": "Public website; terms not confirmed", "authentication_requirements": "None", "cost": "Free",
        "licence": "Not confirmed", "research_date": RESEARCH_DATE, "reliability_evidence": "Commercial platform; source of daily rates not fully documented",
        "extraction_result": "Inspected only; history not available in public page; current quote differs from AMIS-based values - not used.",
        "remaining_limitations": "No historical series; used as secondary market indicator only.",
    },
    {
        "source_id": "S06", "publisher": "KissanMarket.pk", "original_data_provider": "KissanMarket (aggregator)", "access_platform": "Website",
        "source_url": "https://kissanmarket.pk/mandi/wheat/layyah",
        "historical_coverage": "7 reported observations; latest 8 Sep 2026 (average Rs 4,553/maund, range 4,500-4,610)",
        "market_identity": "Layyah", "commodity_identity": "Wheat (Gandum)", "price_definition": "Reported mandi average per maund",
        "measurement_unit": "PKR per 40 kg (maund)", "frequency": "Irregular", "available_format": "HTML",
        "access_restrictions": "Public", "authentication_requirements": "None", "cost": "Free", "licence": "Not confirmed",
        "research_date": RESEARCH_DATE, "reliability_evidence": "Aggregator; small number of observations",
        "extraction_result": "Inspected; too few observations for modelling.", "remaining_limitations": "Very short history.",
    },
    {
        "source_id": "S07", "publisher": "KisanKaPakistan.com.pk", "original_data_provider": "Aggregator referencing AMIS", "access_platform": "Website",
        "source_url": "https://www.kisankapakistan.com.pk/prices/layyah/wheat",
        "historical_coverage": "Recent daily rates page (2026 dates present, ~20 distinct quote dates)", "market_identity": "Layyah",
        "commodity_identity": "Wheat", "price_definition": "Mandi rate", "measurement_unit": "PKR per maund / 40 kg",
        "frequency": "Daily", "available_format": "HTML", "access_restrictions": "Public", "authentication_requirements": "None",
        "cost": "Free", "licence": "Not confirmed", "research_date": RESEARCH_DATE,
        "reliability_evidence": "Aggregator; links directly to AMIS ViewPrices", "extraction_result": "Inspected; short history; not used for training.",
        "remaining_limitations": "Limited archive.",
    },
    {
        "source_id": "S08", "publisher": "Agriculture Department, Government of Punjab", "original_data_provider": "Agripunjab portal",
        "access_platform": "Website", "source_url": "https://agripunjab.gov.pk/",
        "historical_coverage": "Portal reachable; general agriculture information and policy documents. No Layyah daily wheat price series identified in this session.",
        "market_identity": "Punjab (general)", "commodity_identity": "Agriculture (general)", "price_definition": "Mixed",
        "measurement_unit": "Mixed", "frequency": "Mixed", "available_format": "HTML/PDF", "access_restrictions": "Public",
        "authentication_requirements": "None", "cost": "Free", "licence": "Government publication", "research_date": RESEARCH_DATE,
        "reliability_evidence": "Official provincial agriculture department", "extraction_result": "Investigated as potential policy/context source; no daily price series extracted.",
        "remaining_limitations": "Not a daily Layyah wheat price source.",
    },
    {
        "source_id": "S09", "publisher": "Pakistan Bureau of Statistics / Bureau of Statistics Punjab / opendata.com.pk / api.gov.pk",
        "original_data_provider": "Government of Pakistan / Punjab portals", "access_platform": "Web portals",
        "source_url": "https://www.pbs.gov.pk/ ; https://bos.punjab.gov.pk/ ; https://opendata.com.pk/ ; https://api.gov.pk/policies",
        "historical_coverage": "Reachable portals; national/provincial statistics (CPI, prices) and policy notices. No Layyah daily wheat mandi series identified in this session.",
        "market_identity": "National/provincial aggregates", "commodity_identity": "Various", "price_definition": "Aggregate price indices",
        "measurement_unit": "Index / PKR", "frequency": "Monthly", "available_format": "HTML/Excel/PDF",
        "access_restrictions": "Public", "authentication_requirements": "Some datasets may need registration", "cost": "Free",
        "licence": "Government open data (per portal policy)", "research_date": RESEARCH_DATE,
        "reliability_evidence": "Official statistical agencies", "extraction_result": "Context leads only; not used for target series.",
        "remaining_limitations": "No market-level daily Layyah wheat quotes.",
    },
    {
        "source_id": "S10", "publisher": "National / international open data (FAO, WFP, World Bank, HDX, Kaggle, GitHub, Zenodo)",
        "original_data_provider": "Various", "access_platform": "Web portals/platforms",
        "source_url": "https://data.fao.org/ ; https://data.humdata.org/ ; https://www.kaggle.com/ ; https://zenodo.org/",
        "historical_coverage": "Not exhaustively searched. These sources generally carry national/provincial wheat production, prices or trade data, not daily Layyah Mandi quotes.",
        "market_identity": "Region/country level", "commodity_identity": "Wheat (aggregate)", "price_definition": "Producer/market/international prices",
        "measurement_unit": "USD or PKR, various", "frequency": "Monthly/quarterly/yearly", "available_format": "CSV/JSON/PDF",
        "access_restrictions": "Public (some registration)", "authentication_requirements": "None for most", "cost": "Free",
        "licence": "Varies by dataset", "research_date": RESEARCH_DATE,
        "reliability_evidence": "Recognised international/open platforms", "extraction_result": "Listed as research leads only; no data downloaded. Not a genuine Layyah daily wheat source.",
        "remaining_limitations": "Aggregate, not target-market daily observations. Could be used later for macroeconomic/context features.",
    },
    {
        "source_id": "S11", "publisher": "Agriculture Policy Institute (API), Government of Pakistan",
        "original_data_provider": "API monthly wholesale price reports", "access_platform": "Monthly reports (PDF/Excel)",
        "source_url": "Not retrieved in this session (research lead from project brief)",
        "historical_coverage": "Reported to publish monthly wholesale prices by market; not verified in this session",
        "market_identity": "District markets (to verify)", "commodity_identity": "Wheat", "price_definition": "Monthly wholesale price",
        "measurement_unit": "PKR per 40 kg / 100 kg (to verify)", "frequency": "Monthly", "available_format": "PDF/Excel (to verify)",
        "access_restrictions": "Public (to verify)", "authentication_requirements": "Unknown", "cost": "Free (to verify)",
        "licence": "Government publication (to verify)", "research_date": RESEARCH_DATE,
        "reliability_evidence": "Government research institute", "extraction_result": "Not accessible/verified during this session; listed as follow-up lead for pre-2007 monthly coverage.",
        "remaining_limitations": "Monthly data only; cannot replace daily prices; pre-2007 Layyah coverage not verified.",
    },
    {
        "source_id": "S12", "publisher": "AMIS 'Markets in the Punjab' and AMIS statistics pages", "original_data_provider": "AMIS Punjab",
        "access_platform": "Official website", "source_url": "http://www.amis.pk/PDF/Markets in the Punjab.pdf ; http://www.amis.pk/Agristatistics/Statistics.aspx",
        "historical_coverage": "Market list and agricultural statistics; holding for future supporting market research", "market_identity": "Various",
        "commodity_identity": "Various", "price_definition": "List/statistics", "measurement_unit": "Various", "frequency": "Reference",
        "available_format": "PDF/HTML", "access_restrictions": "Public", "authentication_requirements": "None", "cost": "Free",
        "licence": "Public government publication", "research_date": RESEARCH_DATE,
        "reliability_evidence": "Official AMIS", "extraction_result": "AMIS DistrictCities page used to verify Layyah market id 16 and map district markets (Fatehpur id 77 etc.).",
        "remaining_limitations": "District list has one main market per district; tehsil mandis (Chowk Azam, Karor, Chaubara) not separately listed.",
    },
]


def run() -> dict:
    REPORTS.mkdir(parents=True, exist_ok=True)
    out_json = REPORTS / "Data" / "source_registry.json"
    out_md = REPORTS / "Data" / "source_discovery_report.md"
    payload = {"generated_at": pkt_now_iso(), "research_date": RESEARCH_DATE, "sources": SOURCES,
               "summary": {"total_investigated": len(SOURCES), "reachable": sum(1 for s in SOURCES if s["access_restrictions"] != "Unknown"),
                           "primary_selected": ["S01"], "government_sources": ["S01", "S02", "S08", "S09", "S11", "S12"],
                           "private_commercial_sources": ["S03", "S04", "S05", "S06", "S07"]}}
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    lines = ["# Source Discovery and Verification Report", "",
             f"Research date: {RESEARCH_DATE}", "",
             f"Total sources investigated: {len(SOURCES)}", "",
             "| ID | Source | Provider | Coverage | Unit | Access | Result |", "|---|---|---|---|---|---|---|"]
    for s in SOURCES:
        lines.append(f"| {s['source_id']} | {s['publisher']} | {s['original_data_provider']} | {s['historical_coverage'][:90]} | {s['measurement_unit']} | {s['authentication_requirements']} | {s['extraction_result']} |")
    lines += ["", "## Notes", "- S01 (official AMIS Punjab daily market page) is the primary source. It gives genuine Layyah Mandi wheat wholesale quotes (Min, Max, FQP, quantity) for any selected date since 2007-05-09.",
              "- AMIS historical archive before May 2007 covers only five major cities. Layyah is not in it, so genuine Layyah daily data before 2007-05-09 could not be found in this session.",
              "- S03 (PakDataHub) mirrors AMIS daily prices including Layyah since 2007-05-09; its prices endpoint needs an API key. A free key covers only the last year; full history needs a paid plan."]
    out_md.write_text("\n".join(lines), encoding="utf-8")
    # seed DB sources table
    con = db.init_db()
    for s in SOURCES:
        con.execute(
            """INSERT OR REPLACE INTO sources (source_key, name, publisher, original_provider, access_platform, url, coverage,
               price_definition, unit, frequency, cost, licence, reliability, research_date, status, limitations)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (s["source_id"], s["publisher"], s["publisher"], s["original_data_provider"], s["access_platform"], s["source_url"],
             s["historical_coverage"], s["price_definition"], s["measurement_unit"], s["frequency"], s["cost"], s["licence"],
             s["reliability_evidence"], s["research_date"], s["extraction_result"], s["remaining_limitations"]),
        )
    con.commit(); con.close()
    return payload["summary"]


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
