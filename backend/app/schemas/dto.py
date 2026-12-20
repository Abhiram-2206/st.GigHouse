"""Pydantic v2 schemas matching docs/02-design/api-specification.md.

Strictly excludes sensitive fields and internal keys (e.g., answer_key_json).
"""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

RoleType = Literal["student", "employer", "admin"]
ProficiencyType = Literal["beginner", "intermediate", "advanced"]
SkillSourceType = Literal["self_reported", "assessed"]
VerificationStatusType = Literal["unverified", "pending_review", "demo_verified"]
GigStatusType = Literal["active", "closed"]
ReviewStatusType = Literal["active", "under_review", "flagged_hidden"]
ApplicationStatusType = Literal[
    "applied",
    "submitted",
    "under_admin_review",
    "shortlisted_by_admin",
    "not_shortlisted_by_admin",
    "forwarded_to_employer",
    "shortlisted",
    "employer_approved",
    "employer_rejected",
    "rejected",
    "assigned",
    "completed",
]
WorkStatusType = Literal["in_progress", "submitted", "completed"]
EscrowStatusType = Literal["held", "released", "refunded"]
PaymentStatusType = Literal["pending", "processing", "paid"]
ReportReasonType = Literal[
    "upfront_fee",
    "unrealistic_pay",
    "missing_employer_info",
    "unsafe_payment_request",
    "other",
]


def _validate_http_url(value: str | None) -> str | None:
    if value is None or value.strip() == "":
        return None
    cleaned = value.strip()
    if not (cleaned.startswith("http://") or cleaned.startswith("https://")):
        raise ValueError("URL must start with http:// or https://")
    return cleaned


# --- Students ---


class StudentCreateRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=180)
    academic_year: str = Field(default="1st Year", max_length=30)
    branch: str = Field(min_length=2, max_length=100)
    bio: str | None = Field(default="", max_length=1000)
    experience_level: ProficiencyType = "beginner"
    availability_hours_per_week: int = Field(default=6, ge=1, le=60)
    preferred_schedule: str | None = Field(default="Evenings & weekends", max_length=80)
    interests: list[str] = Field(default_factory=list)
    earning_goal_inr: float = Field(default=500.0, gt=0)


class StudentUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    academic_year: str | None = Field(default=None, max_length=30)
    branch: str | None = Field(default=None, min_length=2, max_length=100)
    bio: str | None = Field(default=None, max_length=1000)
    experience_level: ProficiencyType | None = None
    availability_hours_per_week: int | None = Field(default=None, ge=1, le=60)
    preferred_schedule: str | None = Field(default=None, max_length=80)
    interests: list[str] | None = None
    earning_goal_inr: float | None = Field(default=None, gt=0)
    country_code: str | None = Field(default=None, max_length=8)
    phone_number: str | None = Field(default=None, max_length=20)


class SkillAddRequest(BaseModel):
    skill_name: str = Field(min_length=1, max_length=80)
    proficiency: ProficiencyType = "beginner"


class SkillUpdateRequest(BaseModel):
    proficiency: ProficiencyType


class ProjectCreateRequest(BaseModel):
    title: str = Field(min_length=2, max_length=140)
    description: str = Field(min_length=5, max_length=1000)
    skills_used: list[str] = Field(default_factory=list)
    project_url: str | None = Field(default=None, max_length=500)

    @field_validator("project_url")
    @classmethod
    def check_url(cls, v: str | None) -> str | None:
        return _validate_http_url(v)


# --- Employers ---


class EmployerVerificationUpdateRequest(BaseModel):
    verification_status: VerificationStatusType
    verification_note: str | None = Field(default=None, max_length=255)


# --- Gigs ---


class RequiredSkillInput(BaseModel):
    skill_name: str = Field(min_length=1, max_length=80)
    min_proficiency: ProficiencyType = "beginner"
    is_mandatory: bool = True


class GigCreateRequest(BaseModel):
    title: str = Field(min_length=4, max_length=160)
    category: str = Field(min_length=2, max_length=60)
    description: str = Field(min_length=10, max_length=3000)
    deliverables: str = Field(min_length=5, max_length=1500)
    budget_inr: float = Field(gt=0)
    duration_days: int = Field(ge=1, le=365)
    required_hours_per_week: int = Field(ge=1, le=60)
    required_experience: ProficiencyType = "beginner"
    is_beginner_friendly: bool = True
    required_skills: list[RequiredSkillInput] = Field(min_length=1)


class GigUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=4, max_length=160)
    category: str | None = Field(default=None, min_length=2, max_length=60)
    description: str | None = Field(default=None, min_length=10, max_length=3000)
    deliverables: str | None = Field(default=None, min_length=5, max_length=1500)
    budget_inr: float | None = Field(default=None, gt=0)
    duration_days: int | None = Field(default=None, ge=1, le=365)
    required_hours_per_week: int | None = Field(default=None, ge=1, le=60)
    required_experience: ProficiencyType | None = None
    is_beginner_friendly: bool | None = None
    status: GigStatusType | None = None


class GigReportCreateRequest(BaseModel):
    reason: ReportReasonType
    details: str | None = Field(default=None, max_length=500)


class AdminGigReviewRequest(BaseModel):
    review_status: ReviewStatusType
    note: str | None = Field(default=None, max_length=500)


# --- Proof of Skill ---


class SkillProofSubmitRequest(BaseModel):
    answers: dict[str, str] = Field(min_length=1)


# --- Applications / Work / Escrow / Payments ---


class ApplicationCreateRequest(BaseModel):
    gig_id: int = Field(gt=0)
    student_id: int = Field(gt=0)
    project_id: int | None = Field(default=None, gt=0)
    pitch_note: str = Field(min_length=15, max_length=2000)


class ApplicationStatusUpdateRequest(BaseModel):
    status: ApplicationStatusType
    employer_note: str | None = Field(default=None, max_length=500)


class WorkAssignmentUpdateRequest(BaseModel):
    status: WorkStatusType
    submission_note: str | None = Field(default=None, max_length=1000)


class EscrowUpdateRequest(BaseModel):
    status: EscrowStatusType
    note: str | None = Field(default=None, max_length=500)


class PaymentUpdateRequest(BaseModel):
    status: PaymentStatusType
    reference_note: str | None = Field(default=None, max_length=120)


# --- Generic Out Helper Models ---


class AuditLogOut(BaseModel):
    id: int
    actor_user_id: int | None
    actor_role: str
    entity_type: str
    entity_id: int
    action: str
    previous_state: str | None
    new_state: str
    note: str | None
    created_at: datetime


class MatchExplanationOut(BaseModel):
    student_id: int
    gig_id: int
    model: str
    overall_score: float
    fit_label: str
    weights: dict[str, float]
    components: dict[str, float]
    matched_skills: list[str]
    missing_skills: list[str]
    insufficient_skills: list[str]
    explanation_bullets: list[str]
    cold_start_prompt: str | None
    disclaimer: str
    extras: dict[str, Any] | None = None
