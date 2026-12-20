# Design System — st.GigHouse

**Document Phase:** SDLC Phase 2 — Design Engineering  
**Status:** Draft for Phase-Gate Review  
**Implementation Stack:** Tailwind CSS + `shadcn/ui` (Radix primitives) + `Lucide React` + `Recharts`

---

## 1. Color Palette (Semantic Tokens)

Tokens map cleanly to CSS custom properties in Tailwind / `shadcn/ui` (`:root` light theme first; dark mode optional P2).

| Token | Hex | Role / Usage | Contrast Check |
| --- | --- | --- | --- |
| `--background` | `#F8FAFC` (Slate 50) | Page canvas | — |
| `--card` / `--surface` | `#FFFFFF` | Cards, modals, sidebar, topbar | — |
| `--foreground` | `#0F172A` (Slate 900) | Headings, primary body text | > 15:1 on white |
| `--muted-foreground` | `#475569` (Slate 600) | Subtitles, metadata, captions | > 7:1 on white |
| `--border` | `#E2E8F0` (Slate 200) | Card outlines, dividers, inputs | — |
| `--primary` | `#4F46E5` (Indigo 600) | Primary CTAs, active nav, match bars | > 6.2:1 w/ white text |
| `--primary-hover` | `#4338CA` (Indigo 700) | Hover/active state for primary CTAs | — |
| `--success` | `#059669` (Emerald 600) | Paid ₹500, Assessed Demo, Low Risk, Demo Verified | > 4.5:1 text / badge |
| `--success-soft` | `#ECFDF5` (Emerald 50) | Success badge/banner background | — |
| `--warning` | `#B45309` (Amber 700) | Caution risk, Missing skill, Escrow Held, Pending | > 5.0:1 on white |
| `--warning-soft` | `#FFFBEB` (Amber 50) | Caution badge/banner background | — |
| `--destructive` | `#DC2626` (Red 600) | High Risk Indicator, Rejected, Errors | > 4.8:1 on white |
| `--destructive-soft` | `#FEF2F2` (Red 50) | Error/high-risk badge background | — |
| `--info` | `#0284C7` (Sky 600) | Applied/Shortlisted, Simulated Info Pill | > 4.5:1 w/ white text |

---

## 2. Typography

- **Primary Font:** `Inter`, system fallback (`system-ui, -apple-system, sans-serif`).
- **Numeric Style:** `tabular-nums` on all ₹ amounts, match scores (`0–100`), dates, and KPI counters so tables align crisply.

| Role | Size / Weight | Line Height | Usage |
| --- | --- | --- | --- |
| Page Title (`H1`) | `24px / 700` | `32px` | Screen header |
| Section Heading (`H2`) | `18px / 600` | `26px` | Card groups & subsections |
| Card Title (`H3`) | `15px / 600` | `22px` | Gig title, student name |
| Body | `14px / 400` | `20px` | Descriptions, tables, forms |
| Small / Label | `12px / 500` | `16px` | Badges, helper hints, chart ticks |
| KPI Value | `28px / 700` | `34px` | `₹500`, `84 / 100` |

---

## 3. Spacing, Radius & Elevation

- **Base Grid:** `4px` Tailwind spacing scale (`gap-4` / `16px` compact, `gap-6` / `24px` section spacing).
- **Border Radius:** Cards `12px` (`rounded-xl`), Inputs/Buttons `8px` (`rounded-lg`), Badges/Pills `9999px` (`rounded-full`).
- **Elevation:** Flat borders (`border-slate-200`) with subtle `shadow-sm` on interactive cards and `shadow-lg` on modals/popovers only.

---

## 4. Core Component Inventory (`shadcn/ui`)

| Component | Variants / Usage |
| --- | --- |
| `Button` | `default` (primary indigo), `secondary`, `outline`, `ghost`, `destructive`; always includes loading spinner state on mutations. |
| `Badge` | Status pills, skill chips (`Self-Reported` vs `Assessed Demo`), `Match Fit XX/100`, `Low/Caution/High Risk Indicator`, `Simulated` tag. |
| `Card` | Gig cards, KPI summary cards, ₹500 Milestone Hero card, Match Explanation card. |
| `Input` / `Textarea` / `Select` | Hooked directly to React Hook Form + Zod via `Form`, `FormField`, `FormMessage`. |
| `Dialog` / `Sheet` | Guided Apply modal, Report Listing modal, Payment Status Update dialog, Mobile nav drawer. |
| `Table` | Manage Gigs, Work & Payment Management, Earnings History, Admin Audit Logs (card fallback below `768px`). |
| `Progress` | First-₹500 milestone bar, profile completeness bar, 4 AI match component bars. |
| `Alert` | Persistent Simulated Data / Escrow disclaimers, inline API error banners with Retry. |
| `Skeleton` | Card and table loading states. |

---

## 5. Status & Semantic Badge Mapping (Icon + Text Required)

| Domain | Value | Label | Visual Style | Lucide Icon |
| --- | --- | --- | --- | --- |
| **Application** | `applied` | Applied | Sky soft | `Send` |
| **Application** | `shortlisted` | Shortlisted | Indigo soft | `BookmarkCheck` |
| **Application** | `assigned` | Assigned | Amber soft | `Briefcase` |
| **Application** | `completed` | Completed | Emerald soft | `CheckCircle2` |
| **Application** | `rejected` | Rejected | Slate/Red soft | `XCircle` |
| **Work** | `in_progress` | In Progress | Sky soft | `Clock` |
| **Work** | `submitted` | Submitted | Indigo soft | `Upload` |
| **Work** | `completed` | Completed | Emerald soft | `CheckCircle2` |
| **Escrow (Sim)** | `held` | Escrow Held (Sim) | Amber soft | `Shield` |
| **Escrow (Sim)** | `released` | Released (Sim) | Emerald soft | `ShieldCheck` |
| **Escrow (Sim)** | `refunded` | Refunded (Sim) | Slate soft | `Undo2` |
| **Payment (Sim)** | `pending` | Pending | Amber soft | `Clock` |
| **Payment (Sim)** | `processing` | Processing | Sky soft | `Loader2` |
| **Payment (Sim)** | `paid` | Paid (Sim) | Emerald soft | `IndianRupee` |
| **Skill Source** | `self_reported` | Self-Reported | Slate outline | `Tag` |
| **Skill Source** | `assessed` | Assessed (Demo) | Emerald soft | `BadgeCheck` |
| **Employer Verif.** | `demo_verified` | Demo Verified | Emerald soft | `ShieldCheck` |
| **Employer Verif.** | `pending_review` | Pending Review | Amber soft | `Clock` |
| **Employer Verif.** | `unverified` | Unverified | Slate outline | `ShieldAlert` |
| **Trust Risk** | `low` | Low Risk Indicator | Emerald soft | `CheckCircle2` |
| **Trust Risk** | `caution` | Caution Indicator | Amber soft | `AlertTriangle` |
| **Trust Risk** | `high` | High Risk Indicator | Red soft | `AlertOctagon` |

---

## 6. Chart Styling (Recharts)

- **Earnings Breakdown (`BarChart`):** Uses `--primary` (`#4F46E5`) for Paid/Completed, `--warning` (`#D97706`) for Pending/Escrow Held; clean dashed horizontal grid (`#E2E8F0`), `₹` tick formatting, interactive tooltip showing exact amount and *Simulated* tag.
- **Admin Risk Rule Frequency (`BarChart`):** Horizontal bars using `--warning` / `--destructive` tones with clear count labels.

---

## 7. Tailwind Version Note (Phase 2 Decision)

- Standardize on **Tailwind CSS v3** *or* **v4** matching the official `shadcn/ui` Vite + TypeScript init template at Phase 4 start so CSS variables align seamlessly with zero manual plugin debugging on Node `v24.14.1`.
