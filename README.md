# Personal Investment Analysis & Valuation Tool (US & Canadian Equities)

A personal, remote-deployed financial analysis and valuation web application built for long-term investing in US and Canadian equities.

## System Architecture

* **Architecture**: Modular Monolith.
* **Frontend**: Next.js 14 (TypeScript, React) with vanilla CSS styling.
* **Backend**: FastAPI (Python 3.11+) with SQLAlchemy 2.0.
* **Database**: PostgreSQL 16 running in Docker.
* **Provider Abstraction**: Data ingestion is decoupled behind abstract interfaces (`FinancialDataProvider`, `MarketDataProvider`, `CompanyIdentityProvider`).
* **Data Quality Framework**: Line items and metrics carry explicit status tags (`VERIFIED`, `PROVIDER_REPORTED`, `DERIVED`, `ESTIMATED`, `STALE`, `MISSING`).
* **Zero AI Dependency**: Core financial calculations, valuation models, and Expected Return (IRR) run in 100% deterministic code.

---

## Local Development Setup

### 1. Backend Setup
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
PYTHONPATH=. pytest tests
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```

The web application will be accessible at `http://localhost:3000`.

---

## Docker Deployment ($0 Target VM)

To deploy on Oracle Cloud Always Free VM or any server:

```bash
cp .env.example .env
docker-compose up -d --build
```

---

## Disaster Recovery & Host Migration

1. **Backup Database**:
   ```bash
   docker-compose exec -T db pg_dump -U app_user analysis_db | gzip > ./backups/db_backup_latest.sql.gz
   ```
2. **Restore Database**:
   ```bash
   docker-compose exec -T db gunzip -c /backups/db_backup_latest.sql.gz | psql -U app_user -d analysis_db
   ```
