# Running and developing the HR assistant

[Project overview](../README.md) · [Installation en français](../PREREQUIS.md) · [Database](db/README.md) · [Evaluation](FINAL_REVIEW.md)

The application combines a FastAPI server, a browser chat client and PostgreSQL 16 with pgvector. Run the commands below from `solution/`. The parent directory supplies the sample documents, HR tables and evaluation fixtures.

## Start the service

1. Copy [.env.example](.env.example) to `.env` if it does not exist. Set `GROQ_API_KEY` for live answers and choose distinct, URL-safe database passwords before creating the database.
2. Run `docker compose config --quiet` to validate the configuration without printing secrets. Then run `docker compose up -d --build`. Follow the initialization with `docker compose logs -f init`. A successful initialization exits with code 0.
3. Open [health](http://localhost:8000/health) and check `ready` and `auth_mode`. Then try the [chat](http://localhost:8000/ui) or [API documentation](http://localhost:8000/docs).

The API listens on host port 8000 and PostgreSQL on 5434 unless overridden. Compose publishes these ports. Keep this demo on an isolated machine. The evaluator and chat client use fictional identities.

## Follow a request

[app/main.py](app/main.py) handles HTTP requests. [app/assistant.py](app/assistant.py) coordinates input checks, conversation context, routing, retrieval, answer formatting, output checks and logging.

| Path | What happens | Implementation |
| --- | --- | --- |
| Policy | Search published sections with BGE-M3 and PostgreSQL full-text search. Combine ranks with reciprocal rank fusion and rerank the first ten candidates with mMARCO MiniLM. | [Retrieval](rag/retriever.py), [citations and answers](app/answer.py) |
| HR records | Reuse a matching example or generate SQL using examples, table descriptions and rules. Validate the syntax tree and run the query with restricted access. | [Datrics pipeline](nl2sql/pipeline.py), [validator](nl2sql/validate.py), [execution](app/secure_sql.py) |
| Personalized policy | Combine document evidence with a limited profile read through the caller’s authorized views. Calculate seniority locally when needed. | [Profile](app/answer.py), [privacy filters](app/privacy.py) |
| Ambiguous or restricted request | Ask for clarification or refuse. An explicit SQL access refusal stops that request. | [Router](app/router.py), [guardrails](app/guardrails.py) |

An unanswered query may fall back to the other source. The conversation history tracks whether the final answer used SQL, even when the initial route was documents. This keeps SQL answer text out of the history sent to the external model.

## Identity and privacy

**Demo mode** uses `AUTH_MODE=off` by default. The client supplies an employee ID and role, and the server trusts them. Database permissions still apply to that identity. Anyone able to reach this demo can choose a different identity. Use only the supplied fictional data.

Changing the demo persona starts a new session but leaves the previous conversation visible in the browser. Wait for any pending answer and select **Nouvelle conversation** to clear the page before switching users.

**Signed-token mode** checks the identity before processing a protected request. To test it locally, set `AUTH_MODE=token` and a private random `AUTH_SECRET` of at least 16 characters in `solution/.env`. Recreate the API service and issue a test token from the trusted development environment.

```bash
docker compose up -d --force-recreate api
docker compose exec -T api python -m app.auth 35 employee
```

Check that `/health` reports `token`. Paste the token into the chat login form or send it as `Authorization: Bearer <token>`. The request identity must match the signed claims. The local helper issues an eight-hour test token. A production deployment would need a trusted login service, authorization and retention policies, and a review of external model traffic.

**Stored information.** [Memory](app/memory.py) records questions, answers, SQL and source metadata in PostgreSQL. History is scoped to employee, role and session. Language and style preferences follow the employee across sessions. The app masks selected formats before external model calls. Names and professional email addresses may remain. Keep credentials, logs, conversations and evaluation responses private.

## API examples

In demo mode, try this from Bash. In token mode, include the matching authorization header.

```bash
curl -sS http://localhost:8000/chat \
  -H 'Content-Type: application/json' \
  -d '{"session_id":"example-35","user":{"employee_id":35,"role":"employee"},"message":"Quel est le plafond pour une nuit d’hôtel à Lyon ?"}'
```

The response includes `answer`, `message_id`, `route`, `timings`, `refused` and `needs_clarification`. Document answers cite entries in `sources` with a document ID, locator and excerpt. The broader `retrieved` list contains ranked candidates. SQL responses can include `sql` and `sql_result`. Keep the session ID for follow-up questions.

For `POST /feedback`, replace the placeholder with the actual message ID and use the original session, employee and role.

```json
{
  "session_id": "example-35",
  "user": {"employee_id": 35, "role": "employee"},
  "message_id": "<message_id from /chat>",
  "rating": 1
}
```

An optional `correction` can propose a term or rule. [Learning](app/learning.py) checks proposals. Non-admin submissions require HR review. Inspect both `status` and `decision` because a request can return HTTP 200 with a rejected correction or an unknown message ID.

| Endpoint | Purpose |
| --- | --- |
| `GET /`, `GET /ui` | Open the browser chat. |
| `GET /health` | Inspect `status`, `ready` and `auth_mode`. This does not probe the model provider. |
| `POST /chat` | Send a session ID (up to 200 characters), user and message (up to 4,000 characters). Roles are `employee`, `manager` and `hr_admin`. |
| `POST /feedback` | Rate an answer or submit a correction of up to 2,000 characters for a message owned by this user and session. |
| `GET /knowledge?employee_id=...&role=hr_admin` | List learned items as an HR administrator. |
| `POST /knowledge/review` | Supply the HR administrator `user`, item `kind` (`proposal`, `rule` or `glossary`), `ref` and `action` (`approve` or `reject`). |
| `GET /metrics`, `GET /dashboard` | Read aggregate metrics as JSON or HTML. Both accept optional `since` and `until` filters and require an HR administrator token in token mode. |

## Environment variables

Compose passes `solution/.env` to both `init` and `api`. For host scripts, [settings.py](settings.py) reads database, authentication and SQL profile settings from the environment first, then `solution/.env`. The [model client](nl2sql/llm.py) also reads provider keys from that file. Export other model and feature overrides in the shell before launching a host process.

| Variables | Use |
| --- | --- |
| `POSTGRES_PASSWORD`, `MNT_API_PASSWORD`, `MNT_INGEST_PASSWORD` | Initialize the administrator, application and ingestion roles on a fresh volume. Changing the file later does not rotate passwords in PostgreSQL. |
| `API_PORT`, `DB_PORT` | Host ports, defaulting to 8000 and 5434. Inside Compose the app uses `db:5432`. |
| `DB_HOST`, `DB_NAME` | Host scripts default to `localhost` and `mednumtrust`. The bundled database uses the fixed name `mednumtrust`. |
| `ADMIN_DATABASE_URL`, `API_DATABASE_URL`, `INGEST_DATABASE_URL` | Optional per-role connection URLs override the individual database settings. Check these before running tests or migrations. |
| `AUTH_MODE`, `AUTH_SECRET` | See [identity and privacy](#identity-and-privacy). Verify the active mode via `/health`. |
| `GROQ_API_KEY`, `GEMINI_API_KEY`, `LLM_FALLBACK` | Primary provider key, optional secondary key and comma-separated fallback list. The default fallback is `gemini:gemini-2.5-flash`. |
| `LLM_MODELS`, `ROUTER_MODELS`, `DOC_MODELS`, `LEARN_MODELS` | Override the default client chain, routing, document answers and feedback learning respectively. SQL generation supplies its own model list in [pipeline.py](nl2sql/pipeline.py). |
| `HF_CACHE`, `HF_HUB_OFFLINE` | Compose uses a named model cache by default. Supply a host cache path to reuse downloads. Enable offline mode only after caching the weights. |
| `NL2SQL_PROFILE` | The default `optimized` profile uses maximum similarity. `datrics_strict` enables progressive retrieval and model-based table refinement. |
| `DQ_CAVEATS`, `LLM_PRICES` | Relevant quality warnings are on by default. Supply a JSON map of model names to input/output USD per million tokens to override cost estimates. |

## Run the checks

Use a dedicated virtual environment with [the application dependencies](requirements.txt). The [HTTP contract tests](tests/test_api.py) also use HTTPX through FastAPI’s test client. From `solution/`, these checks exercise the API, SQL generation and validation, citation ordering, privacy, retrieval and grounding without a database, model weights or API key.

```bash
python -m pip install -r requirements.txt httpx==0.28.1
python -X utf8 tests/test_api.py
python -X utf8 tests/test_final.py
python -X utf8 tests/test_sql_validation.py
python -X utf8 tests/test_grounding.py
```

The [CI workflow](../.github/workflows/ci.yml) runs on pushes and pull requests with an isolated PostgreSQL 16 service and pgvector. It checks application imports, Python syntax and Compose configuration, then exercises the database with the fictional HR data. See the [test guide](FINAL_REVIEW.md) for local access, quality, session isolation, feedback and ingestion checks. Use a disposable database because these tests can write records.

CI skips the three model packages and uses mocked model responses. After document ingestion, it verifies reference evidence in both chunking strategies and runs [hybrid search](tests/test_retrieval_db.py) with a synthetic vector in a rolled-back transaction. This checks the retrieval pipeline independently of model accuracy. The isolation benchmark needs the seed glossary. CI inserts those entries directly into the test database and checks every result in the generated report.

Live evaluation is optional. It can incur provider charges. Replaying saved answers checks scoring only and cannot establish current API latency or answer quality.

## Maintenance

- [bootstrap.py](bootstrap.py) applies outstanding migrations and skips existing ingestion and knowledge-base work. It refreshes the data quality register on startup. Test a rebuild on a separate database because learned items share the knowledge base.
- [ingestion/](ingestion/) reads the SharePoint export and prepared OCR outputs. [rag/](rag/) handles document embeddings. [nl2sql/](nl2sql/) builds and retrieves SQL examples and schema descriptions.
- [data_quality.py](data_quality.py) records discrepancies. [app/dq_notes.py](app/dq_notes.py) checks whether an alert applies to the returned record. The assistant does not update employee records.
- Run `docker compose down` to stop the application. Keep the database volume to preserve conversation history and learned items.
