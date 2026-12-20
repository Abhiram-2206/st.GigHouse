# Requirement Traceability Matrix (RTM) — st.GigHouse

**Document Phase:** SDLC Phase 1 — Requirements Engineering (Updated Stack & Rename)  
**Status:** Updated Baseline Draft (API endpoints & Test Case IDs are *planned* and will be finalized in Phases 2 and 5)

---

## Traceability Legend
- **Modules (planned):** `MOD-STD` (Students), `MOD-EMP` (Employers & Verification), `MOD-GIG` (Gigs), `MOD-MAT` (AI Matching — Sentence Transformers), `MOD-TRF` (Trust & Fraud-Risk Intelligence), `MOD-PRF` (Proof-of-Skill Microtasks), `MOD-APP` (Applications), `MOD-WRK` (Work Management), `MOD-ESC` (Simulated Escrow), `MOD-PAY` (Payments), `MOD-AUD` (Audit Logs), `MOD-DSH` (Dashboard/Earnings), `MOD-ADM` (Admin/Reports).
- **Status:** All items start as `Specified (Phase 1)` — **0** implemented or tested yet.

| Req ID | Type | Priority | User Story | System Module | Planned API (Preview) | Planned Test Case(s) |
| --- | --- | --- | --- | --- | --- | --- |
| **FR-001** | Functional | P0 | US-001 | MOD-STD / MOD-EMP | `GET /api/demo/personas` | TC-001 |
| **FR-002** | Functional | P0 | US-001 | MOD-STD | `POST/GET/PUT /api/students/{id}` | TC-002, TC-003 |
| **FR-003** | Functional | P0 | US-002 | MOD-STD | `POST/PUT/DELETE /api/students/{id}/skills` | TC-004 |
| **FR-004** | Functional | P0 | US-003 | MOD-STD | `POST/DELETE /api/students/{id}/projects` | TC-005 |
| **FR-005** | Functional | P0 | US-004 | MOD-DSH | `GET /api/dashboard/student/{id}` | TC-006 |
| **FR-006** | Functional | P0 | US-005 | MOD-GIG | `GET /api/gigs` | TC-007 |
| **FR-007** | Functional | P0 | US-005 | MOD-GIG | `GET /api/gigs?q=&category=&level=&beginner=` | TC-008 |
| **FR-008** | Functional | P0 | US-006 | MOD-GIG | `GET /api/gigs/{id}` | TC-009 |
| **FR-009** | Functional | P0 | US-006, US-022 | MOD-MAT | `GET /api/matching/recommendations/{student_id}` | TC-010, TC-011 |
| **FR-010** | Functional | P0 | US-006, US-022 | MOD-MAT | `GET /api/matching/explain/{student_id}/{gig_id}` | TC-012 |
| **FR-011** | Functional | P0 | US-006 | MOD-MAT | Internal matcher pipeline (used by matching APIs) | TC-013 |
| **FR-012** | Functional | P0 | US-007 | MOD-MAT | `GET /api/matching/recommendations/{student_id}` | TC-014 |
| **FR-013** | Functional | P0 | US-008 | MOD-APP | `POST /api/applications` | TC-015 |
| **FR-014** | Functional | P0 | US-008 | MOD-APP | `POST /api/applications` (`409 Conflict`) | TC-016 |
| **FR-015** | Functional | P0 | US-009 | MOD-APP | `GET /api/students/{id}/applications` | TC-017 |
| **FR-016** | Functional | P2 | US-014 | MOD-APP | *Excluded from MVP* | — |
| **FR-017** | Functional | P0 | US-015 | MOD-GIG / MOD-EMP | `POST/PUT/PATCH /api/gigs` | TC-018 |
| **FR-018** | Functional | P0 | US-016 | MOD-APP / MOD-EMP | `GET /api/gigs/{id}/applicants` | TC-019 |
| **FR-019** | Functional | P0 | US-017 | MOD-APP | `PATCH /api/applications/{id}/status` | TC-020, TC-021 |
| **FR-020** | Functional | P0 | US-018 | MOD-WRK | `GET/PATCH /api/work-assignments/{id}` | TC-022 |
| **FR-021** | Functional | P0 | US-010, US-019 | MOD-PAY | `GET/PATCH /api/payments/{id}` | TC-023, TC-024 |
| **FR-022** | Functional | P0 | US-010 | MOD-DSH / MOD-PAY | `GET /api/students/{id}/earnings` | TC-025 |
| **FR-030** | Functional | P0 | US-010, US-019 | MOD-ESC | `GET/PATCH /api/escrow/{id}` (backend-controlled, student `403`) | TC-038, TC-039 |
| **FR-031** | Functional | P1 | US-012, US-020 | MOD-EMP | `GET/PATCH /api/employers/{id}/verification` (simulated) | TC-040 |
| **FR-032** | Functional | P0 | US-019, US-021, US-023 | MOD-AUD | `GET /api/admin/audit-logs` + transactional writes | TC-041 |
| **FR-023** | Functional | P1 | US-011 | MOD-PRF | `GET /api/skill-proofs`, `POST /api/skill-proofs/{id}/submit` | TC-026 |
| **FR-024** | Functional | P1 | US-012, US-021 | MOD-TRF | Embedded in `GET /api/gigs/{id}` + `GET /api/admin/trust-summary` | TC-027 |
| **FR-025** | Functional | P1 | US-013, US-020 | MOD-ADM | `POST /api/gigs/{id}/report`, `GET /api/admin/reviews`, `PATCH /api/admin/gigs/{id}` | TC-028 |
| **FR-026** | Functional | P2 | — | — | *Excluded from MVP (Messaging)* | — |
| **FR-027** | Functional | P2 | — | — | *Excluded from MVP (File Upload)* | — |
| **FR-028** | Functional | P2 | — | — | *Excluded from MVP (Real Payments)* | — |
| **FR-029** | Functional | P2 | — | — | *Excluded from MVP (Notifications)* | — |

---

## Non-Functional Requirement Traceability

| NFR ID | Attribute | Primary Module(s) | Planned Verification |
| --- | --- | --- | --- |
| **NFR-001** | Performance | All APIs, MOD-MAT (`all-MiniLM-L6-v2`) | TC-029 (API timing check, warm vs. cold load) |
| **NFR-002** | Usability | Frontend Student Flow | TC-030 (Playwright / manual E2E ₹500 check) |
| **NFR-003** | Reliability / Integrity | MySQL 8.x (`InnoDB`), Alembic, MOD-APP, MOD-ESC, MOD-PAY | TC-016, TC-021, TC-031 (FK, transaction & restart check) |
| **NFR-004** | Security (Input/SQLi) | All APIs, Pydantic, Zod, SQLModel/SQLAlchemy | TC-032 (SQLi & malformed payload tests) |
| **NFR-005** | Security (Role & Escrow Control) | MOD-EMP, MOD-ADM, MOD-ESC, MOD-PAY, MOD-AUD | TC-033, TC-039 (Cross-role & student-release `403` tests) |
| **NFR-006** | Privacy & Payment Safety | Schema, `.env`, MOD-ESC, MOD-PAY, UI | TC-034 (Schema, credential & `.env` audit) |
| **NFR-007** | AI Explainability & Honesty | MOD-MAT, MOD-TRF, MOD-EMP, UI | TC-012, TC-027 (Weights, disclaimer & simulated-badge audit) |
| **NFR-008** | Determinism | MOD-MAT | TC-011 (Repeated-run equality test `≤ 1e-4`) |
| **NFR-009** | Maintainability & Code Quality | Codebase structure, Ruff, ESLint, Prettier | Phase 6 lint & self-review checklist |
| **NFR-010** | Scalability Readiness | Service/Repository boundaries, MySQL 8.x | Phase 3 architecture review |
| **NFR-011** | Responsiveness | Frontend UI (Tailwind + shadcn/ui) | TC-035 (1280×720 & 390×844 viewport check) |
| **NFR-012** | Accessibility | Frontend UI (shadcn/ui) | Phase 6 UI/a11y checklist |
| **NFR-013** | CORS & Config | FastAPI Pydantic settings & `.env` | TC-036 (CORS origin & `.env` check) |
| **NFR-014** | Error Handling & Observability | FastAPI + TanStack Query + MOD-AUD | TC-037 (404/422/500 UI state checks) |
| **NFR-015** | Windows Portability | Setup scripts, Git/GitHub & docs | Phase 6 clean startup dry-run |
