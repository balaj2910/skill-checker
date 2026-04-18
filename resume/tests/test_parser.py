import sys
from pathlib import Path

from docx import Document

BACKEND = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND))

from parser.resume_parser import parse_resume_file  # noqa: E402
from parser.skill_extractor import extract_skills_from_text, merge_lexicon_with_job_skills  # noqa: E402


def test_parse_docx_extracts_text(tmp_path):
    p = tmp_path / "cv.docx"
    doc = Document()
    doc.add_heading("Balaji", 0)
    doc.add_paragraph("Technical Skills")
    doc.add_paragraph("Java, SQL, Spring Boot, REST APIs")
    doc.add_paragraph("Experience")
    doc.add_paragraph("Built APIs with Java.")
    doc.save(p)
    data = parse_resume_file(p)
    assert "Balaji" in data["raw_text"]
    assert "Java" in data["combined_for_skills"]


def test_skill_extraction_lexicon():
    text = "Experienced with Java, SQL, and Spring Boot. Familiar with REST APIs."
    lex = merge_lexicon_with_job_skills(["Spring"])
    skills = extract_skills_from_text(text, lexicon=lex)
    lowered = {s.lower() for s in skills}
    assert "java" in lowered
    assert "sql" in lowered
    assert "spring boot" in lowered or "spring" in lowered
