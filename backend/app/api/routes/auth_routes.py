"""Role-based authentication routes for st.GigHouse.

Implements:
- POST /auth/register (Student or Employer; Admin self-registration blocked)
- POST /auth/login (returns signed HS256 JWT + user profile info)
- GET  /auth/me (validates Bearer token & returns active profile)
- POST /auth/logout (stateless client sign-out + optional audit log)
- POST /auth/forgot-password (generates one-time reset token; demo preview note)
- POST /auth/reset-password (validates token hash & expiry, updates password_hash)
- POST /auth/verify-email (marks email_verified = True via one-time token)
- POST /auth/resend-verification (issues fresh demo verification token)
"""

from datetime import timedelta
from decimal import Decimal

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db, utcnow
from app.core.errors import AppError, ConflictError, ForbiddenError
from app.core.security import (
    ActorContext,
    check_rate_limit,
    create_access_token,
    generate_one_time_token,
    get_actor,
    hash_password,
    hash_token,
    require_role,
    verify_password,
)
from app.models.entities import Employer, StudentProfile, User
from app.services.audit import record_audit_log
from app.services.email_service import send_password_reset_email, send_verification_email

router = APIRouter(prefix="/auth", tags=["Authentication"])


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=180)
    password: str = Field(min_length=8, max_length=128)
    role: str = Field(pattern="^(student|employer)$")
    # Student optional fields
    academic_year: str = Field(default="1st Year", max_length=30)
    branch: str = Field(default="General", max_length=100)
    availability_hours_per_week: int = Field(default=6, ge=1, le=60)
    # Employer optional fields
    organization_name: str | None = Field(default=None, max_length=140)
    organization_type: str | None = Field(default="Local Business", max_length=60)


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=180)
    password: str = Field(min_length=1, max_length=128)


class ForgotPasswordRequest(BaseModel):
    email: str = Field(min_length=3, max_length=180)


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=10, max_length=256)
    new_password: str = Field(min_length=8, max_length=128)
    confirm_password: str | None = Field(default=None, max_length=128)


class VerifyEmailRequest(BaseModel):
    token: str = Field(min_length=10, max_length=256)


def _serialize_auth_user(user: User) -> dict:
    profile_id = None
    if user.role == "student" and user.student_profile is not None:
        profile_id = user.student_profile.id
    elif user.role == "employer" and user.employer_profile is not None:
        profile_id = user.employer_profile.id
    return {
        "user_id": user.id,
        "profile_id": profile_id,
        "full_name": user.full_name,
        "email": user.email,
        "role": user.role,
        "is_active": user.is_active,
        "email_verified": user.email_verified,
        "is_demo": user.is_demo,
    }


@router.post("/register", status_code=201)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    check_rate_limit(request, scope="auth_register", max_requests=10, window_seconds=60)
    raw_verify_token, verify_hash = generate_one_time_token()
    user = User(
        full_name=payload.full_name.strip(),
        email=payload.email.strip().lower(),
        role=payload.role,
        password_hash=hash_password(payload.password),
        is_active=True,
        email_verified=False,
        verification_token_hash=verify_hash,
        is_demo=False,
    )
    db.add(user)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError("An account with this email already exists.") from exc

    if payload.role == "student":
        db.add(
            StudentProfile(
                user_id=user.id,
                academic_year=payload.academic_year.strip(),
                branch=payload.branch.strip(),
                bio="",
                experience_level="beginner",
                availability_hours_per_week=payload.availability_hours_per_week,
                earning_goal_inr=Decimal("500.00"),
            )
        )
    else:
        db.add(
            Employer(
                user_id=user.id,
                organization_name=(payload.organization_name or payload.full_name).strip(),
                organization_type=(payload.organization_type or "Local Business").strip(),
                description="",
                contact_info_present=True,
                verification_status="pending_review",
                is_simulated=True,
            )
        )

    record_audit_log(
        db,
        actor_user_id=user.id,
        actor_role=user.role,
        entity_type="user",
        entity_id=user.id,
        action="user_registered",
        previous_state=None,
        new_state="active",
        note=f"Registered as {user.role}",
    )
    db.commit()
    db.refresh(user)

    settings = get_settings()
    verify_link = f"{settings.frontend_url.rstrip('/')}/verify-email?token={raw_verify_token}"
    email_sent = send_verification_email(
        to_email=user.email, full_name=user.full_name, verify_link=verify_link
    )

    token = create_access_token(user_id=user.id, role=user.role, email=user.email)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": _serialize_auth_user(user),
        "email_sent": email_sent,
        "demo_verification_token": raw_verify_token if (not email_sent and settings.debug) else None,
        "message": (
            "Account created! Check your email for the verification link."
            if email_sent
            else "Account created! Configure Gmail SMTP in backend/.env to send real emails, "
            "or use the demo verification token below."
        ),
    }


@router.post("/login")
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    check_rate_limit(request, scope="auth_login", max_requests=15, window_seconds=60)
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if user is None or not verify_password(payload.password, user.password_hash):
        raise AppError("INVALID_CREDENTIALS", "Invalid email or password.", status_code=401)
    if not user.is_active:
        raise ForbiddenError("Your account has been deactivated. Contact an administrator.")

    user.last_login_at = utcnow()
    db.commit()
    db.refresh(user)

    token = create_access_token(user_id=user.id, role=user.role, email=user.email)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": _serialize_auth_user(user),
    }


@router.get("/me")
def get_me(actor: ActorContext = Depends(get_actor), db: Session = Depends(get_db)):
    require_role(actor, "student", "employer", "admin")
    user = db.get(User, actor.user_id)
    if user is None:
        raise AppError("UNAUTHORIZED", "Account not found.", status_code=401)
    return _serialize_auth_user(user)


@router.post("/logout")
def logout(actor: ActorContext = Depends(get_actor)):
    # Stateless JWT logout — client clears stored access token.
    return {"logged_out": True, "user_id": actor.user_id}


@router.post("/forgot-password")
def forgot_password(
    payload: ForgotPasswordRequest, request: Request, db: Session = Depends(get_db)
):
    check_rate_limit(request, scope="auth_forgot", max_requests=6, window_seconds=60)
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    settings = get_settings()
    email_sent = False
    demo_token = None
    demo_link = None

    if user is not None and user.is_active:
        raw_token, token_hash = generate_one_time_token()
        user.reset_token_hash = token_hash
        user.reset_token_expires_at = utcnow() + timedelta(
            minutes=settings.reset_token_expire_minutes
        )
        db.commit()
        reset_link = f"{settings.frontend_url.rstrip('/')}/reset-password?token={raw_token}"
        email_sent = send_password_reset_email(
            to_email=user.email,
            full_name=user.full_name,
            reset_link=reset_link,
            minutes=settings.reset_token_expire_minutes,
        )
        if not email_sent and settings.debug:
            demo_token = raw_token
            demo_link = reset_link

    if email_sent:
        msg = (
            "If an account exists for that email, a password reset link has been sent to "
            "your inbox. Check your spam folder if it doesn't appear in a minute."
        )
    elif settings.smtp_configured:
        msg = (
            "Reset link could not be sent via SMTP right now. Check SMTP_USER / Gmail App "
            "Password in backend/.env."
        )
    else:
        msg = (
            "Gmail SMTP is not configured in backend/.env yet. Add SMTP_USER and a Gmail App "
            "Password to send real emails, or use the local demo reset link below."
        )

    return {
        "message": msg,
        "email_sent": email_sent,
        "demo_reset_token": demo_token,
        "demo_reset_link": demo_link,
    }


@router.post("/reset-password")
def reset_password(
    payload: ResetPasswordRequest, request: Request, db: Session = Depends(get_db)
):
    check_rate_limit(request, scope="auth_reset", max_requests=10, window_seconds=60)
    if payload.confirm_password is not None and payload.new_password != payload.confirm_password:
        raise AppError("PASSWORD_MISMATCH", "New password and confirm password do not match.", status_code=400)

    t_hash = hash_token(payload.token.strip())
    user = db.query(User).filter(User.reset_token_hash == t_hash).first()
    if (
        user is None
        or user.reset_token_expires_at is None
        or user.reset_token_expires_at < utcnow()
    ):
        raise AppError("INVALID_TOKEN", "Reset link/token is invalid or expired.", status_code=400)

    user.password_hash = hash_password(payload.new_password)
    user.reset_token_hash = None
    user.reset_token_expires_at = None
    record_audit_log(
        db,
        actor_user_id=user.id,
        actor_role=user.role,
        entity_type="user",
        entity_id=user.id,
        action="password_reset_completed",
        previous_state="reset_requested",
        new_state="active",
        note="Password updated via one-time reset link.",
    )
    db.commit()
    return {"reset": True, "message": "Password updated successfully! You can now sign in with your new password."}


@router.post("/verify-email")
def verify_email(payload: VerifyEmailRequest, db: Session = Depends(get_db)):
    t_hash = hash_token(payload.token.strip())
    user = db.query(User).filter(User.verification_token_hash == t_hash).first()
    if user is None:
        raise AppError("INVALID_TOKEN", "Verification token is invalid.", status_code=400)
    user.email_verified = True
    user.verification_token_hash = None
    db.commit()
    return {"verified": True, "message": "Email verified successfully!"}


@router.post("/resend-verification")
def resend_verification(actor: ActorContext = Depends(get_actor), db: Session = Depends(get_db)):
    require_role(actor, "student", "employer", "admin")
    user = db.get(User, actor.user_id)
    if user is None:
        raise AppError("UNAUTHORIZED", "User not found.", status_code=401)
    raw_token, token_hash = generate_one_time_token()
    user.verification_token_hash = token_hash
    db.commit()
    settings = get_settings()
    return {
        "message": "New demo verification token generated (no real email sent).",
        "demo_verification_token": raw_token if settings.debug else None,
    }
