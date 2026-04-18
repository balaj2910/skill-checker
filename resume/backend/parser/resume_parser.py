"""Extract plain text from PDF and DOCX resumes."""

from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from pypdf import PdfReader


def extract_text_from_pdf(path: str | Path) -> str:
    reader = PdfReader(str(path))
    parts: list[str] = []
    for page in reader.pages:
        t = page.extract_text() or ""
        parts.append(t)
    return "\n".join(parts)


def extract_text_from_docx(path: str | Path) -> str:
    doc = Document(str(path))
    return "\n".join(p.text for p in doc.paragraphs if p.text)


def extract_text_from_file(path: str | Path) -> str:
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return extract_text_from_pdf(path)
    if suffix == ".docx":
        return extract_text_from_docx(path)
    raise ValueError(f"Unsupported file type: {suffix}")


def _find_section_lines(text: str, header_pattern: str) -> str | None:
    """Return lines following a header like 'Skills' until next major section."""
    pattern = re.compile(
        rf"(?im)^\s*{header_pattern}\s*:?\s*$",
    )
    matches = list(pattern.finditer(text))
    if not matches:
        return None
    start = matches[0].end()
    next_header = re.compile(
        r"(?im)^\s*(experience|employment|work history|education|projects|summary|objective)\b",
    )
    m2 = next_header.search(text, pos=start)
    end = m2.start() if m2 else len(text)
    return text[start:end].strip()


def parse_resume_file(path: str | Path) -> dict:
    """
    Extract full text plus optional focused sections for NLP.
    """
    raw = extract_text_from_file(path)
    skills_block = _find_section_lines(
        raw,
        r"(technical\s+)?skills|core\s+competencies|technologies",
    )
    experience_block = _find_section_lines(raw, r"experience|employment|work history")
    education_block = _find_section_lines(raw, r"education|academic")
    focus = "\n".join(
        x for x in (skills_block, experience_block, education_block) if x
    )
    combined = raw if not focus else f"{focus}\n\n{raw}"
    return {
        "raw_text": raw,
        "combined_for_skills": combined,
    }
