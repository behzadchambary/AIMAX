# AIMAX Architecture

## Approach
Start with a modular monolith and independently deployable workers. Avoid premature microservices. Keep API contracts stable and clients independent.

## Runtime topology
Web/Android/Windows/Linux clients -> HTTPS API v1 -> Flask app -> PostgreSQL, Redis queue, private object storage, AI/payment/provider adapters, workers, monitoring and backups.

## Backend domains
core; auth; users; RBAC; tools; AI gateway; projects; files; jobs; market; orders; billing; wallet/ledger; agents; workflows; admin; support; notifications; localization; analytics; audit.

Each domain owns routes, schemas, services, persistence and tests. Use an application factory, blueprints, SQLAlchemy and explicit migrations. Production uses PostgreSQL. SQLite is restricted to development and isolated tests.

## AI gateway
Provider adapters declare modality, model capabilities, formats, limits, privacy/retention, timeout, retry, rate limits and costs. The router must reject unsupported modality/model combinations. Job records include provider/model, status, usage, costs, timestamps and output references. Media and long-running tasks run asynchronously.

## Job lifecycle
QUEUED -> RUNNING -> SUCCEEDED | FAILED | CANCELED | NEEDS_INPUT. Support idempotency, retries, cancellation, progress events and safe result retrieval.

## Finance
Use integer minor units and explicit currency. Separate orders, payment intents, verified payments, ledger postings, fulfillment, seller payable and settlement. Provider callbacks are verified server-to-server and idempotent. Corrections use compensating ledger entries. Zibal remains unconfigured until sandbox/live verification.

## Marketplace
A listing is not an order; an order is not a payment; a payment is not fulfillment; fulfillment is not settlement. Internal, Stores and Direct routes are separate. External prices carry source, URL, currency, observation timestamp and freshness.

## Security
Server-side RBAC on every protected route/object; secure password hashing; session rotation; CSRF; validation; output encoding; rate limits; audit logs; private storage and expiring signed URLs. Admin AI uses allowlisted actions and explicit approval for sensitive changes. Secrets never enter Git or browser code.

## Clients and localization
English default; complete Persian RTL; shared design tokens and API. Mobile-first responsive UX. Preserve original AIMAX logo asset when the owner-approved asset is available.
