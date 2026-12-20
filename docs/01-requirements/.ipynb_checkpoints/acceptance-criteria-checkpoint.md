# Acceptance Criteria — st.GigHouse

**Document Phase:** SDLC Phase 1 — Requirements Engineering (Updated Stack & Rename)  
**Status:** Updated Draft for Phase-Gate Review  
**Scope:** Testable Given/When/Then criteria for all `P0` and high-value `P1` user stories.

---

## US-001 — Demo Role Switching & Profile Loading (P0)
- **AC-001.1:** *Given* the app loads for the first time, *when* the user selects the seeded **Beginner Student** persona, *then* the student dashboard opens with seeded profile details, clearly tagged as demo data.
- **AC-001.2:** *Given* the user chooses **Create New Profile**, *when* they submit valid name, academic year, branch, experience level, availability hours, and goal, *then* the API persists the profile (`201 Created`) and loads it into the active session.
- **AC-001.3:** *Given* invalid profile input (empty name or negative availability hours), *when* submitted, *then* the API returns `422` and the UI displays an inline validation message.

## US-002 — Skill Management (P0)
- **AC-002.1:** *Given* a student is on the Skill Passport, *when* they add a skill (e.g., `Canva`, `beginner`), *then* it persists with `source = "self_reported"` and immediately updates AI match results.
- **AC-002.2:** *Given* an existing skill, *when* the student updates its proficiency or deletes it, *then* the change persists across page reload.
- **AC-002.3:** *Given* an assessed skill (from P1 Skill Proof), *when* displayed in the Skill Passport or employer applicant view, *then* it is visually distinguished from `self_reported` skills with a badge labeled *Platform Demo Assessment*.

## US-003 — Academic Projects & Portfolio Evidence (P0)
- **AC-003.1:** *Given* a student adds a project (title, description, skills used, optional valid URL), *when* saved, *then* it appears on both the student's Skill Passport and the employer's Applicant Profile view.
- **AC-003.2:** *Given* a student has zero projects, *when* viewing their Skill Passport, *then* an empty-state prompt encourages adding a coursework/mini-project without blocking applications.

## US-004 — First-₹500 Milestone Widget (P0)
- **AC-004.1:** *Given* a beginner student with `₹0` paid earnings and default goal `₹500`, *when* opening the Student Dashboard, *then* the widget displays `₹0 / ₹500 (0%)` and a next-step CTA to view recommended beginner gigs.
- **AC-004.2:** *Given* an employer marks a `₹500` gig payment status as `paid`, *when* the student refreshes or returns to the dashboard, *then* the widget updates to `₹500 / ₹500 (100%)` and indicates milestone achieved.

## US-005 — Gig Discovery & Filtering (P0)
- **AC-005.1:** *Given* active seeded gigs exist, *when* the student opens **Find Gigs**, *then* only `active` (non-hidden, non-closed) gigs appear with budget (₹), category, experience level, beginner-friendly tag, and match score.
- **AC-005.2:** *Given* the student applies keyword + category + `Beginner Friendly` filters, *when* results update, *then* every displayed gig satisfies all active filters.
- **AC-005.3:** *Given* filters match zero gigs, *when* rendered, *then* an empty state appears with a working **Reset Filters** button.

## US-006 — Explainable Hybrid Match Score & Missing Skills (P0)
- **AC-006.1:** *Given* any active gig and student profile, *when* matching executes, *then* the overall score and each component score (`Skill Coverage`, `Semantic Relevance` via Sentence Transformers `all-MiniLM-L6-v2` cosine similarity, `Availability Compatibility`, `Experience Compatibility`) are normalized floats in `[0, 100]` combined using the configurable formula `(0.40 × Skill Coverage) + (0.30 × Semantic Relevance) + (0.15 × Availability Compatibility) + (0.15 × Experience Compatibility)`.
- **AC-006.2:** *Given* the same student, gig inputs, weights, and embedding model version, *when* matching is called multiple times, *then* the scores (within float tolerance `≤ 1e-4`), ranking order, matched skills, and missing/insufficient skills are identical.
- **AC-006.3:** *Given* a student knows `Canva` (or alias `canva design`) and a gig requires `Canva` and `Copywriting`, *when* the explanation is rendered, *then* `Canva` is listed under **Matched Skills** and `Copywriting` under **Missing Skills**, accompanied by a disclaimer that the score represents *profile-gig fit*, **not** hiring/selection probability.

## US-007 — Cold-Start Minimal Profile Handling (P0)
- **AC-007.1:** *Given* a student profile with 0 skills and empty bio, *when* gig recommendations are requested, *then* the API returns `200 OK` (no divide-by-zero or embedding crash), returns valid scores in `[0, 100]`, ranks beginner-friendly gigs sensibly, and includes an actionable prompt to add skills.

## US-008 — Guided Application & Duplicate Prevention (P0)
- **AC-008.1:** *Given* an active gig the student has not applied to, *when* they open the guided application form and submit a pitch note, *then* an application is created with status `applied` (`201 Created`).
- **AC-008.2:** *Given* the student already applied to gig `G`, *when* they try to apply to `G` again (via UI or direct API POST), *then* the backend returns `409 Conflict` and no duplicate row is inserted.

## US-009 — Student Application Tracker (P0)
- **AC-009.1:** *Given* the student has submitted applications, *when* opening **Application Tracker**, *then* each application shows gig title, employer name, budget (₹), current status badge, submitted date, and employer note.
- **AC-009.2:** *Given* the employer changes an application status from `applied` to `shortlisted`, *when* the student refreshes the tracker, *then* the badge reflects `shortlisted`.

## US-010 — Student Earnings, Escrow Visibility & Simulated Payment Tracking (P0)
- **AC-010.1:** *Given* the student has one `paid` gig (₹500) and one `pending` assigned gig (₹400) with simulated escrow `held`, *when* opening **Earnings Dashboard**, *then* KPI cards display `Paid: ₹500`, `Pending: ₹400`, `Escrow Held (Simulated): ₹400`, and `Completed Gigs: 1` accurately derived from MySQL records.
- **AC-010.2:** *Given* any escrow or payment view or form, *when* inspected, *then* zero fields ask for bank account numbers, card details, UPI PINs, or OTPs, students have no control to release payments themselves, and a clear *Simulated Escrow / Payment Status* disclaimer is visible.

## US-011 — Proof-of-Skill Microtasks (P1)
- **AC-011.1:** *Given* a predefined practical microtask (e.g., Canva Design Basics), *when* the student answers ≥ 70% correctly and submits, *then* submission and result records persist in MySQL and the skill appears as `assessed` (*Platform Demo Assessment*) on the Skill Passport.
- **AC-011.2:** *Given* the student scores < 70%, *when* submitted, *then* feedback is shown, existing self-reported skills remain untouched, and retry is allowed.

## US-012 — Gig Trust, Fraud-Risk Intelligence & Employer Verification (P1)
- **AC-012.1:** *Given* a gig description containing an upfront fee phrase (e.g., *"pay ₹200 registration fee"*), *when* evaluated by the rule engine, *then* it produces a `high` or `caution` risk indicator citing the exact matched phrase/rule using neutral language (never asserting "confirmed scam/fraud").
- **AC-012.2:** *Given* a well-scoped gig with employer description, realistic compensation, and simulated verification badge, *when* evaluated, *then* it displays `low` risk indicators and clearly labels employer verification as *Simulated Demo Verification* (not a real KYC check).

## US-015 — Employer Gig Creation & Management (P0)
- **AC-015.1:** *Given* an employer submits a valid gig (title, description, deliverables, budget > 0, duration, required skills, experience level, hours/week), *when* saved, *then* it returns `201 Created` and immediately appears in **Find Gigs** for students.
- **AC-015.2:** *Given* an employer closes/pauses a gig, *when* students browse **Find Gigs**, *then* the closed gig no longer accepts new applications.

## US-016 — Employer Applicant Evaluation (P0)
- **AC-016.1:** *Given* multiple applicants applied to a gig, *when* the employer opens **Applicant Management**, *then* applicants are listed sorted by hybrid match score descending with Skill Passport summary, matched/missing skills, projects, and pitch note.

## US-017 — Valid Application State Transitions & Atomic Escrow Creation (P0)
- **AC-017.1:** *Given* an application in `applied` state, *when* the employer clicks **Shortlist**, *then* status updates to `shortlisted`.
- **AC-017.2:** *Given* an application in `shortlisted` state, *when* the employer clicks **Assign**, *then* status updates to `assigned`, a `WorkAssignment` (`in_progress`), a simulated `EscrowRecord` (`held`), a `PaymentRecord` (`pending`), and an `AuditLog` entry are created atomically in one MySQL transaction.
- **AC-017.3:** *Given* an application in `rejected` state, *when* an API call attempts to transition it to `completed`, *then* the API returns `409 Conflict` and leaves state unchanged.

## US-018 — Work Completion Confirmation (P0)
- **AC-018.1:** *Given* an `assigned` gig, *when* the student optionally submits a deliverable note (`submitted`) and the employer clicks **Mark Completed**, *then* both `WorkAssignment` and `Application` update to `completed`.

## US-019 — Backend-Controlled Simulated Escrow & Payment Status Updates (P0)
- **AC-019.1:** *Given* an escrow record in `held` state and payment record in `pending` state, *when* the authorized employer triggers release and updates payment status to `processing` and then `paid` (with optional demo note), *then* escrow transitions to `released`, timestamps persist, immutable audit logs are appended, and student earnings totals recalculate immediately.
- **AC-019.2:** *Given* a payment record already in `paid` state, *when* an API request attempts to revert it to `pending`, *then* the API rejects with `409 Conflict`.
- **AC-019.3:** *Given* a **student** role attempting to call escrow-release or payment-paid endpoints directly, *when* submitted, *then* the backend rejects with `403 Forbidden` and leaves escrow/payment records unchanged.

## US-023 — Audit Logging for Critical Transitions (P0)
- **AC-023.1:** *Given* any application assignment/completion, simulated escrow transition, payment status update, or admin listing moderation action, *when* committed, *then* an append-only audit log entry records actor role/id, entity, previous state, new state, and timestamp.

## US-020 — Admin Listing Review & Reports (P1)
- **AC-020.1:** *Given* a student submits a listing report or a gig triggers high-risk indicators, *when* the Admin opens **Listing Review**, *then* the gig appears with its report reasons and rule-based indicators.
- **AC-020.2:** *Given* the Admin marks a gig `flagged_hidden`, *when* a student searches **Find Gigs**, *then* the hidden gig is excluded from results.
