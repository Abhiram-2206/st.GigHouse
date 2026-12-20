# Architecture Alternatives Comparison — st.GigHouse

**Document Phase:** SDLC Phase 3 — Software Architecture Engineering  
**Status:** Draft for Phase-Gate Review  
**Constraint Context:** 1 solo developer, 6–8 hours total, Windows 11, React + TypeScript + Vite frontend, FastAPI + SQLAlchemy 2.0 + Alembic + PyMySQL backend, MySQL 8.x (`InnoDB`, `utf8mb4`), Sentence Transformers (`all-MiniLM-L6-v2`).

---

## 1. Candidate Architecture Approaches

| Approach | Description |
| --- | --- |
| **A. Traditional Monolithic Architecture** | Single server-rendered web app (e.g., Jinja/FastAPI templates) combining UI rendering, business logic, AI matching, and database access inside one process/codebase. |
| **B. Layered / Modular Monolith (Backend-Centered)** | Single deployable backend organized into clean domain modules and strict layers (API/Routes → Services → Domain/AI Engine → Repositories/ORM → MySQL 8.x). |
| **C. Client-Server Architecture (Decoupled SPA + REST API)** | Separate React + TypeScript + Vite SPA communicating over JSON REST APIs with an independent FastAPI backend and independent MySQL 8.x database. |
| **D. Microservices Architecture** | Independently deployed services for Identity, Gigs, AI Matching, Applications, Escrow/Payments, and Audit Logs connected over HTTP/gRPC or a message broker. |

---

## 2. Comparative Evaluation Matrix

*Scores: `1` (Poor fit) to `5` (Best fit for st.GigHouse hackathon constraints).*

| Criterion | A. Classic Monolith | B. Modular Monolith | C. Client-Server (SPA + Modular API) | D. Microservices |
| --- | :---: | :---: | :---: | :---: |
| **Development Time (6–8 h)** | 4 | 5 | **5** | 1 |
| **Operational Complexity** | 5 | 5 | **4** | 1 |
| **Maintainability & Clarity** | 2 | 5 | **5** | 2 |
| **UI Richness (React/TS/shadcn/ui/Recharts)** | 1 | 3* | **5** | 5 |
| **Scalability Potential** | 2 | 4 | **4** | 5 |
| **Automated Testing (Pytest/Vitest/Playwright)** | 2 | 5 | **5** | 2 |
| **Local Windows Deployment** | 5 | 5 | **4** | 1 |
| **Solo-Developer Feasibility** | 4 | 5 | **5** | 1 |
| **ACID Transactions (Escrow/Payment/Audit)** | 5 | 5 | **5** | 1 |
| **Weighted Fit** | **30 / 45** | **42 / 45** | **42 / 45** | **19 / 45** |

*\*Note: Approach B by itself describes internal backend structure; combining **C (Client-Server)** for frontend/backend separation with **B (Layered Modular Monolith)** inside FastAPI delivers the strongest practical design.*

---

## 3. Why Other Options Were Rejected

- **Why NOT A (Traditional Server-Rendered Monolith):** Cannot leverage the approved rich interactive frontend stack (**React, TypeScript, shadcn/ui, TanStack Query, React Hook Form, Zod, Recharts**) cleanly, and tightly couples presentation markup with FastAPI routes.
- **Why NOT D (Microservices):** Massively overengineered for a single-developer 6–8 hour hackathon. Splitting Identity, Gigs, Matching, Escrow, Payments, and Audit Logs across separate processes breaks simple MySQL ACID transactions (`applications → work_assignments → escrow_records → payment_records → audit_logs`), demands distributed Saga/outbox patterns, adds inter-service auth/latency/CORS overhead, and wastes hours on orchestration instead of the core first-₹500 experience.

---

## 4. Recommended Decision

Adopt a **Client-Server Architecture** paired with a **Layered / Modular Monolith Backend**:
- **Client Tier:** React + TypeScript + Vite SPA (independently developed, built, and linted with ESLint/Prettier; tested with Vitest/RTL/Playwright).
- **API & Business Tier:** Single FastAPI service organized into crisp modular layers (Routes → Services → AI/Trust Engines → SQLAlchemy Repositories) running **Sentence Transformers (`all-MiniLM-L6-v2`)** in-process as a cached singleton (no extra ML microservice, no vector DB).
- **Data Tier:** Single MySQL 8.x (`InnoDB`, `utf8mb4`) relational database managed with Alembic migrations and PyMySQL, preserving ACID transactions across assignment, simulated escrow, simulated payment, earnings snapshots, and immutable audit logs.
