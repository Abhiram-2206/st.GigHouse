# Product User Journeys — st.GigHouse

**Document Phase:** SDLC Phase 2 — Design Engineering  
**Status:** Draft for Phase-Gate Review  
**Scope:** End-to-end journeys for Student (first ₹500), Employer, and Administrator.  
**Transparency Rule:** All demo personas, employer verifications, Proof-of-Skill assessments, escrow records, and payment statuses are explicitly labeled as **Simulated / Demo**.

---

## 1. Student Journey: Zero Experience → First ₹500

**Target Persona:** Aarav Sharma (1st-year B.Tech student, zero formal work experience, basic Canva & Excel skills, 6 hrs/week availability, goal: **₹500**).

```mermaid
flowchart LR
    S1["1. Select / Create Profile"] --> S2["2. Build Skill Passport"]
    S2 --> S3["3. Optional Proof-of-Skill (P1)"]
    S3 --> S4["4. Discover & Filter Gigs"]
    S4 --> S5["5. Review Match & Trust Signals"]
    S5 --> S6["6. Submit Guided Application"]
    S6 --> S7["7. Track Status & Assignment"]
    S7 --> S8["8. Submit Work Deliverable"]
    S8 --> S9["9. Track Escrow & ₹500 Paid"]
```

| Step | User Action | System Response | UI Screen (Route) | Data Exchanged | Possible Errors | Final Outcome |
| --- | --- | --- | --- | --- | --- | --- |
| **1. Onboarding** | Selects **Beginner Student** demo persona or clicks *Create Student Profile* and submits basic info. | Loads seeded student session (or creates `users` + `student_profiles` rows in MySQL 8.x) and sets demo role context. | Role Gate / Onboarding (`/`) → Dashboard (`/student/dashboard`) | `GET /api/demo/personas`; `POST /api/students` | `422` validation error (empty name, negative hours); backend unreachable → retry banner. | Student lands on Dashboard showing `₹0 / ₹500` milestone progress. |
| **2. Skill Passport** | Adds skills (`Canva`, `beginner`), sets availability (`6 hrs/week`), adds 1 college project, and saves. | Validates via Zod + Pydantic, persists `student_skills` (`source = self_reported`) and `student_projects`, recalculates completeness, invalidates match cache. | Skill Passport (`/student/passport`) | `PUT /api/students/{id}`, `POST /api/students/{id}/skills`, `POST /api/students/{id}/projects` | Invalid URL in project field; duplicate skill name (`409` or upsert). | Skill Passport reflects abilities beyond a resume. |
| **3. Proof-of-Skill (P1)** | Opens a recommended microtask (e.g., *Canva Basics*), answers 3–5 questions, submits. | Grades deterministically, persists `skill_proof_submissions`, upgrades skill to `assessed` (*Platform Demo Assessment*) if score ≥ 70%. | Proof-of-Skill (`/student/skill-proofs`) | `GET /api/skill-proofs`, `POST /api/skill-proofs/{id}/submit` | Incomplete answers (`422`); score < 70% → retry feedback without penalty. | Assessed badge attached to Skill Passport. |
| **4. Gig Discovery** | Opens **Find Gigs**, toggles *Beginner Friendly*, filters category/budget, sorts by *Best Match*. | Fetches active (non-hidden) gigs scored with Sentence Transformers (`all-MiniLM-L6-v2`) hybrid formula (`0–100`) and trust badge. | Find Gigs (`/student/gigs`) | `GET /api/gigs?q=&category=&level=&beginner=&sort=best_match` | Zero results → empty state with *Reset Filters*; cold model load → skeleton + loading message. | Ranked list of suitable ₹300–₹1,000 beginner gigs. |
| **5. Recommendation & Detail** | Clicks the **₹500 Event Poster Micro-Gig** to inspect scope, trust indicators, and **AI Match Explanation**. | Renders deliverables, *Simulated Demo Verification* badge, fraud-risk indicators (`low`/`caution`/`high`), `0–100` score breakdown (`0.40/0.30/0.15/0.15`), matched & missing skills, and *not hiring probability* disclaimer. | Gig Details (`/student/gigs/:gigId`) | `GET /api/gigs/{id}`, `GET /api/matching/explain/{student_id}/{gig_id}` | `404` invalid/hidden gig; empty profile → cold-start prompt. | Student understands fit, missing skills, and risk indicators. |
| **6. Guided Application** | Clicks **Apply Now**, edits pre-filled pitch referencing Skill Passport skills/project, submits. | Enforces `UNIQUE(gig_id, student_id)`, creates `applications` row (`applied`), appends audit note if configured. | Guided Apply Modal on `/student/gigs/:gigId` | `POST /api/applications` | `409 Conflict` duplicate application; closed/hidden gig (`409`); empty pitch (`422`). | Application confirmed with link to tracker. |
| **7. Application Tracking** | Checks **Application Tracker** as employer shortlists and assigns. | Displays live status badge (`applied` → `shortlisted` → `assigned`), employer note, and simulated escrow badge (`Escrow Held: ₹500`). | Application Tracker (`/student/applications`) | `GET /api/students/{id}/applications` | Network error → stale/error banner with Retry. | Student confirms assignment and simulated escrow protection. |
| **8. Work Submission** | Opens assigned gig and submits completion note / demo deliverable link. | Validates student owns assignment, transitions `work_assignments.status` (`in_progress` → `submitted`). | Application Tracker (`/student/applications`) | `PATCH /api/work-assignments/{id}` | Invalid state (`409`); cross-user edit (`403`). | Employer sees deliverable ready for review. |
| **9. Earnings & Payment Status** | Views **Earnings Dashboard** after employer marks work completed and releases simulated escrow/payment. | Aggregates MySQL `payment_records`, `escrow_records`, and `earnings_history`: shows **Paid: ₹500**, **Pending: ₹0**, Recharts breakdown, and **`₹500 / ₹500` Milestone Reached**. | Earnings Dashboard (`/student/earnings`) | `GET /api/students/{id}/earnings` | Student attempts direct escrow release via API → `403 Forbidden`. | First **₹500** journey completed transparently (clearly marked simulated). |

---

## 2. Employer Journey: Post Gig → Hire → Escrow Release → Paid

**Target Persona:** CampusClub Media / Local Café Owner *(Simulated Demo Employer)*.

```mermaid
flowchart LR
    E1["1. Switch to Employer Role"] --> E2["2. Post Fixed-Scope Gig"]
    E2 --> E3["3. Review Trust Check Preview"]
    E3 --> E4["4. Rank & Evaluate Applicants"]
    E4 --> E5["5. Shortlist & Assign Candidate"]
    E5 --> E6["6. Confirm Work Completion"]
    E6 --> E7["7. Release Simulated Escrow & Mark Paid"]
```

| Step | User Action | System Response | UI Screen (Route) | Data Exchanged | Possible Errors | Final Outcome |
| --- | --- | --- | --- | --- | --- | --- |
| **1. Employer Dashboard** | Selects **Employer** demo persona. | Loads employer profile, simulated verification badge (*Simulated Demo Verification*), active gig metrics, pending applicants, held simulated escrow sum. | Employer Dashboard (`/employer/dashboard`) | `GET /api/dashboard/employer/{id}` | `403` wrong role context. | Operational overview ready. |
| **2. Create Gig** | Fills title, category, deliverables, budget (`₹500`), duration, experience level, hours/week, required skills, beginner-friendly toggle. | Validates via RHF + Zod and Pydantic; runs **Gig Trust & Fraud-Risk Rules** (P1); persists `gigs` + `gig_required_skills` in MySQL; invalidates embedding cache. | Create Gig (`/employer/gigs/new`) | `POST /api/gigs` | `422` budget ≤ 0 or missing skills; caution risk flags shown neutrally. | Active gig visible immediately in student marketplace. |
| **3. Manage Gigs** | Reviews active/closed gigs, edits scope, or closes/pauses a gig. | Updates `gigs.status` (`active` / `closed`). Closed gigs stop accepting new applications. | Manage Gigs (`/employer/gigs`) | `GET /api/employers/{id}/gigs`, `PATCH /api/gigs/{id}` | `403` modifying another employer's gig. | Accurate marketplace inventory. |
| **4. Evaluate Applicants** | Opens applicants for a gig, sorts by match score, clicks into a candidate's **Applicant Profile**. | Returns Skill Passport summary, `0–100` match breakdown, matched/missing skills, `self_reported` vs `assessed` tags, projects, and pitch note. | Applicant Management (`/employer/gigs/:gigId/applicants`) & Profile (`/employer/applicants/:applicationId`) | `GET /api/gigs/{id}/applicants`, `GET /api/applications/{id}/detail` | Zero applicants → helpful empty state. | Objective, resume-independent shortlisting. |
| **5. Shortlist / Reject / Assign** | Clicks **Shortlist**, later **Assign Candidate** (or **Reject**). | Validates FSM transitions. On `assigned`, atomically inserts `work_assignments` (`in_progress`), `escrow_records` (`held`), `payment_records` (`pending`), and `audit_logs` inside **one MySQL transaction**. | Applicant Management (`/employer/gigs/:gigId/applicants`) | `PATCH /api/applications/{id}/status` | `409 Conflict` invalid transition (e.g., `rejected → assigned`); `403` wrong role. | Candidate assigned with backend-controlled simulated escrow. |
| **6. Work Completion** | Reviews submitted deliverable note and clicks **Mark Work Completed**. | Updates `work_assignments` (`completed`) and `applications` (`completed`) and appends audit log. | Work & Payment Management (`/employer/work-payments`) | `PATCH /api/work-assignments/{id}` | `409` if not assigned yet. | Completion confirmed for both parties. |
| **7. Escrow Release & Payment Status** | Releases simulated escrow (`held` → `released`), moves payment `pending` → `processing` → `paid` with demo note (`DEMO-TXN-001`). | Validates employer authorization + state machine; updates `escrow_records`, `payment_records`, inserts `earnings_history` snapshot, and appends immutable `audit_logs` in a transaction. | Work & Payment Management (`/employer/work-payments`) | `PATCH /api/escrow/{id}`, `PATCH /api/payments/{id}` | `409` reverting `paid → pending`; `403` if student role calls endpoint. | Student dashboard immediately updates to **Paid: ₹500**. |

---

## 3. Administrator Journey: Trust Oversight & Moderation *(P1)*

```mermaid
flowchart LR
    A1["1. Switch to Admin Role"] --> A2["2. Review Risk & Report Queue"]
    A2 --> A3["3. Inspect Gig & Verification Status"]
    A3 --> A4["4. Update Listing / Verification Status"]
    A4 --> A5["5. Inspect Audit Logs"]
```

| Step | User Action | System Response | UI Screen (Route) | Data Exchanged | Possible Errors | Final Outcome |
| --- | --- | --- | --- | --- | --- | --- |
| **1. Listing Review** | Opens Admin **Listing Review** queue. | Lists reported or risk-flagged gigs with report reasons, neutral rule indicators, and simulated employer verification state. | Listing Review (`/admin/reviews`) | `GET /api/admin/reviews` | `403` non-admin role. | Clear moderation queue. |
| **2. Moderate Listing / Employer** | Marks gig `active`, `under_review`, or `flagged_hidden`, or updates simulated employer verification status (`demo_verified` / `pending_review` / `unverified`) with note. | Persists status and writes append-only `audit_logs` row. Hidden gigs drop immediately from student discovery. | Listing Review (`/admin/reviews`) | `PATCH /api/admin/gigs/{id}`, `PATCH /api/employers/{id}/verification` | `400`/`422` invalid enum. | Transparent moderation without unsupported fraud accusations. |
| **3. Trust Indicators & Audit Logs** | Inspects summary counts (risk rule frequencies, open reports, escrow/payment audit trail). | Aggregates MySQL risk counts, open reports, and chronological `audit_logs`. | Trust & Audit (`/admin/trust`) | `GET /api/admin/trust-summary`, `GET /api/admin/audit-logs` | Empty reports → clean healthy-queue card. | Full marketplace accountability. |

---

## 4. Secondary Error Journey: Reporting a Suspicious Gig *(P1)*

- Student opens a gig showing caution indicator (e.g., mentions *"₹200 registration fee"*), clicks **Report Listing**, selects reason (`upfront_fee`, `unrealistic_pay`, `missing_employer_info`, `unsafe_payment_request`, `other`), adds optional note, submits `POST /api/gigs/{id}/report` → persisted in `gig_reports` and surfaced immediately in Admin Listing Review.
