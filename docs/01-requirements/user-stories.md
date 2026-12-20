# User Stories — st.GigHouse

**Document Phase:** SDLC Phase 1 — Requirements Engineering (Updated Stack & Rename)  
**Status:** Updated Draft for Phase-Gate Review  
**Format:** `"As a [user], I want [capability], so that [benefit]."`

---

## Student User Stories

| ID | Story | Related FR | Priority |
| --- | --- | --- | --- |
| **US-001** | As a first-year student, I want to load a beginner demo profile or create my own profile quickly, so that I can start exploring opportunities without friction. | FR-001, FR-002 | P0 |
| **US-002** | As a student, I want to add, edit, and remove my skills with proficiency levels clearly labeled as self-reported or assessed, so that employers can trust my Skill Passport. | FR-003 | P0 |
| **US-003** | As a beginner student without work experience, I want to showcase academic or personal projects on my Skill Passport, so that I can prove my ability beyond a traditional resume. | FR-004 | P0 |
| **US-004** | As a beginner student, I want to see my progress toward my first ₹500 earning goal on my dashboard, so that I stay motivated and know my next step. | FR-005 | P0 |
| **US-005** | As a student, I want to browse and filter gigs by keyword, category, budget, and beginner-friendly level, so that I can quickly find realistic opportunities. | FR-006, FR-007 | P0 |
| **US-006** | As a student, I want to see an explainable `0–100` match score with matched skills, missing/insufficient skills, and weighted component breakdowns (`0.40/0.30/0.15/0.15`) powered by semantic + structured matching, so that I understand why a gig fits me and what I need to learn. | FR-008, FR-009, FR-010, FR-011 | P0 |
| **US-007** | As a brand-new student with an empty or minimal profile, I want helpful beginner-friendly suggestions instead of blank errors, so that I can take action immediately. | FR-012 | P0 |
| **US-008** | As a student, I want a guided application form that highlights my relevant skills and prevents duplicate applications, so that I can apply confidently and avoid mistakes. | FR-013, FR-014 | P0 |
| **US-009** | As a student, I want to track every application's current status in one place, so that I know whether I am applied, shortlisted, rejected, assigned, or completed. | FR-015 | P0 |
| **US-010** | As a student, I want to see my completed gigs, escrow-held simulation amount, pending payments, paid amounts, and simulated payment status clearly, so that I have full transparency over my earnings. | FR-021, FR-022, FR-030 | P0 |
| **US-011** | As a student, I want to take short practical Proof-of-Skill microtasks for key skills, so that I can upgrade a self-reported skill to an assessed badge on my profile. | FR-023 | P1 |
| **US-012** | As a student, I want to see neutral trust/fraud-risk indicators and simulated employer verification badges on gig listings (e.g., upfront fee warning, missing employer info), so that I can avoid suspicious opportunities safely. | FR-024, FR-031 | P1 |
| **US-013** | As a student, I want to report a suspicious gig with a reason, so that platform administrators can review it. | FR-025 | P1 |
| **US-014** | As a student, I want to withdraw a pending application before review, so that I can manage my workload if my availability changes. | FR-016 | P2 |

---

## Employer User Stories

| ID | Story | Related FR | Priority |
| --- | --- | --- | --- |
| **US-015** | As an employer, I want to create, view, edit, and close micro-gigs with clear skills, budget (₹), deliverables, and experience requirements, so that suitable students can discover my opportunities. | FR-017 | P0 |
| **US-016** | As an employer, I want to view applicants ranked by match score alongside their Skill Passport, projects, and matched/missing skills, so that I can evaluate beginners fairly without relying solely on resumes. | FR-018 | P0 |
| **US-017** | As an employer, I want to shortlist, reject, or assign applicants with valid status transitions, so that hiring stays organized and reflects clearly to students. | FR-019 | P0 |
| **US-018** | As an employer, I want to mark an assigned gig as completed and review submitted deliverable notes, so that both sides share a clear completion record. | FR-020 | P0 |
| **US-019** | As an employer, I want to trigger backend-controlled simulated escrow release and update payment status (`pending` → `processing` → `paid`) without handling real banking details in the prototype, so that students see transparent, auditable payment tracking. | FR-021, FR-030, FR-032 | P0 |
| **US-023** | As a platform administrator or employer, I want critical escrow, payment, application, and moderation state changes captured in immutable audit logs, so that platform trust decisions remain accountable. | FR-032 | P0 |

---

## Administrator User Stories

| ID | Story | Related FR | Priority |
| --- | --- | --- | --- |
| **US-020** | As a platform administrator, I want to review reported/risk-flagged gigs and simulated employer verification states and update listing status, so that marketplace quality stays trustworthy. | FR-025, FR-031 | P1 |
| **US-021** | As a platform administrator, I want a summary view of triggered trust/fraud-risk indicators, audit logs, and open reports, so that I can monitor recurring safety risks. | FR-024, FR-025, FR-032 | P1 |

---

## Evaluator / Quality Story (Internal)

| ID | Story | Related FR / NFR | Priority |
| --- | --- | --- | --- |
| **US-022** | As a hackathon evaluator, I want clearly labeled simulated data and reproducible AI scoring across the complete ₹500 student-to-employer journey, so that I can verify both honesty and technical soundness. | FR-009, FR-010, NFR-007, NFR-008 | P0 |
