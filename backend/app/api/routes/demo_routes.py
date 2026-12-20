"""Health and demo persona endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.errors import error_response
from app.models.entities import Employer, StudentProfile, User

router = APIRouter(tags=["Demo & Health"])


@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        return error_response(503, "DB_UNAVAILABLE", "Database connection failed.")
    return {"status": "ok", "service": "st.GigHouse API", "database": "mysql"}


@router.get("/demo/personas")
def list_demo_personas(db: Session = Depends(get_db)):
    students = (
        db.query(StudentProfile)
        .join(User)
        .filter(User.is_demo.is_(True))
        .order_by(StudentProfile.id)
        .all()
    )
    employers = (
        db.query(Employer)
        .join(User)
        .filter(User.is_demo.is_(True))
        .order_by(Employer.id)
        .all()
    )
    admins = (
        db.query(User)
        .filter(User.role == "admin", User.is_demo.is_(True))
        .order_by(User.id)
        .all()
    )

    return {
        "is_demo_environment": True,
        "disclaimer": (
            "All accounts, employer verifications, Proof-of-Skill assessments, "
            "escrow holds, and payments are simulated for hackathon demonstration."
        ),
        "students": [
            {
                "user_id": s.user_id,
                "student_id": s.id,
                "full_name": s.user.full_name,
                "experience_level": s.experience_level,
                "label": (
                    "Beginner Student (0 exp)"
                    if s.experience_level == "beginner"
                    else f"{s.experience_level.title()} Student"
                ),
            }
            for s in students
        ],
        "employers": [
            {
                "user_id": e.user_id,
                "employer_id": e.id,
                "organization_name": e.organization_name,
                "verification_status": e.verification_status,
                "is_simulated": e.is_simulated,
            }
            for e in employers
        ],
        "admins": [{"user_id": a.id, "full_name": a.full_name} for a in admins],
    }
