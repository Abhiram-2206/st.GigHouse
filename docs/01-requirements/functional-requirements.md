# Functional Requirements — st.GigHouse

**Document Phase:** SDLC Phase 1 — Requirements Engineering (Updated Stack & Rename)  
**Status:** Updated Draft for Phase-Gate Review  
**Priority Scale:** `P0` = MVP Essential (Must Have), `P1` = Differentiator (Should Have), `P2` = Future Scope (Could/Won't Have in Hackathon)

---

## 1. Student Onboarding & Profile (Skill Passport)

| ID | Requirement | Description | Priority |
| --- | --- | --- | --- |
| **FR-001** | Demo Role Switching & Profile Loading | Users can switch between seeded demo personas (Beginner Student, Experienced Student, Employer, Admin) or create a new student profile without complex production auth/OAuth. | P0 |
| **FR-002** | Student Profile Creation & Editing | A student can create/update basic profile fields: name, academic year, branch/major, short bio, experience level (`beginner`, `intermediate`, `advanced`), availability (`hours/week` + preferred schedule), interests, and target first-earning goal (default `₹500`). | P0 |
| **FR-003** | Skill Management (Self-Reported vs. Assessed) | A student can add, update proficiency (`beginner`, `intermediate`, `advanced`), and remove skills. Every skill record explicitly stores its source type (`self_reported` or `assessed`). | P0 |
| **FR-004** | Academic Projects & Portfolio Evidence | A student can add/remove lightweight academic or personal project entries (title, short description, skills used, optional URL) to demonstrate ability beyond a resume. | P0 |
| **FR-005** | First-₹500 Guided Readiness Widget | The student dashboard displays profile completeness, skill count, and progress toward their first ₹500 earning milestone (`earned / goal`), guiding beginners to their next action. | P0 |

---

## 2. Gig Discovery & Filtering

| ID | Requirement | Description | Priority |
| --- | --- | --- | --- |
| **FR-006** | Gig Marketplace Listing | Students can browse all active gigs with title, simulated employer name, category, budget (₹), duration, required experience level, required skills, beginner-friendly tag, and match score badge. | P0 |
| **FR-007** | Gig Search & Filtering | Students can search gigs by keyword and filter by category, experience level, beginner-friendly flag, max/min budget (₹), availability fit, and sort order (`Best Match`, `Newest`, `Highest Pay`). | P0 |
| **FR-008** | Gig Detail View | Students can open a gig detail view showing full description, deliverables, required/preferred skills, employer overview (labeled *Simulated Demo Employer* when seeded), trust indicators (if P1 active), and application button. | P0 |

---

## 3. Intelligent Gig Matching (AI/ML)

| ID | Requirement | Description | Priority |
| --- | --- | --- | --- |
| **FR-009** | Hybrid Explainable Match Score | Compute a deterministic weighted recommendation score normalized between **`0` and `100`** using the initial configurable formula: `Match Score = (0.40 × Skill Coverage) + (0.30 × Semantic Relevance) + (0.15 × Availability Compatibility) + (0.15 × Experience Compatibility)`. Primary semantic relevance uses **Sentence Transformers (`sentence-transformers/all-MiniLM-L6-v2`)** embeddings + **cosine similarity** (with TF-IDF allowed only as a supplementary/baseline keyword check, never as the primary semantic engine). Weights must remain configurable. | P0 |
| **FR-010** | Match Explanation & Missing Skills | For every recommended gig, expose matched skills, missing or insufficient required skills, normalized component scores (`0–100`), configured weights used, and rule-based human-readable reasoning bullets. Clearly state the score reflects *profile-gig fit*, **not** hiring/selection probability. | P0 |
| **FR-011** | Skill Synonym Normalization | Normalize common skill aliases/synonyms (e.g., `js` ↔ `javascript`, `excel` ↔ `microsoft excel`, `py` ↔ `python`, `canva design` ↔ `canva`) before structured skill-coverage matching. | P0 |
| **FR-012** | Cold-Start Beginner Recommendations | Handle empty or minimal student profiles gracefully without crashing, returning beginner-friendly gigs and actionable prompts to add skills/availability. | P0 |

---

## 4. Applications & Status Lifecycle

| ID | Requirement | Description | Priority |
| --- | --- | --- | --- |
| **FR-013** | Guided Application Submission | Students can apply to an active gig using a guided pitch template pre-populated with relevant Skill Passport skills and optional project reference. | P0 |
| **FR-014** | Duplicate Application Prevention | Enforce uniqueness on `(gig_id, student_id)` at both API validation and database constraint levels, returning a clear conflict error if already applied. | P0 |
| **FR-015** | Student Application Tracker | Students can view all submitted applications with current status (`applied`, `shortlisted`, `rejected`, `assigned`, `completed`), timestamps, and employer notes. | P0 |
| **FR-016** | Application Withdrawal | Students can withdraw an application while its status is still `applied`. | P2 |

---

## 5. Employer Dashboard & Applicant Evaluation

| ID | Requirement | Description | Priority |
| --- | --- | --- | --- |
| **FR-017** | Employer Gig Creation & Management | Employers can create, view, edit, and close/pause gigs (title, description, category, deliverables, budget in ₹, duration, required skills, required experience level, required hours/week, simulated employer metadata). | P0 |
| **FR-018** | Applicant Discovery & Evaluation | Employers can view applicants for each gig with student Skill Passport summary, matched/missing skills, hybrid match score, assessed skill proofs (if P1 present), academic projects, and cover note. | P0 |
| **FR-019** | Candidate Decision & State Transitions | Employers can transition applications strictly along valid lifecycle states (`applied` → `shortlisted` / `rejected`; `shortlisted` → `assigned` / `rejected`; `assigned` → `completed`). Invalid transitions must be rejected with `400`/`409`. | P0 |

---

## 6. Work Completion, Payments & Earnings

| ID | Requirement | Description | Priority |
| --- | --- | --- | --- |
| **FR-020** | Work Assignment & Completion Tracking | When an employer assigns a candidate, a work assignment record is created/tracked with deliverable summary and status (`in_progress` → `submitted` → `completed`). Students can mark work submitted or view progress; employers confirm completion. | P0 |
| **FR-021** | Simulated Payment-Status Tracking | On assignment/completion, a payment record (labeled *Simulated Payment Status — No Real Money Processed*) tracks amount (₹), status (`pending` → `processing` → `paid`), updated timestamp, and optional reference note. **Students cannot release payments themselves.** Zero bank/UPI/card credentials, PINs, or OTPs collected. | P0 |
| **FR-022** | Student Earnings Dashboard | Displays total paid earnings (₹), pending earnings (₹), escrow-held simulation amount (₹), completed gigs count, payment/earnings history table, milestone progress bar toward ₹500 (or custom goal), and Recharts category/status breakdown visualization. | P0 |
| **FR-030** | Simulated Escrow Protection | When a candidate is assigned to a gig, a simulated escrow record is created atomically in a MySQL transaction (`held` → `released` or `refunded` simulation). Escrow state transitions are strictly enforced by backend business logic; students **cannot** trigger escrow release or refund. Explicitly labeled *Simulated Escrow — No Real Funds Held*. | P0 |
| **FR-031** | Employer Verification Status (Simulated) | Store and display a simulated employer verification status (e.g., `unverified`, `pending_review`, `demo_verified`) alongside employer profile metadata. All demo statuses must be explicitly labeled *Simulated Demo Verification* and must never imply real-world background/KYC checks. | P1 |
| **FR-032** | Audit Logging for Critical Transitions | Record immutable audit log entries (actor role/id, entity type/id, action, previous state, new state, timestamp, optional note) for critical escrow, payment, application assignment/completion, and moderation transitions. | P0 |

---

## 7. Differentiators & Platform Trust (P1 / P2)

| ID | Requirement | Description | Priority |
| --- | --- | --- | --- |
| **FR-023** | Proof-of-Skill Microtasks (Lightweight) | Students can complete small, predefined practical microtasks tied to a skill (e.g., Canva basics, Excel formulas, Python fundamentals). Submissions and graded results are persisted in MySQL; passing updates/links an `assessed` skill record on their Skill Passport (explicitly labeled *Platform Demo Assessment*). | P1 |
| **FR-024** | Gig Trust & Fraud-Risk Intelligence | Automatically inspect gig text and employer verification/metadata using transparent rules to flag fraud-risk indicators: upfront fee mentions, unrealistic pay-per-hour claims, missing employer contact/company description, unsafe off-platform payment keywords. Return risk level (`low`, `caution`, `high`) and neutral indicator explanations (no unsupported fraud accusations). | P1 |
| **FR-025** | Admin Listing Review & Reports | Students can submit a lightweight report on a gig with a reason. Admin view displays flagged/reported gigs with rule-based risk indicators, employer verification status, and audit trail, and lets Admin set listing review status (`active`, `under_review`, `flagged_hidden`). | P1 |
| **FR-026** | In-App Messaging / Chat | Real-time threaded messaging between student and employer inside an assignment. | P2 |
| **FR-027** | File / Resume Upload & Preview | Secure PDF/PNG portfolio attachment uploads with virus scanning and storage. | P2 |
| **FR-028** | Real Payment Gateway & Escrow | Production UPI/Stripe/Razorpay payouts, KYC, and tax invoicing. | P2 (Excluded) |
| **FR-029** | Email / Push Notifications | Automated notifications on application, shortlist, completion, and payment updates. | P2 |

---

## 8. Database-Related Requirement Implications (MySQL 8.x)

Without defining schemas or SQL scripts (deferred to Phase 2), the relational MySQL 8.x (`InnoDB`, `utf8mb4`) persistence layer must support transactional integrity across:

1. **User accounts and roles** — role separation (`student`, `employer`, `admin`) supporting demo personas and future auth extension.
2. **Student profiles** — academic metadata, bio, availability, experience level, earning goal (₹500 default).
3. **Skills and proficiency levels** — normalized skill references distinguishing `self_reported` vs. `assessed` source.
4. **Gigs and required skills** — gig listings, budgets (INR), experience/availability targets, trust/review states, and required-skill mappings.
5. **Applications** — unique `(gig_id, student_id)` enforcement and strictly validated lifecycle statuses.
6. **Proof-of-Skill assessments** — curated microtask definitions and pass thresholds.
7. **Assessment submissions and results** — student attempts, deterministic scores, and pass/fail timestamps linked to assessed skills.
8. **Employer verification** — simulated verification statuses and review metadata (clearly badged as demo).
9. **Escrow records** — backend-controlled simulated hold/release/refund states tied transactionally to gig assignment.
10. **Payment records** — simulated payment lifecycle (`pending` → `processing` → `paid`) with no real banking credentials.
11. **Earnings history** — derived/persisted completed payout records supporting Student Earnings Dashboard totals and ₹500 milestone.
12. **Audit logs** — append-only records capturing actor, entity, previous/new state, and timestamp for critical escrow, payment, application, and moderation actions.
