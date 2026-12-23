# AIMAX Delivery Roadmap

This roadmap sequences delivery dependencies and does not remove any item in PRODUCT_SPEC.md or TOOL_CATALOG.md.

## Phase 0 — Clean foundation
- [x] Create independent branch from main with a fresh Git tree.
- [x] Record product scope, tool catalog, architecture and delivery rules.
- [ ] Verify fresh install, health endpoint and test baseline.
- [ ] Set CI, branch protection, PR template and repository access policy.

## Phase 1 — Brand and responsive application shell
- [ ] Recover and verify owner's supplied logo asset.
- [ ] Build black/purple/neon-blue design system and cube-inspired icon family.
- [ ] Build responsive shell, menu, home, AI Chat entry, tool catalog, projects, market and activity surfaces.
- [ ] Complete English and Persian RTL/LTR.
- [ ] Add tool-specific page framework and accessible states.

## Phase 2 — Backend foundation
- [x] Flask application factory, config, extensions and health route.
- [ ] Database migrations, PostgreSQL integration and schema conventions.
- [ ] Redis, workers, structured logs, metrics and API documentation.
- [ ] CI lint, tests, dependency and security scans.

## Phase 3 — Identity and authorization
- [ ] Registration, login, logout, recovery and secure sessions.
- [ ] Owner/Admin/Support/Moderator/Finance/User roles and granular server permissions.
- [ ] Guest action continuation, profiles, activity and preferences.

## Phase 4 — AI gateway and first vertical slice
- [ ] Provider/model registry, capability checks and server-side secrets.
- [ ] Routing, compatible fallback, timeouts, retries, usage and credit accounting.
- [ ] Queue, progress, cancellation and result storage.
- [ ] Real AI Chat integration with end-to-end tests.
- [ ] First modality-specific generator only after a correct provider is configured.

## Phase 5 — All tools
- [ ] Preserve and implement all A-Z categories and general tools in TOOL_CATALOG.
- [ ] Dedicated tool pages, specialist assistants, settings and tests.
- [ ] Text/code/research/data/document vertical slices.
- [ ] Image/audio/video/3D/game generation adapters.
- [ ] Health, legal, finance and defensive-security safeguards.

## Phase 6 — Projects, files and collaboration
- [ ] Autosave, folders, versions, restore, search, sharing and sync.
- [ ] Private persistent object storage, quotas, secure upload and signed downloads.
- [ ] Exports, file analysis and collaboration.

## Phase 7 — AIMAX Market
- [ ] Sellers, profiles, submissions and moderation approval.
- [ ] Listings, categories, search, filters, reviews, offers and price comparison.
- [ ] Internal, Stores and Direct routes.
- [ ] Cart, orders, checkout, verified payment, digital fulfillment and disputes.
- [ ] Commissions, seller payable, withdrawals and settlement.

## Phase 8 — Subscription and finance
- [ ] Configurable Free/Pro/Premium plans and duration options.
- [ ] Zibal request, callback and server verification.
- [ ] Immutable ledger, distinct wallet accounts and statements.
- [ ] Renewal consent, seller payout and reconciliation.

## Phase 9 — Admin Command Center
- [ ] All 20 admin sections from PRODUCT_SPEC.md.
- [ ] Role/permission matrix, audit trail, backup/restore and release controls.
- [ ] Admin AI assistant: read-only first, then allowlisted actions with approvals.

## Phase 10 — Agents and automation
- [ ] User AI Assistant Manager, profiles, scopes, quotas and revocation.
- [ ] Workflow builder, triggers, schedules, multi-agent orchestration and history.
- [ ] Explicit authorization, approval and cancellation for browser/task automation.

## Phase 11 — Platform experiences
- [ ] Command Center, Template Gallery, Credit Center, Academy, Live Activity, Creator Profile.
- [ ] Support AI and Contact Administrator.
- [ ] Notifications, knowledge base, analytics and localization expansion.

## Phase 12 — Hardening
- [ ] Threat model, security review, load and regression tests.
- [ ] Backup restore drill, monitoring, alerts, incident runbooks.
- [ ] Production readiness review and known-limitations report.

## Phase 13 — Clients and launch
- [ ] Responsive web release.
- [ ] Signed Android package and release pipeline.
- [ ] Windows package; Linux package where supportable.
- [ ] Shared identity, backend and cross-device sync.
- [ ] Upgrade, rollback and support verification.
