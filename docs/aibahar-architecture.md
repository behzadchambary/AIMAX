# AIBahar — AIMAX-owned intelligence architecture

## Purpose

AIBahar is the product name for AIMAX's coordinated, self-hosted intelligence
system. It is not a claim that every model is already trained or operational.
The existing TITAN local runtime is retained as the first text-inference
component during the transition; existing routes and user data are not removed.

## Ownership and independence policy

- AIMAX owns the orchestration code, tool contracts, evaluation sets, prompts,
  adapters, training recipes, and any weights produced by AIMAX.
- Base-model weights may only be used when their exact license permits the
  intended use, modification, redistribution, and commercial deployment.
  Third-party notices and model provenance must be recorded per artifact.
- Production inference must not silently fall back to a paid external AI API.
- Network research, package/model downloads, OAuth, payment, and user-requested
  integrations are separate platform functions; "self-hosted AI" does not mean
  the whole web platform can work without the internet.
- Capabilities are reported as unavailable until their runtime is configured
  and an end-to-end test passes. A registry entry is not a working engine.

## Runtime layers

1. **AIBahar Core** — request validation, policy enforcement, routing, budgets,
   job coordination, observability, and capability reporting.
2. **Shared intelligence services** — identity/persona, context assembly,
   consent-aware memory, retrieval, model registry, evaluation, and versioning.
3. **Specialist engines** — independently deployable model/runtime adapters for
   each tool family.
4. **Artifact pipeline** — isolated generation/build workers, private object
   storage, preview, export, malware scanning, and provenance.
5. **Training factory** — curated/licensed datasets, deduplication, PII and
   safety filters, supervised fine-tuning, preference optimization where
   justified, evaluation gates, model cards, and rollback.

## Specialist engine plan

| Engine | AIMAX tools | Initial responsibility | State |
|---|---|---|---|
| Bahar Chat | main chat, admin assistant | local text reasoning | Existing TITAN runtime retained; AIBahar adapter not yet wired |
| Bahar Code | Code Assistant | code generation/review/test planning | Planned |
| Bahar Game | Game Studio | game design, asset plans, project generation | Planned |
| Bahar Web | Website Builder, SEO Studio | site generation and validation | Planned |
| Bahar App | App Builder | app scaffolding and build pipeline | Planned |
| Bahar Image | Image Studio | image generation/editing | Planned |
| Bahar Video | Video Studio | storyboard, generation and editing pipeline | Planned |
| Bahar Audio | Music & Voice, Voice Assistant | speech/music/audio pipeline | Planned |
| Bahar Content | Content Studio, Marketing Studio | writing and campaign production | Planned |
| Bahar 3D | 3D Studio | 3D assets/scenes | Planned |
| Bahar Data | Data Analysis, OCR, File Analyzer | extraction and data workflows | Planned |
| Bahar Research | Web Search, Research Studio, Translation | evidence, retrieval, localization | Planned |
| Bahar Workflow | AI Workflow, Automation Studio | safe workflow planning/execution | Planned |
| Bahar Docs | Document Creation, Presentation Studio, Export Center | document/slide/export pipeline | Planned |
| Bahar Knowledge | Smart Memory, Education, Business | memory, learning and business support | Planned |
| Bahar Platform | Project Workspace, Model Center | project/version and model management | Planned |

The catalog contains 28 user-facing tools. Each tool must keep its own page,
assistant context, settings, history, permissions, and output validation even
when it shares a specialist engine.

## Build order

- Phase 0: establish contracts, status reporting, security boundaries and tests.
- Phase 1: connect AIBahar Core to the existing local text runtime without
  breaking TITAN routes; ship chat first only after end-to-end validation.
- Phase 2: code, website and document project pipelines.
- Phase 3: image, audio, video, 3D and game engines on suitable private compute.
- Phase 4: data/research/workflow engines and the remaining tool adapters.
- Phase 5: train and evaluate AIMAX-owned adapters/weights; replace base
  components only when quality, license, safety and performance gates pass.

## Hardware reality

An 8 GB Android phone can run small quantized inference models for development
and smoke tests. It cannot train a competitive foundation model or reliably
host all 28 production engines. Training and high-throughput media generation
need suitable GPU machines. A self-hosted GPU node can be AIMAX-controlled,
but availability, electricity, storage, bandwidth and maintenance still cost
resources. Do not promise zero cost or 24/7 availability.

## Required release gates

- Unit and integration tests pass.
- No external AI provider fallback is reachable.
- Tool-to-engine routing is explicit and allowlisted.
- Model license, source, checksum, quantization and provenance are recorded.
- Prompt injection, file handling, sandbox and authorization tests pass.
- Output files are real, validated, stored and downloadable before claiming
  generation succeeded.
- Capability status changes to usable only after a real end-to-end test.
