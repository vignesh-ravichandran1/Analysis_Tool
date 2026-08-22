# Financial and Market Data Sources Specification

This document provides a comprehensive audit of external data sources evaluated for US and Canadian equities, including data licensing, rate limits, Canadian financial data limitations, Yahoo Finance legal risks, and the data quality status framework.

---

## 1. Data Source Evaluation Matrix

| Source | US | Canada | Fundamentals | Prices | Historical | Near Real-Time | Free | Automated Use | Key Limitations |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **SEC EDGAR API** | Yes | Dual-listed | Yes (XBRL) | No | Yes (2009+) | Real-time filings | Yes | Yes (10 req/s, User-Agent) | US filers only; custom XBRL tags |
| **SEDAR+ Portal** | No | Yes | Yes (PDFs) | No | Yes | Filing updates | Yes | No (Web portal only, anti-bot) | No public REST API for raw machine data |
| **Bank of Canada Valet** | No | Yes | FX & Macro | Yields | Yes (Decades) | Daily update | Yes | Yes (Generous REST API) | Macro, interest rates, and CAD/USD FX only |
| **Yahoo Finance (yfinance)**| Yes | Yes (TSX/TSXV)| Yes (Limited) | Yes | Yes (20+ yrs) | 15-min delayed | Yes | Uncertain (Scraping, un-official) | Fragile endpoints, legal risk, no SLA |
| **Finnhub (Free Tier)** | Yes | Limited | Basic | Yes | 1 year basic | 15-min delayed | Yes | Yes (60 req/min, Key req) | Canadian small-cap fundamentals absent |
| **FMP (Free Tier)** | Yes | Basic | Yes (5 yrs) | Yes | 5 years | End of day | Yes | Yes (250 req/day, Key req) | Limited Canadian free tier coverage |
| **Twelve Data (Free)** | Yes | Basic | Yes | Yes | 8 years EOD | 15-min delayed | Yes | Yes (8 req/min, 800/day) | Strict rate limits on free tier |
| **OpenFIGI API** | Yes | Yes | Mapping only | No | N/A | Real-time mapping | Yes | Yes (100 req/min, Key optional) | Identifier mapping service only |

---

## 2. Rigorous Canadian Financial Data Analysis

### The Canadian Regulatory Challenge
Unlike the US SEC EDGAR system, which mandates structured XBRL filings accessible via a free public REST API (`data.sec.gov`), Canadian regulatory filings submitted to SEDAR+ are published primarily as unstructured PDF documents without an official public REST API.

### Canadian Data Source Breakdown
1. **SEC EDGAR Form 40-F (Dual-Listed Canadian Equities)**:
   * **Scope**: Canadian companies listed on US exchanges (e.g., Shopify, Royal Bank of Canada, Toronto-Dominion Bank, Enbridge).
   * **Data Quality**: High (`VERIFIED`). Structured XBRL data available for free directly from SEC EDGAR.
   * **Limitation**: Only covers large-cap dual-listed Canadian equities (~230 companies). Does not cover TSX-only or TSXV small/mid-cap equities.
2. **Yahoo Finance Endpoints (`.TO` and `.V` Tickers)**:
   * **Scope**: Primary source for TSX and TSXV equities fundamentals and price history.
   * **Data Quality**: Medium (`PROVIDER_REPORTED` / `UNVERIFIED_SCRAPED`).
   * **Limitation**: Financial statements are limited to 4 years of history, line items are pre-aggregated, and endpoint definitions can break without notice.
3. **Bank of Canada Valet API**:
   * **Scope**: Macroeconomic data, CAD/USD exchange rates, policy interest rates, Canadian treasury yield curves, CPI inflation.
   * **Data Quality**: High (`VERIFIED`). Official government REST API.
   * **Role**: Used for converting USD financial metrics to CAD (and vice versa) and supplying risk-free interest rates for valuation models.

### Canadian Data Fallback & Integrity Strategy
The system explicitly recognizes that Canadian financial data obtained from secondary providers is NOT equivalent to SEC EDGAR XBRL data.
* **Core Rule**: Canadian non-SEC data is tagged with status `PROVIDER_REPORTED` or `UNVERIFIED_SCRAPED`.
* **Explicit Failure**: If key financial items (such as Operating Cash Flow or Capital Expenditures) are missing from Canadian source payloads, the system will mark Free Cash Flow as `MISSING` rather than fabricating or estimating values.

---

## 3. Yahoo Finance Validation & Legal Risk Analysis

### Detailed Audit of Yahoo Finance (`yfinance` / Public Endpoints)
* **Automated Access Restrictions**: Yahoo Finance does not offer an official public developer API. Third-party libraries (`yfinance`) query internal web endpoints (`/v10/finance/quoteSummary`). These endpoints rely on cookie/crumb headers and are subject to anti-scraping IP blocks.
* **Terms of Service**: Yahoo Terms of Service restrict automated scraping and prohibit commercial exploitation.
* **Data Licensing**: Unlicensed for commercial redistribution. Acceptable strictly for personal, private web applications under fair personal use.
* **Reliability & Stability**: Low SLA. Yahoo frequently alters response JSON schemas or tightens CORS/crumb controls, breaking third-party wrappers until community patches are issued.
* **Project Suitability**: Yahoo Finance is UNCERTAIN as a permanent data source.

### Architectural Mitigation: Provider Abstraction
To ensure Yahoo Finance can be removed or swapped without changing core financial models, the system mandates a strict **Provider Abstraction Layer** (`FinancialDataProvider` and `MarketDataProvider`). The core analysis engine only consumes normalized domain entities, completely isolated from Yahoo Finance API structures.

---

## 4. Data Quality & Confidence Framework

Every financial statement line item and metric stored in the database carries an explicit `data_quality_status`:

* **`VERIFIED`**: Extracted directly from official government XBRL filings (e.g., SEC EDGAR 10-K/10-Q). Full audit trail available.
* **`PROVIDER_REPORTED`**: Provided by a third-party API (e.g., Finnhub, Twelve Data) without raw XBRL validation.
* **`DERIVED`**: Deterministically calculated by our backend engine using reported facts (e.g., FCF = OCF - CapEx).
* **`ESTIMATED`**: User-defined or scenario-based forecast parameter.
* **`STALE`**: Reported data has not been updated within 120 days of period end.
* **`MISSING`**: Required source data was incomplete or unavailable from providers.

### Strict Calculation Rule
If required source data is tagged as `MISSING`, dependent calculations must fail explicitly with a message such as:
`FCF unavailable — insufficient source data.`
The engine must NEVER silently estimate missing values or treat nulls as zero.
