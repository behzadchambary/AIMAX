# AIMAX Chat Personality & API Contract

## Conversation personality
- Default: warm, familiar, respectful, naturally conversational and lightly humorous.
- Humor should be situational and occasional. Never force a joke into every reply.
- Keep answers clear and useful; do not sacrifice accuracy for a punchline.
- When the user asks for a serious, formal, urgent, or sensitive answer, immediately stop joking and respond directly and respectfully.
- Match the user's language. Preserve the existing account, permissions, safety, privacy and tool-access rules.
- Do not claim an action, generation, payment, upload or deployment succeeded unless the corresponding backend/provider confirms it.

## UI behavior added
- Dedicated chat workspace with message bubbles, composer, suggested starters and new-chat control.
- Conversation tone selector: friendly/playful, friendly/balanced (default), and serious.
- Enter sends; Shift+Enter inserts a new line.
- Home-page prompt is routed into the dedicated chat workspace.
- Chat UI uses the black/deep-blue/neon-blue palette and supports RTL.
- Conversation history in this UI currently exists only for the lifetime of the loaded page. Persistent cross-device history requires the authenticated backend.

## Required server integration (not yet implemented in this branch)
The frontend posts to `POST /api/chat` with JSON:
```json
{
  "message": "user message",
  "conversation": [{"role":"user","content":"..."}],
  "tone": "balanced",
  "language": "fa",
  "response_style": "warm, respectful, naturally conversational; use light situational humor when appropriate; never force jokes; switch to serious and direct when requested"
}
```
The server must:
1. Authenticate the user and enforce rate limits and message-size limits.
2. Select a configured chat-capable AI provider; never expose provider secrets to the browser.
3. Apply the personality rules as a server-side system instruction (do not trust client tone text as a security boundary).
4. Validate and bound conversation history, then persist it for signed-in users using the existing project/account data model.
5. Return JSON such as `{"ok":true,"reply":"..."}`.
6. Return a clear non-2xx error when no provider is configured; do not fabricate an AI answer.
7. Keep existing safety, privacy, moderation, admin permissions and tool-execution confirmation rules unchanged.

## Release status
The chat interface and frontend request contract are committed to the feature branch. Live AI conversation, server-side personality enforcement and persistent chat history remain pending until the backend chat route and a real provider are connected and tested.
