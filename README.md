# AIMAX — Updated UI Foundation

This archive preserves the modular Flask foundation and adds a redesigned responsive workspace UI with dedicated tool and admin-area views.

## Local setup
1. Install Python 3.11+.
2. `pip install -r requirements.txt`
3. Copy `.env.example` to `.env`; set a strong random `SECRET_KEY`.
4. Configure your database and run the project's database setup/migrations.
5. Start with `flask --app app.py run`.

## Important status
This is an updated foundation/UI build, **not a completed production AI platform**. Tool pages and admin sections are navigable interface scaffolds. AI providers, Zarinpal checkout, OAuth/SMS, persistent object storage, automated external-store publishing, APK builds, and full Persian translations are not connected/complete unless separately configured and implemented. The UI never claims a generation or payment succeeded when the backend is not configured.

Never upload `.env`, passwords, or API keys to GitHub. Render local filesystem storage is not persistent; use private object storage for production user files.


## Advanced tool workspaces
Each tool workspace now includes configurable style selection (multiple styles can be combined), a custom style field, quality selection, a dimensionality selector where applicable, a project description, and a dedicated specialist-assistant panel. The UI sends structured creation requests to `/api/tools/<code>/run` and assistant messages to `/api/tools/<code>/assistant`.

**Provider status:** These are implemented interfaces and API contracts, not a claim that AI generation is live. Both endpoints report a clear provider-not-configured response until a real compatible AI provider is integrated and configured. No fake output is generated. Existing account, market, billing, admin, and project files were left unchanged.
