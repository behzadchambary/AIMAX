# AIMAX Engineering Rules

## Product truth
- AIMAX is a real, modular, multi-domain AI platform. The approved product specification is the source of truth; do not silently remove or downgrade any requested category or feature.
- A registered route, visible button, placeholder, mock response, or unconfigured adapter is NOT a live feature.
- Report each integration as one of: `NOT_CONFIGURED`, `PLANNED`, `IMPLEMENTED_UNTESTED`, `TESTED_SANDBOX`, or `LIVE_VERIFIED`.
- Never claim production readiness, successful payment, delivery, payout, AI generation, or external publishing without evidence from an end-to-end test against the real service.
- Preserve the supplied AIMAX logo asset. Do not invent a replacement logo.

## Repository safety
- Inspect the current tree, relevant files, history, and tests before changing existing code.
- Never delete, rename, replace, or broadly rewrite existing files as a shortcut. Prefer additive, focused changes.
- Work only on a dedicated feature branch. Do not push feature work directly to `main`.
- Keep changes within the assigned ownership area. Coordinate shared contracts before editing them.
- Never commit `.env`, API keys, passwords, private certificates, production data, or user uploads.
- Do not add dependencies without explaining why and checking compatibility.
- Keep migrations backward-aware; never reset or drop production data.
- All financial writes must be idempotent and ledger-backed.

## Architecture
- Backend business rules and authorization belong on the server.
- Frontend visibility is not authorization. Enforce roles and permissions in backend routes/services.
- Use the application factory, blueprints, service layer, repositories where useful, SQLAlchemy models, and explicit migrations.
- Keep provider-specific AI/payment/storage logic behind adapters and stable interfaces.
- Long-running AI/media/export tasks must use jobs/queues; web requests must not pretend they completed synchronously.
- Store user files in persistent object storage in production, never only on ephemeral web-service disk.
- API contracts must be versioned and documented.
- Use PostgreSQL in production. SQLite is for local development and isolated tests only.

## UI and accessibility
- Preserve AIMAX identity: deep black, visible royal dark purple, neon/ice blue, restrained glow, dimensional square/cube-inspired icons.
- Mobile-first responsive behavior is required.
- English is default; Persian must be complete RTL. Switching language must not alter the visual identity.
- Use the original logo asset already supplied in the repository.
- Every tool page must have tool-specific settings and a specialist assistant contract; shared controls must not erase tool-specific behavior.

## Security and privacy
- Apply least privilege, RBAC, secure sessions, CSRF protection where applicable, input validation, output encoding, rate limits, audit logs, and safe file handling.
- Never expose provider secrets to the browser.
- Admin AI actions must use a server-side allowlist of tools and permissions. Sensitive actions require explicit human confirmation and audit logging.
- Do not let an agent grant itself privileges, bypass approval, or execute arbitrary financial/security actions.
- Health, legal, financial, and cybersecurity features must enforce their domain-specific safety boundaries.

## Tests and pull requests
- Add or update tests for every behavior change.
- Run the relevant tests and report exact commands and results. If tests were not run, say so.
- A PR must include purpose, scope, screenshots for UI changes, migrations, tests, risks, and rollback notes.
- Codex review is advisory; CI and human review remain required.
- Do not merge a PR with failing required checks, unresolved critical/high security findings, or unverified financial behavior.

## Agent ownership
- Lovable: UI prototypes/components/pages only. It must not redefine backend contracts, schema, auth, payment, or production secrets.
- OpenHands: assigned backend/services/tests/docs tasks on an isolated branch/worktree. It must not rewrite unassigned files.
- Codex: architecture and code review, test analysis, security review, and narrowly scoped fixes only when explicitly assigned.
- One writer per file at a time. Shared files require explicit handoff.
