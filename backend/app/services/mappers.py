"""Shared DTO serialization and matching-input builders."""

from sqlalchemy.orm import Session

from app.ai.matcher import GigMatchInput, SkillItem, StudentMatchInput
from app.ai.synonyms import normalize_skill_name
from app.models.entities import (
    Application,
    Employer,
    EscrowRecord,
    Gig,
    PaymentRecord,
    Skill,
    StudentProfile,
    WorkAssignment,
)


def get_or_create_skill(db: Session, name: str, category: str = "General") -> Skill:
    norm = normalize_skill_name(name)
    existing = db.query(Skill).filter(Skill.normalized_name == norm).first()
    if existing is not None:
        return existing
    clean_display = name.strip()
    skill = Skill(name=clean_display, normalized_name=norm, category=category, synonyms_json=[])
    db.add(skill)
    db.flush()
    return skill


def compute_profile_completeness(student: StudentProfile) -> int:
    score = 20  # Base account created
    if student.bio and len(student.bio.strip()) >= 15:
        score += 20
    if len(student.skills) >= 2:
        score += 25
    elif len(student.skills) == 1:
        score += 12
    if len(student.projects) >= 1:
        score += 20
    if student.availability_hours_per_week > 0:
        score += 15
    return min(100, score)


def to_student_match_input(student: StudentProfile) -> StudentMatchInput:
    return StudentMatchInput(
        student_id=student.id,
        academic_year=student.academic_year,
        branch=student.branch,
        bio=student.bio or "",
        experience_level=student.experience_level,
        availability_hours_per_week=student.availability_hours_per_week,
        interests=list(student.interests_json or []),
        skills=[
            SkillItem(
                name=ss.skill.name,
                proficiency=ss.proficiency,
                source=ss.source,
                synonyms=list(ss.skill.synonyms_json or []),
            )
            for ss in student.skills
        ],
        projects=[f"{p.title}: {p.description}" for p in student.projects],
    )


def to_gig_match_input(gig: Gig) -> GigMatchInput:
    return GigMatchInput(
        gig_id=gig.id,
        title=gig.title,
        category=gig.category,
        description=gig.description,
        deliverables=gig.deliverables,
        required_experience=gig.required_experience,
        required_hours_per_week=gig.required_hours_per_week,
        is_beginner_friendly=gig.is_beginner_friendly,
        required_skills=[
            SkillItem(
                name=rs.skill.name,
                proficiency=rs.min_proficiency,
                is_mandatory=rs.is_mandatory,
                synonyms=list(rs.skill.synonyms_json or []),
            )
            for rs in gig.required_skills
        ],
    )


def serialize_student(student: StudentProfile) -> dict:
    return {
        "id": student.id,
        "user_id": student.user_id,
        "full_name": student.user.full_name,
        "email": student.user.email,
        "is_demo": student.user.is_demo,
        "academic_year": student.academic_year,
        "branch": student.branch,
        "bio": student.bio or "",
        "experience_level": student.experience_level,
        "availability_hours_per_week": student.availability_hours_per_week,
        "preferred_schedule": student.preferred_schedule,
        "interests": list(student.interests_json or []),
        "earning_goal_inr": float(student.earning_goal_inr),
        "country_code": student.country_code,
        "phone_number": student.phone_number or "",
        "phone_verified": student.phone_verified,
        "completeness_pct": compute_profile_completeness(student),
        "skills": [
            {
                "id": ss.id,
                "skill_id": ss.skill_id,
                "name": ss.skill.name,
                "category": ss.skill.category,
                "proficiency": ss.proficiency,
                "source": ss.source,
                "assessed_at": ss.assessed_at.isoformat() if ss.assessed_at else None,
            }
            for ss in sorted(student.skills, key=lambda s: s.skill.name.lower())
        ],
        "projects": [
            {
                "id": p.id,
                "title": p.title,
                "description": p.description,
                "skills_used": list(p.skills_used_json or []),
                "project_url": p.project_url,
                "created_at": p.created_at.isoformat(),
            }
            for p in sorted(student.projects, key=lambda p: p.id, reverse=True)
        ],
    }


def serialize_employer(employer: Employer) -> dict:
    return {
        "id": employer.id,
        "user_id": employer.user_id,
        "organization_name": employer.organization_name,
        "organization_type": employer.organization_type,
        "description": employer.description or "",
        "contact_info_present": employer.contact_info_present,
        "verification_status": employer.verification_status,
        "verification_note": employer.verification_note,
        "verified_at": employer.verified_at.isoformat() if employer.verified_at else None,
        "is_simulated": employer.is_simulated,
    }


def serialize_gig(gig: Gig, *, match: dict | None = None, already_applied: bool = False) -> dict:
    return {
        "id": gig.id,
        "employer_id": gig.employer_id,
        "employer": serialize_employer(gig.employer),
        "title": gig.title,
        "category": gig.category,
        "description": gig.description,
        "deliverables": gig.deliverables,
        "budget_inr": float(gig.budget_inr),
        "duration_days": gig.duration_days,
        "required_hours_per_week": gig.required_hours_per_week,
        "required_experience": gig.required_experience,
        "is_beginner_friendly": gig.is_beginner_friendly,
        "status": gig.status,
        "review_status": gig.review_status,
        "lifecycle_status": gig.lifecycle_status,
        "risk_level": gig.risk_level,
        "risk_indicators": list(gig.risk_indicators_json or []),
        "is_simulated": gig.is_simulated,
        "required_skills": [
            {
                "id": rs.id,
                "skill_id": rs.skill_id,
                "name": rs.skill.name,
                "min_proficiency": rs.min_proficiency,
                "is_mandatory": rs.is_mandatory,
            }
            for rs in sorted(gig.required_skills, key=lambda r: r.skill.name.lower())
        ],
        "already_applied": already_applied,
        "match": match,
        "created_at": gig.created_at.isoformat(),
        "updated_at": gig.updated_at.isoformat(),
    }


def serialize_match(explanation) -> dict:
    return {
        "student_id": explanation.student_id,
        "gig_id": explanation.gig_id,
        "model": explanation.model,
        "overall_score": explanation.overall_score,
        "fit_label": explanation.fit_label,
        "weights": explanation.weights,
        "components": explanation.components,
        "matched_skills": explanation.matched_skills,
        "missing_skills": explanation.missing_skills,
        "insufficient_skills": explanation.insufficient_skills,
        "explanation_bullets": explanation.explanation_bullets,
        "cold_start_prompt": explanation.cold_start_prompt,
        "disclaimer": explanation.disclaimer,
    }


def serialize_escrow(escrow: EscrowRecord) -> dict:
    return {
        "id": escrow.id,
        "work_assignment_id": escrow.work_assignment_id,
        "gig_id": escrow.gig_id,
        "student_id": escrow.student_id,
        "employer_id": escrow.employer_id,
        "amount_inr": float(escrow.amount_inr),
        "status": escrow.status,
        "is_simulated": escrow.is_simulated,
        "released_at": escrow.released_at.isoformat() if escrow.released_at else None,
        "refunded_at": escrow.refunded_at.isoformat() if escrow.refunded_at else None,
        "created_at": escrow.created_at.isoformat(),
        "updated_at": escrow.updated_at.isoformat(),
    }


def serialize_payment(payment: PaymentRecord) -> dict:
    return {
        "id": payment.id,
        "escrow_record_id": payment.escrow_record_id,
        "student_id": payment.student_id,
        "employer_id": payment.employer_id,
        "gig_id": payment.gig_id,
        "amount_inr": float(payment.amount_inr),
        "status": payment.status,
        "reference_note": payment.reference_note,
        "is_simulated": payment.is_simulated,
        "paid_at": payment.paid_at.isoformat() if payment.paid_at else None,
        "created_at": payment.created_at.isoformat(),
        "updated_at": payment.updated_at.isoformat(),
    }


def serialize_work(work: WorkAssignment) -> dict:
    return {
        "id": work.id,
        "application_id": work.application_id,
        "deliverable_summary": work.deliverable_summary,
        "submission_note": work.submission_note,
        "status": work.status,
        "assigned_at": work.assigned_at.isoformat(),
        "submitted_at": work.submitted_at.isoformat() if work.submitted_at else None,
        "completed_at": work.completed_at.isoformat() if work.completed_at else None,
        "escrow": serialize_escrow(work.escrow_record) if work.escrow_record else None,
        "payment": (
            serialize_payment(work.escrow_record.payment_record)
            if work.escrow_record and work.escrow_record.payment_record
            else None
        ),
    }


def serialize_application(app: Application) -> dict:
    return {
        "id": app.id,
        "gig_id": app.gig_id,
        "gig_title": app.gig.title,
        "gig_budget_inr": float(app.gig.budget_inr),
        "employer_name": app.gig.employer.organization_name,
        "student_id": app.student_id,
        "student_name": app.student.user.full_name,
        "project_id": app.project_id,
        "project_title": app.project.title if app.project else None,
        "pitch_note": app.pitch_note,
        "match_score_snapshot": float(app.match_score_snapshot),
        "status": app.status,
        "admin_decision": app.admin_decision,
        "admin_review_note": app.admin_review_note,
        "employer_decision": app.employer_decision,
        "employer_note": app.employer_note,
        "forwarded_to_employer_at": (
            app.forwarded_to_employer_at.isoformat() if app.forwarded_to_employer_at else None
        ),
        "applied_at": app.applied_at.isoformat(),
        "updated_at": app.updated_at.isoformat(),
        "work_assignment": serialize_work(app.work_assignment) if app.work_assignment else None,
    }
