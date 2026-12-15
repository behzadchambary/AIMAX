# AIMAX AI — updated starter

## Features in this version
- Responsive black/neon-blue UI with optional purple theme.
- Persian/English interface toggle.
- Dedicated pages for chat and each listed tool.
- Guest users can explore tools and fill forms; submitting an AI request requires sign-in.
- Real server-side registration/login using SQLite and Werkzeug password hashing.
- Login session, logout, `/api/me`, and protected `/api/chat` and `/api/tools/run` endpoints.
- Pending tool form values are kept in the browser while the user registers/signs in.

## Run locally
1. Install Python 3.10+.
2. Run `pip install -r requirements.txt`.
3. Set a long random `SECRET_KEY` environment variable.
4. Set `COOKIE_SECURE=false` for local HTTP testing.
5. Configure an AI provider environment variable (see `.env.example`).
6. Run `python app.py`, then open `http://127.0.0.1:5000`.

## Deploy on Render
- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn app:app`
- Set `SECRET_KEY` to a long random secret.
- Set provider API keys in Render Environment, never in GitHub.
- For durable accounts, attach a persistent disk and set `AIMAX_DB_PATH` to a path on that disk. The default local SQLite file can be lost when a free host restarts/redeploys and is not suitable for durable production accounts.

## Important limits (not hidden)
- Email/password registration works. Email verification, SMS OTP, Google OAuth, password reset, and account recovery are not integrated yet.
- Chat needs a configured AI provider API key and available quota.
- Tool requests are authenticated, but actual game/website/app/image/video/music/voice/file generation engines are not connected yet. The server returns HTTP 503 rather than pretending a file was created.
- There is no admin panel, payment gateway, subscription enforcement, persistent chat history, or production-grade abuse/rate limiting in this starter.
- Free hosting and free API quotas are not guaranteed forever.
