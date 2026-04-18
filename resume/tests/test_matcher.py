import sys
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND))

from matcher.job_matcher import compute_match  # noqa: E402


def test_match_percentage_formula():
    resume = ["Java", "SQL"]
    required = ["Java", "SQL", "Spring"]
    out = compute_match(resume, required)
    assert out["match_percentage"] == pytest.approx(66.67, rel=1e-3)
    assert set(out["matched_skills"]) == {"Java", "SQL"}
    assert out["missing_skills"] == ["Spring"]
    assert out["matched_skills"] == ["Java", "SQL"]


def test_case_insensitive_match():
    out = compute_match(["java", "sql"], ["Java", "SQL"])
    assert out["match_percentage"] == 100.0


def test_empty_required():
    out = compute_match(["Python"], [])
    assert out["match_percentage"] == 0.0
