import io
import sys
from pathlib import Path

from docx import Document

BACKEND = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND))


def test_upload_and_recommendations(client):
    buf = io.BytesIO()
    doc = Document()
    doc.add_paragraph("Skills: Python, SQL, Docker, Linux")
    doc.add_paragraph("Worked on REST APIs using Flask.")
    doc.save(buf)
    buf.seek(0)
    data = {
        "file": (buf, "sample.docx"),
        "display_name": "Test User",
    }
    res = client.post(
        "/api/upload",
        data=data,
        content_type="multipart/form-data",
    )
    assert res.status_code == 200
    payload = res.get_json()
    assert payload["candidate"]["display_name"] == "Test User"
    assert "Python" in (payload["candidate"]["extracted_skills"] or [])
    assert len(payload["top_matches"]) <= 3
    assert "match_percentage" in payload["top_matches"][0]


def test_jobs_list(client):
    r = client.get("/api/jobs")
    assert r.status_code == 200
    jobs = r.get_json()["jobs"]
    assert len(jobs) >= 1
