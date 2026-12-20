# Low-Fidelity Wireframes — st.GigHouse

**Document Phase:** SDLC Phase 2 — Design Engineering  
**Status:** Draft for Phase-Gate Review

---

## 1. Global Application Shell (Desktop ≥ 1024px)

```text
+---------------------------------------------------------------------------------+
| [=] st.GigHouse  [Student]     [ Demo Mode: Simulated Data ]  [Switch Role v]   |
+-------------------+-------------------------------------------------------------+
| Dashboard         |                                                             |
| Skill Passport    |                                                             |
| Find Gigs         |                 ACTIVE ROUTE CONTENT                        |
| Proof-of-Skill    |                 (max-w-7xl, p-6)                            |
| Applications      |                                                             |
| Earnings          |                                                             |
| ----------------- |                                                             |
| Goal: ₹0 / ₹500   |                                                             |
| [====----------]  |                                                             |
+-------------------+-------------------------------------------------------------+
```

*Mobile (`390px`): Sidebar collapses into a slide-over Sheet triggered by `[=]`; cards stack in 1 column.*

---

## 2. Student Dashboard (`/student/dashboard`)

```text
+---------------------------------------------------------------------------------+
| Welcome back, Aarav!                     [ Complete Passport (75%) -> ]         |
+---------------------------------------------------------------------------------+
| +-----------------------------------------------------------------------------+ |
| | YOUR FIRST ₹500 JOURNEY                                     ₹0 / ₹500 (0%)  | |
| | [------------------------------]   Next: Apply to a starter gig             | |
| | Paid: ₹0   | Pending: ₹0   | Escrow Held (Sim): ₹0   | Completed: 0         | |
| +-----------------------------------------------------------------------------+ |
|                                                                                 |
| Recommended For You (Fit 0-100, not hiring probability)     [ View All Gigs ->] |
| +------------------------+ +------------------------+ +-----------------------+ |
| | Event Poster Design    | | Excel Expense Sheet    | | Campus Reel Captions  | |
| | CampusClub (Demo Ver.) | | GreenLeaf Cafe (Demo)  | | TechFest (Demo)       | |
| | ₹500 | 3 days | Beg.   | | ₹400 | 2 days | Beg.   | | ₹600 | 4 days | Beg.  | |
| | [Fit: 84/100] [Low]    | | [Fit: 79/100] [Low]    | | [Fit: 68/100] [Low]   | |
| | +Canva  -Copywriting   | | +Excel  -Pivot Tables  | | +Writing  -Reels      | |
| | [ View Match Details ] | | [ View Match Details ] | | [ View Match Details] | |
| +------------------------+ +------------------------+ +-----------------------+ |
|                                                                                 |
| Recent Applications                                          [ Open Tracker ->] |
| +-----------------------------------------------------------------------------+ |
| | Event Poster Design  | CampusClub | ₹500 | [Applied]  | 20 Dec 2026         | |
| +-----------------------------------------------------------------------------+ |
+---------------------------------------------------------------------------------+
```

---

## 3. AI Skill Passport (`/student/passport`)

```text
+---------------------------------------------------------------------------------+
| AI Skill Passport                                 [ Save Profile Changes ]      |
+---------------------------------------------------------------------------------+
| Basic Profile & Availability (RHF + Zod)                                        |
| Name: [ Aarav Sharma       ]  Year: [ 1st Year v ]  Branch: [ B.Tech CSE   ]    |
| Experience: [ Beginner   v ]  Availability: [ 6 ] hrs/week  Goal: ₹ [ 500 ]     |
| Bio: [ First-year student interested in design & spreadsheets...           ]    |
+---------------------------------------------------------------------------------+
| Skills  (Self-Reported vs Assessed Demo)          [+ Add Skill] [Take Quiz ->]  |
| [ Canva • Beginner | Assessed (Demo) ✓ ] [x]                                    |
| [ Excel • Beginner | Self-Reported     ] [x]                                    |
| Add: [ Skill Name       ] [ Beginner v ] [ Add ]                                |
+---------------------------------------------------------------------------------+
| Academic & Personal Projects                      [+ Add Project]               |
| +-----------------------------------------------------------------------------+ |
| | Orientation Club Poster | Created 3 posters using Canva for college event.  | |
| | Tags: [Canva] [Layout]   Link: https://...                       [Delete]   | |
| +-----------------------------------------------------------------------------+ |
+---------------------------------------------------------------------------------+
```

---

## 4. Gig Details & Explainable Match (`/student/gigs/:gigId`)

```text
+---------------------------------------------------------------------------------+
| <- Back to Find Gigs                                      [ Report Listing ]    |
+--------------------------------------------------+------------------------------+
| Event Poster Micro-Gig                           | ₹500   •   3 days            |
| CampusClub Media  [Demo Verified ✓]              | 4 hrs/week • Beginner        |
| [Beginner Friendly] [Design]                     | [     Apply Now            ] |
|                                                  +------------------------------+
| Description & Deliverables                       | EXPLAINABLE MATCH FIT        |
| Design 1 vertical Instagram event poster using   |        84 / 100              |
| Canva following club brand colors...             |   "Strong Profile-Gig Fit"   |
|                                                  |                              |
| Required Skills                                  | Skill Coverage (40%)    [80] |
| [✓ Canva (Matched)]  [! Copywriting (Missing)]   | [================----]       |
|                                                  | Semantic (30% MiniLM)   [86] |
| Trust & Fraud-Risk Indicators (Rule-Based)       | [=================---]       |
| [Low Risk Indicator]                             | Availability (15%)     [100] |
| • No upfront fee phrasing detected               | [====================]       |
| • Scope and budget (₹500) clearly stated         | Experience (15%)       [100] |
| • Employer verification is Simulated Demo data   | [====================]       |
|                                                  |                              |
|                                                  | * Fit score only — NOT       |
|                                                  |   hiring probability.        |
+--------------------------------------------------+------------------------------+
```

---

## 5. Earnings Dashboard (`/student/earnings`)

```text
+---------------------------------------------------------------------------------+
| Earnings Dashboard   [!] Simulated Payment & Escrow Status — No real money      |
+---------------------------------------------------------------------------------+
| +----------------+ +----------------+ +------------------+ +------------------+ |
| | PAID (SIM)     | | PENDING        | | ESCROW HELD (SIM)| | COMPLETED GIGS   | |
| | ₹500           | | ₹0             | | ₹0               | | 1                | |
| +----------------+ +----------------+ +------------------+ +------------------+ |
| First-₹500 Milestone:  ₹500 / ₹500  [================================] Reached! |
|                                                                                 |
| Earnings Overview (Recharts BarChart)   | Payment History (Simulated)           |
| [  |█|                              ]   | Gig        | Escrow   | Status | Amt  |
| [  |█|  Design   Tech   Content     ]   | Poster Gig | Released | Paid   | ₹500 |
+-----------------------------------------+---------------------------------------+
```

---

## 6. Employer Applicant Management (`/employer/gigs/:gigId/applicants`)

```text
+---------------------------------------------------------------------------------+
| Applicants — Event Poster Micro-Gig (₹500)            [ Back to Manage Gigs ]   |
+---------------------------------------------------------------------------------+
| Sorted by Match Fit (0-100) descending                                          |
| +-----------------------------------------------------------------------------+ |
| | Aarav Sharma (1st Yr CSE)      [Fit: 84/100]   [Applied]                    | |
| | Skills: Canva (Assessed ✓), Excel (Self)  | Missing: Copywriting            | |
| | [ View Profile ]   [ Shortlist ]   [ Reject ]                               | |
| +-----------------------------------------------------------------------------+ |
| | After Shortlist:   [ View Profile ]   [ Assign & Hold Escrow (₹500) ]       | |
+---------------------------------------------------------------------------------+
```

---

## 7. Employer Work, Escrow & Payment Management (`/employer/work-payments`)

```text
+---------------------------------------------------------------------------------+
| Work & Payment Management  [!] Simulated Escrow — Backend-controlled transitions|
+---------------------------------------------------------------------------------+
| Gig           | Student | Work Status | Escrow (Sim) | Payment (Sim) | Actions  |
|---------------+---------+-------------+--------------+---------------+----------|
| Poster Gig    | Aarav   | Submitted   | Held (₹500)  | Pending       | [Mark    |
|               |         |             |              |               | Completed|
|               |         |             |              |               | ]        |
|               |         | Completed   | Held (₹500)  | Pending       | [Release |
|               |         |             |              |               | Escrow]  |
|               |         | Completed   | Released     | Processing -> | [Mark    |
|               |         |             |              | Paid          | Paid]    |
+---------------------------------------------------------------------------------+
```

---

## 8. Admin Listing Review & Trust (`/admin/reviews`) *(P1)*

```text
+---------------------------------------------------------------------------------+
| Listing Review Queue (P1)                [ Flagged/Reported (2) ] [ All (15) ]  |
+---------------------------------------------------------------------------------+
| +-----------------------------------------------------------------------------+ |
| | "Easy Daily Typing — ₹5000/hr"    [High Risk Indicator]   Reports: 1        | |
| | Employer: QuickEarn (Unverified)                                            | |
| | Signals: • Mentions "registration fee ₹200"  • Unrealistic hourly pay ratio | |
| | Note: [ Reviewed - requesting clarification ]                               | |
| | [ Keep Active ]  [ Mark Under Review ]  [ Hide Listing ]                    | |
| +-----------------------------------------------------------------------------+ |
+---------------------------------------------------------------------------------+
```
