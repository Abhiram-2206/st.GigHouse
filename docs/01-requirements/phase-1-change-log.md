# Phase 1 Change Log — st.GigHouse

**Document Phase:** SDLC Phase 1 — Requirements Engineering (Revision Log)  
**Change Type:** Documentation Update Only (No Phase 2 design, schema, API spec, or source code created)

---

## 1. Project Name Change

| Item | Previous Draft | Approved Update |
| --- | --- | --- |
| **Product Name** | Earlier draft name (*retired*) | **`st.GigHouse`** |
| **Challenge Name** | st. GIGS | st. GIGS *(unchanged)* |

All 10 existing requirement documents and `technical-assumptions.md` now reference **`st.GigHouse`** consistently, with zero remaining references to the retired product name.

---

## 2. Technology Stack Revision (Previous vs. Approved)

| Layer | Previous Assumption (Replaced) | Newly Approved Stack (Single Source of Truth) |
| --- | --- | --- |
| **Frontend** | React + Vite + Tailwind/CSS + Axios + Lucide React (JavaScript/TS unspecified) | **React, TypeScript, Vite, Tailwind CSS, shadcn/ui, Lucide React, React Router, TanStack Query, React Hook Form, Zod, Recharts** |
| **Backend** | Python + FastAPI + Pydantic + REST (ORM/migrations/driver unspecified) | **Python, FastAPI, Pydantic, SQLModel / SQLAlchemy, Alembic, PyMySQL** |
| **Database** | SQLite (single-file DB) | **MySQL 8.x (`InnoDB`, `utf8mb4`, relational FKs, indexes, transactions)** — SQLite is **no longer approved** |
| **AI / ML** | TF-IDF + Cosine Similarity as primary semantic matcher (`[0.0, 1.0]` scale) | **Sentence Transformers (`sentence-transformers/all-MiniLM-L6-v2`) + Cosine Similarity** (primary), structured exact skill matching, rule-based availability & experience compatibility, configurable weighted formula `(0.40 × Skill) + (0.30 × Semantic) + (0.15 × Availability) + (0.15 × Experience)` normalized **`0–100`**; Scikit-learn & NumPy supporting; TF-IDF retained *only* as optional baseline/supplementary keyword matching |
| **Testing** | Pytest + FastAPI TestClient + manual E2E (+ optional RTL) | **Pytest, FastAPI TestClient** (backend); **Vitest, React Testing Library** (frontend); **Playwright** (E2E) |
| **Code Quality** | Generic self-review / "linting where feasible" | **Ruff** (Python), **ESLint**, **Prettier** (TypeScript/React) |
| **Version Control** | Not explicitly standardized | **Git, GitHub** |

---

## 3. Documents Modified

1. `docs/01-requirements/problem-analysis.md` — renamed to `st.GigHouse`; updated AI matching description, score scale (`0–100`), simulated escrow/verification/audit mentions, MySQL 8.x assumptions, and verified MySQL 8.0 Windows directory finding.
2. `docs/01-requirements/stakeholder-analysis.md` — renamed to `st.GigHouse`; updated Admin, Evaluator, and Solo Developer stack/responsibility expectations (verification, escrow oversight, audit logs, MySQL, Sentence Transformers, Playwright).
3. `docs/01-requirements/functional-requirements.md` — renamed to `st.GigHouse`; updated `FR-009`/`FR-010`/`FR-011` (Sentence Transformers + `0–100` configurable formula), `FR-021`/`FR-022`/`FR-023`/`FR-024`/`FR-025`; added explicit requirements `FR-030` (Simulated Escrow Protection), `FR-031` (Simulated Employer Verification), and `FR-032` (Audit Logging); added Section 8 documenting MySQL 8.x database-related implications across all 12 core data domains.
4. `docs/01-requirements/non-functional-requirements.md` — renamed to `st.GigHouse`; replaced SQLite with MySQL 8.x (`InnoDB`, `utf8mb4`, Alembic, PyMySQL); updated performance wording (warm vs. cold model load), security (student cannot release escrow/payment, `.env` DB credentials), determinism tolerance (`≤ 1e-4`), Ruff/ESLint/Prettier, shadcn/ui, TanStack Query, Zod, Playwright, Git/GitHub.
5. `docs/01-requirements/use-cases.md` — renamed to `st.GigHouse`; replaced SQLite references with MySQL 8.x; updated `UC-S03` (`0–100` + `all-MiniLM-L6-v2` + simulated verification), `UC-S05` (Proof-of-Skill microtasks persisted in MySQL), `UC-E03` (atomic escrow + payment + audit log creation), `UC-E05` (backend-controlled escrow release + audit log + student `403`), and `UC-A01` (employer verification + audit trail).
6. `docs/01-requirements/user-stories.md` — renamed to `st.GigHouse`; updated `US-006`, `US-010`, `US-011`, `US-012`, `US-019`, `US-020`, `US-021`; added `US-023` (Audit Logging).
7. `docs/01-requirements/acceptance-criteria.md` — renamed to `st.GigHouse`; updated `AC-006.*`, `AC-007.1` (`0–100` configurable formula & `all-MiniLM-L6-v2`), `AC-010.*` (escrow held display + no student release), `AC-011.*` (MySQL persistence), `AC-012.*` (simulated employer verification), `AC-017.2` (atomic escrow+payment+audit creation), `AC-019.*` (backend-controlled release + student `403`); added `AC-023.1`.
8. `docs/01-requirements/mvp-scope.md` — renamed to `st.GigHouse`; updated P0/P1 lists (escrow, audit logs, simulated verification, Proof-of-Skill microtasks, Recharts), replaced preliminary stack section with Approved Technology Stack table, and updated provisional schedule estimate from ~430 min to ~450 min (~7.5 h) with risk note on expanded stack setup cost.
9. `docs/01-requirements/risk-register.md` — renamed to `st.GigHouse`; revised `RSK-001` (expanded stack schedule risk), `RSK-002` (OneDrive impact on `.venv`/`node_modules`; MySQL data outside OneDrive), `RSK-003` (`torch`/`sentence-transformers` on Python 3.13.2), `RSK-007`–`RSK-010` (MySQL transactions, escrow/audit/`.env`, TS/Zod drift), `RSK-011` (MySQL reset/re-seed), added `RSK-012` (MySQL 8.0 service/PATH unverified) and `RSK-013` (`all-MiniLM-L6-v2` cold-load/offline cache), updated `RSK-014` (Tailwind + shadcn/ui).
10. `docs/01-requirements/requirement-traceability-matrix.md` — renamed to `st.GigHouse`; added modules `MOD-ESC` and `MOD-AUD`; added traceability rows for `FR-030`, `FR-031`, `FR-032` and planned tests `TC-038`–`TC-041`; updated NFR rows for MySQL 8.x, `all-MiniLM-L6-v2`, Ruff/ESLint/Prettier, Zod, TanStack Query, shadcn/ui, Playwright, Git/GitHub.

## 4. Newly Created Documents

11. `docs/01-requirements/technical-assumptions.md` — consolidated approved stack, AI formula & NLP assumptions, MySQL 8.x constraints, verified Windows 11 environment facts, and pre-Phase-2/4 technical questions.
12. `docs/01-requirements/phase-1-change-log.md` — this revision log.

---

## 5. Requirement-Level Implications

- **New explicit FRs (`FR-030`, `FR-031`, `FR-032`):** Previous Phase 1 drafts covered simulated payments, trust indicators, and Skill Passport, but did **not** explicitly carve out *Simulated Escrow Protection*, *Simulated Employer Verification*, or *Audit Logging*. Adding these three IDs preserves full alignment with the updated project scope without altering or weakening any existing FR (`FR-001`–`FR-029`).
- **Score Scale Change:** Match score and component scores standardized from `[0.0, 1.0]` to **`[0, 100]`** everywhere to match the revised formula specification.
- **Role-Based Financial Safety:** Explicitly strengthened `NFR-005`, `UC-E03`, `UC-E05`, and `AC-019.3` so students can **never** release escrow or mark payments paid themselves (`403 Forbidden`).
- **Schedule Reality:** Moving from SQLite + Axios + TF-IDF to MySQL 8.x + Alembic + TypeScript + shadcn/ui + Zod + Sentence Transformers (`all-MiniLM-L6-v2`) + Playwright adds real setup/integration overhead for a solo developer within 6–8 hours; documented transparently in `mvp-scope.md` and `risk-register.md`.

---

## 6. Unresolved Technical Decisions to Address in Phase 2 (and Early Phase 3)

1. **HTTP Client Choice:** Axios was removed from the revised approved frontend list; confirm using native `fetch` wrapper with **TanStack Query** (recommended to minimize dependencies) vs. re-adding Axios.
2. **ORM Pattern:** Confirm whether to standardize on **SQLModel** or **SQLAlchemy 2.0 + separate Pydantic schemas** (avoiding mixed model layers).
3. **MySQL 8.0 Runtime Readiness:** Confirm local `MySQL80` service is running, add `mysql` CLI to `PATH` (optional convenience), and confirm local dev DB name/user/collation (`utf8mb4_unicode_ci` vs. `utf8mb4_0900_ai_ci`) via `.env`.
4. **Python 3.13 Compatibility for `torch` / `sentence-transformers`:** Validate install before Phase 4 coding; decide if a Python 3.11/3.12 venv is preferred for smooth wheels.
5. **Embedding Model Caching & Offline Safety:** Decide local cache directory (`HF_HOME` / `HF_HUB_OFFLINE=1`) and whether gig/profile embeddings are cached in memory vs. persisted as JSON/BLOB in MySQL (still *no* vector DB).
6. **Tailwind CSS Version with `shadcn/ui`:** Confirm Tailwind v3 vs. v4 compatibility with the chosen Vite + Node 24 template.
7. **Simulated Escrow Refund Path:** Confirm whether `refunded` state is required in the MVP UI or backend-supported with `held → released` featured in the demo.
8. **Demo Auth vs. Future Account Table:** Confirm keeping demo role switching for the hackathon while designing the MySQL `users`/roles structure so real auth can be added post-hackathon without rework.
9. **Playwright Scope:** Confirm focusing Playwright on the critical ₹500 end-to-end journey + negative student-escrow-release check to protect the 6–8 hour time box.
