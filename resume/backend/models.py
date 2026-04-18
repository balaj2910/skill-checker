from datetime import UTC, datetime

from extensions import db


def _utc_now():
    return datetime.now(UTC)


class Job(db.Model):
    __tablename__ = "jobs"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text)
    required_skills = db.Column(db.JSON, nullable=False)
    created_at = db.Column(db.DateTime, default=_utc_now)
    updated_at = db.Column(db.DateTime, default=_utc_now, onupdate=_utc_now)


class Candidate(db.Model):
    __tablename__ = "candidates"

    id = db.Column(db.Integer, primary_key=True)
    display_name = db.Column(db.String(255))
    original_filename = db.Column(db.String(512), nullable=False)
    stored_filename = db.Column(db.String(512), nullable=False)
    raw_text = db.Column(db.Text)
    extracted_skills = db.Column(db.JSON)
    created_at = db.Column(db.DateTime, default=_utc_now)
