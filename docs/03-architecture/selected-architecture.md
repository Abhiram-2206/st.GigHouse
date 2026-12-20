# Selected Architecture — st.GigHouse

**Document Phase:** SDLC Phase 3 — Software Architecture Engineering  
**Status:** Draft for Phase-Gate Review  
**Selected Style:** **Client-Server Architecture** (React + TypeScript SPA ↔ FastAPI REST API) with a **Layered Modular Monolith** Backend and **MySQL 8.x (`InnoDB`, `utf8mb4`)**.

---

## 1. Architectural Overview

st.GigHouse runs as **three cohesive runtime boundaries** on Windows 11 during local development and demo:

1. **Frontend SPA (`frontend/`):** React, TypeScript, Vite, Tailwind CSS, `shadcn/ui`, Lucide React, React Router, TanStack Query, React Hook Form, Zod, Recharts. Communicates exclusively with FastAPI over `http://localhost:8000/api` using a typed native `fetch` wrapper.
2. **Backend Modular Monolith (`backend/`):** Python, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, PyMySQL. Encapsulates all business logic, FSM state machines, simulated escrow control, audit logging, rule-based Trust & Fraud-Risk Intelligence, and the in-process Sentence Transformers (`all-MiniLM-L6-v2`) matching engine.
3. **Relational Data Store (`MySQL 8.x`):** Single `InnoDB` database (`utf8mb4` / `utf8mb4_unicode_ci`) storing all 17 normalized tables with foreign keys, composite unique constraints, indexes, and ACID transactions. Credentials live solely in `.env`.

---

## 2. Backend Layering & Dependency Rule

Strict top-down dependency flow (inner layers never import FastAPI HTTP objects):

```text
API / Router Layer (app/api/routes/)
   ↓  validates via Pydantic v2 & enforces X-Demo-Role guards
Service / Business Layer (app/services/)
   ↓  orchestrates FSM rules, transactions, audit logging
Domain / Intelligence Modules (app/ai/, app/trust/)
   ↓  pure deterministic matching (all-MiniLM-L6-v2) & risk rules
Repository / Data Access Layer (app/repositories/)
   ↓  parameterized SQLAlchemy 2.0 queries
MySQL 8.x (InnoDB, utf8mb4) via PyMySQL + Alembic Migrations
```

### Core Backend Modules
| Module | Responsibility | Mapped RTM Module |
| --- | --- | --- |
| `demo` / `health` | Persona listing & MySQL connectivity check | — |
| `students` | Profiles, skills (`self_reported` vs `assessed`), projects, completeness | `MOD-STD` |
| `employers` | Employer details, simulated verification status | `MOD-EMP` |
| `gigs` | Gig CRUD, search/filter, visibility rules (`status`, `review_status`) | `MOD-GIG` |
| `matching` | Configurable hybrid `0–100` scoring, `all-MiniLM-L6-v2` embeddings, synonym normalization, explanations | `MOD-MAT` |
| `trust` | Rule-based fraud/risk indicator engine (neutral phrasing) | `MOD-TRF` |
| `skill_proofs` | Curated microtask delivery, server-side grading, skill upgrade | `MOD-PRF` |
| `applications` | Guided apply, duplicate prevention, FSM transitions, atomic assign | `MOD-APP` |
| `work_assignments` | Deliverable submission (`student`) & completion confirm (`employer`) | `MOD-WRK` |
| `escrow` | Backend-controlled simulated `held → released/refunded` (`student → 403`) | `MOD-ESC` |
| `payments` | Forward-only simulated `pending → processing → paid` + `earnings_history` | `MOD-PAY` |
| `audit` | Append-only mutation recording (no update/delete methods exposed) | `MOD-AUD` |
| `dashboards` | Student ₹500 milestone & Employer operational aggregations | `MOD-DSH` |
| `admin` | Reports, listing moderation, trust summary, audit viewer | `MOD-ADM` |

---

## 3. Selected Design Patterns (Only Where Useful)

| Pattern | Where Applied | Why It Simplifies This Project |
| --- | --- | --- |
| **Service Layer Pattern** | `app/services/*` | Keeps FastAPI route handlers thin (< 25 lines), centralizes FSM rules, role checks, and transaction boundaries. |
| **Repository Pattern (Lightweight)** | `app/repositories/*` | Isolates SQLAlchemy 2.0 queries so unit/integration tests and future schema tweaks stay localized; avoids sprawling SQL in services. |
| **Dependency Injection** | FastAPI `Depends()` | Cleanly injects DB session (`Session`), settings (`Settings`), demo actor context (`ActorContext`), and cached matcher singleton into routes/tests (trivial overrides in Pytest). |
| **Strategy Pattern** | `app/ai/matcher.py` (`SemanticScorer` protocol) | Separates primary `SentenceTransformerScorer` (`all-MiniLM-L6-v2`) from optional supplementary/diagnostic `TfidfKeywordScorer` so weights or baseline comparisons are clean without coupling route code. |
| **Finite State Machine (FSM) Map** | `applications`, `work_assignments`, `escrow`, `payments` | Explicit `ALLOWED_TRANSITIONS` dictionaries make invalid transitions (`rejected → completed`, `paid → pending`) impossible to miss and easy to unit-test. |

*Patterns intentionally avoided:* Event bus, CQRS, Abstract Factory hierarchies, Hexagonal multi-adapter boilerplate, distributed Sagas—unnecessary for a single-developer hackathon prototype.

---

## 4. Transactional Boundaries (MySQL 8.x `InnoDB`)

1. **Assign Candidate (`PATCH /api/applications/{id}/status` → `assigned`):**
   Single DB transaction:
   - Update `applications.status = 'assigned'`
   - Insert `work_assignments` (`status = 'in_progress'`)
   - Insert `escrow_records` (`status = 'held'`, `amount_inr = gig.budget_inr`, `is_simulated = 1`)
   - Insert `payment_records` (`status = 'pending'`, `amount_inr = gig.budget_inr`, `is_simulated = 1`)
   - Insert `audit_logs` (`action = 'application_assigned'`)
   - Rollback everything on any failure.
2. **Release Escrow (`PATCH /api/escrow/{id}` → `released`):**
   Verify actor role ∈ `{employer (owner), admin}` → update `escrow_records` + insert `audit_logs` atomically.
3. **Mark Payment Paid (`PATCH /api/payments/{id}` → `paid`):**
   Verify actor role ∈ `{employer (owner), admin}` & escrow is `released` → update `payment_records` + insert immutable `earnings_history` row + insert `audit_logs` atomically.

---

## 5. Companion Architecture Diagrams
- [system-context.mmd](./system-context.mmd)
- [container-diagram.mmd](./container-diagram.mmd)
- [component-diagram.mmd](./component-diagram.mmd)
- [deployment-diagram.mmd](./deployment-diagram.mmd)
- [data-flow-diagram.mmd](./data-flow-diagram.mmd)
- [sequence-diagrams.md](./sequence-diagrams.md)
