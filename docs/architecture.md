# System Architecture & Technical Specification

This document details the high-level architecture, component design, deployment topology, hosting comparison, database management, disaster recovery, and provider abstraction layer for the investment analysis web application.

---

## 1. Core Architecture Principles

* **$0/Month Infrastructure Target**: Operates strictly within free-tier cloud resources or self-hosted container infrastructure on a free cloud VM.
* **Modular Monolith**: Single repository containing a Next.js frontend, FastAPI backend, and PostgreSQL database. No microservices or event buses.
* **Provider Abstraction**: Data ingestion is decoupled from analysis logic via abstract interfaces (`FinancialDataProvider`, `MarketDataProvider`, `CompanyIdentityProvider`).
* **Zero Mandatory AI Dependency in Phase 1**: Core financial analysis, data normalization, valuation, and expected return calculations run in 100% deterministic code without LLM API calls.
* **Two-User Isolation**: Built for private use by two users (me and my wife) with secure session authentication.
* **Portability and Disaster Recovery**: The system is designed to be easily rebuildable and portable across cloud providers using Docker Compose, automated database backups, and git version control.

---

## 2. High-Level Architecture Diagram

```mermaid
graph TD
    Client["Web Browser Client (Next.js + TypeScript UI)"]
    Auth["FastAPI Auth Middleware (JWT / Cookie)"]
    API["FastAPI App Controller"]
    
    subgraph "Modular Monolith Backend (FastAPI)"
        AnalysisEngine["Analysis & Valuation Engine"]
        DataQualityEngine["Data Quality & Provenance Engine"]
        ProviderInterface["Provider Abstraction Layer"]
    end
    
    subgraph "Data Providers (Decoupled)"
        SECProv["SECProvider (US SEC EDGAR)"]
        CAProv["CanadianProvider (Yahoo / BoC)"]
        FinnhubProv["FinnhubMarketProvider"]
    end

    subgraph "Docker Storage on Free VM"
        DB[(PostgreSQL Database)]
        RawLake[(Raw Payload Store)]
    end
    
    Client -->|HTTPS / REST| Auth
    Auth --> API
    API --> AnalysisEngine
    API --> DataQualityEngine
    DataQualityEngine --> ProviderInterface
    
    ProviderInterface --> SECProv
    ProviderInterface --> CAProv
    ProviderInterface --> FinnhubProv
    
    DataQualityEngine -->|Raw Payloads| RawLake
    DataQualityEngine -->|Normalized Facts| DB
    AnalysisEngine -->|Read Facts| DB
```

---

## 3. Provider Abstraction Architecture

The backend isolates external data providers behind abstract base classes:

```
                      +-----------------------------+
                      |    FinancialDataProvider    | (Abstract Base Class)
                      +-----------------------------+
                                     |
           +-------------------------+-------------------------+
           |                                                   |
+---------------------+                             +---------------------+
|     SECProvider     |                             |  CanadianProvider   |
|  (US EDGAR XBRL)    |                             | (Yahoo/BoC/FMP)     |
+---------------------+                             +---------------------+
```

### Provider Interfaces
1. **`CompanyIdentityProvider`**: Maps `Ticker:Exchange` inputs (e.g., `AAPL:NASDAQ`, `SHOP:TSX`) to standard identifiers (CIK, FIGI, currency).
2. **`FinancialDataProvider`**: Returns standardized financial statements and line items tagged with `data_quality_status`.
3. **`MarketDataProvider`**: Retrieves historical EOD prices and near-real-time stock quotes.

---

## 4. Comprehensive Free Hosting Comparison

| Hosting Option | Compute Limits | Memory | Storage | Network Egress | Uptime / Sleep Policy | Reclamation Policy | Account Requirement | Overall Suitability |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Oracle Cloud Always Free VM** | 4 Ampere ARM oCPUs | 24 GB RAM | 200 GB Block Volume | 10 TB / month | Continuous 24/7 (No sleep) | Reclaims if idle (<20% CPU/RAM/Net for 7 days) | Credit card required ($1 temporary hold) | **Recommended ($0 VM)** |
| **Vercel Free Tier** | Serverless functions (10s limit) | 1 GB shared | Ephemeral | 100 GB / month | Instant edge execution | No reclamation | Email / Github | Excellent for Next.js UI |
| **Supabase Free Tier** | Shared DB | 500 MB DB | 500 MB DB | 5 GB / month | Auto-pauses after 7 days inactivity | Paused DB state | Credit card optional | Good DB, but auto-pauses |
| **Cloudflare Pages / Workers** | 100k requests / day | 128 MB | 1 GB D1 DB | Unlimited | Continuous edge | No reclamation | Email | Excellent for static UI |
| **Render Free Tier** | 0.1 CPU | 512 MB | Ephemeral | 100 GB / month | Web service sleeps after 15m idle | DB expires after 90 days | Credit card optional | Unsuitable (DB expires) |
| **Railway Free Tier** | Limited trial | 512 MB | Shared | Limited | Trial credit limits | Stops when trial ends | Credit card required | Unsuitable for long-term |

---

## 5. PostgreSQL Database Architecture & Security

PostgreSQL is deployed in a dedicated Docker container on the VM's persistent block storage volume.

### Operational Safeguards
* **Persistent Storage**: Database data directory mounted to host VM persistent block volume (`/var/lib/postgresql/data`).
* **Automated Daily Backups**: Local `pg_dump` cron job generates compressed daily database snapshots stored in encrypted volume backups.
* **Recovery Strategy**: Automated recovery script restores the latest database snapshot upon container restart.
* **Database Security**: PostgreSQL port `5432` is bound strictly to `127.0.0.1` (localhost / Docker internal bridge). No direct public network exposure. Authentication uses strong password credentials and internal SSL connections.

---

## 6. Portability and Disaster Recovery Procedure

The application does NOT attempt to circumvent host reclamation policies with artificial workloads. If a cloud instance is stopped or reclaimed, the entire system can be re-provisioned on any alternative host (e.g. AWS Lightsail, DigitalOcean, Hetzner, or local server) within minutes.

### Disaster Recovery Steps
1. **Clone Repository**: Fetch source code from git repository onto the target VM.
2. **Environment Configuration**: Copy `.env.example` to `.env` and set secrets (JWT secret, DB password, API keys).
3. **Database Restore**: Copy latest `pg_dump` backup file to `./backups/db_latest.sql.gz`.
4. **Launch Application Stack**:
   ```bash
   docker-compose up -d --build
   ```
5. **Execute Restore Script**:
   ```bash
   docker-compose exec -T db gunzip -c /backups/db_latest.sql.gz | psql -U app_user -d analysis_db
   ```
6. **Verification**: Run `curl http://localhost:8000/api/health` to confirm backend and database readiness.
