"""Skill extraction using lexicon matching, NLTK tokenization, optional spaCy PhraseMatcher."""

from __future__ import annotations

import re
# Curated technology / professional skills (extend via merge_lexicon_with_job_skills)
BASE_LEXICON: tuple[str, ...] = (
    "Spring Boot",
    "Spring",
    "REST APIs",
    "REST API",
    "REST",
    "GraphQL",
    "Microservices",
    "JavaScript",
    "TypeScript",
    "HTML",
    "CSS",
    "React",
    "Angular",
    "Vue.js",
    "Vue",
    "Node.js",
    "Node",
    "Express",
    "Django",
    "Flask",
    "FastAPI",
    "Python",
    "Java",
    "C++",
    "C#",
    "Go",
    "Ruby",
    "PHP",
    "Kotlin",
    "Swift",
    "SQL",
    "MySQL",
    "PostgreSQL",
    "MongoDB",
    "Redis",
    "Elasticsearch",
    "AWS",
    "Azure",
    "GCP",
    "Docker",
    "Kubernetes",
    "Linux",
    "CI/CD",
    "Git",
    "Jenkins",
    "Terraform",
    "Ansible",
    "Machine Learning",
    "Deep Learning",
    "NLP",
    "Data Analysis",
    "Statistics",
    "Power BI",
    "Tableau",
    "Excel",
    "Pandas",
    "NumPy",
    "Scikit-learn",
    "TensorFlow",
    "PyTorch",
    "Agile",
    "Scrum",
    "JIRA",
    "Unit Testing",
    "TDD",
)


def merge_lexicon_with_job_skills(job_skills: list[str]) -> list[str]:
    """Union BASE_LEXICON with skills referenced in jobs (longest phrases first)."""
    seen: set[str] = set()
    merged: list[str] = []
    for s in list(BASE_LEXICON) + list(job_skills):
        if not s or not str(s).strip():
            continue
        key = str(s).strip().lower()
        if key in seen:
            continue
        seen.add(key)
        merged.append(str(s).strip())
    return sorted(merged, key=lambda x: len(x), reverse=True)


def _display_by_lower(lexicon: list[str]) -> dict[str, str]:
    """First (longest-first) wins for each lowercase key."""
    out: dict[str, str] = {}
    for s in lexicon:
        k = s.lower()
        if k not in out:
            out[k] = s
    return out


def _phrase_pattern(phrase: str) -> re.Pattern:
    p = phrase.strip()
    escaped = re.escape(p.lower())
    if re.search(r"\s", p):
        return re.compile(escaped, re.IGNORECASE)
    if any(ch in p for ch in "+#."):
        return re.compile(rf"(?<!\w){re.escape(p)}(?!\w)", re.IGNORECASE)
    return re.compile(rf"(?<!\w){escaped}(?!\w)", re.IGNORECASE)


def _nltk_tokens(text: str) -> frozenset[str]:
    import nltk
    from nltk.tokenize import word_tokenize

    for pkg in ("punkt", "punkt_tab"):
        try:
            nltk.data.find(f"tokenizers/{pkg}")
        except LookupError:
            try:
                nltk.download(pkg, quiet=True)
            except Exception:
                pass

    tokens = word_tokenize(text.lower())
    return frozenset(t for t in tokens if any(c.isalnum() for c in t))


def _spacy_matches(text: str, lexicon: list[str], display: dict[str, str]) -> set[str]:
    try:
        import spacy
        from spacy.matcher import PhraseMatcher
    except Exception:
        return set()

    try:
        nlp = spacy.load("en_core_web_sm")
    except Exception:
        return set()

    sample = text if len(text) <= 500_000 else text[:500_000]
    doc = nlp(sample)
    matcher = PhraseMatcher(nlp.vocab, attr="LOWER")
    for i, phrase in enumerate(lexicon):
        matcher.add(f"sk_{i}", [nlp.make_doc(phrase.lower())])
    found: set[str] = set()
    for _, start, end in matcher(doc):
        span = doc[start:end].text.lower()
        if span in display:
            found.add(display[span])
    return found


def extract_skills_from_text(text: str, lexicon: list[str] | None = None) -> list[str]:
    """
    Detect skills via longest lexicon phrases first, NLTK single-token hints, optional spaCy.
    """
    if not text or not text.strip():
        return []

    skills_lex = lexicon if lexicon is not None else merge_lexicon_with_job_skills([])
    display = _display_by_lower(skills_lex)
    lowered_full = text.lower()
    found: set[str] = set()

    for phrase in skills_lex:
        pat = _phrase_pattern(phrase)
        if pat.search(lowered_full) or pat.search(text):
            key = phrase.lower()
            if key in display:
                found.add(display[key])

    tokens = _nltk_tokens(text)
    for phrase in skills_lex:
        if " " in phrase:
            continue
        if phrase.lower() in tokens and phrase.lower() in display:
            found.add(display[phrase.lower()])

    found.update(_spacy_matches(text, skills_lex, display))

    return sorted(found, key=lambda s: (-len(s), s.lower()))
