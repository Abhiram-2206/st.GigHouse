"""Structured Deliverable Specifications, Secure File Uploads & Authenticated Preview."""

from __future__ import annotations

import base64
import hashlib
import os
import uuid
from decimal import Decimal
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.errors import BadRequestError, ConflictError, ForbiddenError, NotFoundError
from app.core.security import ActorContext, get_actor, require_role
from app.models.entities import (
    Application,
    DeliverableFile,
    DeliverableSubmission,
    Gig,
    GigDeliverableSpec,
    WorkAssignment,
)

router = APIRouter(tags=["Structured Deliverables & Files"])

UPLOAD_ROOT = Path(__file__).resolve().parents[3] / "uploads" / "deliverables"
UPLOAD_ROOT.mkdir(parents=True, exist_ok=True)

ALLOWED_UPLOAD_EXT_MIME: dict[str, tuple[str, tuple[bytes, ...]]] = {
    ".png": ("image/png", (b"\x89PNG\r\n\x1a\n",)),
    ".jpg": ("image/jpeg", (b"\xff\xd8\xff",)),
    ".jpeg": ("image/jpeg", (b"\xff\xd8\xff",)),
    ".webp": ("image/webp", (b"RIFF",)),
    ".pdf": ("application/pdf", (b"%PDF-",)),
    ".doc": ("application/msword", (b"\xd0\xcf\x11\xe0",)),
    ".docx": (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        (b"PK\x03\x04",),
    ),
    ".zip": ("application/zip", (b"PK\x03\x04", b"PK\x05\x06")),
    ".mp4": ("video/mp4", ()),  # Checked via ftyp box below
    ".webm": ("video/webm", (b"\x1a\x45\xdf\xa3",)),
}

MAX_UPLOAD_BYTES = 50 * 1024 * 1024  # 50 MB hard cap


def _verify_file_signature(ext: str, header: bytes) -> bool:
    if ext == ".mp4":
        return len(header) >= 12 and header[4:8] == b"ftyp"
    if ext == ".webp":
        return len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"WEBP"
    sigs = ALLOWED_UPLOAD_EXT_MIME[ext][1]
    if not sigs:
        return True
    return any(header.startswith(sig) for sig in sigs)


def _serialize_spec(spec: GigDeliverableSpec) -> dict[str, Any]:
    return {
        "id": spec.id,
        "gig_id": spec.gig_id,
        "title": spec.title,
        "description": spec.description or "",
        "submission_method": spec.submission_method,
        "category": spec.category,
        "accepted_formats": list(spec.accepted_formats_json or []),
        "is_required": spec.is_required,
        "required_count": spec.required_count,
        "max_file_size_mb": float(spec.max_file_size_mb),
        "instructions": spec.instructions or "",
        "version_number": spec.version_number,
    }


def _serialize_file(f: DeliverableFile) -> dict[str, Any]:
    return {
        "id": f.id,
        "file_id": f.id,
        "file_name": f.original_filename,
        "extension": f.file_extension,
        "mime_type": f.detected_mime,
        "size_mb": round(f.size_bytes / (1024 * 1024), 3),
        "download_url": f"/api/deliverables/files/{f.id}",
        "created_at": f.created_at.isoformat(),
    }


# --- 1. Deliverable Specifications on a Gig ---


class DeliverableSpecInput(BaseModel):
    title: str = Field(min_length=2, max_length=160)
    description: str | None = Field(default="", max_length=1000)
    submission_method: str = Field(pattern="^(file_upload|external_url)$")
    category: str = Field(
        pattern=(
            "^(image|pdf|document|video|source_code|github_repo|gitlab_repo|"
            "website|instagram_reel|youtube_video|google_drive|external_link)$"
        )
    )
    accepted_formats: list[str] = Field(default_factory=list)
    is_required: bool = True
    required_count: int = Field(default=1, ge=1, le=20)
    max_file_size_mb: float = Field(default=25.0, gt=0, le=50.0)
    instructions: str | None = Field(default="", max_length=1000)


@router.get("/gigs/{gig_id}/deliverable-specs")
def list_gig_deliverable_specs(
    gig_id: int,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    gig = db.get(Gig, gig_id)
    if gig is None:
        raise NotFoundError("Gig not found.")
    is_privileged = actor.role == "admin" or (
        actor.role == "employer" and actor.user_id == gig.employer.user_id
    )
    if not is_privileged and (
        gig.employer.verification_status in {"suspended", "rejected"}
        or gig.lifecycle_status not in {"published", "active"}
        or gig.review_status == "flagged_hidden"
    ):
        raise NotFoundError("Gig not found.")
    specs = (
        db.query(GigDeliverableSpec)
        .filter(GigDeliverableSpec.gig_id == gig.id)
        .order_by(GigDeliverableSpec.id)
        .all()
    )
    return [_serialize_spec(s) for s in specs]


@router.post("/gigs/{gig_id}/deliverable-specs", status_code=201)
def replace_gig_deliverable_specs(
    gig_id: int,
    payload: list[DeliverableSpecInput],
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "employer", "admin")
    gig = db.get(Gig, gig_id)
    if gig is None:
        raise NotFoundError("Gig not found.")
    if actor.role == "employer" and actor.user_id != gig.employer.user_id:
        raise ForbiddenError("Cannot modify deliverable specs for another employer's gig.")

    # Prevent silently changing approved specs after students have applied
    has_apps = db.query(Application.id).filter(Application.gig_id == gig.id).first() is not None
    if has_apps and actor.role == "employer":
        raise ConflictError(
            "Deliverable specifications cannot be modified directly after students have applied. "
            "Contact Admin via Employer Inbox for controlled changes."
        )

    existing = db.query(GigDeliverableSpec).filter(GigDeliverableSpec.gig_id == gig.id).all()
    next_version = (max(s.version_number for s in existing) + 1) if existing else 1
    for old in existing:
        db.delete(old)
    db.flush()

    created = []
    for item in payload:
        spec = GigDeliverableSpec(
            gig_id=gig.id,
            title=item.title.strip(),
            description=(item.description or "").strip(),
            submission_method=item.submission_method,
            category=item.category,
            accepted_formats_json=item.accepted_formats,
            is_required=item.is_required,
            required_count=item.required_count,
            max_file_size_mb=Decimal(str(item.max_file_size_mb)),
            instructions=(item.instructions or "").strip(),
            version_number=next_version,
        )
        db.add(spec)
        created.append(spec)

    db.commit()
    for s in created:
        db.refresh(s)
    return [_serialize_spec(s) for s in created]


# --- 2. Secure File Upload & Authenticated Preview/Download ---


class Base64UploadRequest(BaseModel):
    file_name: str = Field(min_length=1, max_length=220)
    content_base64: str = Field(min_length=1)
    work_assignment_id: int | None = Field(default=None, gt=0)


@router.post("/deliverables/upload", status_code=201)
def upload_deliverable_file(
    payload: Base64UploadRequest,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    """Upload a deliverable file securely (base64 JSON — zero extra multipart dependency).

    Validates extension whitelist, actual magic-byte file signature, and 50 MB size cap.
    Stores bytes under a UUID filename in private backend/uploads/deliverables/.
    """
    require_role(actor, "student", "admin")
    if payload.work_assignment_id is not None and actor.role == "student":
        work = db.get(WorkAssignment, payload.work_assignment_id)
        if work is None:
            raise NotFoundError("Work assignment not found.")
        if work.application.student.user_id != actor.user_id:
            raise ForbiddenError("Cannot upload files for another student's assignment.")

    raw_name = os.path.basename(payload.file_name or "upload")
    ext = Path(raw_name).suffix.lower()
    if ext not in ALLOWED_UPLOAD_EXT_MIME:
        raise BadRequestError(
            f"Unsupported file type '{ext or 'none'}'. Allowed: {sorted(ALLOWED_UPLOAD_EXT_MIME)}"
        )

    b64 = payload.content_base64.strip()
    if "," in b64 and b64.startswith("data:"):
        b64 = b64.split(",", 1)[1]
    try:
        content = base64.b64decode(b64, validate=True)
    except Exception as exc:
        raise BadRequestError("Invalid base64 file content.") from exc

    size_bytes = len(content)
    if size_bytes == 0:
        raise BadRequestError("Uploaded file is empty.")
    if size_bytes > MAX_UPLOAD_BYTES:
        raise BadRequestError("File exceeds maximum allowed size of 50 MB.")

    # Verify actual magic-byte file signature (never trust client MIME/extension alone)
    if not _verify_file_signature(ext, content[:32]):
        raise BadRequestError(
            f"File content does not match the declared '{ext}' format."
        )

    detected_mime = ALLOWED_UPLOAD_EXT_MIME[ext][0]
    stored_name = f"{uuid.uuid4().hex}{ext}"
    dest = UPLOAD_ROOT / stored_name
    dest.write_bytes(content)

    sha = hashlib.sha256(content).hexdigest()
    record = DeliverableFile(
        uploaded_by_user_id=actor.user_id,
        work_assignment_id=payload.work_assignment_id,
        original_filename=raw_name[:220],
        stored_filename=stored_name,
        file_extension=ext,
        detected_mime=detected_mime,
        size_bytes=size_bytes,
        sha256_hash=sha,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return _serialize_file(record)


@router.get("/deliverables/files/{file_id}")
def download_deliverable_file(
    file_id: int,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    """Authenticated file serving — enforces owner/Admin/forwarded-Employer checks."""
    require_role(actor, "student", "employer", "admin")
    rec = db.get(DeliverableFile, file_id)
    if rec is None:
        raise NotFoundError("File not found.")

    if actor.role == "student" and rec.uploaded_by_user_id != actor.user_id:
        raise ForbiddenError("Cannot access another student's uploaded file.")

    if actor.role == "employer":
        if rec.work_assignment_id is None:
            raise ForbiddenError("File is not linked to a forwarded deliverable.")
        work = db.get(WorkAssignment, rec.work_assignment_id)
        if work is None or work.application.gig.employer.user_id != actor.user_id:
            raise ForbiddenError("Cannot access files belonging to another employer's gig.")
        # Employer can only view files after Admin has screened & forwarded a submission
        forwarded = (
            db.query(DeliverableSubmission.id)
            .filter(
                DeliverableSubmission.work_assignment_id == work.id,
                DeliverableSubmission.forwarded_to_employer_at.isnot(None),
            )
            .first()
        )
        if forwarded is None:
            raise ForbiddenError(
                "Deliverable files are only accessible after Admin completes screening."
            )

    file_path = (UPLOAD_ROOT / rec.stored_filename).resolve()
    if not file_path.is_relative_to(UPLOAD_ROOT.resolve()) or not file_path.exists():
        raise NotFoundError("Stored file could not be located on disk.")

    return FileResponse(
        path=str(file_path),
        media_type=rec.detected_mime,
        filename=rec.original_filename,
        headers={"X-Content-Type-Options": "nosniff"},
    )


# --- 3. Work Assignment Submission History (Role-Scoped) ---


@router.get("/work-assignments/{work_id}/submissions")
def list_work_assignment_submissions(
    work_id: int,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(get_actor),
):
    require_role(actor, "student", "employer", "admin")
    work = db.get(WorkAssignment, work_id)
    if work is None:
        raise NotFoundError("Work assignment not found.")
    if actor.role == "student" and work.application.student.user_id != actor.user_id:
        raise ForbiddenError("Cannot view another student's submissions.")
    if actor.role == "employer" and work.application.gig.employer.user_id != actor.user_id:
        raise ForbiddenError("Cannot view another employer's submissions.")

    from app.api.routes.mediator_routes import _serialize_deliverable

    q = db.query(DeliverableSubmission).filter(DeliverableSubmission.work_assignment_id == work.id)
    if actor.role == "employer":
        q = q.filter(DeliverableSubmission.forwarded_to_employer_at.isnot(None))
    subs = q.order_by(DeliverableSubmission.version_number.desc()).all()
    return [_serialize_deliverable(s, db) for s in subs]
