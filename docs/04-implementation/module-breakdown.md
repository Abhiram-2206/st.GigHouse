# Module Breakdown — st.GigHouse

**Document Phase:** SDLC Phase 4 — Implementation Engineering

---

## 1. Repository Layout

```text
st.hackathon/
├── .gitignore
├── backend/
│   ├── .env.example
│   ├── requirements.txt
│   ├── pyproject.toml
│   ├── alembic.ini
│   ├── alembic/
│   │   ├── env.py
│   │   └── versions/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                  # FastAPI factory, CORS, exception handlers
│   │   ├── core/
│   │   │   ├── config.py            # Pydantic BaseSettings (.env)
│   │   │   ├── database.py          # SQLAlchemy 2.0 engine, SessionLocal, Base
│   │   │   ├── errors.py            # Typed domain errors & JSON envelope
│   │   │   └── security.py          # Demo ActorContext (X-Demo-Role / User-Id)
│   │   ├── models/                  # SQLAlchemy 2.0 ORM models (17 tables)
│   │   ├── schemas/                 # Pydantic v2 request/response DTOs
│   │   ├── repositories/            # Parameterized DB access helpers
│   │   ├── ai/
│   │   │   ├── synonyms.py          # Skill normalization & alias map
│   │   │   ├── semantic.py          # Strategy: all-MiniLM-L6-v2 + optional TF-IDF baseline
│   │   │   └── matcher.py           # Hybrid 0–100 configurable scorer & explainer
│   │   ├── trust/
│   │   │   └── rules.py             # Neutral rule-based fraud/risk indicators
│   │   ├── services/                # Business logic, FSM maps, ACID transactions
│   │   └── api/routes/              # Thin FastAPI routers (all 42 endpoints)
│   ├── seed.py                      # Reproducible MySQL demo seed (--reset)
│   └── tests/                       # Pytest API, DB, FSM, AI, and security tests
├── frontend/
│   ├── package.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   ├── index.html
│   └── src/
│       ├── main.tsx
│       ├── App.tsx                  # React Router routes & providers
│       ├── index.css                # Tailwind + CSS custom property tokens
│       ├── lib/utils.ts             # cn() helper, INR formatter
│       ├── api/
│       │   ├── client.ts            # Typed fetch wrapper + X-Demo-* headers
│       │   ├── types.ts             # Shared TypeScript interfaces
│       │   └── queries.ts           # TanStack Query hooks
│       ├── context/AuthContext.tsx  # Demo role switcher state
│       ├── components/
│       │   ├── ui/                  # shadcn/ui-compatible accessible primitives
│       │   ├── layout/AppShell.tsx  # Persistent topbar, sidebar, role switcher
│       │   └── StatusBadges.tsx     # Icon+text badges (App, Work, Escrow, Risk, Verif.)
│       └── pages/
│           ├── LandingPage.tsx
│           ├── student/             # Dashboard, Passport, Gigs, GigDetail, Proofs, Apps, Earnings
│           ├── employer/            # Dashboard, CreateGig, ManageGigs, Applicants, ApplicantProfile, WorkPayments
│           └── admin/               # ReviewsPage, TrustAuditPage
└── docs/
    ├── 01-requirements/
    ├── 02-design/
    ├── 03-architecture/
    └── 04-implementation/
```
