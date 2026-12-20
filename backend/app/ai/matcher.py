"""Explainable hybrid gig-matching engine (0–100 profile-gig fit score)."""

from __future__ import annotations

from dataclasses import dataclass, field

from app.ai.semantic import SemanticScorer
from app.ai.synonyms import PROFICIENCY_RANK, normalize_skill_name

DEFAULT_WEIGHTS: dict[str, float] = {
    "skill_coverage": 0.40,
    "semantic_relevance": 0.30,
    "availability_compatibility": 0.15,
    "experience_compatibility": 0.15,
}

FIT_DISCLAIMER = (
    "Profile-gig fit score only. This does not represent hiring or selection probability."
)


@dataclass(frozen=True)
class SkillItem:
    name: str
    proficiency: str = "beginner"
    source: str = "self_reported"
    is_mandatory: bool = True
    synonyms: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class StudentMatchInput:
    student_id: int
    academic_year: str
    branch: str
    bio: str
    experience_level: str
    availability_hours_per_week: int
    interests: list[str]
    skills: list[SkillItem]
    projects: list[str]


@dataclass(frozen=True)
class GigMatchInput:
    gig_id: int
    title: str
    category: str
    description: str
    deliverables: str
    required_experience: str
    required_hours_per_week: int
    is_beginner_friendly: bool
    required_skills: list[SkillItem]


@dataclass(frozen=True)
class MatchExplanation:
    student_id: int
    gig_id: int
    model: str
    overall_score: float
    fit_label: str
    weights: dict[str, float]
    components: dict[str, float]
    matched_skills: list[str]
    missing_skills: list[str]
    insufficient_skills: list[str]
    explanation_bullets: list[str]
    cold_start_prompt: str | None
    disclaimer: str = FIT_DISCLAIMER


def _build_synonym_map(items: list[SkillItem]) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for item in items:
        canonical = normalize_skill_name(item.name)
        for alias in item.synonyms:
            mapping[alias.strip().lower()] = canonical
    return mapping


def _build_student_text(student: StudentMatchInput) -> str:
    parts: list[str] = []
    if student.branch or student.academic_year:
        parts.append(f"{student.branch} {student.academic_year} student.".strip())
    if student.bio.strip():
        parts.append(f"Bio: {student.bio.strip()}")
    if student.skills:
        skill_desc = ", ".join(f"{s.name} ({s.proficiency})" for s in student.skills)
        parts.append(f"Skills: {skill_desc}.")
    if student.interests:
        parts.append(f"Interests: {', '.join(student.interests)}.")
    if student.projects:
        parts.append(f"Projects: {' | '.join(student.projects)}.")
    return " ".join(parts).strip()


def _build_gig_text(gig: GigMatchInput) -> str:
    skill_desc = ", ".join(f"{s.name} ({s.proficiency})" for s in gig.required_skills)
    return (
        f"{gig.title}. Category: {gig.category}. Scope: {gig.description}. "
        f"Deliverables: {gig.deliverables}. Required skills: {skill_desc}."
    ).strip()


def _score_skill_coverage(
    student: StudentMatchInput,
    gig: GigMatchInput,
    extra_synonyms: dict[str, str],
) -> tuple[float, list[str], list[str], list[str]]:
    if not gig.required_skills:
        return 50.0, [], [], []

    student_map: dict[str, SkillItem] = {}
    for s in student.skills:
        key = normalize_skill_name(s.name, extra_synonyms)
        existing = student_map.get(key)
        if existing is None or PROFICIENCY_RANK.get(s.proficiency, 1) > PROFICIENCY_RANK.get(
            existing.proficiency, 1
        ):
            student_map[key] = s

    total_weight = 0.0
    earned_weight = 0.0
    matched: list[str] = []
    missing: list[str] = []
    insufficient: list[str] = []

    for req in gig.required_skills:
        key = normalize_skill_name(req.name, extra_synonyms)
        w = 1.0 if req.is_mandatory else 0.5
        total_weight += w
        st_skill = student_map.get(key)
        if st_skill is None:
            missing.append(req.name)
            continue
        req_rank = PROFICIENCY_RANK.get(req.proficiency, 1)
        st_rank = PROFICIENCY_RANK.get(st_skill.proficiency, 1)
        if st_rank >= req_rank:
            earned_weight += w
            matched.append(req.name)
        else:
            earned_weight += w * 0.6
            insufficient.append(f"{req.name} (have {st_skill.proficiency}, need {req.proficiency})")

    score = round(max(0.0, min(100.0, (earned_weight / total_weight) * 100.0)), 2)
    return score, matched, missing, insufficient


def _score_availability(student_hours: int, gig_hours: int) -> float:
    if student_hours <= 0:
        return 0.0
    if gig_hours <= 0 or student_hours >= gig_hours:
        return 100.0
    return round(max(0.0, min(100.0, (student_hours / gig_hours) * 100.0)), 2)


def _score_experience(student_level: str, gig_level: str, beginner_friendly: bool) -> float:
    st_rank = PROFICIENCY_RANK.get(student_level, 1)
    g_rank = PROFICIENCY_RANK.get(gig_level, 1)
    diff = st_rank - g_rank
    if diff == 0:
        return 100.0
    if diff == 1:
        return 90.0
    if diff > 1:
        return 80.0
    if diff == -1:
        return 65.0 if beginner_friendly else 50.0
    return 25.0


def _fit_label(score: float) -> str:
    if score >= 75.0:
        return "Strong Fit"
    if score >= 55.0:
        return "Good Fit"
    if score >= 35.0:
        return "Partial Fit"
    return "Low Fit — Skill Gaps"


class HybridGigMatcher:
    """Deterministic weighted recommender combining structured + semantic signals."""

    def __init__(
        self,
        semantic_scorer: SemanticScorer,
        weights: dict[str, float] | None = None,
    ) -> None:
        self.semantic_scorer = semantic_scorer
        self.weights = dict(weights or DEFAULT_WEIGHTS)
        weight_sum = sum(self.weights.values())
        if abs(weight_sum - 1.0) > 1e-6:
            raise ValueError(f"Matching weights must sum to 1.0 (got {weight_sum:.4f}).")

    def score_pair(self, student: StudentMatchInput, gig: GigMatchInput) -> MatchExplanation:
        extra_synonyms = _build_synonym_map(student.skills + gig.required_skills)
        skill_score, matched, missing, insufficient = _score_skill_coverage(
            student, gig, extra_synonyms
        )
        student_text = _build_student_text(student)
        gig_text = _build_gig_text(gig)
        semantic_score = (
            self.semantic_scorer.score(student_text, gig_text)
            if student.skills or student.bio.strip() or student.projects
            else 0.0
        )
        availability_score = _score_availability(
            student.availability_hours_per_week, gig.required_hours_per_week
        )
        experience_score = _score_experience(
            student.experience_level, gig.required_experience, gig.is_beginner_friendly
        )

        overall = (
            self.weights["skill_coverage"] * skill_score
            + self.weights["semantic_relevance"] * semantic_score
            + self.weights["availability_compatibility"] * availability_score
            + self.weights["experience_compatibility"] * experience_score
        )
        overall_clamped = round(max(0.0, min(100.0, overall)), 2)

        cold_start_prompt: str | None = None
        if not student.skills and not student.bio.strip():
            cold_start_prompt = (
                "Add at least 2 skills and a short bio in your Skill Passport "
                "to unlock more accurate recommendations."
            )

        bullets: list[str] = []
        total_req = len(gig.required_skills)
        if total_req > 0:
            bullets.append(
                f"Covers {len(matched)} of {total_req} required skill(s)"
                + (f" ({', '.join(matched)} matched)." if matched else ".")
            )
        if insufficient:
            bullets.append(f"Partial proficiency match: {', '.join(insufficient)}.")
        if missing:
            bullets.append(f"Missing skill(s) to explore: {', '.join(missing)}.")
        if semantic_score >= 60.0:
            bullets.append("Strong semantic alignment between your profile text and gig scope.")
        elif semantic_score > 0.0:
            bullets.append("Moderate semantic overlap with your current bio and projects.")
        else:
            bullets.append("Add bio or project details to improve semantic relevance.")

        if availability_score >= 100.0:
            bullets.append(
                f"Your {student.availability_hours_per_week} hrs/week meets the "
                f"{gig.required_hours_per_week} hrs/week target."
            )
        else:
            bullets.append(
                f"Availability gap: gig asks for {gig.required_hours_per_week} hrs/week "
                f"(you listed {student.availability_hours_per_week} hrs/week)."
            )

        return MatchExplanation(
            student_id=student.student_id,
            gig_id=gig.gig_id,
            model=self.semantic_scorer.model_name,
            overall_score=overall_clamped,
            fit_label=_fit_label(overall_clamped),
            weights=self.weights,
            components={
                "skill_coverage": skill_score,
                "semantic_relevance": semantic_score,
                "availability_compatibility": availability_score,
                "experience_compatibility": experience_score,
            },
            matched_skills=matched,
            missing_skills=missing,
            insufficient_skills=insufficient,
            explanation_bullets=bullets,
            cold_start_prompt=cold_start_prompt,
        )

    def rank_gigs(
        self, student: StudentMatchInput, gigs: list[GigMatchInput]
    ) -> list[MatchExplanation]:
        # Batch-encode all uncached profile/gig texts in a single forward pass when supported.
        warm = getattr(self.semantic_scorer, "warm_cache", None)
        if callable(warm) and (student.skills or student.bio.strip() or student.projects):
            warm([_build_student_text(student), *(_build_gig_text(g) for g in gigs)])
        results = [self.score_pair(student, g) for g in gigs]
        results.sort(key=lambda r: (-r.overall_score, r.gig_id))
        return results
