# AIMAX

A modular Flask foundation for the AIMAX multi-purpose AI platform.

## Structure
- `app.py`: application entry point.
- `aimax/`: backend modules (database, security, providers, routes and services).
- `static/`: frontend files.
- `env.example`: sample environment variables. Copy it to `.env` for local use.
- `gitignore.txt`: ignore rules. Rename it to `.gitignore` if your editor supports hidden files.

## Run locally
1. Install Python 3.11 or newer.
2. Install dependencies: `pip install -r requirements.txt`
3. Copy `env.example` to `.env` and set a strong `SECRET_KEY`.
4. Run: `python app.py`
5. Open `http://127.0.0.1:5000`

## Deploy on Render
The included `render.yaml` uses `gunicorn app:app`. Set `DATABASE_URL` and `AI_API_KEY`
in Render's environment settings. Never commit `.env` or real API keys.

## Important implementation status
This package is a structured starter project, not a finished AI service. The UI and API
include safe starter routes and placeholders. Real AI generation, file processing, voice,
payments, subscriptions, Google/phone login, admin authorization, and production database
migrations require provider credentials and further implementation/testing. Do not accept
payments or expose admin functions until server-side authorization and payment verification
are implemented.
