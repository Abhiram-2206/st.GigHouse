# MVP Scope & Prioritization (MoSCoW) — st.GigHouse

**Document Phase:** SDLC Phase 1 — Requirements Engineering (Updated Stack & Rename)  
**Status:** Updated Draft for Phase-Gate Review  
**Constraint Context:** 1 solo developer, 6–8 hours total on Windows 11.

---

## 1. Prioritization Strategy

Every feature is classified using **MoSCoW** and mapped to **P0 / P1 / P2** tiers so the end-to-end **first-₹500 student-to-employer journey** is guaranteed before investing time in differentiators.

| Tier | MoSCoW | Rule |
| --- | --- | --- |
| **P0** | **Must Have** | Essential for the working end-to-end demo. Must be implemented, integrated, and tested. |
| **P1** | **Should Have** | High-value differentiators built **after** P0 E2E passes. Scope-cuttable only if schedule slips. |
| **P2** | **Could / Won't Have (Now)** | Explicitly excluded from hackathon prototype; documented in future roadmap. |

---

## 2. Feature Classification Matrix

### Must Have (P0 — Core MVP)
- Demo role switcher (Student / Employer / Admin) + create student profile (`FR-001`, `FR-002`)
- **AI Skill Passport**: skills with `self_reported` vs. `assessed` flag, proficiency, availability, academic projects (`FR-003`, `FR-004`)
- First-₹500 readiness & milestone widget (`FR-005`)
- Gig marketplace listing, search/filtering, and gig detail view (`FR-006`, `FR-007`, `FR-008`)
- **Explainable Hybrid AI Matching** (`0.40 × Skill Coverage + 0.30 × Semantic Relevance + 0.15 × Availability Compatibility + 0.15 × Experience Compatibility`, normalized `0–100`) using **Sentence Transformers (`sentence-transformers/all-MiniLM-L6-v2`) + cosine similarity**, synonyms, missing/insufficient skills, and cold-start handling (`FR-009`–`FR-012`)
- Guided application form + duplicate-application prevention (`FR-013`, `FR-014`)
- Student Application Tracker (`FR-015`)
- Employer Dashboard: create/manage/close gigs (`FR-017`)
- Employer Applicant Management ranked by match score + Skill Passport view (`FR-018`)
- Strict application lifecycle transitions: `applied → shortlisted/rejected → assigned → completed` (`FR-019`)
- Work assignment & completion confirmation (`FR-020`)
- **Simulated Escrow Protection** (`held → released / refunded` simulation, backend-controlled; students cannot release funds) (`FR-030`)
- **Simulated Payment-Status Tracking** (`pending → processing → paid`, no real bank data) (`FR-021`)
- **Audit Logging** for critical escrow, payment, application, and moderation transitions (`FR-032`)
- Student Earnings Dashboard with ₹500 milestone progress & Recharts summary charts (`FR-022`)
- Honest *Simulated / Demo Data* labeling throughout UI and API (`NFR-007`)

### Should Have (P1 — Differentiators, Time-Boxed ~45–60 min)
- **Proof-of-Skill Microtasks**: 3 curated practical microtasks (Canva Basics, Excel Formulas, Python Fundamentals) with persisted submissions/results upgrading a skill to `assessed` (*Platform Demo Assessment*) (`FR-023`)
- **Simulated Employer Verification**: display demo verification states (`unverified`, `pending_review`, `demo_verified`) clearly badged as simulated (`FR-031`)
- **Gig Trust & Fraud-Risk Intelligence**: Rule-based risk indicator engine (upfront fees, unrealistic compensation, missing employer info, unsafe payment terms) with neutral explanations (`FR-024`)
- **Admin Listing Review & Student Report Flow**: lightweight report modal + Admin review queue with `active / under_review / flagged_hidden` status (`FR-025`)

### Could / Won't Have — Explicitly Excluded from Hackathon MVP (P2)
- Production authentication (JWT/OAuth2/email verification/password reset) — *replaced by seeded demo role switching*
- Application withdrawal (`FR-016`)
- Real-time chat / messaging (`FR-026`)
- File / resume PDF uploads (`FR-027`)
- Real payment processing, escrow, UPI/Stripe/Razorpay integration, KYC (`FR-028`)
- Email/SMS/push notifications (`FR-029`)
- Cloud deployment / Docker / Kubernetes / microservices / vector database / model fine-tuning
- External paid LLM APIs (e.g., OpenAI/Gemini API calls for runtime matching — violates local/no-paid-API preference)
- Real employer background checks or third-party identity verification

---

## 3. Approved Technology Stack (Single Source of Truth)

| Layer | Approved Technologies | Role & Operational Notes |
| --- | --- | --- |
| **Frontend** | React, TypeScript, Vite, Tailwind CSS, shadcn/ui, Lucide React, React Router, TanStack Query, React Hook Form, Zod, Recharts | Type-safe modern SaaS UI, accessible primitives, server-state caching, schema-validated forms, earnings charts. Use `npm.cmd` on Windows PowerShell due to `npm.ps1` policy. |
| **Backend** | Python, FastAPI, Pydantic, SQLModel / SQLAlchemy, Alembic, PyMySQL | REST API, strict schema validation, relational ORM, versioned schema migrations, pure-Python MySQL driver. |
| **Database** | **MySQL 8.x** (`InnoDB`, `utf8mb4`) | Relational storage with foreign keys, indexes, and ACID transactions for applications, escrow, payments, and audit logs. Credentials stored in `.env` only. |
| **AI / ML** | **Sentence Transformers** (`sentence-transformers/all-MiniLM-L6-v2`), Cosine Similarity, Scikit-learn, NumPy; structured & rule-based scoring | Primary semantic matching engine with configurable hybrid weights (`0.40/0.30/0.15/0.15`). TF-IDF allowed only as baseline/supplementary keyword matching, never primary semantic matching. No vector DB or fine-tuning. |
| **Testing** | Pytest, FastAPI `TestClient` (backend); Vitest, React Testing Library (frontend); Playwright (E2E) | Automated unit, integration, API, AI matching, UI component, and critical E2E journey tests. |
| **Code Quality** | Ruff (Python), ESLint + Prettier (TypeScript/React) | Linting and consistent formatting. |
| **Version Control** | Git, GitHub | Branching, change history, and submission repository. |

---

## 4. Proposed Time-Boxed Schedule (Total: ~7.5 hours / 450 minutes — Provisional)

| Phase | Activity | Est. Min | Dependencies | Key Output | Cut Strategy if Behind |
| --- | --- | ---: | --- | --- | --- |
| 1 | Requirements, Rename & Stack Update | 25 | Workspace inspection | `docs/01-requirements/*` | Complete (pending gate) |
| 2 | Design & UX + Data Model / API Spec | 25 | Phase 1 approval | `docs/02-design/*` | Keep wireframes concise |
| 3 | Architecture & ADRs | 15 | Phase 2 | `docs/03-architecture/*` | Focus on core diagrams |
| 4a | Backend + MySQL 8.x + Alembic + Seed | 80 | Phase 3 approval | FastAPI app + migrations + seed | Skip optional edit endpoints |
| 4b | AI Matching (`all-MiniLM-L6-v2`) + Trust Rules | 50 | DB schemas | Deterministic hybrid matcher | Defer extra trust rules |
| 4c | Frontend (React + TS + shadcn/ui + RHF/Zod) | 105 | API contracts | Core pages + Recharts | Trim secondary charts |
| 4d | Integration, Escrow & Role Sync | 55 | 4a–4c | Full E2E connected app | Cut P1 Proof-of-Skill UI if late |
| 5 | Testing (Pytest, Vitest, Playwright) & Fixes | 60 | 4d | `docs/05-testing/*` + fixes | Prioritize P0, escrow & AI tests |
| 6–7 | Quality Checks (Ruff/ESLint) & Demo Prep | 35 | Phase 5 | `docs/06-quality/*` + 2-min script | Keep release checklist sharp |
| **Total** | | **450 min (~7.5 h)** | | | Never cut core ₹500 journey |

> **Schedule Note:** Adding MySQL 8.x + Alembic migrations, TypeScript/shadcn/ui/Zod, Sentence Transformers (`all-MiniLM-L6-v2`), and Playwright increases setup time compared with an earlier lightweight estimate; Phase 2 should confirm exact P1 scope cuts if runtime setup consumes extra time.
