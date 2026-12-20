"""Employers, Gigs, Trust Reports, and AI Matching routes."""

from decimal import Decimal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.ai.matcher import HybridGigMatcher
from app.ai.semantic import get_primary_semantic_scorer
from app.core.config import get_settings
from app.core.database import get_db, utcnow
from app.core.errors import ForbiddenError, NotFoundError
from app.core.security import ActorContext, get_actor, require_role
from app.models.entities import (
    Application,
    Employer,
    Gig,
    GigReport,
    GigRequiredSkill,
    StudentProfile,
)
from app.schemas.dto import (
    EmployerVerificationUpdateRequest,
    GigCreateRequest,
    GigReportCreateRequest,
    GigUpdateRequest,
)
from app.services.audit import record_audit_log
from app.services.mediator import notify_admins, record_status_history
from app.services.mappers import (
    get_or_create_skill,
    serialize_employer,
    serialize_gig,
    serialize_match,
    to_gig_match_input,
    to_student_match_input,
)
from app.trust.rules import evaluate_gig_risk

router = APIRouter(tags=["Employers, Gigs & Matching"])


def get_matcher() -> HybridGigMatcher:
    settings = get_settings()
    scorer = get_primary_semantic_scorer(settings.match_model_name)
    return HybridGigMatcher(semantic_scorer=scorer, weights=settings.match_weights)


# --- Employers ---


@router.get("/employers/{employer_id}")
def get_employer(employer_id: int, db: Session = Depends(get_db)):
    emp = db.get(Employer, employer_id)
    if emp is None:
        raise NotFoundError(f"Employer #{employer_id} not found.")
    return serialize_employer(emp)


@router.get("/employers/{employer_id}/gigs")
def list_employer_gigs(
    employer_id: int,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "employer", "admin")
    emp = db.get(Employer, employer_id)
    if emp is None:
        raise NotFoundError(f"Employer #{employer_id} not found.")
    if actor.role == "employer" and actor.user_id != emp.user_id:
        raise ForbiddenError("Cannot view gigs belonging to another employer.")

    gigs = db.query(Gig).filter(Gig.employer_id == emp.id).order_by(Gig.id.desc()).all()
    results = []
    for g in gigs:
        count_q = db.query(Application).filter(Application.gig_id == g.id)
        if actor.role == "employer":
            count_q = count_q.filter(Application.forwarded_to_employer_at.isnot(None))
        count = count_q.count()
        results.append({**serialize_gig(g), "applicant_count": count})
    return results


@router.patch("/employers/{employer_id}/verification")
def update_employer_verification(
    employer_id: int,
    payload: EmployerVerificationUpdateRequest,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "admin")
    emp = db.get(Employer, employer_id)
    if emp is None:
        raise NotFoundError(f"Employer #{employer_id} not found.")
    prev = emp.verification_status
    emp.verification_status = payload.verification_status
    emp.verification_note = payload.verification_note
    emp.verified_at = utcnow() if payload.verification_status == "demo_verified" else None
    emp.updated_at = utcnow()

    record_audit_log(
        db,
        actor_user_id=actor.user_id,
        actor_role="admin",
        entity_type="employer",
        entity_id=emp.id,
        action="employer_verification_updated_simulated",
        previous_state=prev,
        new_state=payload.verification_status,
        note=payload.verification_note,
    )
    db.commit()
    db.refresh(emp)
    return serialize_employer(emp)


# --- Gigs ---


@router.get("/gigs")
def list_gigs(
    q: str | None = Query(default=None, max_length=100),
    category: str | None = Query(default=None, max_length=60),
    experience: str | None = Query(default=None),
    beginner_only: bool = Query(default=False),
    min_budget: float | None = Query(default=None, ge=0),
    max_budget: float | None = Query(default=None, ge=0),
    student_id: int | None = Query(default=None, gt=0),
    sort: str = Query(default="best_match"),
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    student = None
    if student_id is not None:
        require_role(actor, "student", "admin")
        student = db.get(StudentProfile, student_id)
        if student is not None and actor.role == "student" and actor.user_id != student.user_id:
            raise ForbiddenError("Cannot request personalized matches for another student.")

    query = (
        db.query(Gig)
        .join(Employer, Gig.employer_id == Employer.id)
        .filter(
            Gig.status == "active",
            Gig.review_status != "flagged_hidden",
            Gig.lifecycle_status.in_(("published", "active")),
            Employer.verification_status.notin_(("suspended", "rejected")),
        )
    )
    if category and category.lower() != "all":
        query = query.filter(Gig.category == category)
    if experience and experience.lower() != "all":
        query = query.filter(Gig.required_experience == experience)
    if beginner_only:
        query = query.filter(Gig.is_beginner_friendly.is_(True))
    if min_budget is not None:
        query = query.filter(Gig.budget_inr >= Decimal(str(min_budget)))
    if max_budget is not None:
        query = query.filter(Gig.budget_inr <= Decimal(str(max_budget)))

    gigs = query.order_by(Gig.id.desc()).all()
    if q and q.strip():
        needle = q.strip().lower()
        gigs = [
            g
            for g in gigs
            if needle in g.title.lower()
            or needle in g.description.lower()
            or needle in g.category.lower()
            or any(needle in rs.skill.name.lower() for rs in g.required_skills)
        ]

    applied_ids: set[int] = set()
    matcher = get_matcher() if student else None
    student_in = to_student_match_input(student) if student else None

    if student:
        applied_ids = {
            a.gig_id
            for a in db.query(Application.gig_id)
            .filter(Application.student_id == student.id)
            .all()
        }

    items = []
    for g in gigs:
        match_dict = None
        if matcher and student_in:
            match_dict = serialize_match(matcher.score_pair(student_in, to_gig_match_input(g)))
        items.append(
            serialize_gig(g, match=match_dict, already_applied=(g.id in applied_ids))
        )

    if sort == "best_match" and student:
        items.sort(key=lambda x: (-(x["match"]["overall_score"] if x["match"] else 0.0), x["id"]))
    elif sort == "highest_pay":
        items.sort(key=lambda x: (-x["budget_inr"], x["id"]))
    else:
        items.sort(key=lambda x: -x["id"])

    return items


@router.get("/gigs/{gig_id}")
def get_gig(
    gig_id: int,
    student_id: int | None = Query(default=None, gt=0),
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    gig = db.get(Gig, gig_id)
    if gig is None:
        raise NotFoundError(f"Gig #{gig_id} not found.")
    is_privileged = actor.role == "admin" or (
        actor.role == "employer" and actor.user_id == gig.employer.user_id
    )
    if not is_privileged and (
        gig.employer.verification_status in {"suspended", "rejected"}
        or gig.lifecycle_status not in {"published", "active"}
        or gig.review_status == "flagged_hidden"
    ):
        raise NotFoundError("This gig is no longer available.")

    match_dict = None
    already_applied = False
    if student_id:
        require_role(actor, "student", "employer", "admin")
        student = db.get(StudentProfile, student_id)
        if student:
            if actor.role == "student" and actor.user_id != student.user_id:
                raise ForbiddenError("Cannot view match details for another student.")
            if actor.role == "employer":
                forwarded = (
                    db.query(Application.id)
                    .filter(
                        Application.gig_id == gig.id,
                        Application.student_id == student.id,
                        Application.forwarded_to_employer_at.isnot(None),
                    )
                    .first()
                )
                if actor.user_id != gig.employer.user_id or forwarded is None:
                    raise ForbiddenError("Not authorized to view match details for this student.")
            matcher = get_matcher()
            match_dict = serialize_match(
                matcher.score_pair(to_student_match_input(student), to_gig_match_input(gig))
            )
            already_applied = (
                db.query(Application)
                .filter(Application.gig_id == gig.id, Application.student_id == student.id)
                .first()
                is not None
            )

    return serialize_gig(gig, match=match_dict, already_applied=already_applied)


@router.post("/gigs", status_code=201)
def create_gig(
    payload: GigCreateRequest,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "employer")
    emp = db.query(Employer).filter(Employer.user_id == actor.user_id).first()
    if emp is None:
        raise NotFoundError("Employer profile not found for current user.")

    risk_level, indicators = evaluate_gig_risk(
        title=payload.title,
        description=payload.description,
        deliverables=payload.deliverables,
        budget_inr=payload.budget_inr,
        duration_days=payload.duration_days,
        required_hours_per_week=payload.required_hours_per_week,
        employer_description=emp.description,
        contact_info_present=emp.contact_info_present,
        verification_status=emp.verification_status,
    )

    gig = Gig(
        employer_id=emp.id,
        title=payload.title.strip(),
        category=payload.category.strip(),
        description=payload.description.strip(),
        deliverables=payload.deliverables.strip(),
        budget_inr=Decimal(str(payload.budget_inr)),
        duration_days=payload.duration_days,
        required_hours_per_week=payload.required_hours_per_week,
        required_experience=payload.required_experience,
        is_beginner_friendly=payload.is_beginner_friendly,
        status="active",
        review_status="under_review",
        lifecycle_status="submitted_for_review",
        risk_level=risk_level,
        risk_indicators_json=indicators,
        is_simulated=True,
    )
    db.add(gig)
    db.flush()

    record_status_history(
        db,
        entity_type="gig",
        entity_id=gig.id,
        actor_user_id=actor.user_id,
        actor_role="employer",
        previous_status="draft",
        new_status="submitted_for_review",
        reason="Submitted by employer for Admin review & approval.",
    )
    notify_admins(
        db,
        title="New Gig Submitted for Review",
        message=f"{emp.organization_name} submitted '{gig.title}' (₹{payload.budget_inr:.0f}).",
        related_entity_type="gig",
        related_entity_id=gig.id,
    )

    seen_skill_ids: set[int] = set()
    for req in payload.required_skills:
        skill = get_or_create_skill(db, req.skill_name, category=payload.category)
        if skill.id in seen_skill_ids:
            continue
        seen_skill_ids.add(skill.id)
        db.add(
            GigRequiredSkill(
                gig_id=gig.id,
                skill_id=skill.id,
                min_proficiency=req.min_proficiency,
                is_mandatory=req.is_mandatory,
            )
        )

    db.commit()
    db.refresh(gig)
    return serialize_gig(gig)


@router.patch("/gigs/{gig_id}")
def update_gig(
    gig_id: int,
    payload: GigUpdateRequest,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "employer", "admin")
    gig = db.get(Gig, gig_id)
    if gig is None:
        raise NotFoundError(f"Gig #{gig_id} not found.")
    if actor.role == "employer" and actor.user_id != gig.employer.user_id:
        raise ForbiddenError("You can only modify your own gigs.")

    for field in (
        "title",
        "category",
        "description",
        "deliverables",
        "duration_days",
        "required_hours_per_week",
        "required_experience",
        "is_beginner_friendly",
        "status",
    ):
        val = getattr(payload, field)
        if val is not None:
            setattr(gig, field, val.strip() if isinstance(val, str) else val)

    if payload.budget_inr is not None:
        gig.budget_inr = Decimal(str(payload.budget_inr))

    risk_level, indicators = evaluate_gig_risk(
        title=gig.title,
        description=gig.description,
        deliverables=gig.deliverables,
        budget_inr=float(gig.budget_inr),
        duration_days=gig.duration_days,
        required_hours_per_week=gig.required_hours_per_week,
        employer_description=gig.employer.description,
        contact_info_present=gig.employer.contact_info_present,
        verification_status=gig.employer.verification_status,
    )
    gig.risk_level = risk_level
    gig.risk_indicators_json = indicators
    gig.updated_at = utcnow()
    db.commit()
    db.refresh(gig)
    return serialize_gig(gig)


@router.post("/gigs/{gig_id}/report", status_code=201)
def report_gig(
    gig_id: int,
    payload: GigReportCreateRequest,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "student", "employer", "admin")
    gig = db.get(Gig, gig_id)
    if gig is None:
        raise NotFoundError(f"Gig #{gig_id} not found.")

    report = GigReport(
        gig_id=gig.id,
        reporter_user_id=actor.user_id,
        reason=payload.reason,
        details=payload.details,
        status="open",
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return {
        "id": report.id,
        "gig_id": report.gig_id,
        "reason": report.reason,
        "status": report.status,
        "created_at": report.created_at.isoformat(),
    }


# --- AI Matching ---


@router.get("/matching/recommendations/{student_id}")
def get_recommendations(
    student_id: int,
    limit: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "student", "admin")
    student = db.get(StudentProfile, student_id)
    if student is None:
        raise NotFoundError(f"Student #{student_id} not found.")
    if actor.role == "student" and actor.user_id != student.user_id:
        raise ForbiddenError("Cannot view recommendations for another student.")
    gigs = (
        db.query(Gig)
        .join(Employer, Gig.employer_id == Employer.id)
        .filter(
            Gig.status == "active",
            Gig.review_status != "flagged_hidden",
            Gig.lifecycle_status.in_(("published", "active")),
            Employer.verification_status.notin_(("suspended", "rejected")),
        )
        .order_by(Gig.id)
        .all()
    )
    matcher = get_matcher()
    student_in = to_student_match_input(student)
    ranked = matcher.rank_gigs(student_in, [to_gig_match_input(g) for g in gigs])[:limit]
    gig_by_id = {g.id: g for g in gigs}

    applied_ids = {
        a.gig_id
        for a in db.query(Application.gig_id).filter(Application.student_id == student.id).all()
    }
    return [
        serialize_gig(
            gig_by_id[exp.gig_id],
            match=serialize_match(exp),
            already_applied=(exp.gig_id in applied_ids),
        )
        for exp in ranked
    ]


@router.get("/matching/explain/{student_id}/{gig_id}")
def explain_match(
    student_id: int,
    gig_id: int,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "student", "employer", "admin")
    student = db.get(StudentProfile, student_id)
    if student is None:
        raise NotFoundError(f"Student #{student_id} not found.")
    gig = db.get(Gig, gig_id)
    if gig is None:
        raise NotFoundError(f"Gig #{gig_id} not found.")
    if actor.role == "student" and actor.user_id != student.user_id:
        raise ForbiddenError("Cannot view match explanation for another student.")
    if actor.role == "employer":
        forwarded = (
            db.query(Application.id)
            .filter(
                Application.gig_id == gig.id,
                Application.student_id == student.id,
                Application.forwarded_to_employer_at.isnot(None),
            )
            .first()
        )
        if actor.user_id != gig.employer.user_id or forwarded is None:
            raise ForbiddenError("Not authorized to view match explanation for this student.")
    matcher = get_matcher()
    exp = matcher.score_pair(to_student_match_input(student), to_gig_match_input(gig))
    return serialize_match(exp)
