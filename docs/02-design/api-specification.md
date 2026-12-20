# REST API Specification — st.GigHouse

**Document Phase:** SDLC Phase 2 — Design Engineering  
**Status:** Draft for Phase-Gate Review  
**Base URL (Local):** `http://localhost:8000/api`  
**Backend Stack:** FastAPI + Pydantic v2 + SQLAlchemy 2.0/SQLModel + MySQL 8.x (`PyMySQL`)  
**Content Type:** `application/json; charset=utf-8`

---

## 1. Cross-Cutting Conventions

### Demo Role Context Headers (Hackathon Prototype)
In place of production OAuth/JWT auth (explicitly out of MVP scope), the frontend sends demo context headers on role-restricted endpoints:
- `X-Demo-User-Id`: `<integer user_id>`
- `X-Demo-Role`: `student` | `employer` | `admin`

*Backend strictly enforces role checks (e.g., `student` calling escrow release or payment status update returns **`403 Forbidden`**). All demo headers are clearly documented as non-production.*

### Standard Error Envelope
All non-2xx errors return a consistent JSON structure (never raw Python tracebacks):
```json
{
  "error": {
    "code": "CONFLICT",
    "message": "You have already applied to this gig.",
    "details": null
  }
}
```
Common status codes: `200 OK`, `201 Created`, `400 Bad Request`, `403 Forbidden`, `404 Not Found`, `409 Conflict`, `422 Unprocessable Entity`, `500 Internal Server Error`.

---

## 2. Demo & Health Module

| Method | Endpoint | Purpose | Auth/Role | Status |
| --- | --- | --- | --- | --- |
| `GET` | `/health` | Service + DB connectivity check | Public | `200` / `503` |
| `GET` | `/demo/personas` | List seeded Student, Employer, Admin demo personas | Public | `200` |

`GET /demo/personas` response:
```json
{
  "is_demo_environment": true,
  "disclaimer": "All accounts, verifications, assessments, escrow, and payments are simulated.",
  "students": [{ "user_id": 1, "student_id": 1, "full_name": "Aarav Sharma", "label": "Beginner Student" }],
  "employers": [{ "user_id": 3, "employer_id": 1, "organization_name": "CampusClub Media", "verification_status": "demo_verified" }],
  "admins": [{ "user_id": 5, "full_name": "Trust Moderator" }]
}
```

---

## 3. Students Module (`MOD-STD`)

| Method | Endpoint | Purpose | Role | Status Codes |
| --- | --- | --- | --- | --- |
| `POST` | `/students` | Create new student user + Skill Passport | Public (demo onboarding) | `201`, `409` (email), `422` |
| `GET` | `/students/{student_id}` | Fetch Skill Passport (profile + skills + projects + completeness) | `student` / `employer` / `admin` | `200`, `404` |
| `PUT` | `/students/{student_id}` | Update profile, availability, interests, earning goal | Owner `student` | `200`, `403`, `404`, `422` |
| `POST` | `/students/{student_id}/skills` | Add or upsert a skill (`source = self_reported`) | Owner `student` | `201`, `403`, `404`, `422` |
| `PUT` | `/students/{student_id}/skills/{student_skill_id}` | Update skill proficiency | Owner `student` | `200`, `403`, `404`, `422` |
| `DELETE` | `/students/{student_id}/skills/{student_skill_id}` | Remove skill from Skill Passport | Owner `student` | `200`, `403`, `404` |
| `POST` | `/students/{student_id}/projects` | Add academic/personal project | Owner `student` | `201`, `403`, `422` |
| `DELETE` | `/students/{student_id}/projects/{project_id}` | Remove project | Owner `student` | `200`, `403`, `404` |

`POST /students/{student_id}/skills` request:
```json
{ "skill_name": "Canva", "proficiency": "beginner" }
```
Response (`201`):
```json
{ "id": 12, "skill_id": 1, "name": "Canva", "proficiency": "beginner", "source": "self_reported", "assessed_at": null }
```
*Validation:* `availability_hours_per_week` `1..60`, `earning_goal_inr > 0`, `project_url` must start with `http://` or `https://` when provided, `full_name` non-empty (`2..120` chars).

---

## 4. Employers Module (`MOD-EMP`)

| Method | Endpoint | Purpose | Role | Status Codes |
| --- | --- | --- | --- | --- |
| `GET` | `/employers/{employer_id}` | Fetch employer profile + simulated verification badge | Any | `200`, `404` |
| `GET` | `/employers/{employer_id}/gigs` | List all gigs owned by employer (active + closed) with applicant counts | Owner `employer` / `admin` | `200`, `403`, `404` |
| `PATCH` | `/employers/{employer_id}/verification` | Update **simulated** verification status *(P1)* | `admin` only | `200`, `403`, `404`, `422` |

`PATCH /employers/{employer_id}/verification` request:
```json
{ "verification_status": "demo_verified", "verification_note": "Simulated check completed" }
```

---

## 5. Gigs Module (`MOD-GIG` + `MOD-TRF`)

| Method | Endpoint | Purpose | Role | Status Codes |
| --- | --- | --- | --- | --- |
| `GET` | `/gigs` | Search & filter active non-hidden gigs; optionally enriched with student match score (`student_id` query param) | Any | `200`, `422` |
| `GET` | `/gigs/{gig_id}` | Gig details, employer simulated verification, trust indicators, required skills | Any | `200`, `404` |
| `POST` | `/gigs` | Create gig + run rule-based Trust & Fraud-Risk check | `employer` | `201`, `403`, `422` |
| `PATCH` | `/gigs/{gig_id}` | Edit gig fields or toggle `status` (`active` / `closed`) | Owner `employer` | `200`, `403`, `404`, `422` |
| `POST` | `/gigs/{gig_id}/report` | Submit suspicious-listing report *(P1)* | `student` / `employer` | `201`, `404`, `422` |

`GET /gigs` query params:
`q`, `category`, `experience` (`beginner|intermediate|advanced`), `beginner_only` (`bool`), `min_budget`, `max_budget`, `student_id`, `sort` (`best_match|highest_pay|newest`).

`POST /gigs` request:
```json
{
  "title": "Event Poster Micro-Gig",
  "category": "Design",
  "description": "Design 1 vertical Instagram poster in Canva for our campus event.",
  "deliverables": "1 PNG (1080x1350) + editable Canva link",
  "budget_inr": 500,
  "duration_days": 3,
  "required_hours_per_week": 4,
  "required_experience": "beginner",
  "is_beginner_friendly": true,
  "required_skills": [{ "skill_name": "Canva", "min_proficiency": "beginner", "is_mandatory": true }]
}
```
*Validation:* `budget_inr > 0`, `duration_days >= 1`, `required_hours_per_week` `1..60`, at least 1 required skill. Returns cached `risk_level` (`low|caution|high`) and neutral `risk_indicators[]`.

---

## 6. AI Matching Module (`MOD-MAT`)

Uses **Sentence Transformers (`sentence-transformers/all-MiniLM-L6-v2`)** + Cosine Similarity + structured skill coverage + rule-based availability/experience scoring.  
Formula (configurable weights in backend settings):
`Match Score = (0.40 × Skill Coverage) + (0.30 × Semantic Relevance) + (0.15 × Availability Compatibility) + (0.15 × Experience Compatibility)` — all normalized `0–100`.

| Method | Endpoint | Purpose | Role | Status Codes |
| --- | --- | --- | --- | --- |
| `GET` | `/matching/recommendations/{student_id}` | Ranked active gigs with `0–100` Match Fit, matched/missing skills, weights, and disclaimer (`limit` default `10`) | `student` / `admin` | `200`, `404` |
| `GET` | `/matching/explain/{student_id}/{gig_id}` | Full component breakdown + reasoning bullets + cold-start tips for one pair | `student` / `employer` / `admin` | `200`, `404` |

Example `GET /matching/explain/{student_id}/{gig_id}` response (`200`):
```json
{
  "student_id": 1,
  "gig_id": 1,
  "model": "sentence-transformers/all-MiniLM-L6-v2",
  "overall_score": 84.5,
  "fit_label": "Strong Fit",
  "weights": {
    "skill_coverage": 0.40,
    "semantic_relevance": 0.30,
    "availability_compatibility": 0.15,
    "experience_compatibility": 0.15
  },
  "components": {
    "skill_coverage": 80.0,
    "semantic_relevance": 85.0,
    "availability_compatibility": 100.0,
    "experience_compatibility": 80.0
  },
  "matched_skills": ["Canva"],
  "missing_skills": ["Copywriting"],
  "insufficient_skills": [],
  "explanation_bullets": [
    "Covers 1 of 2 required skills (Canva matched).",
    "High semantic overlap between your bio/projects and the gig scope.",
    "Your 6 hrs/week availability meets the 4 hrs/week target."
  ],
  "cold_start_prompt": null,
  "disclaimer": "Profile-gig fit score only. This does not represent hiring or selection probability."
}
```

---

## 7. Proof-of-Skill Microtasks Module (`MOD-PRF`, P1)

| Method | Endpoint | Purpose | Role | Status Codes |
| --- | --- | --- | --- | --- |
| `GET` | `/skill-proofs` | List available microtasks (never includes `answer_key_json`) | Any | `200` |
| `GET` | `/students/{student_id}/skill-proofs` | List student's past submission attempts & pass status | Owner `student` / `employer` / `admin` | `200`, `404` |
| `POST` | `/skill-proofs/{assessment_id}/submit` | Submit answers, grade deterministically, persist result, upgrade skill to `assessed` if `>= pass_threshold_pct` | `student` | `201`, `403`, `404`, `422` |

`POST /skill-proofs/{assessment_id}/submit` response (`201`):
```json
{
  "submission_id": 4,
  "assessment_id": 1,
  "score_pct": 80.0,
  "passed": true,
  "skill_upgraded_to": "assessed",
  "badge_label": "Platform Demo Assessment",
  "feedback": "Passed! Canva has been marked Assessed (Demo) on your Skill Passport."
}
```

---

## 8. Applications Module (`MOD-APP`)

| Method | Endpoint | Purpose | Role | Status Codes |
| --- | --- | --- | --- | --- |
| `POST` | `/applications` | Submit guided application (blocks duplicates via `UNIQUE(gig_id, student_id)`) | `student` | `201`, `403`, `404`, `409`, `422` |
| `GET` | `/students/{student_id}/applications` | Student Application Tracker with escrow & work status summary | Owner `student` / `admin` | `200`, `403`, `404` |
| `GET` | `/gigs/{gig_id}/applicants` | Employer ranked applicant list sorted by Match Fit descending | Owner `employer` / `admin` | `200`, `403`, `404` |
| `GET` | `/applications/{application_id}/detail` | Full applicant profile + projects + match breakdown + pitch | Owner `employer` / owner `student` / `admin` | `200`, `403`, `404` |
| `PATCH` | `/applications/{application_id}/status` | Validated FSM transition; transitioning to `assigned` atomically creates `work_assignments`, `escrow_records` (`held`), `payment_records` (`pending`), and `audit_logs` | Owner `employer` | `200`, `403`, `404`, `409`, `422` |

**Valid Application FSM Transitions:**
- `applied` → `shortlisted` | `rejected`
- `shortlisted` → `assigned` | `rejected`
- `assigned` → `completed` *(usually via work completion endpoint)*
- All other transitions (e.g., `rejected → completed`, `completed → applied`) → **`409 Conflict`**.

---

## 9. Work Management Module (`MOD-WRK`)

| Method | Endpoint | Purpose | Role | Status Codes |
| --- | --- | --- | --- | --- |
| `GET` | `/employers/{employer_id}/work-payments` | Consolidated employer table of assigned/completed work, escrow, and payment records | Owner `employer` | `200`, `403`, `404` |
| `GET` | `/work-assignments/{work_id}` | Fetch work assignment status & deliverable note | Owner `student` / owner `employer` / `admin` | `200`, `403`, `404` |
| `PATCH` | `/work-assignments/{work_id}` | Student sets `submitted` + note; Employer sets `completed` (also updates `applications.status = completed` + audit log) | `student` (`submitted` only) / owner `employer` (`completed` only) | `200`, `403`, `404`, `409`, `422` |

---

## 10. Escrow Module (`MOD-ESC`)

| Method | Endpoint | Purpose | Role | Status Codes |
| --- | --- | --- | --- | --- |
| `GET` | `/escrow/{escrow_id}` | Inspect simulated escrow record | Owner `student` / owner `employer` / `admin` | `200`, `403`, `404` |
| `PATCH` | `/escrow/{escrow_id}` | Backend-controlled simulated escrow transition (`held` → `released` or `refunded`) + append-only audit log | **Owner `employer` or `admin` ONLY (`student` → `403`)** | `200`, `403`, `404`, `409`, `422` |

*Constraint:* Students attempting `PATCH /escrow/{escrow_id}` ALWAYS receive **`403 Forbidden`** (`"Students cannot release or modify escrow records."`).

---

## 11. Payments & Earnings Module (`MOD-PAY` + `MOD-DSH`)

| Method | Endpoint | Purpose | Role | Status Codes |
| --- | --- | --- | --- | --- |
| `GET` | `/payments/{payment_id}` | Inspect simulated payment record | Owner `student` / owner `employer` / `admin` | `200`, `403`, `404` |
| `PATCH` | `/payments/{payment_id}` | Forward-only simulated status update (`pending` → `processing` → `paid`). On `paid`, atomically inserts `earnings_history` + `audit_logs` | **Owner `employer` or `admin` ONLY (`student` → `403`)** | `200`, `403`, `404`, `409`, `422` |
| `GET` | `/students/{student_id}/earnings` | Aggregated `paid_inr`, `pending_inr`, `escrow_held_inr`, `completed_gigs`, `earning_goal_inr`, milestone `%`, category breakdown, payment history | Owner `student` / `admin` | `200`, `403`, `404` |

`PATCH /payments/{payment_id}` request:
```json
{ "status": "paid", "reference_note": "DEMO-TXN-001" }
```
*Guard:* Reverting `paid → pending` or `processing → pending` returns `409 Conflict`. Marking `paid` before simulated escrow is `released` returns `409 Conflict` (unless released atomically beforehand by the employer workflow). Zero bank/UPI/card fields accepted or stored.

---

## 12. Dashboard Module (`MOD-DSH`)

| Method | Endpoint | Purpose | Role | Status Codes |
| --- | --- | --- | --- | --- |
| `GET` | `/dashboard/student/{student_id}` | First-₹500 progress, completeness `%`, top 3 recommended gigs, recent applications | Owner `student` / `admin` | `200`, `403`, `404` |
| `GET` | `/dashboard/employer/{employer_id}` | Active gigs, applicant counts, pending reviews, held simulated escrow total, recent applicants | Owner `employer` / `admin` | `200`, `403`, `404` |

---

## 13. Admin, Trust & Audit Logs Module (`MOD-ADM` + `MOD-AUD`, P1/P0)

| Method | Endpoint | Purpose | Role | Status Codes |
| --- | --- | --- | --- | --- |
| `GET` | `/admin/reviews` | Flagged/reported gigs queue + simulated employer verification status *(P1)* | `admin` | `200`, `403` |
| `PATCH` | `/admin/gigs/{gig_id}` | Update `review_status` (`active` / `under_review` / `flagged_hidden`) + audit log *(P1)* | `admin` | `200`, `403`, `404`, `422` |
| `GET` | `/admin/trust-summary` | Counts of active gigs, risk tiers, open reports, triggered rule frequency *(P1)* | `admin` | `200`, `403` |
| `GET` | `/admin/audit-logs` | Paginated append-only audit log entries (`entity_type`, `action` filters) | `admin` | `200`, `403` |
