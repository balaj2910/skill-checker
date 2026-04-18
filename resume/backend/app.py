"""
Flask API: resume upload, NLP skill extraction, job matching, admin job CRUD.
Run from project root: python backend/app.py
"""

from __future__ import annotations

import os
import sys
import uuid
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

BACKEND_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_ROOT.parent
sys.path.insert(0, str(BACKEND_ROOT))

from config import Config  # noqa: E402
from extensions import db  # noqa: E402
from models import Candidate, Job  # noqa: E402
from parser.resume_parser import parse_resume_file  # noqa: E402
from parser.skill_extractor import extract_skills_from_text, merge_lexicon_with_job_skills  # noqa: E402
from recommender.recommender import build_recommendation_payload  # noqa: E402


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    db.init_app(app)

    frontend_dir = PROJECT_ROOT / "frontend"

    @app.get("/")
    def index_page():
        return send_from_directory(frontend_dir, "index.html")

    _allowed_assets = frozenset({"styles.css", "app.js"})

    @app.get("/assets/<path:filename>")
    def frontend_assets(filename):
        if filename not in _allowed_assets:
            return jsonify({"error": "Not found."}), 404
        return send_from_directory(frontend_dir, filename)

    def _jobs_payload():
        rows = Job.query.order_by(Job.title.asc()).all()
        return [
            {
                "id": j.id,
                "title": j.title,
                "description": j.description or "",
                "required_skills": list(j.required_skills or []),
            }
            for j in rows
        ]

    @app.post("/api/upload")
    def upload_resume():
        if "file" not in request.files:
            return jsonify({"error": "Missing file field 'file'."}), 400
        f = request.files["file"]
        if not f.filename:
            return jsonify({"error": "Empty filename."}), 400
        ext = Path(f.filename).suffix.lower()
        if ext not in app.config["ALLOWED_EXTENSIONS"]:
            return jsonify({"error": "Only PDF and DOCX are allowed."}), 400

        display_name = (request.form.get("display_name") or "").strip() or None
        stored = f"{uuid.uuid4().hex}{ext}"
        dest = Path(app.config["UPLOAD_FOLDER"]) / stored
        f.save(dest)

        try:
            parsed = parse_resume_file(dest)
            text = parsed["combined_for_skills"]
            job_skill_lists = [list(j.required_skills or []) for j in Job.query.all()]
            flat_job_skills = [s for sub in job_skill_lists for s in sub]
            lexicon = merge_lexicon_with_job_skills(flat_job_skills)
            skills = extract_skills_from_text(text, lexicon=lexicon)
        except Exception as exc:  # noqa: BLE001
            dest.unlink(missing_ok=True)
            return jsonify({"error": f"Failed to parse resume: {exc}"}), 400

        cand = Candidate(
            display_name=display_name,
            original_filename=f.filename,
            stored_filename=str(stored),
            raw_text=parsed["raw_text"],
            extracted_skills=skills,
        )
        db.session.add(cand)
        db.session.commit()

        jobs = _jobs_payload()
        rec = build_recommendation_payload(skills, parsed["raw_text"], jobs, top_n=3)

        return jsonify(
            {
                "candidate": {
                    "id": cand.id,
                    "display_name": cand.display_name,
                    "original_filename": cand.original_filename,
                    "extracted_skills": skills,
                },
                **rec,
            },
        )

    @app.get("/api/candidates/<int:candidate_id>")
    def get_candidate(candidate_id):
        cand = db.session.get(Candidate, candidate_id)
        if not cand:
            return jsonify({"error": "Candidate not found."}), 404
        skills = list(cand.extracted_skills or [])
        jobs = _jobs_payload()
        rec = build_recommendation_payload(skills, cand.raw_text or "", jobs, top_n=3)
        return jsonify(
            {
                "candidate": {
                    "id": cand.id,
                    "display_name": cand.display_name,
                    "original_filename": cand.original_filename,
                    "extracted_skills": skills,
                    "created_at": cand.created_at.isoformat() if cand.created_at else None,
                },
                **rec,
            },
        )

    @app.get("/api/jobs")
    def list_jobs():
        return jsonify({"jobs": _jobs_payload()})

    @app.post("/api/admin/jobs")
    def admin_create_job():
        data = request.get_json(force=True, silent=True) or {}
        title = (data.get("title") or "").strip()
        skills = data.get("required_skills")
        if not title:
            return jsonify({"error": "title is required."}), 400
        if not isinstance(skills, list) or not skills:
            return jsonify({"error": "required_skills must be a non-empty list."}), 400
        skills = [str(s).strip() for s in skills if str(s).strip()]
        job = Job(
            title=title,
            description=(data.get("description") or "").strip(),
            required_skills=skills,
        )
        db.session.add(job)
        db.session.commit()
        return jsonify({"job": {"id": job.id, "title": job.title}}), 201

    @app.put("/api/admin/jobs/<int:job_id>")
    def admin_update_job(job_id):
        job = db.session.get(Job, job_id)
        if not job:
            return jsonify({"error": "Job not found."}), 404
        data = request.get_json(force=True, silent=True) or {}
        if "title" in data:
            t = (data.get("title") or "").strip()
            if not t:
                return jsonify({"error": "title cannot be empty."}), 400
            job.title = t
        if "description" in data:
            job.description = (data.get("description") or "").strip()
        if "required_skills" in data:
            skills = data.get("required_skills")
            if not isinstance(skills, list) or not skills:
                return jsonify({"error": "required_skills must be a non-empty list."}), 400
            job.required_skills = [str(s).strip() for s in skills if str(s).strip()]
        db.session.commit()
        return jsonify({"ok": True})

    @app.delete("/api/admin/jobs/<int:job_id>")
    def admin_delete_job(job_id):
        job = db.session.get(Job, job_id)
        if not job:
            return jsonify({"error": "Job not found."}), 404
        db.session.delete(job)
        db.session.commit()
        return jsonify({"ok": True})

    @app.get("/api/admin/candidates")
    def admin_list_candidates():
        rows = Candidate.query.order_by(Candidate.created_at.desc()).limit(100).all()
        out = []
        for c in rows:
            skills = list(c.extracted_skills or [])
            jobs = _jobs_payload()
            best = build_recommendation_payload(skills, c.raw_text or "", jobs, top_n=1)
            top = best["top_matches"][0] if best["top_matches"] else None
            out.append(
                {
                    "id": c.id,
                    "display_name": c.display_name,
                    "original_filename": c.original_filename,
                    "created_at": c.created_at.isoformat() if c.created_at else None,
                    "extracted_skills": skills,
                    "best_match": top,
                },
            )
        return jsonify({"candidates": out})

    with app.app_context():
        db.create_all()
        if Job.query.count() == 0:
            defaults = [
                (
                    "Software Developer",
                    "Full-stack oriented developer role.",
                    ["Java", "SQL", "Spring", "REST APIs", "Git"],
                ),
                (
                    "Backend Developer",
                    "APIs and data services.",
                    ["Python", "SQL", "REST APIs", "Docker", "Linux"],
                ),
                (
                    "Data Analyst",
                    "Analytics and reporting.",
                    ["SQL", "Python", "Excel", "Statistics", "Power BI"],
                ),
                (
                    "DevOps Engineer",
                    "CI/CD and cloud infrastructure.",
                    ["Linux", "Docker", "Kubernetes", "AWS", "CI/CD"],
                ),
                (
                    "Frontend Developer",
                    "Web UI implementation.",
                    ["JavaScript", "HTML", "CSS", "React", "Git"],
                ),
            ]
            for title, desc, skills in defaults:
                db.session.add(
                    Job(title=title, description=desc, required_skills=skills),
                )
            db.session.commit()

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)
