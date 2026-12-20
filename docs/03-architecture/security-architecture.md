# Security Architecture — st.GigHouse

**Document Phase:** SDLC Phase 3 — Software Architecture Engineering  
**Status:** Draft for Phase-Gate Review  
**Scope:** Local hackathon prototype (`st.GigHouse`) with simulated data, demo role switching, and simulated escrow/payments.

---

## 1. Security Posture & Explicit Boundaries

This prototype is **secure-by-design** for its intended scope while staying honest about what is *not* built for a 6–8 hour hackathon:
- **In Scope:** Role separation enforcement, student escrow/payment release lockouts, strict input validation, SQL injection prevention, `.env` credential management, restricted CORS, append-only audit logs, safe error handling, zero sensitive financial/credential collection.
- **Out of Scope (Non-Production Disclaimer):** Real OAuth2/JWT login, password hashing, MFA, rate-limiting clusters, WAF, TLS termination, and real PCI/UPI payment processing.

---

## 2. Threat & Control Matrix

| Security Area | Threat / Risk | Implemented Control | Verification |
| --- | --- | --- | --- |
| **Role Separation (Demo Auth)** | Student calls employer/admin endpoints directly | FastAPI `ActorContext` dependency validates `X-Demo-Role` & `X-Demo-User-Id` against `users` table + record ownership (`employer_id` / `student_id`). | Cross-role `403` Pytest suite |
| **Escrow & Payment Protection** | Student attempts to self-release escrow or mark payment `paid` | `PATCH /api/escrow/{id}` and `PATCH /api/payments/{id}` strictly restrict to owner `employer` or `admin`; `student` ALWAYS gets **`403 Forbidden`**. Forward-only FSM prevents `paid → pending`. | `TC-039` API security test |
| **SQL Injection** | Crafted filter queries or IDs alter SQL statements | **100% parameterized SQLAlchemy 2.0 ORM queries**; zero raw f-string SQL concatenation; integer path typing on IDs. | Static check + `TC-032` |
| **Input Validation (XSS / Malformed)** | Bad URLs, negative budgets, empty strings, oversized notes | Dual validation: **Zod + React Hook Form** on client; **Pydantic v2** strict types, bounds (`budget_inr > 0`, `hours 1..60`), and `http(s)` URL checks on server. React auto-escapes rendered text. | Negative `422` tests |
| **Secrets Management** | MySQL credentials committed to GitHub | All DB credentials (`DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`, or `DATABASE_URL`) loaded from `backend/.env` via `pydantic-settings`. `.env` is in `.gitignore`; commit only `.env.example` with placeholders. | Git & repo audit |
| **CORS Policy** | Arbitrary origins call local backend | `CORSMiddleware` configured with explicit local Vite origins (`http://localhost:5173`, `http://127.0.0.1:5173`) from env config — no wildcard `*` with credentials. | `TC-036` config check |
| **Assessment Integrity (P1)** | Student reads correct answers from network tab | `GET /api/skill-proofs` explicitly excludes `answer_key_json` via Pydantic response DTO; grading runs server-side only. | Response inspection |
| **Auditability** | Silent manipulation of escrow, payment, or moderation | Append-only `audit_logs` table populated inside the same DB transaction as every critical transition; **no** `UPDATE`/`DELETE` endpoints or repository methods exposed. | `TC-041` audit check |
| **Payment & PII Safety** | Collection of real sensitive credentials | Schema, Pydantic DTOs, and UI contain **zero** fields for passwords, bank accounts, card numbers, CVV, UPI PINs, OTPs, or Aadhaar/PAN. | `TC-034` schema & UI audit |
| **Error Leakage** | Stack traces / SQL errors leaked to client | Global FastAPI exception handlers catch unexpected errors and return structured JSON envelopes (`error.code`, `error.message`) without raw tracebacks or SQL strings. | Negative API tests |
| **File Uploads** | Malicious PDF/script upload | **Excluded from MVP** (`FR-027` P2) — zero upload attack surface. | Scope control |
| **API Abuse (Basic)** | Unbounded list queries or oversized request bodies | Sensible `limit` caps (e.g., max `50`), `max_length` constraints on text fields (`pitch_note`, `details`, `note`). | Pydantic schema bounds |

---

## 3. Environment Configuration (`.env.example` Contract)

Only non-secret placeholders are tracked in Git:
- `DATABASE_URL=mysql+pymysql://USER:PASSWORD@127.0.0.1:3306/stgighouse?charset=utf8mb4`
- `CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173`
- `MATCH_MODEL_NAME=sentence-transformers/all-MiniLM-L6-v2`
- `MATCH_WEIGHT_SKILL=0.40`
- `MATCH_WEIGHT_SEMANTIC=0.30`
- `MATCH_WEIGHT_AVAILABILITY=0.15`
- `MATCH_WEIGHT_EXPERIENCE=0.15`
- `HF_HUB_OFFLINE=0` *(set to `1` once weights are cached locally)*

---

## 4. Production Hardening Path (Post-Hackathon Roadmap)
1. Replace `X-Demo-Role` header switching with short-lived JWTs + Argon2id password hashing + HttpOnly Secure cookies.
2. Add API rate limiting (`slowapi` / reverse proxy) and CSRF protection.
3. Introduce real payment gateway webhooks (Razorpay/Stripe) with idempotency keys and KYC verification.
4. Enable TLS/HTTPS, secret manager storage (e.g., cloud vault), and structured central logging.
