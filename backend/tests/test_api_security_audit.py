"""Automated API security regression tests (unauth 401, IDOR 403, headers, rate limit, XSS)."""

from decimal import Decimal
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import BigInteger, create_engine
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


@compiles(BigInteger, "sqlite")
def _compile_bigint_sqlite(type_, compiler, **kw):
    return "INTEGER"


from app.core.config import Settings
from app.core.database import Base, get_db, utcnow
from app.core.security import create_access_token, hash_password, reset_rate_limits
from app.main import app
from app.models.entities import (
    Application,
    Employer,
    EscrowRecord,
    Gig,
    PaymentRecord,
    StatusHistory,
    StudentProfile,
    User,
    WorkAssignment,
)
from app.services.email_service import send_password_reset_email


@pytest.fixture()
def sec_ctx():
    reset_rate_limits()
    eng = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(eng)
    SessionLocal = sessionmaker(bind=eng)
    db = SessionLocal()

    u_s1 = User(
        full_name="Alice Student",
        email="alice@sec.local",
        role="student",
        password_hash=hash_password("Pass@1234"),
        is_active=True,
        is_demo=False,
    )
    u_s2 = User(
        full_name="Bob Student",
        email="bob@sec.local",
        role="student",
        password_hash=hash_password("Pass@1234"),
        is_active=True,
        is_demo=True,
    )
    u_e1 = User(
        full_name="Emp One",
        email="emp1@sec.local",
        role="employer",
        password_hash=hash_password("Pass@1234"),
        is_active=True,
        is_demo=True,
    )
    u_adm = User(
        full_name="Admin User",
        email="admin@sec.local",
        role="admin",
        password_hash=hash_password("Pass@1234"),
        is_active=True,
        is_demo=True,
    )
    db.add_all([u_s1, u_s2, u_e1, u_adm])
    db.flush()

    s1 = StudentProfile(
        user_id=u_s1.id,
        academic_year="1st Year",
        branch="CSE",
        bio="python",
        experience_level="beginner",
        availability_hours_per_week=10,
        earning_goal_inr=Decimal("500"),
        phone_number="9876543210",
    )
    s2 = StudentProfile(
        user_id=u_s2.id,
        academic_year="2nd Year",
        branch="ECE",
        bio="design",
        experience_level="beginner",
        availability_hours_per_week=8,
        earning_goal_inr=Decimal("500"),
    )
    e1 = Employer(
        user_id=u_e1.id,
        organization_name="Org One",
        organization_type="Startup",
        description="Desc",
        contact_info_present=True,
        verification_status="verified",
    )
    db.add_all([s1, s2, e1])
    db.flush()

    g1 = Gig(
        employer_id=e1.id,
        title="Test Gig",
        category="Tech",
        description="Build landing page",
        deliverables="ZIP",
        budget_inr=Decimal("500"),
        duration_days=5,
        required_hours_per_week=4,
        required_experience="beginner",
        is_beginner_friendly=True,
        status="active",
        review_status="active",
        lifecycle_status="published",
        risk_level="low",
        risk_indicators_json=[],
    )
    db.add(g1)
    db.flush()

    a1 = Application(
        gig_id=g1.id,
        student_id=s1.id,
        pitch_note="Private pitch",
        match_score_snapshot=Decimal("75"),
        status="submitted",
    )
    db.add(a1)
    db.flush()

    w1 = WorkAssignment(application_id=a1.id, deliverable_summary="ZIP", status="in_progress")
    db.add(w1)
    db.flush()

    es1 = EscrowRecord(
        work_assignment_id=w1.id,
        gig_id=g1.id,
        student_id=s1.id,
        employer_id=e1.id,
        amount_inr=Decimal("500"),
        status="held",
        is_simulated=True,
    )
    db.add(es1)
    db.flush()

    p1 = PaymentRecord(
        escrow_record_id=es1.id,
        student_id=s1.id,
        employer_id=e1.id,
        gig_id=g1.id,
        amount_inr=Decimal("500"),
        status="pending",
        is_simulated=True,
    )
    db.add(p1)
    db.add(
        StatusHistory(
            entity_type="application",
            entity_id=a1.id,
            actor_user_id=u_s1.id,
            actor_role="student",
            previous_status=None,
            new_status="submitted",
            reason="Private screening note",
        )
    )
    db.commit()

    def _override_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = _override_db
    client = TestClient(app)
    tokens = {
        "s1": {"Authorization": f"Bearer {create_access_token(user_id=u_s1.id, role='student', email=u_s1.email)}"},
        "s2": {"Authorization": f"Bearer {create_access_token(user_id=u_s2.id, role='student', email=u_s2.email)}"},
        "e1": {"Authorization": f"Bearer {create_access_token(user_id=u_e1.id, role='employer', email=u_e1.email)}"},
        "admin": {"Authorization": f"Bearer {create_access_token(user_id=u_adm.id, role='admin', email=u_adm.email)}"},
    }
    yield client, db, {"s1": s1, "s2": s2, "e1": e1, "g1": g1, "a1": a1, "w1": w1, "es1": es1, "p1": p1, "u_s1": u_s1}, tokens
    app.dependency_overrides.clear()
    db.close()
    reset_rate_limits()


def test_unauthenticated_requests_rejected_401(sec_ctx):
    client, _db, ids, _tok = sec_ctx
    protected_gets = [
        f"/api/students/{ids['s1'].id}",
        f"/api/students/{ids['s1'].id}/earnings",
        f"/api/students/{ids['s1'].id}/applications",
        f"/api/students/{ids['s1'].id}/skill-proofs",
        f"/api/applications/{ids['a1'].id}/detail",
        f"/api/work-assignments/{ids['w1'].id}",
        f"/api/escrow/{ids['es1'].id}",
        f"/api/payments/{ids['p1'].id}",
        f"/api/dashboard/student/{ids['s1'].id}",
        f"/api/matching/recommendations/{ids['s1'].id}",
        f"/api/matching/explain/{ids['s1'].id}/{ids['g1'].id}",
        f"/api/gigs?student_id={ids['s1'].id}",
        f"/api/gigs/{ids['g1'].id}?student_id={ids['s1'].id}",
        f"/api/history/application/{ids['a1'].id}",
    ]
    for path in protected_gets:
        res = client.get(path)
        assert res.status_code == 401, f"Expected 401 for unauth GET {path}, got {res.status_code}"

    # Legacy student creation & work mutation must require auth
    assert (
        client.post(
            "/api/students",
            json={
                "full_name": "Ghost User",
                "email": "ghost@sec.local",
                "academic_year": "1st Year",
                "branch": "CSE",
                "experience_level": "beginner",
                "availability_hours_per_week": 5,
                "earning_goal_inr": 500,
            },
        ).status_code
        == 401
    )
    assert client.patch(f"/api/work-assignments/{ids['w1'].id}", json={"status": "submitted"}).status_code == 401


def test_idor_and_unforwarded_employer_blocked_403(sec_ctx):
    client, db, ids, tok = sec_ctx
    # Bob (unrelated student) cannot read Alice's resources
    for path in [
        f"/api/students/{ids['s1'].id}",
        f"/api/students/{ids['s1'].id}/earnings",
        f"/api/students/{ids['s1'].id}/applications",
        f"/api/students/{ids['s1'].id}/skill-proofs",
        f"/api/applications/{ids['a1'].id}/detail",
        f"/api/work-assignments/{ids['w1'].id}",
        f"/api/escrow/{ids['es1'].id}",
        f"/api/payments/{ids['p1'].id}",
        f"/api/dashboard/student/{ids['s1'].id}",
        f"/api/history/application/{ids['a1'].id}",
        f"/api/gigs?student_id={ids['s1'].id}",
        f"/api/gigs/{ids['g1'].id}?student_id={ids['s1'].id}",
    ]:
        res = client.get(path, headers=tok["s2"])
        assert res.status_code == 403, f"Expected 403 for IDOR GET {path}, got {res.status_code}"

    # Employer cannot inspect student or unscreened application before Admin forwards
    assert client.get(f"/api/students/{ids['s1'].id}", headers=tok["e1"]).status_code == 403
    assert client.get(f"/api/applications/{ids['a1'].id}/detail", headers=tok["e1"]).status_code == 403
    assert client.get(f"/api/history/application/{ids['a1'].id}", headers=tok["e1"]).status_code == 403

    # Once Admin forwards, employer IS allowed to inspect student, application & history
    ids["a1"].forwarded_to_employer_at = utcnow()
    db.commit()
    assert client.get(f"/api/students/{ids['s1'].id}", headers=tok["e1"]).status_code == 200
    assert client.get(f"/api/applications/{ids['a1'].id}/detail", headers=tok["e1"]).status_code == 200
    assert client.get(f"/api/history/application/{ids['a1'].id}", headers=tok["e1"]).status_code == 200


def test_security_headers_and_authorized_access(sec_ctx):
    client, _db, ids, tok = sec_ctx
    res = client.get(f"/api/students/{ids['s1'].id}", headers=tok["s1"])
    assert res.status_code == 200
    assert res.headers.get("x-content-type-options") == "nosniff"
    assert res.headers.get("x-frame-options") == "DENY"
    assert res.headers.get("referrer-policy") == "strict-origin-when-cross-origin"

    # Admin can access owner-scoped resources
    assert client.get(f"/api/students/{ids['s1'].id}/earnings", headers=tok["admin"]).status_code == 200
    # Demo personas must only return is_demo=True users (Alice is is_demo=False)
    personas = client.get("/api/demo/personas").json()
    student_names = [s["full_name"] for s in personas["students"]]
    assert "Alice Student" not in student_names
    assert "Bob Student" in student_names

    # Typed Pydantic validation on admin user status toggle
    bad_status = client.patch(
        f"/api/admin/users/{ids['u_s1'].id}/status",
        headers=tok["admin"],
        json={"is_active": "not-a-bool"},
    )
    assert bad_status.status_code == 422


def test_login_rate_limiting_returns_429(sec_ctx):
    client, _db, _ids, _tok = sec_ctx
    codes = [
        client.post(
            "/api/auth/login",
            json={"email": "alice@sec.local", "password": "wrong"},
        ).status_code
        for _ in range(16)
    ]
    assert codes[:15] == [401] * 15
    assert codes[15] == 429


def test_email_html_escaping_and_production_secret_guard():
    captured = {}

    def _fake_send(*, to_email, subject, text_body, html_body):
        captured["html"] = html_body
        return True

    with patch("app.services.email_service._send_email", side_effect=_fake_send):
        send_password_reset_email(
            to_email="u@example.com",
            full_name='<script>alert("xss")</script>',
            reset_link='https://example.com/reset?a=1&b="2"',
            minutes=30,
        )
    assert "<script>" not in captured["html"]
    assert "&lt;script&gt;" in captured["html"]

    with pytest.raises(ValueError, match="JWT_SECRET_KEY"):
        Settings(app_env="production", jwt_secret_key="dev-only-insecure-default")
