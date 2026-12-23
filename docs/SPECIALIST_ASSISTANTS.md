# AIMAX Specialist Assistants

## What is included

- One specialist profile for each of the 28 workspaces currently registered in `static/js/app.js`.
- A shared provider adapter that sends each request to the configured chat-completions-compatible endpoint.
- A workspace-specific system prompt, optional bounded workspace context, request validation and explicit provider error handling.
- An authenticated endpoint: `POST /api/tools/<tool_code>/assistant`.
- A read-only catalog endpoint: `GET /api/tools/assistants`.

## Required server configuration

Set these values as server environment variables (never commit real secrets):

- `AI_API_URL`: full chat-completions endpoint URL supported by your provider.
- `AI_API_KEY`: private provider key.
- `AI_MODEL`: model identifier accepted by that endpoint.
- `AI_PROVIDER`: optional display/provider label.
- `AI_REQUEST_TIMEOUT`: optional timeout in seconds (default 45).

Until URL, key and model are configured, the endpoint returns HTTP 503 with a clear not-configured message. It does not fabricate an answer.

## Authentication and safety

The assistant endpoint requires a signed-in session (`_user_id` from Flask-Login or `user_id` from an auth adapter). Guests receive HTTP 401. The route validates the tool code and message length. API keys stay server-side. Assistant text is advice only: it must not claim that a build, export, payment, deployment or other operation succeeded unless a separate connected tool confirms it.

## Important integration boundary

These assistants provide tool-specialist conversation and planning. They do not themselves generate images, videos, audio, APKs or deploy applications. Those actions require their own real provider/tool adapters and execution routes. The existing `/api/tools/<tool_code>/run` generation endpoint is not implemented by this change.

## Verification

Run:

```bash
python -m compileall -q aimax tests
pytest -q tests/test_specialist_assistants.py
```

The full project test suite must be run after the existing authentication, database and business modules are restored/integrated. This branch does not claim those unrelated modules are complete.
