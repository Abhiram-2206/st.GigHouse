# Test Strategy & Verification Report — st.GigHouse

**Document Phase:** SDLC Phase 5 — Test Engineering  
**Strict Honesty Policy:** Only executed checks are marked `PASS`. Live MySQL 8.x runtime and interactive browser Playwright checks are explicitly marked `PENDING`.

---

## 1. Executed Automated Checks

| Test Suite / Check | Command Executed | Result | Measured Details |
| --- | --- | --- | --- |
| **Frontend TypeScript + Vite Build** | `npm.cmd --prefix frontend run build` | **PASS** | `tsc -b && vite build` — **0 errors**, `2076 modules transformed`, built in **`23.68s`** (`dist/assets/index-DfIzN6XC.js` 804.90 kB, CSS 26.58 kB) |
| **Backend Compile Check** | `python -m compileall -q backend\app backend\seed.py` | **PASS** | Exit code `0`; zero syntax errors |
| **AI Matching & Trust Rules (Pytest)** | `backend\tests\test_ai_and_trust.py` | **PASS** | **6 / 6 passed** (synonym normalization, bounds/determinism/ranking, cold-start empty profile, weight-sum validation, upfront-fee/unsafe-payment risk flags, clean beginner gig) |
| **Auth & Security Unit Suite (Pytest)** | `backend\tests\test_auth_security.py` | **PASS** | **4 / 4 passed** (`scrypt` salted hash uniqueness/verify, HS256 JWT round-trip & tamper rejection, SHA-256 one-time token hashing, `require_role` `401`/`403`) |
| **End-to-End FastAPI Integration Suite** | `backend\tests\test_api_integration.py` | **PASS** | **1 / 1 passed** (admin self-register `422`, student/employer register, email verify, wrong password `401`, Proof-of-Skill `answer_key_json` hidden, **live `all-MiniLM-L6-v2` matching**, Admin-mediated application/deliverable gates, magic-byte file upload, messaging, notifications, ₹500 dynamic milestone, forgot/reset password, suspended employer hides gigs, audit logs) |
| **API Security Audit Regression Suite** | `backend\tests\test_api_security_audit.py` | **PASS** | **5 / 5 passed** (unauth `401` on 14 GETs + legacy `POST /api/students` + `PATCH /api/work-assignments/{id}`, cross-user IDOR `403`, unforwarded employer `403` vs forwarded `200`, security headers, `is_demo=True` personas filter, typed `422` validation, login rate limit `429`, email HTML escaping, production `JWT_SECRET_KEY` guard) |
| **Dynamic ₹500 Milestone Unit Test** | `backend\tests\test_milestones.py` | **PASS** | **1 / 1 passed** |
| **Full Suite Summary** | `python -m pytest backend\tests\ -v` | **PASS** | **`17 passed, 3 warnings in 43.68s`** |
| **Ruff Linter** | `python -m ruff check backend\app backend\seed.py backend\tests --statistics` | **PASS (style only)** | Previously verified `0` logic/import/syntax errors; `16` minor `E501` style warnings |
| **Red Theme Consistency Check** | `Select-String "indigo-|#4F46E5"` in `frontend/src` | **PASS** | **`0` hits** |

---

## 2. Defect Found & Fixed During Testing

| Bug ID | Severity | Description | Root Cause | Resolution |
| --- | --- | --- | --- | --- |
| **BUG-001** | **Critical** | `PATCH /api/escrow/{id}` and `PATCH /api/payments/{id}` raised `AttributeError: 'EscrowRecord' object has no attribute 'employer'` when invoked by an employer. | Missing `employer = relationship()` on `EscrowRecord` ORM model in `entities.py`. | Added `employer: Mapped[Employer] = relationship()` to `EscrowRecord` and re-ran full Pytest suite (**11/11 PASS**). |

---

## 3. Checks Pending Local Interactive Execution

| Check | Why Pending | How to Run Locally |
| --- | --- | --- |
| **Live MySQL 8.x Seed & API Run** | Sandbox cannot authenticate against local MySQL Server 8.0 service | `cd backend && python seed.py --reset && python -m uvicorn app.main:app --reload --port 8000` |
| **Interactive Browser / Responsive Walkthrough** | Requires both live servers running on `localhost:5173` & `:8000` | Open `http://localhost:5173`, test **Light/Dark toggle**, Login/Register, and complete the 11-step ₹500 journey |
| **Optional: Fix `E501` Line Lengths** | Minor cosmetic Ruff formatting (`16` warnings) | `python -m ruff format backend\app` |
