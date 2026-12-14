# AIMAX — starter v0.1

A mobile-first web assistant starter with a modular multi-provider backend.

## Run locally
1. Install Python 3.10+.
2. `pip install -r requirements.txt`
3. Copy `.env.example` to `.env` and set provider credentials as environment variables.
4. `python app.py`

## Deploy
Push the project to a private or public Git repository, then create a Web Service on Render.
Build command: `pip install -r requirements.txt`
Start command: `gunicorn app:app`

Set API keys in the host's Environment settings. Never commit `.env` or put secrets in `static/`.

## Important limitations
- Free API tiers have quotas, model availability and regional restrictions; no provider guarantees unlimited free usage.
- The current multi mode queries each configured provider and displays its result separately. It does not yet claim to merge them into a single verified answer.
- This is a starter foundation, not a finished production service. Authentication, persistent chat history, rate limiting, moderation, file processing, payments and admin controls are later milestones.
