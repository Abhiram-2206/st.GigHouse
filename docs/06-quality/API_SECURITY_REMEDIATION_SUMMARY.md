# st.GigHouse — API Security Remediation Summary

**Date:** 2026-12-20  
**Related Audit Report:** `API_SECURITY_AUDIT_REPORT.md`  
**Database / Environment Impact:** Zero destructive DB changes, zero schema changes, `backend/.env` untouched. Existing auth architecture (`scrypt` + HS256 JWT), endpoints, and frontend-backend integration preserved.

---

## 1. Files Modified

| File | Security Changes Applied |
|---|---|
| `backend/app/core/config.py` | Added fail-fast validation rejecting default `dev-only-*` `JWT_SECRET_KEY` when `app_env == "production"` (**SEC-13**). |
| `backend/app/core/security.py` | Added thread-safe in-memory sliding-window rate limiter (`check_rate_limit`, `reset_rate_limits`) returning `429 RATE_LIMITED` (**SEC-09**). |
| `backend/app/main.py` | Added global HTTP security headers middleware (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy`); gated `/docs`, `/redoc`, and `/openapi.json` on `settings.debug` (**SEC-08**, **SEC-14**). |
| `backend/app/services/email_service.py` | Escaped `full_name`, `reset_link`, and `verify_link` with `html.escape(..., quote=True)` in both password reset and email verification HTML templates (**SEC-10**). |
| `backend/app/api/routes/auth_routes.py` | Applied rate limiting to `/register` (10/min), `/login` (15/min), `/forgot-password` (6/min), and `/reset-password` (10/min); gated `demo_verification_token` on `settings.debug` (**SEC-09**, **SEC-13**). |
| `backend/app/api/routes/demo_routes.py` | Filtered `GET /api/demo/personas` strictly to `User.is_demo.is_(True)` so non-demo registered users are never listed (**SEC-14**). |
| `backend/app/api/routes/student_routes.py` | Locked `POST /api/students` to `admin`; added `_assert_student_read_access` (owner student, admin, or employer with Admin-forwarded application) to `GET /students/{id}` and `/students/{id}/skill-proofs`; enforced `_assert_student_owner` on `GET /students/{id}/earnings` (**SEC-02**, **SEC-03**). |
| `backend/app/api/routes/marketplace_routes.py` | Enforced auth + ownership on `student_id` query param in `GET /gigs` and `GET /gigs/{id}`; enforced auth + ownership/forwarded checks on `GET /matching/recommendations/{id}` and `GET /matching/explain/{id}/{gid}` (**SEC-06**, **SEC-07**). |
| `backend/app/api/routes/workflow_routes.py` | Enforced `require_role` + ownership/forwarded checks on `GET /students/{id}/applications`, `GET /applications/{id}/detail`, `GET /work-assignments/{id}`, `PATCH /work-assignments/{id}`, `GET /escrow/{id}`, `GET /payments/{id}`, and `GET /dashboard/student/{id}`; replaced untyped `payload: dict` on `PATCH /admin/users/{id}/status` with `AdminUserStatusUpdateRequest` Pydantic model (**SEC-01**, **SEC-03**, **SEC-04**, **SEC-11**, **SEC-12**). |
| `backend/app/api/routes/mediator_routes.py` | Added entity-level ownership checks for `application`, `gig`, `employer`, `deliverable`, and `work_assignment` (and restricted unknown entity types to `admin`) on `GET /history/{entity_type}/{entity_id}` (**SEC-05**). |
| `backend/app/api/routes/deliverable_routes.py` | Restricted `GET /gigs/{gig_id}/deliverable-specs` for unpublished/suspended/rejected/hidden gigs to owner employer/admin; added `file_path.resolve().is_relative_to(UPLOAD_ROOT.resolve())` guard on file download (**SEC-14**). |
| `backend/tests/test_api_integration.py` | Updated the `GET /api/matching/explain/{st_id}/{gig_id}` call to pass the authenticated student Bearer token. |

## 2. New Test File Created

- `backend/tests/test_api_security_audit.py` — 5 automated security test functions covering:
  - Unauthenticated `401` rejection across all 14 protected `GET` routes, legacy `POST /api/students`, and `PATCH /api/work-assignments/{id}`.
  - Cross-user IDOR `403` rejection for unrelated students and unforwarded employers, plus positive `200` verification once Admin forwards.
  - Global security headers (`nosniff`, `DENY`, `strict-origin-when-cross-origin`), `is_demo=True` filtering on `/api/demo/personas`, and typed `422` validation on `PATCH /api/admin/users/{id}/status`.
  - Sliding-window rate limiting (`15 × 401`, then `429`) on `/api/auth/login`.
  - HTML escaping (`<script>` escaped) in password reset emails and `ValueError` guard on default `JWT_SECRET_KEY` when `app_env="production"`.

## 3. Verification Results

- **Backend tests:** `python -m pytest backend\tests\ -v` → **`17 passed, 3 warnings in 43.68s`**
- **Frontend build:** `npm.cmd --prefix frontend run build` → **`0` errors** (`2076 modules transformed`, built in `23.68s`)

## 4. Remaining Risks & Production Recommendations

- **Stateless JWT logout:** Tokens remain valid until expiry (default 120 min) unless a server-side denylist/refresh-token rotation table is added.
- **In-memory rate limiting:** Scoped to a single Uvicorn process; use Redis or API gateway rate limiting for multi-worker deployments.
- **Browser token storage:** JWTs are stored in `localStorage`; migrating to `HttpOnly; Secure; SameSite=Lax` cookies with CSRF protection further hardens against XSS in production.
- **Transport security:** Deploy behind HTTPS with HSTS (`Strict-Transport-Security`) at the reverse proxy.
