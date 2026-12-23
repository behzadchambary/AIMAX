# AIMAX

AIMAX is a modular, online-first AI creation and productivity platform. This branch is a clean implementation, not a copy of the previous application code.

## Product scope
The complete product scope is recorded in `docs/PRODUCT_SPEC.md` and `docs/TOOL_CATALOG.md`. These documents are acceptance requirements, not claims that every integration is already live.

## Architecture
- Flask application factory and modular blueprints
- PostgreSQL for production; SQLite only for local tests/development
- Capability-aware AI provider gateway
- Asynchronous jobs for generation, media, exports and automation
- Private object storage for user assets
- Immutable financial ledger and verified payment callbacks
- Server-side RBAC and audited administration
- Responsive web client, with Android and desktop clients sharing the same API

## Local development
1. Create a virtual environment.
2. Install `requirements.txt`.
3. Copy `.env.example` to `.env` and configure local values.
4. Run `flask --app app run`.

Never commit `.env`, API keys, credentials, production data, or private uploads.

## Delivery truth
Feature states are tracked in `docs/IMPLEMENTATION_STATUS.md`. A screen, route, stub, or provider setting is not proof of a working feature. Production integrations require end-to-end verification.
