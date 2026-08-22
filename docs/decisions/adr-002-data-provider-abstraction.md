# ADR-002: Data Provider Abstraction Layer Design

* **Status**: Proposed
* **Date**: 2026-08-22
* **Deciders**: Technical Architect & User

---

## Context and Problem Statement

Financial data sources vary widely in coverage, reliability, terms of service, and stability.
For example, US regulatory data (SEC EDGAR) is structured XBRL accessible via a free government REST API, whereas Canadian regulatory filings (SEDAR+) lack a public REST API. Third-party providers like Yahoo Finance have fragile endpoints and uncertain long-term legal licensing terms for automated scraping.

If the application directly couples its valuation engine and database models to third-party API payload structures, swapping or removing a broken provider (e.g. Yahoo Finance) would require rewriting the entire core application.

---

## Decision Drivers

* **Provider Isolation**: Analysis and valuation code must never depend directly on third-party API schemas.
* **Hot-Swappable Data Providers**: The system must allow adding, removing, or replacing data sources without modifying fundamental calculations or financial models.
* **Data Provenance & Quality Tagging**: Every statement line item must record which provider supplied it and its data quality confidence (`VERIFIED`, `PROVIDER_REPORTED`, `DERIVED`, `MISSING`).

---

## Considered Options

1. **Option A: Direct Provider Integration in Service Handlers**
   * *Description*: API handlers directly call `yfinance` or SEC EDGAR endpoints and parse raw JSON in place.
   * *Pros*: Faster to prototype initially.
   * *Cons*: Highly fragile. Any breaking schema change or rate-limit ban forces code changes across the core engine.

2. **Option B: Abstract Provider Interface Layer (`FinancialDataProvider`, `MarketDataProvider`)**
   * *Description*: Define abstract base classes that enforce standardized output contracts. Concrete implementations (`SECProvider`, `CanadianProvider`, `FinnhubMarketProvider`) implement data fetching and map raw JSON to standardized domain entities.
   * *Pros*: 100% decoupling. Analysis engine consumes normalized entities. Yahoo Finance can be replaced seamlessly.
   * *Cons*: Requires initial interface boilerplate.

---

## Decision Outcome

**Recommended Choice: Option B (Abstract Provider Interface Layer)**.

### Concrete Implementation Interfaces
* `CompanyIdentityProvider`: Resolves `Ticker:Exchange` inputs to standardized CIK/FIGI identifiers and base currency.
* `FinancialDataProvider`: Interface with methods `get_financial_statements(security_id)` returning normalized facts tagged with `data_quality_status`.
* `MarketDataProvider`: Interface with methods `get_historical_prices(security_id)` and `get_realtime_quote(security_id)`.
