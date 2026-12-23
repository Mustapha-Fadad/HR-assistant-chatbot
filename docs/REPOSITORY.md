# Repository map

Run the [application](../solution/README.md) from `solution/`. Its Python modules import each other from there. Several tools also resolve paths relative to the repository root, so keep the two data directories separate.

## What depends on what

| Location | Purpose and dependencies |
| --- | --- |
| [data/](../data/) | Original fictional HRIS schema, CSVs and SQLite reference, policy export, NL2SQL examples, dictionary and business rules. Compose mounts the source files read-only. |
| [solution/db/init/](../solution/db/init/) | PostgreSQL startup scripts load the HRIS and define the document store, knowledge base, permissions, application state and quality tables. [bootstrap.py](../solution/bootstrap.py) applies pending migrations numbered 04 onward. |
| [solution/ingestion/](../solution/ingestion/), [rag/](../solution/rag/), [nl2sql/](../solution/nl2sql/) | Bootstrap extracts documents, embeds chunks, builds the Datrics knowledge base and runs [quality checks](../solution/data_quality.py). The API uses the same retrieval and SQL packages for questions. |
| [solution/data/](../solution/data/) | Supplied OCR outputs and references, chunks, embedding archives and model caches. Compose mounts this directory read-write. Keep it in place for initialization and reproducible experiments. |
| [solution/app/](../solution/app/) | FastAPI routes, UI, identity checks, conversation memory, guardrails, SQL execution, answers, feedback and monitoring. Database settings come from [settings.py](../solution/settings.py). |
| [solution/benchmarks/](../solution/benchmarks/), [eval/](../eval/) | Standalone experiments, question sets and historical snapshots. The NL2SQL and feedback benchmarks import the comparison function from `eval/evaluate.py`. The evaluator can call a running API or score saved responses. |
| [solution/tests/](../solution/tests/), [db/tests/](../solution/db/tests/), [ingestion/tests/](../solution/ingestion/tests/) | Run from the checkout using the [verification guide](../solution/FINAL_REVIEW.md). Use a disposable database for integration checks. |

The [Docker build context](../solution/.dockerignore) excludes tests, notebooks, benchmarks, local settings and generated files. [Compose](../solution/docker-compose.yml) supplies the source data, writable caches, logs and model storage at runtime. The app and bootstrap work without importing benchmark code.

## Keep new runs separate

- [reports.py](../solution/reports.py) writes fresh reports under `solution/results/benchmarks/` by default. Repeating a run can replace its last local result. Save comparisons in separate subdirectories of `solution/results/` and keep raw outputs local. Point explicit output options such as `retrieval_eval --out` there too.
- For Compose initialization, reports stay in the init container. The ingestion test reads the local report first and falls back to the historical fixture for older installations. To check the current extraction, run ingestion and its test in the same checkout against a disposable database.
- The OCR benchmark writes rescored output beside its report. To ingest that version, use `python -m ingestion.run_ingestion --ocr results/benchmarks/ocr_outputs.json` from `solution/` against a test database. The optional OCR benchmark needs `jiwer` in addition to the application requirements.
- The NL2SQL benchmark seeds its local cache from the supplied copy on first use. Bootstrap and live runs can still refresh tracked chunks, vectors or model caches in `solution/data/`. Use a disposable checkout for rebuilds. Git ignore rules only cover untracked files.
- Keep `solution/logs/`, environment files and generated response files private. Use the [experiment template](REPORT_TEMPLATE.md) to record aggregate results and distinguish live runs from replay.

## Historical and optional files

- The [AIAC-24 report](../livrables/RAPPORT_data_ia_AIAC24.md) and [PDF](../livrables/RAPPORT_data_ia_AIAC24.pdf) preserve the original team's work. The tracked JSON reports in `solution/benchmarks/` are historical measurements. `retrieval_report.json` and `retrieval_report_bgem3_mmarco.json` are byte-identical snapshots of one run. Keep both names for existing references.
- [dev_replay.py](../solution/benchmarks/dev_replay.py) targets an earlier experiment and requires a local `results/step6_responses.jsonl`. Use `eval/evaluate.py --responses` for a new replay. [OCR notebooks](../solution/notebooks/) document how the supplied inputs were produced.
- [infra/](../infra/), [scripts/](../scripts/) and the [mock bot](../tools/mock_bot.py) support standalone experiments. The separate CSV loader replaces existing HRIS rows. Skip it when starting the application. The root requirements and environment template belong to these tools. The application uses the corresponding files under `solution/`.
