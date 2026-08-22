# Database Architecture & Domain Model Specification

This document details the relational domain model, schema design, data provenance pattern, provider tracking, and data quality classification for PostgreSQL.

---

## 1. Domain Model Architecture

The data layer is structured into three clean layers:
1. **System & Security Layer**: Ticker normalization, exchange registry, company profiles, user accounts, and authentication.
2. **Raw Data Lake Layer**: Immutable storage of raw API JSON responses from external data sources (SEC EDGAR, Yahoo Finance, Bank of Canada).
3. **Normalized Financial & Valuation Layer**: Deterministically extracted financial metrics, statements, historical market prices, valuation scenario inputs, and user investment model outputs.

---

## 2. Entity-Relationship Overview

```
 [Exchange] 1 --- * [Security] 1 --- * [CompanyProfile]
                          |
                          + --- * [RawPayload] (Data Provenance)
                          |
                          + --- * [FinancialStatement] 1 --- * [FinancialFact]
                          |
                          + --- * [MarketPrice]
                          |
                          + --- * [ValuationModel] 1 --- * [ValuationScenario]
```

---

## 3. Database Schema Proposal (PostgreSQL DDL)

```sql
-- Custom Data Quality ENUM
CREATE TYPE data_quality_status AS ENUM (
    'VERIFIED',          -- SEC EDGAR official XBRL filing
    'PROVIDER_REPORTED', -- Third-party API reported fact
    'DERIVED',           -- Deterministically calculated metric (e.g. FCF)
    'ESTIMATED',         -- User-defined or scenario forecast
    'STALE',             -- Statement > 120 days old without refresh
    'MISSING'            -- Incomplete source data
);

-- 1. Exchanges Registry
CREATE TABLE exchanges (
    id VARCHAR(10) PRIMARY KEY, -- e.g., 'NASDAQ', 'NYSE', 'TSX', 'TSXV'
    name VARCHAR(100) NOT NULL,
    country VARCHAR(2) NOT NULL, -- 'US', 'CA'
    currency VARCHAR(3) NOT NULL -- 'USD', 'CAD'
);

-- 2. Securities Master Table
CREATE TABLE securities (
    id TEXT PRIMARY KEY, -- Standardized ID e.g., 'AAPL:NASDAQ', 'SHOP:TSX'
    ticker VARCHAR(20) NOT NULL,
    exchange_id VARCHAR(10) NOT NULL REFERENCES exchanges(id),
    name VARCHAR(255) NOT NULL,
    cik VARCHAR(10), -- 10-digit SEC CIK for US stocks
    figi VARCHAR(12), -- Financial Instrument Global Identifier
    currency VARCHAR(3) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_ticker_exchange UNIQUE (ticker, exchange_id)
);

-- 3. Raw Data Lake (Data Provenance & Audit Log)
CREATE TABLE raw_payloads (
    id TEXT PRIMARY KEY, -- UUID
    security_id TEXT REFERENCES securities(id),
    provider_id VARCHAR(50) NOT NULL, -- 'SEC_PROVIDER', 'CANADIAN_PROVIDER', 'FINNHUB_PROVIDER'
    endpoint_url TEXT NOT NULL,
    http_status INT NOT NULL,
    payload_hash VARCHAR(64) NOT NULL, -- SHA-256 hash of payload
    raw_payload JSONB NOT NULL, -- Raw JSON response
    fetched_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 4. Financial Statements Master (Point-in-Time Enabled)
CREATE TABLE financial_statements (
    id TEXT PRIMARY KEY, -- UUID
    security_id TEXT NOT NULL REFERENCES securities(id),
    raw_payload_id TEXT REFERENCES raw_payloads(id),
    provider_id VARCHAR(50) NOT NULL,
    quality_status data_quality_status NOT NULL DEFAULT 'PROVIDER_REPORTED',
    statement_type VARCHAR(20) NOT NULL, -- 'INCOME_STATEMENT', 'BALANCE_SHEET', 'CASH_FLOW'
    period_type VARCHAR(10) NOT NULL, -- 'ANNUAL', 'QUARTERLY', 'TTM'
    fiscal_year INT NOT NULL,
    fiscal_period VARCHAR(5) NOT NULL, -- 'FY', 'Q1', 'Q2', 'Q3', 'Q4'
    period_end_date DATE NOT NULL,
    filing_date DATE NOT NULL, -- Date document was officially filed
    currency VARCHAR(3) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_statement UNIQUE (security_id, statement_type, period_type, fiscal_year, fiscal_period)
);

-- 5. Financial Facts / Line Items (Normalized Accounting Metrics)
CREATE TABLE financial_facts (
    id TEXT PRIMARY KEY,
    statement_id TEXT NOT NULL REFERENCES financial_statements(id) ON DELETE CASCADE,
    concept_key VARCHAR(100) NOT NULL, -- e.g., 'Revenues', 'NetIncomeLoss', 'FreeCashFlow'
    raw_tag_name VARCHAR(150),
    amount NUMERIC(20, 4),
    quality_status data_quality_status NOT NULL DEFAULT 'PROVIDER_REPORTED',
    unit VARCHAR(15) DEFAULT 'USD'
);

-- 6. Historical Market Prices
CREATE TABLE market_prices (
    security_id TEXT NOT NULL REFERENCES securities(id),
    price_date DATE NOT NULL,
    open_price NUMERIC(12, 4),
    high_price NUMERIC(12, 4),
    low_price NUMERIC(12, 4),
    close_price NUMERIC(12, 4) NOT NULL,
    adjusted_close NUMERIC(12, 4) NOT NULL,
    volume BIGINT,
    provider_id VARCHAR(50) NOT NULL,
    raw_payload_id TEXT REFERENCES raw_payloads(id),
    PRIMARY KEY (security_id, price_date)
);

-- 7. Valuation Models & Scenarios (User Investment Assumptions)
CREATE TABLE valuation_models (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    security_id TEXT NOT NULL REFERENCES securities(id),
    model_name VARCHAR(100) NOT NULL DEFAULT 'Base Valuation',
    as_of_date DATE NOT NULL DEFAULT CURRENT_DATE,
    notes TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE valuation_scenarios (
    id TEXT PRIMARY KEY,
    model_id TEXT NOT NULL REFERENCES valuation_models(id) ON DELETE CASCADE,
    scenario_type VARCHAR(10) NOT NULL, -- 'BEAR', 'BASE', 'BULL'
    probability_weight NUMERIC(5,4) NOT NULL DEFAULT 0.3333,
    revenue_cagr_5yr NUMERIC(6,4) NOT NULL,
    revenue_cagr_10yr NUMERIC(6,4) NOT NULL,
    target_operating_margin NUMERIC(6,4) NOT NULL,
    terminal_exit_multiple NUMERIC(6,2) NOT NULL,
    discount_rate NUMERIC(6,4) NOT NULL DEFAULT 0.1000,
    calculated_intrinsic_value NUMERIC(12,4),
    calculated_expected_return_irr NUMERIC(6,4)
);
```

---

## 4. Data Quality & Point-in-Time Integrity

### Point-in-Time Query Constraint
```sql
SELECT f.concept_key, f.amount, f.quality_status, s.period_end_date, s.filing_date
FROM financial_statements s
JOIN financial_facts f ON f.statement_id = s.id
WHERE s.security_id = 'AAPL:NASDAQ'
  AND s.filing_date <= '2023-06-01'
ORDER BY s.period_end_date DESC;
```
