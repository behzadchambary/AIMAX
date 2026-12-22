# AIMAX Implementation Roadmap

The comprehensive AIMAX specification remains authoritative. This roadmap sequences dependencies; it does not delete, narrow, or waive any requested capability.

## Delivery statuses

- `NOT_STARTED`: no implementation.
- `PLANNED`: scoped and documented.
- `IMPLEMENTED_UNTESTED`: code exists; behavior has not passed tests.
- `TESTED_SANDBOX`: end-to-end test passed in provider sandbox/test environment.
- `LIVE_VERIFIED`: production integration has been exercised and independently verified.
- `BLOCKED`: waiting for credentials, account, approval, infrastructure, or owner decision.

Never infer a stronger status from a page, registry entry, stub, or configuration variable.

## Phase 0 — Architecture and repository baseline
- [x] Identify connected AIMAX GitHub repository and default branch.
- [x] Record architecture, module boundaries, and AI-agent rules.
- [ ] Reconcile current tracked tree with historical ZIP/archive snapshots.
- [ ] Decide repository visibility (private recommended for proprietary project).
- [ ] Establish CI, branch protection, issue labels, and PR template.
- [ ] Capture current baseline tests and deployment status.

Acceptance: no destructive changes; repository inventory and blockers are documented.

## Phase 1 — Brand system and responsive application shell
- [ ] Preserve and verify supplied AIMAX logo.
- [ ] Define design tokens: deep black, prominent royal dark purple, neon/ice blue.
- [ ] Build responsive app shell, header, navigation, account area, search, notifications.
- [ ] Build home screen with “What ideas do you have?”, AI Chat, all tool categories, Explore, Market, recent projects/activity, templates.
- [ ] Build consistent tool-page shell and capability-driven settings.
- [ ] Complete English and Persian translations, RTL/LTR, without visual regression.
- [ ] Build loading, empty, error, disabled, and job-progress states.

Acceptance: mobile, tablet, desktop visual checks; keyboard/accessibility checks; locale coverage test; all controls either work or are clearly disabled with reason.

## Phase 2 — Backend foundation and data model
- [ ] Reconcile and restore the missing/verified application package without overwriting healthy work.
- [ ] Confirm Flask factory, extensions, configuration, blueprints, error handling, health endpoint.
- [ ] PostgreSQL schema and migration baseline.
- [ ] Redis and worker lifecycle.
- [ ] Versioned API and OpenAPI documentation.
- [ ] CI pipeline, test database, structured logging.

Acceptance: clean install, migration up/down strategy, health endpoint, test suite passes in CI.

## Phase 3 — Identity, account and permissions
- [ ] Registration/login/logout, secure password handling, sessions.
- [ ] Email verification and reset; OAuth/OTP only after provider setup.
- [ ] Owner/Admin/Support/Moderator/Finance/User roles and granular permissions.
- [ ] Guest-to-authenticated pending action continuation.
- [ ] Profile, account activity, sessions, subscription and transaction views.

Acceptance: auth, permission-denial, session, rate-limit, and account-recovery tests pass.

## Phase 4 — AI Gateway and first real vertical slice
- [ ] Provider registry and capability metadata.
- [ ] Server-side secret management and test connection.
- [ ] Model routing, capability validation, timeout, retries, fallback.
- [ ] Usage/cost/credit accounting and audit.
- [ ] Job queue, progress events, cancellation, retry, result storage.
- [ ] Deliver one real AI Chat provider integration end-to-end.
- [ ] Add one modality-specific tool only after its correct provider is configured.

Acceptance: sandbox/live response, provider attribution, usage record, failure path, and no false-success UI.

## Phase 5 — Full tool catalog (all categories retained)
- [ ] Implement category/tool registry for every item in TOOL_CATALOG.
- [ ] Tool-specific specialist assistant, inputs, settings, model capability, jobs and exports.
- [ ] Add text/code/research/data/document tools.
- [ ] Add image, audio, video, 3D and game-generation adapters.
- [ ] Add education, business, marketing, e-commerce, science, engineering and other specialist tools.
- [ ] Maintain unsupported provider state transparently.

Acceptance: each tool has a tested contract and a clear operational status; no unsupported modality is falsely enabled.

## Phase 6 — Projects, files, versions and collaboration
- [ ] Projects, autosave, folders, search, version history and restore.
- [ ] Persistent private object storage and quotas.
- [ ] Secure upload, file analysis, signed downloads, export history.
- [ ] Sharing, team collaboration and cross-device sync.

Acceptance: persistence across restart/device, authorization tests, storage and download security tests.

## Phase 7 — AIMAX Market
- [ ] Seller onboarding/profile and product submission.
- [ ] Admin moderation before public listing.
- [ ] Product pages, categories, search, filters, reviews and disputes.
- [ ] Offers, price comparison, freshness/source metadata.
- [ ] Internal, Stores and Direct sales routes.
- [ ] Buyer cart/order, checkout, payment state, digital delivery and dispute lifecycle.
- [ ] Commission, seller payable balance, settlement and withdrawal controls.

Acceptance: complete sandbox order lifecycle, idempotency, secure delivery, and verified settlement rules.

## Phase 8 — Subscription, payments, wallet and finance
- [ ] Free/Pro/Premium plan configuration and durations.
- [ ] Zibal request/callback/server verification.
- [ ] Currency and toman/rial conversion tests.
- [ ] Immutable ledger, separate wallet accounts and statements.
- [ ] Seller withdrawal requests and manually verified payout.
- [ ] Renewal only with explicit user consent.

Acceptance: duplicate callbacks cannot double-credit; activation only after verified payment; reconciliation report matches ledger.

## Phase 9 — Admin Command Center
- [ ] All 20 admin sections in the product specification.
- [ ] Server-enforced RBAC, admin audit trail, backups and rollback.
- [ ] AI admin assistant with read-only analytics first.
- [ ] Allowlisted actions, human confirmation for sensitive operations.
- [ ] Provider, credits, payments, market, files, localization, security, infrastructure and release controls.

Acceptance: permission matrix tests, audit completeness, approval workflow tests, restore drill.

## Phase 10 — Agents and automation
- [ ] User AI Assistant Manager and agent profiles.
- [ ] Tool grants, quotas, scoped credentials and revocation.
- [ ] Workflow builder, scheduler, multi-agent orchestration.
- [ ] Browser/task automation only with explicit user authorization and safety boundaries.
- [ ] Live Activity and execution history.

Acceptance: agents cannot exceed grants; retries/idempotency; approvals and cancellation work.

## Phase 11 — Additional platform experiences
- [ ] AIMAX Command Center, Template Gallery, Credit Center, Academy.
- [ ] Creator Profiles and creator storefronts.
- [ ] Support AI and Contact Administrator workflows.
- [ ] Notifications, announcements, analytics, knowledge base.
- [ ] Additional language infrastructure.

Acceptance: end-to-end workflows, localization, accessibility, privacy review.

## Phase 12 — Security, performance and release readiness
- [ ] Threat model and dependency/security scans.
- [ ] API, UI, permission, file, payment, load and regression tests.
- [ ] Backup restoration and disaster-recovery exercise.
- [ ] Observability, alerts, runbooks and incident process.
- [ ] Production readiness review.

Acceptance: all critical tests pass; known limitations documented; no live claim without evidence.

## Phase 13 — Client packaging and launch
- [ ] Responsive production web application.
- [ ] Android package and signed release pipeline.
- [ ] Windows package and update pipeline.
- [ ] Linux package where supportable.
- [ ] Shared account/backend and cross-device project sync.
- [ ] Release notes, rollback and support plan.

Acceptance: signed build artifacts, install/upgrade tests, authenticated sync, release rollback tested.
