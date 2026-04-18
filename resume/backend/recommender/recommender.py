"""Top job recommendations, skill gaps, and scikit-learn auxiliary ranking."""

from __future__ import annotations

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from matcher.job_matcher import compute_match


def sklearn_aux_score(resume_blob: str, job_blob: str) -> float:
    """Cosine similarity between resume and job text blobs (tie-break / enrichment)."""
    if not resume_blob.strip() or not job_blob.strip():
        return 0.0
    vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), max_features=4000)
    try:
        m = vec.fit_transform([resume_blob, job_blob])
        sim = cosine_similarity(m[0:1], m[1:2])[0][0]
        return float(round(sim, 4))
    except ValueError:
        return 0.0


def build_recommendation_payload(
    resume_skills: list[str],
    resume_text: str,
    jobs: list[dict],
    top_n: int = 3,
) -> dict:
    """
    jobs: list of {id, title, description, required_skills}
    """
    scored: list[dict] = []
    for job in jobs:
        req = job.get("required_skills") or []
        m = compute_match(resume_skills, list(req))
        job_blob = " ".join(
            filter(
                None,
                [
                    job.get("title") or "",
                    job.get("description") or "",
                    " ".join(str(s) for s in req),
                ],
            )
        )
        aux = sklearn_aux_score(resume_text or "", job_blob)
        scored.append(
            {
                "job_id": job["id"],
                "title": job["title"],
                "match_percentage": m["match_percentage"],
                "matched_skills": m["matched_skills"],
                "missing_skills": m["missing_skills"],
                "aux_similarity": aux,
            }
        )

    scored.sort(
        key=lambda x: (-x["match_percentage"], -x["aux_similarity"], x["title"].lower()),
    )
    top = scored[:top_n]

    # Aggregate missing skills from best match for actionable tip
    primary_missing = top[0]["missing_skills"] if top else []
    tip = ""
    if primary_missing:
        tip = f"Learn {primary_missing[0]} to improve your strongest remaining gap."

    return {
        "top_matches": top,
        "missing_skills_highlight": primary_missing,
        "recommendation_tip": tip,
    }
