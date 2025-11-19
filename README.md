# SDR English Practice Platform — Complete (Whisper + SQLite + Docker)

This complete project includes:
- Frontend (templates + static JS/CSS)
- Flask backend with:
  - Audio upload endpoint -> transcribe with OpenAI Whisper (if OPENAI_API_KEY set)
  - /api/score_text -> scoring (uses OpenAI GPT if key set, else simulated)
  - /api/summarize -> summarize text
  - /api/correct -> grammar correction
  - SQLite database for users and results (SQLAlchemy)
- Simple authentication (register/login) with SQLite (not production hardened)
- Dockerfile + docker-compose for easy deployment

## Quick start (local)

Prerequisites:
- Python 3.10+
- Git (optional)
- Docker (optional, if using docker-compose)

1. Clone / unzip project and open folder in VS Code.

2. Create venv and install:
```bash
python -m venv venv
source venv/bin/activate   # macOS/Linux
venv\Scripts\activate    # Windows
pip install -r requirements.txt
```

3. Create `.env` in project root with:
```
FLASK_APP=app.py
FLASK_ENV=development
SECRET_KEY=change-me
OPENAI_API_KEY=sk-...   # optional, for real AI features
DATABASE_URL=sqlite:///sdr_app.db
```

4. Initialize DB (first run):
```bash
flask run    # app will auto-create DB and tables
```

5. Run app:
```bash
flask run
# or with Docker:
docker-compose up --build
```

## Whisper / Audio transcription
- When `OPENAI_API_KEY` is set, uploaded audio (webm/wav) will be sent to OpenAI's audio transcription endpoint.
- If not set, the app will store the audio and return a simulated transcription (for testing).

## Docker
- `Dockerfile` builds a small image using python:3.10-slim.
- `docker-compose.yml` runs the web service and mounts a volume for persistent DB.

## Notes & Next steps
- For production, add HTTPS, stronger authentication, CSRF protection, rate limiting.
- Replace simulated scoring with real-call or custom rubric if needed.

