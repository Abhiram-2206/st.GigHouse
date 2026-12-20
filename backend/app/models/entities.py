"""SQLAlchemy 2.0 ORM models for st.GigHouse (MySQL 8.x, InnoDB, utf8mb4).

Zero sensitive financial/credential fields (no passwords, bank accounts, card
numbers, UPI PINs, OTPs, or Aadhaar/PAN columns).
"""

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, utcnow

_MYSQL_TABLE_ARGS = {
    "mysql_engine": "InnoDB",
    "mysql_charset": "utf8mb4",
    "mysql_collate": "utf8mb4_unicode_ci",
}


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('student', 'employer', 'admin')", name="ck_users_role"),
        Index("idx_users_role", "role"),
        _MYSQL_TABLE_ARGS,
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(180), nullable=False, unique=True)
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    email_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    verification_token_hash: Mapped[str | None] = mapped_column(String(128), nullable=True)
    reset_token_hash: Mapped[str | None] = mapped_column(String(128), nullable=True)
    reset_token_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=False), nullable=True
    )
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=False), nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=False), default=utcnow, onupdate=utcnow
    )

    student_profile: Mapped["StudentProfile | None"] = relationship(
        back_populates="user", uselist=False
    )
    employer_profile: Mapped["Employer | None"] = relationship(
        back_populates="user", uselist=False
    )


class StudentProfile(Base):
    __tablename__ = "student_profiles"
    __table_args__ = (
        CheckConstraint(
            "experience_level IN ('beginner', 'intermediate', 'advanced')",
            name="ck_student_experience",
        ),
        CheckConstraint(
            "availability_hours_per_week >= 0 AND availability_hours_per_week <= 60",
            name="ck_student_hours",
        ),
        CheckConstraint("earning_goal_inr > 0", name="ck_student_goal"),
        Index("idx_student_exp", "experience_level"),
        _MYSQL_TABLE_ARGS,
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    academic_year: Mapped[str] = mapped_column(String(30), nullable=False)
    branch: Mapped[str] = mapped_column(String(100), nullable=False)
    bio: Mapped[str | None] = mapped_column(Text, nullable=True)
    experience_level: Mapped[str] = mapped_column(String(20), nullable=False, default="beginner")
    availability_hours_per_week: Mapped[int] = mapped_column(Integer, nullable=False, default=6)
    preferred_schedule: Mapped[str | None] = mapped_column(String(80), nullable=True)
    interests_json: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    earning_goal_inr: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False, default=Decimal("500.00")
    )
    country_code: Mapped[str] = mapped_column(String(8), nullable=False, default="+91")
    phone_number: Mapped[str | None] = mapped_column(String(20), nullable=True)
    phone_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=False), default=utcnow, onupdate=utcnow
    )

    user: Mapped[User] = relationship(back_populates="student_profile")
    skills: Mapped[list["StudentSkill"]] = relationship(
        back_populates="student", cascade="all, delete-orphan"
    )
    projects: Mapped[list["StudentProject"]] = relationship(
        back_populates="student", cascade="all, delete-orphan"
    )


class StudentProject(Base):
    __tablename__ = "student_projects"
    __table_args__ = (
        Index("idx_student_projects_student", "student_id"),
        _MYSQL_TABLE_ARGS,
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("student_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(140), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    skills_used_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    project_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), default=utcnow)

    student: Mapped[StudentProfile] = relationship(back_populates="projects")


class Skill(Base):
    __tablename__ = "skills"
    __table_args__ = (
        Index("idx_skills_category", "category"),
        _MYSQL_TABLE_ARGS,
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(80), nullable=False, unique=True)
    normalized_name: Mapped[str] = mapped_column(String(80), nullable=False, unique=True)
    category: Mapped[str] = mapped_column(String(50), nullable=False, default="General")
    synonyms_json: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)


class StudentSkill(Base):
    __tablename__ = "student_skills"
    __table_args__ = (
        UniqueConstraint("student_id", "skill_id", name="uq_student_skill"),
        CheckConstraint(
            "proficiency IN ('beginner', 'intermediate', 'advanced')",
            name="ck_student_skill_proficiency",
        ),
        CheckConstraint(
            "source IN ('self_reported', 'assessed')",
            name="ck_student_skill_source",
        ),
        Index("idx_student_skills_skill", "skill_id"),
        _MYSQL_TABLE_ARGS,
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("student_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    skill_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("skills.id"), nullable=False)
    proficiency: Mapped[str] = mapped_column(String(20), nullable=False, default="beginner")
    source: Mapped[str] = mapped_column(String(20), nullable=False, default="self_reported")
    assessed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=False), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), default=utcnow)

    student: Mapped[StudentProfile] = relationship(back_populates="skills")
    skill: Mapped[Skill] = relationship()


class Employer(Base):
    __tablename__ = "employers"
    __table_args__ = (
        CheckConstraint(
            "verification_status IN ('unverified', 'pending_review', 'additional_info_required', "
            "'verified', 'demo_verified', 'rejected', 'suspended')",
            name="ck_employer_verification",
        ),
        Index("idx_employer_verif", "verification_status"),
        _MYSQL_TABLE_ARGS,
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    organization_name: Mapped[str] = mapped_column(String(140), nullable=False)
    organization_type: Mapped[str] = mapped_column(String(60), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Expanded private/business profile fields (never exposed publicly to students)
    official_email: Mapped[str | None] = mapped_column(String(180), nullable=True)
    operating_address: Mapped[str | None] = mapped_column(String(300), nullable=True)
    contact_person_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    contact_person_designation: Mapped[str | None] = mapped_column(String(80), nullable=True)
    business_phone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    website_url: Mapped[str | None] = mapped_column(String(300), nullable=True)
    social_url: Mapped[str | None] = mapped_column(String(300), nullable=True)
    verification_docs_json: Mapped[list[dict[str, Any]] | None] = mapped_column(JSON, nullable=True)
    contact_info_present: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    verification_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="unverified"
    )
    verification_note: Mapped[str | None] = mapped_column(String(500), nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=False), nullable=True)
    is_simulated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=False), default=utcnow, onupdate=utcnow
    )

    user: Mapped[User] = relationship(back_populates="employer_profile")
    gigs: Mapped[list["Gig"]] = relationship(back_populates="employer")


class Gig(Base):
    __tablename__ = "gigs"
    __table_args__ = (
        CheckConstraint("budget_inr > 0", name="ck_gigs_budget"),
        CheckConstraint("duration_days > 0", name="ck_gigs_duration"),
        CheckConstraint(
            "required_hours_per_week > 0 AND required_hours_per_week <= 60",
            name="ck_gigs_hours",
        ),
        CheckConstraint(
            "required_experience IN ('beginner', 'intermediate', 'advanced')",
            name="ck_gigs_experience",
        ),
        CheckConstraint("status IN ('active', 'closed')", name="ck_gigs_status"),
        CheckConstraint(
            "review_status IN ('active', 'under_review', 'flagged_hidden')",
            name="ck_gigs_review_status",
        ),
        CheckConstraint("risk_level IN ('low', 'caution', 'high')", name="ck_gigs_risk_level"),
        Index("idx_gigs_employer", "employer_id"),
        Index("idx_gigs_visibility", "status", "review_status"),
        Index("idx_gigs_category_exp", "category", "required_experience"),
        Index("idx_gigs_budget", "budget_inr"),
        Index("idx_gigs_beginner", "is_beginner_friendly"),
        _MYSQL_TABLE_ARGS,
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    employer_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("employers.id"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    category: Mapped[str] = mapped_column(String(60), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    deliverables: Mapped[str] = mapped_column(Text, nullable=False)
    budget_inr: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    duration_days: Mapped[int] = mapped_column(Integer, nullable=False)
    required_hours_per_week: Mapped[int] = mapped_column(Integer, nullable=False)
    required_experience: Mapped[str] = mapped_column(
        String(20), nullable=False, default="beginner"
    )
    is_beginner_friendly: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")
    review_status: Mapped[str] = mapped_column(String(24), nullable=False, default="active")
    risk_level: Mapped[str] = mapped_column(String(16), nullable=False, default="low")
    risk_indicators_json: Mapped[list[dict[str, Any]] | None] = mapped_column(JSON, nullable=True)
    # Managed marketplace fields (Admin-mediated approval & structured deliverable spec)
    lifecycle_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="submitted_for_review"
    )
    eligibility_criteria: Mapped[str | None] = mapped_column(String(500), nullable=True)
    positions_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    deadline_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=False), nullable=True)
    evaluation_criteria: Mapped[str | None] = mapped_column(Text, nullable=True)
    additional_instructions: Mapped[str | None] = mapped_column(Text, nullable=True)
    deliverable_spec_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    admin_review_note: Mapped[str | None] = mapped_column(String(500), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=False), nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=False), nullable=True)
    is_simulated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=False), default=utcnow, onupdate=utcnow
    )

    employer: Mapped[Employer] = relationship(back_populates="gigs")
    required_skills: Mapped[list["GigRequiredSkill"]] = relationship(
        back_populates="gig", cascade="all, delete-orphan"
    )


class GigRequiredSkill(Base):
    __tablename__ = "gig_required_skills"
    __table_args__ = (
        UniqueConstraint("gig_id", "skill_id", name="uq_gig_skill"),
        CheckConstraint(
            "min_proficiency IN ('beginner', 'intermediate', 'advanced')",
            name="ck_gig_skill_proficiency",
        ),
        Index("idx_gig_skills_skill", "skill_id"),
        _MYSQL_TABLE_ARGS,
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    gig_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("gigs.id", ondelete="CASCADE"), nullable=False
    )
    skill_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("skills.id"), nullable=False)
    min_proficiency: Mapped[str] = mapped_column(String(20), nullable=False, default="beginner")
    is_mandatory: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    gig: Mapped[Gig] = relationship(back_populates="required_skills")
    skill: Mapped[Skill] = relationship()


class Application(Base):
    __tablename__ = "applications"
    __table_args__ = (
        UniqueConstraint("gig_id", "student_id", name="uq_app_gig_student"),
        CheckConstraint(
            "match_score_snapshot >= 0 AND match_score_snapshot <= 100",
            name="ck_app_match_score",
        ),
        CheckConstraint(
            "status IN ('applied', 'submitted', 'under_admin_review', 'shortlisted_by_admin', "
            "'not_shortlisted_by_admin', 'forwarded_to_employer', 'shortlisted', "
            "'employer_approved', 'employer_rejected', 'rejected', 'assigned', 'completed')",
            name="ck_app_status",
        ),
        Index("idx_app_student", "student_id", "status"),
        Index("idx_app_gig", "gig_id", "status"),
        _MYSQL_TABLE_ARGS,
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    gig_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("gigs.id"), nullable=False)
    student_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("student_profiles.id"), nullable=False
    )
    project_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("student_projects.id", ondelete="SET NULL"), nullable=True
    )
    pitch_note: Mapped[str] = mapped_column(Text, nullable=False)
    match_score_snapshot: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="submitted")
    # Separate immutable-by-separation decision columns (Admin never overwritten by Employer)
    admin_decision: Mapped[str | None] = mapped_column(String(32), nullable=True)
    admin_review_note: Mapped[str | None] = mapped_column(String(500), nullable=True)
    admin_reviewed_by: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    admin_reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=False), nullable=True)
    forwarded_to_employer_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=False), nullable=True
    )
    employer_decision: Mapped[str | None] = mapped_column(String(32), nullable=True)
    employer_note: Mapped[str | None] = mapped_column(String(500), nullable=True)
    employer_reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=False), nullable=True
    )
    applied_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=False), default=utcnow, onupdate=utcnow
    )

    gig: Mapped[Gig] = relationship()
    student: Mapped[StudentProfile] = relationship()
    project: Mapped[StudentProject | None] = relationship()
    work_assignment: Mapped["WorkAssignment | None"] = relationship(
        back_populates="application", uselist=False
    )


class WorkAssignment(Base):
    __tablename__ = "work_assignments"
    __table_args__ = (
        CheckConstraint(
            "status IN ('in_progress', 'submitted', 'completed')",
            name="ck_work_status",
        ),
        Index("idx_work_status", "status"),
        _MYSQL_TABLE_ARGS,
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    application_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("applications.id"), nullable=False, unique=True
    )
    deliverable_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    submission_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="in_progress")
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), default=utcnow)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=False), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=False), nullable=True)

    application: Mapped[Application] = relationship(back_populates="work_assignment")
    escrow_record: Mapped["EscrowRecord | None"] = relationship(
        back_populates="work_assignment", uselist=False
    )


class EscrowRecord(Base):
    __tablename__ = "escrow_records"
    __table_args__ = (
        CheckConstraint("amount_inr > 0", name="ck_escrow_amount"),
        CheckConstraint("status IN ('held', 'released', 'refunded')", name="ck_escrow_status"),
        Index("idx_escrow_student_status", "student_id", "status"),
        Index("idx_escrow_employer", "employer_id"),
        _MYSQL_TABLE_ARGS,
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    work_assignment_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("work_assignments.id"), nullable=False, unique=True
    )
    gig_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("gigs.id"), nullable=False)
    student_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("student_profiles.id"), nullable=False
    )
    employer_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("employers.id"), nullable=False
    )
    amount_inr: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="held")
    is_simulated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    released_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=False), nullable=True)
    refunded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=False), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=False), default=utcnow, onupdate=utcnow
    )

    work_assignment: Mapped[WorkAssignment] = relationship(back_populates="escrow_record")
    employer: Mapped[Employer] = relationship()
    payment_record: Mapped["PaymentRecord | None"] = relationship(
        back_populates="escrow_record", uselist=False
    )


class PaymentRecord(Base):
    __tablename__ = "payment_records"
    __table_args__ = (
        CheckConstraint("amount_inr > 0", name="ck_payment_amount"),
        CheckConstraint(
            "status IN ('pending', 'processing', 'paid')",
            name="ck_payment_status",
        ),
        Index("idx_payment_student_status", "student_id", "status"),
        Index("idx_payment_employer", "employer_id"),
        _MYSQL_TABLE_ARGS,
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    escrow_record_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("escrow_records.id"), nullable=False, unique=True
    )
    student_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("student_profiles.id"), nullable=False
    )
    employer_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("employers.id"), nullable=False
    )
    gig_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("gigs.id"), nullable=False)
    amount_inr: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    reference_note: Mapped[str | None] = mapped_column(String(120), nullable=True)
    is_simulated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=False), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=False), default=utcnow, onupdate=utcnow
    )

    escrow_record: Mapped[EscrowRecord] = relationship(back_populates="payment_record")


class EarningsHistory(Base):
    __tablename__ = "earnings_history"
    __table_args__ = (
        CheckConstraint("amount_inr > 0", name="ck_earnings_amount"),
        Index("idx_earnings_student_date", "student_id", "recorded_at"),
        _MYSQL_TABLE_ARGS,
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("student_profiles.id"), nullable=False
    )
    payment_record_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("payment_records.id"), nullable=False, unique=True
    )
    gig_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("gigs.id"), nullable=False)
    gig_title_snapshot: Mapped[str] = mapped_column(String(160), nullable=False)
    category_snapshot: Mapped[str] = mapped_column(String(60), nullable=False)
    amount_inr: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    is_simulated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), default=utcnow)


class SkillProofAssessment(Base):
    __tablename__ = "skill_proof_assessments"
    __table_args__ = (
        CheckConstraint(
            "pass_threshold_pct >= 0 AND pass_threshold_pct <= 100",
            name="ck_assessment_threshold",
        ),
        Index("idx_assessments_skill", "skill_id"),
        _MYSQL_TABLE_ARGS,
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    skill_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("skills.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(140), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    questions_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False)
    # Server-side only; never exposed in GET responses.
    answer_key_json: Mapped[dict[str, str]] = mapped_column(JSON, nullable=False)
    pass_threshold_pct: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), nullable=False, default=Decimal("70.00")
    )
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=2)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    skill: Mapped[Skill] = relationship()


class SkillProofSubmission(Base):
    __tablename__ = "skill_proof_submissions"
    __table_args__ = (
        CheckConstraint("score_pct >= 0 AND score_pct <= 100", name="ck_proof_score"),
        Index("idx_proof_sub_student", "student_id", "assessment_id"),
        _MYSQL_TABLE_ARGS,
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    assessment_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("skill_proof_assessments.id"), nullable=False
    )
    student_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("student_profiles.id"), nullable=False
    )
    answers_json: Mapped[dict[str, str]] = mapped_column(JSON, nullable=False)
    score_pct: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    passed: Mapped[bool] = mapped_column(Boolean, nullable=False)
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), default=utcnow)


class GigReport(Base):
    __tablename__ = "gig_reports"
    __table_args__ = (
        CheckConstraint(
            "reason IN ('upfront_fee', 'unrealistic_pay', 'missing_employer_info', "
            "'unsafe_payment_request', 'other')",
            name="ck_report_reason",
        ),
        CheckConstraint(
            "status IN ('open', 'reviewed', 'dismissed')",
            name="ck_report_status",
        ),
        Index("idx_reports_gig_status", "gig_id", "status"),
        _MYSQL_TABLE_ARGS,
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    gig_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("gigs.id"), nullable=False)
    reporter_user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id"), nullable=False
    )
    reason: Mapped[str] = mapped_column(String(40), nullable=False)
    details: Mapped[str | None] = mapped_column(String(500), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="open")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), default=utcnow)


class AuditLog(Base):
    """Append-only audit trail. Application exposes no UPDATE or DELETE methods."""

    __tablename__ = "audit_logs"
    __table_args__ = (
        CheckConstraint(
            "actor_role IN ('student', 'employer', 'admin', 'system')",
            name="ck_audit_actor_role",
        ),
        Index("idx_audit_entity", "entity_type", "entity_id"),
        Index("idx_audit_created", "created_at"),
        _MYSQL_TABLE_ARGS,
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    actor_user_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    actor_role: Mapped[str] = mapped_column(String(20), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(40), nullable=False)
    entity_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    action: Mapped[str] = mapped_column(String(60), nullable=False)
    previous_state: Mapped[str | None] = mapped_column(String(40), nullable=True)
    new_state: Mapped[str] = mapped_column(String(40), nullable=False)
    note: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), default=utcnow)


# --- Managed Marketplace Tables (Mediation, Comms, Deliverables, History, Notifications) ---


class EmployerVerificationHistory(Base):
    __tablename__ = "employer_verification_history"
    __table_args__ = (
        Index("idx_evh_employer", "employer_id", "created_at"),
        _MYSQL_TABLE_ARGS,
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    employer_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("employers.id", ondelete="CASCADE"), nullable=False
    )
    actor_user_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    actor_role: Mapped[str] = mapped_column(String(20), nullable=False, default="admin")
    previous_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    new_status: Mapped[str] = mapped_column(String(32), nullable=False)
    reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), default=utcnow)


class MessageThread(Base):
    __tablename__ = "message_threads"
    __table_args__ = (
        Index("idx_thread_employer", "employer_id", "updated_at"),
        _MYSQL_TABLE_ARGS,
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    employer_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("employers.id", ondelete="CASCADE"), nullable=False
    )
    subject: Mapped[str] = mapped_column(String(180), nullable=False)
    related_entity_type: Mapped[str | None] = mapped_column(String(40), nullable=True)
    related_entity_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="open")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=False), default=utcnow, onupdate=utcnow
    )

    messages: Mapped[list["Message"]] = relationship(
        back_populates="thread", cascade="all, delete-orphan", order_by="Message.created_at"
    )


class Message(Base):
    __tablename__ = "messages"
    __table_args__ = (
        Index("idx_msg_thread", "thread_id", "created_at"),
        _MYSQL_TABLE_ARGS,
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    thread_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("message_threads.id", ondelete="CASCADE"), nullable=False
    )
    sender_user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"), nullable=False)
    sender_role: Mapped[str] = mapped_column(String(20), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    attachment_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    attachment_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    is_read_by_admin: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_read_by_employer: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), default=utcnow)

    thread: Mapped[MessageThread] = relationship(back_populates="messages")


class DeliverableSubmission(Base):
    """Versioned structured student deliverable submission with separate Admin & Employer reviews."""

    __tablename__ = "deliverable_submissions"
    __table_args__ = (
        Index("idx_dsub_work", "work_assignment_id", "version_number"),
        Index("idx_dsub_status", "status"),
        _MYSQL_TABLE_ARGS,
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    work_assignment_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("work_assignments.id", ondelete="CASCADE"), nullable=False
    )
    application_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("applications.id"), nullable=False
    )
    gig_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("gigs.id"), nullable=False)
    student_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("student_profiles.id"), nullable=False
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    external_urls_json: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    file_metadata_json: Mapped[list[dict[str, Any]] | None] = mapped_column(JSON, nullable=True)
    checklist_completed_json: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    declared_hours: Mapped[Decimal | None] = mapped_column(Numeric(6, 2), nullable=True)
    elapsed_hours: Mapped[Decimal | None] = mapped_column(Numeric(8, 2), nullable=True)
    deadline_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=False), nullable=True)
    is_on_time: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="under_admin_review")
    # Separate Admin screening decision (completeness/compliance ONLY)
    admin_decision: Mapped[str | None] = mapped_column(String(32), nullable=True)
    admin_note: Mapped[str | None] = mapped_column(String(500), nullable=True)
    admin_reviewed_by: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    admin_reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=False), nullable=True)
    forwarded_to_employer_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=False), nullable=True
    )
    # Separate Employer quality/creative decision
    employer_decision: Mapped[str | None] = mapped_column(String(32), nullable=True)
    employer_feedback: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    employer_reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=False), nullable=True
    )
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), default=utcnow)


class StatusHistory(Base):
    """Immutable lifecycle transition log for gigs, applications, deliverables, and employers."""

    __tablename__ = "status_history"
    __table_args__ = (
        Index("idx_sh_entity", "entity_type", "entity_id", "created_at"),
        _MYSQL_TABLE_ARGS,
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    entity_type: Mapped[str] = mapped_column(String(40), nullable=False)
    entity_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    actor_user_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    actor_role: Mapped[str] = mapped_column(String(20), nullable=False)
    previous_status: Mapped[str | None] = mapped_column(String(40), nullable=True)
    new_status: Mapped[str] = mapped_column(String(40), nullable=False)
    reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), default=utcnow)


class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = (
        Index("idx_notif_user_read", "user_id", "is_read", "created_at"),
        _MYSQL_TABLE_ARGS,
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    message: Mapped[str] = mapped_column(String(500), nullable=False)
    related_entity_type: Mapped[str | None] = mapped_column(String(40), nullable=True)
    related_entity_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    is_read: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), default=utcnow)


# --- Structured Deliverable Specifications & Secure File Metadata ---


class GigDeliverableSpec(Base):
    """Structured deliverable requirement configured by employer & approved by Admin."""

    __tablename__ = "gig_deliverable_specs"
    __table_args__ = (
        Index("idx_gds_gig", "gig_id"),
        _MYSQL_TABLE_ARGS,
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    gig_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("gigs.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    # file_upload | external_url
    submission_method: Mapped[str] = mapped_column(String(24), nullable=False, default="external_url")
    # image | pdf | document | video | source_code | github_repo | gitlab_repo | website | instagram_reel | youtube_video | google_drive | external_link
    category: Mapped[str] = mapped_column(String(32), nullable=False, default="external_link")
    accepted_formats_json: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    is_required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    required_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    max_file_size_mb: Mapped[Decimal] = mapped_column(
        Numeric(6, 2), nullable=False, default=Decimal("25.00")
    )
    instructions: Mapped[str | None] = mapped_column(Text, nullable=True)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), default=utcnow)


class DeliverableFile(Base):
    """Metadata for securely uploaded deliverable files (bytes stored on private disk via UUID)."""

    __tablename__ = "deliverable_files"
    __table_args__ = (
        Index("idx_df_owner", "uploaded_by_user_id"),
        _MYSQL_TABLE_ARGS,
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    uploaded_by_user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id"), nullable=False
    )
    work_assignment_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("work_assignments.id", ondelete="SET NULL"), nullable=True
    )
    original_filename: Mapped[str] = mapped_column(String(220), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    file_extension: Mapped[str] = mapped_column(String(16), nullable=False)
    detected_mime: Mapped[str] = mapped_column(String(100), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    sha256_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), default=utcnow)
