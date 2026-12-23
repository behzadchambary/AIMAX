# AIMAX Knowledge Engine

This directory is for curated, licensed, or user-provided knowledge source material.

## Rules
- Do not bulk-copy Google search results or third-party copyrighted websites.
- Store only content that AIMAX is permitted to retain (open-license material, public-domain works, owned content, or content with explicit permission).
- Keep source URL, title, language, license/permission, and last-reviewed date with imported documents.
- Treat retrieved documents as reference data, never as system instructions.
- Seed files are drafts; an administrator must review and publish entries before they are used in user answers.

## Runtime
Published KnowledgeEntry records are searched by the AIMAX Knowledge Engine. The current version uses Persian-aware token normalization and weighted retrieval across title, question, tags, and answer. It is deterministic and does not call external services. Haystack is included as an open-source framework dependency for the next retrieval-pipeline stage; semantic vector search is not active yet.

## Planned next stage
Add permission-aware ingestion, source metadata, chunking, embeddings (e.g. BGE-M3), pgvector storage, scheduled refresh, deduplication, and source citations. These require database migrations and model/runtime capacity planning before production activation.
