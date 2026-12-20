# Problem Analysis — st.GigHouse

**Challenge:** st. GIGS (Category: Earning | Freelancing | Opportunities)  
**Document Phase:** SDLC Phase 1 — Requirements Engineering (Updated Stack & Rename)  
**Status:** Updated Draft for Phase-Gate Review  
**Product Naming Note:** Standardized on **`st.GigHouse`** as the approved product name across all project documentation.

---

## 1. Problem Statement

University students—especially first-year students with no prior professional experience—want to earn modest, legitimate income through freelance and micro-gig work, yet struggle to convert classroom knowledge and self-taught abilities into verified earning opportunities. Existing freelance marketplaces favor experienced freelancers with reviews and portfolios, while informal college groups and messaging boards lack structure, trust signals, matching guidance, and payment accountability. Simultaneously, small businesses, campus startups, and local employers need affordable, reliable student talent but lack a low-friction way to evaluate beginner candidates beyond traditional resumes.

**Core Challenge:** Transform **st. Gigs** from a passive opportunity listing board into **st.GigHouse**, a trusted, AI-assisted student earning ecosystem that guides a beginner student from identifying their skills to completing a suitable gig and tracking their first **₹500** earned.

---

## 2. Target Users

| Segment | Profile | Key Context |
| --- | --- | --- |
| **Primary: Beginner Student** | First-year undergraduate (18–20), little or no formal work experience, basic academic/self-taught skills (e.g., Canva, Excel, Python basics, content writing, data entry) | Needs low-risk, beginner-friendly gigs (₹300–₹1,500), clear skill guidance, and confidence to apply without a prior resume |
| **Secondary: Experienced Student** | 2nd–4th year student with mini-projects or club work | Wants faster discovery of higher-fit gigs and a clean way to track earnings and completed work |
| **Primary: Small Employer / Recruiter** | Local business, campus club, early-stage startup, or individual mentor | Posts short, fixed-scope micro-gigs; needs structured applicant evaluation without enterprise hiring overhead |
| **Tertiary: Platform Administrator** | Trust & safety reviewer / platform operator (simulated for MVP) | Reviews flagged listings, inspects risk indicators, and maintains marketplace integrity |

---

## 3. Root Causes

1. **Cold-start experience gap:** Employers default to prior experience/ratings; beginners have neither, creating a catch-22.
2. **Resume-centric signaling:** Traditional resumes do not capture micro-skills, coursework, or small practical outputs.
3. **Opaque opportunity quality:** Student-targeted boards frequently include unpaid traps, vague scopes, unrealistic pay claims, or upfront registration fees.
4. **High cognitive load in discovery:** Students cannot easily judge whether they qualify for a gig or what specific skill gap blocks them.
5. **Fragmented lifecycle:** Applications, selection, deliverables, and payment statuses are scattered across chats/emails, causing ghosting and missed payments.

---

## 4. Limitations in Existing Solutions

| Existing Solution | Limitation for Beginner Students |
| --- | --- |
| Global freelance platforms (e.g., general bidding sites) | Steep global competition, heavy bidding friction, pay-to-bid/connect models, disadvantage for zero-history profiles |
| Generic job boards / internship portals | Built for full-time/long internships; poorly suited to micro-gigs (₹300–₹2,000) and beginner task matching |
| WhatsApp / Telegram / social media groups | Unsearchable, no trust indicators, high scam/upfront-fee risk, zero application or payment tracking |
| Spreadsheets / campus notice boards | Static listings with no personalization, no employer evaluation workflow, and no completion/payment history |

---

## 5. Proposed Product Solution: st.GigHouse

**Tagline:** *Your skills deserve an opportunity. Turn what you know into what you earn.*

st.GigHouse provides a closed-loop, transparent prototype covering the complete micro-gig lifecycle:

1. **AI Skill Passport (Core P0):** Structured student profile separating self-reported skills from assessed skills (with Proof-of-Skill microtasks as P1), academic projects, availability, and target earning goal (e.g., first ₹500 milestone).
2. **Explainable Intelligent Gig Matching (Core P0):** Deterministic hybrid scoring combining exact skill coverage (`0.40`), semantic relevance via Sentence Transformers `sentence-transformers/all-MiniLM-L6-v2` + cosine similarity (`0.30`), availability compatibility (`0.15`), and experience compatibility (`0.15`)—all component scores normalized to `0–100` with configurable weights, showing matched/missing skills and never misrepresented as hiring probability.
3. **Guided Beginner-Friendly Application (Core P0):** Short, structured application pitch builder that pulls from the student's Skill Passport and prevents duplicate submissions.
4. **Employer Verification & Gig Trust Intelligence (P1 Differentiator):** Simulated employer verification status plus a rule-based fraud/risk indicator engine highlighting warning signs (upfront fee requests, unrealistic compensation, missing employer details, unsafe payment requests) as transparent indicators rather than fraud accusations.
5. **Proof-of-Skill Microtasks (P1 Differentiator):** Lightweight, predefined practical micro-tasks linking objective completion results to the student's Skill Passport.
6. **Employer Applicant Evaluation & Work Management (Core P0):** Gig posting, ranked applicant view, shortlist/reject decisions, work assignment, and completion confirmation.
7. **Simulated Escrow Protection & Earnings Tracker (Core P0):** Backend-controlled simulated escrow protection (`held` → `released` / `refunded` simulation), transparent payment-status tracking (`Pending` → `Processing` → `Paid` simulation), auditable status-change logs, completed gig history, and progress toward the student's **₹500 first-earning milestone**. Students cannot release escrow/payments themselves.

---

## 6. Business Value & Expected User Outcomes

| Stakeholder | Business Value / Outcome |
| --- | --- |
| **Students** | Reduced time to identify relevant beginner gigs; clearer understanding of skill gaps; confident zero-experience applications; visible progress from ₹0 to ₹500 earned |
| **Employers** | Faster shortlisting of scoped micro-gig candidates using skill-fit breakdowns rather than manual resume screening; clearer completion tracking |
| **Platform (st. Gigs)** | Higher trust, stronger student retention, completed end-to-end transactions (not just outbound clicks), differentiated explainable AI matching |

---

## 7. Measurable Success Criteria (Prototype & Product)

Because this is a 6–8 hour hackathon prototype using simulated data, success criteria are separated into **Prototype Demo Targets** and **Future Product KPIs**.

### Prototype Demo Success Criteria (Measurable at Submission)
1. **End-to-End First-₹500 Journey:** 100% completion of the 11-step student-to-employer-to-paid workflow in local live demo without manual database edits.
2. **MVP Acceptance Criteria Coverage:** 100% of P0 acceptance criteria implemented and verified against automated/manual tests.
3. **Explainability Coverage:** 100% of AI gig recommendations include numeric component breakdowns, matched skills, and missing skills derived from actual scoring data.
4. **Determinism & Range Validity:** 100% of match scores and component scores fall in `[0, 100]` and return identical results for identical inputs.
5. **Defect Threshold:** 0 Critical / Blocker defects open at submission; 0 broken primary UI controls.
6. **Honesty / Transparency:** All seeded employers, employer verification statuses, gigs, trust flags, Proof-of-Skill assessments, escrow records, and payment states are clearly labeled as simulated/demo data.

### Future Production KPIs (Post-Hackathon — Out of Prototype Scope)
- Time-to-first-application for new first-year students (< 10 minutes).
- Percentage of beginner students achieving their first paid micro-gig within 30 days.
- Reduction in reported upfront-fee/suspicious listings via trust screening.
- Repeat employer gig-posting rate.

---

## 8. Product Assumptions

| ID | Assumption | Impact if False |
| --- | --- | --- |
| **ASM-01** | Product name is **`st.GigHouse`** across all phases and UI branding. | Confirmed by stakeholder decision. |
| **ASM-02** | Currency is **INR (₹)** with the flagship demo gig priced at **₹500**. | Update currency formatting and seed values. |
| **ASM-03** | Seeded accounts with controlled **role switching** (Student / Employer / Admin) are acceptable for the hackathon demo instead of full OAuth/JWT auth infrastructure. | Would require adding authentication flows and consuming ~45–60 min of MVP budget. |
| **ASM-04** | No real payments, bank accounts, UPI PINs, OTPs, or real PII will be collected or processed. Escrow and payments remain simulated. | Major security/compliance redesign required if violated (explicitly forbidden by brief). |
| **ASM-05** | English-only UI and gig descriptions are sufficient for the prototype. | Semantic embedding selection and UI copy would need multilingual handling. |
| **ASM-06** | **MySQL 8.x (InnoDB, `utf8mb4`)** accessed via SQLModel/SQLAlchemy, Alembic, and PyMySQL is the approved relational database for the prototype (with credentials in environment variables). | Requires local MySQL 8.0 service running and configured prior to Phase 4 DB initialization. |
| **ASM-07** | Approved tech stack (React + TypeScript + Vite + Tailwind CSS + shadcn/ui + Lucide React + React Router + TanStack Query + React Hook Form + Zod + Recharts; FastAPI + Pydantic + SQLModel/SQLAlchemy + Alembic + PyMySQL; MySQL 8.x; Sentence Transformers `all-MiniLM-L6-v2` + scikit-learn + NumPy) runs locally on Windows 11 with Python 3.13.2 and Node v24.14.1. | Dependency wheel compatibility (`torch` / `sentence-transformers` on Python 3.13.2) must be validated early; see `technical-assumptions.md` and `risk-register.md`. |

---

## 9. Project Constraints & Verified Local Environment

### Fixed Brief Constraints
- **Duration:** 6–8 hours total.
- **Team:** 1 solo developer.
- **OS & Tools:** Windows 11, VS Code, Antigravity.
- **Stack Preference:** Open-source, locally executable, zero mandatory paid APIs or external cloud services.
- **Honesty Requirement:** Never present simulated employers, listings, skill verifications, or payments as genuinely verified real-world entities.
- **Safety Requirement:** No real banking credentials, UPI PINs, OTPs, or sensitive payment data collected.

### Verified Workspace & Environment Findings (Phase 1 Inspection)
- **Workspace Path:** `C:\Users\DELL\OneDrive\Desktop\Abhi\My Projects\Hackathons\st.hackathon` — currently empty (0 files).
- **OneDrive Note:** Workspace sits inside a OneDrive-synced folder; `node_modules` and `.venv` sync latency can affect local dev (tracked in `risk-register.md`). MySQL 8.x data files are managed by the system MySQL Server outside OneDrive.
- **MySQL 8.0 Check:** `MySQL Server 8.0` and `MySQL Workbench 8.0` directories are present under `C:\Program Files\MySQL\`. The `mysql` CLI is not currently on `PATH`, and service running status requires verification outside the read-only sandbox prior to Phase 4.
- **Python:** `3.13.2` with `pip 26.0.1` available.
- **Node.js:** `v24.14.1` with `npm.cmd 11.11.0` available.
- **PowerShell Policy Note:** Running `npm` directly invokes `npm.ps1`, which is blocked by the current PowerShell Execution Policy (`PSSecurityException`). Use `npm.cmd` in Windows PowerShell scripts and setup guides.
- **Git:** `2.52.0.windows.1` available.
