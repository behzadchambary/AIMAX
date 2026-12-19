# AIMAX

AIMAX is a modular, online AI assistant and digital-product platform.

## Current foundation

This repository begins with the application factory, configuration, database
extensions, health endpoint, user model, server-side admin authorization,
and a minimal test suite. The complete product specification is the roadmap;
unimplemented integrations are intentionally not presented as working features.

## Local setup

1. Install Python 3.11+.
2. Create a virtual environment and install dependencies:

   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
   pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` and set a unique `SECRET_KEY`.
4. Initialize the database:

   ```bash
   flask --app app db init
   flask --app app db migrate -m "initial schema"
   flask --app app db upgrade
   ```

5. Run locally:

   ```bash
   flask --app app run
   ```

## Create the first administrator

After configuring the environment and initializing the database:

```bash
flask --app app create-admin
```

The command prompts for the administrator email and password. Do not expose
administrator credentials in source code or commit them to Git.

## Tests

```bash
pytest
```

## Deployment notes

Render's free web services use an ephemeral filesystem and can sleep after
inactivity. Free Render Postgres is time-limited. Do not use those free tiers
for production data without a verified backup and upgrade plan. Uploaded and
generated files must move to private object storage before production.

## Security status

This is a development foundation, not a production-certified system. Payment
verification, OAuth, SMS, AI provider adapters, private object storage,
rate-limits, audit workflows, and the full admin modules must be implemented
and tested before public launch.
