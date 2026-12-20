# Technical Assumptions — st.GigHouse

**Document Phase:** SDLC Phase 1 — Requirements Engineering (Updated Stack & Rename)  
**Status:** Updated Draft for Phase-Gate Review  
**Scope:** Single source of truth for approved technology stack, AI matching assumptions, relational DB constraints, and verified Windows 11 environment facts. *(No schemas, API contracts, wireframes, or code are defined here.)*

---

## 1. Approved Technology Stack (Single Source of Truth)

| Layer | Approved Technologies |
| --- | --- |
| **Frontend** | React, TypeScript, Vite, Tailwind CSS, shadcn/ui, Lucide React, React Router, TanStack Query, React Hook Form, Zod, Recharts |
| **Backend** | Python, FastAPI, Pydantic, SQLModel / SQLAlchemy, Alembic (migrations), PyMySQL (MySQL driver) |
| **Database** | MySQL 8.x (`InnoDB` storage engine, `utf8mb4` character encoding, relational schema with foreign keys, indexes, and transactions) |
| **AI / Machine Learning** | Primary semantic engine: **Sentence Transformers** (`sentence-transformers/all-MiniLM-L6-v2`) + Cosine Similarity; structured exact skill matching; rule-based availability & experience compatibility; configurable weighted scoring. Supporting: Scikit-learn, NumPy. TF-IDF retained *only* as optional baseline/supplementary keyword check. |
| **Testing** | Backend: Pytest, FastAPI `TestClient`; Frontend: Vitest, React Testing Library; End-to-End: Playwright |
| **Code Quality** | Ruff (Python), ESLint, Prettier (TypeScript/React) |
| **Version Control** | Git, GitHub |

**Explicit Exclusions:** No vector database, no model fine-tuning, no microservices, no external paid LLM APIs, no real payment gateway / banking credentials.

---

## 2. AI / ML Matching Assumptions

1. **Initial Configurable Formula:**
   $$\text{Match Score} = (0.40 \times \text{Skill Coverage}) + (0.30 \times \text{Semantic Relevance}) + (0.15 \times \text{Availability Compatibility}) + (0.15 \times \text{Experience Compatibility})$$
2. **Normalization:** All four component scores and the final Match Score are normalized to `[0, 100]`.
3. **Configurable Weights:** The `0.40 / 0.30 / 0.15 / 0.15` split is an **initial assumption** stored in configuration/settings—not hardcoded irreversibly—so weights can be adjusted without rewriting matching logic.
4. **Primary vs. Supplementary NLP:** `sentence-transformers/all-MiniLM-L6-v2` with cosine similarity is the **primary** semantic relevance engine. TF-IDF may be kept only as a supplementary keyword check or explicit offline diagnostic baseline—never mislabeled as the primary semantic matcher.
5. **Interpretability:** Match Score measures *profile-gig fit* only. It must **never** be displayed or described as a probability of hiring or selection.
6. **Inference Footprint:** Prototype runs locally with in-memory model loading and caching for the demo dataset (~15–25 gigs). No dedicated GPU or vector DB is assumed.
7. **Language Assumption:** English-only profile bios, skills, and gig descriptions for the prototype.

---

## 3. Database & Transactional Assumptions (MySQL 8.x)

1. **Engine & Encoding:** MySQL 8.x with `InnoDB` (for ACID transactions and foreign keys) and `utf8mb4` (full Unicode support including `₹` INR symbol).
2. **ORM & Migrations:** SQLModel / SQLAlchemy paired with Alembic for reproducible schema migrations and PyMySQL as the pure-Python driver.
3. **Credentials & Secrets:** Database host, port, user, password, and database name are supplied **exclusively via environment variables** (`.env`, excluded via `.gitignore`). Never commit credentials to Git.
4. **Critical Data Constraints:**
   - Application status changes follow validated server-side lifecycle rules.
   - Escrow transitions (`held` → `released` / `refunded` simulation) are controlled strictly by backend business logic; students **cannot** release payments or escrow themselves.
   - Critical escrow, payment, application assignment/completion, and moderation changes produce append-only audit log records inside transactions.
   - Unique application constraint per `(gig_id, student_id)`.
5. **Data Safety:** Zero real passwords, bank accounts, UPI PINs, OTPs, or real KYC/financial credentials stored in MySQL.

---

## 4. Verified Local Windows 11 Environment Facts (Read-Only Inspection)

| Item | Observed Fact | Operational Implication |
| --- | --- | --- |
| **Workspace Path** | `C:\Users\DELL\OneDrive\Desktop\Abhi\My Projects\Hackathons\st.hackathon` | Resides in OneDrive; sync can slow `.venv`/`node_modules` installs. MySQL data lives outside OneDrive. |
| **MySQL 8.0 Install** | `MySQL Server 8.0` and `MySQL Workbench 8.0` present under `C:\Program Files\MySQL\`. | `mysql` CLI is **not** currently on `PATH`; running service status and DB user credentials could not be checked from the sandbox and must be verified before Phase 4. |
| **Python** | `3.13.2` (`pip 26.0.1`) | Verify prebuilt CPU wheels for `torch`, `sentence-transformers`, `numpy`, and `scikit-learn` on Python 3.13.2 at Phase 4 start (fallback: Python 3.11/3.12 venv). |
| **Node.js & npm** | `v24.14.1` / `npm.cmd 11.11.0` | `npm` (`npm.ps1`) is blocked by PowerShell Execution Policy; always use **`npm.cmd`** in Windows PowerShell instructions. |
| **Git** | `2.52.0.windows.1` | Ready for Git/GitHub version control. |

---

## 5. Technical Assumptions Requiring Phase 2 / Pre-Phase-4 Validation

1. Exact MySQL 8.x runtime connection settings (service started, local DB name, non-root demo user, `utf8mb4_unicode_ci` vs `utf8mb4_0900_ai_ci` collation).
2. Whether `sentence-transformers` + CPU `torch` install cleanly on Python `3.13.2` or require a Python `3.11`/`3.12` virtual environment.
3. Exact HTTP client wrapper to pair with TanStack Query (native `fetch` wrapper vs. keeping Axios — Axios was *not* listed in the updated approved stack).
4. Exact SQLModel vs. pure SQLAlchemy 2.0 ORM convention (both are listed under `SQLModel / SQLAlchemy` — pick one primary pattern in Phase 2/3 to avoid mixing models).
5. Exact `all-MiniLM-L6-v2` local caching/offline strategy (`HF_HOME` / `HF_HUB_OFFLINE=1`) so live demos never stall on Hugging Face network access.
6. Whether Tailwind CSS v3 or v4 is used with the chosen `shadcn/ui` CLI setup on Vite + Node 24.
7. Exact Playwright scope (smoke E2E of the ₹500 student-to-employer-to-paid journey vs. broader suite) to stay inside the 6–8 hour hackathon window.
8. Whether simulated employer verification and Proof-of-Skill microtasks use seeded admin actions only or also include an admin verification toggle UI in MVP.
