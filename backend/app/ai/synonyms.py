"""Canonical skill normalization and synonym alias mapping."""

import re

DEFAULT_SYNONYMS: dict[str, str] = {
    "js": "javascript",
    "ecmascript": "javascript",
    "ts": "typescript",
    "py": "python",
    "python3": "python",
    "python programming": "python",
    "excel": "microsoft excel",
    "ms excel": "microsoft excel",
    "google sheets": "spreadsheets",
    "spreadsheet": "spreadsheets",
    "canva design": "canva",
    "canva graphics": "canva",
    "poster design": "graphic design",
    "social media design": "graphic design",
    "ig reels": "video editing",
    "reels editing": "video editing",
    "content writing": "copywriting",
    "blog writing": "copywriting",
    "powerpoint": "presentation design",
    "ms powerpoint": "presentation design",
    "ppt": "presentation design",
    "slides": "presentation design",
    "reactjs": "react",
    "react.js": "react",
    "html5": "html",
    "css3": "css",
    "data cleaning": "data entry",
    "mysql": "sql",
    "postgres": "sql",
    "postgresql": "sql",
}

PROFICIENCY_RANK: dict[str, int] = {
    "beginner": 1,
    "intermediate": 2,
    "advanced": 3,
}


def normalize_skill_name(name: str, extra_synonyms: dict[str, str] | None = None) -> str:
    """Lowercase, strip punctuation noise, and map known aliases to canonical names."""
    cleaned = re.sub(r"\s+", " ", name.strip().lower())
    if extra_synonyms and cleaned in extra_synonyms:
        return extra_synonyms[cleaned]
    return DEFAULT_SYNONYMS.get(cleaned, cleaned)
