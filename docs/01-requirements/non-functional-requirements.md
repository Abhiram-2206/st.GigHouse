# Non-Functional Requirements — st.GigHouse

**Document Phase:** SDLC Phase 1 — Requirements Engineering (Updated Stack & Rename)  
**Status:** Updated Draft for Phase-Gate Review

---

## 1. Quality Attribute Specifications

| ID | Category | Requirement | Target Metric (Prototype) | Verification Method |
| --- | --- | --- | --- | --- |
| **NFR-001** | **Performance** | Local API responses (CRUD and hybrid matching on demo dataset of ~15–25 gigs) should feel responsive after one-time embedding model warm-up. | p95 < 500 ms for CRUD on localhost; matching < 500 ms once `all-MiniLM-L6-v2` is loaded in memory (cold-load documented separately) | API timing check / Pytest benchmark |
| **NFR-002** | **Usability** | First-year student can discover a recommended gig, understand why it matched, and apply in minimal steps. | Core apply flow in ≤ 4 clicks from dashboard; clear labels & microcopy | Manual / Playwright E2E walkthrough |
| **NFR-003** | **Reliability & Integrity** | Backend persists state in **MySQL 8.x (`InnoDB`, `utf8mb4`)** via SQLModel/SQLAlchemy, Alembic migrations, and PyMySQL using explicit database transactions, foreign keys, and appropriate indexes. | Zero orphaned records; duplicate apps blocked 100%; atomic assignment/escrow/payment creation; clean server restart preserves data | DB & API integration tests |
| **NFR-004** | **Security (Input & SQLi)** | All database access uses parameterized SQLModel/SQLAlchemy bindings; request payloads are strictly validated with Pydantic (backend) and React Hook Form + Zod (frontend). | 0 raw SQL string concatenations; invalid types/IDs return `400`/`404`/`422` | Static check (Ruff/ESLint) + security test suite |
| **NFR-005** | **Security (Role & Escrow Control)** | Backend enforces role context checks on restricted actions (employer-only transitions, admin-only moderation). **Students must never be able to release escrow or mark payments paid themselves.** Critical escrow/payment mutations write audit log records. | Cross-role forbidden actions rejected with `403`; audit row recorded for 100% of escrow/payment transitions | API security & audit tests |
| **NFR-006** | **Data Privacy & Payment Safety** | Prototype collects **no** real passwords, bank accounts, card numbers, UPI PINs, OTPs, or Aadhaar/PAN details. Sensitive info is protected, and **DB credentials are stored exclusively in environment variables (never hardcoded in source control)**. | 0 sensitive financial/credential fields stored or requested; 0 hardcoded DB credentials in repo | Schema/env audit + UI inspection |
| **NFR-007** | **AI Explainability & Honesty** | Match scores (`0–100`) and trust indicators must expose exact underlying factors, configurable weights (`0.40/0.30/0.15/0.15`), and limitations (not hiring probabilities). Simulated employers, verifications, assessments, escrow, and payments are clearly badged. | 100% of recommendations show matched/missing skills + component breakdown; explicit disclaimer visible | AI validation tests + UI review |
| **NFR-008** | **Determinism & Reproducibility** | Identical student and gig inputs under the same configured weights and model version (`sentence-transformers/all-MiniLM-L6-v2`) must yield identical match scores and rankings across repeated runs. | Floating-point tolerance ≤ `1e-4` across repeated calls; deterministic tie-breaking | Unit test assertion |
| **NFR-009** | **Maintainability & Code Quality** | Clear modular separation: API routes, business services, data access/migrations (Alembic), AI matching module, schemas, frontend pages/components/TanStack Query hooks. Enforced with **Ruff** (Python) and **ESLint + Prettier** (TypeScript/React). | Single-developer readable codebase; zero linter errors on core modules; consistent naming | Ruff / ESLint / Prettier + self-review |
| **NFR-010** | **Scalability (Design Readiness)** | MySQL 8.x relational architecture, decoupled service boundaries, and configurable matching engine (no unnecessary vector DB, fine-tuning, or microservices in MVP) allow clean evolution post-hackathon. | Service/repository boundaries respected; no monolithic route coupling | Architecture review |
| **NFR-011** | **Responsiveness** | UI (Tailwind CSS + shadcn/ui) works cleanly on laptop/desktop (1280×720, 1440×900) and mobile viewport (390×844) without horizontal overflow or clipped controls. | 0 blocking layout overflows across tested viewports | Responsive manual / Playwright inspection |
| **NFR-012** | **Accessibility** | Basic WCAG-aligned practices leveraging shadcn/ui accessible primitives: semantic HTML, labeled form controls, keyboard focus outlines, sufficient color contrast, text + icon badges (never color alone for status/risk). | All inputs have labels; status badges include readable text | Manual UI/a11y audit |
| **NFR-013** | **CORS & Configuration** | Environment variables (`.env`, excluded via `.gitignore`) hold DB connection credentials, model name, matching weights, and allowed CORS origins (localhost Vite dev origin). | Config loaded via Pydantic settings module; exact local origins allowed | Config & `.gitignore` inspection |
| **NFR-014** | **Error Handling & Observability** | API returns consistent JSON error envelopes with clear HTTP status codes (never leaking raw Python stack traces to UI). Frontend displays loading, empty, error, and success states via TanStack Query. Critical state mutations recorded in audit logs. | 0 unhandled promise rejections; 0 raw tracebacks in API responses | Negative API testing + DevTools check |
| **NFR-015** | **Windows Local Portability** | Setup and startup commands work cleanly on Windows 11 PowerShell without requiring Unix-only shell commands or `npm.ps1` execution policy bypass. Version controlled via **Git & GitHub**. | Fresh run succeeds using documented PowerShell commands (`npm.cmd`, `venv\Scripts\python.exe`, Alembic upgrade) | Setup guide dry-run |

---

## 2. Explicit Non-Goals (Not Targeted in Hackathon MVP)

- High-availability multi-region deployment or Kubernetes auto-scaling.
- Production OAuth2/SSO, MFA, or enterprise RBAC/IAM.
- Real-time WebSockets for chat or live notifications.
- Statistical model accuracy benchmarks on external real-world hiring datasets (no real outcome dataset exists in this hackathon scope).
