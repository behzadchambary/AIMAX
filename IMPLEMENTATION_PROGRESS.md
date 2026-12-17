# AIMAX implementation progress

## Work completed in this build
- Added persistent database models for subscription plans and subscription requests, wallet ledger entries, user projects, conversation messages, and notifications.
- Added authenticated APIs for project create/read/update/delete. Project ownership is checked on every operation.
- Added persistent conversation and message APIs. Conversation ownership is checked before reading or sending messages.
- Added subscription plan listing and user subscription history/request APIs. A request remains `pending_payment`; it never grants paid access before a verified payment callback.
- Added wallet ledger read API and admin-only wallet adjustment API with audit logging.
- Added admin plan configuration, manual plan grants with expiry, and notification broadcast/single-user endpoints.
- Registered the new API blueprint without changing the existing frontend CSS, HTML, or JavaScript.
- Existing files and endpoints were retained.

## Important integration status
- This is a backend foundation increment, not a claim that every AIMAX feature is complete.
- The current frontend has not yet been wired to every new endpoint. UI integration is still required.
- Payment gateway request/verify/callback, Google OAuth, phone OTP, password/account recovery, real media generation, speech-to-text, live voice, secure object storage, APK builds, and external store publishing are not implemented in this increment.
- Payment remains disabled until merchant credentials and a verified callback flow are implemented. Never activate a subscription based only on a browser redirect.
- Wallet adjustments are internal ledger entries, not bank transfers or withdrawals.
- Database uses `create_all`; existing installations still need a versioned migration process before deploying schema changes to a production database.

## Validation performed
- Python `compileall` passed for `app.py` and the `aimax` package.
- Runtime/API tests could not run in this build environment because Flask is not installed here. Install `requirements.txt` before deployment and run the test checklist.
- No Render deployment or production database test has been performed.

## Required deployment configuration
- Set a long random `SECRET_KEY` and `APP_ENV=production` in Render.
- Set `COOKIE_SECURE=true` when served over HTTPS.
- Configure a persistent PostgreSQL `DATABASE_URL`; do not rely on an ephemeral SQLite filesystem in production.
- Keep all API and payment secrets in Render environment variables, never in the repository.
