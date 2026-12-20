# st.GigHouse — API Security Audit Report

**Audit Date:** 2026-12-20  
**Scope:** Full backend API (`backend/app/`) and auth client (`frontend/src/api/client.ts`)  
**Methodology:** Manual line-by-line source review across all 7 FastAPI routers, security middleware/dependencies, services, serializers, and config, plus isolated automated baseline probing (`TestClient` against an ephemeral in-memory SQLite database — MySQL data and `backend/.env` were never modified or inspected).

> **Status:** **Phases 1–8 Complete** — All confirmed `FAIL` and `WARNING` findings listed below have been remediated and verified via `pytest` (`17 passed`) and `npm.cmd run build` (`0` errors). See `API_SECURITY_REMEDIATION_SUMMARY.md` for full change details.

---

## 1. Project Architecture Overview

- **Backend Framework:** FastAPI (`backend/app/main.py`) with 7 routers mounted under `/api`:
  - `auth_routes.py` (`/api/auth/*`)
  - `demo_routes.py` (`/api/health`, `/api/demo/personas`)
  - `student_routes.py` (`/api/students*`, `/api/skill-proofs*`)
  - `marketplace_routes.py` (`/api/employers*`, `/api/gigs*`, `/api/matching/*`)
  - `workflow_routes.py` (`/api/applications*`, `/api/work-assignments*`, `/api/escrow*`, `/api/payments*`, `/api/dashboard/*`, `/api/admin/*`)
  - `mediator_routes.py` (`/api/admin/overview`, `/api/employers/*/profile`, `/api/admin/employers*`, `/api/admin/gigs/*/decision`, `/api/admin/applications*`, `/api/work-assignments/*/submissions`, `/api/admin/deliverables*`, `/api/deliverables/*/employer-review`, `/api/threads*`, `/api/notifications*`, `/api/nav/badges`, `/api/history/*`)
  - `deliverable_routes.py` (`/api/gigs/*/deliverable-specs`, `/api/deliverables/upload`, `/api/deliverables/files/*`, `/api/work-assignments/*/submissions`)
- **Frontend Framework:** React + TypeScript + Vite + Tailwind CSS; stores Bearer JWT in `localStorage` (`stgighouse_access_token_v1`) and attaches `Authorization: Bearer <token>` in `frontend/src/api/client.ts`.
- **Database:** MySQL 8.x (`InnoDB`, `utf8mb4`) via SQLAlchemy 2.0 + PyMySQL + Alembic.
- **Authentication Mechanism:**
  - Password hashing: Python stdlib `scrypt` (`n=2^14, r=8, p=1, dklen=32`) with random 16-byte per-user salt and `hmac.compare_digest`.
  - Tokens: Custom stdlib HS256 JWT (`HMAC-SHA256`), 120-minute default expiry, validated via `get_actor()` in `backend/app/core/security.py`.
  - One-time reset/verification tokens: `secrets.token_urlsafe(32)`, stored strictly as SHA-256 hashes.
- **Key Architectural Root Cause Found:**  
  `get_actor()` returns `ActorContext(user_id=None, role=None)` when no `Authorization` header is sent. Any route that forgets to call `require_role(...)` — or writes `if actor.role == "student" and actor.user_id is not None:` — **silently executes unauthenticated**.

---

## 2. Complete API Endpoint Inventory

Status legend:
- **PASS** — Properly authenticated/authorized (or intentionally public with no sensitive data leakage).
- **FAIL** — Confirmed security vulnerability verified by code review and/or live probe.
- **WARNING** — Potential weakness or hardening gap requiring attention.
- **NOT TESTED** — Could not be verified dynamically in this phase.

### 2.1 Authentication Routes (`backend/app/api/routes/auth_routes.py`)

| Method | Route | Purpose | Auth Required | Allowed Roles | Backend Enforced? | Sensitive Data | Status |
|---|---|---|---|---|---|---|---|
| `POST` | `/api/auth/register` | Register student or employer (admin blocked by regex) | Public | Any | Yes (role regex) | Returns `demo_verification_token` even when `debug=False` | **WARNING** |
| `POST` | `/api/auth/login` | Issue HS256 JWT | Public | Any | Yes (`scrypt`) | Issues JWT; no rate limiting | **WARNING** |
| `GET` | `/api/auth/me` | Return current authenticated user | Yes | student, employer, admin | Yes (`require_role`) | Own user object | **PASS** |
| `POST` | `/api/auth/logout` | Stateless client sign-out | Optional | Any | Yes (no state change) | `user_id` only | **PASS** |
| `POST` | `/api/auth/forgot-password` | Request one-time password reset token | Public | Any | Partial (no rate limit; SMTP status message) | Returns `demo_reset_token` if `debug=True` & SMTP unset | **WARNING** |
| `POST` | `/api/auth/reset-password` | Consume reset token & update password hash | Public (token) | Any | Yes (SHA-256 + expiry) | No; no rate limit | **WARNING** |
| `POST` | `/api/auth/verify-email` | Verify email via one-time token | Public (token) | Any | Yes (SHA-256) | No | **PASS** |
| `POST` | `/api/auth/resend-verification` | Issue fresh verification token | Yes | student, employer, admin | Yes (`require_role`) | Always returns `demo_verification_token` | **WARNING** |

### 2.2 Demo & Health Routes (`backend/app/api/routes/demo_routes.py`)

| Method | Route | Purpose | Auth Required | Allowed Roles | Backend Enforced? | Sensitive Data | Status |
|---|---|---|---|---|---|---|---|
| `GET` | `/api/health` | Liveness + DB `SELECT 1` probe | Public | Any | Intentionally public | None | **PASS** |
| `GET` | `/api/demo/personas` | List demo personas for quick-fill | Public | Any | No auth; leaks ALL users including non-demo | User IDs, full names, org names | **WARNING** |

### 2.3 Student & Proof-of-Skill Routes (`backend/app/api/routes/student_routes.py`)

| Method | Route | Purpose | Auth Required | Allowed Roles | Backend Enforced? | Sensitive Data | Status |
|---|---|---|---|---|---|---|---|
| `POST` | `/api/students` | Legacy unauthenticated student creation | Should be removed/admin-only | None currently | **No** | Creates passwordless `User` + profile | **FAIL** |
| `GET` | `/api/students/{student_id}` | Get Student Skill Passport | **Should be Yes** | owner, employer (forwarded), admin | **No** | **Email, phone number, bio, skills, projects** | **FAIL** |
| `PUT` | `/api/students/{student_id}` | Update Student Skill Passport | Yes | owner, admin | Yes (`_assert_student_owner`) | Own profile | **PASS** |
| `POST` | `/api/students/{student_id}/skills` | Add/update student skill | Yes | owner, admin | Yes (`_assert_student_owner`) | Own skill | **PASS** |
| `PUT` | `/api/students/{student_id}/skills/{student_skill_id}` | Update skill proficiency | Yes | owner, admin | Yes (`_assert_student_owner`) | Own skill | **PASS** |
| `DELETE` | `/api/students/{student_id}/skills/{student_skill_id}` | Delete student skill | Yes | owner, admin | Yes (`_assert_student_owner`) | Own skill | **PASS** |
| `POST` | `/api/students/{student_id}/projects` | Add portfolio project | Yes | owner, admin | Yes (`_assert_student_owner`) | Own project | **PASS** |
| `DELETE` | `/api/students/{student_id}/projects/{project_id}` | Delete portfolio project | Yes | owner, admin | Yes (`_assert_student_owner`) | Own project | **PASS** |
| `GET` | `/api/students/{student_id}/earnings` | Student earnings & payment ledger | **Should be Yes** | owner, admin | **No (unauth bypass)** | **Paid/pending/escrow amounts & payment history** | **FAIL** |
| `GET` | `/api/skill-proofs` | List active assessments (answer keys omitted) | Public/Auth | Any | Omits `answer_key_json` | None | **PASS** |
| `GET` | `/api/students/{student_id}/skill-proofs` | Student assessment submissions | **Should be Yes** | owner, employer (forwarded), admin | **No** | Assessment scores & history | **FAIL** |
| `POST` | `/api/skill-proofs/{assessment_id}/submit` | Submit assessment attempt | Yes | student (self) | Yes (`require_role`) | Own result | **PASS** |

### 2.4 Employers, Gigs & Matching Routes (`backend/app/api/routes/marketplace_routes.py`)

| Method | Route | Purpose | Auth Required | Allowed Roles | Backend Enforced? | Sensitive Data | Status |
|---|---|---|---|---|---|---|---|
| `GET` | `/api/employers/{employer_id}` | Public employer card | Public | Any | Yes (omits private contact info) | Public org summary only | **PASS** |
| `GET` | `/api/employers/{employer_id}/gigs` | List employer's own gigs + applicant count | Yes | owner employer, admin | Yes (`require_role` + ownership + forwarded filter) | Own gigs | **PASS** |
| `PATCH` | `/api/employers/{employer_id}/verification` | Update employer verification status | Yes | admin | Yes (`require_role`) | Admin-only | **PASS** |
| `GET` | `/api/gigs` | Browse published active gigs | Public | Any | Filters hidden/suspended gigs; **but `student_id` query param lacks auth/ownership check** | Leaks `already_applied` & match score for any `student_id` | **FAIL** |
| `GET` | `/api/gigs/{gig_id}` | Gig detail | Public (published) / Privileged | Any | Blocks non-public gigs; **but `student_id` query param lacks ownership check** | Leaks `already_applied` & match score for any `student_id` | **FAIL** |
| `POST` | `/api/gigs` | Create new gig (enters Admin review) | Yes | employer | Yes (`require_role`) | Own gig | **PASS** |
| `PATCH` | `/api/gigs/{gig_id}` | Edit gig | Yes | owner employer, admin | Yes (`require_role` + ownership) | Own gig | **PASS** |
| `POST` | `/api/gigs/{gig_id}/report` | Report suspicious gig | Yes | student, employer, admin | Yes (`require_role`) | Creates report | **PASS** |
| `GET` | `/api/matching/recommendations/{student_id}` | Personalized AI gig ranking (MiniLM) | **Should be Yes** | owner student, admin | **No** | Personalized match profile + CPU-heavy inference | **FAIL** |
| `GET` | `/api/matching/explain/{student_id}/{gig_id}` | AI match breakdown | **Should be Yes** | owner student, employer (forwarded), admin | **No** | Student skill gaps & fit details | **FAIL** |

### 2.5 Workflow, Escrow, Payments, Dashboards & Admin Routes (`backend/app/api/routes/workflow_routes.py`)

| Method | Route | Purpose | Auth Required | Allowed Roles | Backend Enforced? | Sensitive Data | Status |
|---|---|---|---|---|---|---|---|
| `POST` | `/api/applications` | Submit student application | Yes | student (self) | Yes (`require_role` + owner + duplicate check) | Own application | **PASS** |
| `GET` | `/api/students/{student_id}/applications` | List student's applications | **Should be Yes** | owner student, admin | **No (unauth bypass)** | **Pitch notes, statuses, admin review notes** | **FAIL** |
| `GET` | `/api/gigs/{gig_id}/applicants` | List applicants for a gig | Yes | owner employer (forwarded only), admin | Yes (`require_role` + ownership + DB filter) | Scoped applicants | **PASS** |
| `GET` | `/api/applications/{application_id}/detail` | Detailed application view | **Should be Yes** | owner student, owner employer (forwarded only), admin | **No (unauth bypass)** | **Full student PII, pitch note, unscreened Admin-pending apps** | **FAIL** |
| `PATCH` | `/api/applications/{application_id}/status` | Update application status | Yes | owner employer (forwarded only), admin | Yes (`require_role` + FSM) | Scoped | **PASS** |
| `GET` | `/api/employers/{employer_id}/work-payments` | Employer work/escrow/payment list | Yes | owner employer, admin | Yes (`require_role` + ownership) | Scoped | **PASS** |
| `GET` | `/api/work-assignments/{work_id}` | Get work assignment | **Should be Yes** | owner student, owner employer, admin | **No** | Submission note, escrow, payment | **FAIL** |
| `PATCH` | `/api/work-assignments/{work_id}` | Transition work status | Yes | owner student (`submitted`), owner employer/admin (`completed`) | Missing `require_role` (returns `403` not `401` when unauth) | Scoped | **WARNING** |
| `GET` | `/api/escrow/{escrow_id}` | Get escrow record | **Should be Yes** | owner student, owner employer, admin | **No** | Financial state | **FAIL** |
| `PATCH` | `/api/escrow/{escrow_id}` | Release/refund simulated escrow | Yes | owner employer, admin (students blocked) | Yes (`require_role` + deliverable gate) | Scoped | **PASS** |
| `GET` | `/api/payments/{payment_id}` | Get payment record | **Should be Yes** | owner student, owner employer, admin | **No** | Financial state | **FAIL** |
| `PATCH` | `/api/payments/{payment_id}` | Update simulated payment status | Yes | owner employer, admin (students blocked) | Yes (`require_role` + escrow gate) | Scoped | **PASS** |
| `GET` | `/api/dashboard/student/{student_id}` | Student dashboard aggregate | **Should be Yes** | owner student, admin | **No** | **Full student PII, earnings, recent apps** | **FAIL** |
| `GET` | `/api/dashboard/employer/{employer_id}` | Employer dashboard aggregate | Yes | owner employer, admin | Yes (`require_role` + ownership + forwarded filter) | Scoped | **PASS** |
| `GET` | `/api/admin/reviews` | Admin gig moderation queue | Yes | admin | Yes (`require_role`) | Admin-only | **PASS** |
| `PATCH` | `/api/admin/gigs/{gig_id}` | Admin update gig review status | Yes | admin | Yes (`require_role`) | Admin-only | **PASS** |
| `GET` | `/api/admin/trust-summary` | Admin trust metrics | Yes | admin | Yes (`require_role`) | Admin-only | **PASS** |
| `GET` | `/api/admin/audit-logs` | Admin audit logs | Yes | admin | Yes (`require_role`) | Admin-only | **PASS** |
| `GET` | `/api/admin/users` | List all users | Yes | admin | Yes (`require_role`) | Admin-only | **PASS** |
| `PATCH` | `/api/admin/users/{user_id}/status` | Activate/deactivate user | Yes | admin | Yes (`require_role`), but uses untyped `payload: dict` | Admin-only | **WARNING** |

### 2.6 Managed Marketplace & Mediator Routes (`backend/app/api/routes/mediator_routes.py`)

| Method | Route | Purpose | Auth Required | Allowed Roles | Backend Enforced? | Sensitive Data | Status |
|---|---|---|---|---|---|---|---|
| `GET` | `/api/admin/overview` | Admin mediator KPIs | Yes | admin | Yes (`require_role`) | Admin-only | **PASS** |
| `GET` | `/api/employers/{employer_id}/profile` | Private employer profile | Yes | owner employer, admin | Yes (`require_role` + ownership) | Private contact info | **PASS** |
| `PUT` | `/api/employers/{employer_id}/profile` | Update private employer profile | Yes | owner employer, admin | Yes (`require_role` + ownership) | Private contact info | **PASS** |
| `GET` | `/api/admin/employers` | List all employers (private) | Yes | admin | Yes (`require_role`) | Admin-only | **PASS** |
| `GET` | `/api/admin/employers/{employer_id}` | Employer detail + history | Yes | admin | Yes (`require_role`) | Admin-only | **PASS** |
| `PATCH` | `/api/admin/employers/{employer_id}/verify` | Verify/reject/suspend employer | Yes | admin | Yes (`require_role`) | Admin-only | **PASS** |
| `PATCH` | `/api/admin/gigs/{gig_id}/decision` | Approve/reject/hide/suspend gig | Yes | admin | Yes (`require_role`) | Admin-only | **PASS** |
| `GET` | `/api/admin/applications` | Admin screening queue | Yes | admin | Yes (`require_role`) | Admin-only | **PASS** |
| `PATCH` | `/api/admin/applications/{application_id}/screen` | Admin shortlist/reject application | Yes | admin | Yes (`require_role`) | Admin-only | **PASS** |
| `POST` | `/api/work-assignments/{work_id}/submissions` | Submit structured deliverable | Yes | owner student | Yes (`require_role` + ownership) | Own submission | **PASS** |
| `GET` | `/api/admin/deliverables` | Admin deliverable queue | Yes | admin | Yes (`require_role`) | Admin-only | **PASS** |
| `PATCH` | `/api/admin/deliverables/{submission_id}/screen` | Admin screen/forward deliverable | Yes | admin | Yes (`require_role`) | Admin-only | **PASS** |
| `GET` | `/api/employers/{employer_id}/deliverables` | Employer forwarded deliverables | Yes | owner employer, admin | Yes (`require_role` + ownership + forwarded filter) | Scoped | **PASS** |
| `PATCH` | `/api/deliverables/{submission_id}/employer-review` | Employer approve/reject/revise | Yes | owner employer (forwarded only) | Yes (`require_role` + ownership + forwarded check) | Scoped | **PASS** |
| `GET` | `/api/threads` | List Admin–Employer threads | Yes | admin, owner employer | Yes (`require_role` + ownership) | Scoped | **PASS** |
| `POST` | `/api/threads` | Create thread | Yes | admin, owner employer | Yes (`require_role` + ownership) | Scoped | **PASS** |
| `POST` | `/api/threads/{thread_id}/messages` | Reply to thread | Yes | admin, owner employer | Yes (`require_role` + ownership) | Scoped | **PASS** |
| `GET` | `/api/notifications` | List own notifications | Yes | student, employer, admin | Yes (`user_id == actor.user_id`) | Own only | **PASS** |
| `PATCH` | `/api/notifications/{notification_id}/read` | Mark notification read | Yes | owner | Yes (`user_id == actor.user_id`) | Own only | **PASS** |
| `POST` | `/api/notifications/read-all` | Mark all notifications read | Yes | owner | Yes (`user_id == actor.user_id`) | Own only | **PASS** |
| `GET` | `/api/nav/badges` | Role-scoped pending counts | Yes | student, employer, admin | Yes (`require_role` + scoped) | Role-scoped | **PASS** |
| `GET` | `/api/history/{entity_type}/{entity_id}` | Status change history | Yes | **Should verify entity ownership** | **No (IDOR/BOLA)** | **Leaks screening reasons for any record ID** | **FAIL** |

### 2.7 Deliverable Specs & File Routes (`backend/app/api/routes/deliverable_routes.py`)

| Method | Route | Purpose | Auth Required | Allowed Roles | Backend Enforced? | Sensitive Data | Status |
|---|---|---|---|---|---|---|---|
| `GET` | `/api/gigs/{gig_id}/deliverable-specs` | List gig deliverable specs | Public (if published) | Any | Does not hide specs of suspended/draft/rejected gigs | Minor metadata leakage | **WARNING** |
| `POST` | `/api/gigs/{gig_id}/deliverable-specs` | Replace deliverable specs | Yes | owner employer, admin | Yes (`require_role` + ownership + app lock) | Scoped | **PASS** |
| `POST` | `/api/deliverables/upload` | Upload base64 deliverable file | Yes | student (owner), admin | Yes (whitelist, magic bytes, 50 MB cap, UUID filename) | Stored privately | **PASS** |
| `GET` | `/api/deliverables/files/{file_id}` | Download/preview deliverable file | Yes | owner student, forwarded employer, admin | Yes (`require_role` + forwarded gate + `nosniff`) | Add `.resolve().is_relative_to()` check | **PASS** |
| `GET` | `/api/work-assignments/{work_id}/submissions` | Submission history | Yes | owner student, forwarded employer, admin | Yes (`require_role` + ownership + forwarded filter) | Scoped | **PASS** |

---

## 3. Public vs. Protected Classification

- **Intentionally Public (verified safe):** `/api/health`, `/api/auth/login`, `/api/auth/register`, `/api/auth/forgot-password`, `/api/auth/reset-password`, `/api/auth/verify-email`, `/api/employers/{employer_id}` (public summary), `/api/gigs` (without `student_id`), `/api/gigs/{gig_id}` (without `student_id`, published only), `/api/skill-proofs` (answer keys omitted).
- **Unintentionally Exposed (MUST FIX):** `POST /api/students`, `GET /api/students/{id}`, `GET /api/students/{id}/earnings`, `GET /api/students/{id}/applications`, `GET /api/students/{id}/skill-proofs`, `GET /api/applications/{id}/detail`, `GET /api/work-assignments/{id}`, `GET /api/escrow/{id}`, `GET /api/payments/{id}`, `GET /api/dashboard/student/{id}`, `GET /api/matching/recommendations/{id}`, `GET /api/matching/explain/{id}/{id}`.
- **Dev-Only Exposure (`WARNING`):** `/api/demo/personas`, `/docs`, `/openapi.json`.

---

## 4. Authentication Implementation Assessment

| Control | Status | Details |
|---|---|---|
| Password hashing (`scrypt` + unique 16-byte salt) | **PASS** | `backend/app/core/security.py:41-59` |
| HS256 JWT signature + `exp` check | **PASS** | `backend/app/core/security.py:87-125` (`hmac.compare_digest`) |
| One-time token hashing (SHA-256) | **PASS** | `backend/app/core/security.py:65-72` |
| Admin self-registration blocked | **PASS** | `auth_routes.py:46` (`pattern="^(student|employer)$"`) |
| Token revocation / server-side logout | **WARNING** | Stateless JWT; valid for up to 120 min after logout |
| Hardcoded fallback JWT secret | **WARNING** | `config.py:34` has a static default string for dev; should fail fast if `app_env == "production"` |
| Brute-force / login / reset rate limiting | **FAIL** | Zero rate limiting on `/api/auth/login`, `/register`, `/forgot-password`, `/reset-password` |
| `demo_verification_token` returned unconditionally | **WARNING** | `auth_routes.py:164,316` return raw token even if `debug=False` when SMTP isn't configured |
| `localStorage` JWT storage | **WARNING** | Susceptible to XSS if an XSS flaw existed; mitigated by React escaping & CSP/headers |

---

## 5. Authorization & RBAC Assessment

- **Admin routes (`/api/admin/*`)**: All enforce `require_role(actor, "admin")` (**PASS**).
- **Employer dashboard & applicant lists**: Enforce `require_role(actor, "employer", "admin")`, employer ownership, and DB-level `forwarded_to_employer_at.isnot(None)` (**PASS**).
- **Escrow/Payment writes**: Students explicitly blocked (`403`) in both routes and service layer (**PASS**).
- **Confirmed Authorization Failures (`FAIL`):**
  1. **Unauthenticated read bypass** on 11 `GET` endpoints (see Section 7).
  2. **Legacy unauthenticated write** on `POST /api/students` (`201 Created`).
  3. **Cross-user IDOR** on `GET /api/history/{entity_type}/{entity_id}` (`200 OK` for unrelated student).
  4. **Query-parameter IDOR** on `GET /api/gigs?student_id=X` and `GET /api/gigs/{id}?student_id=X`.

---

## 6. OWASP API Security Top 10 Assessment

| Risk | Status | Findings |
|---|---|---|
| **API1: Broken Object Level Authorization (BOLA/IDOR)** | **FAIL** | `GET /history/{entity_type}/{entity_id}`, `GET /gigs?student_id=`, `GET /students/*`, `GET /applications/*/detail`, `GET /work-assignments/*`, `GET /escrow/*`, `GET /payments/*`, `GET /dashboard/student/*`, `GET /matching/*` |
| **API2: Broken Authentication** | **WARNING** | Strong `scrypt` + HS256, but missing rate limiting, stateless logout, dev fallback `jwt_secret_key`, unconditional `demo_verification_token` |
| **API3: Broken Object Property Level Authorization (BOPLA)** | **WARNING** | `PATCH /admin/users/{user_id}/status` uses untyped `payload: dict` |
| **API4: Unrestricted Resource Consumption** | **FAIL** | No rate limiting on auth routes or CPU-intensive MiniLM `/matching/*` endpoints |
| **API5: Broken Function Level Authorization (BFLA)** | **PASS** | Admin and employer mutation endpoints enforce role checks |
| **API6: Unrestricted Access to Sensitive Business Flows** | **PASS** | Admin mediation & deliverable gates enforced in service layer |
| **API7: Server-Side Request Forgery (SSRF)** | **PASS** | Backend does not fetch user-supplied URLs |
| **API8: Security Misconfiguration** | **FAIL** | Missing global security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`); `/docs` & `/openapi.json` always enabled; HTML email template injection (unescaped `full_name` / links) |
| **API9: Improper Inventory Management** | **FAIL** | Legacy unauthenticated `POST /api/students` remains mounted |
| **API10: Unsafe Consumption of APIs** | **PASS** | No third-party API consumption besides optional SMTP |

**Additional Checks:**
- **SQL Injection:** **PASS** — Parameterized SQLAlchemy ORM queries throughout.
- **CORS:** **PASS** — Explicit `allow_origins` list, `allow_credentials=False`.
- **File Uploads:** **PASS** — Extension whitelist, magic-byte check, 50 MB cap, UUID storage name, authenticated download with `X-Content-Type-Options: nosniff`.
- **HTML Injection (Email):** **FAIL** — `backend/app/services/email_service.py` interpolates `full_name`, `reset_link`, and `verify_link` directly into HTML without `html.escape()`.
- **Error Handling:** **PASS** — `unhandled_error_handler` returns generic 500 JSON without stack traces.

---

## 7. Vulnerabilities Identified (Severity Ranked)

| ID | Severity | Status | Affected Endpoint / File | Evidence |
|---|---|---|---|---|
| **SEC-01** | **Critical** | **FAIL** | `GET /api/applications/{id}/detail` (`workflow_routes.py:211-237`) | Returns `200` unauthenticated — leaks student PII, pitch notes, and unscreened Admin-pending applications. |
| **SEC-02** | **Critical** | **FAIL** | `POST /api/students` (`student_routes.py:55-84`) | Returns `201` unauthenticated — allows arbitrary account/profile creation bypassing `/auth/register`. |
| **SEC-03** | **High** | **FAIL** | `GET /api/students/{id}`, `/earnings`, `/applications`, `/skill-proofs`, `GET /api/dashboard/student/{id}` | All return `200` unauthenticated (exposes email, phone number, earnings, payment history, applications). |
| **SEC-04** | **High** | **FAIL** | `GET /api/work-assignments/{id}`, `GET /api/escrow/{id}`, `GET /api/payments/{id}` | All return `200` unauthenticated (no auth or ownership checks). |
| **SEC-05** | **High** | **FAIL** | `GET /api/history/{entity_type}/{entity_id}` (`mediator_routes.py:1278-1302`) | Cross-user IDOR: Student Bob gets `200` reading Student Alice's application screening history. |
| **SEC-06** | **High** | **FAIL** | `GET /api/matching/recommendations/{id}`, `GET /api/matching/explain/{id}/{gid}` | Return `200` unauthenticated; expose student skill gaps & trigger unthrottled MiniLM inference. |
| **SEC-07** | **Medium** | **FAIL** | `GET /api/gigs?student_id=`, `GET /api/gigs/{id}?student_id=` (`marketplace_routes.py:120-233`) | Arbitrary `student_id` leaks `already_applied` and personalized match scores for any student. |
| **SEC-08** | **Medium** | **FAIL** | Global middleware (`main.py`) | Zero security response headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`) on API responses. |
| **SEC-09** | **Medium** | **FAIL** | `auth_routes.py` (`/login`, `/register`, `/forgot-password`, `/reset-password`) | No rate limiting against brute-force or email spam. |
| **SEC-10** | **Medium** | **FAIL** | `email_service.py:64,70,77,98,100` | Unescaped HTML interpolation of `full_name` and URLs in SMTP emails. |
| **SEC-11** | **Medium** | **WARNING** | `workflow_routes.py:320` (`PATCH /api/work-assignments/{id}`) | Missing `require_role` → returns `403` instead of `401` when unauthenticated. |
| **SEC-12** | **Medium** | **WARNING** | `workflow_routes.py:688` (`PATCH /api/admin/users/{id}/status`) | Accepts untyped `payload: dict` instead of Pydantic schema. |
| **SEC-13** | **Medium** | **WARNING** | `config.py:34` & `auth_routes.py:164,316` | Static dev JWT secret fallback (no production guard) & unconditional `demo_verification_token` return when SMTP unset. |
| **SEC-14** | **Low** | **WARNING** | `demo_routes.py:23`, `deliverable_routes.py:115,293`, `main.py:28` | `/demo/personas` lists non-demo users; `/gigs/{id}/deliverable-specs` doesn't gate unpublished gigs; `/docs` always on; missing `is_relative_to()` path guard on file download. |

---

## 8. Baseline Security Probe Results (Pre-Remediation)

Executed via `C:/Users/DELL/.gemini/antigravity/brain/b1923231-663b-4898-9fde-a4bd28b72adf/scratch/security_probe.py` against an isolated in-memory SQLite database:

```text
UNAUTH GET /api/students/1                    -> 200 | sec_headers={}
UNAUTH GET /api/students/1/earnings           -> 200 | sec_headers={}
UNAUTH GET /api/students/1/applications       -> 200 | sec_headers={}
UNAUTH GET /api/students/1/skill-proofs       -> 200 | sec_headers={}
UNAUTH GET /api/applications/1/detail         -> 200 | sec_headers={}
UNAUTH GET /api/work-assignments/1            -> 200 | sec_headers={}
UNAUTH GET /api/escrow/1                      -> 200 | sec_headers={}
UNAUTH GET /api/payments/1                    -> 200 | sec_headers={}
UNAUTH GET /api/dashboard/student/1           -> 200 | sec_headers={}
UNAUTH GET /api/matching/recommendations/1    -> 200 | sec_headers={}
UNAUTH GET /api/matching/explain/1/1          -> 200 | sec_headers={}
UNAUTH PATCH /api/work-assignments/1          -> 403 | sec_headers={}
UNAUTH POST /api/students                     -> 201 | sec_headers={}
UNAUTH GET /api/demo/personas                 -> 200 | sec_headers={}
IDOR Bob GET /api/history/application/1       -> 200 | sec_headers={}
UNAUTH GET /api/admin/users (control)         -> 401 | sec_headers={}
ADMIN GET /api/admin/users (control)          -> 200 | sec_headers={}
UNAUTH GET /openapi.json                      -> 200 | sec_headers={}
UNAUTH GET /docs                              -> 200 | sec_headers={}
```

---

## 9. Post-Remediation Verification (Before vs. After)

| ID | Check | Before | After | Status |
|---|---|---:|---:|---|
| **SEC-01** | `GET /api/applications/{id}/detail` (unauth / unforwarded employer) | `200` | `401` / `403` | **PASS** |
| **SEC-02** | `POST /api/students` (unauth) | `201` | `401` (admin-only) | **PASS** |
| **SEC-03** | `GET /api/students/{id}`, `/earnings`, `/applications`, `/skill-proofs`, `/dashboard/student/{id}` (unauth / IDOR) | `200` | `401` / `403` | **PASS** |
| **SEC-04** | `GET /api/work-assignments/{id}`, `/escrow/{id}`, `/payments/{id}` (unauth / IDOR) | `200` | `401` / `403` | **PASS** |
| **SEC-05** | `GET /api/history/application/{id}` (unrelated student / unforwarded employer) | `200` | `403` | **PASS** |
| **SEC-06** | `GET /api/matching/recommendations/{id}`, `/explain/{id}/{gid}` (unauth) | `200` | `401` | **PASS** |
| **SEC-07** | `GET /api/gigs?student_id=`, `/gigs/{id}?student_id=` (unauth / IDOR) | `200` | `401` / `403` | **PASS** |
| **SEC-08** | Security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`) | `{}` | Present on all responses | **PASS** |
| **SEC-09** | Rate limiting on `/api/auth/login`, `/register`, `/forgot-password`, `/reset-password` | Unlimited | `429` after threshold | **PASS** |
| **SEC-10** | HTML escaping in `email_service.py` | Unescaped | `html.escape(..., quote=True)` | **PASS** |
| **SEC-11** | `PATCH /api/work-assignments/{id}` (unauth) | `403` | `401` | **PASS** |
| **SEC-12** | `PATCH /api/admin/users/{id}/status` invalid payload | Untyped `dict` | `422` (Pydantic model) | **PASS** |
| **SEC-13** | Production JWT secret guard & `demo_verification_token` gated on `debug` | Missing | Enforced | **PASS** |
| **SEC-14** | `/demo/personas` filtered to `is_demo=True`; unpublished deliverable specs hidden; `/docs` tied to `debug`; `is_relative_to()` path guard | Partial | Enforced | **PASS** |

**Executed Verification Commands:**
- `python -m pytest backend\tests\ -v` → **`17 passed, 3 warnings in 43.68s`**
- `npm.cmd --prefix frontend run build` → **`0` errors (`dist/` built in `23.68s`)**

---

## 10. Remaining Production Recommendations (Beyond Hackathon Scope)

- Move JWTs to `HttpOnly; Secure; SameSite=Lax` cookies or add a short-lived access token + refresh token rotation table for server-side revocation.
- Replace in-memory rate limiting with Redis/gateway rate limiting when scaling beyond a single Uvicorn worker.
- Run behind HTTPS with HSTS (`Strict-Transport-Security`) at the reverse proxy.
- Use a secrets manager for `JWT_SECRET_KEY`, `DATABASE_URL`, and SMTP credentials.
