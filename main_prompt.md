# Comprehensive Product Requirements and Project Specification

## Project Overview
This workspace is dedicated to building a personal, remote-deployed financial analysis and valuation web application for long-term investing in US and Canadian equities.

## Core Architecture Principles
* **$0/month Target**: The system must run entirely on free-tier services or open-source infrastructure without recurring infrastructure costs.
* **Remote Cloud Deployment**: The application must be deployed in the cloud and accessible securely over the web, not limited to local execution.
* **Two Initial Users**: Designed primarily for personal use by me and my wife, with secure authentication and multi-user data isolation.
* **US + Canadian Equities Coverage**: Support for equities listed on major US exchanges (NYSE, NASDAQ) and Canadian exchanges (TSX, TSXV).
* **Long-Term Investing Focus**: Built specifically for fundamental analysis, valuation, expected return calculations, and long-term portfolio tracking — NOT day trading or technical swing trading.
* **Ticker + Exchange Primary Input**: User interface and backend lookup must accept security identification as `Ticker:Exchange` (e.g., `AAPL:NASDAQ`, `SHOP:TSX`).
* **Fundamental Analysis & Valuation Priority**: Core value proposition centers around automated retrieval of financial statements, calculation of key financial metrics, valuation modeling, and expected long-term return projections.
* **Deterministic Financial Calculations**: All financial math, accounting metrics, and valuation models must be strictly deterministic algorithms. LLMs must NOT be used as a source of truth for financial calculations.
* **Data Provenance & Point-in-Time Correctness**: Every metric and data point must record its raw source, timestamp, filing date, and revision history to guarantee auditability and point-in-time backtesting capabilities.
* **Modular Monolith Architecture**: Prefer a single, cleanly structured modular monolithic backend and modern frontend over complex microservices, Kubernetes clusters, or distributed event streaming.
* **Incremental Construction**: Build systems step-by-step through well-defined phases. Do not attempt full system construction in a single phase.

## System Deliverables & Documentation Structure
* `main_prompt.md`: Authoritative product specification and high-level requirements.
* `docs/architecture.md`: Overall system architecture, components, data flows, deployment layout, and technical stack decisions.
* `docs/data-sources.md`: Inventory of external financial/market data APIs, coverage, rate limits, caching policies, licensing, and fallbacks.
* `docs/investment-model.md`: Valuation philosophy, financial metrics, discount rates, scenario modeling (Bear/Base/Bull), expected return formulas, and point-in-time backtesting design.
* `docs/database.md`: Relational domain model, entity-relationship diagrams, raw data lake/store, schema definitions, data provenance tracking, and temporal data patterns.
* `docs/decisions/`: Architectural Decision Records (ADRs) detailing choices, trade-offs, and rationale.

## Project Execution Phases
* **Phase 0 — Architecture / Discovery**: Comprehensive research of free APIs, data limits, hosting, database options, authentication, AI options, and system design specifications.
* **Phase 1 — Core Foundation & Ingestion Engine**: Authentication, database migrations, raw data ingestion for US & CA equities, normalization, and fundamental data storage.
* **Phase 2 — Valuation Engine & Investment Analytics**: Deterministic financial metric calculation, expected return model, Bear/Base/Bull scenarios, and UI dashboard.
* **Phase 3 — AI Synthesis & Portfolio Tracking**: Optional LLM-assisted document/filing summary, portfolio tracking, and backtesting prototype.
