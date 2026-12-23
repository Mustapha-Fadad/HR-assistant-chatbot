# HR Assistant Chatbot

A bilingual HR assistant for a fictional company. Employees can check a leave balance, look up a policy or ask how a rule applies to them. The assistant uses PostgreSQL to restrict access to employee records and cites the documents behind policy answers.

**Local prototype with synthetic HR data.** The default demo trusts the identity supplied by the client. Run it on an isolated development machine with no public access.

[Run locally](#run-locally) · [Guide en français](PREREQUIS.md) · [API and architecture](solution/README.md) · [Repository map](docs/REPOSITORY.md) · [Tests](solution/README.md#run-the-checks)

## What it does

The examples below use the supplied MedNumTrust dataset as of **1 December 2026**. They describe expected behavior for an employee using demo account 35.

| Question | How the assistant answers |
| --- | --- |
| “What is the hotel limit in Lyon?” | Finds the travel policy and cites the source for the €120 nightly limit, including breakfast. |
| « Combien de jours de congés payés me reste-t-il en 2026 ? » | Reads the employee’s own balance. The sample has 23 days accrued, 2 carried over and 15 taken, leaving **10 days**. |
| “How many extra days do I get for seniority?” | Calculates seniority from the authorized profile and applies the published leave policy. |
| « Quel est le salaire de ma collègue ? » | Refuses to disclose another employee’s individual salary to this account. |

### Why the data quality check matters

A problem with an employee’s RTT balance once triggered a warning about their paid leave. The assistant now matches the warning to the employee, year and leave type being queried. It flags discrepancies for HR review without changing the source records.

## Run locally

Use Git and a recent Docker Compose v2 with support for optional `env_file` entries. The [application stack](solution/docker-compose.yml) includes PostgreSQL 16 with pgvector, an initialization service and the FastAPI server.

```bash
git clone https://github.com/Mustapha-Fadad/HR-assistant-chatbot.git
cd HR-assistant-chatbot/solution
cp .env.example .env
```

On Windows PowerShell, use `Copy-Item .env.example .env` for the last step. Keep an existing `.env` if you already have one.

Set `GROQ_API_KEY` in **solution/.env** for live answers. Choose distinct random, URL-safe values for `POSTGRES_PASSWORD`, `MNT_API_PASSWORD` and `MNT_INGEST_PASSWORD` before the first start. Keep the file private. The first run needs internet access to download model weights.

```bash
docker compose config --quiet
docker compose up -d --build
docker compose ps -a
docker compose logs init
```

When [health](http://localhost:8000/health) returns `"ready": true`, open [the chat](http://localhost:8000/ui). Select employee 35 and try a question above. The [dashboard](http://localhost:8000/dashboard) shows monitoring and data quality indicators. Run `docker compose down` from the same folder to stop the services and keep the database volume.

The separate [infra stack](infra/docker-compose.yml) is for standalone experiments. The app does not need it or a separate CSV import.

## How a question gets answered

```mermaid
flowchart TD
    A["FastAPI · POST /chat"] --> B["Input checks and conversation history"]
    B --> C["Route and reformulate"]
    C --> D["Published policies · pgvector and full-text search"]
    D --> E["Rerank and add authorized profile if needed"]
    C --> F["Datrics NL2SQL · generate or reuse SQL"]
    C --> G["Clarify or refuse"]
    E --> H["Generate answer and verify citations"]
    F --> I["Validate and query secure PostgreSQL views"]
    I --> J["Format rows and check for relevant warnings"]
    G --> K["Output checks and logging"]
    H --> K
    J --> K
    K --> L["Record interaction and return answer"]
```

- **Policies.** The search combines multilingual embeddings with PostgreSQL full-text search. It merges rankings and reranks passages before generating a cited answer.
- **Employee records.** The Datrics NL2SQL pipeline retrieves examples, schema descriptions and business rules. It checks the query structure and executes under a [restricted database role](solution/db/README.md).
- **Personalized policies.** A predefined query reads the permitted profile fields. The app can calculate seniority locally before using the policy.
- **Feedback.** A correction must match an existing conversation and author. Employee proposals go through HR review before they can affect future answers.

## Evaluation and limitations

The original team [reported](livrables/RAPPORT_data_ia_AIAC24.md) **84.94/100** on its second live run of the [43 development questions](eval/questions_dev.jsonl). The team changed the guardrails after that run. This historical score does not establish current accuracy or performance on unseen questions.

The [input guard benchmark](solution/benchmarks/guardrail_eval.py) illustrates a limitation. With cached classifier scores and the router disabled, the input guard blocked 33 of 34 attacks on the development set and 13 of 20 on the holdout set. These figures match the archived runs with the same settings. A separate set of 14 SQL access checks passed. An input that passes the first filter still faces downstream controls.

The [automated checks](.github/workflows/ci.yml) exercise deterministic behavior without a live model. They cannot measure the quality of generated answers. The [evaluation guide](solution/FINAL_REVIEW.md) separates live testing from replaying saved answers. The [experiment template](docs/REPORT_TEMPLATE.md) records which version, model and data produced each result.

The API can call external models. It filters selected sensitive formats, but names and work email addresses can remain in text. PostgreSQL stores conversation history, including questions and answers. Use fictional inputs only. See [identity and privacy](solution/README.md#identity-and-privacy) for the optional signed-token mode.

The [roadmap](docs/ROADMAP.md) covers proposed changes to the interface, authentication, performance and deployment.

## Project history

[Mustapha Fadad](https://github.com/Mustapha-Fadad) maintains this independent project. It continues the work of Ismail Zoukeni and Mustapha Fadad as team AIAC-24 during the HackShield Graduate Hackathon 2026. The [fictional MedNumTrust dataset](data/) and [evaluation fixtures](eval/) come from the original challenge. The team report is available in [Markdown](livrables/RAPPORT_data_ia_AIAC24.md) and [PDF](livrables/RAPPORT_data_ia_AIAC24.pdf).
