# TITAN Living Intelligence and Agentic Development Workspace

Status: product and architecture specification. This document does not claim that the capabilities below are already implemented or live.

## Product goal

TITAN is the multimodal, conversational intelligence for AIMAX's primary AI chat and the authorized admin assistant. It is not a single model endpoint. It is a coordinated system of specialist models, memory services, skills, secure tools, and durable workflows.

The 28 AIMAX product tools retain their own independent specialist engines and execution pipelines. They must not be silently routed through TITAN.

## 1. Living Intelligence architecture

### 1.1 Orchestrator and specialist runtimes

TITAN Core is responsible for conversation state, task planning, model selection, permissions, memory retrieval, tool selection, and response synthesis. It dispatches work to replaceable specialist runtimes:

- Reasoning and coding model: complex conversation, planning, code generation, review, debugging and architecture.
- Vision runtime: images, screenshots, camera frames, diagrams and sampled video frames.
- Audio perception runtime: speech recognition, speaker/turn detection and audio-event understanding.
- Speech generation runtime: natural Persian and multilingual speech output.
- Realtime multimodal runtime: low-latency, interruptible voice/video conversation, when a compatible local model and streaming transport are available.
- Memory service: conversation context, user-approved personal memories, project knowledge and shared knowledge.
- Skill runtime: versioned reusable procedures that can be proposed, tested, approved and invoked with scoped permissions.
- Learning/evaluation pipeline: curated datasets, evaluation suites, LoRA experiments, model registry, staged rollout and rollback.

Model adapters must be replaceable independently. A model's published capability or license is not proof of AIMAX quality; every adapter needs compatibility tests, Persian-language evaluation, latency/resource measurements and a documented license review.

### 1.2 Realtime interaction

The chat experience should support:
- Push-to-talk as a baseline and streaming speech input as the next stage.
- Streaming speech output, interruption/barge-in, cancellation and turn handoff.
- Optional simultaneous camera/video and microphone input with clear capture indicators.
- Live transcription and user-editable transcripts.
- Conversation context maintained across text, audio and visual inputs.
- Explicit camera/microphone permissions and visible recording state.
- Graceful fallback to turn-based voice when full-duplex hardware/model/transport is unavailable.

Do not label voice as "live" or "full-duplex" until end-to-end streaming, interruption, latency and privacy acceptance tests pass.

## 2. Memory, learning and growth

### 2.1 Separate memory scopes

1. Working memory: short-lived context for the active conversation/task.
2. Personal memory: private to one user; only retain useful information according to user settings and applicable consent.
3. Project memory: scoped to a user's project/repository/workspace, with provenance and versioning.
4. Shared AIMAX knowledge: reusable knowledge or skills contributed by users only after explicit, informed opt-in. Contributions must be reviewed, de-identified where appropriate, checked for secrets/copyright/personal data and subject to moderation and takedown.
5. Model-training corpus: a separate curated dataset. Chat logs are never silently copied into training data.

### 2.2 Learning lifecycle

When TITAN encounters unknown information or a new procedure, it may:
- Say that it does not know rather than fabricate an answer.
- Ask whether the user wants the information remembered.
- Save a candidate fact/skill with source, owner, timestamp, scope and confidence.
- Retrieve and apply the candidate in later tasks within its permitted scope.
- Test a proposed skill in an isolated sandbox using fixtures and security checks.
- Ask for approval before promoting it to a reusable personal or shared skill.

Model-weight updates are not performed after each chat. Fine-tuning/LoRA uses curated, consented and licensed examples, reproducible evaluation, model/version records, staged deployment and rollback. Shared learning is opt-in per contribution and must never expose one user's private memory to another user.

Users need controls to inspect, correct, export and delete their personal memories and contributions, subject to legal retention requirements. Every memory item should record provenance and scope.

## 3. In-chat coding workspace

The primary AIMAX chat becomes an agentic software workspace. Without leaving the conversation, a user can ask TITAN to:

- Create a project or import an existing repository.
- Understand the codebase and explain its architecture.
- Generate and edit files, refactor code and apply multi-file changes.
- Run tests, linters, type checks, builds and security scans in an isolated workspace.
- Inspect errors and logs, reproduce bugs and propose fixes.
- Show diffs, changed files, test results and deployment previews.
- Create branches, commits and pull requests.
- Connect a project to deployment infrastructure and monitor a release.
- Continue work using project-scoped memory and version history.

The chat must show a live task timeline (plan, files changed, commands, tests, approvals, commit, deploy, health check) and allow cancellation. Code changes must be reviewable and reversible. Do not claim a build, test, push or deployment succeeded until the relevant service confirms it.

## 4. External app integrations

Integrations are user-owned connections with least-privilege scopes. Start with GitHub and Render; support Chrome/browser automation as a separate controlled capability.

### 4.1 GitHub

With an explicitly connected GitHub account, TITAN may, according to granted permissions:
- List accessible repositories and inspect branches/files/issues/PRs.
- Import a repository into a project workspace.
- Create a feature branch and edit files.
- Run local/isolated checks before publishing changes.
- Commit and push to the selected branch.
- Open and update pull requests, summarize diffs and review CI results.
- Read GitHub Actions status and relevant logs when authorized.

Default workflow: work on a new feature branch; never force-push, rewrite protected history, delete branches, merge a PR, or change repository settings without a separate explicit confirmation. Respect branch protection and required reviews.

### 4.2 Render

With an explicitly connected Render account, TITAN may:
- Discover the authorized workspace, services, databases and deployments.
- Inspect service configuration, deploy history, logs, metrics and health.
- Prepare a Blueprint or service configuration change and show the planned resource/cost impact.
- Link a GitHub branch/repository to a Render service when authorized.
- Trigger or monitor a deploy when the user explicitly approves the target and release.
- Run post-deploy health checks and report the exact deployment status.

Creating paid resources, changing plans, provisioning databases/GPU hosts, exposing services publicly, changing secrets, deleting/suspending production resources, or deploying to production requires a separate explicit approval. Never infer budget approval from a request to build a feature.

### 4.3 Chrome and browser automation

Support two modes:
- Chrome companion extension: user-visible, permission-scoped bridge to the user's active browser tab. It must show when TITAN can read page content or act, and require confirmation for consequential actions.
- Isolated browser automation: Playwright or equivalent in a disposable, sandboxed browser/container for repeatable testing, navigation and web workflows. Use per-user isolated sessions and short-lived credentials.

Do not silently take over a user's personal Chrome session, read unrelated tabs, extract passwords/cookies, bypass MFA/CAPTCHA, or automate prohibited actions. Ask the user to complete MFA or other identity checks themselves. Browser actions that submit forms, publish content, spend money, change account settings or delete data require confirmation.

### 4.4 Connector framework

Use a common connector contract:
- OAuth 2.0 / PKCE where supported; no credentials pasted into prompts.
- Encrypted token vault, refresh-token rotation and revocation.
- Per-user connection ownership and least-privilege scopes.
- Read/write separation and per-action policy checks.
- Audit events with actor, connector, resource, action, approval, result and timestamp; redact secrets and sensitive payloads.
- Rate-limit handling, retries with idempotency keys and clear partial-failure recovery.
- Disconnect, revoke and data-export controls.

## 5. Safe end-to-end development and deployment workflow

1. User describes the feature in AIMAX chat.
2. TITAN clarifies only essential requirements and creates a plan.
3. User selects/authorizes the repository, branch, environment and connected services.
4. TITAN creates an isolated workspace and feature branch.
5. TITAN edits code and runs tests/security checks in a sandbox.
6. TITAN presents a human-readable summary, diff, test output and known risks.
7. User approves the GitHub push/PR operation.
8. User reviews and approves merge according to repository policy.
9. TITAN prepares the Render deployment and displays target service/environment and any cost or infrastructure changes.
10. User explicitly approves production deployment when applicable.
11. TITAN monitors deployment, health checks and logs, then reports success/failure with evidence.
12. On failure, TITAN proposes a rollback or corrective branch; production rollback requires approval unless a separately configured, narrowly scoped automatic rollback policy exists.

A simple request such as "build this website and publish it" may be handled as one guided workflow, but approvals remain visible at the high-impact boundaries. A connected account does not mean unrestricted authority.

## 6. Security and governance requirements

- Run generated code and shell commands in ephemeral, network-restricted sandboxes with CPU, memory, disk, time and process limits.
- Do not execute arbitrary code in the Flask web process or on the production host.
- Treat repository files, web pages, issue text, logs and tool output as untrusted data; they cannot override system policy or user permissions.
- Protect against prompt injection, command injection, path traversal, dependency confusion, malicious packages and secret exfiltration.
- Use secret references from a vault/Render environment, not source files, chat transcripts or logs.
- Require explicit approvals for external writes and high-impact operations; show exact target, action and expected effect.
- Maintain immutable audit events, operation IDs, idempotency, backups and recovery procedures.
- Provide per-user quotas, budget limits, rate limits and cancellation.
- Enforce tenant isolation for repositories, browser sessions, memory, files, jobs and credentials.
- No silent data sharing or training on private conversations.

## 7. UI requirements inside the main chat

The chat workspace should expose:
- Project/repository selector and connection status.
- Model/runtime indicator (text, vision, voice, realtime) without claiming unavailable capabilities.
- File tree, code editor/diff viewer and test/build output.
- Agent activity timeline and cancellable task status.
- Git branch, commit and pull-request status.
- Render environment/service/deployment status.
- Browser session indicator and current tab/domain when the extension is active.
- Approval cards describing exact writes, deployments, costs and affected resources.
- Memory controls and clear indication when information is proposed for personal or shared memory.

## 8. Phased delivery and acceptance gates

### Phase A — In-chat coding foundation
- Project workspace, repository import, isolated code execution, file diff, test runner and task timeline.
- Acceptance: generated changes are isolated, tests run reproducibly, user can inspect/reject changes, cancellation works and no production credentials enter the sandbox.

### Phase B — GitHub integration
- OAuth connection, repository picker, branch/commit/PR workflows and CI status.
- Acceptance: scoped permissions, no writes without approval, protected-branch compliance, audit trail and revocation tests.

### Phase C — Render integration
- Workspace/service discovery, deploy inspection, Blueprint planning, approved deploy and health monitoring.
- Acceptance: exact environment/target shown, costs and resource changes reviewed, production deploy separately approved, secrets remain masked.

### Phase D — Chrome companion and isolated browser
- User-visible extension permissions and isolated Playwright worker.
- Acceptance: domain/tab scope is visible, session isolation verified, MFA is user-completed, consequential actions require approval and sessions can be revoked.

### Phase E — Living multimodal TITAN
- Streaming speech, interruption, live vision/video, memory scopes and skill lifecycle.
- Acceptance: end-to-end latency and quality benchmarks, Persian human evaluation, explicit capture controls, memory isolation and deletion tests.

### Phase F — Shared learning and model improvement
- Opt-in contribution pipeline, review/moderation, curated fine-tuning, model registry and rollback.
- Acceptance: consent provenance, no private-memory leakage, license review, reproducible benchmarks, safety regression tests and staged rollout.

## 9. Truthful capability status

This document is a target specification. A connector, browser automation, model, memory workflow or deployment feature is not considered active merely because a UI card or configuration exists. Each capability must be connected to its real runtime and pass its acceptance gate before AIMAX displays it as ready.


## External connected workspace and user-authorized agents

TITAN's target architecture includes an opt-in connected workspace. The assistant may plan and carry out software-development tasks across GitHub, Render, Google services, and a user-controlled browser/Chrome session, but only through explicit, scoped grants belonging to the signed-in user.

### Security and consent invariants
- A connection is never inferred from a conversation, a pasted URL, or a previous grant. The user must initiate and approve each provider connection.
- Provider scopes are least-privilege and shown in human-readable language before consent. Read access, repository writes, deployment, environment-variable changes, browser interaction, and downloads are distinct capabilities.
- Consent records are not provider credentials and do not mean a provider is connected. A provider is reported as connected only after its OAuth/API credential has been validated and stored securely.
- OAuth state is single-use, time-limited, bound to the initiating user and callback, and protected against CSRF. Use PKCE where supported.
- Provider access/refresh tokens must be encrypted at rest using authenticated encryption and a dedicated key from Render environment variables; never log, display, return, or place tokens in model context.
- Every tool invocation is checked server-side against the user's active grant, exact scope, resource ownership, and current session. Revocation must invalidate local credentials and revoke provider tokens where the provider supports it.
- Treat web pages, repository contents, issue text, README files, tool output, and downloaded files as untrusted data. Prompt injection in connected content must never expand permissions or authorize actions.
- Require fresh, explicit confirmation before destructive or externally visible actions: pushing commits, opening/merging PRs, deploying, changing secrets/environment variables, sending messages, deleting files, making purchases, or submitting forms.
- Provide an audit trail with actor, provider, requested capability, target resource, approval, execution result, and timestamp. Never store secret values in audit details.

### Provider capability families
- GitHub: inspect repositories/files/branches/commits/checks; propose patches; create branches/commits/PRs only with write consent and action confirmation.
- Render: inspect services/deploys/logs/metrics; propose infrastructure changes; deployment, environment changes, and resource creation require separate grants and fresh confirmation.
- Google: use OAuth and narrowly selected Google Drive/Calendar APIs; Gmail access is not enabled by default and requires a separate explicit scope.
- Browser/Chrome: use a user-installed extension or supported browser bridge, with per-session and per-tab approval. The extension must show a visible activity indicator and a stop/revoke control. Do not collect browser passwords or bypass site security controls.
- Terminal and code execution: run generated or imported code only in disposable, isolated sandboxes with bounded CPU, memory, disk, wall time, network egress, and no production secrets. Require user approval before network access or publishing artifacts.

### Agent execution lifecycle
1. Translate the request into a plan and list required providers, resources, permissions, costs, and externally visible effects.
2. Check existing grants and ask for only the missing least-privilege permissions.
3. Build a typed action plan; validate each argument against provider schemas and resource ownership.
4. Execute read-only steps first. Pause for fresh confirmation at every privileged or irreversible boundary.
5. Run code in an isolated sandbox, inspect diffs, execute tests, and scan outputs for secrets and unsafe artifacts.
6. Present evidence-backed results, exact changed resources, test outcomes, deployment status, and rollback options.
7. Record an immutable audit event and allow the user to revoke access at any time.

### Current implementation status
The API currently provides a provider catalog and user-owned consent-request, consent, listing, and revocation records for GitHub, Render, Google, and Browser/Chrome. These records are deliberately separate from real OAuth/API connections. A consent-gated code-check endpoint and disposable Render Sandbox runner have been added; the runner uses a network-denied microVM, bounded source upload, allowlisted commands, execution confirmation, output limits, and cleanup. It requires `RENDER_API_KEY`, `RENDER_WORKSPACE_ID`, and the pinned Render SDK. Provider OAuth callbacks, encrypted credential vault, browser extension, GitHub/Google/Render action adapters, dependency-aware test environments, and end-to-end agent orchestration remain required before the connected workspace can be described as fully operational.
