# Data Dictionary — st.GigHouse

**Document Phase:** SDLC Phase 2 — Design Engineering  
**Status:** Draft for Phase-Gate Review  
**Database Engine:** **MySQL 8.x** | Storage Engine: **`InnoDB`** | Charset/Collation: **`utf8mb4` / `utf8mb4_unicode_ci`**  
**Note:** Design specification only (no SQL DDL scripts or ORM code generated in Phase 2). Actual migrations will be authored via **Alembic** in Phase 4.  
**Data Safety Rule:** **Zero** password hashes (demo role switcher only), bank account numbers, card details, UPI PINs, OTPs, or Aadhaar/PAN columns exist in this schema.

---

## Domain Coverage Checklist (All 12 Phase 1 Domains)

1. User accounts & roles → `users`
2. Student profiles → `student_profiles`, `student_projects`
3. Skills & proficiency levels → `skills`, `student_skills`
4. Gigs & required skills → `gigs`, `gig_required_skills`
5. Applications → `applications`
6. Proof-of-Skill assessments → `skill_proof_assessments`
7. Assessment submissions & results → `skill_proof_submissions`
8. Employer verification → `employers` (simulated verification status & review metadata)
9. Escrow records → `escrow_records`
10. Payment records → `payment_records`
11. Earnings history → `earnings_history`
12. Audit logs → `audit_logs`
*(Plus supporting MVP entities: `work_assignments` and `gig_reports`.)*

---

## Table Specifications

### 1. `users`
Stores demo/platform identity and role separation (extensible for real auth post-hackathon without structural rework).

| Column | MySQL Type | Null | Key / Constraint | Description |
| --- | --- | --- | --- | --- |
| `id` | `BIGINT UNSIGNED` | NO | PK, `AUTO_INCREMENT` | Unique user identifier |
| `full_name` | `VARCHAR(120)` | NO | — | Display name |
| `email` | `VARCHAR(180)` | NO | `UNIQUE` | Demo/placeholder email (e.g., `aarav@demo.stgighouse.local`) |
| `role` | `VARCHAR(20)` | NO | `CHECK` (`student`, `employer`, `admin`) | Platform role |
| `is_demo` | `TINYINT(1)` | NO | Default `1` | Flags seeded/simulated accounts |
| `created_at` | `DATETIME(3)` | NO | Default UTC now | Record creation timestamp |
| `updated_at` | `DATETIME(3)` | NO | On update UTC now | Last update timestamp |

**Indexes:** `idx_users_role (role)`, `uq_users_email (email)`.

---

### 2. `student_profiles`
Student Skill Passport metadata and earning milestone target.

| Column | MySQL Type | Null | Key / Constraint | Description |
| --- | --- | --- | --- | --- |
| `id` | `BIGINT UNSIGNED` | NO | PK, `AUTO_INCREMENT` | Student profile ID |
| `user_id` | `BIGINT UNSIGNED` | NO | FK → `users(id)`, `UNIQUE` | 1:1 link to user account |
| `academic_year` | `VARCHAR(30)` | NO | — | e.g., `1st Year`, `2nd Year` |
| `branch` | `VARCHAR(100)` | NO | — | e.g., `B.Tech CSE` |
| `bio` | `TEXT` | YES | — | Short profile summary used by semantic matcher |
| `experience_level` | `VARCHAR(20)` | NO | `CHECK` (`beginner`, `intermediate`, `advanced`) | Self-selected experience tier |
| `availability_hours_per_week` | `INT UNSIGNED` | NO | `CHECK (<= 60)` | Weekly hours available |
| `preferred_schedule` | `VARCHAR(80)` | YES | — | e.g., `Weekends & evenings` |
| `interests_json` | `JSON` | YES | — | Array of interest tags |
| `earning_goal_inr` | `DECIMAL(10,2)` | NO | Default `500.00`, `> 0` | Target milestone (default ₹500) |
| `created_at` | `DATETIME(3)` | NO | — | Created timestamp |
| `updated_at` | `DATETIME(3)` | NO | — | Updated timestamp |

**Indexes:** `uq_student_user (user_id)`, `idx_student_exp (experience_level)`.

---

### 3. `student_projects`
Academic or personal portfolio evidence for zero-experience beginners.

| Column | MySQL Type | Null | Key / Constraint | Description |
| --- | --- | --- | --- | --- |
| `id` | `BIGINT UNSIGNED` | NO | PK, `AUTO_INCREMENT` | Project ID |
| `student_id` | `BIGINT UNSIGNED` | NO | FK → `student_profiles(id)` `ON DELETE CASCADE` | Owning student |
| `title` | `VARCHAR(140)` | NO | — | Project title |
| `description` | `TEXT` | NO | — | Brief description & outcome |
| `skills_used_json` | `JSON` | NO | — | Array of skill names |
| `project_url` | `VARCHAR(500)` | YES | Optional `http(s)` validation | Demo/GitHub/Canva link |
| `created_at` | `DATETIME(3)` | NO | — | Created timestamp |

**Indexes:** `idx_student_projects_student (student_id)`.

---

### 4. `skills`
Canonical skill catalog supporting synonym normalization.

| Column | MySQL Type | Null | Key / Constraint | Description |
| --- | --- | --- | --- | --- |
| `id` | `BIGINT UNSIGNED` | NO | PK, `AUTO_INCREMENT` | Skill ID |
| `name` | `VARCHAR(80)` | NO | `UNIQUE` | Canonical display name (e.g., `Canva`) |
| `normalized_name` | `VARCHAR(80)` | NO | `UNIQUE` | Lowercase trimmed key (e.g., `canva`) |
| `category` | `VARCHAR(50)` | NO | — | e.g., `Design`, `Data`, `Development`, `Content` |
| `synonyms_json` | `JSON` | YES | — | Array of alias strings (e.g., `["canva design"]`) |

**Indexes:** `uq_skills_norm (normalized_name)`, `idx_skills_category (category)`.

---

### 5. `student_skills`
Join entity mapping students to skills, proficiency, and `self_reported` vs `assessed` source.

| Column | MySQL Type | Null | Key / Constraint | Description |
| --- | --- | --- | --- | --- |
| `id` | `BIGINT UNSIGNED` | NO | PK, `AUTO_INCREMENT` | Student-skill ID |
| `student_id` | `BIGINT UNSIGNED` | NO | FK → `student_profiles(id)` `ON DELETE CASCADE` | Student |
| `skill_id` | `BIGINT UNSIGNED` | NO | FK → `skills(id)` | Canonical skill |
| `proficiency` | `VARCHAR(20)` | NO | `CHECK` (`beginner`, `intermediate`, `advanced`) | Skill level |
| `source` | `VARCHAR(20)` | NO | `CHECK` (`self_reported`, `assessed`) | Evidence distinction |
| `assessed_at` | `DATETIME(3)` | YES | — | Populated when passed Proof-of-Skill (P1) |
| `created_at` | `DATETIME(3)` | NO | — | Created timestamp |

**Constraints / Indexes:** `UNIQUE uq_student_skill (student_id, skill_id)`, `idx_student_skills_skill (skill_id)`.

---

### 6. `employers`
Employer profile + **Simulated Employer Verification** fields (`FR-031`).

| Column | MySQL Type | Null | Key / Constraint | Description |
| --- | --- | --- | --- | --- |
| `id` | `BIGINT UNSIGNED` | NO | PK, `AUTO_INCREMENT` | Employer ID |
| `user_id` | `BIGINT UNSIGNED` | NO | FK → `users(id)`, `UNIQUE` | 1:1 link to user |
| `organization_name` | `VARCHAR(140)` | NO | — | Display business/club name |
| `organization_type` | `VARCHAR(60)` | NO | — | e.g., `Campus Club`, `Local Business`, `Startup` |
| `description` | `TEXT` | YES | — | Used in Trust Intelligence completeness rule |
| `contact_info_present` | `TINYINT(1)` | NO | Default `1` | Indicator flag only (no private phone stored) |
| `verification_status` | `VARCHAR(24)` | NO | `CHECK` (`unverified`, `pending_review`, `demo_verified`) | **Simulated demo verification status** |
| `verification_note` | `VARCHAR(255)` | YES | — | Moderator note |
| `verified_at` | `DATETIME(3)` | YES | — | Timestamp of simulated verification update |
| `is_simulated` | `TINYINT(1)` | NO | Default `1` | Always explicit demo indicator |
| `created_at` | `DATETIME(3)` | NO | — | Created timestamp |
| `updated_at` | `DATETIME(3)` | NO | — | Updated timestamp |

**Indexes:** `uq_employer_user (user_id)`, `idx_employer_verif (verification_status)`.

---

### 7. `gigs`
Micro-gig listings with budget (INR), scope, lifecycle status, moderation status, and cached Trust Intelligence output.

| Column | MySQL Type | Null | Key / Constraint | Description |
| --- | --- | --- | --- | --- |
| `id` | `BIGINT UNSIGNED` | NO | PK, `AUTO_INCREMENT` | Gig ID |
| `employer_id` | `BIGINT UNSIGNED` | NO | FK → `employers(id)` | Listing owner |
| `title` | `VARCHAR(160)` | NO | — | Concise gig title |
| `category` | `VARCHAR(60)` | NO | — | e.g., `Design`, `Data`, `Content`, `Tech` |
| `description` | `TEXT` | NO | — | Full scope used by `all-MiniLM-L6-v2` matcher & trust rules |
| `deliverables` | `TEXT` | NO | — | Clear expected outputs |
| `budget_inr` | `DECIMAL(10,2)` | NO | `CHECK (> 0)` | Fixed gig pay in ₹ |
| `duration_days` | `INT UNSIGNED` | NO | `CHECK (> 0)` | Expected turnaround |
| `required_hours_per_week` | `INT UNSIGNED` | NO | `CHECK (> 0 AND <= 60)` | Availability benchmark |
| `required_experience` | `VARCHAR(20)` | NO | `CHECK` (`beginner`, `intermediate`, `advanced`) | Experience requirement |
| `is_beginner_friendly` | `TINYINT(1)` | NO | Default `0` | Beginner filter flag |
| `status` | `VARCHAR(20)` | NO | `CHECK` (`active`, `closed`) | Employer lifecycle state |
| `review_status` | `VARCHAR(24)` | NO | `CHECK` (`active`, `under_review`, `flagged_hidden`) | Admin moderation state |
| `risk_level` | `VARCHAR(16)` | NO | `CHECK` (`low`, `caution`, `high`) | Cached rule-based risk level (P1) |
| `risk_indicators_json` | `JSON` | YES | — | Array of neutral rule explanations |
| `is_simulated` | `TINYINT(1)` | NO | Default `1` | Explicit demo badge |
| `created_at` | `DATETIME(3)` | NO | — | Created timestamp |
| `updated_at` | `DATETIME(3)` | NO | — | Updated timestamp |

**Indexes:** `idx_gigs_employer (employer_id)`, `idx_gigs_visibility (status, review_status)`, `idx_gigs_category_exp (category, required_experience)`, `idx_gigs_budget (budget_inr)`, `idx_gigs_beginner (is_beginner_friendly)`.

---

### 8. `gig_required_skills`
Join table connecting gigs to canonical required skills and optional minimum proficiency.

| Column | MySQL Type | Null | Key / Constraint | Description |
| --- | --- | --- | --- | --- |
| `id` | `BIGINT UNSIGNED` | NO | PK, `AUTO_INCREMENT` | Row ID |
| `gig_id` | `BIGINT UNSIGNED` | NO | FK → `gigs(id)` `ON DELETE CASCADE` | Target gig |
| `skill_id` | `BIGINT UNSIGNED` | NO | FK → `skills(id)` | Canonical skill |
| `min_proficiency` | `VARCHAR(20)` | NO | `CHECK` (`beginner`, `intermediate`, `advanced`) | Required proficiency level |
| `is_mandatory` | `TINYINT(1)` | NO | Default `1` | Distinguishes required vs. preferred |

**Constraints / Indexes:** `UNIQUE uq_gig_skill (gig_id, skill_id)`, `idx_gig_skills_skill (skill_id)`.

---

### 9. `applications`
Student applications with duplicate prevention and validated FSM status.

| Column | MySQL Type | Null | Key / Constraint | Description |
| --- | --- | --- | --- | --- |
| `id` | `BIGINT UNSIGNED` | NO | PK, `AUTO_INCREMENT` | Application ID |
| `gig_id` | `BIGINT UNSIGNED` | NO | FK → `gigs(id)` | Target gig |
| `student_id` | `BIGINT UNSIGNED` | NO | FK → `student_profiles(id)` | Applicant student |
| `project_id` | `BIGINT UNSIGNED` | YES | FK → `student_projects(id)` `ON DELETE SET NULL` | Optional highlighted project |
| `pitch_note` | `TEXT` | NO | — | Guided application message |
| `match_score_snapshot` | `DECIMAL(5,2)` | NO | `CHECK (0–100)` | Hybrid Match Fit (`0–100`) at apply time |
| `status` | `VARCHAR(20)` | NO | `CHECK` (`applied`, `shortlisted`, `rejected`, `assigned`, `completed`) | Validated FSM status |
| `employer_note` | `VARCHAR(500)` | YES | — | Optional employer feedback |
| `applied_at` | `DATETIME(3)` | NO | — | Submission timestamp |
| `updated_at` | `DATETIME(3)` | NO | — | Last transition timestamp |

**Constraints / Indexes:** `UNIQUE uq_app_gig_student (gig_id, student_id)` *(prevents duplicates)*, `idx_app_student (student_id, status)`, `idx_app_gig (gig_id, status)`.

---

### 10. `work_assignments`
Tracks deliverable execution after an application transitions to `assigned`.

| Column | MySQL Type | Null | Key / Constraint | Description |
| --- | --- | --- | --- | --- |
| `id` | `BIGINT UNSIGNED` | NO | PK, `AUTO_INCREMENT` | Assignment ID |
| `application_id` | `BIGINT UNSIGNED` | NO | FK → `applications(id)`, `UNIQUE` | 1:1 link to assigned application |
| `deliverable_summary` | `TEXT` | YES | — | Expected deliverable recap |
| `submission_note` | `TEXT` | YES | — | Student deliverable note/demo link |
| `status` | `VARCHAR(20)` | NO | `CHECK` (`in_progress`, `submitted`, `completed`) | Work lifecycle status |
| `assigned_at` | `DATETIME(3)` | NO | — | Assignment timestamp |
| `submitted_at` | `DATETIME(3)` | YES | — | Student submission timestamp |
| `completed_at` | `DATETIME(3)` | YES | — | Employer confirmation timestamp |

**Indexes:** `uq_work_app (application_id)`, `idx_work_status (status)`.

---

### 11. `escrow_records`
Backend-controlled **Simulated Escrow Protection** (`FR-030`). Students have **read-only** access (`403` on mutations).

| Column | MySQL Type | Null | Key / Constraint | Description |
| --- | --- | --- | --- | --- |
| `id` | `BIGINT UNSIGNED` | NO | PK, `AUTO_INCREMENT` | Escrow record ID |
| `work_assignment_id` | `BIGINT UNSIGNED` | NO | FK → `work_assignments(id)`, `UNIQUE` | 1:1 with work assignment |
| `gig_id` | `BIGINT UNSIGNED` | NO | FK → `gigs(id)` | Related gig |
| `student_id` | `BIGINT UNSIGNED` | NO | FK → `student_profiles(id)` | Beneficiary student |
| `employer_id` | `BIGINT UNSIGNED` | NO | FK → `employers(id)` | Funding (simulated) employer |
| `amount_inr` | `DECIMAL(10,2)` | NO | `CHECK (> 0)` | Held simulated amount (₹) |
| `status` | `VARCHAR(20)` | NO | `CHECK` (`held`, `released`, `refunded`) | Backend-controlled FSM state |
| `is_simulated` | `TINYINT(1)` | NO | Default `1` | Always `1` (no real money held) |
| `released_at` | `DATETIME(3)` | YES | — | Set when transitioned to `released` |
| `refunded_at` | `DATETIME(3)` | YES | — | Set when transitioned to `refunded` |
| `created_at` | `DATETIME(3)` | NO | — | Created atomically on assign |
| `updated_at` | `DATETIME(3)` | NO | — | Updated timestamp |

**Indexes:** `uq_escrow_work (work_assignment_id)`, `idx_escrow_student_status (student_id, status)`, `idx_escrow_employer (employer_id)`.

---

### 12. `payment_records`
**Simulated Payment-Status Tracking** (`FR-021`). Zero bank/UPI/card fields.

| Column | MySQL Type | Null | Key / Constraint | Description |
| --- | --- | --- | --- | --- |
| `id` | `BIGINT UNSIGNED` | NO | PK, `AUTO_INCREMENT` | Payment record ID |
| `escrow_record_id` | `BIGINT UNSIGNED` | NO | FK → `escrow_records(id)`, `UNIQUE` | 1:1 with escrow record |
| `student_id` | `BIGINT UNSIGNED` | NO | FK → `student_profiles(id)` | Recipient student |
| `employer_id` | `BIGINT UNSIGNED` | NO | FK → `employers(id)` | Payer employer (simulated) |
| `gig_id` | `BIGINT UNSIGNED` | NO | FK → `gigs(id)` | Related gig |
| `amount_inr` | `DECIMAL(10,2)` | NO | `CHECK (> 0)` | Simulated payout amount (₹) |
| `status` | `VARCHAR(20)` | NO | `CHECK` (`pending`, `processing`, `paid`) | Validated forward-only status |
| `reference_note` | `VARCHAR(120)` | YES | — | Demo note (e.g., `DEMO-TXN-001`) |
| `is_simulated` | `TINYINT(1)` | NO | Default `1` | Always `1` |
| `paid_at` | `DATETIME(3)` | YES | — | Set on transition to `paid` |
| `created_at` | `DATETIME(3)` | NO | — | Created atomically on assign |
| `updated_at` | `DATETIME(3)` | NO | — | Updated timestamp |

**Indexes:** `uq_payment_escrow (escrow_record_id)`, `idx_payment_student_status (student_id, status)`, `idx_payment_employer (employer_id)`.

---

### 13. `earnings_history`
Immutable snapshot ledger row inserted **once** when a simulated payment transitions to `paid` (powers reliable ₹500 milestone and Recharts historical summaries).

| Column | MySQL Type | Null | Key / Constraint | Description |
| --- | --- | --- | --- | --- |
| `id` | `BIGINT UNSIGNED` | NO | PK, `AUTO_INCREMENT` | Ledger entry ID |
| `student_id` | `BIGINT UNSIGNED` | NO | FK → `student_profiles(id)` | Student earner |
| `payment_record_id` | `BIGINT UNSIGNED` | NO | FK → `payment_records(id)`, `UNIQUE` | Prevents double-counting |
| `gig_id` | `BIGINT UNSIGNED` | NO | FK → `gigs(id)` | Source gig |
| `gig_title_snapshot` | `VARCHAR(160)` | NO | — | Historical title snapshot |
| `category_snapshot` | `VARCHAR(60)` | NO | — | Historical category snapshot |
| `amount_inr` | `DECIMAL(10,2)` | NO | `CHECK (> 0)` | Recorded ₹ earned (simulated) |
| `is_simulated` | `TINYINT(1)` | NO | Default `1` | Always `1` |
| `recorded_at` | `DATETIME(3)` | NO | — | Timestamp of `paid` confirmation |

**Indexes:** `uq_earnings_payment (payment_record_id)`, `idx_earnings_student_date (student_id, recorded_at)`.

---

### 14. `skill_proof_assessments` *(P1)*
Predefined Proof-of-Skill microtasks linked to canonical skills.

| Column | MySQL Type | Null | Key / Constraint | Description |
| --- | --- | --- | --- | --- |
| `id` | `BIGINT UNSIGNED` | NO | PK, `AUTO_INCREMENT` | Assessment ID |
| `skill_id` | `BIGINT UNSIGNED` | NO | FK → `skills(id)` | Target skill |
| `title` | `VARCHAR(140)` | NO | — | e.g., `Canva Design Basics` |
| `description` | `TEXT` | NO | — | Short instructions |
| `questions_json` | `JSON` | NO | — | Questions & option definitions (answers omitted in GET) |
| `answer_key_json` | `JSON` | NO | — | Correct answers (server-side only, never returned by API) |
| `pass_threshold_pct` | `DECIMAL(5,2)` | NO | Default `70.00` | Pass threshold (`0–100`) |
| `duration_minutes` | `INT UNSIGNED` | NO | Default `2` | Estimated completion time |
| `is_active` | `TINYINT(1)` | NO | Default `1` | Visibility flag |

**Indexes:** `idx_assessments_skill (skill_id)`.

---

### 15. `skill_proof_submissions` *(P1)*
Tracks student microtask attempts, deterministic scores, and pass/fail results.

| Column | MySQL Type | Null | Key / Constraint | Description |
| --- | --- | --- | --- | --- |
| `id` | `BIGINT UNSIGNED` | NO | PK, `AUTO_INCREMENT` | Submission ID |
| `assessment_id` | `BIGINT UNSIGNED` | NO | FK → `skill_proof_assessments(id)` | Microtask taken |
| `student_id` | `BIGINT UNSIGNED` | NO | FK → `student_profiles(id)` | Submitting student |
| `answers_json` | `JSON` | NO | — | Submitted responses |
| `score_pct` | `DECIMAL(5,2)` | NO | `CHECK (0–100)` | Computed percentage |
| `passed` | `TINYINT(1)` | NO | — | `1` if `score_pct >= pass_threshold_pct` |
| `submitted_at` | `DATETIME(3)` | NO | — | Submission timestamp |

**Indexes:** `idx_proof_sub_student (student_id, assessment_id)`.

---

### 16. `gig_reports` *(P1)*
Lightweight student reports feeding Admin Listing Review.

| Column | MySQL Type | Null | Key / Constraint | Description |
| --- | --- | --- | --- | --- |
| `id` | `BIGINT UNSIGNED` | NO | PK, `AUTO_INCREMENT` | Report ID |
| `gig_id` | `BIGINT UNSIGNED` | NO | FK → `gigs(id)` | Reported gig |
| `reporter_user_id` | `BIGINT UNSIGNED` | NO | FK → `users(id)` | Submitting user |
| `reason` | `VARCHAR(40)` | NO | `CHECK` (`upfront_fee`, `unrealistic_pay`, `missing_employer_info`, `unsafe_payment_request`, `other`) | Structured reason |
| `details` | `VARCHAR(500)` | YES | — | Optional student explanation |
| `status` | `VARCHAR(20)` | NO | `CHECK` (`open`, `reviewed`, `dismissed`) | Moderation state |
| `created_at` | `DATETIME(3)` | NO | — | Report timestamp |

**Indexes:** `idx_reports_gig_status (gig_id, status)`.

---

### 17. `audit_logs`
Append-only audit trail for critical escrow, payment, application, employer verification, and moderation transitions (`FR-032`).

| Column | MySQL Type | Null | Key / Constraint | Description |
| --- | --- | --- | --- | --- |
| `id` | `BIGINT UNSIGNED` | NO | PK, `AUTO_INCREMENT` | Audit entry ID |
| `actor_user_id` | `BIGINT UNSIGNED` | YES | FK → `users(id)` `ON DELETE SET NULL` | User performing action |
| `actor_role` | `VARCHAR(20)` | NO | `CHECK` (`student`, `employer`, `admin`, `system`) | Role at action time |
| `entity_type` | `VARCHAR(40)` | NO | — | e.g., `application`, `escrow`, `payment`, `gig`, `employer` |
| `entity_id` | `BIGINT UNSIGNED` | NO | — | Target record PK |
| `action` | `VARCHAR(60)` | NO | — | e.g., `escrow_released`, `payment_marked_paid`, `gig_hidden` |
| `previous_state` | `VARCHAR(40)` | YES | — | State prior to mutation |
| `new_state` | `VARCHAR(40)` | NO | — | State after mutation |
| `note` | `VARCHAR(500)` | YES | — | Optional reason/reference note |
| `created_at` | `DATETIME(3)` | NO | — | Immutable UTC timestamp |

**Indexes:** `idx_audit_entity (entity_type, entity_id)`, `idx_audit_created (created_at)`.  
**Invariant:** Application code exposes **no** `UPDATE` or `DELETE` operations on `audit_logs`.

---

## Key Validation & Transactional Rules Summary

1. **Duplicate Prevention:** `UNIQUE(gig_id, student_id)` on `applications`; `UNIQUE(payment_record_id)` on `earnings_history`.
2. **Atomic Assignment Transaction:** `applications.status = 'assigned'` + insert `work_assignments` (`in_progress`) + insert `escrow_records` (`held`) + insert `payment_records` (`pending`) + insert `audit_logs` in **one MySQL `InnoDB` transaction**.
3. **Atomic Paid Transition:** `payment_records.status = 'paid'` + insert `earnings_history` + insert `audit_logs` in **one transaction**.
4. **Embedding Storage Note:** Per Phase 1 decision, **no vector database** is added; `all-MiniLM-L6-v2` embeddings for ~15–25 gigs are computed/cached in memory at runtime (optional JSON column deferred unless startup profiling demands it).
