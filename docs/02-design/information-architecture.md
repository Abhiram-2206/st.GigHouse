# Information Architecture — st.GigHouse

**Document Phase:** SDLC Phase 2 — Design Engineering  
**Status:** Draft for Phase-Gate Review  
**Routing Library:** React Router (v6/v7 SPA)

---

## 1. Navigation Hierarchy & Role-Based Sitemap

```mermaid
flowchart TD
    Root["/ (Landing & Demo Role Switcher)"]
    Root --> S["Student Workspace (/student/*)"]
    Root --> E["Employer Workspace (/employer/*)"]
    Root --> A["Admin Workspace (/admin/*)"]

    S --> SD["/student/dashboard<br/>Dashboard & ₹500 Milestone"]
    S --> SP["/student/passport<br/>AI Skill Passport"]
    S --> SG["/student/gigs<br/>Find Gigs (Marketplace)"]
    SG --> SGD["/student/gigs/:gigId<br/>Gig Details & Match Explanation"]
    S --> SQ["/student/skill-proofs<br/>Proof-of-Skill Microtasks (P1)"]
    S --> SA["/student/applications<br/>Application Tracker & Work Submit"]
    S --> SE["/student/earnings<br/>Earnings & Escrow Dashboard"]

    E --> ED["/employer/dashboard<br/>Employer Dashboard"]
    E --> EC["/employer/gigs/new<br/>Create Gig"]
    E --> EM["/employer/gigs<br/>Manage Gigs"]
    EM --> EA["/employer/gigs/:gigId/applicants<br/>Applicant Management"]
    EA --> EAP["/employer/applicants/:applicationId<br/>Applicant Profile"]
    E --> EW["/employer/work-payments<br/>Work, Escrow & Payments"]

    A --> AR["/admin/reviews<br/>Listing Review & Reports (P1)"]
    A --> AT["/admin/trust<br/>Trust Indicators & Audit Logs (P1)"]
```

---

## 2. Route Specification Matrix

| Role | Route | Page Title | Primary Purpose | Priority |
| --- | --- | --- | --- | --- |
| Public / Demo | `/` | Welcome & Role Switcher | Choose seeded Student / Employer / Admin persona or create a new student profile; display *Simulated Demo* notice. | P0 |
| Student | `/student/dashboard` | Dashboard | First-₹500 progress tracker, profile completeness CTA, top 3 recommended gigs, active application summary. | P0 |
| Student | `/student/passport` | Skill Passport | Edit bio, academic year/branch, availability, earning goal; manage `self_reported` / `assessed` skills & projects. | P0 |
| Student | `/student/gigs` | Find Gigs | Search, filter (category, experience, beginner-friendly, budget, sort), match score badges, trust risk pills. | P0 |
| Student | `/student/gigs/:gigId` | Gig Details & AI Match | Full deliverables, *Simulated Demo Verification*, trust indicators, **4-factor `0–100` match breakdown**, missing skills, Guided Apply modal, Report modal (P1). | P0 |
| Student | `/student/skill-proofs` | Proof-of-Skill | Take curated microtasks (Canva, Excel, Python); view past scores and earned *Platform Demo Assessment* badges. | P1 |
| Student | `/student/applications` | Application Tracker | Live lifecycle status table/cards (`applied` → `completed`), employer notes, escrow held badge, deliverable submit action. | P0 |
| Student | `/student/earnings` | Earnings Dashboard | Paid/Pending/Escrow-Held KPIs, ₹500 milestone bar, Recharts earnings chart, simulated payment history table. | P0 |
| Employer | `/employer/dashboard` | Employer Dashboard | Active gigs, total applicants, pending reviews, held simulated escrow sum, quick *Post Gig* CTA. | P0 |
| Employer | `/employer/gigs/new` | Create Gig | React Hook Form + Zod form with live required-skills tags and post-creation trust-indicator preview. | P0 |
| Employer | `/employer/gigs` | Manage Gigs | List, pause/close, reopen, or view applicants for employer-owned gigs. | P0 |
| Employer | `/employer/gigs/:gigId/applicants` | Applicant Management | Ranked applicant list with match score, skill coverage pills, `assessed` badge counts, quick Shortlist/Reject/Assign actions. | P0 |
| Employer | `/employer/applicants/:applicationId` | Applicant Profile | Detailed view of student Skill Passport, academic projects, matched/missing skills, and application pitch note. | P0 |
| Employer | `/employer/work-payments` | Work & Payments | Track assigned/submitted deliverables, *Mark Completed*, backend-controlled simulated escrow release & payment status updates (`pending` → `processing` → `paid`). | P0 |
| Admin | `/admin/reviews` | Listing Review | Queue of reported & risk-flagged gigs, simulated employer verification control, approve/review/hide actions. | P1 |
| Admin | `/admin/trust` | Trust & Audit Logs | Risk-rule summary chart (Recharts), open report counts, filterable append-only audit log table. | P1 |

---

## 3. Global Shell & Persistent Chrome

1. **Top Bar (64 px height):**
   - Left: Mobile menu drawer trigger + **st.GigHouse** brand mark & current role badge (`Student` / `Employer` / `Admin`).
   - Center (optional subtle pill): Persistent **`Demo Environment • Simulated Data & Payments`** notice pill (links to disclaimer popover).
   - Right: **Quick Role Switcher** dropdown (Student: Aarav [Beginner] / Priya [Experienced], Employer: CampusClub Media, Admin: Moderator) so evaluators can walk through the ₹500 story in seconds.
2. **Left Sidebar (240 px desktop, collapsible Sheet on mobile):**
   - Role-scoped navigation links with Lucide icons and active highlight.
   - Footer compact widget: for Student, mini **`₹0 / ₹500`** progress indicator; for Employer/Admin, role context label.
3. **Content Area:** Max width `1280px`, generous padding (`24px` desktop, `16px` mobile), breadcrumb on nested detail pages (`Find Gigs / Event Poster Micro-Gig`).

---

## 4. Labeling & Taxonomy Decisions

- Use **`Match Fit (0–100)`** — never *"Hiring Chance"* or *"Selection Probability"*.
- Distinguish **`Self-Reported`** vs. **`Assessed (Demo)`** explicitly on every skill chip.
- Use **`Risk Indicator: Low / Caution / High`** — never *"Scam"* or *"Fraudulent Employer"*.
- Use **`Escrow Held (Simulated)`** and **`Payment Status (Simulated)`** across all financial views.
- Use **`Demo Verified` / `Pending Review` / `Unverified`** for simulated employer verification.
