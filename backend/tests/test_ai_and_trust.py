"""Phase 5 automated tests for AI Hybrid Matching & Trust/Fraud-Risk Rules."""

from app.ai.matcher import GigMatchInput, HybridGigMatcher, SkillItem, StudentMatchInput
from app.ai.semantic import TfidfKeywordScorer
from app.ai.synonyms import normalize_skill_name
from app.trust.rules import evaluate_gig_risk


def _make_matcher() -> HybridGigMatcher:
    # Uses isolated diagnostic baseline scorer for fast offline unit determinism.
    # Primary production scorer is SentenceTransformerScorer(all-MiniLM-L6-v2).
    return HybridGigMatcher(
        semantic_scorer=TfidfKeywordScorer(),
        weights={
            "skill_coverage": 0.40,
            "semantic_relevance": 0.30,
            "availability_compatibility": 0.15,
            "experience_compatibility": 0.15,
        },
    )


def _beginner_student() -> StudentMatchInput:
    return StudentMatchInput(
        student_id=1,
        academic_year="1st Year",
        branch="B.Tech CSE",
        bio="Beginner student interested in Canva poster design and Excel sheets.",
        experience_level="beginner",
        availability_hours_per_week=6,
        interests=["Design", "Data"],
        skills=[
            SkillItem(name="Canva Design", proficiency="beginner", source="self_reported"),
            SkillItem(name="Excel", proficiency="beginner", source="self_reported"),
        ],
        projects=["Orientation Club Poster: Designed Instagram event posters in Canva."],
    )


def _poster_gig() -> GigMatchInput:
    return GigMatchInput(
        gig_id=1,
        title="Event Poster Micro-Gig",
        category="Design",
        description="Design 1 vertical Instagram event poster using Canva for a campus meetup.",
        deliverables="1 PNG + editable Canva share link",
        required_experience="beginner",
        required_hours_per_week=4,
        is_beginner_friendly=True,
        required_skills=[
            SkillItem(name="Canva", proficiency="beginner", is_mandatory=True),
            SkillItem(name="Copywriting", proficiency="beginner", is_mandatory=False),
        ],
    )


def _sql_gig() -> GigMatchInput:
    return GigMatchInput(
        gig_id=2,
        title="Inventory SQL Query Report",
        category="Data",
        description="Write 5 MySQL aggregation queries for beverage inventory.",
        deliverables="queries.sql file",
        required_experience="advanced",
        required_hours_per_week=15,
        is_beginner_friendly=False,
        required_skills=[SkillItem(name="SQL", proficiency="advanced", is_mandatory=True)],
    )


def test_synonym_normalization():
    assert normalize_skill_name("Canva Design") == "canva"
    assert normalize_skill_name("JS") == "javascript"
    assert normalize_skill_name("py") == "python"
    assert normalize_skill_name("excel") == "microsoft excel"


def test_match_score_bounds_determinism_and_ranking():
    matcher = _make_matcher()
    student = _beginner_student()
    poster = _poster_gig()
    sql = _sql_gig()

    r1 = matcher.score_pair(student, poster)
    r2 = matcher.score_pair(student, poster)

    assert 0.0 <= r1.overall_score <= 100.0
    for val in r1.components.values():
        assert 0.0 <= val <= 100.0
    assert r1.overall_score == r2.overall_score
    assert r1.components == r2.components
    assert "Canva" in r1.matched_skills
    assert "Copywriting" in r1.missing_skills
    assert "not represent hiring or selection probability" in r1.disclaimer

    ranked = matcher.rank_gigs(student, [sql, poster])
    assert ranked[0].gig_id == poster.gig_id
    assert ranked[0].overall_score > ranked[1].overall_score


def test_cold_start_empty_student_profile():
    matcher = _make_matcher()
    empty = StudentMatchInput(
        student_id=99,
        academic_year="1st Year",
        branch="",
        bio="",
        experience_level="beginner",
        availability_hours_per_week=0,
        interests=[],
        skills=[],
        projects=[],
    )
    res = matcher.score_pair(empty, _poster_gig())
    assert 0.0 <= res.overall_score <= 100.0
    assert res.components["semantic_relevance"] == 0.0
    assert res.components["availability_compatibility"] == 0.0
    assert res.cold_start_prompt is not None


def test_weights_validation_rejects_bad_sum():
    try:
        HybridGigMatcher(
            semantic_scorer=TfidfKeywordScorer(),
            weights={
                "skill_coverage": 0.50,
                "semantic_relevance": 0.50,
                "availability_compatibility": 0.15,
                "experience_compatibility": 0.15,
            },
        )
        raise AssertionError("Expected ValueError for weights not summing to 1.0")
    except ValueError:
        pass


def test_trust_rules_flag_upfront_fee_and_unsafe_payment():
    level, indicators = evaluate_gig_risk(
        title="Easy Typing Task",
        description="Pay ₹200 registration fee and share OTP to start.",
        deliverables="Daily sheets",
        budget_inr=5000,
        duration_days=1,
        required_hours_per_week=4,
        employer_description="",
        contact_info_present=False,
        verification_status="unverified",
    )
    assert level == "high"
    codes = {i["code"] for i in indicators}
    assert "upfront_fee" in codes
    assert "unsafe_payment_request" in codes
    assert "missing_employer_info" in codes
    assert "unverified_employer" in codes


def test_trust_rules_clear_for_valid_beginner_gig():
    level, indicators = evaluate_gig_risk(
        title="Event Poster Micro-Gig",
        description="Design 1 Instagram poster in Canva for campus meetup.",
        deliverables="1 PNG + Canva link",
        budget_inr=500,
        duration_days=3,
        required_hours_per_week=4,
        employer_description="Campus events organization.",
        contact_info_present=True,
        verification_status="demo_verified",
    )
    assert level == "low"
    assert indicators[0]["code"] == "baseline_clear"
