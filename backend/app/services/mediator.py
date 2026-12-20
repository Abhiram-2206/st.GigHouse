"""Shared helpers for status history, in-app notifications, and validation."""

import re

from sqlalchemy.orm import Session

from app.models.entities import Notification, StatusHistory, User

ALLOWED_FILE_EXTENSIONS = {
    ".mp4",
    ".mov",
    ".webm",
    ".pdf",
    ".png",
    ".jpg",
    ".jpeg",
    ".xlsx",
    ".csv",
    ".docx",
    ".pptx",
    ".zip",
}
MAX_FILE_SIZE_MB = 50.0


def compute_dynamic_milestone(paid_earnings: float, step: int = 500) -> dict:
    """Compute strictly-increasing ₹500 earning milestone from ACTUAL paid earnings only."""
    paid = max(0.0, float(paid_earnings or 0.0))
    bucket = int(paid // step)
    next_target = float((bucket + 1) * step)
    previous_milestone = float(bucket * step)
    remaining = round(max(0.0, next_target - paid), 2)
    progress_pct = round(min((paid / next_target) * 100.0, 100.0), 2) if next_target > 0 else 0.0
    return {
        "milestone_step_inr": float(step),
        "next_milestone_inr": next_target,
        "previous_milestone_inr": previous_milestone,
        "remaining_to_milestone_inr": remaining,
        "milestone_progress_pct": progress_pct,
        "milestone_reached": paid >= float(step),
    }


def record_status_history(
    db: Session,
    *,
    entity_type: str,
    entity_id: int,
    actor_user_id: int | None,
    actor_role: str,
    previous_status: str | None,
    new_status: str,
    reason: str | None = None,
) -> StatusHistory:
    row = StatusHistory(
        entity_type=entity_type,
        entity_id=entity_id,
        actor_user_id=actor_user_id,
        actor_role=actor_role,
        previous_status=previous_status,
        new_status=new_status,
        reason=reason,
    )
    db.add(row)
    return row


def notify_user(
    db: Session,
    *,
    user_id: int,
    title: str,
    message: str,
    related_entity_type: str | None = None,
    related_entity_id: int | None = None,
) -> Notification:
    n = Notification(
        user_id=user_id,
        title=title[:160],
        message=message[:500],
        related_entity_type=related_entity_type,
        related_entity_id=related_entity_id,
        is_read=False,
    )
    db.add(n)
    return n


def notify_admins(
    db: Session,
    *,
    title: str,
    message: str,
    related_entity_type: str | None = None,
    related_entity_id: int | None = None,
) -> None:
    admins = db.query(User.id).filter(User.role == "admin", User.is_active.is_(True)).all()
    for (admin_id,) in admins:
        notify_user(
            db,
            user_id=admin_id,
            title=title,
            message=message,
            related_entity_type=related_entity_type,
            related_entity_id=related_entity_id,
        )


def validate_safe_url(url: str) -> str:
    cleaned = url.strip()
    if not (cleaned.startswith("http://") or cleaned.startswith("https://")):
        raise ValueError(f"Unsafe or invalid URL scheme: '{cleaned}'. Only http/https allowed.")
    if len(cleaned) > 500:
        raise ValueError("URL exceeds maximum length of 500 characters.")
    return cleaned


def validate_phone_number(country_code: str, phone_number: str) -> tuple[str, str]:
    cc = country_code.strip()
    if not re.fullmatch(r"\+[1-9][0-9]{0,3}", cc):
        raise ValueError("Country calling code must match format like +91, +1, +44.")
    digits = re.sub(r"[\s\-()]", "", phone_number.strip())
    if not re.fullmatch(r"[0-9]{6,15}", digits):
        raise ValueError("Phone number must contain 6–15 digits.")
    if cc == "+91" and not re.fullmatch(r"[6-9][0-9]{9}", digits):
        raise ValueError("Indian (+91) phone numbers must be 10 digits starting with 6–9.")
    return cc, digits
