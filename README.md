# AIMAX — AI Workspace

A modular Flask web application foundation with a responsive Dark Luxury / AI Galaxy interface, account registration and login, a tool catalog, protected chat endpoint, user transaction view, and administrator-only overview and premium-access controls.

## Run locally
1. Install Python 3.11+.
2. Install dependencies: `pip install -r requirements.txt`
3. Copy `env.example` to `.env` and set a long random `SECRET_KEY`.
4. Optionally set `ADMIN_USERNAME` and `ADMIN_PASSWORD` (at least 10 characters) before the first run to create the first administrator.
5. Run `python app.py` and open `http://127.0.0.1:5000`.

## Render deployment
- Build: `pip install -r requirements.txt`
- Start: `gunicorn --bind 0.0.0.0:$PORT app:app`
- Health check: `/api/health`
- Configure `SECRET_KEY`, a persistent PostgreSQL `DATABASE_URL`, and (when using AI chat) `AI_BASE_URL`, `AI_MODEL`, and `AI_API_KEY` in Render Environment.
- To bootstrap the first admin, set `ADMIN_USERNAME` and `ADMIN_PASSWORD` before first deployment. Remove the bootstrap password from environment after account creation. The bootstrap process does not reset an existing user's password.

## AI provider
The chat adapter supports OpenAI-compatible `POST {AI_BASE_URL}/chat/completions` endpoints. Set the base URL (usually ending in `/v1`), model name and API key on the server. Never place secrets in `static/` or commit them to Git.

## Implemented in this package
- Responsive home page with all listed tools and guest exploration.
- User registration, login, logout and session-based identity.
- Password hashing using Werkzeug.
- Protected AI chat endpoint (generation requires login).
- Provider configuration status and OpenAI-compatible chat adapter.
- User-scoped transaction listing (empty until a verified payment system is integrated).
- Admin-only user listing, overview, and grant/revoke premium access.
- Render configuration and health endpoint.

## Not yet integrated / important limitations
Image, video, audio, game compilation/APK export, website/app project generation, OCR, online search, file processing/uploads, Google/phone verification, password recovery, subscriptions, payment gateways, wallet withdrawals, admin pricing controls, persistent chat history, and full translation require additional provider or service integrations. Tool cards are currently a catalog and request-preparation interface; they do not falsely claim to generate files. Transactions are not created by this starter and no payment is accepted. Do not treat this as a finished commercial payment platform.

## Database note
`db.create_all()` initializes tables for a fresh database. Use managed migrations (for example Alembic/Flask-Migrate) before changing existing production schemas. Configure persistent storage; local SQLite on an ephemeral host is not a production database.


## Support Center (implemented)
- Authenticated AI support chat uses the configured text provider and administrator-defined rules/topics.
- Public support settings expose only enabled contact details and greeting.
- Users can create and view their own support tickets; ticket messages are access-controlled.
- Admins can configure support rules, allowed/blocked topics, greeting, contact number and enable switches.
- Admins can view ticket queue and update ticket status.
- Support AI does not execute sensitive financial/account actions; unresolved or sensitive cases must be escalated through tickets.
- AI support requires a working provider API key. Phone calling requires a valid phone number and the user's device dialer.

## AIMAX Market (initial implementation)

The marketplace now supports three independent seller-selected channels:

1. `internal`: approved products appear in the AIMAX catalog. A buyer can create a `pending_payment` order record. **No payment is collected** until a verified payment gateway and callback are configured.
2. `stores`: a seller can request Cafe Bazaar or Myket publication. Requests are tracked in AIMAX; the current version does not submit apps to either store because official developer credentials/API access are not configured. Store status must only be marked submitted/published after that action actually occurs.
3. `direct`: customers can submit custom project requests. The request is tracked without collecting money; price, scope and delivery are agreed separately.

### Marketplace API
- `GET /api/marketplace/products` — approved internal catalog
- `GET /api/marketplace/mine` — current seller/buyer activity
- `POST /api/marketplace/products` — submit a product for review (login required)
- `POST /api/marketplace/products/<id>/order` — create pending order (login required; no charge)
- `POST /api/marketplace/products/<id>/publish` — request Cafe Bazaar/Myket publication (owner only)
- `POST /api/marketplace/direct-orders` — submit a custom project request (login required)
- `GET /api/admin/marketplace` — moderation and order dashboard (admin only)
- `PATCH /api/admin/marketplace/products/<id>` — approve/reject/request changes/disable (admin only)
- `PATCH /api/admin/marketplace/publications/<id>` — update publication workflow status (admin only)

The admin dashboard includes product moderation, publication request tracking, direct requests and internal order records. Product submission is not equivalent to approval or sale. A product's optional delivery URL is seller-supplied metadata; this version does not provide protected file hosting or automatic digital delivery.

### Not yet connected
- Payment gateway checkout, verified payment callbacks, refunds, seller balances and bank payouts.
- Official Cafe Bazaar/Myket publishing integration and developer-account authorization.
- Protected file storage, malware scanning and automatic post-payment delivery.
- Full escrow/dispute management, seller ratings and marketplace analytics.

Do not mark an order paid or a store listing published unless the corresponding external event has been verified.

## New platform API increment
See `IMPLEMENTATION_PROGRESS.md` for implemented endpoints, remaining integrations, and validation limits. New authenticated endpoints include `/api/projects`, `/api/conversations`, `/api/notifications`, `/api/wallet`, and `/api/subscriptions`; admin endpoints include `/api/admin/plans`, `/api/admin/users/<id>/grant-plan`, wallet adjustments, and notifications. Paid subscriptions are never activated without verified payment processing.
