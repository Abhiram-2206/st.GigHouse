"""Idempotent demo seed script for st.GigHouse (MySQL 8.x, InnoDB, utf8mb4).

Usage:
    python seed.py          # Seed only if empty
    python seed.py --reset  # Wipe demo tables and re-seed cleanly (10s demo reset)

All accounts, verifications, assessments, escrow, and payments are simulated.
"""

from __future__ import annotations

import argparse
from decimal import Decimal

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.database import Base, get_engine, get_session_factory
from app.core.security import hash_password
from app.models.entities import (
    Application,
    AuditLog,
    EarningsHistory,
    Employer,
    EscrowRecord,
    Gig,
    GigReport,
    GigRequiredSkill,
    PaymentRecord,
    Skill,
    SkillProofAssessment,
    SkillProofSubmission,
    StudentProfile,
    StudentProject,
    StudentSkill,
    User,
    WorkAssignment,
)
from app.services.audit import record_audit_log
from app.trust.rules import evaluate_gig_risk

SKILLS_SEED = [
    ("Canva", "canva", "Design", ["canva design", "canva graphics"]),
    ("Microsoft Excel", "microsoft excel", "Data", ["excel", "ms excel"]),
    ("Spreadsheets", "spreadsheets", "Data", ["google sheets", "spreadsheet"]),
    ("Copywriting", "copywriting", "Content", ["content writing", "blog writing"]),
    ("Graphic Design", "graphic design", "Design", ["poster design", "social media design"]),
    ("Python", "python", "Tech", ["py", "python3", "python programming"]),
    ("JavaScript", "javascript", "Tech", ["js", "ecmascript"]),
    ("React", "react", "Tech", ["reactjs", "react.js"]),
    ("HTML", "html", "Tech", ["html5"]),
    ("CSS", "css", "Tech", ["css3"]),
    ("SQL", "sql", "Data", ["mysql", "postgres"]),
    ("Data Entry", "data entry", "Data", ["data cleaning"]),
    ("Video Editing", "video editing", "Media", ["ig reels", "reels editing"]),
    ("Presentation Design", "presentation design", "Design", ["powerpoint", "ppt", "slides"]),
]


def _reset_tables(db: Session) -> None:
    """Clear all rows in FK-safe order without dropping Alembic version table."""
    for model in (
        AuditLog,
        GigReport,
        EarningsHistory,
        PaymentRecord,
        EscrowRecord,
        WorkAssignment,
        Application,
        SkillProofSubmission,
        SkillProofAssessment,
        GigRequiredSkill,
        Gig,
        StudentSkill,
        StudentProject,
        StudentProfile,
        Employer,
        Skill,
        User,
    ):
        db.query(model).delete()
    db.commit()


def _ensure_auth_columns(engine) -> None:
    """Safely add new auth & managed-marketplace columns to existing local MySQL tables."""
    alter_specs = [
        ("users", "password_hash", "ALTER TABLE users ADD COLUMN password_hash VARCHAR(255) NULL"),
        ("users", "is_active", "ALTER TABLE users ADD COLUMN is_active TINYINT(1) NOT NULL DEFAULT 1"),
        ("users", "email_verified", "ALTER TABLE users ADD COLUMN email_verified TINYINT(1) NOT NULL DEFAULT 0"),
        ("users", "verification_token_hash", "ALTER TABLE users ADD COLUMN verification_token_hash VARCHAR(128) NULL"),
        ("users", "reset_token_hash", "ALTER TABLE users ADD COLUMN reset_token_hash VARCHAR(128) NULL"),
        ("users", "reset_token_expires_at", "ALTER TABLE users ADD COLUMN reset_token_expires_at DATETIME NULL"),
        ("users", "last_login_at", "ALTER TABLE users ADD COLUMN last_login_at DATETIME NULL"),
        ("student_profiles", "country_code", "ALTER TABLE student_profiles ADD COLUMN country_code VARCHAR(8) NOT NULL DEFAULT '+91'"),
        ("student_profiles", "phone_number", "ALTER TABLE student_profiles ADD COLUMN phone_number VARCHAR(20) NULL"),
        ("student_profiles", "phone_verified", "ALTER TABLE student_profiles ADD COLUMN phone_verified TINYINT(1) NOT NULL DEFAULT 0"),
        ("employers", "official_email", "ALTER TABLE employers ADD COLUMN official_email VARCHAR(180) NULL"),
        ("employers", "operating_address", "ALTER TABLE employers ADD COLUMN operating_address VARCHAR(300) NULL"),
        ("employers", "contact_person_name", "ALTER TABLE employers ADD COLUMN contact_person_name VARCHAR(120) NULL"),
        ("employers", "contact_person_designation", "ALTER TABLE employers ADD COLUMN contact_person_designation VARCHAR(80) NULL"),
        ("employers", "business_phone", "ALTER TABLE employers ADD COLUMN business_phone VARCHAR(30) NULL"),
        ("employers", "website_url", "ALTER TABLE employers ADD COLUMN website_url VARCHAR(300) NULL"),
        ("employers", "social_url", "ALTER TABLE employers ADD COLUMN social_url VARCHAR(300) NULL"),
        ("employers", "verification_docs_json", "ALTER TABLE employers ADD COLUMN verification_docs_json JSON NULL"),
        ("gigs", "lifecycle_status", "ALTER TABLE gigs ADD COLUMN lifecycle_status VARCHAR(32) NOT NULL DEFAULT 'published'"),
        ("gigs", "eligibility_criteria", "ALTER TABLE gigs ADD COLUMN eligibility_criteria VARCHAR(500) NULL"),
        ("gigs", "positions_count", "ALTER TABLE gigs ADD COLUMN positions_count INT NOT NULL DEFAULT 1"),
        ("gigs", "deadline_at", "ALTER TABLE gigs ADD COLUMN deadline_at DATETIME NULL"),
        ("gigs", "evaluation_criteria", "ALTER TABLE gigs ADD COLUMN evaluation_criteria TEXT NULL"),
        ("gigs", "additional_instructions", "ALTER TABLE gigs ADD COLUMN additional_instructions TEXT NULL"),
        ("gigs", "deliverable_spec_json", "ALTER TABLE gigs ADD COLUMN deliverable_spec_json JSON NULL"),
        ("gigs", "admin_review_note", "ALTER TABLE gigs ADD COLUMN admin_review_note VARCHAR(500) NULL"),
        ("gigs", "approved_at", "ALTER TABLE gigs ADD COLUMN approved_at DATETIME NULL"),
        ("gigs", "published_at", "ALTER TABLE gigs ADD COLUMN published_at DATETIME NULL"),
        ("applications", "admin_decision", "ALTER TABLE applications ADD COLUMN admin_decision VARCHAR(32) NULL"),
        ("applications", "admin_review_note", "ALTER TABLE applications ADD COLUMN admin_review_note VARCHAR(500) NULL"),
        ("applications", "admin_reviewed_by", "ALTER TABLE applications ADD COLUMN admin_reviewed_by BIGINT NULL"),
        ("applications", "admin_reviewed_at", "ALTER TABLE applications ADD COLUMN admin_reviewed_at DATETIME NULL"),
        ("applications", "forwarded_to_employer_at", "ALTER TABLE applications ADD COLUMN forwarded_to_employer_at DATETIME NULL"),
        ("applications", "employer_decision", "ALTER TABLE applications ADD COLUMN employer_decision VARCHAR(32) NULL"),
        ("applications", "employer_reviewed_at", "ALTER TABLE applications ADD COLUMN employer_reviewed_at DATETIME NULL"),
    ]
    with engine.begin() as conn:
        for table, col, ddl in alter_specs:
            exists = conn.execute(
                text(
                    "SELECT COUNT(*) FROM information_schema.COLUMNS "
                    "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = :tbl AND COLUMN_NAME = :col"
                ),
                {"tbl": table, "col": col},
            ).scalar()
            if not exists:
                conn.execute(text(ddl))

        # Widen enum-like VARCHAR columns for Managed Marketplace status names
        for modify_sql in (
            "ALTER TABLE applications MODIFY COLUMN status VARCHAR(32) NOT NULL DEFAULT 'submitted'",
            "ALTER TABLE employers MODIFY COLUMN verification_status VARCHAR(32) NOT NULL DEFAULT 'unverified'",
            "ALTER TABLE employers MODIFY COLUMN verification_note VARCHAR(500) NULL",
        ):
            conn.execute(text(modify_sql))

        # Update MySQL CHECK constraints so new Admin-mediated statuses are accepted
        check_updates = [
            (
                "applications",
                "ck_app_status",
                "ALTER TABLE applications ADD CONSTRAINT ck_app_status CHECK ("
                "status IN ('applied', 'submitted', 'under_admin_review', 'shortlisted_by_admin', "
                "'not_shortlisted_by_admin', 'forwarded_to_employer', 'shortlisted', "
                "'employer_approved', 'employer_rejected', 'rejected', 'assigned', 'completed'))",
            ),
            (
                "employers",
                "ck_employer_verification",
                "ALTER TABLE employers ADD CONSTRAINT ck_employer_verification CHECK ("
                "verification_status IN ('unverified', 'pending_review', 'additional_info_required', "
                "'verified', 'demo_verified', 'rejected', 'suspended'))",
            ),
        ]
        for table, cname, add_sql in check_updates:
            has_ck = conn.execute(
                text(
                    "SELECT COUNT(*) FROM information_schema.TABLE_CONSTRAINTS "
                    "WHERE CONSTRAINT_SCHEMA = DATABASE() AND TABLE_NAME = :tbl "
                    "AND CONSTRAINT_NAME = :cname AND CONSTRAINT_TYPE = 'CHECK'"
                ),
                {"tbl": table, "cname": cname},
            ).scalar()
            if has_ck:
                conn.execute(text(f"ALTER TABLE {table} DROP CHECK {cname}"))
            conn.execute(text(add_sql))


def seed_database(reset: bool = False) -> None:
    engine = get_engine()
    # Ensure tables exist if Alembic has not been run yet in local quick-start.
    Base.metadata.create_all(bind=engine)
    _ensure_auth_columns(engine)
    session_factory = get_session_factory()

    with session_factory() as db:
        if reset:
            _reset_tables(db)
        elif db.query(User).filter(
            User.email.in_([
                "aarav@demo.stgighouse.local",
                "priya@demo.stgighouse.local",
                "campusclub@demo.stgighouse.local",
                "greenleaf@demo.stgighouse.local",
                "quickearn@demo.stgighouse.local",
                "admin@demo.stgighouse.local",
            ])
        ).first():
            print("Demo accounts already exist. Skipping seed.")
            return

        # 1. Skills
        skill_map: dict[str, Skill] = {}
        for name, norm, cat, synonyms in SKILLS_SEED:
            s = Skill(name=name, normalized_name=norm, category=cat, synonyms_json=synonyms)
            db.add(s)
            db.flush()
            skill_map[norm] = s

        # 2. Users (Students, Employers, Admin) — hashed demo passwords (scrypt)
        demo_pw_hash = hash_password("GigHouse@123")
        u_aarav = User(
            full_name="Aarav Sharma",
            email="aarav@demo.stgighouse.local",
            role="student",
            password_hash=demo_pw_hash,
            is_active=True,
            email_verified=True,
            is_demo=True,
        )
        u_priya = User(
            full_name="Priya Nair",
            email="priya@demo.stgighouse.local",
            role="student",
            password_hash=demo_pw_hash,
            is_active=True,
            email_verified=True,
            is_demo=True,
        )
        u_campus = User(
            full_name="Rohan Verma (CampusClub)",
            email="campusclub@demo.stgighouse.local",
            role="employer",
            password_hash=demo_pw_hash,
            is_active=True,
            email_verified=True,
            is_demo=True,
        )
        u_cafe = User(
            full_name="Meera Joshi (GreenLeaf)",
            email="greenleaf@demo.stgighouse.local",
            role="employer",
            password_hash=demo_pw_hash,
            is_active=True,
            email_verified=True,
            is_demo=True,
        )
        u_quick = User(
            full_name="QuickEarn Listing Demo",
            email="quickearn@demo.stgighouse.local",
            role="employer",
            password_hash=demo_pw_hash,
            is_active=True,
            email_verified=True,
            is_demo=True,
        )
        u_admin = User(
            full_name="Trust Moderator (Demo)",
            email="admin@demo.stgighouse.local",
            role="admin",
            password_hash=demo_pw_hash,
            is_active=True,
            email_verified=True,
            is_demo=True,
        )
        db.add_all([u_aarav, u_priya, u_campus, u_cafe, u_quick, u_admin])
        db.flush()

        # 3. Student Profiles
        s_aarav = StudentProfile(
            user_id=u_aarav.id,
            academic_year="1st Year",
            branch="B.Tech CSE",
            bio=(
                "First-year engineering student eager to earn my first ₹500 through "
                "beginner-friendly Canva poster design and Excel spreadsheet tasks."
            ),
            experience_level="beginner",
            availability_hours_per_week=6,
            preferred_schedule="Evenings & weekends",
            interests_json=["Design", "Data", "Social Media"],
            earning_goal_inr=Decimal("500.00"),
        )
        s_priya = StudentProfile(
            user_id=u_priya.id,
            academic_year="3rd Year",
            branch="B.Tech IT",
            bio=(
                "Third-year student experienced with Python automation, React dashboards, "
                "SQL queries, and clear technical copywriting."
            ),
            experience_level="intermediate",
            availability_hours_per_week=12,
            preferred_schedule="Weekdays after 5 PM",
            interests_json=["Tech", "Data", "Content"],
            earning_goal_inr=Decimal("2000.00"),
        )
        db.add_all([s_aarav, s_priya])
        db.flush()

        # Skills & Projects
        db.add_all(
            [
                StudentSkill(
                    student_id=s_aarav.id,
                    skill_id=skill_map["canva"].id,
                    proficiency="beginner",
                    source="self_reported",
                ),
                StudentSkill(
                    student_id=s_aarav.id,
                    skill_id=skill_map["microsoft excel"].id,
                    proficiency="beginner",
                    source="self_reported",
                ),
                StudentSkill(
                    student_id=s_priya.id,
                    skill_id=skill_map["python"].id,
                    proficiency="intermediate",
                    source="assessed",
                ),
                StudentSkill(
                    student_id=s_priya.id,
                    skill_id=skill_map["react"].id,
                    proficiency="intermediate",
                    source="self_reported",
                ),
                StudentSkill(
                    student_id=s_priya.id,
                    skill_id=skill_map["sql"].id,
                    proficiency="intermediate",
                    source="self_reported",
                ),
                StudentSkill(
                    student_id=s_priya.id,
                    skill_id=skill_map["copywriting"].id,
                    proficiency="beginner",
                    source="self_reported",
                ),
                StudentProject(
                    student_id=s_aarav.id,
                    title="Orientation Club Welcome Poster",
                    description=(
                        "Designed 3 vertical Instagram posters in Canva for our college "
                        "fresher orientation using club brand colors."
                    ),
                    skills_used_json=["Canva", "Graphic Design"],
                    project_url="https://example.com/aarav-orientation-poster",
                ),
                StudentProject(
                    student_id=s_priya.id,
                    title="Hostel Expense Tracker Web App",
                    description=(
                        "Built a small React and Python tracker to split monthly hostel "
                        "expenses and export summaries to Excel."
                    ),
                    skills_used_json=["React", "Python", "SQL"],
                    project_url="https://example.com/priya-expense-tracker",
                ),
            ]
        )

        # 4. Employers (Simulated Demo Verification)
        emp_campus = Employer(
            user_id=u_campus.id,
            organization_name="CampusClub Media",
            organization_type="Campus Organization",
            description="Student-run campus events & media team posting fixed-scope micro-gigs.",
            contact_info_present=True,
            verification_status="demo_verified",
            verification_note="Simulated demo verification badge for hackathon showcase.",
            is_simulated=True,
        )
        emp_cafe = Employer(
            user_id=u_cafe.id,
            organization_name="GreenLeaf Campus Cafe",
            organization_type="Local Business",
            description="Neighborhood cafe near campus needing simple menu and sheet updates.",
            contact_info_present=True,
            verification_status="pending_review",
            verification_note="Simulated pending verification state.",
            is_simulated=True,
        )
        emp_quick = Employer(
            user_id=u_quick.id,
            organization_name="QuickEarn Hub (Demo Risk Sample)",
            organization_type="External Listing",
            description="",
            contact_info_present=False,
            verification_status="unverified",
            verification_note="Intentional demo sample to demonstrate Trust & Risk Indicators.",
            is_simulated=True,
        )
        db.add_all([emp_campus, emp_cafe, emp_quick])
        db.flush()

        # 5. Gigs
        gig_defs = [
            {
                "employer": emp_campus,
                "title": "Event Poster Micro-Gig",
                "category": "Design",
                "description": (
                    "Design 1 vertical Instagram event poster using Canva for our upcoming "
                    "weekend coding meetup. Brand palette and copy bullets will be provided."
                ),
                "deliverables": "1 exported PNG (1080x1350) + editable Canva share link",
                "budget_inr": 500,
                "duration_days": 3,
                "required_hours_per_week": 4,
                "required_experience": "beginner",
                "is_beginner_friendly": True,
                "skills": [("canva", "beginner", True), ("copywriting", "beginner", False)],
            },
            {
                "employer": emp_cafe,
                "title": "Weekly Expense Sheet Cleanup",
                "category": "Data",
                "description": (
                    "Organize 120 rows of cafe supply expenses into a clean Microsoft Excel "
                    "sheet with basic SUM totals and category labels."
                ),
                "deliverables": "1 formatted .xlsx workbook with summary tab",
                "budget_inr": 400,
                "duration_days": 2,
                "required_hours_per_week": 3,
                "required_experience": "beginner",
                "is_beginner_friendly": True,
                "skills": [("microsoft excel", "beginner", True), ("data entry", "beginner", False)],
            },
            {
                "employer": emp_campus,
                "title": "Club Pitch Deck Redesign (5 Slides)",
                "category": "Design",
                "description": (
                    "Refresh 5 existing sponsorship slides with crisp layout, consistent fonts, "
                    "and clean Canva visual hierarchy."
                ),
                "deliverables": "5-slide Canva or PDF presentation deck",
                "budget_inr": 650,
                "duration_days": 4,
                "required_hours_per_week": 5,
                "required_experience": "beginner",
                "is_beginner_friendly": True,
                "skills": [
                    ("canva", "beginner", True),
                    ("presentation design", "beginner", True),
                ],
            },
            {
                "employer": emp_campus,
                "title": "Short Instagram Reel Captions & Hooks",
                "category": "Content",
                "description": (
                    "Write 10 energetic short captions and opening hooks for upcoming campus "
                    "club reels aimed at first-year students."
                ),
                "deliverables": "1 Google Doc/Sheet with 10 captions + hashtag sets",
                "budget_inr": 350,
                "duration_days": 2,
                "required_hours_per_week": 3,
                "required_experience": "beginner",
                "is_beginner_friendly": True,
                "skills": [("copywriting", "beginner", True)],
            },
            {
                "employer": emp_cafe,
                "title": "Menu QR Landing Page (HTML/CSS)",
                "category": "Tech",
                "description": (
                    "Create a clean single-page mobile menu layout using HTML and CSS so "
                    "students can scan a table QR code."
                ),
                "deliverables": "Responsive index.html + styles.css zipped",
                "budget_inr": 900,
                "duration_days": 5,
                "required_hours_per_week": 6,
                "required_experience": "beginner",
                "is_beginner_friendly": True,
                "skills": [("html", "beginner", True), ("css", "beginner", True)],
            },
            {
                "employer": emp_campus,
                "title": "Python CSV Attendance Parser",
                "category": "Tech",
                "description": (
                    "Write a small Python script to merge 4 event CSV attendance exports "
                    "and output unique participants per department."
                ),
                "deliverables": "parser.py script + sample summary CSV + README",
                "budget_inr": 1200,
                "duration_days": 5,
                "required_hours_per_week": 8,
                "required_experience": "intermediate",
                "is_beginner_friendly": False,
                "skills": [("python", "intermediate", True), ("spreadsheets", "beginner", False)],
            },
            {
                "employer": emp_campus,
                "title": "React Event Registration Filter Widget",
                "category": "Tech",
                "description": (
                    "Build a searchable, filterable event card grid component in React "
                    "consuming a provided JSON array."
                ),
                "deliverables": "Clean TypeScript React component + usage note",
                "budget_inr": 1500,
                "duration_days": 6,
                "required_hours_per_week": 10,
                "required_experience": "intermediate",
                "is_beginner_friendly": False,
                "skills": [
                    ("react", "intermediate", True),
                    ("javascript", "intermediate", True),
                ],
            },
            {
                "employer": emp_cafe,
                "title": "Inventory SQL Query Report",
                "category": "Data",
                "description": (
                    "Write 5 MySQL aggregation queries to summarize monthly beverage stock "
                    "and flag low-inventory items."
                ),
                "deliverables": "queries.sql file + expected output screenshot",
                "budget_inr": 1100,
                "duration_days": 4,
                "required_hours_per_week": 6,
                "required_experience": "intermediate",
                "is_beginner_friendly": False,
                "skills": [("sql", "intermediate", True)],
            },
            {
                "employer": emp_campus,
                "title": "30-Second Fest Teaser Reel Edit",
                "category": "Media",
                "description": (
                    "Cut provided campus clips into a tight 30-second vertical teaser reel "
                    "with clean transitions and readable captions."
                ),
                "deliverables": "1 MP4 (1080x1920, 30s)",
                "budget_inr": 800,
                "duration_days": 4,
                "required_hours_per_week": 5,
                "required_experience": "beginner",
                "is_beginner_friendly": True,
                "skills": [("video editing", "beginner", True), ("canva", "beginner", False)],
            },
            {
                "employer": emp_quick,
                "title": "Easy Daily Typing — Quick Cash Sample (Demo Risk)",
                "category": "Data",
                "description": (
                    "Simple copy-paste typing task! Pay ₹200 registration fee before starting "
                    "to unlock unlimited high-paying tasks."
                ),
                "deliverables": "Daily typing sheets submitted via external chat",
                "budget_inr": 5000,
                "duration_days": 1,
                "required_hours_per_week": 4,
                "required_experience": "beginner",
                "is_beginner_friendly": True,
                "skills": [("data entry", "beginner", True)],
            },
        ]

        created_gigs: list[Gig] = []
        for gd in gig_defs:
            emp: Employer = gd["employer"]
            risk_level, indicators = evaluate_gig_risk(
                title=gd["title"],
                description=gd["description"],
                deliverables=gd["deliverables"],
                budget_inr=gd["budget_inr"],
                duration_days=gd["duration_days"],
                required_hours_per_week=gd["required_hours_per_week"],
                employer_description=emp.description,
                contact_info_present=emp.contact_info_present,
                verification_status=emp.verification_status,
            )
            gig = Gig(
                employer_id=emp.id,
                title=gd["title"],
                category=gd["category"],
                description=gd["description"],
                deliverables=gd["deliverables"],
                budget_inr=Decimal(str(gd["budget_inr"])),
                duration_days=gd["duration_days"],
                required_hours_per_week=gd["required_hours_per_week"],
                required_experience=gd["required_experience"],
                is_beginner_friendly=gd["is_beginner_friendly"],
                status="active",
                review_status="under_review" if risk_level == "high" else "active",
                lifecycle_status="under_admin_review" if risk_level == "high" else "published",
                risk_level=risk_level,
                risk_indicators_json=indicators,
                is_simulated=True,
            )
            db.add(gig)
            db.flush()
            for norm_key, min_prof, mandatory in gd["skills"]:
                db.add(
                    GigRequiredSkill(
                        gig_id=gig.id,
                        skill_id=skill_map[norm_key].id,
                        min_proficiency=min_prof,
                        is_mandatory=mandatory,
                    )
                )
            created_gigs.append(gig)

        # 6. Seed 1 demo report on the intentional risk sample gig
        risk_gig = created_gigs[-1]
        db.add(
            GigReport(
                gig_id=risk_gig.id,
                reporter_user_id=u_priya.id,
                reason="upfront_fee",
                details="Mentions paying a ₹200 registration fee before starting.",
                status="open",
            )
        )

        # 7. Proof-of-Skill Microtasks (P1)
        db.add_all(
            [
                SkillProofAssessment(
                    skill_id=skill_map["canva"].id,
                    title="Canva Design Basics",
                    description="Quick 4-question practical check on layout, dimensions, and export.",
                    questions_json=[
                        {
                            "id": "q1",
                            "prompt": "Which aspect ratio fits a standard vertical Instagram feed poster best?",
                            "options": ["4:5 (1080x1350)", "16:9 (1920x1080)", "3:1 banner", "21:9 cinema"],
                        },
                        {
                            "id": "q2",
                            "prompt": "Which format preserves crisp text for a digital event poster PNG?",
                            "options": ["PNG", "BMP", "WAV", "CSV"],
                        },
                        {
                            "id": "q3",
                            "prompt": "What is the best practice for poster readability?",
                            "options": [
                                "Strong text-to-background contrast & visual hierarchy",
                                "Use 7+ decorative fonts",
                                "Shrink headings below body text",
                                "Fill every corner with paragraphs",
                            ],
                        },
                        {
                            "id": "q4",
                            "prompt": "To let an employer edit text later in Canva, what should you share?",
                            "options": [
                                "An editable Canva template/share link",
                                "A screenshot of the editor",
                                "Your personal account password",
                                "A text file only",
                            ],
                        },
                    ],
                    answer_key_json={
                        "q1": "4:5 (1080x1350)",
                        "q2": "PNG",
                        "q3": "Strong text-to-background contrast & visual hierarchy",
                        "q4": "An editable Canva template/share link",
                    },
                    pass_threshold_pct=Decimal("70.00"),
                    duration_minutes=2,
                    is_active=True,
                ),
                SkillProofAssessment(
                    skill_id=skill_map["microsoft excel"].id,
                    title="Excel Formulas Starter Check",
                    description="3 practical questions on summarizing expense spreadsheets.",
                    questions_json=[
                        {
                            "id": "q1",
                            "prompt": "Which formula adds values in cells B2 through B20?",
                            "options": ["=SUM(B2:B20)", "=ADD(B2,B20)", "=COUNT(B2:B20)", "=JOIN(B2:B20)"],
                        },
                        {
                            "id": "q2",
                            "prompt": "Which formula counts non-empty text or number cells in a range?",
                            "options": ["=COUNTA(A2:A50)", "=SUM(A2:A50)", "=AVG(A2:A50)", "=MIN(A2:A50)"],
                        },
                        {
                            "id": "q3",
                            "prompt": "Which formula returns the arithmetic mean of C2:C10?",
                            "options": ["=AVERAGE(C2:C10)", "=MEDIAN(C2:C10)", "=SUM(C2:C10)", "=TRIM(C2:C10)"],
                        },
                    ],
                    answer_key_json={
                        "q1": "=SUM(B2:B20)",
                        "q2": "=COUNTA(A2:A50)",
                        "q3": "=AVERAGE(C2:C10)",
                    },
                    pass_threshold_pct=Decimal("70.00"),
                    duration_minutes=2,
                    is_active=True,
                ),
                SkillProofAssessment(
                    skill_id=skill_map["python"].id,
                    title="Python Fundamentals Microtask",
                    description="3 concise checks on lists, dicts, and safe CSV parsing.",
                    questions_json=[
                        {
                            "id": "q1",
                            "prompt": "Which built-in module reads CSV rows as dictionaries cleanly?",
                            "options": ["csv (DictReader)", "math", "random", "pickle"],
                        },
                        {
                            "id": "q2",
                            "prompt": "What does set(['a', 'b', 'a']) produce?",
                            "options": ["{'a', 'b'}", "['a', 'b', 'a']", "('a', 'b')", "3"],
                        },
                        {
                            "id": "q3",
                            "prompt": "Why use `with open(...) as f:`?",
                            "options": [
                                "Automatically closes the file handle safely",
                                "Encrypts the file on disk",
                                "Compiles Python to C",
                                "Skips syntax checking",
                            ],
                        },
                    ],
                    answer_key_json={
                        "q1": "csv (DictReader)",
                        "q2": "{'a', 'b'}",
                        "q3": "Automatically closes the file handle safely",
                    },
                    pass_threshold_pct=Decimal("70.00"),
                    duration_minutes=2,
                    is_active=True,
                ),
            ]
        )

        # 8. Seed initial audit log entry
        record_audit_log(
            db,
            actor_user_id=u_admin.id,
            actor_role="system",
            entity_type="gig",
            entity_id=risk_gig.id,
            action="seed_trust_flagged_demo",
            previous_state="active",
            new_state="under_review",
            note="Demo listing seeded to showcase Trust & Fraud-Risk Indicators.",
        )

        db.commit()
        print("Seeded st.GigHouse demo data successfully.")
        print("  Beginner Student: Aarav Sharma (₹0 / ₹500 — ready for live E2E demo)")
        print("  Experienced Student: Priya Nair")
        print("  Employer: CampusClub Media (Demo Verified) — ₹500 Event Poster Micro-Gig")
        print("  Admin: Trust Moderator (Demo)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed st.GigHouse MySQL demo database.")
    parser.add_argument("--reset", action="store_true", help="Clear and re-seed all demo tables.")
    parser.add_argument(
        "--sync-schema",
        action="store_true",
        help="Apply new columns, column widths, and CHECK constraints WITHOUT deleting data.",
    )
    args = parser.parse_args()
    if args.sync_schema:
        eng = get_engine()
        Base.metadata.create_all(bind=eng)
        _ensure_auth_columns(eng)
        print("Schema synced non-destructively (existing gigs/users/applications preserved).")
    else:
        seed_database(reset=args.reset)
