"""Applications, Work, Escrow, Payments, Dashboards, and Admin/Audit routes."""

from decimal import Decimal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload, selectinload

from app.api.routes.marketplace_routes import get_matcher
from app.core.database import get_db, utcnow
from app.core.errors import ConflictError, ForbiddenError, NotFoundError
from app.core.security import ActorContext, get_actor, require_role
from app.models.entities import (
    Application,
    AuditLog,
    EarningsHistory,
    Employer,
    EscrowRecord,
    Gig,
    GigReport,
    PaymentRecord,
    StudentProfile,
    WorkAssignment,
)
from app.schemas.dto import (
    AdminGigReviewRequest,
    ApplicationCreateRequest,
    ApplicationStatusUpdateRequest,
    EscrowUpdateRequest,
    PaymentUpdateRequest,
    WorkAssignmentUpdateRequest,
)
from app.services.audit import record_audit_log
from app.services.mediator import notify_admins, notify_user, record_status_history
from app.services.mappers import (
    compute_profile_completeness,
    serialize_application,
    serialize_escrow,
    serialize_gig,
    serialize_match,
    serialize_payment,
    serialize_student,
    serialize_work,
    to_gig_match_input,
    to_student_match_input,
)
from app.services.workflow import (
    has_approved_forwarded_deliverable,
    transition_application_status,
    transition_escrow_status,
    transition_payment_status,
    transition_work_status,
)

router = APIRouter(tags=["Workflow, Escrow, Payments & Admin"])


# --- Applications ---


@router.post("/applications", status_code=201)
def submit_application(
    payload: ApplicationCreateRequest,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "student")
    student = db.get(StudentProfile, payload.student_id)
    if student is None:
        raise NotFoundError("Student profile not found.")
    if actor.user_id != student.user_id:
        raise ForbiddenError("Cannot submit an application for another student.")

    gig = db.get(Gig, payload.gig_id)
    if gig is None:
        raise NotFoundError("Gig not found.")
    if (
        gig.status != "active"
        or gig.review_status == "flagged_hidden"
        or gig.lifecycle_status not in {"published", "active"}
        or gig.employer.verification_status in {"suspended", "rejected"}
    ):
        raise ConflictError("This gig is not currently accepting applications.")

    existing = (
        db.query(Application)
        .filter(Application.gig_id == gig.id, Application.student_id == student.id)
        .first()
    )
    if existing is not None:
        raise ConflictError("You have already applied to this gig.")

    matcher = get_matcher()
    explanation = matcher.score_pair(to_student_match_input(student), to_gig_match_input(gig))

    app_row = Application(
        gig_id=gig.id,
        student_id=student.id,
        project_id=payload.project_id,
        pitch_note=payload.pitch_note.strip(),
        match_score_snapshot=Decimal(str(explanation.overall_score)),
        status="submitted",
    )
    db.add(app_row)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        err_msg = str(getattr(exc, "orig", exc))
        if "uq_app_gig_student" in err_msg or "1062" in err_msg or "Duplicate" in err_msg:
            raise ConflictError("You have already applied to this gig.") from exc
        raise

    record_status_history(
        db,
        entity_type="application",
        entity_id=app_row.id,
        actor_user_id=actor.user_id,
        actor_role="student",
        previous_status=None,
        new_status="submitted",
        reason="Received by st.GigHouse Admin for screening.",
    )
    notify_user(
        db,
        user_id=student.user_id,
        title="Application Received",
        message=f"Your application for '{gig.title}' is now queued for Admin screening.",
        related_entity_type="application",
        related_entity_id=app_row.id,
    )
    notify_admins(
        db,
        title="New Student Application",
        message=f"{student.user.full_name} applied to '{gig.title}'.",
        related_entity_type="application",
        related_entity_id=app_row.id,
    )
    record_audit_log(
        db,
        actor_user_id=actor.user_id,
        actor_role="student",
        entity_type="application",
        entity_id=app_row.id,
        action="application_submitted",
        previous_state=None,
        new_state="submitted",
        note=f"Applied to gig #{gig.id} (fit snapshot: {explanation.overall_score}/100)",
    )
    db.commit()
    db.refresh(app_row)
    return serialize_application(app_row)


@router.get("/students/{student_id}/applications")
def list_student_applications(
    student_id: int,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "student", "admin")
    student = db.get(StudentProfile, student_id)
    if student is None:
        raise NotFoundError("Student not found.")
    if actor.role == "student" and actor.user_id != student.user_id:
        raise ForbiddenError("Cannot view another student's applications.")

    apps = (
        db.query(Application)
        .filter(Application.student_id == student.id)
        .order_by(Application.applied_at.desc())
        .all()
    )
    return [serialize_application(a) for a in apps]


@router.get("/gigs/{gig_id}/applicants")
def list_gig_applicants(
    gig_id: int,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "employer", "admin")
    gig = db.get(Gig, gig_id)
    if gig is None:
        raise NotFoundError("Gig not found.")
    if actor.role == "employer" and actor.user_id != gig.employer.user_id:
        raise ForbiddenError("Cannot view applicants for another employer's gig.")

    # Managed marketplace: Employers ONLY see Admin-shortlisted/forwarded applications.
    query = db.query(Application).filter(Application.gig_id == gig.id)
    if actor.role == "employer":
        query = query.filter(Application.forwarded_to_employer_at.isnot(None))
    apps = query.all()
    matcher = get_matcher()
    gig_in = to_gig_match_input(gig)

    results = []
    for a in apps:
        match_exp = matcher.score_pair(to_student_match_input(a.student), gig_in)
        results.append(
            {
                **serialize_application(a),
                "student": serialize_student(a.student),
                "match": serialize_match(match_exp),
            }
        )
    results.sort(key=lambda r: (-r["match"]["overall_score"], r["id"]))
    return results


@router.get("/applications/{application_id}/detail")
def get_application_detail(
    application_id: int,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "student", "employer", "admin")
    app_row = db.get(Application, application_id)
    if app_row is None:
        raise NotFoundError("Application not found.")
    if actor.role == "student" and actor.user_id != app_row.student.user_id:
        raise ForbiddenError("Cannot view another student's application.")
    if actor.role == "employer" and actor.user_id != app_row.gig.employer.user_id:
        raise ForbiddenError("Cannot view another employer's application.")
    # Managed marketplace: Employer cannot inspect unscreened applications by direct ID.
    if actor.role == "employer" and app_row.forwarded_to_employer_at is None:
        raise ForbiddenError("This application has not been shortlisted and forwarded by Admin yet.")

    matcher = get_matcher()
    exp = matcher.score_pair(
        to_student_match_input(app_row.student), to_gig_match_input(app_row.gig)
    )
    return {
        **serialize_application(app_row),
        "student": serialize_student(app_row.student),
        "gig": serialize_gig(app_row.gig),
        "match": serialize_match(exp),
    }


@router.patch("/applications/{application_id}/status")
def update_application_status(
    application_id: int,
    payload: ApplicationStatusUpdateRequest,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "employer", "admin")
    app_row = db.get(Application, application_id)
    if app_row is None:
        raise NotFoundError("Application not found.")
    if actor.role == "employer" and actor.user_id != app_row.gig.employer.user_id:
        raise ForbiddenError("Cannot manage applications for another employer's gig.")
    if actor.role == "employer" and payload.status in {"shortlisted", "shortlisted_by_admin", "under_admin_review", "forwarded_to_employer"}:
        raise ForbiddenError("Only st.GigHouse Admin can shortlist or forward applications.")
    if actor.role == "employer" and app_row.forwarded_to_employer_at is None:
        raise ForbiddenError("Application has not been shortlisted and forwarded by Admin yet.")

    if actor.role == "employer":
        app_row.employer_decision = payload.status
        app_row.employer_reviewed_at = utcnow()

    updated = transition_application_status(
        db, app_row, payload.status, actor, employer_note=payload.employer_note
    )
    return serialize_application(updated)


# --- Work Assignments, Escrow, Payments ---


@router.get("/employers/{employer_id}/work-payments")
def list_employer_work_payments(
    employer_id: int,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "employer", "admin")
    emp = db.get(Employer, employer_id)
    if emp is None:
        raise NotFoundError("Employer not found.")
    if actor.role == "employer" and actor.user_id != emp.user_id:
        raise ForbiddenError("Cannot view another employer's engagements.")

    escrows = (
        db.query(EscrowRecord)
        .filter(EscrowRecord.employer_id == emp.id)
        .order_by(EscrowRecord.id.desc())
        .all()
    )
    rows = []
    for e in escrows:
        work = e.work_assignment
        app_row = work.application
        approved_deliv = has_approved_forwarded_deliverable(db, work.id)
        rows.append(
            {
                "work_assignment_id": work.id,
                "application_id": app_row.id,
                "gig_id": e.gig_id,
                "gig_title": app_row.gig.title,
                "student_id": e.student_id,
                "student_name": app_row.student.user.full_name,
                "has_approved_forwarded_deliverable": approved_deliv,
                "work": serialize_work(work),
                "escrow": serialize_escrow(e),
                "payment": serialize_payment(e.payment_record) if e.payment_record else None,
            }
        )
    return rows


@router.get("/work-assignments/{work_id}")
def get_work_assignment(
    work_id: int,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "student", "employer", "admin")
    work = db.get(WorkAssignment, work_id)
    if work is None:
        raise NotFoundError("Work assignment not found.")
    if actor.role == "student" and actor.user_id != work.application.student.user_id:
        raise ForbiddenError("Cannot view another student's work assignment.")
    if actor.role == "employer" and actor.user_id != work.application.gig.employer.user_id:
        raise ForbiddenError("Cannot view another employer's work assignment.")
    return serialize_work(work)


@router.patch("/work-assignments/{work_id}")
def update_work_assignment(
    work_id: int,
    payload: WorkAssignmentUpdateRequest,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "student", "employer", "admin")
    work = db.get(WorkAssignment, work_id)
    if work is None:
        raise NotFoundError("Work assignment not found.")
    if actor.role == "student" and actor.user_id != work.application.student.user_id:
        raise ForbiddenError("Cannot update another student's work assignment.")
    if actor.role == "employer" and actor.user_id != work.application.gig.employer.user_id:
        raise ForbiddenError("Cannot update another employer's work assignment.")

    updated = transition_work_status(
        db, work, payload.status, actor, submission_note=payload.submission_note
    )
    return serialize_work(updated)


@router.get("/escrow/{escrow_id}")
def get_escrow(
    escrow_id: int,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "student", "employer", "admin")
    escrow = db.get(EscrowRecord, escrow_id)
    if escrow is None:
        raise NotFoundError("Escrow record not found.")
    if actor.role == "student" and actor.user_id != escrow.work_assignment.application.student.user_id:
        raise ForbiddenError("Cannot view another student's escrow record.")
    if actor.role == "employer" and actor.user_id != escrow.employer.user_id:
        raise ForbiddenError("Cannot view another employer's escrow record.")
    return serialize_escrow(escrow)


@router.patch("/escrow/{escrow_id}")
def update_escrow(
    escrow_id: int,
    payload: EscrowUpdateRequest,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    # Explicit student lockout before ownership lookup.
    if actor.role == "student":
        raise ForbiddenError("Students cannot release or modify escrow records.")
    require_role(actor, "employer", "admin")

    escrow = db.get(EscrowRecord, escrow_id)
    if escrow is None:
        raise NotFoundError("Escrow record not found.")
    if actor.role == "employer" and actor.user_id != escrow.employer.user_id:
        raise ForbiddenError("Cannot manage escrow belonging to another employer.")

    updated = transition_escrow_status(db, escrow, payload.status, actor, note=payload.note)
    return serialize_escrow(updated)


@router.get("/payments/{payment_id}")
def get_payment(
    payment_id: int,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "student", "employer", "admin")
    payment = db.get(PaymentRecord, payment_id)
    if payment is None:
        raise NotFoundError("Payment record not found.")
    if (
        actor.role == "student"
        and actor.user_id != payment.escrow_record.work_assignment.application.student.user_id
    ):
        raise ForbiddenError("Cannot view another student's payment record.")
    if actor.role == "employer" and actor.user_id != payment.escrow_record.employer.user_id:
        raise ForbiddenError("Cannot view another employer's payment record.")
    return serialize_payment(payment)


@router.patch("/payments/{payment_id}")
def update_payment(
    payment_id: int,
    payload: PaymentUpdateRequest,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    if actor.role == "student":
        raise ForbiddenError("Students cannot update or release payment records.")
    require_role(actor, "employer", "admin")

    payment = db.get(PaymentRecord, payment_id)
    if payment is None:
        raise NotFoundError("Payment record not found.")
    if actor.role == "employer" and actor.user_id != payment.escrow_record.employer.user_id:
        raise ForbiddenError("Cannot manage payments belonging to another employer.")

    updated = transition_payment_status(
        db, payment, payload.status, actor, reference_note=payload.reference_note
    )
    return serialize_payment(updated)


# --- Dashboards ---


@router.get("/dashboard/student/{student_id}")
def get_student_dashboard(
    student_id: int,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    from app.models.entities import EscrowRecord as _Escrow, GigRequiredSkill, StudentSkill

    require_role(actor, "student", "admin")
    student = (
        db.query(StudentProfile)
        .options(
            joinedload(StudentProfile.user),
            selectinload(StudentProfile.skills).joinedload(StudentSkill.skill),
            selectinload(StudentProfile.projects),
        )
        .filter(StudentProfile.id == student_id)
        .first()
    )
    if student is None:
        raise NotFoundError("Student not found.")
    if actor.role == "student" and actor.user_id != student.user_id:
        raise ForbiddenError("Cannot view another student's dashboard.")

    ledger = db.query(EarningsHistory).filter(EarningsHistory.student_id == student.id).all()
    payments = db.query(PaymentRecord).filter(PaymentRecord.student_id == student.id).all()
    escrows = db.query(EscrowRecord).filter(EscrowRecord.student_id == student.id).all()

    from app.services.mediator import compute_dynamic_milestone

    paid_inr = round(sum(float(e.amount_inr) for e in ledger), 2)
    pending_inr = sum(float(p.amount_inr) for p in payments if p.status != "paid")
    escrow_held_inr = sum(float(e.amount_inr) for e in escrows if e.status == "held")
    ms = compute_dynamic_milestone(paid_inr, step=500)

    gigs = (
        db.query(Gig)
        .join(Employer, Gig.employer_id == Employer.id)
        .options(
            joinedload(Gig.employer),
            selectinload(Gig.required_skills).joinedload(GigRequiredSkill.skill),
        )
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
    ranked = matcher.rank_gigs(to_student_match_input(student), [to_gig_match_input(g) for g in gigs])[
        :3
    ]
    gig_map = {g.id: g for g in gigs}

    apps = (
        db.query(Application)
        .options(
            joinedload(Application.gig).joinedload(Gig.employer),
            joinedload(Application.student).joinedload(StudentProfile.user),
            joinedload(Application.project),
            joinedload(Application.work_assignment)
            .joinedload(WorkAssignment.escrow_record)
            .joinedload(_Escrow.payment_record),
        )
        .filter(Application.student_id == student.id)
        .order_by(Application.applied_at.desc())
        .all()
    )
    applied_ids = {a.gig_id for a in apps}

    return {
        "student": serialize_student(student),
        "completeness_pct": compute_profile_completeness(student),
        "earnings": {
            "paid_inr": round(paid_inr, 2),
            "pending_inr": round(pending_inr, 2),
            "escrow_held_inr": round(escrow_held_inr, 2),
            "completed_gigs": len(ledger),
            "earning_goal_inr": ms["next_milestone_inr"],
            "milestone_pct": ms["milestone_progress_pct"],
            "milestone_reached": ms["milestone_reached"],
            **ms,
        },
        "recommended_gigs": [
            serialize_gig(
                gig_map[exp.gig_id],
                match=serialize_match(exp),
                already_applied=(exp.gig_id in applied_ids),
            )
            for exp in ranked
        ],
        "recent_applications": [serialize_application(a) for a in apps[:4]],
    }


@router.get("/dashboard/employer/{employer_id}")
def get_employer_dashboard(
    employer_id: int,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "employer", "admin")
    emp = db.get(Employer, employer_id)
    if emp is None:
        raise NotFoundError("Employer not found.")
    if actor.role == "employer" and actor.user_id != emp.user_id:
        raise ForbiddenError("Cannot view another employer's dashboard.")

    gigs = db.query(Gig).filter(Gig.employer_id == emp.id).all()
    gig_ids = [g.id for g in gigs]
    # Managed marketplace: Employer dashboard counts & recent list EXCLUDE Admin-pending apps!
    if gig_ids:
        app_query = db.query(Application).filter(Application.gig_id.in_(gig_ids))
        if actor.role == "employer":
            app_query = app_query.filter(Application.forwarded_to_employer_at.isnot(None))
        apps = app_query.order_by(Application.applied_at.desc()).all()
    else:
        apps = []
    escrows = db.query(EscrowRecord).filter(EscrowRecord.employer_id == emp.id).all()

    return {
        "employer": {
            "id": emp.id,
            "organization_name": emp.organization_name,
            "verification_status": emp.verification_status,
            "is_simulated": emp.is_simulated,
        },
        "kpis": {
            "active_gigs": sum(1 for g in gigs if g.status == "active"),
            "total_gigs": len(gigs),
            "total_applicants": len(apps),
            "pending_reviews": sum(
                1
                for a in apps
                if a.status in {"forwarded_to_employer", "shortlisted", "applied"}
            ),
            "escrow_held_inr": round(
                sum(float(e.amount_inr) for e in escrows if e.status == "held"), 2
            ),
        },
        "recent_applicants": [serialize_application(a) for a in apps[:5]],
    }


# --- Admin Moderation, Trust Summary & Audit Logs ---


@router.get("/admin/reviews")
def list_admin_reviews(
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "admin")
    gigs = db.query(Gig).order_by(Gig.id.desc()).all()
    items = []
    for g in gigs:
        reports = (
            db.query(GigReport)
            .filter(GigReport.gig_id == g.id)
            .order_by(GigReport.created_at.desc())
            .all()
        )
        items.append(
            {
                **serialize_gig(g),
                "report_count": len(reports),
                "open_report_count": sum(1 for r in reports if r.status == "open"),
                "reports": [
                    {
                        "id": r.id,
                        "reason": r.reason,
                        "details": r.details,
                        "status": r.status,
                        "created_at": r.created_at.isoformat(),
                    }
                    for r in reports
                ],
            }
        )
    # Surface reported/risky listings first.
    risk_rank = {"high": 0, "caution": 1, "low": 2}
    items.sort(key=lambda x: (-x["open_report_count"], risk_rank.get(x["risk_level"], 3), -x["id"]))
    return items


@router.patch("/admin/gigs/{gig_id}")
def admin_update_gig_review(
    gig_id: int,
    payload: AdminGigReviewRequest,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "admin")
    gig = db.get(Gig, gig_id)
    if gig is None:
        raise NotFoundError("Gig not found.")
    prev = gig.review_status
    gig.review_status = payload.review_status
    gig.updated_at = utcnow()

    record_audit_log(
        db,
        actor_user_id=actor.user_id,
        actor_role="admin",
        entity_type="gig",
        entity_id=gig.id,
        action=f"gig_review_{payload.review_status}",
        previous_state=prev,
        new_state=payload.review_status,
        note=payload.note,
    )
    db.commit()
    db.refresh(gig)
    return serialize_gig(gig)


@router.get("/admin/trust-summary")
def get_admin_trust_summary(
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "admin")
    gigs = db.query(Gig).all()
    reports = db.query(GigReport).all()
    rule_counts: dict[str, int] = {}
    for g in gigs:
        for ind in g.risk_indicators_json or []:
            code = ind.get("code", "unknown")
            if code != "baseline_clear":
                rule_counts[code] = rule_counts.get(code, 0) + 1

    return {
        "total_gigs": len(gigs),
        "active_visible_gigs": sum(
            1 for g in gigs if g.status == "active" and g.review_status != "flagged_hidden"
        ),
        "risk_breakdown": {
            "low": sum(1 for g in gigs if g.risk_level == "low"),
            "caution": sum(1 for g in gigs if g.risk_level == "caution"),
            "high": sum(1 for g in gigs if g.risk_level == "high"),
        },
        "open_reports": sum(1 for r in reports if r.status == "open"),
        "rule_frequencies": [
            {"rule": k, "count": v}
            for k, v in sorted(rule_counts.items(), key=lambda kv: -kv[1])
        ],
    }


@router.get("/admin/audit-logs")
def list_audit_logs(
    entity_type: str | None = Query(default=None, max_length=40),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "admin")
    query = db.query(AuditLog)
    if entity_type and entity_type.lower() != "all":
        query = query.filter(AuditLog.entity_type == entity_type)
    logs = query.order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(limit).all()
    return [
        {
            "id": log.id,
            "actor_user_id": log.actor_user_id,
            "actor_role": log.actor_role,
            "entity_type": log.entity_type,
            "entity_id": log.entity_id,
            "action": log.action,
            "previous_state": log.previous_state,
            "new_state": log.new_state,
            "note": log.note,
            "created_at": log.created_at.isoformat(),
        }
        for log in logs
    ]


@router.get("/admin/users")
def list_admin_users(
    role: str | None = Query(default=None),
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    from app.models.entities import User

    require_role(actor, "admin")
    query = db.query(User)
    if role and role.lower() in {"student", "employer", "admin"}:
        query = query.filter(User.role == role.lower())
    users = query.order_by(User.id).all()
    return [
        {
            "id": u.id,
            "full_name": u.full_name,
            "email": u.email,
            "role": u.role,
            "is_active": u.is_active,
            "email_verified": u.email_verified,
            "is_demo": u.is_demo,
            "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
            "created_at": u.created_at.isoformat(),
        }
        for u in users
    ]


class AdminUserStatusUpdateRequest(BaseModel):
    is_active: bool
    note: str | None = Field(default=None, max_length=400)


@router.patch("/admin/users/{user_id}/status")
def toggle_admin_user_status(
    user_id: int,
    payload: AdminUserStatusUpdateRequest,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    from app.models.entities import User

    require_role(actor, "admin")
    if actor.user_id == user_id:
        raise ConflictError("Admins cannot deactivate their own active account.")
    user = db.get(User, user_id)
    if user is None:
        raise NotFoundError("User not found.")
    is_active = payload.is_active
    prev = "active" if user.is_active else "inactive"
    nxt = "active" if is_active else "inactive"
    user.is_active = is_active
    user.updated_at = utcnow()
    record_audit_log(
        db,
        actor_user_id=actor.user_id,
        actor_role="admin",
        entity_type="user",
        entity_id=user.id,
        action=f"user_set_{nxt}",
        previous_state=prev,
        new_state=nxt,
        note=(payload.note or "").strip()[:400] or None,
    )
    db.commit()
    return {"id": user.id, "is_active": user.is_active}
