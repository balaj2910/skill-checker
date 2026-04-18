"""Job vs resume skill matching: Match % = (matched / total required) * 100."""

from __future__ import annotations


def normalize_skill(skill: str) -> str:
    return " ".join(skill.lower().split())


def compute_match(resume_skills: list[str], required_skills: list[str]) -> dict:
    """
    Compare extracted resume skills to job required skills (case-insensitive).
    Returns match_percentage, matched_skills, missing_skills.
    """
    req = [s for s in required_skills if s and str(s).strip()]
    if not req:
        return {
            "match_percentage": 0.0,
            "matched_skills": [],
            "missing_skills": [],
        }

    resume_norm = {normalize_skill(s): s for s in resume_skills}
    matched: list[str] = []
    missing: list[str] = []

    for r in req:
        key = normalize_skill(str(r))
        if key in resume_norm:
            matched.append(str(r))
        else:
            missing.append(str(r))

    pct = round((len(matched) / len(req)) * 100, 2)
    return {
        "match_percentage": pct,
        "matched_skills": matched,
        "missing_skills": missing,
    }
