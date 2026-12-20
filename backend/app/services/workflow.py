"""Finite State Machine definitions and atomic transactional workflow services."""

from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.database import utcnow
from app.core.errors import ConflictError, ForbiddenError
from app.core.security import ActorContext
from app.models.entities import (
    Application,
    DeliverableSubmission,
    EarningsHistory,
    EscrowRecord,
    PaymentRecord,
    WorkAssignment,
)
from app.services.audit import record_audit_log
from app.services.mediator import notify_user

ALLOWED_APPLICATION_TRANSITIONS: dict[str, set[str]] = {
    "applied": {"shortlisted", "rejected", "under_admin_review", "forwarded_to_employer"},
    "submitted": {"under_admin_review", "forwarded_to_employer", "not_shortlisted_by_admin"},
    "under_admin_review": {"forwarded_to_employer", "not_shortlisted_by_admin"},
    "shortlisted_by_admin": {"forwarded_to_employer"},
    "forwarded_to_employer": {"employer_approved", "employer_rejected", "assigned", "rejected"},
    "employer_approved": {"assigned"},
    "employer_rejected": set(),
    "not_shortlisted_by_admin": set(),
    "shortlisted": {"assigned", "rejected"},
    "assigned": {"completed"},
    "completed": set(),
    "rejected": set(),
}

ALLOWED_WORK_TRANSITIONS: dict[str, set[str]] = {
    "in_progress": {"submitted", "completed"},
    "submitted": {"completed"},
    "completed": set(),
}

ALLOWED_ESCROW_TRANSITIONS: dict[str, set[str]] = {
    "held": {"released", "refunded"},
    "released": set(),
    "refunded": set(),
}

ALLOWED_PAYMENT_TRANSITIONS: dict[str, set[str]] = {
    "pending": {"processing", "paid"},
    "processing": {"paid"},
    "paid": set(),
}


def transition_application_status(
    db: Session,
    app: Application,
    new_status: str,
    actor: ActorContext,
    employer_note: str | None = None,
) -> Application:
    """Validate role-aware FSM transition; on 'assigned' create Work + Escrow + Payment + Audit atomically."""
    prev = app.status
    # Defense-in-depth: enforce mediation rules inside the service layer (not just routes)
    if actor.role == "employer":
        if new_status in {
            "under_admin_review",
            "shortlisted_by_admin",
            "not_shortlisted_by_admin",
            "forwarded_to_employer",
            "shortlisted",
        }:
            raise ForbiddenError("Only st.GigHouse Admin can shortlist or forward applications.")
        if app.forwarded_to_employer_at is None:
            raise ForbiddenError("Application has not been shortlisted and forwarded by Admin yet.")
    if actor.role == "student":
        raise ForbiddenError("Students cannot change application screening or hiring status.")
    if new_status not in ALLOWED_APPLICATION_TRANSITIONS.get(prev, set()):
        raise ConflictError(f"Invalid application transition: '{prev}' -> '{new_status}'.")

    app.status = new_status
    if employer_note is not None:
        app.employer_note = employer_note
    app.updated_at = utcnow()

    if new_status == "assigned":
        work = WorkAssignment(
            application_id=app.id,
            deliverable_summary=app.gig.deliverables,
            status="in_progress",
            assigned_at=utcnow(),
        )
        db.add(work)
        db.flush()

        escrow = EscrowRecord(
            work_assignment_id=work.id,
            gig_id=app.gig_id,
            student_id=app.student_id,
            employer_id=app.gig.employer_id,
            amount_inr=Decimal(str(app.gig.budget_inr)),
            status="held",
            is_simulated=True,
        )
        db.add(escrow)
        db.flush()

        payment = PaymentRecord(
            escrow_record_id=escrow.id,
            student_id=app.student_id,
            employer_id=app.gig.employer_id,
            gig_id=app.gig_id,
            amount_inr=Decimal(str(app.gig.budget_inr)),
            status="pending",
            is_simulated=True,
        )
        db.add(payment)
        db.flush()

        record_audit_log(
            db,
            actor_user_id=actor.user_id,
            actor_role=actor.role or "employer",
            entity_type="escrow",
            entity_id=escrow.id,
            action="escrow_held_simulated",
            previous_state=None,
            new_state="held",
            note=f"Simulated ₹{app.gig.budget_inr} held on assignment for gig #{app.gig_id}",
        )

    record_audit_log(
        db,
        actor_user_id=actor.user_id,
        actor_role=actor.role or "employer",
        entity_type="application",
        entity_id=app.id,
        action=f"application_{new_status}",
        previous_state=prev,
        new_state=new_status,
        note=employer_note,
    )
    if new_status in {"employer_approved", "assigned"}:
        notify_user(
            db,
            user_id=app.student.user_id,
            title="Application Approved!",
            message=(
                f"The employer approved your application for '{app.gig.title}'."
                + (" Work is now assigned with simulated escrow protection." if new_status == "assigned" else "")
            ),
            related_entity_type="application",
            related_entity_id=app.id,
        )
    elif new_status in {"employer_rejected", "rejected"}:
        notify_user(
            db,
            user_id=app.student.user_id,
            title="Application Rejected",
            message=(
                f"Your application for '{app.gig.title}' was not selected by the employer."
                + (f" Reason: {employer_note}" if employer_note else "")
            ),
            related_entity_type="application",
            related_entity_id=app.id,
        )
    db.commit()
    db.refresh(app)
    return app


def has_approved_forwarded_deliverable(db: Session, work_assignment_id: int) -> bool:
    """True only when Admin shortlisted/forwarded AND Employer approved the final deliverable."""
    return (
        db.query(DeliverableSubmission.id)
        .filter(
            DeliverableSubmission.work_assignment_id == work_assignment_id,
            DeliverableSubmission.forwarded_to_employer_at.isnot(None),
            DeliverableSubmission.employer_decision == "approved",
        )
        .first()
        is not None
    )


def transition_work_status(
    db: Session,
    work: WorkAssignment,
    new_status: str,
    actor: ActorContext,
    submission_note: str | None = None,
) -> WorkAssignment:
    prev = work.status
    if new_status == "submitted" and actor.role != "student":
        raise ForbiddenError("Only the assigned student can mark work as submitted.")
    if new_status == "completed" and actor.role not in {"employer", "admin"}:
        raise ForbiddenError("Only the employer or admin can mark work as completed.")
    if new_status == "completed" and not has_approved_forwarded_deliverable(db, work.id):
        raise ConflictError(
            "Work can only be marked completed after Admin shortlists the deliverable "
            "and the Employer approves it."
        )
    if new_status not in ALLOWED_WORK_TRANSITIONS.get(prev, set()):
        raise ConflictError(f"Invalid work status transition: '{prev}' -> '{new_status}'.")

    work.status = new_status
    if submission_note is not None:
        work.submission_note = submission_note
    now = utcnow()
    if new_status == "submitted":
        work.submitted_at = now
    elif new_status == "completed":
        work.completed_at = now
        if work.application.status == "assigned":
            prev_app = work.application.status
            work.application.status = "completed"
            work.application.updated_at = now
            record_audit_log(
                db,
                actor_user_id=actor.user_id,
                actor_role=actor.role or "employer",
                entity_type="application",
                entity_id=work.application.id,
                action="application_completed",
                previous_state=prev_app,
                new_state="completed",
                note="Auto-updated on work completion confirmation.",
            )

    record_audit_log(
        db,
        actor_user_id=actor.user_id,
        actor_role=actor.role or "system",
        entity_type="work_assignment",
        entity_id=work.id,
        action=f"work_{new_status}",
        previous_state=prev,
        new_state=new_status,
        note=submission_note,
    )
    db.commit()
    db.refresh(work)
    return work


def transition_escrow_status(
    db: Session,
    escrow: EscrowRecord,
    new_status: str,
    actor: ActorContext,
    note: str | None = None,
) -> EscrowRecord:
    """Backend-controlled simulated escrow transition. Students are strictly forbidden."""
    if actor.role not in {"employer", "admin"}:
        raise ForbiddenError("Students cannot release or modify escrow records.")
    prev = escrow.status
    if new_status == "released" and not has_approved_forwarded_deliverable(
        db, escrow.work_assignment_id
    ):
        raise ConflictError(
            "Simulated escrow can only be released after Admin shortlists the deliverable "
            "and the Employer approves it."
        )
    if new_status not in ALLOWED_ESCROW_TRANSITIONS.get(prev, set()):
        raise ConflictError(f"Invalid escrow transition: '{prev}' -> '{new_status}'.")

    now = utcnow()
    escrow.status = new_status
    escrow.updated_at = now
    if new_status == "released":
        escrow.released_at = now
    elif new_status == "refunded":
        escrow.refunded_at = now

    record_audit_log(
        db,
        actor_user_id=actor.user_id,
        actor_role=actor.role,
        entity_type="escrow",
        entity_id=escrow.id,
        action=f"escrow_{new_status}_simulated",
        previous_state=prev,
        new_state=new_status,
        note=note,
    )
    db.commit()
    db.refresh(escrow)
    return escrow


def transition_payment_status(
    db: Session,
    payment: PaymentRecord,
    new_status: str,
    actor: ActorContext,
    reference_note: str | None = None,
) -> PaymentRecord:
    """Forward-only simulated payment update. Students strictly forbidden."""
    if actor.role not in {"employer", "admin"}:
        raise ForbiddenError("Students cannot update or release payment records.")
    prev = payment.status
    if new_status not in ALLOWED_PAYMENT_TRANSITIONS.get(prev, set()):
        raise ConflictError(f"Invalid payment transition: '{prev}' -> '{new_status}'.")

    if new_status == "paid" and payment.escrow_record.status != "released":
        raise ConflictError(
            "Simulated escrow must be released before marking payment as paid."
        )

    now = utcnow()
    payment.status = new_status
    payment.updated_at = now
    if reference_note is not None:
        payment.reference_note = reference_note

    if new_status == "paid":
        payment.paid_at = now
        existing_ledger = (
            db.query(EarningsHistory)
            .filter(EarningsHistory.payment_record_id == payment.id)
            .first()
        )
        if existing_ledger is None:
            gig = payment.escrow_record.work_assignment.application.gig
            db.add(
                EarningsHistory(
                    student_id=payment.student_id,
                    payment_record_id=payment.id,
                    gig_id=payment.gig_id,
                    gig_title_snapshot=gig.title,
                    category_snapshot=gig.category,
                    amount_inr=payment.amount_inr,
                    is_simulated=True,
                    recorded_at=now,
                )
            )

    record_audit_log(
        db,
        actor_user_id=actor.user_id,
        actor_role=actor.role,
        entity_type="payment",
        entity_id=payment.id,
        action=f"payment_{new_status}_simulated",
        previous_state=prev,
        new_state=new_status,
        note=reference_note,
    )
    student_profile = payment.escrow_record.work_assignment.application.student
    gig_obj = payment.escrow_record.work_assignment.application.gig
    notify_user(
        db,
        user_id=student_profile.user_id,
        title=f"Payment Status Updated: {new_status.title()} (Simulated)",
        message=f"Simulated payment of ₹{float(payment.amount_inr):.0f} for '{gig_obj.title}' is now '{new_status}'.",
        related_entity_type="payment",
        related_entity_id=payment.id,
    )
    db.commit()
    db.refresh(payment)
    return payment
