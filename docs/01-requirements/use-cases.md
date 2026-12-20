# Use Cases — st.GigHouse

**Document Phase:** SDLC Phase 1 — Requirements Engineering (Updated Stack & Rename)  
**Status:** Updated Draft for Phase-Gate Review

---

## 1. Student Use Cases

### UC-S01 — Set Up / Edit Student Skill Passport
- **Actor:** Student (Beginner or Experienced)
- **Preconditions:** Application is running; student persona is selected (or student chooses "Create New Profile").
- **Main Flow:**
  1. Student navigates to **Skill Passport**.
  2. Student enters/edits name, academic year, branch, experience level, bio, availability (hours/week), interests, and earning goal (default ₹500).
  3. Student adds skills with proficiency levels (marked `self_reported`).
  4. Student adds at least one academic/personal project or clicks Save.
  5. System validates inputs, persists updates in MySQL 8.x, recalculates profile completeness, and confirms success.
- **Alternative Flow:** Student starts with a minimal profile (only name + 1 skill) and skips projects; system saves and marks profile as `Getting Started`.
- **Exception Flow:** Invalid numeric values (e.g., negative hours/week or empty name) → API returns `422` validation error; UI displays field-level message without clearing entered data.
- **Postconditions:** Updated Skill Passport is persisted and immediately used by the AI Matching module.

### UC-S02 — Discover & Filter Gigs
- **Actor:** Student
- **Preconditions:** Active seeded or employer-created gigs exist in the database.
- **Main Flow:**
  1. Student opens **Find Gigs**.
  2. System fetches active gigs enriched with the student's hybrid match score and trust badge (if P1 active).
  3. Student filters by keyword, category, experience level, beginner-friendly flag, or budget, and sorts by `Best Match`.
  4. System updates displayed gig cards accordingly.
- **Alternative Flow:** No gigs match filter combination → UI renders an empty state with a "Reset Filters" action.
- **Exception Flow:** Backend unreachable → UI shows a recoverable error banner with a Retry button.
- **Postconditions:** Student sees a ranked, filtered list of relevant gigs.

### UC-S03 — Inspect Gig Details & AI Match Explanation
- **Actor:** Student
- **Preconditions:** Student is viewing a gig in **Find Gigs** or **Dashboard**.
- **Main Flow:**
  1. Student selects a gig card to open **Gig Details**.
  2. System displays full gig scope, deliverables, budget (₹), duration, employer info (with *Simulated* label and simulated verification badge), and fraud-risk/trust indicators (P1).
  3. System displays the **AI Match Breakdown**: overall fit score (`0–100`), component scores (`0–100` for Skill Coverage, Semantic Relevance via Sentence Transformers `all-MiniLM-L6-v2`, Availability Compatibility, Experience Compatibility), configured weights (`0.40/0.30/0.15/0.15`), matched skills, missing/insufficient skills, and plain-English explanation bullets (explicitly not a hiring probability).
- **Alternative Flow:** Student has zero skills entered yet → explanation explicitly notes missing profile info and prompts student to update Skill Passport.
- **Exception Flow:** Invalid/deleted `gig_id` → API returns `404`; UI shows "Gig not found" and link back to marketplace.
- **Postconditions:** Student understands their fit, skill gaps, and risk indicators before deciding to apply.

### UC-S04 — Submit Guided Application
- **Actor:** Student
- **Preconditions:** Gig is `active`; student has not already applied to this gig.
- **Main Flow:**
  1. Student clicks **Apply Now** on **Gig Details**.
  2. System opens a guided application panel pre-filled with suggested highlights from the student's Skill Passport and matching skills.
  3. Student writes/adjusts a short pitch note (and optionally selects a relevant project).
  4. Student submits the application.
  5. System validates uniqueness `(gig_id, student_id)`, creates the application with status `applied`, and returns confirmation.
- **Alternative Flow:** Student saves/edits pitch before submitting or cancels modal without saving.
- **Exception Flow:** Student attempts duplicate application → API rejects with `409 Conflict`; UI shows "You have already applied to this gig" and links to **Application Tracker**.
- **Postconditions:** Application appears in Student Application Tracker and Employer Applicant Management queue.

### UC-S05 — Complete a Proof-of-Skill Microtask *(P1)*
- **Actor:** Student
- **Preconditions:** At least one predefined Proof-of-Skill microtask exists (e.g., Canva Design Basics, Excel Formulas, Python Fundamentals).
- **Main Flow:**
  1. Student opens **Proof-of-Skill** from Skill Passport or missing-skill recommendation.
  2. Student answers 3–5 concise practical questions for the selected skill.
  3. System grades responses deterministically, persists the submission and result in MySQL, and if passed (≥ 70%), adds/upgrades the corresponding skill record with `source = assessed` and a demo badge (*Platform Demo Assessment*).
- **Alternative Flow:** Student scores below threshold → system shows feedback and allows retry without penalizing existing profile.
- **Exception Flow:** Empty/malformed submission → API returns `422`.
- **Postconditions:** Assessed skill badge is visible on student Skill Passport and to employers reviewing applicants.

### UC-S06 — Track Application, Work & First-₹500 Earnings
- **Actor:** Student
- **Preconditions:** Student has one or more submitted applications.
- **Main Flow:**
  1. Student opens **Application Tracker** to view live statuses (`applied`, `shortlisted`, `rejected`, `assigned`, `completed`).
  2. For an `assigned` gig, student can mark deliverables as `submitted` with a short completion note/link.
  3. Student opens **Earnings Dashboard** to view total paid (₹), pending (₹), payment history table (*Simulated Payment Status*), and progress bar toward the ₹500 milestone.
- **Alternative Flow:** No paid gigs yet → Earnings Dashboard displays `₹0 / ₹500` progress with a motivational CTA to browse beginner-friendly gigs.
- **Exception Flow:** Network failure during refresh → UI preserves last error notice and offers Retry.
- **Postconditions:** Student sees accurate, live data synced from employer actions.

### UC-S07 — Report a Suspicious Gig *(P1)*
- **Actor:** Student
- **Preconditions:** Active gig exists.
- **Main Flow:**
  1. Student clicks **Report Listing** on **Gig Details**.
  2. Student selects a reason (e.g., upfront fee request, unrealistic compensation, missing info, unsafe payment request) and optional details.
  3. System stores the report and shows confirmation.
- **Alternative Flow:** Student cancels report dialog.
- **Exception Flow:** Missing reason → validation error prevents submit.
- **Postconditions:** Report appears in Admin Listing Review queue.

---

## 2. Employer Use Cases

### UC-E01 — Create & Manage Gigs
- **Actor:** Employer
- **Preconditions:** Employer persona is active.
- **Main Flow:**
  1. Employer navigates to **Create Gig**.
  2. Employer enters title, category, description, deliverables, budget (₹), duration, required experience level, required hours/week, required skills, and beginner-friendly toggle.
  3. System validates fields, automatically runs Gig Trust Intelligence rules (P1) to compute transparent risk indicators, saves gig as `active`, and displays confirmation.
  4. Employer can view/edit/close gigs in **Manage Gigs**.
- **Alternative Flow:** Gig triggers a trust caution indicator (e.g., contains "registration fee") → system still allows previewing the indicator warning so employer can revise before/after posting.
- **Exception Flow:** Budget ≤ 0 or missing title/skills → `422` validation error returned.
- **Postconditions:** Gig is immediately searchable and matchable in the student marketplace.

### UC-E02 — Review & Evaluate Applicants
- **Actor:** Employer
- **Preconditions:** Employer owns a gig with ≥ 1 submitted application.
- **Main Flow:**
  1. Employer opens **Applicant Management** for a selected gig.
  2. System displays ranked applicants with Skill Passport summary, hybrid match score, matched/missing skills, `self_reported` vs. `assessed` tags, projects, and pitch note.
  3. Employer clicks an applicant to open **Applicant Profile** for detailed review.
- **Alternative Flow:** Zero applicants yet → UI renders empty state explaining matching visibility.
- **Exception Flow:** Accessing another employer's gig in strict role mode → `403 Forbidden`.
- **Postconditions:** Employer has structured evidence to make a selection decision.

### UC-E03 — Shortlist, Reject, or Assign Candidate
- **Actor:** Employer
- **Preconditions:** Application exists in `applied` or `shortlisted` state.
- **Main Flow:**
  1. Employer clicks **Shortlist**, **Assign Gig**, or **Reject** with optional feedback note.
  2. System validates the state transition (`applied → shortlisted/rejected`, `shortlisted → assigned/rejected`).
  3. If transitioning to `assigned`, system creates a **Work Assignment** record (`in_progress`), a **Simulated Escrow Record** (`held`), an initial **Payment Record** (`pending`, gig budget ₹), and an **Audit Log** entry atomically inside a MySQL transaction.
  4. System updates DB and refreshes employer/student views.
- **Alternative Flow:** Employer shortlists multiple applicants before assigning one.
- **Exception Flow:** Invalid state transition (e.g., `rejected → completed`) → API rejects with `409 Conflict`. Student attempting to release escrow or mark payment paid → API rejects with `403 Forbidden`.
- **Postconditions:** Student immediately sees updated status in Application Tracker.

### UC-E04 — Confirm Work Completion
- **Actor:** Employer
- **Preconditions:** Candidate is `assigned` with work assignment in `in_progress` or `submitted`.
- **Main Flow:**
  1. Employer opens **Work and Payment Management**.
  2. Employer reviews deliverable status/note and clicks **Mark Work Completed**.
  3. System updates work assignment to `completed`, application to `completed`, and payment status readiness to `processing` (or `pending` awaiting payout update).
- **Alternative Flow:** Employer marks completion directly from `in_progress` for quick micro-gigs.
- **Exception Flow:** Attempt to complete an unassigned/rejected application → `409 Conflict`.
- **Postconditions:** Completed gig history updates for both Employer and Student.

### UC-E05 — Update Simulated Escrow & Payment Status
- **Actor:** Employer
- **Preconditions:** Simulated escrow and payment records exist for an assigned/completed gig.
- **Main Flow:**
  1. Employer locates the completed gig in **Work and Payment Management**.
  2. Employer triggers backend-controlled transition to release simulated escrow (`held` → `released`) and updates payment status (`pending` → `processing` → `paid`) with an optional simulated reference note (e.g., `DEMO-TXN-001` — explicitly not a real bank reference).
  3. System validates role authorization and transition rules, writes an immutable **Audit Log** entry inside a MySQL transaction, saves timestamp, and confirms update.
- **Alternative Flow:** Employer pauses at `processing` before marking `paid`.
- **Exception Flow:** Attempt to revert `paid → pending`, negative amount, or **student attempting self-release** → rejected with `409`/`422`/`403` error.
- **Postconditions:** Student's Earnings Dashboard immediately reflects the updated paid/pending ₹ totals and ₹500 milestone progress.

---

## 3. Administrator Use Cases *(P1)*

### UC-A01 — Review Flagged & Reported Listings
- **Actor:** Platform Administrator
- **Preconditions:** Admin persona is active; one or more gigs have trust flags or student reports.
- **Main Flow:**
  1. Admin opens **Listing Review**.
  2. System displays gigs with risk level badges (`low`, `caution`, `high`), simulated employer verification status, report count, audit history, and neutral indicator reasons.
  3. Admin inspects a listing (and employer verification status) and sets review status (`active`, `under_review`, `flagged_hidden`) with optional moderator note; change is recorded in audit logs.
- **Alternative Flow:** Admin clears a false-positive caution flag after review (`active`).
- **Exception Flow:** Non-admin role tries to access moderation action → `403 Forbidden`.
- **Postconditions:** Listing visibility and review status update across the platform.

### UC-A02 — Inspect Trust & Risk Indicator Summary
- **Actor:** Platform Administrator
- **Preconditions:** Admin persona is active.
- **Main Flow:**
  1. Admin opens **Trust and Risk Indicators**.
  2. System aggregates counts of active listings, caution/high-risk rule flags, open reports, and most-triggered rule categories.
- **Alternative Flow:** Zero open reports → clean status panel displayed.
- **Exception Flow:** Database read error → error state with Retry.
- **Postconditions:** Admin has oversight visibility without altering production data.
