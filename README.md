# AIMAX — Creative Intelligence Platform

This branch is the original AIMAX implementation track. The product structure and code here are authored for this project; they are not copied from another application.

## Current implementation in this branch

- Flask application factory with SQLAlchemy, Flask-Migrate and Flask-Login.
- Persistent user accounts, password hashing, guest browsing and role-aware admin routes.
- 28-tool catalog with a dedicated specialist-agent context for every tool.
- Configurable OpenAI-compatible provider adapter. The server never fabricates AI replies when credentials are missing or a provider fails.
- Project creation, ownership, updates, version increments and deletion.
- AIMAX Market product submission, admin approval/rejection and order records.
- Responsive black / neon-blue workspace with two-column tool cards, dedicated tool workspaces, configuration controls and specialist chat panels.
- Persian is the default language; users can switch between Persian, English and Turkish. Tool workspaces and the primary home/chat flows include Persian labels. (Some secondary pages still need complete localization.)
- ChatGPT-inspired conversation page with a server-backed `/api/chat` endpoint.
- A visible “Start creating” action in every tool workspace, routed through its dedicated specialist assistant. Actual files/builds still require the corresponding generation engine.
- Server health endpoint at `/api/health`.

## Important integration status

This is a working foundation, not a finished production launch. Do not represent the following as live until connected and tested:
- Image, video, music, speech, 3D and APK/desktop build engines.
- Secure object storage, export workers, long-running job queue and realtime progress.
- Payment gateway checkout/callbacks, refunds, seller settlements and automatic digital delivery.
- Publishing integrations for external app stores.
- Full translations for every screen and all ten selectable languages.
- Full 48-section admin console, support ticket escalation, academy content and team collaboration.

The UI and API intentionally disclose unavailable integrations instead of returning fake results.

## Render deployment

Use branch: `feature/aimax-platform-v2`

- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn app:app`
- Health check: `/api/health`
- Root directory: repository root

Set these environment variables in Render:
- `SECRET_KEY`: use Render's generated secret.
- `DATABASE_URL`: use the attached PostgreSQL database.
- `AIMAX_OWNER_EMAIL`: exact email address of the owner account.
- `AIMAX_OWNER_BOOTSTRAP_PASSWORD`: strong temporary bootstrap password. For a new owner account, register using this password; for an existing account, sign in from the Admin Panel with this password to grant the owner role. Keep this value only in Render Environment and rotate it after first owner access.
- `AIMAX_AI_BASE_URL`: base URL of your OpenAI-compatible provider, e.g. provider API root or its chat completions endpoint.
- `AIMAX_AI_API_KEY`: provider API key (never commit it).
- `AIMAX_AI_MODEL`: exact model identifier supported by that provider.

The AI adapter expects an OpenAI-compatible `POST /chat/completions` API. A provider-specific adapter should be added when the selected service uses a different contract.

## Local development

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
cp env.example .env
flask --app app.py run
```

The application creates the initial tables on startup for this early foundation. For production schema evolution, use Flask-Migrate and commit generated migration revisions.

## Security notes

- Passwords are stored as salted hashes.
- Session cookies are HTTP-only and SameSite=Lax; Secure is enabled in production.
- Admin API routes enforce server-side roles. Hiding a menu item is not treated as authorization.
- Product publishing requires admin approval.
- Payment orders remain awaiting payment until a real gateway integration exists.
- Do not put secrets in GitHub or client-side JavaScript.


### Secure owner setup (Render)
Set `AIMAX_OWNER_EMAIL` to the exact owner email and set `AIMAX_OWNER_BOOTSTRAP_PASSWORD` to a strong, unique secret in the Render service Environment. Keep both values private and never commit them to GitHub. Register the owner account using that exact email and bootstrap password; the server assigns the owner role only after the server-side check. Subsequent sign-ins use the account password. Owner access is also checked against the configured Render email on every admin request. If the owner email changes, update the Render variable deliberately; the old owner identity will no longer pass the owner check.


## Persistent files and disaster recovery

AIMAX now includes an S3-compatible private object-storage adapter, owner-scoped file upload/download/delete APIs, a full application-data snapshot/restore engine, an authenticated internal backup endpoint, and a Render Cron runner.

### Required Render environment variables

Set these on the **web service** (never commit credentials):
- `AIMAX_S3_ENDPOINT_URL`: S3-compatible endpoint (Cloudflare R2, AWS S3, or compatible provider).
- `AIMAX_S3_REGION`: provider region (use `auto` where the provider requires it).
- `AIMAX_S3_BUCKET`: private bucket for user files.
- `AIMAX_S3_ACCESS_KEY_ID` and `AIMAX_S3_SECRET_ACCESS_KEY`: restricted bucket credentials.
- `AIMAX_BACKUP_S3_BUCKET`: a **different private bucket** dedicated to backups.
- `AIMAX_S3_SERVER_SIDE_ENCRYPTION`: optional provider-supported value such as `AES256`.

The backup bucket must be separate from the live-files bucket. The backup process copies all stored file objects to the backup bucket and stores a compressed, checksummed snapshot of every SQLAlchemy application table. Restore verifies the checksum and schema before replacing database rows. Keep bucket versioning and provider-side retention enabled where available.

### Automatic backups

Set `AIMAX_BACKUP_TOKEN` to a long random secret on the web service. Create a Render Cron Job in the same region with:
- Build: `pip install -r requirements.txt`
- Command: `python -m aimax.backup_runner`
- Schedule: `0 2 * * *` (daily at 02:00 UTC)
- `AIMAX_BACKUP_TARGET_URL=https://aimax-2sot.onrender.com`
- `AIMAX_BACKUP_TOKEN` equal to the web service secret.

The Cron runner calls the authenticated internal endpoint; it does not need database or object-storage credentials. A successful run appears in `/api/admin/backups`.

### Important production prerequisite

The current Render workspace audit found no Render Postgres instance and no `DATABASE_URL` environment variable on the web service. The application therefore falls back to SQLite on Render's ephemeral filesystem. That is **not durable** across service replacement/restarts. Before claiming production-safe persistence, provision a durable PostgreSQL database and migrate existing data; do not switch the connection string until the current SQLite data has been exported and verified. A paid Render Postgres plan is required for Render's managed point-in-time recovery; free Postgres is temporary and is not a durable production choice.

### Restore safety

Full restore is owner/admin-only and requires the exact confirmation string `RESTORE AIMAX <backup_id>`. Restore replaces application table contents with the selected backup and may invalidate sessions or remove accounts created after that backup. Test restore against a staging database before using it on production.
