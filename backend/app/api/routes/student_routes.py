"""Student Skill Passport, Projects, Earnings, and Proof-of-Skill routes."""

from decimal import Decimal

from fastapi import APIRouter, Depends
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import get_db, utcnow
from app.core.errors import ConflictError, ForbiddenError, NotFoundError
from app.core.security import ActorContext, get_actor, require_role
from app.models.entities import (
    Application,
    EarningsHistory,
    Employer,
    EscrowRecord,
    Gig,
    PaymentRecord,
    SkillProofAssessment,
    SkillProofSubmission,
    StudentProfile,
    StudentProject,
    StudentSkill,
    User,
)
from app.schemas.dto import (
    ProjectCreateRequest,
    SkillAddRequest,
    SkillProofSubmitRequest,
    SkillUpdateRequest,
    StudentCreateRequest,
    StudentUpdateRequest,
)
from app.services.mappers import (
    get_or_create_skill,
    serialize_escrow,
    serialize_payment,
    serialize_student,
)

router = APIRouter(tags=["Students & Proof-of-Skill"])


def _get_student_or_404(db: Session, student_id: int) -> StudentProfile:
    student = db.get(StudentProfile, student_id)
    if student is None:
        raise NotFoundError(f"Student #{student_id} not found.")
    return student


def _assert_student_owner(actor: ActorContext, student: StudentProfile) -> None:
    require_role(actor, "student", "admin")
    if actor.role == "student" and actor.user_id != student.user_id:
        raise ForbiddenError("You can only modify your own Skill Passport.")


def _assert_student_read_access(db: Session, actor: ActorContext, student: StudentProfile) -> None:
    """Allow owner student, admin, or an employer with an Admin-forwarded application."""
    require_role(actor, "student", "employer", "admin")
    if actor.role == "admin":
        return
    if actor.role == "student":
        if actor.user_id != student.user_id:
            raise ForbiddenError("You can only view your own Skill Passport.")
        return
    # Employer can only inspect a student after Admin shortlists & forwards an application.
    forwarded = (
        db.query(Application.id)
        .join(Gig, Application.gig_id == Gig.id)
        .join(Employer, Gig.employer_id == Employer.id)
        .filter(
            Application.student_id == student.id,
            Employer.user_id == actor.user_id,
            Application.forwarded_to_employer_at.isnot(None),
        )
        .first()
    )
    if forwarded is None:
        raise ForbiddenError(
            "You can only view profiles of students shortlisted and forwarded to you by Admin."
        )


@router.post("/students", status_code=201)
def create_student(
    payload: StudentCreateRequest,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "admin")
    user = User(
        full_name=payload.full_name.strip(),
        email=payload.email.strip().lower(),
        role="student",
        is_demo=True,
    )
    db.add(user)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError("An account with this email already exists.") from exc

    profile = StudentProfile(
        user_id=user.id,
        academic_year=payload.academic_year.strip(),
        branch=payload.branch.strip(),
        bio=(payload.bio or "").strip(),
        experience_level=payload.experience_level,
        availability_hours_per_week=payload.availability_hours_per_week,
        preferred_schedule=payload.preferred_schedule,
        interests_json=payload.interests,
        earning_goal_inr=Decimal(str(payload.earning_goal_inr)),
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return serialize_student(profile)


@router.get("/students/{student_id}")
def get_student(
    student_id: int,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    student = _get_student_or_404(db, student_id)
    _assert_student_read_access(db, actor, student)
    return serialize_student(student)


@router.put("/students/{student_id}")
def update_student(
    student_id: int,
    payload: StudentUpdateRequest,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    student = _get_student_or_404(db, student_id)
    _assert_student_owner(actor, student)

    if payload.full_name is not None:
        student.user.full_name = payload.full_name.strip()
    if payload.academic_year is not None:
        student.academic_year = payload.academic_year.strip()
    if payload.branch is not None:
        student.branch = payload.branch.strip()
    if payload.bio is not None:
        student.bio = payload.bio.strip()
    if payload.experience_level is not None:
        student.experience_level = payload.experience_level
    if payload.availability_hours_per_week is not None:
        student.availability_hours_per_week = payload.availability_hours_per_week
    if payload.preferred_schedule is not None:
        student.preferred_schedule = payload.preferred_schedule
    if payload.interests is not None:
        student.interests_json = payload.interests
    if payload.earning_goal_inr is not None:
        student.earning_goal_inr = Decimal(str(payload.earning_goal_inr))
    if payload.phone_number is not None:
        from app.core.errors import BadRequestError
        from app.services.mediator import validate_phone_number

        if payload.phone_number.strip() == "":
            student.phone_number = None
        else:
            cc = payload.country_code or student.country_code or "+91"
            try:
                norm_cc, norm_num = validate_phone_number(cc, payload.phone_number)
            except ValueError as exc:
                raise BadRequestError(str(exc)) from exc
            student.country_code = norm_cc
            student.phone_number = norm_num
    elif payload.country_code is not None:
        student.country_code = payload.country_code.strip()

    student.updated_at = utcnow()
    db.commit()
    db.refresh(student)
    return serialize_student(student)


@router.post("/students/{student_id}/skills", status_code=201)
def add_student_skill(
    student_id: int,
    payload: SkillAddRequest,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    student = _get_student_or_404(db, student_id)
    _assert_student_owner(actor, student)

    skill = get_or_create_skill(db, payload.skill_name)
    existing = (
        db.query(StudentSkill)
        .filter(StudentSkill.student_id == student.id, StudentSkill.skill_id == skill.id)
        .first()
    )
    if existing is not None:
        existing.proficiency = payload.proficiency
        db.commit()
        db.refresh(existing)
        ss = existing
    else:
        ss = StudentSkill(
            student_id=student.id,
            skill_id=skill.id,
            proficiency=payload.proficiency,
            source="self_reported",
        )
        db.add(ss)
        db.commit()
        db.refresh(ss)

    return {
        "id": ss.id,
        "skill_id": ss.skill_id,
        "name": ss.skill.name,
        "category": ss.skill.category,
        "proficiency": ss.proficiency,
        "source": ss.source,
        "assessed_at": ss.assessed_at.isoformat() if ss.assessed_at else None,
    }


@router.put("/students/{student_id}/skills/{student_skill_id}")
def update_student_skill(
    student_id: int,
    student_skill_id: int,
    payload: SkillUpdateRequest,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    student = _get_student_or_404(db, student_id)
    _assert_student_owner(actor, student)

    ss = (
        db.query(StudentSkill)
        .filter(StudentSkill.id == student_skill_id, StudentSkill.student_id == student.id)
        .first()
    )
    if ss is None:
        raise NotFoundError("Skill record not found.")
    ss.proficiency = payload.proficiency
    db.commit()
    db.refresh(ss)
    return {
        "id": ss.id,
        "skill_id": ss.skill_id,
        "name": ss.skill.name,
        "proficiency": ss.proficiency,
        "source": ss.source,
        "assessed_at": ss.assessed_at.isoformat() if ss.assessed_at else None,
    }


@router.delete("/students/{student_id}/skills/{student_skill_id}")
def delete_student_skill(
    student_id: int,
    student_skill_id: int,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    student = _get_student_or_404(db, student_id)
    _assert_student_owner(actor, student)

    ss = (
        db.query(StudentSkill)
        .filter(StudentSkill.id == student_skill_id, StudentSkill.student_id == student.id)
        .first()
    )
    if ss is None:
        raise NotFoundError("Skill record not found.")
    db.delete(ss)
    db.commit()
    return {"deleted": True, "id": student_skill_id}


@router.post("/students/{student_id}/projects", status_code=201)
def add_student_project(
    student_id: int,
    payload: ProjectCreateRequest,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    student = _get_student_or_404(db, student_id)
    _assert_student_owner(actor, student)

    proj = StudentProject(
        student_id=student.id,
        title=payload.title.strip(),
        description=payload.description.strip(),
        skills_used_json=[s.strip() for s in payload.skills_used if s.strip()],
        project_url=payload.project_url,
    )
    db.add(proj)
    db.commit()
    db.refresh(proj)
    return {
        "id": proj.id,
        "title": proj.title,
        "description": proj.description,
        "skills_used": list(proj.skills_used_json or []),
        "project_url": proj.project_url,
        "created_at": proj.created_at.isoformat(),
    }


@router.delete("/students/{student_id}/projects/{project_id}")
def delete_student_project(
    student_id: int,
    project_id: int,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    student = _get_student_or_404(db, student_id)
    _assert_student_owner(actor, student)

    proj = (
        db.query(StudentProject)
        .filter(StudentProject.id == project_id, StudentProject.student_id == student.id)
        .first()
    )
    if proj is None:
        raise NotFoundError("Project not found.")
    db.delete(proj)
    db.commit()
    return {"deleted": True, "id": project_id}


@router.get("/students/{student_id}/earnings")
def get_student_earnings(
    student_id: int,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    student = _get_student_or_404(db, student_id)
    _assert_student_owner(actor, student)

    payments = (
        db.query(PaymentRecord)
        .filter(PaymentRecord.student_id == student.id)
        .order_by(PaymentRecord.updated_at.desc())
        .all()
    )
    escrows = db.query(EscrowRecord).filter(EscrowRecord.student_id == student.id).all()
    ledger = (
        db.query(EarningsHistory)
        .filter(EarningsHistory.student_id == student.id)
        .order_by(EarningsHistory.recorded_at.desc())
        .all()
    )

    from app.services.mediator import compute_dynamic_milestone

    paid_inr = round(sum(float(e.amount_inr) for e in ledger), 2)
    pending_inr = sum(float(p.amount_inr) for p in payments if p.status != "paid")
    escrow_held_inr = sum(float(e.amount_inr) for e in escrows if e.status == "held")
    goal_inr = float(student.earning_goal_inr)
    ms = compute_dynamic_milestone(paid_inr, step=500)

    by_category: dict[str, float] = {}
    for item in ledger:
        by_category[item.category_snapshot] = by_category.get(item.category_snapshot, 0.0) + float(
            item.amount_inr
        )

    gig_map: dict[int, Gig] = {}
    for p in payments:
        if p.gig_id not in gig_map:
            g = db.get(Gig, p.gig_id)
            if g:
                gig_map[p.gig_id] = g

    history_rows = []
    for p in payments:
        g = gig_map.get(p.gig_id)
        history_rows.append(
            {
                **serialize_payment(p),
                "gig_title": g.title if g else f"Gig #{p.gig_id}",
                "category": g.category if g else "General",
                "employer_name": g.employer.organization_name if g else "Demo Employer",
                "escrow": serialize_escrow(p.escrow_record),
            }
        )

    return {
        "student_id": student.id,
        "is_simulated": True,
        "disclaimer": (
            "Simulated escrow and payment status only — no real money, "
            "bank accounts, or UPI transactions are processed."
        ),
        "paid_inr": round(paid_inr, 2),
        "pending_inr": round(pending_inr, 2),
        "escrow_held_inr": round(escrow_held_inr, 2),
        "completed_gigs": len(ledger),
        "earning_goal_inr": ms["next_milestone_inr"],
        "milestone_pct": ms["milestone_progress_pct"],
        "milestone_reached": ms["milestone_reached"],
        **ms,
        "configured_goal_inr": goal_inr,
        "category_breakdown": [
            {"category": cat, "amount_inr": round(amt, 2)} for cat, amt in by_category.items()
        ],
        "payment_history": history_rows,
    }


# --- Proof-of-Skill Microtasks (P1) ---


@router.get("/skill-proofs")
def list_skill_proofs(db: Session = Depends(get_db)):
    items = (
        db.query(SkillProofAssessment)
        .filter(SkillProofAssessment.is_active.is_(True))
        .order_by(SkillProofAssessment.id)
        .all()
    )
    # Explicitly omit answer_key_json from API responses.
    return [
        {
            "id": a.id,
            "skill_id": a.skill_id,
            "skill_name": a.skill.name,
            "title": a.title,
            "description": a.description,
            "questions": a.questions_json,
            "pass_threshold_pct": float(a.pass_threshold_pct),
            "duration_minutes": a.duration_minutes,
            "badge_label": "Platform Demo Assessment",
        }
        for a in items
    ]


@router.get("/students/{student_id}/skill-proofs")
def list_student_skill_proof_submissions(
    student_id: int,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    student = _get_student_or_404(db, student_id)
    _assert_student_read_access(db, actor, student)
    subs = (
        db.query(SkillProofSubmission)
        .filter(SkillProofSubmission.student_id == student_id)
        .order_by(SkillProofSubmission.submitted_at.desc())
        .all()
    )
    return [
        {
            "id": s.id,
            "assessment_id": s.assessment_id,
            "score_pct": float(s.score_pct),
            "passed": s.passed,
            "submitted_at": s.submitted_at.isoformat(),
        }
        for s in subs
    ]


@router.post("/skill-proofs/{assessment_id}/submit", status_code=201)
def submit_skill_proof(
    assessment_id: int,
    payload: SkillProofSubmitRequest,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "student")
    assessment = db.get(SkillProofAssessment, assessment_id)
    if assessment is None or not assessment.is_active:
        raise NotFoundError("Proof-of-Skill assessment not found.")

    student = (
        db.query(StudentProfile).filter(StudentProfile.user_id == actor.user_id).first()
    )
    if student is None:
        raise NotFoundError("Student profile not found for current user.")

    answer_key = assessment.answer_key_json or {}
    total = max(1, len(answer_key))
    correct = sum(
        1
        for q_id, expected in answer_key.items()
        if str(payload.answers.get(q_id, "")).strip().lower() == str(expected).strip().lower()
    )
    score_pct = round((correct / total) * 100.0, 2)
    passed = score_pct >= float(assessment.pass_threshold_pct)

    sub = SkillProofSubmission(
        assessment_id=assessment.id,
        student_id=student.id,
        answers_json=payload.answers,
        score_pct=Decimal(str(score_pct)),
        passed=passed,
    )
    db.add(sub)

    skill_upgraded_to = None
    if passed:
        ss = (
            db.query(StudentSkill)
            .filter(
                StudentSkill.student_id == student.id,
                StudentSkill.skill_id == assessment.skill_id,
            )
            .first()
        )
        if ss is None:
            ss = StudentSkill(
                student_id=student.id,
                skill_id=assessment.skill_id,
                proficiency="beginner",
                source="assessed",
                assessed_at=utcnow(),
            )
            db.add(ss)
        else:
            ss.source = "assessed"
            ss.assessed_at = utcnow()
        skill_upgraded_to = "assessed"

    db.commit()
    db.refresh(sub)
    return {
        "submission_id": sub.id,
        "assessment_id": assessment.id,
        "score_pct": score_pct,
        "passed": passed,
        "skill_upgraded_to": skill_upgraded_to,
        "badge_label": "Platform Demo Assessment",
        "feedback": (
            f"Passed ({score_pct:.0f}%)! {assessment.skill.name} is now marked Assessed (Demo) "
            "on your Skill Passport."
            if passed
            else f"Scored {score_pct:.0f}% (need {float(assessment.pass_threshold_pct):.0f}%). "
            "Review and retry anytime!"
        ),
    }
