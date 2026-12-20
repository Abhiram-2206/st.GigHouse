# Entity Relationship Diagram — st.GigHouse

**Document Phase:** SDLC Phase 2 — Design Engineering  
**Status:** Draft for Phase-Gate Review  
**Database:** **MySQL 8.x (`InnoDB`, `utf8mb4`)** — see [data-dictionary.md](./data-dictionary.md) for full column types, constraints, and indexes.

---

```mermaid
erDiagram
    USERS ||--o| STUDENT_PROFILES : "has profile (role=student)"
    USERS ||--o| EMPLOYERS : "has profile (role=employer)"
    USERS ||--o{ GIG_REPORTS : "submits"
    USERS ||--o{ AUDIT_LOGS : "acts in"

    STUDENT_PROFILES ||--o{ STUDENT_PROJECTS : "showcases"
    STUDENT_PROFILES ||--o{ STUDENT_SKILLS : "lists"
    STUDENT_PROFILES ||--o{ APPLICATIONS : "submits"
    STUDENT_PROFILES ||--o{ SKILL_PROOF_SUBMISSIONS : "attempts"
    STUDENT_PROFILES ||--o{ ESCROW_RECORDS : "beneficiary of"
    STUDENT_PROFILES ||--o{ PAYMENT_RECORDS : "payee of"
    STUDENT_PROFILES ||--o{ EARNINGS_HISTORY : "earns"

    SKILLS ||--o{ STUDENT_SKILLS : "referenced by"
    SKILLS ||--o{ GIG_REQUIRED_SKILLS : "required by"
    SKILLS ||--o{ SKILL_PROOF_ASSESSMENTS : "assessed by"

    EMPLOYERS ||--o{ GIGS : "publishes"
    EMPLOYERS ||--o{ ESCROW_RECORDS : "funds (simulated)"
    EMPLOYERS ||--o{ PAYMENT_RECORDS : "pays (simulated)"

    GIGS ||--o{ GIG_REQUIRED_SKILLS : "requires"
    GIGS ||--o{ APPLICATIONS : "receives"
    GIGS ||--o{ GIG_REPORTS : "flagged by"
    GIGS ||--o{ ESCROW_RECORDS : "covered by"
    GIGS ||--o{ PAYMENT_RECORDS : "settled via"
    GIGS ||--o{ EARNINGS_HISTORY : "source of"

    STUDENT_PROJECTS ||--o{ APPLICATIONS : "optional evidence"

    APPLICATIONS ||--o| WORK_ASSIGNMENTS : "creates when assigned"
    WORK_ASSIGNMENTS ||--o| ESCROW_RECORDS : "holds (simulated)"
    ESCROW_RECORDS ||--o| PAYMENT_RECORDS : "tracks"
    PAYMENT_RECORDS ||--o| EARNINGS_HISTORY : "records when paid"

    SKILL_PROOF_ASSESSMENTS ||--o{ SKILL_PROOF_SUBMISSIONS : "receives"

    USERS {
        bigint id PK
        varchar full_name
        varchar email UK
        varchar role
        tinyint is_demo
    }
    STUDENT_PROFILES {
        bigint id PK
        bigint user_id FK, UK
        varchar academic_year
        varchar branch
        varchar experience_level
        int availability_hours_per_week
        decimal earning_goal_inr
    }
    STUDENT_PROJECTS {
        bigint id PK
        bigint student_id FK
        varchar title
        json skills_used_json
        varchar project_url
    }
    SKILLS {
        bigint id PK
        varchar name UK
        varchar normalized_name UK
        varchar category
        json synonyms_json
    }
    STUDENT_SKILLS {
        bigint id PK
        bigint student_id FK
        bigint skill_id FK
        varchar proficiency
        varchar source
        datetime assessed_at
    }
    EMPLOYERS {
        bigint id PK
        bigint user_id FK, UK
        varchar organization_name
        varchar verification_status
        tinyint is_simulated
    }
    GIGS {
        bigint id PK
        bigint employer_id FK
        varchar title
        varchar category
        decimal budget_inr
        int required_hours_per_week
        varchar required_experience
        tinyint is_beginner_friendly
        varchar status
        varchar review_status
        varchar risk_level
    }
    GIG_REQUIRED_SKILLS {
        bigint id PK
        bigint gig_id FK
        bigint skill_id FK
        varchar min_proficiency
        tinyint is_mandatory
    }
    APPLICATIONS {
        bigint id PK
        bigint gig_id FK
        bigint student_id FK
        bigint project_id FK
        decimal match_score_snapshot
        varchar status
    }
    WORK_ASSIGNMENTS {
        bigint id PK
        bigint application_id FK, UK
        varchar status
        datetime completed_at
    }
    ESCROW_RECORDS {
        bigint id PK
        bigint work_assignment_id FK, UK
        bigint student_id FK
        bigint employer_id FK
        decimal amount_inr
        varchar status
        tinyint is_simulated
    }
    PAYMENT_RECORDS {
        bigint id PK
        bigint escrow_record_id FK, UK
        bigint student_id FK
        bigint employer_id FK
        decimal amount_inr
        varchar status
        varchar reference_note
        tinyint is_simulated
    }
    EARNINGS_HISTORY {
        bigint id PK
        bigint student_id FK
        bigint payment_record_id FK, UK
        decimal amount_inr
        datetime recorded_at
    }
    SKILL_PROOF_ASSESSMENTS {
        bigint id PK
        bigint skill_id FK
        varchar title
        decimal pass_threshold_pct
    }
    SKILL_PROOF_SUBMISSIONS {
        bigint id PK
        bigint assessment_id FK
        bigint student_id FK
        decimal score_pct
        tinyint passed
    }
    GIG_REPORTS {
        bigint id PK
        bigint gig_id FK
        bigint reporter_user_id FK
        varchar reason
        varchar status
    }
    AUDIT_LOGS {
        bigint id PK
        bigint actor_user_id FK
        varchar actor_role
        varchar entity_type
        bigint entity_id
        varchar action
        varchar previous_state
        varchar new_state
        datetime created_at
    }
```

---

## Key Cardinality Highlights
- **1 : 1** — `users ↔ student_profiles`, `users ↔ employers`, `applications ↔ work_assignments`, `work_assignments ↔ escrow_records`, `escrow_records ↔ payment_records`, `payment_records ↔ earnings_history`.
- **1 : N** — `employers → gigs`, `student_profiles → student_projects`, `gigs → applications`, `gigs → gig_reports`, `skill_proof_assessments → skill_proof_submissions`.
- **M : N (resolved via join tables)** — `student_profiles ↔ skills` (`student_skills`), `gigs ↔ skills` (`gig_required_skills`).
- **Composite Uniqueness** — `student_skills(student_id, skill_id)`, `gig_required_skills(gig_id, skill_id)`, `applications(gig_id, student_id)`.
