# AIMAX Engineering Rules

## Product truth
- PRODUCT_SPEC.md and TOOL_CATALOG.md are the product scope authority.
- Do not silently remove or downgrade any requested feature.
- A page, route, button, placeholder, mock or unconfigured adapter is not a live feature.
- Report status as NOT_STARTED, PLANNED, IMPLEMENTED_UNTESTED, TESTED_SANDBOX, LIVE_VERIFIED or BLOCKED.
- Never claim successful payment, payout, generation, delivery or external publishing without end-to-end evidence.

## Repository safety
- This is a clean implementation branch. Do not copy old application source wholesale.
- Preserve old branches and production data. Never reset/drop production databases.
- Never commit .env, credentials, API keys, private customer data or uploads.
- Prefer additive, focused changes; inspect files/tests before editing.
- Explain and validate dependencies before adding them.

## Architecture
- Flask factory, blueprints, service boundaries, SQLAlchemy and explicit migrations.
- PostgreSQL production; SQLite development/tests only.
- Server-side authorization. Frontend visibility is not security.
- Provider-specific AI/payment/storage logic stays behind adapters.
- Long-running generation and exports use asynchronous jobs.
- Production user files use private persistent object storage.
- Version and document API contracts.

## Brand and UX
- Deep black, prominent royal dark purple, neon/ice blue and dimensional square/cube-inspired icons.
- Mobile-first responsive behavior.
- English default; complete Persian RTL and English LTR without changing visual identity.
- Use the owner's supplied AIMAX logo; do not invent a replacement.

## Security and finance
- Least privilege, secure sessions, CSRF, validation, output encoding, rate limits, audit logs and safe file handling.
- Provider secrets remain server-side.
- Financial writes are idempotent and ledger-backed.
- Admin AI actions are allowlisted; sensitive operations require explicit human confirmation and audit logging.
- Do not allow agents to grant themselves privileges or bypass approvals.

## Tests and reviews
- Add/update tests for behavior changes.
- Run relevant tests and report exact commands/results; if not run, say so.
- Do not call a feature production-ready until its acceptance tests pass.
- One writer per file at a time; use isolated branches/worktrees for parallel contributors.
