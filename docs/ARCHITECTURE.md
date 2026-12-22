# AIMAX — Target Architecture

**Status:** Phase 0 architecture baseline  
**Product source of truth:** the comprehensive AIMAX product specification supplied by the owner.  
**Architecture decision:** begin as a modular monolith with separately deployable workers. Do not split into microservices before measured scaling or ownership needs justify it.

## 1. Product principles

1. Preserve every approved product domain and feature in the product catalog and roadmap.
2. Build operational vertical slices, not disconnected placeholder pages.
3. Make integration state visible and truthful.
4. Keep provider, payment, storage, and publishing dependencies replaceable.
5. Make mobile responsive web the first-class client; Android and desktop packages use the same authenticated backend.
6. Use a shared identity, project, credit, audit, and notification foundation across tools.
7. Treat privacy, authorization, financial correctness, accessibility, and tests as core requirements.

## 2. High-level system

```text
Web / Android / Windows / Linux clients
                |
          HTTPS API v1
                |
        Flask Application
  +-------------+----------------------------+
  | Identity & RBAC | User/Profile            |
  | Tool Registry   | AI Gateway              |
  | Projects        | Files & Exports          |
  | Market          | Orders & Fulfillment     |
  | Billing         | Wallet & Ledger          |
  | Agents          | Workflow / Scheduler     |
  | Admin           | Support / Notifications  |
  | Localization    | Audit / Analytics        |
  +-------------+----------------------------+
                |
  PostgreSQL — Redis — Object Storage
                |
  Queue workers — AI providers — Zibal
                |
  Monitoring / Logs / Backups
```

## 3. Deployment topology

- **Web/API:** Flask + Gunicorn on Render or an equivalent managed container platform.
- **Database:** managed PostgreSQL; migrations are applied as a release step.
- **Queue/broker:** Redis-compatible managed service.
- **Workers:** separate worker process(es) for AI generation, media processing, exports, scheduled tasks, and delivery.
- **Storage:** S3-compatible object storage with private buckets and short-lived signed URLs.
- **Secrets:** deployment secret manager/environment variables; never Git.
- **Observability:** structured logs, error tracking, health checks, metrics, queue depth, provider latency, and alerting.
- **CI:** GitHub Actions for lint, unit/integration tests, dependency/security checks, and build validation.

SQLite is acceptable for local development and isolated tests. It is not the production database.

## 4. Backend module boundaries

Use Flask Application Factory and Blueprints. Each domain should own its routes, schemas, services, models (or model package), and tests.

- `core`: configuration, errors, health, request IDs, shared utilities.
- `auth`: registration, login, logout, sessions, email verification, password reset, OAuth/OTP adapters.
- `users`: profile, preferences, account activity.
- `rbac`: roles, permissions, policy checks, admin authorization.
- `tools`: tool catalog, capability metadata, tool execution orchestration.
- `ai_gateway`: provider registry, model capabilities, routing, fallback, usage/cost tracking.
- `projects`: workspaces, assets, versions, collaboration, autosave.
- `files`: upload policy, malware/content checks where appropriate, private storage, signed delivery.
- `jobs`: job lifecycle, retries, idempotency, progress events.
- `market`: seller profiles, listings, moderation, reviews, comparison offers.
- `orders`: cart, checkout orchestration, fulfillment, disputes, delivery confirmation.
- `billing`: subscription plans, payment intents, provider callbacks and verification.
- `wallet`: immutable ledger, balances as derived/cached values, withdrawals, commission and settlement.
- `agents`: user/admin agent definitions, tool permissions, approval workflow.
- `workflows`: workflow graph, triggers, schedules, execution history.
- `admin`: admin dashboard and guarded management operations.
- `support`: support AI policy, tickets, administrator contact.
- `notifications`: in-app/email/SMS adapters and preferences.
- `localization`: locale catalogs, RTL/LTR, localized messages.
- `analytics`: privacy-aware usage and business reporting.
- `audit`: append-only record of sensitive actions.

Do not create a separate microservice for every tool. Tool-specific behavior belongs in tool adapters/modules behind a shared execution contract.

## 5. AI Gateway contract

Each provider adapter must declare:
- provider ID and configuration state;
- supported modalities (text, image, video, audio, embedding, code, 3D, etc.);
- model IDs and capability limits;
- supported input/output formats;
- timeout, retry, rate-limit, and cost metadata;
- health/test-connection result;
- data-retention/privacy characteristics where known.

The router selects only a model that supports the requested capability. A text model must never be presented as a video/image/audio generator. A fallback is permitted only when it supports the same requested capability and the user/admin policy allows it.

Every execution creates a job and records status, provider/model, timestamps, usage, cost estimate/actual cost where available, and output references. Never charge credits for a failed job unless the published billing policy explicitly allows a disclosed partial charge.

## 6. Tool execution contract

Common request fields: tool code, project ID (optional), prompt/instructions, input asset IDs, settings, selected model (optional), idempotency key.

Common response: job ID, state, accepted capabilities, effective model/provider, progress endpoint/event channel, and user-safe error details.

Job states: `QUEUED`, `RUNNING`, `SUCCEEDED`, `FAILED`, `CANCELED`, `NEEDS_INPUT`.

Common UI controls are conditional on tool capability: style/genre mix and weights, custom style, quality tier, 2D/3D/Auto, input uploads, preview, revision, version history, save, export, model choice, credit estimate and job progress. Never show unsupported settings as effective controls.

## 7. Financial correctness

- Use integer minor units and explicit currency codes; do not mix toman and rial.
- Persist provider request IDs, internal order IDs, expected amount, verified amount, callback state, and verification timestamps.
- Verify payment server-to-server. A browser redirect is not proof of payment.
- Enforce idempotency for callbacks, ledger postings, fulfillment, commissions, and withdrawals.
- Keep user wallet, seller payable balance, platform revenue, and admin wallet as separate accounting concepts.
- Use immutable ledger entries; corrections are compensating entries, not destructive edits.
- Marketplace payout is blocked until delivery/settlement conditions are satisfied.
- Zibal is `NOT_CONFIGURED` until valid merchant credentials are supplied and sandbox/live verification succeeds.
- Manual bank payout is recorded only after an administrator confirms the actual transfer.

## 8. Marketplace boundaries

A listing is not an order; an order is not a payment; a payment is not fulfillment; fulfillment is not seller settlement. These must be separate state machines with auditable transitions.

Seller routes:
- `internal`: checkout and fulfillment inside AIMAX;
- `stores`: official external store integration only when an authorized API/account exists, otherwise manual guidance/link;
- `direct`: customer inquiry/order workflow.

External price comparison must store source, URL, observed price, currency, availability, and last-checked timestamp. No scraped or stale value may be represented as live/verified.

## 9. Client and localization

- Keep API contracts independent of the browser UI.
- English default; Persian complete RTL with locale-aware number/date/currency formatting.
- Preserve design tokens across locales.
- Design mobile-first and progressively enhance tablet/desktop.
- Keep the supplied logo file as the authoritative brand asset.

## 10. Security boundaries

- Server-side RBAC on every protected route and object.
- Secure password hashing, session rotation, CSRF protections, rate limits, and safe error messages.
- Provider credentials are server-only.
- Private file storage with authorization checks and expiring download URLs.
- Admin AI operates through an allowlisted action registry. Sensitive actions require a second explicit confirmation from an authorized human.
- Audit admin actions, financial state transitions, authentication events, and permission changes.
- Backups must be encrypted, access-controlled, and restoration-tested.

## 11. Current repository observations (2026-12-22)

The connected GitHub repository is `behzadchambary/AIMAX`, default branch `main`. The currently tracked tree includes a small Flask entrypoint, static frontend assets, templates, environment example, Render configuration, and a small tests directory. The root `app.py` imports `aimax.create_app`, and the test fixture imports `aimax.extensions`, but the recursive tracked tree inspected for this baseline did not include an `aimax/` package. This is a blocking repository consistency issue to investigate before deployment.

The repository also contains an audit report describing a larger archive/source snapshot. That report is useful as a checklist, but it is not proof that all those files are present in the current Git branch or that runtime tests passed. Reconcile archive contents against the current tracked tree before restoring or replacing files.

The repository is currently public. Before committing credentials, private customer information, or proprietary production code, the owner should change visibility to private if that is the intended security posture. No secrets were added by this architecture commit.

## 12. Architecture decisions requiring explicit owner confirmation

- Final object-storage provider and region.
- Redis/worker hosting and budget.
- Email and SMS providers.
- Exact supported client packaging approach (PWA/Capacitor or native Android; desktop wrapper).
- Zibal sandbox/live merchant setup.
- AI provider accounts, permitted data regions, and modality-specific providers.
- Whether public repository visibility is intentional.
