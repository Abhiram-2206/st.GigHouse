# Architecture Decision Records (ADRs) — st.GigHouse

**Document Phase:** SDLC Phase 3 — Software Architecture Engineering  
**Status:** Draft for Phase-Gate Review

---

## ADR-001: Client-Server SPA + Modular Monolith Backend
- **Status:** Proposed (Approved at Phase 3 Gate)
- **Context:** Solo developer, 6–8 hour hackathon, rich React/TypeScript UI + FastAPI + MySQL 8.x ACID transactions + local Sentence Transformers matching.
- **Decision:** Use a decoupled **Client-Server** split (`frontend/` React+TS SPA, `backend/` FastAPI modular monolith) rather than server-rendered monolith or microservices.
- **Alternatives Considered:** Classic server-rendered monolith (cannot leverage shadcn/ui/Recharts/TanStack Query cleanly); Microservices (breaks simple ACID transactions across assignment/escrow/payment/audit and adds severe operational overhead).
- **Consequences:** (+) Crisp separation, fast HMR, single ACID DB, easy testing. (−) Two local dev processes (`:5173` and `:8000`) + CORS config required.

---

## ADR-002: MySQL 8.x (`InnoDB`, `utf8mb4`) with SQLAlchemy 2.0 + Alembic + PyMySQL
- **Status:** Proposed (Confirmed from Phase 1 approved stack)
- **Context:** Need durable relational persistence with foreign keys, composite unique constraints, ACID transactions across escrow/payment/audit logs, and full `₹` Unicode support.
- **Decision:** Use **MySQL 8.x (`InnoDB`, `utf8mb4` / `utf8mb4_unicode_ci`)**, **SQLAlchemy 2.0 ORM** (with separate Pydantic v2 API schemas), **Alembic** migrations, and **PyMySQL** driver.
- **Alternatives Considered:** SQLite (removed from approved stack); SQLModel (convenient for tiny CRUD, but separate SQLAlchemy 2.0 models + Pydantic v2 schemas are cleaner and less error-prone with Alembic migrations, MySQL `CHECK`/FK constraints, and strict response DTOs omitting fields like `answer_key_json`).
- **Consequences:** (+) Robust relational integrity, zero `answer_key` leaks, clean migration history. (−) Requires running local MySQL 8.0 service and storing creds in `.env`.

---

## ADR-003: Typed REST API with Native `fetch` Wrapper + TanStack Query
- **Status:** Proposed
- **Context:** Frontend uses React, TypeScript, TanStack Query, React Hook Form, and Zod; Axios was removed from the revised approved stack.
- **Decision:** Build a small, typed `src/api/client.ts` wrapping native browser `fetch` (injecting `X-Demo-Role` / `X-Demo-User-Id` headers and normalizing API error envelopes), consumed exclusively through TanStack Query hooks.
- **Alternatives Considered:** Re-adding Axios (extra dependency not needed for simple JSON REST calls).
- **Consequences:** (+) Zero unnecessary packages, strict TypeScript ergonomics, clean caching/retry/invalidation. (−) Manual helper (~40 lines) for timeout/error parsing.

---

## ADR-004: Hybrid Matching Engine Using `sentence-transformers/all-MiniLM-L6-v2`
- **Status:** Proposed (Confirmed from Phase 1 approved stack)
- **Context:** Need explainable, deterministic semantic + structured gig matching on a local Windows machine without paid LLM APIs or vector DB infrastructure.
- **Decision:** Run **`sentence-transformers/all-MiniLM-L6-v2`** in-process as a cached singleton (embeddings cached by SHA-256 text hash in memory) combined with exact synonym-normalized skill coverage, availability compatibility, and experience compatibility using configurable weights (`0.40 / 0.30 / 0.15 / 0.15`, normalized `0–100`). Isolate optional `TfidfKeywordScorer` behind a Strategy interface solely for supplementary baseline diagnostics.
- **Alternatives Considered:** Paid LLM API (violates local/free constraint); Vector DB (overengineered for ~15–25 gigs); Fine-tuning (no labeled dataset); TF-IDF as primary semantic engine (fails paraphrase similarity).
- **Consequences:** (+) Stronger semantic recall for student bios/project text, transparent factor breakdown, offline-capable once cached. (−) Larger first-time `torch`/model download (~90 MB weights); Python 3.13 wheel check needed at Phase 4 start.

---

## ADR-005: Seeded Demo Role Switching with Server-Side Guards (No Prod Auth)
- **Status:** Proposed
- **Context:** Full OAuth2/JWT + password storage + verification consumes significant hackathon time and introduces password/security liability for a demo prototype.
- **Decision:** Seed Student, Employer, and Admin demo personas in MySQL `users` table; pass `X-Demo-User-Id` / `X-Demo-Role` headers from a UI Role Switcher. Enforce strict backend guards (`403 Forbidden` if a student calls escrow release, payment update, or admin endpoints). Keep zero password/bank/UPI/OTP fields.
- **Alternatives Considered:** Full JWT auth flow (adds ~45–60 min with zero rubric payoff over clear demo personas); No backend guards (fails security testing for student escrow release).
- **Consequences:** (+) Fast 2-minute multi-role demo, safe against student escrow release, clean `users` schema ready for real auth post-hackathon. (−) Must be prominently labeled as **Demo Mode — Not Production Auth**.

---

## ADR-006: Local Windows 11 Execution & Reproducible Seeding
- **Status:** Proposed
- **Context:** Solo developer presenting locally on Windows 11 (Python `3.13.2`, Node `v24.14.1`, `npm.cmd`, MySQL Server `8.0`).
- **Decision:** Deploy locally via two lightweight dev commands (`uvicorn` + `npm.cmd run dev`) pointing to local MySQL 8.0 service, with Alembic migrations and a repeatable `seed.py --reset` script for instant clean demo resets.
- **Alternatives Considered:** Docker Compose / cloud hosting (slow build overhead on Windows, fragile live network demo).
- **Consequences:** (+) Zero cloud cost, fast iteration, 10-second demo state reset. (−) Requires verifying local MySQL 8.0 service & `HF_HUB_OFFLINE=1` cache ahead of demo.

---

## ADR-007: Tailwind CSS + `shadcn/ui` Version Alignment
- **Status:** Proposed
- **Context:** Both Tailwind CSS and `shadcn/ui` are approved for Vite + React + TypeScript on Node `v24.14.1`.
- **Decision:** Initialize Tailwind CSS (v3 or v4) using the exact version scaffolded cleanly by `shadcn` CLI during Phase 4 setup, avoiding custom mismatched configs.
- **Alternatives Considered:** Hand-rolling raw CSS (loses `shadcn/ui` accessible Radix primitives).
- **Consequences:** (+) Accessible components, fast SaaS polish, reliable Vite builds.
