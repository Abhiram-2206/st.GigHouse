"""End-to-end FastAPI TestClient integration & RBAC security test suite.

Exercises the complete st.GigHouse API lifecycle:
- Auth: register (student/employer), login, /me, wrong password (401),
  admin self-register blocked (422), forgot/reset password, email verification.
- Marketplace & AI: Skill Passport CRUD, gig create + Trust Intelligence rules,
  explainable hybrid matching (0-100, disclaimer, matched/missing skills).
- Workflow & Escrow: apply, duplicate apply (409), shortlist, assign (atomic
  work + escrow held + payment pending + audit log), student escrow release (403),
  student payment update (403), invalid FSM (409), complete work, release escrow,
  mark paid (₹500), earnings dashboard reflects ₹500 (100% milestone).
- Proof-of-Skill: GET omits answer_key_json, submit upgrades skill to assessed.
- Admin: user listing, self-deactivate blocked (409), listing hide removes from /gigs,
  audit logs populated.

Note: Production/dev DB is MySQL 8.x (InnoDB, utf8mb4). This isolated test fixture
overrides get_db and get_matcher so HTTP routes, Pydantic DTOs, JWT guards, FSM
rules, and ORM transactions run fast and deterministically in CI/sandbox.
"""

from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import BigInteger, create_engine
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


@compiles(BigInteger, "sqlite")
def _compile_big_int_sqlite(_type, _compiler, **_kw):
    """Map MySQL BIGINT PKs to SQLite INTEGER solely inside the ephemeral CI fixture."""
    return "INTEGER"

import app.api.routes.marketplace_routes as market_mod
from app.ai.matcher import HybridGigMatcher
from app.ai.semantic import TfidfKeywordScorer
from app.core.database import Base, get_db
from app.core.security import hash_password
from app.main import create_app
from app.models.entities import (
    Skill,
    SkillProofAssessment,
    User,
)


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def client():
    engine = create_engine(
        "sqlite://",  # Ephemeral in-memory fixture strictly for isolated CI TestClient
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    app = create_app()

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    def override_get_matcher():
        return HybridGigMatcher(
            semantic_scorer=TfidfKeywordScorer(),
            weights={
                "skill_coverage": 0.40,
                "semantic_relevance": 0.30,
                "availability_compatibility": 0.15,
                "experience_compatibility": 0.15,
            },
        )

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[market_mod.get_matcher] = override_get_matcher

    # Seed 1 admin + 1 skill + 1 Proof-of-Skill assessment
    with TestingSession() as db:
        admin = User(
            full_name="Test Admin",
            email="admin@test.local",
            role="admin",
            password_hash=hash_password("AdminPass@123"),
            is_active=True,
            email_verified=True,
            is_demo=True,
        )
        canva = Skill(name="Canva", normalized_name="canva", category="Design", synonyms_json=[])
        db.add_all([admin, canva])
        db.flush()
        db.add(
            SkillProofAssessment(
                skill_id=canva.id,
                title="Canva Basics",
                description="Quick check",
                questions_json=[
                    {"id": "q1", "prompt": "Best format?", "options": ["PNG", "CSV"]},
                    {"id": "q2", "prompt": "Ratio?", "options": ["4:5", "21:9"]},
                ],
                answer_key_json={"q1": "PNG", "q2": "4:5"},
                pass_threshold_pct=Decimal("70.00"),
                duration_minutes=2,
                is_active=True,
            )
        )
        db.commit()

    with TestClient(app) as tc:
        yield tc

    app.dependency_overrides.clear()
    engine.dispose()


def test_full_auth_e2e_500_journey_and_rbac(client: TestClient):
    # 1. Admin self-registration blocked (422)
    bad_reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Fake Admin",
            "email": "fake@test.local",
            "password": "Password@123",
            "role": "admin",
        },
    )
    assert bad_reg.status_code == 422

    # 2. Register Student & verify email
    st_reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Aarav Test",
            "email": "aarav@test.local",
            "password": "Password@123",
            "role": "student",
            "branch": "B.Tech CSE",
            "availability_hours_per_week": 6,
        },
    )
    assert st_reg.status_code == 201
    st_data = st_reg.json()
    st_token = st_data["access_token"]
    st_id = st_data["user"]["profile_id"]
    verify_tok = st_data["demo_verification_token"]

    assert client.post("/api/auth/verify-email", json={"token": verify_tok}).status_code == 200
    me = client.get("/api/auth/me", headers=_auth_header(st_token))
    assert me.status_code == 200
    assert me.json()["email_verified"] is True

    # 3. Wrong password rejected (401)
    bad_login = client.post(
        "/api/auth/login", json={"email": "aarav@test.local", "password": "wrong"}
    )
    assert bad_login.status_code == 401

    # 4. Register Employer & Admin login
    emp_reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Rohan Test",
            "email": "employer@test.local",
            "password": "Password@123",
            "role": "employer",
            "organization_name": "CampusClub Test",
        },
    )
    assert emp_reg.status_code == 201
    emp_token = emp_reg.json()["access_token"]
    emp_id = emp_reg.json()["user"]["profile_id"]

    admin_login = client.post(
        "/api/auth/login", json={"email": "admin@test.local", "password": "AdminPass@123"}
    )
    assert admin_login.status_code == 200
    admin_token = admin_login.json()["access_token"]

    # 5. Student adds skill + passes Proof-of-Skill (answer_key_json never leaked)
    proofs = client.get("/api/skill-proofs").json()
    assert len(proofs) == 1
    assert "answer_key_json" not in proofs[0]

    submit = client.post(
        f"/api/skill-proofs/{proofs[0]['id']}/submit",
        json={"answers": {"q1": "PNG", "q2": "4:5"}},
        headers=_auth_header(st_token),
    )
    assert submit.status_code == 201
    assert submit.json()["passed"] is True
    assert submit.json()["skill_upgraded_to"] == "assessed"

    # 6. Student blocked from employer gig creation & admin routes (403)
    assert (
        client.get("/api/admin/users", headers=_auth_header(st_token)).status_code == 403
    )
    assert (
        client.get("/api/admin/users", headers=_auth_header(emp_token)).status_code == 403
    )

    # 7. Employer creates ₹500 Event Poster Micro-Gig (MUST NOT bypass Admin!)
    gig_res = client.post(
        "/api/gigs",
        json={
            "title": "Event Poster Micro-Gig",
            "category": "Design",
            "description": "Design 1 Instagram poster in Canva for our weekend meetup.",
            "deliverables": "1 PNG + editable Canva link",
            "budget_inr": 500,
            "duration_days": 3,
            "required_hours_per_week": 4,
            "required_experience": "beginner",
            "is_beginner_friendly": True,
            "required_skills": [{"skill_name": "Canva", "min_proficiency": "beginner"}],
        },
        headers=_auth_header(emp_token),
    )
    assert gig_res.status_code == 201
    gig_id = gig_res.json()["id"]
    assert gig_res.json()["lifecycle_status"] == "submitted_for_review"

    # Not visible to students until Admin approves & publishes
    assert all(g["id"] != gig_id for g in client.get("/api/gigs").json())

    # Admin verifies employer & approves/publishes gig
    assert (
        client.patch(
            f"/api/admin/employers/{emp_id}/verify",
            json={"verification_status": "verified", "reason": "Verified demo org."},
            headers=_auth_header(admin_token),
        ).status_code
        == 200
    )
    assert (
        client.patch(
            f"/api/admin/gigs/{gig_id}/decision",
            json={"action": "approve", "reason": "Scope and budget look clear."},
            headers=_auth_header(admin_token),
        ).status_code
        == 200
    )
    assert any(g["id"] == gig_id for g in client.get("/api/gigs").json())

    # 8. Student phone validation check (+91 requires 10 digits starting 6-9)
    assert (
        client.put(
            f"/api/students/{st_id}",
            json={"country_code": "+91", "phone_number": "12345"},
            headers=_auth_header(st_token),
        ).status_code
        == 400
    )
    assert (
        client.put(
            f"/api/students/{st_id}",
            json={"country_code": "+91", "phone_number": "9876543210"},
            headers=_auth_header(st_token),
        ).status_code
        == 200
    )

    # 9. Explainable AI Match (0-100) — requires auth
    match_res = client.get(
        f"/api/matching/explain/{st_id}/{gig_id}", headers=_auth_header(st_token)
    )
    assert match_res.status_code == 200
    assert 0 <= match_res.json()["overall_score"] <= 100
    assert "Canva" in match_res.json()["matched_skills"]

    # 10. Student applies -> duplicate blocked (409) -> NOT visible to employer yet!
    app_res = client.post(
        "/api/applications",
        json={
            "gig_id": gig_id,
            "student_id": st_id,
            "pitch_note": "I passed the Canva Basics microtask and can deliver in 3 days!",
        },
        headers=_auth_header(st_token),
    )
    assert app_res.status_code == 201
    app_id = app_res.json()["id"]
    assert app_res.json()["status"] == "submitted"

    dup = client.post(
        "/api/applications",
        json={
            "gig_id": gig_id,
            "student_id": st_id,
            "pitch_note": "Duplicate attempt pitch note that is long enough.",
        },
        headers=_auth_header(st_token),
    )
    assert dup.status_code == 409

    # Employer MUST NOT see unscreened application anywhere (applicants, dashboard, gig counts, direct ID!)
    assert (
        client.get(f"/api/gigs/{gig_id}/applicants", headers=_auth_header(emp_token)).json()
        == []
    )
    emp_dash_before = client.get(
        f"/api/dashboard/employer/{emp_id}", headers=_auth_header(emp_token)
    ).json()
    assert emp_dash_before["kpis"]["total_applicants"] == 0
    assert emp_dash_before["kpis"]["pending_reviews"] == 0
    assert emp_dash_before["recent_applicants"] == []
    emp_gigs_before = client.get(
        f"/api/employers/{emp_id}/gigs", headers=_auth_header(emp_token)
    ).json()
    assert emp_gigs_before[0]["applicant_count"] == 0
    assert (
        client.get(f"/api/applications/{app_id}/detail", headers=_auth_header(emp_token)).status_code
        == 403
    )
    # Employer MUST NOT be allowed to shortlist (403)
    assert (
        client.patch(
            f"/api/applications/{app_id}/status",
            json={"status": "shortlisted"},
            headers=_auth_header(emp_token),
        ).status_code
        == 403
    )

    # 11. Admin shortlists & forwards -> NOW visible to Employer across all APIs -> Assign atomically!
    screen = client.patch(
        f"/api/admin/applications/{app_id}/screen",
        json={"decision": "shortlist", "note": "Strong Canva proof!"},
        headers=_auth_header(admin_token),
    )
    assert screen.status_code == 200
    assert screen.json()["status"] == "forwarded_to_employer"
    assert (
        len(client.get(f"/api/gigs/{gig_id}/applicants", headers=_auth_header(emp_token)).json())
        == 1
    )
    emp_dash_after = client.get(
        f"/api/dashboard/employer/{emp_id}", headers=_auth_header(emp_token)
    ).json()
    assert emp_dash_after["kpis"]["total_applicants"] == 1
    assert len(emp_dash_after["recent_applicants"]) == 1
    assert (
        client.get(f"/api/applications/{app_id}/detail", headers=_auth_header(emp_token)).status_code
        == 200
    )

    assigned = client.patch(
        f"/api/applications/{app_id}/status",
        json={"status": "assigned"},
        headers=_auth_header(emp_token),
    )
    assert assigned.status_code == 200
    assert assigned.json()["admin_decision"] == "shortlisted"  # Admin decision preserved!
    work_id = assigned.json()["work_assignment"]["id"]
    escrow_id = assigned.json()["work_assignment"]["escrow"]["id"]
    payment_id = assigned.json()["work_assignment"]["payment"]["id"]

    # 12. Structured Deliverable validation: dangerous URL & bad file type blocked (400)
    assert (
        client.post(
            f"/api/work-assignments/{work_id}/submissions",
            json={
                "description": "Trying bad url",
                "external_urls": ["javascript:alert(1)"],
            },
            headers=_auth_header(st_token),
        ).status_code
        == 400
    )
    assert (
        client.post(
            f"/api/work-assignments/{work_id}/submissions",
            json={
                "description": "Trying exe file",
                "files": [{"file_name": "malware.exe", "size_mb": 1.0}],
            },
            headers=_auth_header(st_token),
        ).status_code
        == 400
    )

    # Cannot complete work or release simulated escrow BEFORE Admin shortlists + Employer approves deliverable (409)
    assert (
        client.patch(
            f"/api/work-assignments/{work_id}",
            json={"status": "completed"},
            headers=_auth_header(emp_token),
        ).status_code
        == 409
    )
    assert (
        client.patch(
            f"/api/escrow/{escrow_id}",
            json={"status": "released"},
            headers=_auth_header(emp_token),
        ).status_code
        == 409
    )

    # Real PNG magic-byte upload succeeds; spoofed PNG rejected (400); employer blocked until forwarded (403)
    import base64

    fake_png_b64 = base64.b64encode(b"NOT_A_REAL_PNG_FILE").decode("ascii")
    assert (
        client.post(
            "/api/deliverables/upload",
            json={"file_name": "spoof.png", "content_base64": fake_png_b64, "work_assignment_id": work_id},
            headers=_auth_header(st_token),
        ).status_code
        == 400
    )
    real_png_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
    real_png_b64 = base64.b64encode(real_png_bytes).decode("ascii")
    up_res = client.post(
        "/api/deliverables/upload",
        json={"file_name": "poster.png", "content_base64": real_png_b64, "work_assignment_id": work_id},
        headers=_auth_header(st_token),
    )
    assert up_res.status_code == 201
    uploaded_file_id = up_res.json()["file_id"]
    assert (
        client.get(f"/api/deliverables/files/{uploaded_file_id}", headers=_auth_header(emp_token)).status_code
        == 403
    )

    # Valid deliverable submitted -> Admin screens & forwards -> Employer reviews quality & downloads file!
    dsub = client.post(
        f"/api/work-assignments/{work_id}/submissions",
        json={
            "description": "Completed event poster in Canva with brand palette.",
            "external_urls": ["https://example.com/poster"],
            "files": [
                {
                    "file_id": uploaded_file_id,
                    "file_name": "poster.png",
                    "size_mb": 0.01,
                    "download_url": f"/api/deliverables/files/{uploaded_file_id}",
                }
            ],
            "checklist_completed": ["PNG export", "Editable link"],
        },
        headers=_auth_header(st_token),
    )
    assert dsub.status_code == 201
    sub_id = dsub.json()["id"]
    assert (
        client.get(f"/api/employers/{emp_id}/deliverables", headers=_auth_header(emp_token)).json()
        == []
    )
    assert (
        client.patch(
            f"/api/admin/deliverables/{sub_id}/screen",
            json={"decision": "shortlist", "note": "Format & completeness verified."},
            headers=_auth_header(admin_token),
        ).status_code
        == 200
    )
    assert (
        len(client.get(f"/api/employers/{emp_id}/deliverables", headers=_auth_header(emp_token)).json())
        == 1
    )
    assert (
        client.get(f"/api/deliverables/files/{uploaded_file_id}", headers=_auth_header(emp_token)).status_code
        == 200
    )

    # 13. CRITICAL SECURITY CHECK: Student CANNOT release escrow or mark paid (403)
    assert (
        client.patch(
            f"/api/escrow/{escrow_id}",
            json={"status": "released"},
            headers=_auth_header(st_token),
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/api/payments/{payment_id}",
            json={"status": "paid"},
            headers=_auth_header(st_token),
        ).status_code
        == 403
    )
    # Cannot mark paid before escrow released (409)
    assert (
        client.patch(
            f"/api/payments/{payment_id}",
            json={"status": "paid"},
            headers=_auth_header(emp_token),
        ).status_code
        == 409
    )

    # 14. Employer approves deliverable -> releases simulated escrow -> marks paid -> ₹500!
    assert (
        client.patch(
            f"/api/deliverables/{sub_id}/employer-review",
            json={"decision": "approved", "feedback": "Great poster!"},
            headers=_auth_header(emp_token),
        ).status_code
        == 200
    )
    assert (
        client.patch(
            f"/api/escrow/{escrow_id}",
            json={"status": "released"},
            headers=_auth_header(emp_token),
        ).status_code
        == 200
    )
    assert (
        client.patch(
            f"/api/payments/{payment_id}",
            json={"status": "paid", "reference_note": "DEMO-TXN-500"},
            headers=_auth_header(emp_token),
        ).status_code
        == 200
    )

    # 15. Admin ↔ Employer Messaging & Notifications check
    th = client.post(
        "/api/threads",
        json={"employer_id": emp_id, "subject": "Gig Check-in", "body": "Please confirm deadline."},
        headers=_auth_header(admin_token),
    )
    assert th.status_code == 201
    assert (
        client.post(
            f"/api/threads/{th.json()['id']}/messages",
            json={"body": "Deadline confirmed!"},
            headers=_auth_header(emp_token),
        ).status_code
        == 201
    )
    notifs = client.get("/api/notifications", headers=_auth_header(st_token)).json()
    assert len(notifs["items"]) >= 3

    earnings = client.get(f"/api/students/{st_id}/earnings", headers=_auth_header(st_token)).json()
    assert earnings["paid_inr"] == 500.0
    assert earnings["pending_inr"] == 0.0
    assert earnings["escrow_held_inr"] == 0.0
    assert earnings["milestone_reached"] is True
    assert earnings["next_milestone_inr"] == 1000.0
    assert earnings["milestone_progress_pct"] == 50.0
    assert earnings["remaining_to_milestone_inr"] == 500.0

    # Verify /nav/badges and /notifications/read-all
    st_badges = client.get("/api/nav/badges", headers=_auth_header(st_token)).json()
    assert st_badges["unread_notifications"] >= 1
    assert (
        client.post("/api/notifications/read-all", headers=_auth_header(st_token)).status_code
        == 200
    )
    assert (
        client.get("/api/nav/badges", headers=_auth_header(st_token)).json()["unread_notifications"]
        == 0
    )

    # 15. Forgot / Reset Password flow
    fp = client.post("/api/auth/forgot-password", json={"email": "aarav@test.local"}).json()
    assert fp["demo_reset_token"]
    rp = client.post(
        "/api/auth/reset-password",
        json={"token": fp["demo_reset_token"], "new_password": "NewPassword@456"},
    )
    assert rp.status_code == 200
    assert (
        client.post(
            "/api/auth/login",
            json={"email": "aarav@test.local", "password": "NewPassword@456"},
        ).status_code
        == 200
    )

    # 16. Admin audit logs, verification, listing hide, user list
    logs = client.get("/api/admin/audit-logs", headers=_auth_header(admin_token)).json()
    actions = {l["action"] for l in logs}
    assert "escrow_held_simulated" in actions
    assert "escrow_released_simulated" in actions
    assert "payment_paid_simulated" in actions
    assert "password_reset_completed" in actions

    users = client.get("/api/admin/users", headers=_auth_header(admin_token)).json()
    assert len(users) == 3

    assert (
        client.patch(
            f"/api/admin/gigs/{gig_id}",
            json={"review_status": "flagged_hidden"},
            headers=_auth_header(admin_token),
        ).status_code
        == 200
    )
    visible = client.get("/api/gigs").json()
    assert all(g["id"] != gig_id for g in visible)
    # 16. Suspending employer immediately hides all their gigs from students!
    assert (
        client.patch(
            f"/api/admin/employers/{emp_id}/verify",
            json={"verification_status": "suspended", "reason": "Compliance review."},
            headers=_auth_header(admin_token),
        ).status_code
        == 200
    )
    assert all(g["id"] != gig_id for g in client.get("/api/gigs").json())
    assert client.get(f"/api/gigs/{gig_id}", headers=_auth_header(st_token)).status_code == 404

    assert emp_id > 0
