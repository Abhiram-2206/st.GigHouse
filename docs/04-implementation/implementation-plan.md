# Implementation Plan — st.GigHouse

**Document Phase:** SDLC Phase 4 — Implementation Engineering  
**Status:** In Progress  
**Approved Architecture:** Client-Server SPA (`frontend/`) + FastAPI Modular Monolith (`backend/`) + MySQL 8.x (`InnoDB`, `utf8mb4`) + In-Process Sentence Transformers (`all-MiniLM-L6-v2`)

---

## 1. Incremental Build Sequence

| Milestone | Scope | Verification Gate | Est. Min |
| --- | --- | --- | ---: |
| **M1 — Environment & Docs** | Verify Python, MySQL 8.0 service, `.gitignore`, `.env.example`, and `docs/04-implementation/*` | Venv ready; MySQL connectivity verified (or flagged for user) | 15 |
| **M2 — Backend Foundation & DB** | FastAPI config, SQLAlchemy 2.0 models (17 tables), Alembic initial migration, `seed.py --reset` | Tables migrated cleanly in MySQL 8.x (`utf8mb4`); seed idempotent | 40 |
| **M3 — AI Matching & Trust Engine** | `app/ai/` (`all-MiniLM-L6-v2` + synonym-normalized skill coverage + availability/experience + SHA-256 embedding cache + optional TF-IDF diagnostic baseline) & `app/trust/` neutral risk rules | Unit checks confirm `[0, 100]` scores, determinism, cold-start, and risk triggers | 30 |
| **M4 — Backend Services & REST APIs** | All 42 endpoints across Demo, Students, Employers, Gigs, Matching, Proof-of-Skill, Applications (FSM + atomic assign/escrow/payment/audit), Work, Escrow (`student → 403`), Payments, Dashboards, Admin | OpenAPI `/docs` loads cleanly; Pytest API/FSM/security tests pass | 50 |
| **M5 — Frontend SPA** | React + TypeScript + Vite + Tailwind CSS + `shadcn/ui`-style accessible primitives + Lucide React + React Router + TanStack Query + React Hook Form + Zod + Recharts; typed native `fetch` client | TypeScript (`tsc`) & Vite production build succeed with 0 errors | 85 |
| **M6 — Integration & Verification** | Connect every Student, Employer, and Admin screen to live FastAPI; execute first-₹500 E2E journey & negative tests | Live cross-role state updates reflect across dashboards | 40 |

---

## 2. Priority Rules
1. **P0 first:** Guarantee the complete zero-experience student → Skill Passport → AI Match → Apply → Employer Shortlist/Assign (Escrow Held) → Work Completed → Escrow Released → Payment Paid (`₹500`) → Student Earnings Dashboard flow before polishing secondary tabs.
2. **P1 included cleanly:** Proof-of-Skill microtasks (3 curated quizzes), Simulated Employer Verification badges, Gig Trust & Fraud-Risk Indicators, Report Listing, and Admin Review / Audit Logs.
3. **Never skip validation:** Enforce Pydantic v2 (backend), Zod + RHF (frontend), MySQL foreign keys/unique constraints, and append-only audit logs.
4. **Honest labeling:** Every simulated employer, verification, assessment, escrow, and payment record carries an explicit demo badge/disclaimer.
