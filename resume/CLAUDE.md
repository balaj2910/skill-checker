# Resume AI System

Web app for resume screening and job recommendations: PDF/DOCX parsing, lexicon + NLTK (+ optional spaCy) skill extraction, deterministic match scores, top-3 roles with gaps, Flask API, and a responsive UI.

## Run locally

```bash
cd resume   # project root
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
python -m spacy download en_core_web_sm   # optional; improves phrase detection
python backend/app.py
```

Open `http://127.0.0.1:5000/`. Default DB is SQLite at `instance/resume_ai.db` if `DATABASE_URL` is unset. For MySQL, set `DATABASE_URL=mysql+pymysql://user:pass@host:3306/resume_ai` and apply `database/schema.sql`.

## Layout

- `backend/app.py` — Flask app, upload, recommendations, admin APIs
- `backend/parser/` — PDF/DOCX text extraction, skill extraction
- `backend/matcher/` — match percentage = matched required / total required × 100
- `backend/recommender/` — top-N roles, missing skills, scikit-learn TF-IDF tie-break
- `frontend/` — static UI (`/`, `/assets/*`)
- `tests/` — pytest unit/API tests

## API (summary)

- `POST /api/upload` — multipart `file` (PDF/DOCX), optional `display_name`
- `GET /api/candidates/<id>` — stored candidate + fresh recommendations
- `GET /api/jobs` — list roles
- `POST|PUT|DELETE /api/admin/jobs` — manage roles (`required_skills` JSON array)
- `GET /api/admin/candidates` — recent uploads with best match

## Tests

```bash
pytest -q
```

## Production notes

Set `SECRET_KEY`, restrict CORS origins, use a real MySQL instance, and put uploads on durable storage. Serve the app with gunicorn/waitress behind HTTPS.
