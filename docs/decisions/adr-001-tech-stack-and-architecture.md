# ADR-001: Technology Stack and System Architecture Selection

* **Status**: Proposed
* **Date**: 2026-08-22
* **Deciders**: Technical Architect & User

---

## Context and Problem Statement

We need to build a remote-deployed, personal web application for fundamental financial analysis, valuation, and expected long-term return calculation for US and Canadian equities.

The application must satisfy the following constraints:
1. Hard **$0/month target** for remote cloud hosting and data infrastructure.
2. Support for initial 2 users (me and my wife) with private multi-tenant isolation.
3. Coverage of US equities (NYSE, NASDAQ) and Canadian equities (TSX, TSXV).
4. Long-term fundamental analysis focus (NOT day trading).
5. Strict point-in-time correctness and data provenance auditability.
6. Financial calculations must be 100% deterministic code.
7. Modular monolith architecture to minimize operational complexity.

---

## Decision Drivers

* **Zero Recurring Cost**: Every selected tool, database, API, and cloud host must operate strictly within free tier limits or open-source infrastructure.
* **Low Maintenance Overhead**: Avoid microservices, Kubernetes clusters, or complex event-bus architectures.
* **Developer Velocity & Type Safety**: Unified language/stack across frontend and backend.
* **Data Provenance & Auditability**: Ability to store raw JSON payloads alongside normalized accounting figures.

---

## Considered Options

1. **Option A: Next.js (TypeScript) + Supabase PostgreSQL + Vercel / Cloudflare**
   * *Frontend & Backend*: Next.js App Router for unified UI and API endpoints.
   * *Database*: Supabase PostgreSQL free tier (500MB storage).
   * *Hosting*: Vercel Free Tier (Next.js serverless) or Cloudflare Pages.
   * *Pros*: Fast initial setup, single codebase, native TypeScript type safety, integrated authentication via Supabase.
   * *Cons*: Serverless database cold starts; Supabase free tier pauses project after 7 days of inactivity.

2. **Option B: FastAPI (Python) + Next.js (React) + SQLite / PostgreSQL on Oracle Cloud Free VM**
   * *Frontend*: Next.js static export / SSR client.
   * *Backend*: FastAPI modular monolith.
   * *Database*: Embedded SQLite or PostgreSQL on persistent VM volume.
   * *Hosting*: Oracle Cloud Always Free ARM Compute VM (4 vCPUs, 24GB RAM, 200GB disk).
   * *Pros*: 100% control, zero cloud pause issues, Python has world-class financial data processing libraries (`pandas`, `numpy`), 24GB RAM $0 VM provides unlimited headroom.
   * *Cons*: Slightly higher deployment setup compared to managed serverless platforms.

3. **Option C: Node.js / Express + PostgreSQL + Render Free Tier**
   * *Cons*: Render free web services sleep after 15 minutes of inactivity causing 50s cold starts; Render PostgreSQL free tier expires after 90 days.

---

## Decision Outcome

**Recommended Choice: Option B (FastAPI + Next.js on Oracle Cloud VM or Vercel + Supabase for quick start)**.

### Rationale
* Python FastAPI is ideal for complex financial calculations, XBRL parsing, and matrix scenario calculations.
* Oracle Cloud Always Free VM provides an incredible $0 infrastructure foundation (4 cores, 24GB RAM) with zero risk of database pauses or trial expirations.
* Next.js provides a modern, responsive, visually appealing dashboard UI.

---

## Consequences

* **Positive**:
  * $0/month cost guaranteed indefinitely.
  * Deterministic calculation logic cleanly isolated in backend services.
  * Immutable raw payload logging ensures full point-in-time auditability.
* **Negative**:
  * Must manage simple Docker container startup scripts for VM deployment (mitigated by Docker Compose).
