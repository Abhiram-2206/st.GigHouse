# UI/UX Design Specification — st.GigHouse

**Document Phase:** SDLC Phase 2 — Design Engineering  
**Status:** Draft for Phase-Gate Review  
**Frontend Stack:** React, TypeScript, Vite, Tailwind CSS, shadcn/ui, Lucide React, React Router, TanStack Query, React Hook Form, Zod, Recharts

---

## 1. Visual Identity & Design Principles

1. **Trustworthy Student-First SaaS:** Clean slate neutrals, confident indigo-blue primary accent, emerald growth cues for ₹500 milestones/verified demo indicators, warm amber for caution states—never loud neon or cluttered gradients.
2. **Radical Clarity for Beginners:** Explain *why* a gig matches, *what* skill is missing, and *what* happens next on every screen.
3. **Honest Signals Always Visible:** Subtle, unmistakable disclaimers distinguish simulated data, demo assessments, simulated verification, and simulated escrow/payments.
4. **Zero Dead Controls:** Every rendered button, filter, tab, and CTA connects to a real backend endpoint or explicit client route.
5. **Fast Solo-Dev Implementation:** Built strictly with **shadcn/ui** accessible primitives, Tailwind CSS utility tokens, and Lucide icons—no custom animation libraries or decorative bloat.

---

## 2. Screen-by-Screen UX Specification

### 2.1 Welcome & Role Switcher (`/`)
- Compact hero with **st.GigHouse** tagline (*"Your skills deserve an opportunity. Turn what you know into what you earn."*).
- Three clean persona cards: **Student** (choose *Beginner: Aarav Sharma* / *Experienced: Priya Nair* / *Create New Student*), **Employer** (*CampusClub Media — Simulated*), **Admin** (*Trust Moderator — Simulated*).
- Footer strip noting no real payments, bank details, or KYC checks occur in this prototype.

### 2.2 Student Dashboard (`/student/dashboard`)
- **First-₹500 Milestone Card (Hero KPI):** Progress bar (`₹paid / ₹goal`), sub-labels for `Pending`, `Escrow Held (Simulated)`, and `Completed Gigs`, plus dynamic next-step CTA (*"Add 2 skills"* → *"Apply to a ₹500 starter gig"* → *"🎉 First ₹500 milestone reached!"*).
- **Profile Completeness Bar:** Links straight to `/student/passport`.
- **Top Recommended Gigs (3 cards):** Each shows title, ₹ budget, beginner-friendly tag, `0–100` Match Fit pill, top 2 matched skills, 1 missing skill chip, trust indicator badge, and *View Match* CTA.
- **Recent Applications Mini-List:** Last 3 applications with status badges + *View All*.

### 2.3 AI Skill Passport (`/student/passport`)
- **Profile Form** (React Hook Form + Zod): Name, Academic Year, Branch, Bio, Experience Level, Availability (`hrs/week` + preferred schedule), Interests, Earning Goal (₹, default `500`).
- **Skills Section:** Add-skill bar (name + proficiency dropdown); chips grouped visually with **`Self-Reported`** (slate outline) vs **`Assessed (Demo)`** (emerald check icon) badges. Inline proficiency update and remove button. Direct link to *Take a Proof-of-Skill Microtask* (P1).
- **Academic & Personal Projects Section:** Clean card list with title, description, skill tags, optional URL (`https://...`), add/delete controls.

### 2.4 Find Gigs Marketplace (`/student/gigs`)
- **Sticky Filter Bar:** Keyword search input, Category select, Experience Level select, *Beginner Friendly* toggle switch, Min/Max Budget (₹), Sort select (`Best Match`, `Highest Pay`, `Newest`), *Reset Filters* ghost button.
- **Gig Card Grid:** Responsive (`1 col` mobile, `2 col` tablet, `2–3 col` desktop). Each card displays:
  - Title + simulated employer name + simulated verification badge (`Demo Verified` / `Pending Review` / `Unverified`).
  - Budget (`₹500`), duration, `hrs/week`, `Beginner Friendly` badge.
  - **`Match Fit: 84/100`** badge (color-coded + text label: *Strong Fit / Good Fit / Partial Fit*).
  - Matched vs. missing skill chips (up to 3 + overflow count).
  - Risk indicator badge (`Low Risk` / `Caution` / `High Risk Indicator`).
  - *View Details* button + *Applied* pill if already applied.

### 2.5 Gig Details & AI Match Explanation (`/student/gigs/:gigId`)
- **Two-Column Desktop Layout** (stacked on mobile):
  - **Left (65%):** Title, employer card (*Simulated Demo Employer* + verification status), full description, deliverables checklist, required skills (green check if matched, amber alert if missing), Trust & Fraud-Risk panel (neutral rule bullets, e.g., *"No upfront fee language detected"* or *"Caution: Mentions 'registration fee'"*), *Report Listing* button (P1).
  - **Right (35%, sticky):** Budget (`₹500`), duration, availability target, **Apply Now** primary button (opens Guided Apply modal; disabled with `Already Applied` if duplicate), and the **Explainable AI Match Card**:
    - Overall `Match Fit: XX / 100`
    - 4 horizontal progress bars showing normalized `0–100` score + weight label:
      - `Skill Coverage (40%)`
      - `Semantic Relevance — all-MiniLM-L6-v2 (30%)`
      - `Availability Compatibility (15%)`
      - `Experience Compatibility (15%)`
    - Bullet list of **Why this matched** & **Missing / Insufficient Skills** (+ link to Proof-of-Skill if available).
    - Mandatory fine-print note: *"Profile-gig fit score only — does not represent hiring probability."*
- **Guided Apply Modal:** Pre-populated editable pitch template pulling student's matched skills & optional selected project; Zod validates min length (15 chars).

### 2.6 Proof-of-Skill Microtasks (`/student/skill-proofs`) *(P1)*
- Cards for 3 starter microtasks (*Canva Design Basics*, *Excel Formulas*, *Python Fundamentals*) with duration (`~2 min`), pass threshold (`70%`), and *Passed / Not Attempted* badge.
- Interactive multiple-choice/scenario quiz panel submitting to backend grading; clear *Platform Demo Assessment* banner.

### 2.7 Application Tracker (`/student/applications`)
- Status summary pills (`All`, `Applied`, `Shortlisted`, `Assigned`, `Completed`, `Rejected`).
- Application cards/table rows showing gig title, employer, ₹ budget, status badge, **Escrow Badge** (`Escrow Held — Simulated` / `Escrow Released — Simulated`), submitted date, employer note, and **Submit Deliverable** modal for `assigned` rows.
- Explicitly **no** "Release Payment" button on any student screen.

### 2.8 Earnings Dashboard (`/student/earnings`)
- 4 KPI Cards: **Paid (Simulated)**, **Pending**, **Escrow Held (Simulated)**, **Completed Gigs**.
- **First-₹500 Milestone Bar** card.
- **Recharts Visualization:** Clean bar/column chart comparing earnings by status/category (`ResponsiveContainer`).
- **Simulated Payment History Table:** Gig, Employer, Amount (₹), Escrow Status, Payment Status, Reference Note (`DEMO-TXN-*`), Updated Date. Persistent *No real money processed* banner.

### 2.9 Employer Screens (`/employer/*`)
- **Employer Dashboard (`/employer/dashboard`):** KPI row (Active Gigs, Total Applicants, Pending Reviews, Escrow Held Simulated), quick *Post New Gig* CTA, recent applicants list.
- **Create Gig (`/employer/gigs/new`):** Validated RHF + Zod form (Title, Category, Description, Deliverables, Budget ₹, Duration, Required Experience, Hours/Week, Required Skills chip input, Beginner-Friendly checkbox). Displays live/post-save Trust Rule preview note.
- **Manage Gigs (`/employer/gigs`):** Table of employer's gigs with applicant count, status toggle (`Active` / `Closed`), trust risk pill, and *View Applicants* button.
- **Applicant Management (`/employer/gigs/:gigId/applicants`):** Sorted by Match Fit (`0–100`) descending. Each row shows student name, year/branch, Match Fit score, matched/missing skill summary, `assessed` skill count, application status badge, *View Profile*, and FSM-aware action buttons (`Shortlist`, `Assign`, `Reject`).
- **Applicant Profile (`/employer/applicants/:applicationId`):** Full student Skill Passport view, projects, pitch note, match score breakdown, and decision buttons.
- **Work & Payment Management (`/employer/work-payments`):** Rows for `assigned`/`completed` engagements showing deliverable note, *Mark Work Completed* button, simulated escrow status + *Release Simulated Escrow* button, and payment status stepper (`Pending` → `Processing` → `Paid` with optional demo note dialog).

### 2.10 Admin Screens (`/admin/*`) *(P1)*
- **Listing Review (`/admin/reviews`):** Tabs for *Flagged / Reported* and *All Listings*. Displays risk indicator reasons, open report count, simulated employer verification dropdown, and moderation actions (`Keep Active`, `Mark Under Review`, `Hide Listing`) with note.
- **Trust & Audit Logs (`/admin/trust`):** Recharts bar chart of triggered risk rules + KPI summary + filterable append-only `audit_logs` table (timestamp, actor role, entity, action, previous → new state, note).

---

## 3. Interaction States (Required Across Every Screen)

| State | Design Treatment |
| --- | --- |
| **Loading** | shadcn `Skeleton` placeholders mirroring cards/table rows; first AI embedding load shows clear *"Warming up semantic matcher..."* helper text. |
| **Empty** | Centered subtle Lucide icon, crisp 1-line explanation, and actionable button (e.g., *Reset Filters*, *Browse Beginner Gigs*, *Add Your First Skill*). |
| **Error** | Inline `Alert` (`destructive` variant) with human-readable message (no raw tracebacks) and **Retry** button hooked to TanStack Query `refetch()`. |
| **Success** | Inline banner or non-blocking toast (`"Application submitted"`, `"Escrow released (simulated)"`) + immediate query invalidation. |
| **Disabled / Guarded** | Duplicate apply shows `Already Applied`; invalid FSM actions are hidden or disabled with tooltip reason. |

---

## 4. Responsive & Accessibility Guidelines

- **Breakpoints:** Mobile (`390×844` — single column, drawer nav, card-list fallback for wide tables), Tablet (`768px` — 2-col grids), Desktop (`1280×720` / `1440×900` — persistent sidebar + split detail layout).
- **Accessibility:** All form controls paired with `<Label htmlFor="...">`, keyboard-navigable Radix/shadcn dialogs & selects, visible focus rings, `aria-label` on icon-only buttons, status/risk badges always pair **icon + text** (never color alone), contrast ≥ 4.5:1 on body text.
