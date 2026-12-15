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
3. Copy `env.txt` to `.env` (or configure the same variables in your host environment), then set a long random `SECRET_KEY`.
4. Set `COOKIE_SECURE=false` for local HTTP testing.
5. Configure an AI provider environment variable (see `env.txt`; rename it to `.env` if your local setup loads dotenv files).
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


## Owner admin access
Set `AIMAX_ADMIN_EMAIL` in Render Environment to the exact email address used by the owner account, then redeploy. Register that account using the same email. Only that account can open the Admin Panel. The current panel provides user counts and enable/disable controls; billing, subscriptions, provider secrets, and generation engines are not implemented by this update.


## Admin usage, plans, and owner bootstrap
Set `AIMAX_ADMIN_USERNAME` and `AIMAX_ADMIN_PASSWORD` in Render Environment before the first database initialization. Use a unique password of at least 12 characters. The account is created with a hashed password; when `AIMAX_ADMIN_EMAIL` is omitted, its internal login email is `<username>@aimax.local`, and the login form accepts the username. Admin can configure plan price, duration in days, daily request limits, inspect per-user daily/total request counts, and assign plans. Prices are configuration/display only: no payment gateway is connected. Existing users are not overwritten by bootstrap.


## Admin finance (v1.3)
- Admin-only finance dashboard stores owner bank card/IBAN details and tracks verified payment income and owner withdrawal requests.
- No payment gateway is connected in this build. The finance ledger intentionally does not treat pending/unverified payments as income, and it does not activate subscriptions from a client redirect.
- Do not enter bank details until the site is deployed over HTTPS and the owner account is secured. Configure a real payment provider and verified server-to-server callback before accepting money or automatically activating subscriptions.
- Withdrawal requests are internal records only; they do not transfer funds to a bank automatically.

## Owner admin access
Set these environment variables in Render (never commit passwords to GitHub):
- `AIMAX_ADMIN_USERNAME`: the owner's admin username.
- `AIMAX_ADMIN_PASSWORD`: a unique password with at least 12 characters.
- `AIMAX_ADMIN_EMAIL` (optional): owner email; if omitted, the app uses `<username>@aimax.local` for the bootstrap account.

The owner account is granted full access to the admin endpoints. Admin access is enforced by the server, not by hiding or showing a menu item. If the owner account already exists, changing these variables does not reset its existing password; use a secure password-reset/admin migration process instead.

The finance panel stores the owner's card/IBAN details and withdrawal requests. Actual gateway payments and bank transfers remain unavailable until a payment provider and payout flow are integrated.


## Visible config template files
This ZIP uses `env.txt` and `gitignore.txt` so they are visible in Android file managers. Before local use, copy `env.txt` to `.env` if your setup loads dotenv files. Before pushing to Git, rename `gitignore.txt` to `.gitignore`; keep `.env` out of GitHub. The application reads environment variables from the process environment; a `.env` file is not loaded automatically unless a dotenv loader is installed and configured.
