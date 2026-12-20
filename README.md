# st.GigHouse

**AI-Powered Student Earning Ecosystem & Managed Micro-Gig Marketplace**

> *Your skills deserve an opportunity. Turn what you know into what you earn.*

**st.GigHouse** transforms student gig discovery into a trusted, Admin-mediated earning ecosystem designed to help first-year students with zero prior work experience discover legitimate beginner-friendly gigs, prove their abilities, and track their journey toward their first **₹500** — and every ₹500 milestone after that.

> **Prototype Disclaimer:** All demo accounts, employer verifications, Proof-of-Skill assessments, escrow records, and payment statuses are **simulated** for hackathon demonstration. No real money, UPI PINs, OTPs, or banking credentials are collected or processed.

---

## Key Features

- **Role-Based Authentication & Security:** Salted `scrypt` password hashing, HS256 JWT bearer auth, one-time SHA-256 email verification & password reset tokens (optional Gmail SMTP), server-side RBAC (`student`, `employer`, `admin`), ownership/IDOR checks, sliding-window rate limiting, HTTP security headers, and HTML-escaped email templates.
- **Student Skill Passport & Proof-of-Skill:** Manage self-reported vs. assessed skills, academic projects, availability, and `+91`/international phone validation. Pass microtask assessments to earn `Assessed (Demo)` badges (`answer_key_json` never exposed).
- **Explainable Hybrid AI Gig Matching (`0–100`):** Combines `sentence-transformers/all-MiniLM-L6-v2` semantic similarity with structured skill coverage, availability compatibility, and experience compatibility using configurable weights (`0.40 / 0.30 / 0.15 / 0.15`), displaying matched/missing skills and transparent disclaimers (never labeled as hiring probability).
- **Admin-Mediated Managed Marketplace:**
  - **Employer Verification:** Separate email verification and organization verification (`unverified`, `pending_review`, `additional_info_required`, `verified`, `rejected`, `suspended`). Suspended/rejected employers' gigs are automatically hidden from students.
  - **Gig Approval Lifecycle:** Employers submit gigs for Admin review (`draft → submitted_for_review → approved/published`); only approved, published gigs appear in the marketplace.
  - **Application Screening:** Student applications go to **Admin first**. Employers only see applications explicitly shortlisted and forwarded by Admin (enforced at the database query level and FSM service layer).
  - **Structured Deliverable Workflow:** Supports base64 JSON file uploads (extension whitelist, magic-byte validation, 50 MB hard cap, UUID private storage, authenticated `FileResponse`) and validated HTTP/HTTPS external links. Work completion & simulated escrow release are gated on **both** Admin screening and Employer approval.
- **Dynamic ₹500 Earning Milestones:** Strictly-increasing milestone progress calculated from **actual paid earnings only** (₹0→₹500, ₹500→₹1,000, ₹1,000→₹1,500, etc.).
- **Global Notifications & Admin–Employer Inbox:** Real-time polling notification bell, sidebar pending-work badges, status history timelines, and internal Admin↔Employer message threads.
- **Coordinated Light & Dark Themes:** Energetic red brand identity with accessible Light (white/red) and Dark (near-black/charcoal/red) themes.

---

## Tech Stack

| Layer | Technologies |
|---|---|
| **Frontend** | React, TypeScript, Vite, Tailwind CSS, Lucide React, React Router, TanStack Query, React Hook Form, Zod, Recharts |
| **Backend** | Python 3.13, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, PyMySQL |
| **Database** | MySQL 8.x (`InnoDB`, `utf8mb4`) |
| **AI / ML** | `sentence-transformers/all-MiniLM-L6-v2`, Scikit-learn, NumPy (TF-IDF isolated as baseline) |
| **Testing & Quality** | Pytest, FastAPI TestClient, Ruff, TypeScript (`tsc -b`), Vite |

---

## Repository Structure

```text
st.hackathon/
├── backend/
│   ├── app/
│   │   ├── ai/                  # Synonyms, MiniLM semantic scorer, hybrid matcher
│   │   ├── api/routes/          # 7 FastAPI routers (auth, demo, student, marketplace, workflow, mediator, deliverables)
│   │   ├── core/                # Config, DB session, error handlers, JWT/scrypt/rate-limit security
│   │   ├── models/              # SQLAlchemy ORM entities
│   │   ├── schemas/             # Pydantic DTOs
│   │   ├── services/            # Audit, email, mappers, mediator helpers, FSM workflow
│   │   └── trust/               # Explainable gig trust/risk indicator rules
│   ├── alembic/                 # Database migration setup
│   ├── tests/                   # 17 automated tests (AI, Auth, E2E, Milestones, Security Audit)
│   ├── .env.example             # Safe environment variable template
│   ├── requirements.txt
│   └── seed.py                  # Demo seed & non-destructive schema sync (--reset / --sync-schema)
├── frontend/
│   ├── src/
│   │   ├── api/                 # Fetch client, types, TanStack Query hooks
│   │   ├── components/          # Shared UI primitives, AppShell, NotificationBell, MilestoneCard, DeliverableViewer
│   │   ├── context/             # AuthContext & ThemeContext
│   │   └── pages/               # Landing, Auth, Student, Employer, Admin & Mediator views
│   └── package.json
├── docs/                        # Complete SDLC documentation (Phases 01–06)
├── API_SECURITY_AUDIT_REPORT.md
├── API_SECURITY_REMEDIATION_SUMMARY.md
└── README.md
```

---

## Quick Start (Local Development — Windows / PowerShell)

### 1. Prerequisites
- Python **3.11+** (tested on `3.13.2`)
- Node.js **18+** (tested on `v24.14.1` — use `npm.cmd` on Windows PowerShell if `npm.ps1` is blocked)
- MySQL Server **8.x**

### 2. Create the MySQL Database
```sql
CREATE DATABASE IF NOT EXISTS stgighouse
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;
```

### 3. Configure & Start the Backend
```powershell
cd backend
Copy-Item .env.example .env
# Edit backend/.env with your MySQL credentials, a strong JWT_SECRET_KEY, and optional Gmail SMTP App Password.
# If your MySQL password contains '@', URL-encode it as '%40'. Never commit backend/.env!

python -m pip install -r requirements.txt
python seed.py --reset
python -m uvicorn app.main:app --reload --port 8000
```
- Health check: `http://localhost:8000/api/health`
- Interactive OpenAPI docs (when `DEBUG=true`): `http://localhost:8000/docs`

### 4. Configure & Start the Frontend
Open a second terminal:
```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```
- App URL: `http://localhost:5173`

> **Offline AI Model Tip:** After `sentence-transformers/all-MiniLM-L6-v2` downloads on first run, set `HF_HUB_OFFLINE=1` in `backend/.env` for fast offline demos.

---

## Environment Variables (`backend/.env`)

See `backend/.env.example` for the full template. Key settings:

| Variable | Purpose |
|---|---|
| `APP_ENV` | `development` or `production` (production rejects default `dev-only-*` JWT secret) |
| `DEBUG` | Enables `/docs`, `/redoc`, `/openapi.json`, and local demo token fallbacks when `true` |
| `DATABASE_URL` | `mysql+pymysql://USER:PASS@127.0.0.1:3306/stgighouse?charset=utf8mb4` |
| `JWT_SECRET_KEY` | Strong random signing secret (override before deploying!) |
| `CORS_ORIGINS` | Comma-separated allowed frontend origins |
| `FRONTEND_URL` | Base URL for verification & password-reset links |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD` | Optional Gmail SMTP STARTTLS credentials (App Password) |
| `MATCH_WEIGHT_*` | Configurable matching weights (must sum to `1.0`) |

---

## Verification & Tests

```powershell
# Backend automated test suite (AI, Auth, E2E, Milestones, Security Audit)
python -m pytest backend\tests\ -v

# Frontend TypeScript check & production build
npm.cmd --prefix frontend run build
```

Latest verified results (2026-12-20):
- `pytest backend\tests\ -v`: **`17 passed, 3 warnings in 43.68s`**
- `npm.cmd --prefix frontend run build`: **`0` errors** (`2076 modules transformed`, built in `23.68s`)

---

## Security & GitHub Deployment Notes

- **Never commit:** `backend/.env`, `backend/uploads/`, `node_modules/`, `frontend/dist/`, or local database dumps.
- **API Security Audit:** All endpoints were audited and remediated (`SEC-01`–`SEC-14`). See [API_SECURITY_AUDIT_REPORT.md](API_SECURITY_AUDIT_REPORT.md) and [API_SECURITY_REMEDIATION_SUMMARY.md](API_SECURITY_REMEDIATION_SUMMARY.md).
- **Before Production Hosting:** Set `APP_ENV=production`, `DEBUG=false`, a strong random `JWT_SECRET_KEY`, restrict `CORS_ORIGINS` to your deployed domain, terminate TLS/HTTPS with HSTS, and replace in-memory rate limiting with Redis/gateway rate limiting if running multiple workers.

---

## SDLC Documentation

- [01 — Requirements Engineering](docs/01-requirements/)
- [02 — Design Engineering](docs/02-design/)
- [03 — Architecture & ADRs](docs/03-architecture/)
- [04 — Implementation & Setup Guide](docs/04-implementation/setup-and-run-guide.md)
- [05 — Test Verification Report](docs/05-testing/test-verification-report.md)
- [06 — Quality Management & Release Readiness](docs/06-quality/release-readiness-and-demo.md)
