# AIMAX TITAN — scalable multi-provider architecture

TITAN is the shared reasoning and orchestration layer for AIMAX. Specialist assistants add task-specific policies and knowledge while using the same reasoning gateway. Product execution engines remain separate and must report verified outputs.

## Provider pool

Configure `AIMAX_TITAN_PROVIDERS_JSON` in Render Environment. The value is a JSON array with at most 12 providers. Example (replace hosts/models with endpoints you operate):

```json
[
  {
    "id": "self-hosted-primary",
    "base_url": "http://titan-inference.internal:8000/v1",
    "model": "your-instruct-model",
    "runtime": "local",
    "priority": 10,
    "capabilities": ["text", "vision"],
    "timeout_seconds": 90
  },
  {
    "id": "cloud-fallback",
    "base_url": "https://api.provider.example/v1",
    "model": "your-compatible-model",
    "runtime": "cloud",
    "api_key_env": "AIMAX_CLOUD_FALLBACK_KEY",
    "priority": 20,
    "capabilities": ["text"],
    "timeout_seconds": 75
  }
]
```

Secrets are not placed in the JSON. `api_key_env` names a Render environment variable containing the key. If omitted, the key name defaults to `AIMAX_TITAN_API_KEY`. Self-hosted providers should use private networking and `runtime: local`; never expose an unauthenticated inference server to the public internet.

Providers are sorted by ascending priority. The router filters providers by required capability (text or vision), applies bounded retries, and falls through to the next compatible provider on transient network, rate-limit, or server failures. A provider returning a malformed response is not silently treated as success. The legacy single-provider settings remain supported.

## Runtime controls

- `AIMAX_TITAN_PROVIDER_RETRIES`: 1–3 attempts per provider (default 2).
- `AIMAX_TITAN_TIMEOUT_SECONDS`: bounded provider timeout for legacy config.
- `AIMAX_TITAN_MAX_OUTPUT_TOKENS`: output cap (64–32768; default 4096).
- `AIMAX_TITAN_CONTEXT_CHAR_BUDGET`: bounded conversation context budget (8,000–500,000 characters; default 80,000).
- `AIMAX_TITAN_VISION_ENABLED=true`: legacy single-provider vision opt-in. Provider-pool vision capability is declared per provider.

## Guarantees and limitations

- Provider credentials are read server-side and are never returned by status endpoints.
- The status endpoint reports configured provider IDs, model names, capability labels and runtime class, not endpoint URLs or secret values.
- The chat context is bounded and older turns are discarded before the latest user request; system guidance and the newest turn are preserved.
- Conversation history is ordered chronologically before the current user turn.
- Provider failover is request-level. It does not yet provide distributed circuit breakers, token-accurate context packing, streaming, provider billing reconciliation, or global cross-region load balancing.
- Text/vision providers must implement the OpenAI-compatible Chat Completions request/response contract. A provider should only list `vision` if its selected model accepts image URL/data URL message blocks.
- Provider availability in configuration is not proof of quality. Before production, run a representative evaluation set for language quality, tool-use reliability, safety, latency, throughput, cost and failure recovery.

## Evaluation workflow

The fixed multilingual smoke benchmark is in `evals/titan/benchmark.jsonl`. After configuring providers in a secure environment, run `python tools/benchmark_titan.py --confirm-cost` to compare every text-capable provider, or add `--provider <id>` to test one. The runner reports pass rate and latency percentiles without storing prompt/answer text. These are smoke checks, not a substitute for human-reviewed expert benchmarks or independent safety evaluations. Calls may incur provider charges.

## Global-competition roadmap

1. Build a multilingual benchmark and regression suite, including Persian, English, code, math, long-context retrieval, vision and adversarial prompts.
2. Add token-aware context packing and retrieval reranking with citation/grounding checks.
3. Add distributed provider health, circuit breakers, queue-based asynchronous workloads and streaming responses.
4. Add policy-gated tool execution with scoped permissions, confirmations, idempotency and audit logs.
5. Add model-specific adapters for native audio, synchronized audio/video, image and music generation.
6. Add cost/latency/quality routing based on measured benchmark results rather than static assumptions.
7. Train and evaluate AIMAX-owned models using properly licensed data, safety testing and reproducible model/version releases.

A world-class result depends on model quality, compute, data rights, evaluation, security and operations as well as application code. This architecture creates the replaceable routing foundation; it does not claim that external model training or production infrastructure is already complete.
