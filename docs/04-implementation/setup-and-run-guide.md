# Setup & Run Guide (Windows 11) — st.GigHouse

**Document Phase:** SDLC Phase 4 — Implementation Engineering  
**Important PowerShell Note:** Because `npm.ps1` is blocked by execution policy on this machine, always use **`npm.cmd`**.

---

## 1. Create MySQL 8.x Database (One-Time)

Open **MySQL Workbench 8.0** or PowerShell (`& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u root -p`) and run:

```sql
CREATE DATABASE IF NOT EXISTS stgighouse
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;
```

## 2. Configure Backend Environment

```powershell
cd backend
Copy-Item .env.example .env
# Edit backend/.env with your local MySQL username & password (never commit .env!)
```

Install backend packages (if not already installed):

```powershell
python -m pip install -r requirements.txt
```

Seed clean demo data (and reset anytime before a live demo) or apply non-destructive schema updates:

```powershell
python seed.py --reset
# Or non-destructive schema sync without wiping existing records:
python seed.py --sync-schema
```

Start the FastAPI backend:

```powershell
python -m uvicorn app.main:app --reload --port 8000
```

- OpenAPI Docs (enabled when `DEBUG=true`): `http://localhost:8000/docs`
- Health Check: `http://localhost:8000/api/health`
- Security Audit & Remediation Reports: `API_SECURITY_AUDIT_REPORT.md`, `API_SECURITY_REMEDIATION_SUMMARY.md`

## 3. Configure & Start Frontend

Open a second PowerShell terminal:

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

- Frontend App: `http://localhost:5173`

## 4. Demo Accounts (Simulated)

| Role | Name | Key Demo Purpose |
| --- | --- | --- |
| **Student (Beginner)** | Aarav Sharma | 0 experience, ₹0 / ₹500 goal, Canva & Excel → flagship **₹500 Event Poster Micro-Gig** |
| **Student (Experienced)** | Priya Nair | Python/React/SQL/Copywriting |
| **Employer** | CampusClub Media (`Demo Verified`) | Owns the **₹500 Event Poster Micro-Gig** |
| **Employer** | GreenLeaf Campus Cafe (`Pending Review`) | Cafe spreadsheet & menu micro-gigs |
| **Admin** | Trust Moderator (Demo) | Flagged listing (`registration fee ₹200`), verification & immutable audit logs |

## 5. Offline AI Model Tip
After `sentence-transformers/all-MiniLM-L6-v2` downloads once, set `HF_HUB_OFFLINE=1` inside `backend/.env` so demos run cleanly offline.
