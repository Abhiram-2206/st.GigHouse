# Stakeholder Analysis — st.GigHouse

**Document Phase:** SDLC Phase 1 — Requirements Engineering (Updated Stack & Rename)  
**Status:** Updated Draft for Phase-Gate Review

---

## 1. Stakeholder Identification

st.GigHouse serves three primary platform roles plus indirect hackathon/institutional stakeholders whose expectations shape product scope and quality controls.

| ID | Stakeholder | Type | Interest | Influence |
| --- | --- | --- | --- | --- |
| **STK-01** | Beginner Student (1st-year, no prior work experience) | Primary Direct | High | High |
| **STK-02** | Experienced Student (has mini-projects/skills) | Primary Direct | Medium | Medium |
| **STK-03** | Employer (small business, startup, campus org) | Primary Direct | High | High |
| **STK-04** | Platform Administrator (Trust & Safety / Moderator) | Primary Direct | Medium | Medium |
| **STK-05** | Hackathon Evaluator / Judge (st. Gigs Challenge) | Indirect Key | High | High |
| **STK-06** | Solo Developer / Product Team (build & maintain) | Internal | High | High |

---

## 2. Detailed Stakeholder Matrix

| Stakeholder | Goals | Expectations | Responsibilities | Main Pain Points | Platform Interactions |
| --- | --- | --- | --- | --- | --- |
| **Beginner Student (STK-01)** | Build confidence, identify marketable skills, earn their first **₹500** from a safe micro-gig | Clear beginner-friendly labels; simple onboarding; understandable match scores; missing-skill tips; transparent payment status | Keep Skill Passport honest and current; submit thoughtful applications; complete assigned deliverables | Zero experience; imposter syndrome; fear of scams/upfront fees; no portfolio; unclear why they are rejected | Onboarding → Skill Passport → Find Gigs → Match Explanation → Skill Proof (P1) → Apply → Application Tracker → Earnings Dashboard |
| **Experienced Student (STK-02)** | Quickly find higher-fit paid gigs matching existing skills; track multiple applications and earnings | Accurate ranking, skill filtering, fast application flow, reliable earnings summary | Maintain accurate availability and project evidence; deliver on schedule | Wading through irrelevant low-fit gigs; fragmented tracking across platforms | Skill Passport → Filtered Gig Discovery → Apply → Work Status → Earnings History |
| **Employer (STK-03)** | Post clear fixed-scope micro-gigs and quickly hire reliable, affordable student talent | Structured applicant view with skill-fit evidence; simple shortlist/reject/assign controls; minimal hiring friction | Provide clear scope, budget, required skills, and honest payment-status updates; avoid unsafe/upfront-fee requests | Sorting through unqualified resumes; hard to verify beginner skills; slow coordination | Employer Dashboard → Create/Manage Gig → Review Applicants → Shortlist/Reject/Select → Mark Work Completed → Update Payment Status |
| **Platform Admin (STK-04)** | Maintain marketplace safety, transparency, employer verification, escrow oversight, and trust indicator quality | Consolidated queue of flagged listings, employer verification states, audit logs, and user reports; clear rule-based risk breakdowns | Review reported/flagged gigs and simulated employer verification; oversee audit trail; apply review status (Clear / Flagged / Hidden); avoid unsupported accusations | Manual moderation overload; distinguishing naive poorly written listings from suspicious ones | Admin Listing Review → Employer Verification Oversight → Risk Indicator Inspector → Audit Log View → Report Status Update |
| **Hackathon Evaluator (STK-05)** | Assess challenge fit, end-to-end working product, innovation, trust, UX polish, and engineering rigor | Seamless 2-minute first-₹500 demo; working React+TS + FastAPI + MySQL 8.x + Sentence Transformers hybrid matching; honest labeling of simulated data; crisp architecture/SDLC | Evaluate demo against st. Gigs rubric | Broken buttons, hardcoded fake claims, overengineered half-finished code | Live walkthrough of Student + Employer + (optional Admin) flows |
| **Solo Developer (STK-06)** | Ship a reliable, maintainable, well-tested prototype within 6–8 hours on Windows 11 | Clean modularity, strict MVP discipline, reproducible MySQL setup and demo seed | Implement, test, verify, document, and control scope | Time overrun; environment friction (`npm.ps1`, MySQL service/PATH, `sentence-transformers` on Python 3.13); scope creep | Entire SDLC, local runtime, automated (Pytest/Vitest/Playwright) & manual verification |

---

## 3. Stakeholder Priority & Conflict Resolution

| Tension | Stakeholders Involved | Resolution Strategy |
| --- | --- | --- |
| **Simplicity vs. Signal Richness** | Beginner Student vs. Employer | Use concise Skill Passport fields (skills, proficiency, projects, availability) + optional Skill Proof badge (P1) instead of long forms or CV uploads. |
| **Match Transparency vs. "Black-Box AI" Mystique** | Evaluator vs. Student | Prioritize transparent, deterministic hybrid scoring with explicit component weights and missing-skill lists over opaque neural models. |
| **Trust Safety vs. False Accusations** | Employer vs. Student/Admin | Frame Trust Intelligence (P1) strictly as **risk indicators** with human-readable reasons (e.g., "Mentions upfront fee keyword") rather than claiming "This employer is a scammer." |
| **Feature Breadth vs. 6–8 Hour Reliability** | Evaluator vs. Solo Developer | Deliver P0 end-to-end workflow cleanly first; add P1 differentiators (Skill Proof, Trust Intelligence, minimal Admin view) only after P0 integration passes. |
