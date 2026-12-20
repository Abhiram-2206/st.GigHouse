"""Append-only audit logging service (no update/delete exposed)."""

from sqlalchemy.orm import Session

from app.models.entities import AuditLog


def record_audit_log(
    db: Session,
    *,
    actor_user_id: int | None,
    actor_role: str,
    entity_type: str,
    entity_id: int,
    action: str,
    previous_state: str | None,
    new_state: str,
    note: str | None = None,
) -> AuditLog:
    entry = AuditLog(
        actor_user_id=actor_user_id,
        actor_role=actor_role,
        entity_type=entity_type,
        entity_id=entity_id,
        action=action,
        previous_state=previous_state,
        new_state=new_state,
        note=note,
    )
    db.add(entry)
    return entry
