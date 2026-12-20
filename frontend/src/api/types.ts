export type Role = "student" | "employer" | "admin";
export type Proficiency = "beginner" | "intermediate" | "advanced";
export type SkillSource = "self_reported" | "assessed";
export type VerificationStatus =
  | "unverified"
  | "pending_review"
  | "additional_info_required"
  | "verified"
  | "demo_verified"
  | "rejected"
  | "suspended";
export type RiskLevel = "low" | "caution" | "high";
export type ApplicationStatus =
  | "applied"
  | "submitted"
  | "under_admin_review"
  | "shortlisted_by_admin"
  | "not_shortlisted_by_admin"
  | "forwarded_to_employer"
  | "shortlisted"
  | "employer_approved"
  | "employer_rejected"
  | "rejected"
  | "assigned"
  | "completed";
export type WorkStatus = "in_progress" | "submitted" | "completed";
export type EscrowStatus = "held" | "released" | "refunded";
export type PaymentStatus = "pending" | "processing" | "paid";

export interface DemoPersonas {
  is_demo_environment: boolean;
  disclaimer: string;
  students: {
    user_id: number;
    student_id: number;
    full_name: string;
    experience_level: Proficiency;
    label: string;
  }[];
  employers: {
    user_id: number;
    employer_id: number;
    organization_name: string;
    verification_status: VerificationStatus;
    is_simulated: boolean;
  }[];
  admins: { user_id: number; full_name: string }[];
}

export interface StudentSkill {
  id: number;
  skill_id: number;
  name: string;
  category?: string;
  proficiency: Proficiency;
  source: SkillSource;
  assessed_at: string | null;
}

export interface StudentProject {
  id: number;
  title: string;
  description: string;
  skills_used: string[];
  project_url: string | null;
  created_at: string;
}

export interface StudentProfile {
  id: number;
  user_id: number;
  full_name: string;
  email: string;
  is_demo: boolean;
  academic_year: string;
  branch: string;
  bio: string;
  experience_level: Proficiency;
  availability_hours_per_week: number;
  preferred_schedule: string | null;
  interests: string[];
  earning_goal_inr: number;
  country_code?: string;
  phone_number?: string;
  phone_verified?: boolean;
  completeness_pct: number;
  skills: StudentSkill[];
  projects: StudentProject[];
}

export interface Employer {
  id: number;
  user_id: number;
  organization_name: string;
  organization_type: string;
  description: string;
  contact_info_present: boolean;
  verification_status: VerificationStatus;
  verification_note: string | null;
  verified_at: string | null;
  is_simulated: boolean;
}

export interface RiskIndicator {
  code: string;
  level: RiskLevel;
  message: string;
}

export interface MatchExplanation {
  student_id: number;
  gig_id: number;
  model: string;
  overall_score: number;
  fit_label: string;
  weights: Record<string, number>;
  components: {
    skill_coverage: number;
    semantic_relevance: number;
    availability_compatibility: number;
    experience_compatibility: number;
  };
  matched_skills: string[];
  missing_skills: string[];
  insufficient_skills: string[];
  explanation_bullets: string[];
  cold_start_prompt: string | null;
  disclaimer: string;
}

export interface Gig {
  id: number;
  employer_id: number;
  employer: Employer;
  title: string;
  category: string;
  description: string;
  deliverables: string;
  budget_inr: number;
  duration_days: number;
  required_hours_per_week: number;
  required_experience: Proficiency;
  is_beginner_friendly: boolean;
  status: "active" | "closed";
  review_status: "active" | "under_review" | "flagged_hidden";
  lifecycle_status?: string;
  risk_level: RiskLevel;
  risk_indicators: RiskIndicator[];
  is_simulated: boolean;
  required_skills: {
    id: number;
    skill_id: number;
    name: string;
    min_proficiency: Proficiency;
    is_mandatory: boolean;
  }[];
  already_applied: boolean;
  match: MatchExplanation | null;
  applicant_count?: number;
  created_at: string;
  updated_at: string;
}

export interface EscrowRecord {
  id: number;
  work_assignment_id: number;
  gig_id: number;
  student_id: number;
  employer_id: number;
  amount_inr: number;
  status: EscrowStatus;
  is_simulated: boolean;
  released_at: string | null;
  refunded_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface PaymentRecord {
  id: number;
  escrow_record_id: number;
  student_id: number;
  employer_id: number;
  gig_id: number;
  amount_inr: number;
  status: PaymentStatus;
  reference_note: string | null;
  is_simulated: boolean;
  paid_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface WorkAssignment {
  id: number;
  application_id: number;
  deliverable_summary: string | null;
  submission_note: string | null;
  status: WorkStatus;
  assigned_at: string;
  submitted_at: string | null;
  completed_at: string | null;
  escrow: EscrowRecord | null;
  payment: PaymentRecord | null;
}

export interface Application {
  id: number;
  gig_id: number;
  gig_title: string;
  gig_budget_inr: number;
  employer_name: string;
  student_id: number;
  student_name: string;
  project_id: number | null;
  project_title: string | null;
  pitch_note: string;
  match_score_snapshot: number;
  status: ApplicationStatus;
  admin_decision?: string | null;
  admin_review_note?: string | null;
  employer_decision?: string | null;
  employer_note: string | null;
  forwarded_to_employer_at?: string | null;
  applied_at: string;
  updated_at: string;
  work_assignment: WorkAssignment | null;
  student?: StudentProfile;
  match?: MatchExplanation;
  gig?: Gig;
}

export interface SkillProofAssessment {
  id: number;
  skill_id: number;
  skill_name: string;
  title: string;
  description: string;
  questions: { id: string; prompt: string; options: string[] }[];
  pass_threshold_pct: number;
  duration_minutes: number;
  badge_label: string;
}

export interface EarningsResponse {
  student_id: number;
  is_simulated: boolean;
  disclaimer: string;
  paid_inr: number;
  pending_inr: number;
  escrow_held_inr: number;
  completed_gigs: number;
  earning_goal_inr: number;
  milestone_pct: number;
  milestone_reached: boolean;
  category_breakdown: { category: string; amount_inr: number }[];
  payment_history: (PaymentRecord & {
    gig_title: string;
    category: string;
    employer_name: string;
    escrow: EscrowRecord;
  })[];
}

export interface AuditLog {
  id: number;
  actor_user_id: number | null;
  actor_role: string;
  entity_type: string;
  entity_id: number;
  action: string;
  previous_state: string | null;
  new_state: string;
  note: string | null;
  created_at: string;
}
