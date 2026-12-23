# Code review instructions for ai_assistant

Prioritize correctness, security, data integrity, and performance. For each
finding, describe a concrete failure scenario, its impact, and a focused fix.
Skip formatting comments already covered by Black, isort, and Flake8.

## Architecture and Python

- Follow Python 3.12+ conventions. Check type annotations at module boundaries,
  especially for generators, optional values, and structured model output.
- Keep HTTP and SSE handling in `app/api`, Pydantic contracts in `app/schemas`,
  business logic in `app/services`, and queries in `app/repositories`.
- Keep model integrations and workflows in `app/ai`, shared configuration and
  tracing in `app/core`, and SQLAlchemy models and sessions in `app/db`.
- Prefer FastAPI dependencies for request-scoped resources. Flag cached
  objects that retain a database session or conversation state across users.

## API behavior and observability

- Check request validation, response schemas, and provider error handling.
  Preserve HTTP 504 for upstream deadlines and 502 for other Google server errors.
- Check that a failed SSE stream emits an error event without a subsequent
  success event. Cover failures after partial output.
- Flag synchronous database or model calls that block the async event loop.
- Keep Langfuse optional. Flag credentials, raw prompts, retrieved documents,
  or private provider errors exposed in logs, traces, or client responses.

## PostgreSQL and indexing

- Use SQLAlchemy 2.0 patterns and Alembic for schema changes. Check migration
  order, pgvector availability, and preservation of existing rows and embeddings.
- Check transaction boundaries, rollback behavior, session lifetime, and
  concurrent indexing. Flag unnecessary queries and missing indexes with a
  concrete example of the affected query.
- Verify that repeated indexing reuses unchanged embeddings, updates changed
  chunks, removes stale chunks, and preserves unique source and position pairs.

## AI, retrieval, and tools

- Check timeout units, total retry attempts, and duplicate side effects on
  retries, especially when an agent creates support tickets.
- Verify embedding dimensions, distance ordering, relevance thresholds, and
  fallback behavior when no relevant chunks are found. Check that returned
  source IDs belong to the retrieved context.
- Treat user input and retrieved text as untrusted. Flag prompt injection
  paths that could disclose data or authorize tool calls. Check that thread IDs
  cannot grant access to another user's conversation.

## Tests

- Look for regression tests for changed behavior, including failure paths.
  Mock external model and embedding calls. Use PostgreSQL with pgvector for
  database behavior and isolate test writes from application data.
- Use `make lint` for static checks, `make test` for unittest discovery, and
  `make check` for both. The integration suite requires PostgreSQL with pgvector.
