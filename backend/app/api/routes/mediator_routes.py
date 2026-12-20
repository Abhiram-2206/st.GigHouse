"""Managed Marketplace routes: Admin Mediation, Employer Verification,
Admin-Employer Messaging, Structured Deliverables, Notifications & History.
"""

from decimal import Decimal
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db, utcnow
from app.core.errors import BadRequestError, ConflictError, ForbiddenError, NotFoundError
from app.core.security import ActorContext, get_actor, require_role
from app.models.entities import (
    Application,
    DeliverableSubmission,
    Employer,
    EmployerVerificationHistory,
    EscrowRecord,
    Gig,
    GigReport,
    Message,
    MessageThread,
    Notification,
    PaymentRecord,
    StatusHistory,
    StudentProfile,
    User,
    WorkAssignment,
)
from app.services.audit import record_audit_log
from app.services.mappers import serialize_application, serialize_gig, serialize_student
from app.services.mediator import (
    ALLOWED_FILE_EXTENSIONS,
    MAX_FILE_SIZE_MB,
    notify_admins,
    notify_user,
    record_status_history,
    validate_safe_url,
)

router = APIRouter(tags=["Managed Marketplace & Admin Mediation"])


# --- Schemas ---


class EmployerProfileUpdate(BaseModel):
    organization_name: str | None = Field(default=None, min_length=2, max_length=140)
    organization_type: str | None = Field(default=None, min_length=2, max_length=60)
    description: str | None = Field(default=None, max_length=2000)
    official_email: str | None = Field(default=None, max_length=180)
    operating_address: str | None = Field(default=None, max_length=300)
    contact_person_name: str | None = Field(default=None, max_length=120)
    contact_person_designation: str | None = Field(default=None, max_length=80)
    business_phone: str | None = Field(default=None, max_length=30)
    website_url: str | None = Field(default=None, max_length=300)
    social_url: str | None = Field(default=None, max_length=300)
    verification_docs: list[dict[str, Any]] | None = None


class AdminEmployerVerifyRequest(BaseModel):
    verification_status: str = Field(
        pattern="^(unverified|pending_review|additional_info_required|verified|rejected|suspended)$"
    )
    reason: str = Field(default="", max_length=500)


class AdminGigDecisionRequest(BaseModel):
    action: str = Field(
        pattern="^(approve|reject|request_changes|publish|hide|suspend|reactivate)$"
    )
    reason: str = Field(default="", max_length=500)


class AdminApplicationScreenRequest(BaseModel):
    decision: str = Field(pattern="^(shortlist|not_shortlist|under_review)$")
    note: str = Field(default="", max_length=500)


class DeliverableFileMeta(BaseModel):
    file_id: int | None = None
    file_name: str = Field(min_length=1, max_length=200)
    size_mb: float = Field(gt=0)
    mime_type: str | None = Field(default=None, max_length=100)
    download_url: str | None = Field(default=None, max_length=300)


class DeliverableSubmitRequest(BaseModel):
    description: str = Field(min_length=5, max_length=2000)
    external_urls: list[str] = Field(default_factory=list)
    files: list[DeliverableFileMeta] = Field(default_factory=list)
    checklist_completed: list[str] = Field(default_factory=list)
    declared_hours: float | None = Field(default=None, ge=0, le=500)


class AdminDeliverableScreenRequest(BaseModel):
    decision: str = Field(pattern="^(shortlist|not_shortlist|changes_requested)$")
    note: str = Field(default="", max_length=500)


class EmployerDeliverableReviewRequest(BaseModel):
    decision: str = Field(pattern="^(approved|rejected|revision_requested)$")
    feedback: str = Field(default="", max_length=1000)


class CreateThreadRequest(BaseModel):
    employer_id: int = Field(gt=0)
    subject: str = Field(min_length=3, max_length=180)
    body: str = Field(min_length=2, max_length=3000)
    related_entity_type: str | None = Field(default=None, max_length=40)
    related_entity_id: int | None = Field(default=None, gt=0)


class SendMessageRequest(BaseModel):
    body: str = Field(min_length=1, max_length=3000)
    attachment_name: str | None = Field(default=None, max_length=200)
    attachment_url: str | None = Field(default=None, max_length=500)


# --- Serializers ---


def _serialize_private_employer(emp: Employer) -> dict:
    return {
        "id": emp.id,
        "user_id": emp.user_id,
        "organization_name": emp.organization_name,
        "organization_type": emp.organization_type,
        "description": emp.description or "",
        "official_email": emp.official_email or emp.user.email,
        "operating_address": emp.operating_address or "",
        "contact_person_name": emp.contact_person_name or emp.user.full_name,
        "contact_person_designation": emp.contact_person_designation or "",
        "business_phone": emp.business_phone or "",
        "website_url": emp.website_url or "",
        "social_url": emp.social_url or "",
        "verification_docs": list(emp.verification_docs_json or []),
        "email_verified": emp.user.email_verified,
        "account_active": emp.user.is_active,
        "verification_status": emp.verification_status,
        "verification_note": emp.verification_note,
        "verified_at": emp.verified_at.isoformat() if emp.verified_at else None,
        "is_simulated": emp.is_simulated,
        "created_at": emp.created_at.isoformat(),
    }


def _serialize_deliverable(sub: DeliverableSubmission, db: Session) -> dict:
    gig = db.get(Gig, sub.gig_id)
    student = db.get(StudentProfile, sub.student_id)
    return {
        "id": sub.id,
        "work_assignment_id": sub.work_assignment_id,
        "application_id": sub.application_id,
        "gig_id": sub.gig_id,
        "gig_title": gig.title if gig else f"Gig #{sub.gig_id}",
        "employer_name": gig.employer.organization_name if gig else "Employer",
        "student_id": sub.student_id,
        "student_name": student.user.full_name if student else f"Student #{sub.student_id}",
        "version_number": sub.version_number,
        "description": sub.description,
        "external_urls": list(sub.external_urls_json or []),
        "files": list(sub.file_metadata_json or []),
        "checklist_completed": list(sub.checklist_completed_json or []),
        "declared_hours": float(sub.declared_hours) if sub.declared_hours is not None else None,
        "elapsed_hours": float(sub.elapsed_hours) if sub.elapsed_hours is not None else None,
        "deadline_at": sub.deadline_at.isoformat() if sub.deadline_at else None,
        "is_on_time": sub.is_on_time,
        "status": sub.status,
        "admin_decision": sub.admin_decision,
        "admin_note": sub.admin_note,
        "admin_reviewed_at": sub.admin_reviewed_at.isoformat() if sub.admin_reviewed_at else None,
        "forwarded_to_employer_at": (
            sub.forwarded_to_employer_at.isoformat() if sub.forwarded_to_employer_at else None
        ),
        "employer_decision": sub.employer_decision,
        "employer_feedback": sub.employer_feedback,
        "employer_reviewed_at": (
            sub.employer_reviewed_at.isoformat() if sub.employer_reviewed_at else None
        ),
        "submitted_at": sub.submitted_at.isoformat(),
    }


# --- 1. Admin Overview Metrics ---


@router.get("/admin/overview")
def admin_overview(
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "admin")
    gigs = db.query(Gig).all()
    emps = db.query(Employer).all()
    apps = db.query(Application).all()
    subs = db.query(DeliverableSubmission).all()
    payments = db.query(PaymentRecord).all()
    reports = db.query(GigReport).all()
    escrows = db.query(EscrowRecord).all()

    return {
        "pending_gig_approvals": sum(
            1 for g in gigs if g.lifecycle_status in {"submitted_for_review", "under_admin_review"}
        ),
        "verified_employers": sum(
            1 for e in emps if e.verification_status in {"verified", "demo_verified"}
        ),
        "pending_employer_verification": sum(
            1
            for e in emps
            if e.verification_status
            in {"pending_review", "unverified", "additional_info_required"}
        ),
        "applications_awaiting_review": sum(
            1
            for a in apps
            if a.status in {"submitted", "applied", "under_admin_review"}
        ),
        "applications_shortlisted": sum(
            1
            for a in apps
            if a.admin_decision == "shortlisted"
            or a.status
            in {"shortlisted_by_admin", "forwarded_to_employer", "employer_approved", "assigned", "completed"}
        ),
        "applications_awaiting_employer": sum(
            1 for a in apps if a.status in {"forwarded_to_employer", "shortlisted"}
        ),
        "deliverables_awaiting_review": sum(1 for s in subs if s.status == "under_admin_review"),
        "deliverables_forwarded": sum(
            1 for s in subs if s.status in {"forwarded_to_employer", "employer_approved", "employer_rejected"}
        ),
        "deliverables_awaiting_employer": sum(
            1 for s in subs if s.status == "forwarded_to_employer"
        ),
        "completed_gigs": sum(1 for a in apps if a.status == "completed"),
        "pending_simulated_payments": sum(1 for p in payments if p.status != "paid"),
        "escrow_held_inr": round(
            sum(float(e.amount_inr) for e in escrows if e.status == "held"), 2
        ),
        "open_reports": sum(1 for r in reports if r.status == "open"),
    }


# --- 2. Employer Private Profile & Admin Verification Management ---


@router.get("/employers/{employer_id}/profile")
def get_private_employer_profile(
    employer_id: int,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "employer", "admin")
    emp = db.get(Employer, employer_id)
    if emp is None:
        raise NotFoundError("Employer not found.")
    if actor.role == "employer" and actor.user_id != emp.user_id:
        raise ForbiddenError("Cannot view another employer's private profile.")
    return _serialize_private_employer(emp)


@router.put("/employers/{employer_id}/profile")
def update_private_employer_profile(
    employer_id: int,
    payload: EmployerProfileUpdate,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "employer", "admin")
    emp = db.get(Employer, employer_id)
    if emp is None:
        raise NotFoundError("Employer not found.")
    if actor.role == "employer" and actor.user_id != emp.user_id:
        raise ForbiddenError("Cannot edit another employer's profile.")

    for url_field in ("website_url", "social_url"):
        val = getattr(payload, url_field)
        if val is not None and val.strip():
            try:
                setattr(emp, url_field, validate_safe_url(val))
            except ValueError as exc:
                raise BadRequestError(str(exc)) from exc

    for field in (
        "organization_name",
        "organization_type",
        "description",
        "official_email",
        "operating_address",
        "contact_person_name",
        "contact_person_designation",
        "business_phone",
    ):
        val = getattr(payload, field)
        if val is not None:
            setattr(emp, field, val.strip())

    if payload.verification_docs is not None:
        emp.verification_docs_json = payload.verification_docs

    emp.contact_info_present = bool(
        (emp.description and emp.description.strip())
        and (emp.official_email or emp.business_phone)
    )
    emp.updated_at = utcnow()
    db.commit()
    db.refresh(emp)
    return _serialize_private_employer(emp)


@router.get("/admin/employers")
def admin_list_employers(
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "admin")
    emps = db.query(Employer).order_by(Employer.id).all()
    rows = []
    for emp in emps:
        gig_count = db.query(Gig).filter(Gig.employer_id == emp.id).count()
        rows.append({**_serialize_private_employer(emp), "gig_count": gig_count})
    return rows


@router.get("/admin/employers/{employer_id}")
def admin_get_employer_detail(
    employer_id: int,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "admin")
    emp = db.get(Employer, employer_id)
    if emp is None:
        raise NotFoundError("Employer not found.")
    gigs = db.query(Gig).filter(Gig.employer_id == emp.id).order_by(Gig.id.desc()).all()
    history = (
        db.query(EmployerVerificationHistory)
        .filter(EmployerVerificationHistory.employer_id == emp.id)
        .order_by(EmployerVerificationHistory.created_at.desc())
        .all()
    )
    return {
        "employer": _serialize_private_employer(emp),
        "gigs": [serialize_gig(g) for g in gigs],
        "verification_history": [
            {
                "id": h.id,
                "previous_status": h.previous_status,
                "new_status": h.new_status,
                "reason": h.reason,
                "actor_role": h.actor_role,
                "created_at": h.created_at.isoformat(),
            }
            for h in history
        ],
    }


@router.patch("/admin/employers/{employer_id}/verify")
def admin_verify_employer(
    employer_id: int,
    payload: AdminEmployerVerifyRequest,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "admin")
    emp = db.get(Employer, employer_id)
    if emp is None:
        raise NotFoundError("Employer not found.")
    if payload.verification_status in {"rejected", "suspended", "additional_info_required"} and not payload.reason.strip():
        raise BadRequestError("A reason is required for reject, suspend, or additional-info actions.")

    prev = emp.verification_status
    emp.verification_status = payload.verification_status
    emp.verification_note = payload.reason.strip() or None
    emp.verified_at = utcnow() if payload.verification_status == "verified" else emp.verified_at
    emp.updated_at = utcnow()

    if payload.verification_status == "suspended":
        emp.user.is_active = False
    elif prev == "suspended" and payload.verification_status in {"verified", "pending_review", "unverified"}:
        emp.user.is_active = True

    db.add(
        EmployerVerificationHistory(
            employer_id=emp.id,
            actor_user_id=actor.user_id,
            actor_role="admin",
            previous_status=prev,
            new_status=payload.verification_status,
            reason=payload.reason.strip() or None,
        )
    )
    record_status_history(
        db,
        entity_type="employer",
        entity_id=emp.id,
        actor_user_id=actor.user_id,
        actor_role="admin",
        previous_status=prev,
        new_status=payload.verification_status,
        reason=payload.reason.strip() or None,
    )
    record_audit_log(
        db,
        actor_user_id=actor.user_id,
        actor_role="admin",
        entity_type="employer",
        entity_id=emp.id,
        action=f"employer_verification_{payload.verification_status}",
        previous_state=prev,
        new_state=payload.verification_status,
        note=payload.reason.strip() or None,
    )
    notify_user(
        db,
        user_id=emp.user_id,
        title=f"Verification Status: {payload.verification_status.replace('_', ' ').title()}",
        message=payload.reason.strip() or f"Your organization status is now '{payload.verification_status}'.",
        related_entity_type="employer",
        related_entity_id=emp.id,
    )
    db.commit()
    db.refresh(emp)
    return _serialize_private_employer(emp)


# --- 3. Admin Gig Approval Workflow ---


@router.patch("/admin/gigs/{gig_id}/decision")
def admin_gig_decision(
    gig_id: int,
    payload: AdminGigDecisionRequest,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "admin")
    gig = db.get(Gig, gig_id)
    if gig is None:
        raise NotFoundError("Gig not found.")
    if payload.action in {"reject", "request_changes", "suspend"} and not payload.reason.strip():
        raise BadRequestError("A reason is required when rejecting, requesting changes, or suspending a gig.")

    prev = gig.lifecycle_status
    now = utcnow()
    if payload.action in {"approve", "publish"}:
        gig.lifecycle_status = "published"
        gig.status = "active"
        gig.review_status = "active"
        gig.approved_at = gig.approved_at or now
        gig.published_at = now
    elif payload.action == "reject":
        gig.lifecycle_status = "rejected"
        gig.status = "closed"
        gig.review_status = "flagged_hidden"
    elif payload.action == "request_changes":
        gig.lifecycle_status = "changes_requested"
        gig.review_status = "under_review"
    elif payload.action == "hide":
        gig.lifecycle_status = "hidden"
        gig.review_status = "flagged_hidden"
    elif payload.action == "suspend":
        gig.lifecycle_status = "suspended"
        gig.status = "closed"
        gig.review_status = "flagged_hidden"
    elif payload.action == "reactivate":
        gig.lifecycle_status = "published"
        gig.status = "active"
        gig.review_status = "active"

    gig.admin_review_note = payload.reason.strip() or None
    gig.updated_at = now

    record_status_history(
        db,
        entity_type="gig",
        entity_id=gig.id,
        actor_user_id=actor.user_id,
        actor_role="admin",
        previous_status=prev,
        new_status=gig.lifecycle_status,
        reason=payload.reason.strip() or None,
    )
    record_audit_log(
        db,
        actor_user_id=actor.user_id,
        actor_role="admin",
        entity_type="gig",
        entity_id=gig.id,
        action=f"gig_{payload.action}",
        previous_state=prev,
        new_state=gig.lifecycle_status,
        note=payload.reason.strip() or None,
    )
    notify_user(
        db,
        user_id=gig.employer.user_id,
        title=f"Gig '{gig.title}': {gig.lifecycle_status.replace('_', ' ').title()}",
        message=payload.reason.strip() or f"Admin performed '{payload.action}' on your gig.",
        related_entity_type="gig",
        related_entity_id=gig.id,
    )
    db.commit()
    db.refresh(gig)
    return {**serialize_gig(gig), "lifecycle_status": gig.lifecycle_status}


# --- 4. Admin Application Screening & Shortlisting ---


@router.get("/admin/applications")
def admin_list_applications(
    gig_id: int | None = Query(default=None, gt=0),
    student_id: int | None = Query(default=None, gt=0),
    status: str | None = Query(default=None),
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "admin")
    q = db.query(Application)
    if gig_id:
        q = q.filter(Application.gig_id == gig_id)
    if student_id:
        q = q.filter(Application.student_id == student_id)
    if status and status != "all":
        q = q.filter(Application.status == status)
    apps = q.order_by(Application.applied_at.desc()).all()
    return [
        {
            **serialize_application(a),
            "student": serialize_student(a.student),
            "admin_decision": a.admin_decision,
            "admin_review_note": a.admin_review_note,
            "employer_decision": a.employer_decision,
        }
        for a in apps
    ]


@router.patch("/admin/applications/{application_id}/screen")
def admin_screen_application(
    application_id: int,
    payload: AdminApplicationScreenRequest,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "admin")
    app_row = db.get(Application, application_id)
    if app_row is None:
        raise NotFoundError("Application not found.")
    if app_row.status in {"assigned", "completed", "employer_approved", "employer_rejected"}:
        raise ConflictError("Cannot re-screen an application after employer decision/assignment.")
    if payload.decision == "not_shortlist" and not payload.note.strip():
        raise BadRequestError("Please provide a reason when not shortlisting an application.")

    prev = app_row.status
    now = utcnow()
    app_row.admin_reviewed_by = actor.user_id
    app_row.admin_reviewed_at = now
    app_row.admin_review_note = payload.note.strip() or None

    if payload.decision == "shortlist":
        app_row.admin_decision = "shortlisted"
        app_row.status = "forwarded_to_employer"
        app_row.forwarded_to_employer_at = now
        notify_user(
            db,
            user_id=app_row.student.user_id,
            title="Application Shortlisted by Admin!",
            message=f"Your application for '{app_row.gig.title}' was shortlisted and forwarded to the employer.",
            related_entity_type="application",
            related_entity_id=app_row.id,
        )
        notify_user(
            db,
            user_id=app_row.gig.employer.user_id,
            title="New Shortlisted Applicant Forwarded",
            message=f"st.GigHouse Admin forwarded a shortlisted candidate for '{app_row.gig.title}'.",
            related_entity_type="application",
            related_entity_id=app_row.id,
        )
    elif payload.decision == "not_shortlist":
        app_row.admin_decision = "not_shortlisted"
        app_row.status = "not_shortlisted_by_admin"
        notify_user(
            db,
            user_id=app_row.student.user_id,
            title="Application Update",
            message=f"Your application for '{app_row.gig.title}' was not shortlisted. Reason: {payload.note.strip()}",
            related_entity_type="application",
            related_entity_id=app_row.id,
        )
    else:
        app_row.status = "under_admin_review"

    app_row.updated_at = now
    record_status_history(
        db,
        entity_type="application",
        entity_id=app_row.id,
        actor_user_id=actor.user_id,
        actor_role="admin",
        previous_status=prev,
        new_status=app_row.status,
        reason=payload.note.strip() or None,
    )
    record_audit_log(
        db,
        actor_user_id=actor.user_id,
        actor_role="admin",
        entity_type="application",
        entity_id=app_row.id,
        action=f"admin_application_{payload.decision}",
        previous_state=prev,
        new_state=app_row.status,
        note=payload.note.strip() or None,
    )
    db.commit()
    db.refresh(app_row)
    return {
        **serialize_application(app_row),
        "admin_decision": app_row.admin_decision,
        "admin_review_note": app_row.admin_review_note,
        "employer_decision": app_row.employer_decision,
    }


# --- 5. Structured Deliverable Submissions & Admin/Employer Reviews ---


@router.post("/work-assignments/{work_id}/submissions", status_code=201)
def submit_structured_deliverable(
    work_id: int,
    payload: DeliverableSubmitRequest,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "student")
    work = db.get(WorkAssignment, work_id)
    if work is None:
        raise NotFoundError("Work assignment not found.")
    if actor.user_id != work.application.student.user_id:
        raise ForbiddenError("Cannot submit deliverables for another student's assignment.")

    existing = (
        db.query(DeliverableSubmission)
        .filter(DeliverableSubmission.work_assignment_id == work.id)
        .order_by(DeliverableSubmission.version_number.desc())
        .all()
    )
    if existing and existing[0].status == "under_admin_review":
        raise ConflictError("A deliverable submission is already awaiting Admin review.")
    if existing and existing[0].status == "employer_approved":
        raise ConflictError("This deliverable has already been approved by the employer.")

    # Validate external URLs (reject dangerous schemes like javascript:, file:, data:)
    clean_urls: list[str] = []
    for u in payload.external_urls:
        if not u.strip():
            continue
        try:
            clean_urls.append(validate_safe_url(u))
        except ValueError as exc:
            raise BadRequestError(str(exc)) from exc

    # Validate file metadata (extension & max size)
    clean_files: list[dict[str, Any]] = []
    for f in payload.files:
        ext = Path(f.file_name).suffix.lower()
        if ext not in ALLOWED_FILE_EXTENSIONS:
            raise BadRequestError(
                f"File type '{ext or 'unknown'}' is not permitted. "
                f"Allowed: {sorted(ALLOWED_FILE_EXTENSIONS)}"
            )
        if f.size_mb > MAX_FILE_SIZE_MB:
            raise BadRequestError(
                f"File '{f.file_name}' ({f.size_mb:.1f} MB) exceeds {MAX_FILE_SIZE_MB:.0f} MB limit."
            )
        clean_files.append(f.model_dump())

    if not clean_urls and not clean_files:
        raise BadRequestError("Please include at least one permitted file or external URL.")

    gig = work.application.gig
    now = utcnow()
    elapsed_hours = max(0.0, (now - work.assigned_at).total_seconds() / 3600.0)
    is_on_time = gig.deadline_at is None or now <= gig.deadline_at
    next_version = (existing[0].version_number + 1) if existing else 1

    sub = DeliverableSubmission(
        work_assignment_id=work.id,
        application_id=work.application_id,
        gig_id=gig.id,
        student_id=work.application.student_id,
        version_number=next_version,
        description=payload.description.strip(),
        external_urls_json=clean_urls,
        file_metadata_json=clean_files,
        checklist_completed_json=payload.checklist_completed,
        declared_hours=(
            Decimal(str(payload.declared_hours)) if payload.declared_hours is not None else None
        ),
        elapsed_hours=Decimal(f"{elapsed_hours:.2f}"),
        deadline_at=gig.deadline_at,
        is_on_time=is_on_time,
        status="under_admin_review",
        submitted_at=now,
    )
    db.add(sub)
    work.status = "submitted"
    work.submission_note = payload.description.strip()[:1000]
    work.submitted_at = now
    db.flush()

    record_status_history(
        db,
        entity_type="deliverable",
        entity_id=sub.id,
        actor_user_id=actor.user_id,
        actor_role="student",
        previous_status=None,
        new_status="under_admin_review",
        reason=f"Submission v{next_version} received ({'on time' if is_on_time else 'past deadline'}).",
    )
    record_audit_log(
        db,
        actor_user_id=actor.user_id,
        actor_role="student",
        entity_type="deliverable",
        entity_id=sub.id,
        action="deliverable_submitted",
        previous_state=None,
        new_state="under_admin_review",
        note=f"v{next_version} submitted for gig #{gig.id}",
    )
    notify_admins(
        db,
        title="New Deliverable Awaiting Screening",
        message=f"Submission v{next_version} for '{gig.title}' is ready for completeness check.",
        related_entity_type="deliverable",
        related_entity_id=sub.id,
    )
    notify_user(
        db,
        user_id=actor.user_id,
        title="Deliverable Received",
        message=f"Your submission v{next_version} for '{gig.title}' is now under Admin review.",
        related_entity_type="deliverable",
        related_entity_id=sub.id,
    )
    db.commit()
    db.refresh(sub)
    return _serialize_deliverable(sub, db)


@router.get("/admin/deliverables")
def admin_list_deliverables(
    status: str | None = Query(default=None),
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "admin")
    q = db.query(DeliverableSubmission)
    if status and status != "all":
        q = q.filter(DeliverableSubmission.status == status)
    subs = q.order_by(DeliverableSubmission.submitted_at.desc()).all()
    return [_serialize_deliverable(s, db) for s in subs]


@router.patch("/admin/deliverables/{submission_id}/screen")
def admin_screen_deliverable(
    submission_id: int,
    payload: AdminDeliverableScreenRequest,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "admin")
    sub = db.get(DeliverableSubmission, submission_id)
    if sub is None:
        raise NotFoundError("Deliverable submission not found.")
    if payload.decision in {"not_shortlist", "changes_requested"} and not payload.note.strip():
        raise BadRequestError("A reason is required for non-compliance rejection or changes request.")

    prev = sub.status
    now = utcnow()
    sub.admin_decision = payload.decision
    sub.admin_note = payload.note.strip() or None
    sub.admin_reviewed_by = actor.user_id
    sub.admin_reviewed_at = now

    gig = db.get(Gig, sub.gig_id)
    student = db.get(StudentProfile, sub.student_id)

    if payload.decision == "shortlist":
        sub.status = "forwarded_to_employer"
        sub.forwarded_to_employer_at = now
        if gig:
            notify_user(
                db,
                user_id=gig.employer.user_id,
                title="Deliverable Ready for Quality Review",
                message=f"Admin verified completeness of v{sub.version_number} for '{gig.title}'.",
                related_entity_type="deliverable",
                related_entity_id=sub.id,
            )
        if student:
            notify_user(
                db,
                user_id=student.user_id,
                title="Deliverable Shortlisted by Admin",
                message=f"Your submission v{sub.version_number} passed screening and was forwarded to the employer.",
                related_entity_type="deliverable",
                related_entity_id=sub.id,
            )
    else:
        sub.status = payload.decision
        if student:
            notify_user(
                db,
                user_id=student.user_id,
                title=f"Deliverable {payload.decision.replace('_', ' ').title()}",
                message=payload.note.strip(),
                related_entity_type="deliverable",
                related_entity_id=sub.id,
            )

    record_status_history(
        db,
        entity_type="deliverable",
        entity_id=sub.id,
        actor_user_id=actor.user_id,
        actor_role="admin",
        previous_status=prev,
        new_status=sub.status,
        reason=payload.note.strip() or None,
    )
    record_audit_log(
        db,
        actor_user_id=actor.user_id,
        actor_role="admin",
        entity_type="deliverable",
        entity_id=sub.id,
        action=f"admin_deliverable_{payload.decision}",
        previous_state=prev,
        new_state=sub.status,
        note=payload.note.strip() or None,
    )
    db.commit()
    db.refresh(sub)
    return _serialize_deliverable(sub, db)


@router.get("/employers/{employer_id}/deliverables")
def employer_list_forwarded_deliverables(
    employer_id: int,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    """Employers ONLY see deliverables that passed Admin screening."""
    require_role(actor, "employer", "admin")
    emp = db.get(Employer, employer_id)
    if emp is None:
        raise NotFoundError("Employer not found.")
    if actor.role == "employer" and actor.user_id != emp.user_id:
        raise ForbiddenError("Cannot view another employer's deliverables.")

    subs = (
        db.query(DeliverableSubmission)
        .join(Gig, DeliverableSubmission.gig_id == Gig.id)
        .filter(
            Gig.employer_id == emp.id,
            DeliverableSubmission.forwarded_to_employer_at.isnot(None),
        )
        .order_by(DeliverableSubmission.submitted_at.desc())
        .all()
    )
    return [_serialize_deliverable(s, db) for s in subs]


@router.patch("/deliverables/{submission_id}/employer-review")
def employer_review_deliverable(
    submission_id: int,
    payload: EmployerDeliverableReviewRequest,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "employer")
    sub = db.get(DeliverableSubmission, submission_id)
    if sub is None:
        raise NotFoundError("Deliverable submission not found.")
    gig = db.get(Gig, sub.gig_id)
    if gig is None or actor.user_id != gig.employer.user_id:
        raise ForbiddenError("Cannot review another employer's deliverable.")
    if sub.forwarded_to_employer_at is None:
        raise ForbiddenError("This deliverable has not been screened and forwarded by Admin yet.")
    if payload.decision == "rejected" and not payload.feedback.strip():
        raise BadRequestError("Please provide feedback when rejecting submitted work.")

    prev = sub.status
    now = utcnow()
    sub.employer_decision = payload.decision
    sub.employer_feedback = payload.feedback.strip() or None
    sub.employer_reviewed_at = now
    sub.status = (
        "employer_approved"
        if payload.decision == "approved"
        else "employer_rejected"
        if payload.decision == "rejected"
        else "revision_requested"
    )

    if payload.decision == "approved":
        work = db.get(WorkAssignment, sub.work_assignment_id)
        if work and work.status != "completed":
            work.status = "completed"
            work.completed_at = now
            if work.application.status == "assigned":
                work.application.status = "completed"
                work.application.updated_at = now

    student = db.get(StudentProfile, sub.student_id)
    if student:
        notify_user(
            db,
            user_id=student.user_id,
            title=f"Employer Work Review: {payload.decision.replace('_', ' ').title()}",
            message=payload.feedback.strip() or f"Employer marked your work for '{gig.title}' as {payload.decision}.",
            related_entity_type="deliverable",
            related_entity_id=sub.id,
        )

    record_status_history(
        db,
        entity_type="deliverable",
        entity_id=sub.id,
        actor_user_id=actor.user_id,
        actor_role="employer",
        previous_status=prev,
        new_status=sub.status,
        reason=payload.feedback.strip() or None,
    )
    record_audit_log(
        db,
        actor_user_id=actor.user_id,
        actor_role="employer",
        entity_type="deliverable",
        entity_id=sub.id,
        action=f"employer_deliverable_{payload.decision}",
        previous_state=prev,
        new_state=sub.status,
        note=payload.feedback.strip() or None,
    )
    db.commit()
    db.refresh(sub)
    return _serialize_deliverable(sub, db)


# --- 6. Admin ↔ Employer Internal Communication Threads ---


@router.get("/threads")
def list_threads(
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "admin", "employer")
    q = db.query(MessageThread)
    if actor.role == "employer":
        emp = db.query(Employer).filter(Employer.user_id == actor.user_id).first()
        if emp is None:
            return []
        q = q.filter(MessageThread.employer_id == emp.id)
    threads = q.order_by(MessageThread.updated_at.desc()).all()
    results = []
    for t in threads:
        emp = db.get(Employer, t.employer_id)
        unread = sum(
            1
            for m in t.messages
            if (actor.role == "admin" and not m.is_read_by_admin)
            or (actor.role == "employer" and not m.is_read_by_employer)
        )
        results.append(
            {
                "id": t.id,
                "employer_id": t.employer_id,
                "employer_name": emp.organization_name if emp else f"Employer #{t.employer_id}",
                "subject": t.subject,
                "related_entity_type": t.related_entity_type,
                "related_entity_id": t.related_entity_id,
                "status": t.status,
                "message_count": len(t.messages),
                "unread_count": unread,
                "updated_at": t.updated_at.isoformat(),
                "messages": [
                    {
                        "id": m.id,
                        "sender_role": m.sender_role,
                        "sender_user_id": m.sender_user_id,
                        "body": m.body,
                        "attachment_name": m.attachment_name,
                        "attachment_url": m.attachment_url,
                        "created_at": m.created_at.isoformat(),
                    }
                    for m in t.messages
                ],
            }
        )
    return results


@router.post("/threads", status_code=201)
def create_thread(
    payload: CreateThreadRequest,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "admin", "employer")
    emp = db.get(Employer, payload.employer_id)
    if emp is None:
        raise NotFoundError("Employer not found.")
    if actor.role == "employer" and actor.user_id != emp.user_id:
        raise ForbiddenError("Employers can only start threads for their own account.")

    thread = MessageThread(
        employer_id=emp.id,
        subject=payload.subject.strip(),
        related_entity_type=payload.related_entity_type,
        related_entity_id=payload.related_entity_id,
        status="open",
    )
    db.add(thread)
    db.flush()
    db.add(
        Message(
            thread_id=thread.id,
            sender_user_id=actor.user_id,
            sender_role=actor.role,
            body=payload.body.strip(),
            is_read_by_admin=(actor.role == "admin"),
            is_read_by_employer=(actor.role == "employer"),
        )
    )
    if actor.role == "admin":
        notify_user(
            db,
            user_id=emp.user_id,
            title=f"New Message from Admin: {thread.subject}",
            message=payload.body.strip()[:200],
            related_entity_type="thread",
            related_entity_id=thread.id,
        )
    else:
        notify_admins(
            db,
            title=f"Employer Reply: {thread.subject}",
            message=f"{emp.organization_name}: {payload.body.strip()[:160]}",
            related_entity_type="thread",
            related_entity_id=thread.id,
        )
    db.commit()
    db.refresh(thread)
    return {"id": thread.id, "subject": thread.subject, "employer_id": thread.employer_id}


@router.post("/threads/{thread_id}/messages", status_code=201)
def reply_thread(
    thread_id: int,
    payload: SendMessageRequest,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "admin", "employer")
    thread = db.get(MessageThread, thread_id)
    if thread is None:
        raise NotFoundError("Thread not found.")
    emp = db.get(Employer, thread.employer_id)
    if actor.role == "employer" and (emp is None or actor.user_id != emp.user_id):
        raise ForbiddenError("Cannot reply to another employer's message thread.")

    att_url = None
    if payload.attachment_url and payload.attachment_url.strip():
        try:
            att_url = validate_safe_url(payload.attachment_url)
        except ValueError as exc:
            raise BadRequestError(str(exc)) from exc

    msg = Message(
        thread_id=thread.id,
        sender_user_id=actor.user_id,
        sender_role=actor.role,
        body=payload.body.strip(),
        attachment_name=payload.attachment_name,
        attachment_url=att_url,
        is_read_by_admin=(actor.role == "admin"),
        is_read_by_employer=(actor.role == "employer"),
    )
    thread.updated_at = utcnow()
    db.add(msg)

    if actor.role == "admin" and emp:
        notify_user(
            db,
            user_id=emp.user_id,
            title=f"Admin replied: {thread.subject}",
            message=payload.body.strip()[:200],
            related_entity_type="thread",
            related_entity_id=thread.id,
        )
    elif emp:
        notify_admins(
            db,
            title=f"Employer replied: {thread.subject}",
            message=f"{emp.organization_name}: {payload.body.strip()[:160]}",
            related_entity_type="thread",
            related_entity_id=thread.id,
        )
    db.commit()
    db.refresh(msg)
    return {
        "id": msg.id,
        "thread_id": msg.thread_id,
        "sender_role": msg.sender_role,
        "body": msg.body,
        "created_at": msg.created_at.isoformat(),
    }


# --- 7. Notifications & Status History ---


@router.get("/notifications")
def list_notifications(
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "student", "employer", "admin")
    items = (
        db.query(Notification)
        .filter(Notification.user_id == actor.user_id)
        .order_by(Notification.created_at.desc())
        .limit(40)
        .all()
    )
    return {
        "unread_count": sum(1 for n in items if not n.is_read),
        "items": [
            {
                "id": n.id,
                "title": n.title,
                "message": n.message,
                "related_entity_type": n.related_entity_type,
                "related_entity_id": n.related_entity_id,
                "is_read": n.is_read,
                "created_at": n.created_at.isoformat(),
            }
            for n in items
        ],
    }


@router.patch("/notifications/{notification_id}/read")
def mark_notification_read(
    notification_id: int,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "student", "employer", "admin")
    n = db.get(Notification, notification_id)
    if n is None or n.user_id != actor.user_id:
        raise NotFoundError("Notification not found.")
    n.is_read = True
    db.commit()
    return {"id": n.id, "is_read": True}


@router.post("/notifications/read-all")
def mark_all_notifications_read(
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "student", "employer", "admin")
    updated = (
        db.query(Notification)
        .filter(Notification.user_id == actor.user_id, Notification.is_read.is_(False))
        .update({"is_read": True})
    )
    db.commit()
    return {"marked_read": updated}


@router.get("/nav/badges")
def get_nav_badges(
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    """Role-scoped live pending-work counts for sidebar & header badges."""
    require_role(actor, "student", "employer", "admin")
    unread = (
        db.query(Notification)
        .filter(Notification.user_id == actor.user_id, Notification.is_read.is_(False))
        .count()
    )
    if actor.role == "admin":
        pending_gigs = (
            db.query(Gig)
            .filter(Gig.lifecycle_status.in_(("submitted_for_review", "under_admin_review")))
            .count()
        )
        pending_apps = (
            db.query(Application)
            .filter(Application.status.in_(("submitted", "applied", "under_admin_review")))
            .count()
        )
        pending_deliv = (
            db.query(DeliverableSubmission)
            .filter(DeliverableSubmission.status == "under_admin_review")
            .count()
        )
        pending_emps = (
            db.query(Employer)
            .filter(
                Employer.verification_status.in_(
                    ("pending_review", "unverified", "additional_info_required")
                )
            )
            .count()
        )
        open_reports = db.query(GigReport).filter(GigReport.status == "open").count()
        return {
            "unread_notifications": unread,
            "pending_gigs": pending_gigs,
            "pending_applications": pending_apps,
            "pending_deliverables": pending_deliv,
            "pending_employers": pending_emps,
            "open_reports": open_reports,
            "mediator_total": pending_gigs + pending_apps + pending_deliv + pending_emps,
        }
    if actor.role == "employer":
        emp = db.query(Employer).filter(Employer.user_id == actor.user_id).first()
        if emp is None:
            return {"unread_notifications": unread, "awaiting_applicants": 0, "awaiting_deliverables": 0}
        gig_ids = [g.id for g in db.query(Gig.id).filter(Gig.employer_id == emp.id).all()]
        awaiting_apps = (
            db.query(Application)
            .filter(
                Application.gig_id.in_(gig_ids),
                Application.forwarded_to_employer_at.isnot(None),
                Application.status.in_(("forwarded_to_employer", "shortlisted")),
            )
            .count()
            if gig_ids
            else 0
        )
        awaiting_deliv = (
            db.query(DeliverableSubmission)
            .join(Gig, DeliverableSubmission.gig_id == Gig.id)
            .filter(
                Gig.employer_id == emp.id,
                DeliverableSubmission.status == "forwarded_to_employer",
            )
            .count()
        )
        return {
            "unread_notifications": unread,
            "awaiting_applicants": awaiting_apps,
            "awaiting_deliverables": awaiting_deliv,
        }
    return {"unread_notifications": unread}


@router.get("/history/{entity_type}/{entity_id}")
def get_status_history(
    entity_type: str,
    entity_id: int,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "student", "employer", "admin")
    if actor.role != "admin":
        if entity_type == "application":
            app_row = db.get(Application, entity_id)
            if app_row is None:
                raise NotFoundError("Application not found.")
            if actor.role == "student" and actor.user_id != app_row.student.user_id:
                raise ForbiddenError("Cannot view another student's application history.")
            if actor.role == "employer" and (
                actor.user_id != app_row.gig.employer.user_id
                or app_row.forwarded_to_employer_at is None
            ):
                raise ForbiddenError("Not authorized to view this application history.")
        elif entity_type == "gig":
            gig = db.get(Gig, entity_id)
            if gig is None:
                raise NotFoundError("Gig not found.")
            if actor.role == "student":
                raise ForbiddenError("Gig moderation history is restricted to employers and admin.")
            if actor.role == "employer" and actor.user_id != gig.employer.user_id:
                raise ForbiddenError("Cannot view another employer's gig history.")
        elif entity_type == "employer":
            emp = db.get(Employer, entity_id)
            if emp is None:
                raise NotFoundError("Employer not found.")
            if actor.role != "employer" or actor.user_id != emp.user_id:
                raise ForbiddenError("Cannot view another employer's verification history.")
        elif entity_type == "deliverable":
            sub = db.get(DeliverableSubmission, entity_id)
            if sub is None:
                raise NotFoundError("Deliverable submission not found.")
            if actor.role == "student":
                student = db.get(StudentProfile, sub.student_id)
                if student is None or student.user_id != actor.user_id:
                    raise ForbiddenError("Cannot view another student's deliverable history.")
            elif actor.role == "employer":
                gig = db.get(Gig, sub.gig_id)
                if (
                    gig is None
                    or gig.employer.user_id != actor.user_id
                    or sub.forwarded_to_employer_at is None
                ):
                    raise ForbiddenError("Not authorized to view this deliverable history.")
        elif entity_type == "work_assignment":
            work = db.get(WorkAssignment, entity_id)
            if work is None:
                raise NotFoundError("Work assignment not found.")
            if actor.role == "student" and work.application.student.user_id != actor.user_id:
                raise ForbiddenError("Cannot view another student's work history.")
            if actor.role == "employer" and work.application.gig.employer.user_id != actor.user_id:
                raise ForbiddenError("Cannot view another employer's work history.")
        else:
            raise ForbiddenError("History for this entity type is restricted to administrators.")
    rows = (
        db.query(StatusHistory)
        .filter(StatusHistory.entity_type == entity_type, StatusHistory.entity_id == entity_id)
        .order_by(StatusHistory.created_at.asc())
        .all()
    )
    return [
        {
            "id": r.id,
            "previous_status": r.previous_status,
            "new_status": r.new_status,
            "actor_role": r.actor_role,
            "reason": r.reason,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]
