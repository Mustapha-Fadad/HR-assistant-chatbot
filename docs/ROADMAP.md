# Recommendations for phases 4–10

These are proposals for future iterations. The current iteration leaves the frontend, database access, authentication, dates, monitoring and deployment settings unchanged. Keep demo use isolated to fictional data. Phase 8 requires explicit approval.

## 4. Chat and monitoring

In the [current UI](../solution/app/static/chat.html), changing the persona creates a new session ID but leaves the previous messages and feedback controls on screen. The new conversation button clears messages. A browser check with mocked responses reproduced both behaviors.

- Clear the visible thread and admin panel on identity changes. Cancel pending requests or discard late responses from the previous identity. Test switching employees and roles while a request is in flight.
- Keep the existing FastAPI client. Add a responsive bilingual sidebar, retry, copy, suggestions, accessible loading and error states, explicit refusals, clarifications and quality warnings. Preserve feedback and expandable citations with filename, section and page when available.
- The API lacks a history listing endpoint. Design a server-authorized list and detail contract before adding saved conversations. Scope reads to the verified employee, role and session. Keep answers as escaped text, disallow external media and check authorization on the server before returning technical SQL details.
- Keep the dashboard separate. Show aggregate counts, averages, percentiles, error and refusal rates, SQL and document quality, feedback and fairness with sample sizes. Distinguish unavailable data from zero.

## 5. Connection pooling

[Assistant](../solution/app/assistant.py) opens four long-lived connections, [Memory](../solution/app/memory.py) opens another, and a lock covers much of a turn. [Retrieval](../solution/rag/retriever.py) initializes vector adaptation and HNSW settings on its connection. Monitoring currently borrows the memory connection.

1. Measure current throughput, p50, p95, open connections and failures at fixed concurrency with a repeatable model stub. Record the machine, corpus, model configuration and warmup.
2. Introduce a bounded API-role pool with configurable sizes and acquisition timeout in the FastAPI lifespan. Keep ingestion and administration separate. Configure pgvector per connection and close the pool on shutdown.
3. Acquire a connection around each database operation. Keep identity, role, read-only state and statement timeout inside the same transaction as [SQL execution](../solution/app/secure_sql.py). Release connections before model calls. Verify rollback after exceptions, disconnects and cancellations.
4. Alternate fictional identities on a one-connection pool, then test parallel users, feedback and monitoring. Check for stale identities and compare the same workload before reducing lock coverage.

## 6. Memory and caches

Individual history deques are bounded. The number of keys in `sessions` and entries in `messages` can grow indefinitely. Keep PostgreSQL authoritative and bound both maps by size and expiry. Synchronize eviction and lookup, retain ownership checks on feedback after eviction, and avoid caching raw HR rows. Refresh affected knowledge entries after review or withdrawal. Track hits, misses, evictions, size and process memory under load before considering Redis.

## 7. Reference date

The [answer builder](../solution/app/answer.py), privacy allowlist, [SQL prompts](../solution/nl2sql/pipeline.py), seed glossary, [quality checks](../solution/data_quality.py) and [database views](../solution/db/init/06_scope_sessions.sql) depend on the fictional calendar. Preserve `DATE_MODE=fixed` and `REFERENCE_DATE=2026-12-01` as proposed defaults. Resolve the date once per request or batch, with an explicit timezone for system mode. Pass it consistently to SQL through a migration that also covers the views defined in `03_security.sql`.

Distinguish policy-specific dates from today's date. Check year boundaries, anniversaries, salary changes and cache invalidation. Replay historical fixtures only with the fixed calendar and keep the original questions, business rules and datasets intact.

## 8. Authentication migration, pending approval

[Authentication](../solution/app/auth.py) currently supports self-asserted demo identities and signed, expiring local tokens. The [HTTP routes](../solution/app/main.py) check body identities against token claims. Administrative monitoring checks apply in token mode.

1. Inventory protected routes and agree on a trusted employee and role mapping, session lifetime, revocation and logout. Keep local demo mode available.
2. For deployment, prefer an existing organization identity provider if available. Verify the issuer, audience, signature and expiry server-side, map the subject to approved HR roles, and reject conflicting client identity fields. Preserve the existing API shape and database restrictions.
3. Require verified admin access for monitoring and knowledge review. Test missing, expired and mismatched credentials, role changes and logout. Validate the migration on fictional data before enabling it for deployed clients.

## 9. Monitoring and performance

[Monitoring](../solution/app/monitoring.py) already aggregates route and stage timings. Extend the existing traces with a request ID and separate timings for input checks, routing, reformulation, embedding, dense and keyword search, reranking, SQL generation, validation and execution, answer generation, output checks and total latency. Record actual token usage, label cost estimates with their pricing basis and mark missing values unavailable.

Keep operational logs separate from conversation storage. Allowlist fields, omit raw prompts and results, set retention periods and distinguish live requests from replays. Report cache performance and errors with sample counts.

For context, the [historical retrieval tuning run](../solution/benchmarks/retrieval_report.json) recorded p95 of 3,330 ms at a maximum length of 512 and 706 ms at 256 with ten candidates. MRR was 0.9524 in both cases. Recall@5 changed from 0.9911 to 0.9821. These measurements compare retrieval configurations in one report. They cannot establish a current end-to-end speedup.

## 10. Deployment preparation

The [image health check](../solution/Dockerfile) checks for an HTTP response. [Compose](../solution/docker-compose.yml) gates startup on database health and successful bootstrap. Test a separate readiness probe that checks warmed models and required database objects. Validate environment values before startup, review CPU dependency locks and build caching, and separate local port publishing, writable caches and deployment credentials.

Document graceful shutdown, backup and restore of application state and learned knowledge, and how to test [migrations](../solution/bootstrap.py) on both fresh and restored databases. Rehearse recovery on a disposable copy and preserve existing volumes.
