# Sequence Diagrams — st.GigHouse

**Document Phase:** SDLC Phase 3 — Software Architecture Engineering  
**Status:** Draft for Phase-Gate Review

---

## 1. Hybrid AI Gig Recommendation & Explanation (`FR-009`–`FR-012`)

```mermaid
sequenceDiagram
    actor Student
    participant UI as React + TanStack Query
    participant API as FastAPI Route
    participant Match as Hybrid Matcher (all-MiniLM-L6-v2)
    participant Repo as SQLAlchemy Repositories
    participant DB as MySQL 8.x (InnoDB)

    Student->>UI: Open "Find Gigs" or "Gig Details"
    UI->>API: GET /api/matching/explain/{student_id}/{gig_id}
    API->>Repo: Fetch student profile, skills, projects & gig
    Repo->>DB: Parameterized SELECT
    DB-->>Repo: Student + Gig records
    Repo-->>API: Domain objects
    API->>Match: score_pair(student, gig, weights)
    Match->>Match: Normalize synonyms & compute Skill Coverage (0–100)
    Match->>Match: Encode / lookup cached MiniLM embeddings + Cosine (0–100)
    Match->>Match: Evaluate Availability & Experience compatibility (0–100)
    Match->>Match: Weighted sum (0.40/0.30/0.15/0.15) + missing skills + bullets
    Match-->>API: MatchExplanation (fit score only, not hiring probability)
    API-->>UI: 200 OK JSON
    UI-->>Student: Render score bars, matched/missing skills & disclaimer
```

---

## 2. Guided Application & Duplicate Prevention (`FR-013`, `FR-014`)

```mermaid
sequenceDiagram
    actor Student
    participant UI as Guided Apply Modal (RHF + Zod)
    participant API as FastAPI Route
    participant Svc as Application Service
    participant DB as MySQL 8.x (InnoDB)

    Student->>UI: Edit pitch note & click Submit
    UI->>UI: Validate pitch via Zod (min 15 chars)
    UI->>API: POST /api/applications (X-Demo-Role: student)
    API->>Svc: submit_application(actor, payload)
    Svc->>DB: Check gig active & not hidden + insert row
    alt Duplicate (UNIQUE gig_id, student_id violated)
        DB-->>Svc: IntegrityError
        Svc-->>API: ConflictError
        API-->>UI: 409 Conflict ("Already applied to this gig")
        UI-->>Student: Show duplicate warning + link to Tracker
    else Valid new application
        DB-->>Svc: Created application_id
        Svc-->>API: ApplicationDTO (status=applied)
        API-->>UI: 201 Created
        UI-->>Student: Toast confirmation & invalidate queries
    end
```

---

## 3. Atomic Assignment, Simulated Escrow & Payment Creation (`FR-019`, `FR-030`, `FR-032`)

```mermaid
sequenceDiagram
    actor Employer
    participant UI as Employer Applicants View
    participant API as FastAPI Route
    participant Svc as Application FSM Service
    participant Audit as Audit Log Service
    participant DB as MySQL 8.x (InnoDB)

    Employer->>UI: Click "Assign & Hold Escrow (₹500)"
    UI->>API: PATCH /api/applications/{id}/status {status: "assigned"}
    API->>API: Guard X-Demo-Role == employer & owns gig
    API->>Svc: transition_status(app_id, "assigned", actor)
    Svc->>Svc: Validate FSM (shortlisted -> assigned)
    Svc->>DB: BEGIN TRANSACTION
    Svc->>DB: UPDATE applications SET status='assigned'
    Svc->>DB: INSERT work_assignments (status='in_progress')
    Svc->>DB: INSERT escrow_records (status='held', amount=500, is_simulated=1)
    Svc->>DB: INSERT payment_records (status='pending', amount=500, is_simulated=1)
    Svc->>Audit: append_log(action='application_assigned', prev='shortlisted', next='assigned')
    Audit->>DB: INSERT audit_logs
    Svc->>DB: COMMIT
    DB-->>Svc: Committed state
    Svc-->>API: Updated Application + Work + Escrow + Payment
    API-->>UI: 200 OK
    UI-->>Employer: Show Assigned + Escrow Held (Simulated)
```

---

## 4. Work Completion, Simulated Escrow Release & ₹500 Paid (`FR-020`, `FR-021`, `FR-022`, `FR-030`, `FR-032`)

```mermaid
sequenceDiagram
    actor Student
    actor Employer
    participant UI as Web SPA
    participant API as FastAPI Backend
    participant DB as MySQL 8.x (InnoDB)

    Student->>UI: Submit deliverable note
    UI->>API: PATCH /api/work-assignments/{id} {status: "submitted"}
    API->>DB: UPDATE work_assignments SET status='submitted'
    API-->>UI: 200 OK

    Note over Student,API: Security check: if Student tries PATCH /api/escrow/{id} or /api/payments/{id}
    Student->>API: PATCH /api/escrow/{id} {status: "released"}
    API-->>Student: 403 Forbidden ("Students cannot release escrow")

    Employer->>UI: Mark Work Completed
    UI->>API: PATCH /api/work-assignments/{id} {status: "completed"}
    API->>DB: TX: work=completed, app=completed, audit_logs insert
    API-->>UI: 200 OK

    Employer->>UI: Release Simulated Escrow
    UI->>API: PATCH /api/escrow/{id} {status: "released"}
    API->>DB: TX: escrow=released, audit_logs insert
    API-->>UI: 200 OK

    Employer->>UI: Mark Payment Paid (DEMO-TXN-001)
    UI->>API: PATCH /api/payments/{id} {status: "paid", reference_note: "DEMO-TXN-001"}
    API->>DB: TX: payment=paid + INSERT earnings_history + INSERT audit_logs
    API-->>UI: 200 OK

    Student->>UI: Open Earnings Dashboard
    UI->>API: GET /api/students/{id}/earnings
    API->>DB: Aggregate paid/pending/escrow + history
    API-->>UI: 200 OK (Paid: ₹500, Milestone: 100%)
```

---

## 5. Proof-of-Skill Microtask Grading (`FR-023`, P1)

```mermaid
sequenceDiagram
    actor Student
    participant UI as Proof-of-Skill Page
    participant API as FastAPI Route
    participant Svc as Proof Grading Service
    participant DB as MySQL 8.x (InnoDB)

    Student->>UI: Answer 3–5 questions & click Submit
    UI->>API: POST /api/skill-proofs/{assessment_id}/submit
    API->>Svc: grade_submission(assessment_id, student_id, answers)
    Svc->>DB: Load answer_key_json (never exposed in GET)
    Svc->>Svc: Compute score_pct deterministically
    Svc->>DB: BEGIN TX -> INSERT skill_proof_submissions
    alt score_pct >= pass_threshold_pct (70%)
        Svc->>DB: UPSERT student_skills (source='assessed', assessed_at=now)
    end
    Svc->>DB: COMMIT
    Svc-->>API: Result + badge_label ("Platform Demo Assessment")
    API-->>UI: 201 Created
```
