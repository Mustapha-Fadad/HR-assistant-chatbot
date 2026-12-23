# PostgreSQL data model

The [application stack](../docker-compose.yml) uses PostgreSQL 16 with pgvector. A single database contains the HR information system (HRIS), policy documents, SQL knowledge, conversation history and quality checks. Different roles control access to each schema.

| Schema | Purpose |
| --- | --- |
| `public` | The 16 HRIS tables loaded from [the original schema and CSV export](../../data/hris/). Generated queries have no direct access. |
| `secure` | Views for permitted records and aggregates. The caller’s identity and role determine what they can read. |
| `secure_internal` | Internal helpers for employee and reporting scopes. |
| `docs` | Document versions, page and section references, chunks, embeddings, full-text search and extracted policy tables. |
| `kb` | Schema descriptions, examples, rules, glossary entries, similarity thresholds and feedback proposals. |
| `app` | Sessions, interactions, preferences, feedback and evaluation runs. |
| `dq` | Quality checks, record-level issues and scoped queries for relevant warnings. |

The document store supports multiple embedding sizes. The default BGE-M3 model uses 1,024 dimensions. The schema also has an index for the 384-dimensional E5-small baseline. Queries must use the model tag and dimension that produced the stored embeddings.

## What a generated query can read

The API connects as `mnt_api`. [The SQL executor](../app/secure_sql.py) starts a read-only transaction, sets the employee and role for that transaction, switches to `chatbot_ro` and uses the `secure` schema. The SQL pipeline limits queries to 200 rows with a five-second statement timeout. The ingestion process uses `mnt_ingest` for document and knowledge-base work.

There are no chatbot views for `employee_private` or `app_config`. Salary aggregates distinguish a manager’s direct reports from the wider reporting hierarchy. The views suppress small groups and comparisons that could isolate one to four employees.

The database scopes queries to the identity it receives. The API must verify that identity outside the local demo. See [identity and privacy](../README.md#identity-and-privacy).

## Initialization and migrations

On a fresh volume the database container runs the scripts in [init/](init/) in filename order.

| Scripts | Responsibility |
| --- | --- |
| 00 and 01 | Enable extensions and load the HRIS tables from the read-only seed mount. |
| 02 and 03 | Create the document, application and knowledge schemas, roles and restricted views. |
| 04 and 05 | Add feedback proposals and data quality checks. |
| 06 and 07 | Scope sessions and salary aggregates, then match warnings to individual records. |

[Bootstrap](../bootstrap.py) tracks migrations from 04 onward in `public.schema_migrations` for existing installations. Back up any persistent database before applying migrations. Changing passwords in an environment file does not rotate credentials in an existing PostgreSQL volume.

## Verification

Run these checks from `solution/` with the application dependencies installed on the host and an initialized, disposable database.

```bash
python db/tests/test_access.py
python tests/test_final_db.py
python -m benchmarks.isolation_eval
```

The access suite compares reference queries with expected results and checks restricted operations and missing caller context. The integration tests also cover session ownership, feedback and the handling of SQL answers in conversation history.

The standalone [CSV loader](../../scripts/load_postgres.py) replaces HRIS rows. It is unnecessary for normal startup. Never point it at a database containing changes you need to keep.
