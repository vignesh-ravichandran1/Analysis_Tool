# Phase 1 Product & Implementation Specification

This document defines the complete technical and functional specification for Phase 1 of the financial analysis and valuation web application.

---

## 1. Phase 1 Functional Requirements

Phase 1 delivers a hyper-focused, remote-deployed application designed to answer one central question:
> **"At today's purchase price, what long-term expected return does this investment offer based on actual financial data?"**

### Core Requirements
1. **Security Identification & Lookup**: Accept user input as `Ticker:Exchange` (e.g. `AAPL:NASDAQ` or `SHOP:TSX`).
2. **US & Canadian Equities Data Ingestion**:
   * US Equities: Fetch authoritative XBRL financial facts directly from SEC EDGAR API (`data.sec.gov`).
   * Canadian Equities: Fetch financial statements via `CanadianProvider` (Yahoo Finance endpoints + Bank of Canada Valet API).
3. **Data Provenance & Raw Payload Lake**: Save every raw JSON response payload unchanged in PostgreSQL before parsing.
4. **Data Quality Classification**: Mark every line item and metric with an explicit status (`VERIFIED`, `PROVIDER_REPORTED`, `DERIVED`, `ESTIMATED`, `STALE`, `MISSING`).
5. **Deterministic Metric Normalization**: Compute fundamental metrics (Revenue, CAGR, Margins, EPS, FCF, ROIC, Net Debt, Share Buybacks/Dilution).
6. **Valuation & Scenario Modeling**: Execute deterministic DCF, Reverse DCF (implied growth rate), and a 3-scenario matrix (Bear, Base, Bull).
7. **Expected Long-Term Return Calculation**: Compute the probability-weighted annualized Internal Rate of Return (IRR) over a 5 to 10-year holding period.
8. **UI Dashboard**: Render a clean, modern dashboard showing company details, fundamental metrics, valuation models, scenario inputs, and expected IRR.
9. **Two-User Authentication**: Pre-seeded user accounts for me and my wife using secure JWT sessions in HTTP-only cookies.
10. **Zero Mandatory AI Dependency**: 100% of Phase 1 functionality runs in deterministic code without LLM API calls.

---

## 2. User Flows

### Flow 1: Authentication
1. User navigates to web application URL.
2. User enters email and password on login page.
3. FastAPI backend validates credentials (bcrypt password hash) and issues a secure, HTTP-only, SameSite JWT session cookie.
4. User is redirected to the main security analysis dashboard.

### Flow 2: Security Analysis (`AAPL:NASDAQ` or `SHOP:TSX`)
1. User enters `AAPL:NASDAQ` or `SHOP:TSX` into the search bar.
2. Backend resolves ticker, exchange, company name, CIK, and currency.
3. System checks local cache:
   * If fresh data (< 24 hours old) exists, backend loads statement facts and market price.
   * If cache is stale or missing, backend triggers data ingestion via provider interfaces (`SECProvider` or `CanadianProvider`).
4. System calculates normalized financial facts, quality tags, and valuation models.
5. Frontend displays analysis view with Company Header, Data Quality Badges, Fundamental Table, Valuation Matrix, and Expected Return (IRR) card.

### Flow 3: Customizing Scenario Assumptions
1. User opens Scenario Controls panel on the stock view.
2. User adjusts scenario parameters (e.g. Base Case 5-Year Revenue CAGR from 10% to 12%, or Exit Multiple from 20x to 18x).
3. Frontend triggers instant deterministic recalculation via `POST /api/valuation/scenarios`.
4. Dashboard updates Expected IRR %, terminal share price, and margin of safety in real time.

---

## 3. API Endpoints Specification

### Authentication
* `POST /api/v1/auth/login`: Authenticates user credentials and sets HTTP-only session cookie.
* `POST /api/v1/auth/logout`: Clears session cookie.
* `GET /api/v1/auth/me`: Returns current logged-in user profile.

### Securities & Data Ingestion
* `GET /api/v1/securities/search?q={query}`: Autocomplete search for US and Canadian tickers.
* `GET /api/v1/securities/{id}`: Returns company profile, exchange, currency, latest price, and data freshness timestamps.
* `POST /api/v1/securities/{id}/ingest`: Triggers on-demand data fetch from underlying data providers.

### Financial Analysis & Valuation
* `GET /api/v1/securities/{id}/statements`: Returns historical annual and quarterly normalized statements with line items and `data_quality_status` tags.
* `GET /api/v1/securities/{id}/metrics`: Returns computed fundamental metrics (ROIC, FCF, Margins, Debt ratios).
* `POST /api/v1/valuation/dcf`: Computes deterministic DCF intrinsic value based on provided growth and discount assumptions.
* `POST /api/v1/valuation/scenarios`: Accepts Bear, Base, and Bull scenario inputs and returns expected terminal price, dividends, and overall Expected Return (IRR %).

---

## 4. Database Entities & Schema Overview

Full SQL DDL is documented in [`docs/database.md`](file:///Users/vigneshr/Utilities/Analysis_Tool/docs/database.md). Key entities include:

* **`users`**: `id`, `email`, `password_hash`, `created_at`.
* **`exchanges`**: `id` (`NASDAQ`, `NYSE`, `TSX`, `TSXV`), `name`, `country`, `currency`.
* **`securities`**: `id` (`AAPL:NASDAQ`, `SHOP:TSX`), `ticker`, `exchange_id`, `name`, `cik`, `figi`, `currency`, `is_active`.
* **`raw_payloads`**: `id`, `security_id`, `provider_id`, `endpoint_url`, `http_status`, `payload_hash`, `raw_payload` (JSONB), `fetched_at`.
* **`financial_statements`**: `id`, `security_id`, `raw_payload_id`, `provider_id`, `quality_status`, `statement_type`, `period_type`, `fiscal_year`, `fiscal_period`, `period_end_date`, `filing_date`, `currency`.
* **`financial_facts`**: `id`, `statement_id`, `concept_key`, `raw_tag_name`, `amount`, `quality_status`, `unit`.
* **`market_prices`**: `security_id`, `price_date`, `open_price`, `high_price`, `low_price`, `close_price`, `adjusted_close`, `volume`, `provider_id`, `raw_payload_id`.
* **`valuation_models`**: `id`, `user_id`, `security_id`, `model_name`, `as_of_date`, `notes`.
* **`valuation_scenarios`**: `id`, `model_id`, `scenario_type` (`BEAR`, `BASE`, `BULL`), `probability_weight`, `revenue_cagr_5yr`, `revenue_cagr_10yr`, `target_operating_margin`, `terminal_exit_multiple`, `discount_rate`, `calculated_intrinsic_value`, `calculated_expected_return_irr`.

---

## 5. Data Ingestion & Data Provenance Flow

```
User Input (AAPL:NASDAQ) 
       │
       ▼
Check Security Master ──[Missing]──► Fetch Company Identity (OpenFIGI / SEC CIK)
       │
       ▼
Check Cache Freshness ──[Stale/Missing]──► Route to Provider Interface
                                                  │
                      ┌───────────────────────────┴───────────────────────────┐
                      ▼                                                       ▼
            SECProvider (US)                                        CanadianProvider (CA)
       (data.sec.gov XBRL Facts)                                 (Yahoo Finance / BoC Valet)
                      │                                                       │
                      └───────────────────────────┬───────────────────────────┘
                                                  │
                                                  ▼
                                      Save Raw Response Payload
                                   (raw_payloads with SHA-256 hash)
                                                  │
                                                  ▼
                                     Run Statement Normalizer
                                (Extract facts & assign quality)
                                                  │
                                                  ▼
                                    Persist Financial Statements
                                 (financial_statements & facts)
```

---

## 6. Financial Calculations Engine

All formulas are strictly deterministic Python functions:

### Fundamental Metrics
1. **Revenue CAGR ($N$ years)**:
   $$ \text{Revenue CAGR} = \left( \frac{\text{Revenue}_T}{\text{Revenue}_{T-N}} \right)^{\frac{1}{N}} - 1 $$
2. **Gross Margin**: $\text{Gross Profit} / \text{Total Revenue}$
3. **Operating Margin**: $\text{EBIT} / \text{Total Revenue}$
4. **Net Margin**: $\text{Net Income} / \text{Total Revenue}$
5. **Free Cash Flow (FCF)**:
   $$ \text{FCF} = \text{Operating Cash Flow} - \text{Capital Expenditures} $$
6. **FCF Margin**: $\text{FCF} / \text{Total Revenue}$
7. **Return on Invested Capital (ROIC)**:
   $$ \text{ROIC} = \frac{\text{EBIT} \times (1 - \text{Effective Tax Rate})}{\text{Total Debt} + \text{Total Equity} - \text{Cash \& Equivalents}} $$
8. **Return on Equity (ROE)** (Applied to non-financial operating companies):
   $$ \text{ROE} = \frac{\text{Net Income}}{\text{Total Stockholders' Equity}} $$
9. **Net Debt**: $\text{Total Debt} - \text{Cash \& Cash Equivalents}$
10. **Share Dilution / Buyback Rate**: Annual percentage change in diluted shares outstanding over 3 and 5 years.

### Valuation Ratios & DCF
* **P/E Ratio**: $\text{Current Price} / \text{EPS (TTM)}$
* **EV / EBITDA**: $(\text{Market Cap} + \text{Net Debt}) / \text{EBITDA}$
* **Price / FCF**: $\text{Market Cap} / \text{FCF (TTM)}$
* **FCF Yield**: $\text{FCF per Share} / \text{Current Stock Price}$
* **DCF Intrinsic Value**: Standard 10-year discounted cash flow model using FCF, projected growth rates, and terminal multiple.
* **Reverse DCF**: Numerical solver (Newton-Raphson method) computing the implied 10-year FCF CAGR needed to justify current entry price.

### Sector Inappropriate Metrics Handling
For financial institutions (banks, insurance companies) or REITs, traditional FCF or EV/EBITDA metrics are not applicable. The engine checks sector metadata and flags FCF as `NOT_APPLICABLE` for financial sector entities.

---

## 7. Expected Long-Term Return (IRR) Calculation

Expected Return is the central output of the application.

### Calculation Steps
1. **Terminal Equity Value Projection (Year $N$)**:
   $$ \text{Future Revenue}_N = \text{Revenue}_0 \times (1 + g_1)^5 \times (1 + g_2)^{N-5} $$
   $$ \text{Future FCF}_N = \text{Future Revenue}_N \times \text{Target FCF Margin} $$
   $$ \text{Future Market Cap}_N = \text{Future FCF}_N \times \text{Terminal Exit Multiple} $$
   $$ \text{Future Share Price}_N = \frac{\text{Future Market Cap}_N}{\text{Projected Shares Outstanding}_N} $$
2. **Cumulative Dividends**: Sum of projected dividend payments per share over holding period.
3. **Annualized Internal Rate of Return (IRR)**:
   Solve for $\text{IRR}$ in:
   $$ P_0 = \sum_{t=1}^{N} \frac{D_t}{(1 + \text{IRR})^t} + \frac{\text{Future Share Price}_N}{(1 + \text{IRR})^N} $$
4. **Probability-Weighted Expected Return**:
   $$ \text{Expected IRR} = (w_{\text{bear}} \times \text{IRR}_{\text{bear}}) + (w_{\text{base}} \times \text{IRR}_{\text{base}}) + (w_{\text{bull}} \times \text{IRR}_{\text{bull}}) $$
5. **Margin of Safety**:
   $$ \text{Margin of Safety} = \frac{\text{Base Case Intrinsic Value} - P_0}{\text{Base Case Intrinsic Value}} $$

---

## 8. Error Handling Specification

* **Provider Network Failure**: If an external provider API returns a 5xx error or times out, the backend retries twice with exponential backoff (1s, 2s). If it fails, backend loads the latest cached payload from `raw_payloads` and flags data as `STALE`.
* **Rate Limit Exceeded (HTTP 429)**: Backoff immediately and queue request.
* **Invalid Ticker / Exchange**: Return HTTP 404 with message `Security {ticker}:{exchange} not found`.
* **Incomplete Financial Data**: If source payload is missing critical statements, do not throw an unhandled exception. Flag metric quality as `MISSING` and display alert in UI.

---

## 9. Data-Quality & Confidence Handling

Every metric displayed in the UI carries an explicit visual indicator matching its `data_quality_status`:

| Quality Status | UI Badge Color | Description |
| :--- | :--- | :--- |
| **`VERIFIED`** | Green | Extracted directly from official SEC EDGAR XBRL filings. |
| **`PROVIDER_REPORTED`** | Blue | Extracted from third-party provider payload (Yahoo / Finnhub). |
| **`DERIVED`** | Teal | Calculated deterministically by backend engine from reported facts. |
| **`ESTIMATED`** | Purple | User-defined scenario projection input. |
| **`STALE`** | Yellow | Statement payload is > 120 days old. Refresh recommended. |
| **`MISSING`** | Red / Gray | Insufficient data available. Calculation omitted. |

### Strict FCF Safeguard
If source data lacks Operating Cash Flow or CapEx, FCF displays:
`FCF unavailable — insufficient source data.`
The backend will never guess or fabricate missing cash flow figures.

---

## 10. Authentication & Security

* **Target Users**: 2 pre-seeded users (me and my wife).
* **Session Storage**: HTTP-only, Secure, SameSite=Lax JWT cookie containing user ID and expiration timestamp (7-day validity).
* **Password Storage**: Hashed with bcrypt (cost factor 12).
* **Route Protection**: FastAPI dependency `get_current_user` enforces valid JWT session on all `/api/v1/*` routes except `/api/v1/auth/login`.

---

## 11. Deployment Specification

* **Target Platform**: Oracle Cloud Always Free VM (or portable to any $0 Docker host).
* **Container Orchestration**: `docker-compose.yml` deploying:
  1. `web`: Next.js frontend (Node.js runtime).
  2. `api`: FastAPI backend (Python 3.11 runtime).
  3. `db`: PostgreSQL 16 database.
* **Environment Files**: `.env` file for secrets (`SECRET_KEY`, `POSTGRES_PASSWORD`, `DATABASE_URL`).
* **Volume Mapping**: Mount persistent block storage to `./postgres_data` and `./backups`.

---

## 12. Automated Testing Requirements

* **Unit Tests (FastAPI / pytest)**:
  * SEC XBRL parser test with sample 10-K JSON payload.
  * Statement normalizer unit tests.
  * DCF calculation engine accuracy test.
  * Reverse DCF solver test.
  * Expected Return (IRR) calculation test.
* **Point-in-Time Database Tests**:
  * Verify `filing_date <= as_of_date` query filter strictly excludes future filings.
* **Integration Tests**:
  * Test security search and resolution endpoints (`AAPL:NASDAQ` and `SHOP:TSX`).
  * Test scenario update endpoint `POST /api/v1/valuation/scenarios`.
